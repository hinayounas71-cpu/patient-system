import threading
import time
import datetime as dt
import html as _html
import urllib.parse
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from db import anon_client, service_client
import news2
from alerts import create_alert, escalate_pending

try:
    from telemetry_ui import render_pulse_stage as _external_pulse_stage
except Exception:
    _external_pulse_stage = None

st.set_page_config(
    page_title="CareLink OS — Patient Handling System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Clean Medical SaaS Styling (High-Contrast Labels & Cards) ----------
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            color: #0f172a;
        }
        header[data-testid="stHeader"] {
            background: rgba(248, 250, 252, 0.96) !important;
            border-bottom: 1px solid #e2e8f0;
        }
        .stApp {
            background: #f4f7fb !important;
            color: #0f172a !important;
        }
        .block-container {
            padding-top: 2.6rem !important;
            padding-bottom: 2.2rem !important;
            max-width: 1380px;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: #ffffff !important;
            border-right: 1px solid #e2e8f0 !important;
        }
        [data-testid="stSidebar"] * {
            color: #1e293b !important;
        }

        /* Fix Streamlit form labels, captions, and number inputs contrast */
        label, .stMarkdown label, [data-testid="stWidgetLabel"] p,
        [data-testid="stCaptionContainer"], .stCaption {
            color: #0f172a !important;
            opacity: 1 !important;
            font-weight: 600 !important;
        }
        div[data-testid="stForm"], div[data-testid="stDataFrame"] {
            background-color: #ffffff !important;
            border: 1px solid #dbe4ee !important;
            border-radius: 16px !important;
            padding: 14px 16px !important;
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.05);
        }
        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea,
        div[data-testid="stNumberInput"] input {
            background-color: #f8fafc !important;
            color: #0f172a !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 10px !important;
        }
        div[data-baseweb="select"] > div {
            background-color: #f8fafc !important;
            color: #0f172a !important;
            border-color: #cbd5e1 !important;
            border-radius: 10px !important;
        }

        /* Alerts & Info boxes readability */
        div[data-testid="stAlert"] {
            border-radius: 12px !important;
            border: 1px solid #cbd5e1 !important;
        }
        div[data-testid="stAlert"] * {
            color: #0f172a !important;
        }

        /* Top Banner (Reference #2 style) */
        .cl-banner {
            background: linear-gradient(95deg, #072227 0%, #0b4f4a 52%, #0f9d76 100%);
            color: #ffffff;
            border-radius: 18px;
            padding: 20px 26px;
            margin-bottom: 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            box-shadow: 0 12px 28px rgba(7, 34, 39, 0.16);
        }
        .cl-banner-title {
            font-size: 1.45rem;
            font-weight: 800;
            color: #ffffff !important;
            letter-spacing: -0.02em;
        }
        .cl-banner-sub {
            font-size: 0.88rem;
            color: #d1fae5 !important;
            margin-top: 4px;
        }
        .cl-chip {
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #ffffff !important;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            white-space: nowrap;
        }

        /* Cards & KPIs */
        .stat-box {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-top: 4px solid #0f9d76;
            border-radius: 16px;
            padding: 15px 18px;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
        }
        .stat-title {
            font-size: 0.72rem;
            font-weight: 700;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.07em;
        }
        .stat-num {
            font-size: 1.65rem;
            font-weight: 800;
            color: #0f172a;
            margin-top: 4px;
        }
        .stat-tag {
            display: inline-block;
            margin-top: 6px;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: #ecfdf5;
            color: #047857;
        }

        .section-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.05);
        }
        .section-card:empty {
            display: none;
        }
        .section-label {
            font-size: 1.02rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 10px;
        }

        /* Sidebar Brand */
        .carelink-brand {
            background: #f0fdf4;
            border: 1px solid #bbf7d0;
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
        }
        .carelink-mark {
            display: inline-block;
            background: #0f9d76;
            color: #ffffff !important;
            font-weight: 900;
            border-radius: 8px;
            padding: 2px 8px;
            margin-right: 8px;
        }
        .carelink-name {
            font-weight: 800;
            font-size: 1.05rem;
            color: #0f172a !important;
        }
        .carelink-tag {
            font-size: 0.76rem;
            color: #475569 !important;
            margin-top: 3px;
        }
        .sidebar-meta {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 11px 13px;
            margin-bottom: 12px;
            font-size: 0.82rem;
        }
        .role-pill {
            display: inline-block;
            margin-top: 6px;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: #dcfce7;
            color: #166534 !important;
        }

        /* Login Guide Card (Reference #2 right column) */
        .guide-card {
            background: #ffffff;
            border: 1px solid #dbe4ee;
            border-radius: 18px;
            padding: 22px 24px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
        }
        .guide-title {
            font-size: 1.25rem;
            font-weight: 800;
            color: #1d4ed8;
            background: #eff6ff;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 14px;
        }
        .guide-list {
            margin: 0;
            padding-left: 18px;
            color: #1e293b;
            line-height: 1.65;
            font-size: 0.92rem;
        }
        .guide-list li {
            margin-bottom: 8px;
        }

        /* Buttons & Tabs */
        .stButton > button, .stFormSubmitButton > button, [data-testid="stLinkButton"] > a {
            border-radius: 10px !important;
            font-weight: 700 !important;
            border: 1px solid #cbd5e1 !important;
            background: #ffffff !important;
            color: #0f172a !important;
        }
        .stFormSubmitButton > button, [data-testid="stLinkButton"] > a {
            background: #0f172a !important;
            color: #ffffff !important;
            border-color: #0f172a !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            margin-bottom: 10px;
        }
        .stTabs [data-baseweb="tab"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 6px 14px;
            font-weight: 700;
            color: #334155;
        }
        .stTabs [aria-selected="true"] {
            background: #0f9d76 !important;
            color: #ffffff !important;
            border-color: #0f9d76 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def banner(title, subtitle, chip="RLS Active"):
    st.markdown(
        f"""
        <div class="cl-banner">
            <div>
                <div class="cl-banner-title">{title}</div>
                <div class="cl-banner-sub">{subtitle}</div>
            </div>
            <div class="cl-chip">● {chip}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def stat_cards(cards):
    cols = st.columns(len(cards))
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
    key = "last_logged"
    if st.session_state.get(key) != patient_id:
        svc().table("audit_log").insert({
            "user_id": st.session_state.profile["id"],
            "patient_id": patient_id,
            "action": "opened patient record",
        }).execute()
        st.session_state[key] = patient_id


def staff_names(sb):
    rows = sb.table("staff_directory").select("id,full_name").execute().data
    return {r["id"]: r["full_name"] for r in rows}


def fmt_time(ts):
    return pd.to_datetime(ts).tz_convert("Asia/Karachi").strftime("%d %b %H:%M")


def build_whatsapp_link(patient, message_text):
    try:
        sb_admin = svc()
        doc_id = patient.get("doctor_id")
        if not doc_id:
            return None, None

        sched = sb_admin.table("doctor_schedule").select("*").eq("doctor_id", doc_id).execute().data
        target_doc_id = doc_id
        if sched and not sched[0].get("on_duty", True) and sched[0].get("backup_doctor_id"):
            target_doc_id = sched[0]["backup_doctor_id"]

        doc_rows = (
            sb_admin.table("users")
            .select("full_name,whatsapp_phone")
            .eq("id", target_doc_id)
            .execute()
            .data
        )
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


def build_vitals_figures(df, patient_name):
    ordered = df.sort_values("created_at").reset_index(drop=True)

    fig1 = go.Figure()
    fig1.add_trace(
        go.Scatter(
            x=ordered["Time"],
            y=ordered["Score"],
            mode="lines+markers",
            name="NEWS2 Score",
            line=dict(color="#0f9d76", width=3),
            marker=dict(size=7, color="#072227"),
            fill="tozeroy",
            fillcolor="rgba(15, 157, 118, 0.14)",
        )
    )
    fig1.add_hline(y=5, line_dash="dash", line_color="#dc2626", annotation_text="Unsafe (5)")
    fig1.update_layout(
        title=f"NEWS2 Risk Trend – {patient_name}",
        height=230,
        margin=dict(l=20, r=16, t=38, b=22),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a"),
    )

    latest = ordered.iloc[-1]
    labels = ["Breathing", "SpO2 (%)", "BP", "Pulse", "Temp (°C)"]
    values = [latest["Breathing"], latest["SpO2"], latest["BP"], latest["Pulse"], latest["Temp"]]
    colors = ["#0f9d76", "#0284c7", "#2563eb", "#d97706", "#dc2626"]

    fig2 = go.Figure()
    fig2.add_trace(
        go.Bar(
            x=labels,
            y=values,
            marker=dict(color=colors),
            text=values,
            textposition="outside",
        )
    )
    fig2.update_layout(
        title="Latest Vitals Snapshot",
        height=230,
        margin=dict(l=20, r=16, t=38, b=22),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a"),
    )
    return fig1, fig2


# ---------- LOGIN (Reference #2 style) ----------
def login_screen():
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
                display: none !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    banner(
        "🏥 Cloud-Based Patient Handling System with ACL & Datasets",
        "Enterprise Healthcare Telemetry • Deterministic NEWS2 Clinical Engine • Multi-Layer Row-Level Security (RLS)",
        chip="Zero-Trust Auth",
    )

    left, right = st.columns([1.05, 1.15], gap="large")
    with left:
        st.markdown('<div class="section-label">🔒 Secure Staff Authentication</div>', unsafe_allow_html=True)
        with st.form("login"):
            email = st.text_input("Institutional Email", placeholder="name@hospital.test")
            pw = st.text_input("Password", type="password", placeholder="Enter your password")
            ok = st.form_submit_button("Sign In to Clinical Portal", use_container_width=True)
        if ok:
            try:
                sb = anon_client()
                res = sb.auth.sign_in_with_password({"email": email, "password": pw})
                prof = sb.table("users").select("*").eq("id", res.user.id).execute().data
                if not prof or not prof[0].get("active"):
                    st.error("This account is not active.")
                    return
                st.session_state.sb = sb
                st.session_state.profile = prof[0]
                st.rerun()
            except Exception as e:
                st.error(f"Wrong email or password. ({e})")

    with right:
        st.markdown(
            """
            <div class="guide-card">
                <div class="guide-title">💎 System Security &amp; Evaluation Guide</div>
                <ul class="guide-list">
                    <li><b>Role-Based Access Control (RBAC):</b> Separate isolated views for Nurse, Doctor, Patient, and System Admin.</li>
                    <li><b>Database Row-Level Security (RLS):</b> Nurses only access assigned wards; Admins are blocked from viewing private clinical vitals/advice.</li>
                    <li><b>Automated NEWS2 Escalation:</b> High-risk vitals trigger instant doctor alerts and auto-escalate to backup doctors if unanswered.</li>
                    <li><b>Audit &amp; Evaluation:</b> Immutable audit logs track record opens, plus unit tests in Admin console.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )


def logout():
    for k in ["sb", "profile", "last_logged"]:
        st.session_state.pop(k, None)
    st.rerun()


# ---------- NURSE ----------
def nurse_view(sb, me):
    ward_name = me.get("ward") or "Ward"
    patients = sb.table("patients").select("*").order("bed_no").execute().data
    if not patients:
        st.info("No patients in your ward.")
        return

    open_al = sb.table("alerts").select("id").in_("status", ["sent", "moved", "unanswered"]).execute().data
    banner(
        f"Nurse Station – {me['full_name']}",
        f"{ward_name} • Real-Time NEWS2 Entry & Escalation Monitoring",
        chip="Live Roster",
    )
    stat_cards([
        ("Patients", len(patients), ward_name),
        ("Open Alerts", len(open_al), "Active Escalations"),
        ("Engine", "NEWS2", "Deterministic"),
    ])
    st.write("")

    labels = {f"Bed {p['bed_no']} – {p['full_name']}": p for p in patients}
    p = labels[st.selectbox("Select patient from roster", list(labels))]
    log_open(p["id"])

    left, right = st.columns([1, 1.3], gap="large")
    with left:
        st.markdown('<div class="section-card"><div class="section-label">Enter Checkup Result</div>', unsafe_allow_html=True)
        with st.form("checkup", clear_on_submit=True):
            rr = st.number_input("Breathing rate (per min)", 0, 80, 16)
            spo2 = st.number_input("Oxygen SpO2 (%)", 50, 100, 98)
            bp = st.number_input("Systolic BP (mmHg)", 40, 300, 120)
            pulse = st.number_input("Pulse (per min)", 20, 250, 72)
            temp = st.number_input("Temperature (°C)", 30.0, 45.0, 37.0, step=0.1)
            submit_checkup = st.form_submit_button("Save checkup", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        if submit_checkup:
            vals = dict(
                resp_rate=int(rr),
                spo2=int(spo2),
                systolic_bp=int(bp),
                pulse=int(pulse),
                temp=float(temp),
            )
            r = news2.check(vals)
            try:
                saved = (
                    sb.table("checkups")
                    .insert({
                        **vals,
                        "patient_id": p["id"],
                        "nurse_id": me["id"],
                        "total_score": r.total,
                        "max_single": r.max_single,
                        "is_unsafe": r.unsafe,
                    })
                    .execute()
                    .data[0]
                )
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

    telemetry_section(sb, p)


@st.fragment(run_every=10)
def live_panel(sb, p):
    st.markdown('<div class="section-card"><div class="section-label">Live Alert & Escalation Status</div>', unsafe_allow_html=True)
    al = (
        sb.table("alerts")
        .select("*")
        .eq("patient_id", p["id"])
        .order("sent_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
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
    else:
        st.caption("No active alerts for this patient.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-card"><div class="section-label">Doctor’s Advice</div>', unsafe_allow_html=True)
    adv = (
        sb.table("advice")
        .select("*")
        .eq("patient_id", p["id"])
        .order("created_at", desc=True)
        .limit(4)
        .execute()
        .data
    )
    names = staff_names(sb)
    if adv:
        for x in adv:
            st.info(f"**{names.get(x['doctor_id'], 'Doctor')}** ({fmt_time(x['created_at'])}): {x['advice_text']}")
    else:
        st.caption("No advice yet.")
    st.markdown("</div>", unsafe_allow_html=True)


@st.fragment(run_every=10)
def telemetry_section(sb, p):
    st.markdown('<div class="section-card"><div class="section-label">Telemetry & History</div>', unsafe_allow_html=True)
    df = show_checkups_compact(sb, p["id"], 8)
    if df is not None and not df.empty:
        fig1, fig2 = build_vitals_figures(df, p["full_name"])
        t_charts, t_table = st.tabs(["Charts (Trend + Snapshot)", "Checkup Table"])
        with t_charts:
            g1, g2 = st.columns(2)
            with g1:
                st.plotly_chart(fig1, use_container_width=True)
            with g2:
                st.plotly_chart(fig2, use_container_width=True)
        with t_table:
            st.dataframe(
                df[["Time", "Breathing", "SpO2", "BP", "Pulse", "Temp", "Score", "Status"]],
                hide_index=True,
                use_container_width=True,
                height=220,
            )
    st.markdown("</div>", unsafe_allow_html=True)


def show_checkups_compact(sb, patient_id, n=8):
    rows = (
        sb.table("checkups")
        .select("*")
        .eq("patient_id", patient_id)
        .order("created_at", desc=True)
        .limit(n)
        .execute()
        .data
    )
    if not rows:
        st.caption("No checkups yet.")
        return None
    df = pd.DataFrame(rows)
    df["Time"] = df["created_at"].apply(fmt_time)
    df = df.rename(
        columns={
            "resp_rate": "Breathing",
            "spo2": "SpO2",
            "systolic_bp": "BP",
            "pulse": "Pulse",
            "temp": "Temp",
            "total_score": "Score",
        }
    )
    df["Status"] = df["is_unsafe"].map({True: "UNSAFE", False: "safe"})
    return df


def show_checkups(sb, patient_id, n=15):
    df = show_checkups_compact(sb, patient_id, n)
    if df is None:
        return None
    st.dataframe(
        df[["Time", "Breathing", "SpO2", "BP", "Pulse", "Temp", "Score", "Status"]],
        hide_index=True,
        use_container_width=True,
    )
    return df


# ---------- DOCTOR ----------
def doctor_view(sb, me):
    sched = sb.table("doctor_schedule").select("*").eq("doctor_id", me["id"]).execute().data
    on_duty = sched[0]["on_duty"] if sched else True
    patients = sb.table("patients").select("*").order("ward").order("bed_no").execute().data
    open_rows = sb.table("alerts").select("*").in_("status", ["sent", "moved"]).execute().data

    banner(
        f"Doctor Workstation – {me['full_name']}",
        "Duty Control, Escalation Alerts, Vitals Analytics & Clinical Advice",
        chip="On Duty" if on_duty else "Off Duty (Backup Active)",
    )
    stat_cards([
        ("Duty Status", "On Duty" if on_duty else "Off Duty", "Shift Control"),
        ("Patients", len(patients), "Ward & Assigned"),
        ("Open Alerts", len(open_rows), "Needs Review"),
    ])
    st.write("")

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    new = st.toggle("I am on duty", value=on_duty)
    if new != on_duty:
        sb.rpc("set_my_duty", {"p_on_duty": new}).execute()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    alert_panel(sb, me)

    st.markdown('<div class="section-card"><div class="section-label">Assigned & Covering Patients</div>', unsafe_allow_html=True)
    if not patients:
        st.info("No patients available to you.")
        st.markdown("</div>", unsafe_allow_html=True)
        return
    labels = {}
    for p in patients:
        tag = "" if p["doctor_id"] == me["id"] else "  (covering)"
        labels[f"{p['ward']} Bed {p['bed_no']} – {p['full_name']}{tag}"] = p
    p = labels[st.selectbox("Select patient", list(labels))]
    st.markdown("</div>", unsafe_allow_html=True)
    log_open(p["id"])

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown(f"**{p['full_name']}**, age {p['age']} • {p['ward']} Bed {p['bed_no']}")
        df = show_checkups(sb, p["id"], 15)
        if df is not None and not df.empty:
            fig1, fig2 = build_vitals_figures(df, p["full_name"])
            g1, g2 = st.columns(2)
            with g1:
                st.plotly_chart(fig1, use_container_width=True)
            with g2:
                st.plotly_chart(fig2, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="section-card"><div class="section-label">Write Clinical Advice</div>', unsafe_allow_html=True)
        with st.form("advice", clear_on_submit=True):
            text = st.text_area("Advice for the nurse")
            go = st.form_submit_button("Send advice", use_container_width=True)
        if go and text.strip():
            try:
                sb.table("advice").insert({
                    "patient_id": p["id"],
                    "doctor_id": me["id"],
                    "advice_text": text.strip(),
                }).execute()
                st.success("Advice sent. The nurse can see it now.")
            except Exception:
                st.error("Not allowed.")
        names = staff_names(sb)
        adv = (
            sb.table("advice")
            .select("*")
            .eq("patient_id", p["id"])
            .order("created_at", desc=True)
            .limit(5)
            .execute()
            .data
        )
        for x in adv:
            st.info(f"**{names.get(x['doctor_id'], 'Doctor')}** ({fmt_time(x['created_at'])}): {x['advice_text']}")
        st.markdown("</div>", unsafe_allow_html=True)


@st.fragment(run_every=10)
def alert_panel(sb, me):
    st.markdown('<div class="section-card"><div class="section-label">🔔 Open Alerts</div>', unsafe_allow_html=True)
    rows = sb.table("alerts").select("*").in_("status", ["sent", "moved"]).order("sent_at", desc=True).execute().data
    if not rows:
        st.success("No open alerts.")
        st.markdown("</div>", unsafe_allow_html=True)
        return
    names = staff_names(sb)
    for a in rows:
        extra = ""
        if a["original_doctor_id"] != me["id"]:
            extra = f"  (covering for {names.get(a['original_doctor_id'], 'doctor')})"
        c1, c2 = st.columns([5, 1])
        c1.error(f"{a['message']}{extra} · {fmt_time(a['sent_at'])}")
        if c2.button("OK, seen", key=f"seen_{a['id']}"):
            sb.table("alerts").update({
                "status": "seen",
                "seen_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }).eq("id", a["id"]).execute()
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ---------- ADMIN ----------
def admin_view(sb, me):
    banner(
        "Administrator Console",
        "Staff Accounts, WhatsApp Numbers, Patients, Backup Schedules & Audit Log",
        chip="Zero-Trust ACL",
    )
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
        users_df = pd.DataFrame(users)
        if not users_df.empty:
            q = st.text_input("Search staff by name, role, or ward", placeholder="e.g. Dr., Ward A, nurse")
            filtered = users_df
            if q.strip():
                ql = q.strip().lower()
                filtered = users_df[
                    users_df["full_name"].fillna("").str.lower().str.contains(ql)
                    | users_df["role"].fillna("").str.lower().str.contains(ql)
                    | users_df["ward"].fillna("").str.lower().str.contains(ql)
                ]
            view_cols = [c for c in ["full_name", "role", "ward", "whatsapp_phone", "active"] if c in filtered.columns]
            st.dataframe(filtered[view_cols], hide_index=True, use_container_width=True)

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
                admin.table("users").insert({
                    "id": res.user.id,
                    "full_name": name,
                    "role": role,
                    "ward": ward or None,
                    "active": True,
                }).execute()
                if role == "doctor":
                    admin.table("doctor_schedule").insert({"doctor_id": res.user.id}).execute()
                st.success("User created.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not create user: {e}")

        st.markdown("##### WhatsApp alert / deactivate")
        if users:
            m = {u["full_name"]: u for u in users}
            who = m[st.selectbox("User", list(m))]
            wa_phone = st.text_input(
                "WhatsApp number (with country code, e.g. 923160725133)",
                value=who.get("whatsapp_phone") or "",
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
        pats = (
            sb.table("patients")
            .select("ward,bed_no,full_name,age,doctor_id,nurse_id")
            .order("ward")
            .order("bed_no")
            .execute()
            .data
        )
        names = staff_names(sb)
        df = pd.DataFrame(pats)
        if not df.empty:
            df["doctor"] = df["doctor_id"].map(names)
            df["nurse"] = df["nurse_id"].map(names)
            st.dataframe(df.drop(columns=["doctor_id", "nurse_id"]), hide_index=True, use_container_width=True)
        st.markdown("##### Register patient")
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
                sb.table("patients").insert({
                    "full_name": pn,
                    "age": int(age),
                    "ward": ward,
                    "bed_no": int(bed),
                    "doctor_id": docs[doc],
                    "nurse_id": nurses.get(nur),
                }).execute()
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
            pick = c[1].selectbox("Backup", opts, index=idx, key=f"b_{s['doctor_id']}", label_visibility="collapsed")
            c[2].write("On duty" if s["on_duty"] else "OFF duty")
            if c[3].button("Save", key=f"sv_{s['doctor_id']}"):
                sb.table("doctor_schedule").update({"backup_doctor_id": others[pick]}).eq("doctor_id", s["doctor_id"]).execute()
                st.success("Backup doctor saved.")

    with t4:
        names = staff_names(sb)
        logs = sb.table("audit_log").select("*").order("created_at", desc=True).limit(200).execute().data
        if logs:
            pats = {p["id"]: f"{p['ward']} Bed {p['bed_no']}" for p in sb.table("patients").select("id,ward,bed_no").execute().data}
            df = pd.DataFrame(logs)
            df["Time"] = df["created_at"].apply(fmt_time)
            df["User"] = df["user_id"].map(names)
            df["Patient"] = df["patient_id"].map(pats)
            st.dataframe(df[["Time", "User", "Patient", "action"]], hide_index=True, use_container_width=True)
        else:
            st.caption("No entries yet.")


# ---------- PATIENT ----------
def patient_view(sb, me):
    banner(
        f"Patient Portal – {me['full_name']}",
        "Personal Ward Allocation, Vitals History & Doctor Advice",
        chip="Read-Only Access",
    )
    pats = sb.table("patients").select("*").execute().data
    if not pats:
        st.info("No patient profile linked yet.")
        return
    p = pats[0]
    stat_cards([
        ("Ward", p.get("ward") or "-", "Assigned Unit"),
        ("Bed No", p.get("bed_no") or "-", "Current Bed"),
        ("Portal", "Active", "Self-Scoped RLS"),
    ])
    st.write("")

    adv = sb.table("advice").select("*").eq("patient_id", p["id"]).order("created_at", desc=True).limit(10).execute().data
    st.markdown('<div class="section-card"><div class="section-label">Doctor’s Advice</div>', unsafe_allow_html=True)
    if adv:
        for x in adv:
            st.info(f"**{fmt_time(x['created_at'])}**: {x['advice_text']}")
    else:
        st.caption("No advice recorded yet.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-card"><div class="section-label">My Checkup History</div>', unsafe_allow_html=True)
    df = show_checkups(sb, p["id"], 15)
    if df is not None and not df.empty:
        fig1, fig2 = build_vitals_figures(df, p["full_name"])
        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(fig1, use_container_width=True)
        with g2:
            st.plotly_chart(fig2, use_container_width=True)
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
        st.markdown(
            f"""
            <div class="sidebar-meta">
                <div style="font-size:0.68rem;letter-spacing:0.08em;color:#64748b;font-weight:700;">
                    {"SIGNED-IN PATIENT" if me["role"] == "patient" else "SIGNED-IN STAFF MEMBER"}
                </div>
                <div style="font-weight:800;font-size:0.96rem;color:#0f172a;margin-top:4px;">
                    {me['full_name']}
                </div>
                <div class="role-pill">{me['role'].title()} workspace</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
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
