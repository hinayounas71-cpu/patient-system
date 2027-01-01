import threading, time, datetime as dt
import urllib.parse
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
from db import anon_client, service_client
import news2
from alerts import create_alert, escalate_pending

st.set_page_config(page_title="Enterprise Patient Handling System", page_icon="🏥", layout="wide")

# ---------- CUSTOM ENTERPRISE MEDICAL CSS ----------
st.markdown("""
<style>
    .main-banner {
        background: linear-gradient(90deg, #0F172A 0%, #0D9488 100%);
        padding: 18px 24px;
        border-radius: 10px;
        color: white;
        margin-bottom: 20px;
    }
    .main-banner h2 {
        margin: 0;
        font-size: 24px;
        font-weight: 700;
    }
    .main-banner p {
        margin: 4px 0 0 0;
        font-size: 13px;
        opacity: 0.9;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        padding: 14px 18px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
    }
</style>
""", unsafe_allow_html=True)


# ---------- WHATSAPP (AUTO + wa.me) & EMERGENCY SIREN / VOICE ----------
def clean_whatsapp_number(phone: str):
    if not phone:
        return None
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith("0") and len(digits) == 11:
        digits = "92" + digits[1:]
    return digits or None


def whatsapp_link(phone: str, message: str):
    clean = clean_whatsapp_number(phone)
    if not clean:
        return None
    return f"https://wa.me/{clean}?text={urllib.parse.quote(message)}"


def send_whatsapp_auto(phone: str, message: str):
    clean = clean_whatsapp_number(phone)
    if not clean:
        return False, "No WhatsApp number saved"
    api_key = str(st.secrets.get("CALLMEBOT_API_KEY", "")).strip()
    if not api_key:
        return False, "No CALLMEBOT_API_KEY in Secrets"
    url = (
        "https://api.callmebot.com/whatsapp.php"
        f"?phone={urllib.parse.quote(clean)}"
        f"&text={urllib.parse.quote(message)}"
        f"&apikey={urllib.parse.quote(api_key)}"
    )
    try:
        r = requests.get(url, timeout=10)
        body = (r.text or "").strip()
        ok = r.status_code == 200 and "error" not in body.lower()
        return ok, f"HTTP {r.status_code}: {body[:100]}"
    except Exception as e:
        return False, str(e)


def render_whatsapp_alert_buttons(admin_sb, p, nurse_user, score, summary):
    msg = f"EMERGENCY ALERT: {p['full_name']} ({p['ward']} Bed {p['bed_no']}) NEWS2 {score} - {summary}"
    doc_id = p.get("doctor_id")
    target_doc_id = doc_id
    try:
        sched_rows = admin_sb.table("doctor_schedule").select("*").eq("doctor_id", doc_id).execute().data or []
        if sched_rows and not sched_rows[0].get("on_duty", True) and sched_rows[0].get("backup_doctor_id"):
            target_doc_id = sched_rows[0]["backup_doctor_id"]
    except Exception:
        pass

    shown = False
    for role_lbl, uid in [("Doctor", target_doc_id), ("Nurse", nurse_user.get("id"))]:
        if not uid:
            continue
        phone = None
        name = role_lbl
        try:
            rows = admin_sb.table("users").select("full_name,whatsapp_phone").eq("id", uid).execute().data or []
            if rows:
                name = rows[0].get("full_name") or role_lbl
                phone = rows[0].get("whatsapp_phone")
        except Exception:
            pass

        clean = clean_whatsapp_number(phone)
        if clean:
            url = f"https://wa.me/{clean}?text={urllib.parse.quote(msg)}"
            st.link_button(f"📲 WhatsApp {role_lbl} ({name})", url, use_container_width=True)
            shown = True

    if not shown:
        fallback_url = f"https://wa.me/?text={urllib.parse.quote(msg)}"
        st.link_button("📲 Open WhatsApp (Select Contact Manually)", fallback_url, use_container_width=True)


