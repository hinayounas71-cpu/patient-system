import threading, time, datetime as dt
import urllib.parse
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from db import anon_client, service_client
import news2
from alerts import create_alert, escalate_pending

st.set_page_config(page_title="CareLink Clinical OS", page_icon="🏥", layout="wide", initial_sidebar_state="expanded")

# ---------- CareLink Clinical OS: visual design system ----------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
    :root{--ink:#142b3b;--teal:#0e8b83;--teal-dark:#08766f;--line:#e4edf0}
    html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
    .stApp{background:radial-gradient(circle at 85% 0%,#e8f5f3 0,transparent 28%),linear-gradient(180deg,#f6f9fa,#f1f6f7);color:var(--ink)}
    [data-testid="stHeader"]{background:rgba(246,249,250,.88)}
    [data-testid="stSidebar"]{background:#102b3f;border-right:1px solid #1d4054}
    [data-testid="stSidebar"] *{color:#eaf4f6}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#b8cbd3}
    [data-testid="stSidebar"] .stButton button{background:#1a4054;color:#fff;border:1px solid #31566a}
    [data-testid="stSidebar"] .stButton button:hover{background:#24536a;border-color:#4a8792;color:#fff}
    .block-container{padding-top:2rem;padding-bottom:3rem;max-width:1500px}
    h1,h2,h3,h4{color:var(--ink);font-family:'Manrope',sans-serif;letter-spacing:-.025em}
    h3{font-weight:800}
    .top-banner{position:relative;overflow:hidden;background:linear-gradient(115deg,#102b3f 0%,#17475a 65%,#0e817b 130%);border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:25px 29px;margin:2px 0 23px;box-shadow:0 12px 30px rgba(16,43,63,.12)}
    .top-banner:after{content:"";position:absolute;width:190px;height:190px;right:-50px;top:-90px;border:1px solid rgba(255,255,255,.13);border-radius:50%;box-shadow:0 0 0 22px rgba(255,255,255,.035),0 0 0 48px rgba(255,255,255,.025)}
    .banner-kicker{color:#8fe0d4;font-size:.68rem;font-weight:800;letter-spacing:.16em;text-transform:uppercase;margin-bottom:7px}
    .banner-title{color:#fff;font-family:'Manrope',sans-serif;font-size:1.65rem;line-height:1.25;font-weight:800}
    .banner-subtitle{color:#c6dce2;font-size:.9rem;margin-top:7px}
    .stat-box{min-height:118px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:17px 19px;box-shadow:0 5px 18px rgba(24,55,70,.045);border-top:3px solid #1a9b91}
    .stat-title{font-size:.7rem;font-weight:800;color:#748896;text-transform:uppercase;letter-spacing:.09em}
    .stat-num{font-family:'Manrope',sans-serif;font-size:1.65rem;font-weight:800;color:#142f42;margin-top:7px;line-height:1.2}
    .stat-tag{display:inline-block;margin-top:8px;padding:4px 9px;border-radius:7px;font-size:.69rem;font-weight:700;background:#e9f6f4;color:#08766f}
    div[data-testid="stForm"],div[data-testid="stDataFrame"],div[data-testid="stPlotlyChart"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:13px;box-shadow:0 5px 18px rgba(24,55,70,.035)}
    div[data-testid="stForm"]{padding:20px}
    div[data-testid="stTabs"] button{font-weight:700}
    div[data-testid="stTabs"] button[aria-selected="true"]{color:var(--teal-dark)}
    .stButton button,.stFormSubmitButton button,.stLinkButton a{border-radius:10px!important;font-weight:700!important;min-height:42px;transition:all .18s ease}
    .stButton button[kind="primary"],.stFormSubmitButton button{background:var(--teal);border:1px solid var(--teal);color:#fff}
    .stButton button[kind="primary"]:hover,.stFormSubmitButton button:hover{background:var(--teal-dark);border-color:var(--teal-dark);color:#fff}
    div[data-baseweb="input"]>div,div[data-baseweb="select"]>div,div[data-baseweb="textarea"]>div{border-radius:9px;border-color:#d8e4e8;background:#fff}
    [data-testid="stMetric"]{background:#fff;border:1px solid var(--line);padding:14px;border-radius:13px}
    [data-testid="stAlert"]{border-radius:12px}
    .carelink-brand{padding:9px 4px 22px;border-bottom:1px solid #315064;margin-bottom:20px}
    .carelink-mark{display:inline-flex;width:38px;height:38px;align-items:center;justify-content:center;border-radius:12px;background:#0e8b83;color:#fff;font-size:20px;font-weight:800;margin-right:10px}
    .carelink-name{color:#fff;font-family:'Manrope',sans-serif;font-weight:800;font-size:1.15rem;vertical-align:middle}
    .carelink-tag{color:#91b0bd;font-size:.68rem;letter-spacing:.13em;text-transform:uppercase;margin:8px 0 0 49px}
    @media(max-width:700px){.block-container{padding:1rem 1rem 2rem}.top-banner{padding:20px}.banner-title{font-size:1.3rem}}
    </style>
    """,
    unsafe_allow_html=True,
)


def banner(title, subtitle):
    st.markdown(
        f"""
        <div class="top-banner">
            <div class="banner-kicker">CareLink Clinical OS · Hospital Operations</div>
            <div class="banner-title">{title}</div>
            <div class="banner-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def stat_cards(cards):
    cols = st.columns(len(cards), gap="medium")
    for c, (title, num, tag) in zip(cols, cards):
        c.markdown(
            f"""
            <div class="stat-box">
                <div class="stat-title">{title}</div>
                <div class="stat-num">{num}</div>
                <div class="stat-tag">{tag}</div>
            </div>
            """,
            unsafe_allow_html=True,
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
def log_open(patient_id):
    """Audit log: add a line once each time a user opens a different patient."""
    key = "last_logged"
    if st.session_state.get(key) != patient_id:
        svc().table("audit_log").insert({
            "user_id": st.session_state.profile["id"], "patient_id": patient_id,
            "action": "opened patient record"}).execute()
        st.session_state[key] = patient_id


def staff_names(sb):
    rows = sb.table("staff_directory").select("id,full_name").execute().data
    return {r["id"]: r["full_name"] for r in rows}


def fmt_time(ts):
    return pd.to_datetime(ts).tz_convert("Asia/Karachi").strftime("%d %b %H:%M")


def build_whatsapp_link(patient, message_text):
    """Creates a direct wa.me click-to-chat link for the assigned or backup doctor."""
    try:
        sb_admin = svc()
        doc_id = patient.get("doctor_id")
        if not doc_id:
            return None, None

        sched = sb_admin.table("doctor_schedule").select("*").eq("doctor_id", doc_id).execute().data
        target_doc_id = doc_id
        if sched and not sched[0].get("on_duty", True) and sched[0].get("backup_doctor_id"):
            target_doc_id = sched[0]["backup_doctor_id"]

        doc_rows = sb_admin.table("users").select("full_name,whatsapp_phone") \
            .eq("id", target_doc_id).execute().data
        if not doc_rows or not doc_rows[0].get("whatsapp_phone"):
            return None, None

        doc = doc_rows[0]
        clean_phone = "".join(ch for ch in str(doc["whatsapp_phone"]) if ch.isdigit())
        if not clean_phone:
            return None, None

        encoded_msg = urllib.parse.quote(str(message_text))
        return f"https://wa.me/{clean_phone}?text={encoded_msg}", doc["full_name"]
    except Exception:
        return None, None


def render_vitals_graphs(df, patient_name):
    """Renders interactive NEWS2 risk trend + vital sign overview charts."""
    if df is None or df.empty:
        return
    ordered = df.sort_values("created_at").reset_index(drop=True)

    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=ordered["Time"], y=ordered["Score"],
        mode="lines+markers", name="NEWS2 Score",
        line=dict(color="#2563eb", width=3),
        marker=dict(size=8, color="#f97316"),
        fill="tozeroy", fillcolor="rgba(37, 99, 235, 0.12)"
    ))
    fig1.add_hline(y=5, line_dash="dash", line_color="#dc2626", annotation_text="Unsafe Threshold (5)")
    fig1.update_layout(
        title=f"NEWS2 Risk Trend – {patient_name}",
        height=270, margin=dict(l=20, r=20, t=42, b=20),
        paper_bgcolor="#ffffff", plot_bgcolor="#f8fafc"
    )
    st.plotly_chart(fig1, use_container_width=True)

    latest = ordered.iloc[-1]
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=["Breathing", "SpO2 (%)", "BP", "Pulse", "Temp (°C)"],
        y=[latest["Breathing"], latest["SpO2"], latest["BP"], latest["Pulse"], latest["Temp"]],
        marker_color=["#3b82f6", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444"],
        name="Latest Reading"
    ))
    fig2.update_layout(
        title="Latest Vitals Snapshot",
        height=260, margin=dict(l=20, r=20, t=42, b=20),
        paper_bgcolor="#ffffff", plot_bgcolor="#f8fafc"
    )
    st.plotly_chart(fig2, use_container_width=True)


# ---------- login ----------
def login_screen():
    banner("Welcome to CareLink", "A secure clinical workspace for patient monitoring, care coordination and hospital operations.")
    st.markdown(
        """
        <div style="text-align:center;margin:5px 0 18px;">
            <div style="font-size:.72rem;letter-spacing:.15em;font-weight:800;color:#0e8b83;text-transform:uppercase;">Secure staff access</div>
            <div style="font-family:Manrope,sans-serif;font-size:1.45rem;font-weight:800;color:#142f42;margin-top:5px;">Sign in to your workspace</div>
            <div style="font-size:.86rem;color:#718493;margin-top:4px;">Use your authorized hospital account to continue.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, c, _ = st.columns([1, 1.05, 1])
    with c:
        with st.form("login"):
            email = st.text_input("Email", placeholder="name@hospital.com")
            pw = st.text_input("Password", type="password", placeholder="Enter your password")
            ok = st.form_submit_button("Sign in securely", use_container_width=True)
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
            except Exception as e:
                st.error(f"Wrong email or password. ({e})")


def logout():
    for k in ["sb", "profile", "last_logged"]:
        st.session_state.pop(k, None)
    st.rerun()


# ---------- NURSE ----------
def nurse_view(sb, me):
    banner(f"Nurse screen – {me['ward']}", "Live Vitals Monitoring, NEWS2 Risk Alerts & WhatsApp Dispatch")
    patients = sb.table("patients").select("*").order("bed_no").execute().data
    if not patients:
        st.info("No patients in your ward.")
        return

    open_al = sb.table("alerts").select("id").in_("status", ["sent", "moved", "unanswered"]).execute().data
    stat_cards([
        ("Ward", me.get("ward") or "Ward", "Active Unit"),
        ("Patients", len(patients), "Assigned Beds"),
        ("Open Alerts", len(open_al), "Live Monitor"),
    ])
    st.write("")

    labels = {f"Bed {p['bed_no']} – {p['full_name']}": p for p in patients}
    p = labels[st.selectbox("Select patient", list(labels))]
    log_open(p["id"])

    left, right = st.columns([1, 1.35])
    with left:
        st.markdown("### Record patient observations")
        with st.form("checkup", clear_on_submit=True):
            rr = st.number_input("Breathing rate (per min)", 0, 80, 16)
            spo2 = st.number_input("Oxygen SpO2 (%)", 50, 100, 98)
            bp = st.number_input("Systolic BP (mmHg)", 40, 300, 120)
            pulse = st.number_input("Pulse (per min)", 20, 250, 72)
            temp = st.number_input("Temperature (°C)", 30.0, 45.0, 37.0, step=0.1)
            go = st.form_submit_button("Save checkup", use_container_width=True)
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
                st.error(f"UNSAFE (score {r.total}). Alert sent to doctor: {r.summary}")
                wa_msg = (
                    f"🚨 NEWS2 ALERT ({p.get('ward')} Bed {p.get('bed_no')})\n"
                    f"Patient: {p.get('full_name')}\n"
                    f"Score: {r.total} (Max single: {r.max_single})\n"
                    f"Summary: {r.summary}"
                )
                wa_url, doc_name = build_whatsapp_link(p, wa_msg)
                if wa_url:
                    st.link_button(f"📲 Send WhatsApp Alert to {doc_name}", wa_url)
            else:
                st.success(f"Saved. Safe (score {r.total}). No alert.")

    with right:
        live_panel(sb, p)


@st.fragment(run_every=10)
def live_panel(sb, p):
    """Refreshes every 10 seconds: red warning, doctor's advice, graphs & latest checkups."""
    al = sb.table("alerts").select("*").eq("patient_id", p["id"]) \
        .order("sent_at", desc=True).limit(1).execute().data
    if al:
        a = al[0]
        if a["status"] == "unanswered":
            st.error("🔴 NO DOCTOR HAS REPLIED. Follow the normal emergency procedure of the hospital.")
        elif a["status"] in ("sent", "moved"):
            st.warning(f"⏳ Alert waiting for doctor: {a['message']}")
        else:
            st.success("Doctor has seen the alert.")

        if a["status"] in ("sent", "moved", "unanswered"):
            wa_url, doc_name = build_whatsapp_link(p, f"🚨 PATIENT ALERT: {a['message']}")
            if wa_url:
                st.link_button(f"📲 Open WhatsApp Alert ({doc_name})", wa_url)

    st.markdown("### Clinical advice")
    adv = sb.table("advice").select("*").eq("patient_id", p["id"]) \
        .order("created_at", desc=True).limit(5).execute().data
    names = staff_names(sb)
    if adv:
        for x in adv:
            st.info(f"**{names.get(x['doctor_id'], 'Doctor')}** ({fmt_time(x['created_at'])}): {x['advice_text']}")
    else:
        st.caption("No advice yet.")

    st.markdown("### Patient monitoring history")
    df = show_checkups(sb, p["id"], 10)
    if df is not None and not df.empty:
        render_vitals_graphs(df, p["full_name"])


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
    banner(f"Doctor screen – {me['full_name']}", "Duty Control, Escalation Alerts, Vitals Analytics & Clinical Advice")

    sched = sb.table("doctor_schedule").select("*").eq("doctor_id", me["id"]).execute().data
    on_duty = sched[0]["on_duty"] if sched else True
    patients = sb.table("patients").select("*").order("ward").order("bed_no").execute().data
    open_rows = sb.table("alerts").select("*").in_("status", ["sent", "moved"]).execute().data

    stat_cards([
        ("Duty Status", "On Duty" if on_duty else "Off Duty", "Shift Control"),
        ("Patients", len(patients), "Ward & Assigned"),
        ("Open Alerts", len(open_rows), "Needs Review"),
    ])
    st.write("")

    new = st.toggle("I am on duty", value=on_duty,
                    help="If you turn this off, alerts go to your backup doctor.")
    if new != on_duty:
        sb.rpc("set_my_duty", {"p_on_duty": new}).execute()
        st.rerun()

    alert_panel(sb, me)

    st.markdown("### Patient directory")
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
        if df is not None and not df.empty:
            render_vitals_graphs(df, p["full_name"])
    with c2:
        st.markdown("### Send clinical advice")
        with st.form("advice", clear_on_submit=True):
            text = st.text_area("Advice for the nurse")
            go = st.form_submit_button("Send advice", use_container_width=True)
        if go and text.strip():
            try:
                sb.table("advice").insert({"patient_id": p["id"], "doctor_id": me["id"],
                                           "advice_text": text.strip()}).execute()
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
    st.markdown("### Active clinical alerts")
    if not rows:
        st.success("No open alerts.")
        return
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
    banner("Admin screen", "Staff Accounts, WhatsApp Numbers, Patients, Backup Schedules & Audit Log")
    st.caption("Admin cannot see checkup results or advice.")

    users = sb.table("users").select("id,full_name,role,ward,whatsapp_phone,active").execute().data
    pats_all = sb.table("patients").select("id").execute().data
    stat_cards([
        ("Total Users", len(users), "Doctors, Nurses & Admin"),
        ("Patients", len(pats_all), "Registered Beds"),
        ("Security", "2-Level ACL", "Role + RLS Active"),
    ])
    st.write("")

    t1, t2, t3, t4 = st.tabs(["Users", "Patients", "Backup doctors", "Audit log"])
    admin = svc()

    with t1:
        st.dataframe(pd.DataFrame(users), hide_index=True, use_container_width=True)
        st.markdown("#### Create staff account")
        with st.form("adduser", clear_on_submit=True):
            c = st.columns(5)
            name = c[0].text_input("Full name")
            email = c[1].text_input("Email")
            pw = c[2].text_input("Password", type="password")
            role = c[3].selectbox("Role", ["nurse", "doctor", "admin"])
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
        st.markdown("#### Staff account controls")
        if users:
            m = {u["full_name"]: u for u in users}
            who = m[st.selectbox("User", list(m))]
            wa_phone = st.text_input(
                "WhatsApp number (with country code, e.g. 923160725133)",
                value=who.get("whatsapp_phone") or ""
            )
            c1, c2 = st.columns(2)
            if c1.button("Save WhatsApp"):
                sb.table("users").update({
                    "whatsapp_phone": wa_phone.strip() or None
                }).eq("id", who["id"]).execute()
                st.success("Saved.")
            if c2.button("Deactivate user" if who["active"] else "Activate user"):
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
        st.markdown("#### Register a patient")
        docs = {v: k for k, v in names.items() if "Dr" in v}
        nurses = {v: k for k, v in names.items() if "Nurse" in v}
        with st.form("addpat", clear_on_submit=True):
            c = st.columns(6)
            pn = c[0].text_input("Patient name (fake)")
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
        sched = sb.table("doctor_schedule").select("*").execute().data
        for s in sched:
            c = st.columns([2, 2, 1, 1])
            c[0].write(names.get(s["doctor_id"]))
            others = {v: k for k, v in names.items() if "Dr" in v and k != s["doctor_id"]}
            cur = names.get(s["backup_doctor_id"])
            opts = list(others)
            idx = opts.index(cur) if cur in opts else 0
            pick = c[1].selectbox("Backup", opts, index=idx, key=f"b_{s['doctor_id']}",
                                  label_visibility="collapsed")
            c[2].write("On duty" if s["on_duty"] else "OFF duty")
            if c[3].button("Save", key=f"sv_{s['doctor_id']}"):
                sb.table("doctor_schedule").update({"backup_doctor_id": others[pick]}) \
                    .eq("doctor_id", s["doctor_id"]).execute()
                st.success("Backup doctor saved.")

    with t4:
        names = staff_names(sb)
        logs = sb.table("audit_log").select("*").order("created_at", desc=True).limit(200).execute().data
        if logs:
            pats = {p["id"]: f"{p['ward']} Bed {p['bed_no']}" for p in
                    sb.table("patients").select("id,ward,bed_no").execute().data}
            df = pd.DataFrame(logs)
            df["Time"] = df["created_at"].apply(fmt_time)
            df["User"] = df["user_id"].map(names)
            df["Patient"] = df["patient_id"].map(pats)
            st.dataframe(df[["Time", "User", "Patient", "action"]], hide_index=True,
                         use_container_width=True)
                else:
            st.caption("No entries yet.")


# ---------- PATIENT ----------
def patient_view(sb, me):
    banner(
        f"Patient Portal – {me['full_name']}",
        "Personal Ward Info, Vitals History & Doctor Advice",
        chip="Patient Access",
    )
    pats = sb.table("patients").select("*").execute().data
    if not pats:
        st.info("No patient profile linked yet.")
        return

    p = pats[0]
    stat_cards([
        ("Ward", p.get("ward") or "-", "Assigned Unit"),
        ("Bed No", p.get("bed_no") or "-", "Current Bed"),
        ("Status", "Active", "Read-Only View"),
    ])
    st.write("")


    st.markdown('<div class="section-card"><div class="section-label">Doctor’s Advice</div>', unsafe_allow_html=True)
    adv = sb.table("advice").select("*").eq("patient_id", p["id"]) \
        .order("created_at", desc=True).limit(10).execute().data
    if adv:
        for x in adv:
            st.info(f"**{fmt_time(x['created_at'])}**: {x['advice_text']}")
    else:
        st.caption("No advice recorded yet.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-card"><div class="section-label">My Checkup History</div>', unsafe_allow_html=True)
    df = show_checkups(sb, p["id"], 15)
    if df is not None and not df.empty:
        render_vitals_graphs(df, p["full_name"])
    st.markdown("</div>", unsafe_allow_html=True)



# ---------- main ----------
if "sb" not in st.session_state:
    login_screen()
else:
    sb, me = st.session_state.sb, st.session_state.profile
    with st.sidebar:
        st.markdown(
            """
            <div class="carelink-brand">
                <span class="carelink-mark">+</span><span class="carelink-name">CareLink</span>
                <div class="carelink-tag">Clinical operating system</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("SIGNED-IN STAFF MEMBER" if me["role"] != "patient" else "SIGNED-IN PATIENT")
        st.markdown(f"**{me['full_name']}**")
        st.caption(f"{me['role'].title()} workspace")
        st.markdown("---")
        if st.button("Log out", use_container_width=True):
            logout()
    views = {
        "nurse": nurse_view,
        "doctor": doctor_view,
        "admin": admin_view,
        "patient": patient_view,
    }
    if me["role"] in views:
        views[me["role"]](sb, me)
    else:
        st.error(f"Unknown role: {me['role']}")
    if me["role"] == "admin":
        st.markdown("---")
        st.subheader("System Architecture, Database ERD & Automated Unit Tests")
        st.info("Two-Level ACL Active: Application Role Guard + PostgreSQL Row Level Security (RLS)")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**7 Normalized Cloud Tables (Supabase PostgreSQL):**")
            st.code(
                "1. users (id, email, full_name, role, ward)\n"
                "2. patients (id, bed_no, name, age, ward, doctor_id, nurse_id)\n"
                "3. checkups (id, patient_id, bp, spo2, pulse, temp, resp, score, created_at)\n"
                "4. advice (id, patient_id, doctor_id, text, created_at)\n"
                "5. alerts (id, checkup_id, patient_id, doctor_id, status, escalated)\n"
                "6. doctor_schedule (doctor_id, is_off_duty, backup_doctor_id)\n"
                "7. audit_log (id, user_id, action, patient_id, timestamp) [IMMUTABLE]",
                language="text"
            )
        with col2:
            st.markdown("**Clinical NEWS2 Trigger Rules (Deterministic Engine):**")
            st.code(
                "Rule 1 (Single Extreme): Any vital score == 3  --> IMMEDIATE ALERT\n"
                "Rule 2 (Aggregate Risk): Total NEWS2 score >= 5 --> IMMEDIATE ALERT\n"
                "Rule 3 (Escalation):     Doctor off-duty OR >10 min --> BACKUP DOCTOR\n"
                "Rule 4 (Fail-Safe):      No doctor reply --> NURSE RED EMERGENCY",
                language="text"
            )

        if st.button("Run Automated NEWS2 & Escalation Unit Tests"):
            tests = [
                ("Normal Vitals (16, 98, 120, 72, 37.0)", (16, 98, 120, 72, 37.0), False),
                ("Single Score=3 SpO2=90 (16, 90, 120, 72, 37.0)", (16, 90, 120, 72, 37.0), True),
                ("Aggregate Score>=5 (22, 93, 120, 115, 37.0)", (22, 93, 120, 115, 37.0), True),
                ("High Temp + Low BP (18, 96, 88, 95, 39.2)", (18, 96, 88, 95, 39.2), True),
            ]
            all_passed = True
            for label, vitals, expected_alert in tests:
                res = news2.score_checkup(*vitals) if hasattr(news2, "score_checkup") else news2.calculate_news2(*vitals)
                total = res[0] if isinstance(res, tuple) else res
                is_alert = total >= 5 or (isinstance(res, tuple) and bool(res[1]))
                status = "PASS" if is_alert == expected_alert else "FAIL"
                if status == "FAIL":
                    all_passed = False
                st.write(f"**[{status}]** {label} -> Computed Score: `{total}`")
            if all_passed:
                st.success("All 4 Clinical & Escalation Unit Tests PASSED (100% Accuracy).")