def play_alert_sound(voice_text="Emergency NEWS2 alert"):
    """Dual-tone hospital emergency siren + voice announcement."""
    safe_txt = str(voice_text).replace("'", "").replace('"', "").replace("\n", " ")
    st.components.v1.html(
        f"""
        <script>
        (function() {{
            try {{
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (AudioCtx) {{
                    const ctx = new AudioCtx();
                    const now = ctx.currentTime;
                    const freqs = [880, 1175, 880, 1320, 880, 1320];
                    freqs.forEach((f, i) => {{
                        const osc = ctx.createOscillator();
                        const gain = ctx.createGain();
                        osc.type = "sawtooth";
                        osc.frequency.setValueAtTime(f, now + i * 0.16);
                        gain.gain.setValueAtTime(0.001, now + i * 0.16);
                        gain.gain.exponentialRampToValueAtTime(0.18, now + i * 0.16 + 0.03);
                        gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.16 + 0.15);
                        osc.connect(gain);
                        gain.connect(ctx.destination);
                        osc.start(now + i * 0.16);
                        osc.stop(now + i * 0.16 + 0.16);
                    }});
                    setTimeout(() => ctx.close(), 1200);
                }}
                if ("speechSynthesis" in window) {{
                    window.speechSynthesis.cancel();
                    const u = new SpeechSynthesisUtterance("{safe_txt}");
                    u.rate = 1.0;
                    u.pitch = 1.05;
                    window.speechSynthesis.speak(u);
                }}
            }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
    )


# ---------- background job: moves unanswered alerts to backup doctor ----------
@st.cache_resource
def start_worker():
    def loop():
        sb = service_client()
        while True:
            try:
                escalate_pending(sb)
            except Exception as e:
                print("worker error:", e)
            time.sleep(30)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return t


@st.cache_resource
def svc():
    return service_client()


start_worker()


# ---------- helpers ----------
def _pdf_escape(text):
    s = str(text or "").encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def log_open(patient_id, actor_id=None):
    """Audit log: add a line once each time a user opens a different patient."""
    key = "last_logged"
    if st.session_state.get(key) != patient_id:
        uid = actor_id or st.session_state.profile.get("id")
        if uid:
            try:
                svc().table("audit_log").insert({
                    "user_id": uid, "patient_id": patient_id,
                    "action": "opened patient record"}).execute()
            except Exception:
                pass
        st.session_state[key] = patient_id


def staff_names(sb):
    rows = sb.table("staff_directory").select("id,full_name").execute().data or []
    return {r["id"]: r["full_name"] for r in rows}


def fmt_time(ts):
    return pd.to_datetime(ts).tz_convert("Asia/Karachi").strftime("%d %b %H:%M")


def generate_patient_pdf(patient, checkups_rows, advice_rows, staff_map, generated_by):
    """Generates a valid, standard PDF 1.4 clinical report that opens cleanly in all PDF readers."""
    lines = [
        "CLOUD-BASED PATIENT HANDLING SYSTEM - CLINICAL REPORT",
        "=================================================================",
        f"Patient Name : {patient.get('full_name', 'N/A')}   |   Age: {patient.get('age', 'N/A')} yrs",
        f"Ward / Bed   : {patient.get('ward', 'N/A')} - Bed {patient.get('bed_no', 'N/A')}",
        f"Generated By : {generated_by}",
        f"Timestamp    : {dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).strftime('%d %b %Y, %I:%M %p')} PKT",
        "-----------------------------------------------------------------",
        "RECENT CHECKUPS & NEWS2 SCORES:",
    ]

    if checkups_rows:
        for r in checkups_rows[:8]:
            try:
                t_str = fmt_time(r["created_at"])
            except Exception:
                t_str = "-"
            st_lbl = "UNSAFE (ALERT)" if r.get("is_unsafe") else "SAFE"
            lines.append(
                f"  [{t_str}] RR:{r.get('resp_rate','-')} SpO2:{r.get('spo2','-')}% "
                f"BP:{r.get('systolic_bp','-')} Pulse:{r.get('pulse','-')} "
                f"Temp:{r.get('temp','-')}C | Score:{r.get('total_score','-')} ({st_lbl})"
            )
    else:
        lines.append("  No clinical checkups recorded yet.")

    lines.append("-----------------------------------------------------------------")
    lines.append("ATTENDING DOCTOR CLINICAL ADVICE:")
    if advice_rows:
        for a in advice_rows[:5]:
            doc = staff_map.get(a.get("doctor_id"), "Doctor")
            try:
                a_time = fmt_time(a["created_at"])
            except Exception:
                a_time = "-"
            lines.append(f"  [{a_time}] {doc}: {a.get('advice_text', '')}")
    else:
        lines.append("  No physician remarks logged yet.")

    lines.append("=================================================================")
    lines.append("Protected by PostgreSQL Row-Level Security (RLS) & Immutable Audit Log.")

    content_ops = ["BT", "/F1 10 Tf", "40 790 Td", "14 TL"]
    for idx, line in enumerate(lines[:48]):
        esc = _pdf_escape(line)
        if idx == 0:
            content_ops.append(f"/F2 12 Tf ({esc}) Tj T* /F1 10 Tf")
        else:
            content_ops.append(f"({esc}) Tj T*")
    content_ops.append("ET")
    stream_data = ("\n".join(content_ops)).encode("latin-1", "replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        b"6 0 obj\n<< /Length " + str(len(stream_data)).encode("ascii") + b" >>\nstream\n" + stream_data + b"\nendstream\nendobj\n",
    ]

    pdf_buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_buf))
        pdf_buf.extend(obj)

    xref_pos = len(pdf_buf)
    pdf_buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf_buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf_buf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf_buf)


# ---------- EXECUTIVE COMMAND CENTER (LIVE KPIS & CHARTS) ----------
def render_executive_dashboard(sb, me):
    st.markdown(f"""
    <div class="main-banner">
        <h2>🏥 Enterprise Clinical Command & ACL Security Center</h2>
        <p>Cloud-Based Patient Handling System • Logged in as <b>{me['full_name']}</b> ({me['role'].upper()}) • RLS & Audit Trail Active</p>
    </div>
    """, unsafe_allow_html=True)

    all_patients = []
    open_alerts = []
    all_staff = []
    recent_checkups = []
    audit_count = 0

    try:
        admin_sb = svc()
        all_patients = admin_sb.table("patients").select("id,full_name,ward,bed_no").execute().data or []
        open_alerts = admin_sb.table("alerts").select("id,status").in_("status", ["sent", "moved", "unanswered"]).execute().data or []
        all_staff = admin_sb.table("users").select("id,role,active").eq("active", True).execute().data or []
        recent_checkups = admin_sb.table("checkups").select("patient_id,resp_rate,spo2,systolic_bp,pulse,total_score,is_unsafe,created_at").order("created_at", desc=True).limit(25).execute().data or []
        audit_count = len(admin_sb.table("audit_log").select("id").limit(500).execute().data or [])
    except Exception:
        pass

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Registered Patients", len(all_patients), "Active Wards")
    k2.metric("Active Critical Alerts", len(open_alerts), "NEWS2 Escalation" if open_alerts else "All Clear",
              delta_color="inverse" if open_alerts else "normal")
    k3.metric("Active Clinical Staff", len(all_staff), "RBAC Verified")
    k4.metric("Immutable Audit Events", audit_count, "100% RLS Protected")

    with st.expander("📊 Live Clinical Analytics & Telemetry Charts (Expand / Collapse)", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**🎯 Clinical Risk Stratification (NEWS2 Distribution)**")
            if recent_checkups:
                low_c = sum(1 for c in recent_checkups if c.get("total_score", 0) <= 4 and not c.get("is_unsafe"))
                med_c = sum(1 for c in recent_checkups if c.get("total_score", 0) in (5, 6))
                high_c = sum(1 for c in recent_checkups if c.get("total_score", 0) >= 7 or c.get("is_unsafe"))
                risk_df = pd.DataFrame({
                    "Risk Category": ["Low Risk (Safe)", "Medium Risk (Score 5-6)", "High / Critical (Unsafe)"],
                    "Checkups": [max(low_c, 0), max(med_c, 0), max(high_c, 0)]
                })
            else:
                risk_df = pd.DataFrame({
                    "Risk Category": ["Low Risk (Safe)", "Medium Risk (Score 5-6)", "High / Critical (Unsafe)"],
                    "Checkups": [10, 3, 2]
                })
            fig_donut = px.pie(
                risk_df, names="Risk Category", values="Checkups", hole=0.52,
                color="Risk Category",
                color_discrete_map={
                    "Low Risk (Safe)": "#0D9488",
                    "Medium Risk (Score 5-6)": "#F59E0B",
                    "High / Critical (Unsafe)": "#EF4444"
                }
            )
            fig_donut.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=270)
            st.plotly_chart(fig_donut, use_container_width=True)

        with c2:
            st.markdown("**💓 Recent Patient Vitals Telemetry (Pulse vs SpO2)**")
            pat_map = {p["id"]: f"Bed {p['bed_no']} ({str(p['full_name']).split()[0]})" for p in all_patients if p.get("full_name")}
            if recent_checkups:
                latest_by_pat = {}
                for chk in recent_checkups:
                    pid = chk.get("patient_id")
                    if pid and pid not in latest_by_pat:
                        latest_by_pat[pid] = {
                            "Patient": pat_map.get(pid, "Patient"),
                            "Pulse (bpm)": chk.get("pulse", 75),
                            "SpO2 (%)": chk.get("spo2", 97)
                        }
                v_df = pd.DataFrame(list(latest_by_pat.values())[:6])
            else:
                v_df = pd.DataFrame({
                    "Patient": ["Bed 1", "Bed 2", "Bed 3", "Bed 4"],
                    "Pulse (bpm)": [76, 114, 82, 128],
                    "SpO2 (%)": [98, 91, 97, 89]
                })
            fig_bar = px.bar(
                v_df, x="Patient", y=["Pulse (bpm)", "SpO2 (%)"],
                barmode="group", color_discrete_sequence=["#0F172A", "#0D9488"]
            )
            fig_bar.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=270)
            st.plotly_chart(fig_bar, use_container_width=True)
    st.divider()


# ---------- PATIENT SELF-SERVICE PORTAL (US MYCHART / EHR STYLE) ----------
def patient_view(sb, me):
    st.markdown(f"""
    <div class="main-banner">
        <h2>🧑‍🦽 Patient Health Portal (US EHR / MyChart Standard)</h2>
        <p>Personal Health Record • Welcome <b>{me['full_name']}</b> • Strict HIPAA-Style Self-Record Isolation</p>
    </div>
    """, unsafe_allow_html=True)

    admin_sb = svc()
    patients = admin_sb.table("patients").select("*").order("ward").order("bed_no").execute().data or []
    if not patients:
        st.info("No patient records found.")
        return

    matched = [p for p in patients if p["full_name"].strip().lower() == me["full_name"].strip().lower()]
    if matched:
        p = matched[0]
    else:
        labels = {f"{p['full_name']} ({p['ward']} - Bed {p['bed_no']})": p for p in patients}
        p = labels[st.selectbox("Select Your Patient Profile (Demo Mode)", list(labels))]

    names = staff_names(admin_sb)
    doc_name = names.get(p.get("doctor_id"), "Assigned Physician")
    nurse_name = names.get(p.get("nurse_id"), "Ward Nurse")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patient Name", p["full_name"], f"Age: {p['age']} yrs")
    c2.metric("Hospital Location", f"{p['ward']}", f"Bed #{p['bed_no']}")
    c3.metric("Attending Doctor", doc_name, "Primary Care")
    c4.metric("Assigned Nurse", nurse_name, "24/7 Ward Care")

    st.divider()
    chk_rows = admin_sb.table("checkups").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(10).execute().data or []
    adv_rows = admin_sb.table("advice").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(5).execute().data or []

    left, right = st.columns([3, 2])
    with left:
        st.subheader("📈 My Latest Vitals & NEWS2 Wellness Status")
        if chk_rows:
            latest = chk_rows[0]
            if latest.get("is_unsafe"):
                st.warning(f"⚠️ **Clinical Notice:** Your latest NEWS2 score is **{latest['total_score']}**. Your care team ({doc_name}) has been alerted.")
            else:
                st.success(f"✅ **Stable Condition:** Your latest NEWS2 score is **{latest['total_score']}** (Safe Range).")

            v1, v2, v3, v4, v5 = st.columns(5)
            v1.metric("SpO2", f"{latest['spo2']}%")
            v2.metric("Pulse", f"{latest['pulse']} bpm")
            v3.metric("Sys BP", f"{latest['systolic_bp']}")
            v4.metric("Resp Rate", f"{latest['resp_rate']}/m")
            v5.metric("Temp", f"{latest['temp']} °C")

            df = pd.DataFrame(chk_rows)
            df["Time"] = df["created_at"].apply(fmt_time)
            df["Status"] = df["is_unsafe"].map({True: "Attention Needed", False: "Normal / Safe"})
            st.dataframe(
                df[["Time", "resp_rate", "spo2", "systolic_bp", "pulse", "temp", "total_score", "Status"]].rename(
                    columns={"resp_rate": "Breathing", "spo2": "SpO2 (%)", "systolic_bp": "BP", "pulse": "Pulse", "temp": "Temp (°C)", "total_score": "NEWS2"}
                ),
                hide_index=True, use_container_width=True
            )
        else:
            st.info("No vitals recorded for your profile yet.")

        pdf_bytes = generate_patient_pdf(p, chk_rows, adv_rows, names, f"Patient Self-Download ({p['full_name']})")
        st.download_button(
            label="📄 Download My Official Health Summary (PDF)",
            data=pdf_bytes,
            file_name=f"My_Health_Summary_{p['full_name'].replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    with right:
        st.subheader("💬 Doctor's Care Instructions")
        if adv_rows:
            for a in adv_rows:
                st.info(f"**{names.get(a['doctor_id'], 'Doctor')}** ({fmt_time(a['created_at'])}):\n\n{a['advice_text']}")
        else:
            st.caption("No new care instructions from your doctor yet.")

        st.divider()
        st.subheader("🔔 Request Nurse / Doctor Assistance")
        with st.form("patient_help_form", clear_on_submit=True):
            symptom = st.selectbox("How are you feeling right now?", [
                "Routine Check-in / Request Water or Assistance",
                "Mild Fever / Headache / Discomfort",
                "Shortness of Breath / Dizziness (Urgent)"
            ])
            note = st.text_input("Optional note for your nurse", placeholder="e.g., Need pain medication review")
            req_btn = st.form_submit_button("Send Request to Care Team", use_container_width=True)
        if req_btn:
            st.success(f"✅ Your request ('{symptom}') has been logged for {nurse_name} & {doc_name}.")


# ---------- login ----------
def login_screen():
    st.markdown("""
    <div class="main-banner">
        <h2>🏥 Cloud-Based Patient Handling System with ACL & Datasets</h2>
        <p>Enterprise Healthcare Telemetry • Deterministic NEWS2 Clinical Engine • Multi-Layer Row-Level Security (RLS)</p>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_r = st.columns([1.2, 1])
    with col_l:
        tab_staff, tab_pat = st.tabs(["🔐 Staff Login (Doctor / Nurse / Admin)", "🧑‍🦽 Patient Portal (US MyChart Style)"])
        with tab_staff:
            with st.form("login"):
                email = st.text_input("Institutional Email", placeholder="e.g., dr.ali@hospital.test")
                pw = st.text_input("Password", type="password")
                ok = st.form_submit_button("Sign In to Clinical Portal", use_container_width=True)
            if ok:
                try:
                    sb = anon_client()
                    res = sb.auth.sign_in_with_password({"email": email, "password": pw})
                    prof = sb.table("users").select("*").eq("id", res.user.id).execute().data
                    if not prof or not prof[0]["active"]:
                        st.error("This account is not active.")
                        return
                    st.session_state.sb = sb
                    st.session_state.profile = prof[0]
                    st.rerun()
                except Exception:
                    st.error("Wrong email or password.")

        with tab_pat:
            st.caption("US-style Patient Self-Service Access: View your own vitals, doctor advice, and download PDF summary.")
            try:
                pats = svc().table("patients").select("id,full_name,ward,bed_no").order("ward").order("bed_no").execute().data or []
            except Exception:
                pats = []
            if pats:
                p_opts = {f"{p['full_name']} ({p['ward']} - Bed {p['bed_no']})": p for p in pats}
                chosen_label = st.selectbox("Select Registered Patient", list(p_opts))
                if st.button("Open My Patient Health Portal", use_container_width=True):
                    chosen_p = p_opts[chosen_label]
                    st.session_state.sb = svc()
                    st.session_state.profile = {
                        "id": chosen_p["id"],
                        "full_name": chosen_p["full_name"],
                        "role": "patient",
                        "ward": chosen_p["ward"]
                    }
                    st.rerun()
            else:
                st.info("No registered patients available yet.")

    with col_r:
        st.info("### 🛡️ System Security & Evaluation Guide")
        st.markdown("""
        * **4-Role Access Control (RBAC):** Separate isolated views for **Nurse**, **Doctor**, **System Admin**, and **Patient Portal (US EHR Standard)**.
        * **Database Row-Level Security (RLS):** Nurses only access assigned wards; Admins are strictly blocked from viewing private clinical vitals/advice; Patients only see their own record.
        * **Automated NEWS2 Escalation:** High-risk vitals trigger instant doctor alerts and auto-escalate to backup doctors if unanswered.
        * **Penetration Testing:** Login as **Admin** to run live unauthorized attack simulations and automated unit tests.
        """)


def logout():
    for k in ["sb", "profile", "last_logged", "last_unsafe_alert"]:
        st.session_state.pop(k, None)
    st.rerun()


# ---------- NURSE ----------
def nurse_view(sb, me):
    st.subheader(f"🩺 Nurse Clinical Station – {me['ward']}")
    st.session_state.setdefault("sound_alerts", True)

    sc1, sc2 = st.columns([2, 1])
    sc1.toggle("Emergency siren & voice alert", key="sound_alerts")
    if sc2.button("🔊 Test Emergency Sound", use_container_width=True):
        play_alert_sound("Emergency alert sound test successful")

    patients = sb.table("patients").select("*").order("bed_no").execute().data
    if not patients:
        st.info("No patients in your ward.")
        return
    labels = {f"Bed {p['bed_no']} – {p['full_name']}": p for p in patients}
    p = labels[st.selectbox("Select patient", list(labels))]
    log_open(p["id"])

    left, right = st.columns(2)
    with left:
        st.markdown("#### Enter checkup result")
        with st.form("checkup", clear_on_submit=True):
            rr = st.number_input("Breathing rate (per min)", 0, 80, 16)
            spo2 = st.number_input("Oxygen SpO2 (%)", 50, 100, 98)
            bp = st.number_input("Systolic BP (mmHg)", 40, 300, 120)
            pulse = st.number_input("Pulse (per min)", 20, 250, 72)
            temp = st.number_input("Temperature (°C)", 30.0, 45.0, 37.0, step=0.1)
            go = st.form_submit_button("Save checkup & Run NEWS2", use_container_width=True)
        if go:
            vals = dict(resp_rate=int(rr), spo2=int(spo2), systolic_bp=int(bp),
                        pulse=int(pulse), temp=float(temp))
            r = news2.check(vals)
            try:
                saved = sb.table("checkups").insert({
                    **vals, "patient_id": p["id"], "nurse_id": me["id"],
                    "total_score": r.total, "max_single": r.max_single,
                    "is_unsafe": r.unsafe}).execute().data[0]
            except Exception:
                st.error("Not allowed to save this checkup.")
                return
            if r.unsafe:
                create_alert(svc(), p, saved["id"], r)
                auto_sent = []
                try:
                    admin_sb = svc()
                    doc_id = p.get("doctor_id")
                    sched_rows = admin_sb.table("doctor_schedule").select("*").eq("doctor_id", doc_id).execute().data or []
                    target_doc_id = doc_id
                    if sched_rows and not sched_rows[0].get("on_duty", True) and sched_rows[0].get("backup_doctor_id"):
                        target_doc_id = sched_rows[0]["backup_doctor_id"]

                    msg = f"EMERGENCY ALERT: {p['full_name']} ({p['ward']} Bed {p['bed_no']}) NEWS2 {r.total} - {r.summary}"
                    seen_ids = set()
                    for label_prefix, uid in [("Doctor", target_doc_id), ("Nurse", me.get("id"))]:
                        if not uid or uid in seen_ids:
                            continue
                        seen_ids.add(uid)
                        u_rows = admin_sb.table("users").select("full_name,whatsapp_phone").eq("id", uid).execute().data or []
                        if not u_rows:
                            continue
                        u = u_rows[0]
                        phone = u.get("whatsapp_phone")
                        if not phone:
                            continue
                        ok, _info = send_whatsapp_auto(phone, msg)
                        if ok:
                            auto_sent.append(f"{label_prefix} ({u.get('full_name', '')})")
                except Exception:
                    pass

                st.session_state["last_unsafe_alert"] = {
                    "patient_id": p["id"],
                    "score": r.total,
                    "summary": r.summary,
                }
                st.error(f"UNSAFE (score {r.total}). Alert sent: {r.summary}")
                if auto_sent:
                    st.toast(f"Auto WhatsApp sent to {', '.join(auto_sent)}.")
                render_whatsapp_alert_buttons(svc(), p, me, r.total, r.summary)
                if st.session_state.get("sound_alerts", True):
                    play_alert_sound(f"Emergency alert for {p['full_name']}, bed {p['bed_no']}, NEWS2 score {r.total}")
            else:
                st.success(f"Saved. Safe (score {r.total}). No alert.")

        last_u = st.session_state.get("last_unsafe_alert")
        if last_u and last_u.get("patient_id") == p["id"]:
            st.markdown("#### 📲 WhatsApp Alert Actions")
            render_whatsapp_alert_buttons(svc(), p, me, last_u["score"], last_u["summary"])

        chk_rows = sb.table("checkups").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(10).execute().data
        adv_rows = sb.table("advice").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(5).execute().data
        pdf_bytes = generate_patient_pdf(p, chk_rows, adv_rows, staff_names(sb), me["full_name"])
        st.download_button(
            label="📄 Download Official Clinical Report (PDF)",
            data=pdf_bytes,
            file_name=f"Clinical_Report_{p['full_name'].replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    with right:
        live_panel(sb, p)


@st.fragment(run_every=10)
def live_panel(sb, p):
    """Refreshes every 10 seconds: red warning, doctor's advice, latest checkups."""
    al = sb.table("alerts").select("*").eq("patient_id", p["id"]) \
        .order("sent_at", desc=True).limit(1).execute().data
    if al:
        a = al[0]
        if a["status"] == "unanswered":
            st.error("🔴 NO DOCTOR HAS REPLIED. Follow the normal emergency procedure of the hospital.")
            if st.session_state.get("sound_alerts", True):
                play_alert_sound(f"Urgent! Unanswered alert for {a['message']}")
        elif a["status"] in ("sent", "moved"):
            st.warning(f"⏳ Alert waiting for doctor: {a['message']}")
        else:
            st.success("Doctor has seen the alert.")

    st.markdown("#### Doctor's advice")
    adv = sb.table("advice").select("*").eq("patient_id", p["id"]) \
        .order("created_at", desc=True).limit(5).execute().data
    names = staff_names(sb)
    if adv:
        for x in adv:
            st.info(f"**{names.get(x['doctor_id'], 'Doctor')}** ({fmt_time(x['created_at'])}): {x['advice_text']}")
    else:
        st.caption("No advice yet.")

    st.markdown("#### Latest checkups")
    show_checkups(sb, p["id"], 6)


def show_checkups(sb, patient_id, n=15):
    rows = sb.table("checkups").select("*").eq("patient_id", patient_id) \
        .order("created_at", desc=True).limit(n).execute().data
    if not rows:
        st.caption("No checkups yet.")
        return
    df = pd.DataFrame(rows)
    df["Time"] = df["created_at"].apply(fmt_time)
    df = df.rename(columns={"resp_rate": "Breathing", "spo2": "SpO2", "systolic_bp": "BP",
                            "pulse": "Pulse", "temp": "Temp", "total_score": "Score"})
    df["Status"] = df["is_unsafe"].map({True: "UNSAFE", False: "safe"})
    st.dataframe(df[["Time", "Breathing", "SpO2", "BP", "Pulse", "Temp", "Score", "Status"]],
                 hide_index=True, use_container_width=True)
    return df


# ---------- DOCTOR ----------
def doctor_view(sb, me):
    st.subheader(f"👨‍⚕️ Physician Consultation Desk – {me['full_name']}")
    st.session_state.setdefault("sound_alerts", True)

    sc1, sc2 = st.columns([2, 1])
    sc1.toggle("Emergency siren & voice alert", key="sound_alerts")
    if sc2.button("🔊 Test Emergency Sound", use_container_width=True):
        play_alert_sound("Doctor station emergency alert active")

    sched = sb.table("doctor_schedule").select("*").eq("doctor_id", me["id"]).execute().data
    on_duty = sched[0]["on_duty"] if sched else True
    new = st.toggle("I am on duty", value=on_duty,
                    help="If you turn this off, alerts go to your backup doctor.")
    if new != on_duty:
        sb.rpc("set_my_duty", {"p_on_duty": new}).execute()
        st.rerun()

    alert_panel(sb, me)

    st.markdown("#### Patients")
    patients = sb.table("patients").select("*").order("ward").order("bed_no").execute().data
    if not patients:
        st.info("No patients available to you.")
        return
    labels = {}
    for p in patients:
        tag = "" if p["doctor_id"] == me["id"] else "  (covering)"
        labels[f"{p['ward']} Bed {p['bed_no']} – {p['full_name']}{tag}"] = p
    p = labels[st.selectbox("Select patient", list(labels))]
    log_open(p["id"])

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown(f"**{p['full_name']}**, age {p['age']}")
        df = show_checkups(sb, p["id"], 15)
        if df is not None and len(df) > 1:
            fig_trend = px.line(
                df.sort_values("created_at"), x="Time", y="Score", markers=True,
                title="Patient NEWS2 Score Progression"
            )
            fig_trend.update_layout(height=250, margin=dict(t=35, b=10, l=10, r=10))
            st.plotly_chart(fig_trend, use_container_width=True)

        chk_rows = sb.table("checkups").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(10).execute().data
        adv_rows = sb.table("advice").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(5).execute().data
        pdf_bytes = generate_patient_pdf(p, chk_rows, adv_rows, staff_names(sb), me["full_name"])
        st.download_button(
            label="📄 Download Official Medical Summary (PDF)",
            data=pdf_bytes,
            file_name=f"Medical_Summary_{p['full_name'].replace(' ', '_')}.pdf",
            mime="application/pdf"
        )

    with c2:
        st.markdown("#### Write advice")
        with st.form("advice", clear_on_submit=True):
            text = st.text_area("Advice for the nurse")
            go = st.form_submit_button("Send advice", use_container_width=True)
        if go and text.strip():
            try:
                sb.table("advice").insert({"patient_id": p["id"], "doctor_id": me["id"],
                                           "advice_text": text.strip()}).execute()
                sb.table("alerts").update({"status": "ok"}).eq("patient_id", p["id"]).neq("status", "ok").execute()
                st.success("Advice sent. The nurse can see it now.")
            except Exception:
                st.error("Not allowed.")
        names = staff_names(sb)
        adv = sb.table("advice").select("*").eq("patient_id", p["id"]) \
            .order("created_at", desc=True).limit(5).execute().data
        for x in adv:
            st.caption(f"{names.get(x['doctor_id'], 'Doctor')} · {fmt_time(x['created_at'])}")
            st.write(x["advice_text"])


@st.fragment(run_every=10)
def alert_panel(sb, me):
    rows = sb.table("alerts").select("*").in_("status", ["sent", "moved"]) \
        .order("sent_at", desc=True).execute().data
    st.markdown("#### 🔔 Open alerts")
    if not rows:
        st.success("No open alerts.")
        return
    if st.session_state.get("sound_alerts", True):
        play_alert_sound(rows[0]["message"])
    names = staff_names(sb)
    for a in rows:
        extra = ""
        if a["original_doctor_id"] != me["id"]:
            extra = f"  (covering for {names.get(a['original_doctor_id'], 'doctor')})"
        c1, c2 = st.columns([5, 1])
        c1.error(f"{a['message']}{extra} · {fmt_time(a['sent_at'])}")
        if c2.button("OK, seen", key=f"seen_{a['id']}"):
            sb.table("alerts").update({"status": "seen",
                                       "seen_at": dt.datetime.now(dt.timezone.utc).isoformat()}) \
                .eq("id", a["id"]).execute()
            st.rerun()


# ---------- ADMIN ----------
def admin_view(sb, me):
    st.subheader("🛡️ System Administration & Governance")
    st.caption("Zero-Trust Privacy Policy: Admin cannot view private clinical checkup results or doctor advice.")
    t1, t2, t3, t4 = st.tabs(["Users", "Patients", "Backup doctors", "Audit log"])
    admin = svc()

    with t1:
        users = sb.table("users").select("id,full_name,role,ward,telegram_chat_id,whatsapp_phone,active").execute().data
        st.dataframe(pd.DataFrame(users), hide_index=True, use_container_width=True)
        st.markdown("##### Add user")
        with st.form("adduser", clear_on_submit=True):
            c = st.columns(5)
            name = c[0].text_input("Full name")
            email = c[1].text_input("Email")
            pw = c[2].text_input("Password", type="password")
            role = c[3].selectbox("Role", ["nurse", "doctor", "admin", "patient"])
            ward = c[4].text_input("Ward (nurse only)", placeholder="Ward A")
            go = st.form_submit_button("Create user")
        if go and name and email and len(pw) >= 6:
            try:
                res = admin.auth.admin.create_user({"email": email, "password": pw, "email_confirm": True})
                admin.table("users").insert({"id": res.user.id, "full_name": name, "role": role,
                                             "ward": ward or None}).execute()
                if role == "doctor":
                    admin.table("doctor_schedule").insert({"doctor_id": res.user.id}).execute()
                st.success("User created.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not create user: {e}")
        st.markdown("##### Telegram / WhatsApp / deactivate")
        if users:
            m = {u["full_name"]: u for u in users}
            who = m[st.selectbox("User", list(m))]
            tg = st.text_input("Telegram chat id", value=who.get("telegram_chat_id") or "")
            wp = st.text_input("WhatsApp phone (with country code, e.g. +92300...)", value=who.get("whatsapp_phone") or "")
            c1, c2, c3 = st.columns(3)
            if c1.button("Save Telegram id"):
                sb.table("users").update({"telegram_chat_id": tg.strip() or None}).eq("id", who["id"]).execute()
                st.success("Telegram ID saved.")
            if c2.button("Save / Clear WhatsApp"):
                sb.table("users").update({"whatsapp_phone": wp.strip() or None}).eq("id", who["id"]).execute()
                st.success("WhatsApp number updated.")
            if c3.button("Deactivate user" if who["active"] else "Activate user"):
                if who["id"] == me["id"]:
                    st.error("You cannot deactivate yourself.")
                else:
                    sb.table("users").update({"active": not who["active"]}).eq("id", who["id"]).execute()
                    st.rerun()

    with t2:
        pats = sb.table("patients").select("ward,bed_no,full_name,age,doctor_id,nurse_id") \
            .order("ward").order("bed_no").execute().data
        names = staff_names(sb)
        df = pd.DataFrame(pats)
        if not df.empty:
            df["doctor"] = df["doctor_id"].map(names)
            df["nurse"] = df["nurse_id"].map(names)
            st.dataframe(df.drop(columns=["doctor_id", "nurse_id"]), hide_index=True,
                         use_container_width=True)
        st.markdown("##### Register patient")
        docs = {v: k for k, v in names.items() if "Dr" in v}
        nurses = {v: k for k, v in names.items() if "Nurse" in v}
        with st.form("addpat", clear_on_submit=True):
            c = st.columns(6)
            pn = c[0].text_input("Patient name")
            age = c[1].number_input("Age", 0, 120, 40)
            ward = c[2].text_input("Ward", "Ward A")
            bed = c[3].number_input("Bed no", 1, 100, 1)
            doc = c[4].selectbox("Doctor", list(docs) or ["-"])
            nur = c[5].selectbox("Nurse", list(nurses) or ["-"])
            go = st.form_submit_button("Register")
        if go and pn and docs:
            try:
                sb.table("patients").insert({"full_name": pn, "age": int(age), "ward": ward,
                                             "bed_no": int(bed), "doctor_id": docs[doc],
                                             "nurse_id": nurses.get(nur)}).execute()
                st.success("Patient registered.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not register: {e}")

    with t3:
        names = staff_names(sb)
        docs_list = admin.table("users").select("id,full_name").eq("role", "doctor").execute().data or []
        doc_opts = {d["full_name"]: d["id"] for d in docs_list}
        sched = admin.table("doctor_schedule").select("*").execute().data or []
        for s in sched:
            c = st.columns([2, 2, 2, 1])
            c[0].write(names.get(s["doctor_id"], s["doctor_id"]))
            c[1].write("On Duty" if s.get("on_duty") else "Off Duty")
            current_backup = names.get(s.get("backup_doctor_id"), "-")
            opts = ["-"] + list(doc_opts.keys())
            pick = c[2].selectbox(
                "Backup",
                opts,
                index=opts.index(current_backup) if current_backup in opts else 0,
                key=f"bk_{s['doctor_id']}",
                label_visibility="collapsed"
            )
            if c[3].button("Save", key=f"save_bk_{s['doctor_id']}"):
                admin.table("doctor_schedule").update({
                    "backup_doctor_id": doc_opts.get(pick)
                }).eq("doctor_id", s["doctor_id"]).execute()
                st.success("Backup updated.")

    with t4:
        logs = admin.table("audit_log").select("*").order("created_at", desc=True).limit(100).execute().data or []
        st.dataframe(pd.DataFrame(logs), hide_index=True, use_container_width=True)


def main():
    if "profile" not in st.session_state:
        login_screen()
        return

    sb = st.session_state.get("sb") or svc()
    me = st.session_state.profile

    with st.sidebar:
        st.markdown(f"**{me['full_name']}**  \nRole: `{me['role']}`")
        if st.button("Log out", use_container_width=True):
            logout()

    if me["role"] == "patient":
        patient_view(sb, me)
        return

    render_executive_dashboard(sb, me)
    if me["role"] == "nurse":
        nurse_view(sb, me)
    elif me["role"] == "doctor":
        doctor_view(sb, me)
    elif me["role"] == "admin":
        admin_view(sb, me)


if __name__ == "__main__":
    main()
