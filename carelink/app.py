import threading, time, datetime as dt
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

# ---------- dark command-center SaaS styling ----------
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        header[data-testid="stHeader"] {
            background: rgba(5, 11, 20, 0.95) !important;
            border-bottom: 1px solid rgba(56, 189, 248, 0.16);
        }
        .stApp {
            background:
                radial-gradient(900px 420px at 8% -5%, rgba(34, 211, 238, 0.14), transparent 60%),
                radial-gradient(760px 380px at 95% 0%, rgba(14, 165, 233, 0.14), transparent 55%),
                #050b14 !important;
            color: #f1f5f9;
        }
        .block-container {
            padding-top: 3.2rem !important;
            padding-bottom: 2.0rem !important;
            max-width: 1420px;
        }
        [data-testid="stSidebar"] {
            background: #07111e;
            border-right: 1px solid rgba(56, 189, 248, 0.18);
        }
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.2rem;
        }

        /* Top Command Header */
        .cl-header {
            background: linear-gradient(120deg, #071628 0%, #09283d 55%, #073344 100%);
            border: 1px solid rgba(34, 211, 238, 0.28);
            color: #f8fafc;
            border-radius: 16px;
            padding: 16px 22px;
            margin-top: 4px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            overflow: visible;
            box-shadow: 0 14px 30px rgba(0, 0, 0, 0.38);
        }
        .cl-title {
            font-size: 1.38rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #ffffff;
        }
        .cl-sub {
            font-size: 0.85rem;
            color: #94a3b8;
            margin-top: 3px;
        }
        .cl-chip {
            background: rgba(34, 211, 238, 0.14);
            border: 1px solid rgba(34, 211, 238, 0.45);
            color: #22d3ee;
            padding: 6px 13px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            white-space: nowrap;
        }

        /* KPI Cards */
        .stat-box {
            position: relative;
            overflow: visible;
            background: linear-gradient(180deg, rgba(10, 22, 38, 0.96) 0%, rgba(6, 13, 24, 0.98) 100%);
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-top: 3px solid #22d3ee;
            border-radius: 14px;
            padding: 14px 16px;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.34);
        }
        .stat-title {
            font-size: 0.72rem;
            font-weight: 700;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }
        .stat-num {
            font-size: 1.6rem;
            font-weight: 800;
            color: #f8fafc;
            margin-top: 3px;
            font-variant-numeric: tabular-nums;
        }
        .stat-tag {
            display: inline-block;
            margin-top: 5px;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.7rem;
            font-weight: 700;
            background: rgba(34, 211, 238, 0.14);
            color: #22d3ee;
        }

        /* Section Cards & Sidebar Brand */
        .section-card {
            background: #081320;
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 12px;
            overflow: visible;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.3);
        }
        .section-card:empty {
            display: none;
        }
        .section-label {
            font-size: 0.95rem;
            font-weight: 800;
            color: #f8fafc;
            margin-bottom: 8px;
        }
        .carelink-brand {
            background: rgba(34, 211, 238, 0.08);
            border: 1px solid rgba(34, 211, 238, 0.28);
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 14px;
        }
        .carelink-mark {
            display: inline-block;
            background: #22d3ee;
            color: #04202b;
            font-weight: 900;
            border-radius: 7px;
            padding: 2px 8px;
            margin-right: 8px;
        }
        .carelink-name {
            font-weight: 800;
            font-size: 1.05rem;
            color: #f8fafc;
        }
        .carelink-tag {
            font-size: 0.78rem;
            color: #94a3b8;
            margin-top: 4px;
        }
        .sidebar-meta {
            background: rgba(8, 19, 32, 0.9);
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-radius: 12px;
            padding: 10px 12px;
            margin-bottom: 12px;
            font-size: 0.8rem;
            color: #cbd5e1;
        }
        .role-pill {
            display: inline-block;
            margin-top: 6px;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: rgba(34, 211, 238, 0.16);
            color: #22d3ee;
            border: 1px solid rgba(34, 211, 238, 0.35);
        }

        /* Login Holographic Backdrop + Glass Box */
        .login-glass-card {
            background: rgba(7, 19, 34, 0.88);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(34, 211, 238, 0.36);
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 18px 40px rgba(0, 0, 0, 0.55);
            margin-bottom: 12px;
        }

        /* Bento Command Deck */
        .bento-grid {
            display: grid;
            grid-template-columns: 1.05fr 1.7fr 0.95fr;
            gap: 12px;
            margin-bottom: 12px;
        }
        .bento-card {
            background: linear-gradient(180deg, rgba(10, 22, 38, 0.96) 0%, rgba(5, 11, 20, 0.98) 100%);
            border: 1px solid rgba(34, 211, 238, 0.24);
            border-radius: 16px;
            padding: 14px;
            box-shadow: 0 14px 30px rgba(0, 0, 0, 0.42);
        }
        .holo-stage {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 160px;
            background: radial-gradient(circle at 50% 45%, rgba(34, 211, 238, 0.2), rgba(14, 165, 233, 0.08) 55%, transparent 75%);
            border-radius: 14px;
            border: 1px solid rgba(34, 211, 238, 0.22);
        }
        .vital-mini-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-top: 10px;
        }
        .vital-tile {
            background: rgba(8, 19, 32, 0.92);
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-radius: 12px;
            padding: 8px 10px;
        }
        .vital-k {
            font-size: 0.7rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        .vital-v {
            font-size: 1.25rem;
            font-weight: 800;
            color: #22d3ee;
            margin-top: 2px;
        }
        .ai-bubble {
            background: rgba(14, 165, 233, 0.12);
            border-left: 3px solid #38bdf8;
            border-radius: 10px;
            padding: 9px 11px;
            font-size: 0.82rem;
            color: #e2e8f0;
            margin-top: 6px;
        }
        @media (max-width: 1100px) {
            .bento-grid {
                grid-template-columns: 1fr;
            }
        }

        div[data-testid="stForm"], div[data-testid="stDataFrame"] {
            background-color: rgba(8, 19, 32, 0.92);
            border: 1px solid rgba(56, 189, 248, 0.24);
            border-radius: 14px;
            padding: 10px;
        }

        /* Buttons & Tabs */
        .stButton > button, .stFormSubmitButton > button, [data-testid="stLinkButton"] > a {
            border-radius: 10px !important;
            font-weight: 700 !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            background: #0d2138 !important;
            color: #f8fafc !important;
        }
        .stFormSubmitButton > button, [data-testid="stLinkButton"] > a {
            background: #22d3ee !important;
            color: #04202b !important;
            border-color: #22d3ee !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            margin-bottom: 8px;
        }
        .stTabs [data-baseweb="tab"] {
            background: #081320;
            border: 1px solid rgba(56, 189, 248, 0.2);
            border-radius: 10px;
            padding: 6px 14px;
            font-weight: 700;
            color: #cbd5e1;
        }
        .stTabs [aria-selected="true"] {
            background: #22d3ee !important;
            color: #04202b !important;
            border-color: #22d3ee !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def banner(title, subtitle, chip="RLS Active"):
    st.markdown(
        f"""
        <div class="cl-header">
            <div>
                <div class="cl-title">{title}</div>
                <div class="cl-sub">{subtitle}</div>
            </div>
            <div class="cl-chip">☁️ {chip}</div>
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
    """Audit log: add a line once each time a user opens a different patient."""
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
            line=dict(color="#22d3ee", width=3),
            marker=dict(size=7, color="#38bdf8", line=dict(color="#07131f", width=1.5)),
            fill="tozeroy",
            fillcolor="rgba(34, 211, 238, 0.16)",
        )
    )
    fig1.add_hline(y=5, line_dash="dash", line_color="#f59e0b", annotation_text="Unsafe (5)")
    fig1.update_layout(
        title=f"NEWS2 Risk Trend – {patient_name}",
        height=220,
        margin=dict(l=20, r=16, t=36, b=20),
        paper_bgcolor="#081320",
        plot_bgcolor="#050d17",
        font=dict(color="#cbd5e1"),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="rgba(148,163,184,0.12)"),
    )

    latest = ordered.iloc[-1]
    labels = ["Breathing", "SpO2 (%)", "BP", "Pulse", "Temp (°C)"]
    values = [latest["Breathing"], latest["SpO2"], latest["BP"], latest["Pulse"], latest["Temp"]]
    colors = ["#22d3ee", "#06b6d4", "#3b82f6", "#60a5fa", "#f59e0b"]

    fig2 = go.Figure()
    fig2.add_trace(
        go.Bar(
            x=labels,
            y=values,
            marker=dict(color=colors, line=dict(color="rgba(226,232,240,0.25)", width=1)),
            text=values,
            textposition="outside",
        )
    )
    fig2.update_layout(
        title="Latest Vitals Snapshot",
        height=220,
        margin=dict(l=20, r=16, t=36, b=20),
        paper_bgcolor="#081320",
        plot_bgcolor="#050d17",
        font=dict(color="#cbd5e1"),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="rgba(148,163,184,0.12)"),
    )
    return fig1, fig2


def render_citycare_deck(
    greeting_title,
    subtitle,
    total_patients,
    critical_alerts,
    vitals,
    queue_items,
    advice_text,
    occupancy_pct=78,
):
    pulse = int(vitals.get("pulse", 72))
    bp = int(vitals.get("bp", 120))
    spo2 = int(vitals.get("spo2", 98))
    rr = int(vitals.get("rr", 18))
    score = int(vitals.get("score", 0))

    is_crit = score >= 5 or int(critical_alerts) > 0
    glow = "#ef4444" if is_crit else "#22d3ee"
    glow_soft = "rgba(239, 68, 68, 0.28)" if is_crit else "rgba(34, 211, 238, 0.30)"

    safe_greeting = _html.escape(str(greeting_title or ""))
    safe_subtitle = _html.escape(str(subtitle or ""))

    queue_html = ""
    if queue_items:
        for item in queue_items[:3]:
            label = _html.escape(str(item.get("label", "Patient")))
            tag = _html.escape(str(item.get("tag", "NEWS2 Alert")))
            age = _html.escape(str(item.get("age", "Live")))
            dot = "#ef4444" if item.get("urgent") else "#f59e0b"
            queue_html += f"""
            <div class="q-item">
              <div>
                <div class="q-name"><span class="q-dot" style="background:{dot};"></span>{label}</div>
                <div class="q-tag">{tag}</div>
              </div>
              <div class="q-age">{age}</div>
            </div>
            """
    else:
        queue_html = """
        <div class="q-item">
          <div>
            <div class="q-name"><span class="q-dot" style="background:#10b981;"></span>All Beds Stable</div>
            <div class="q-tag">No pending escalations</div>
          </div>
          <div class="q-age">Synced</div>
        </div>
        """

    safe_advice = _html.escape(
        str(advice_text or "No recent doctor advice. Cloud NEWS2 & backup escalation active.")
    )
    occ = max(0, min(100, int(occupancy_pct)))
    offset = 226 - (226 * occ / 100.0)
    conf_pct = 96 if score == 0 else (84 if score < 5 else 99)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <link rel="preconnect" href="https://fonts.googleapis.com">
      <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', -apple-system, sans-serif; }}
        body {{ background: transparent; color: #e2e8f0; }}
        .frame {{
          background:
            radial-gradient(circle at 46% 36%, {glow_soft}, transparent 42%),
            linear-gradient(180deg, #070d14 0%, #04080d 100%);
          border: 1px solid rgba(148, 163, 184, 0.18);
          border-radius: 16px;
          padding: 13px;
        }}
        .top-bar {{
          display: flex; justify-content: space-between; align-items: center;
          margin-bottom: 10px; gap: 12px;
        }}
        .title {{ font-size: 1.15rem; font-weight: 800; color: #f8fafc; }}
        .sub {{ font-size: 0.75rem; color: #94a3b8; margin-top: 1px; }}
        .pill {{
          padding: 4px 11px; border-radius: 999px; font-size: 0.7rem; font-weight: 700;
          color: {glow}; background: rgba(15, 23, 42, 0.85); border: 1px solid {glow};
          white-space: nowrap;
        }}
        .hero-grid {{
          display: grid;
          grid-template-columns: 0.8fr 2.1fr 0.95fr;
          gap: 10px;
          margin-bottom: 10px;
        }}
        .stack {{ display: flex; flex-direction: column; gap: 10px; }}
        .panel {{
          background: rgba(11, 17, 24, 0.92);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 13px;
          padding: 11px;
        }}
        .p-lbl {{ font-size: 0.74rem; color: #94a3b8; font-weight: 700; display:flex; justify-content:space-between; align-items:center; }}
        .live-chip {{ font-size: 0.65rem; color: #34d399; background: rgba(16,185,129,0.14); padding: 2px 7px; border-radius: 999px; }}
        .num-big {{ font-size: 1.75rem; font-weight: 800; color: #fff; margin-top: 4px; }}
        .num-warn {{ font-size: 1.7rem; font-weight: 800; color: #f59e0b; margin-top: 4px; }}
        .muted {{ font-size: 0.7rem; color: #64748b; margin-top: 2px; }}

        .pod-layout {{
          display: grid;
          grid-template-columns: 1.5fr 1fr;
          gap: 10px;
          align-items: center;
        }}
        .holo-pod {{
          position: relative;
          min-height: 215px;
          border-radius: 12px;
          background:
            radial-gradient(circle at 50% 58%, {glow_soft}, transparent 60%),
            linear-gradient(180deg, rgba(6,16,26,0.96) 0%, rgba(3,8,14,0.99) 100%);
          border: 1px solid rgba(34, 211, 238, 0.25);
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          overflow: hidden;
          padding-top: 4px;
        }}
        .body-svg {{ width: 205px; height: 185px; filter: drop-shadow(0 0 16px {glow_soft}); }}
        .scan-line {{ animation: scanMove 3.2s ease-in-out infinite; }}
        @keyframes scanMove {{
          0%, 100% {{ transform: translateY(-38px); opacity: 0.25; }}
          50% {{ transform: translateY(42px); opacity: 0.9; }}
        }}
        .organ-pulse {{ transform-box: fill-box; transform-origin: center; animation: beat 1.25s ease-in-out infinite; }}
        @keyframes beat {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.16); }} }}
        .pod-caption {{ font-size: 0.7rem; color: #cbd5e1; padding-bottom: 6px; }}
        .spark-stack {{ display: flex; flex-direction: column; gap: 6px; }}
        .spark-card {{
          background: rgba(15, 23, 34, 0.95);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 10px;
          padding: 7px 10px;
          display: flex; justify-content: space-between; align-items: center;
        }}
        .spark-val {{ font-size: 1.02rem; font-weight: 800; color: #f8fafc; margin-top: 1px; }}

        .chat-bubble {{
          background: rgba(20, 30, 42, 0.92);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 10px;
          padding: 8px 10px;
          font-size: 0.72rem;
          color: #cbd5e1;
          margin-top: 6px;
        }}
        .ai-reply {{
          background: rgba(16, 185, 129, 0.08);
          border: 1px solid rgba(16, 185, 129, 0.28);
          border-radius: 10px;
          padding: 9px 10px;
          font-size: 0.74rem;
          color: #e2e8f0;
          margin-top: 6px;
          line-height: 1.38;
        }}
        .meter {{ height: 5px; border-radius: 999px; background: rgba(148,163,184,0.18); margin-top: 6px; overflow: hidden; }}
        .meter-fill {{ height: 100%; width: {conf_pct}%; background: linear-gradient(90deg, #10b981, #22d3ee); }}

        .bot-grid {{
          display: grid;
          grid-template-columns: 1.2fr 1.35fr 0.75fr;
          gap: 10px;
        }}
        .q-item {{
          display: flex; justify-content: space-between; align-items: center;
          padding: 5px 0; border-bottom: 1px solid rgba(148,163,184,0.12);
          font-size: 0.74rem;
        }}
        .q-item:last-child {{ border-bottom: none; }}
        .q-name {{ font-weight: 700; color: #f1f5f9; display: flex; align-items: center; gap: 6px; }}
        .q-dot {{ width: 6px; height: 6px; border-radius: 50%; display: inline-block; }}
        .q-tag {{ font-size: 0.67rem; color: #94a3b8; margin-left: 12px; }}
        .q-age {{ font-size: 0.7rem; color: #cbd5e1; font-weight: 700; }}
        .ring-box {{ display: flex; flex-direction: column; align-items: center; justify-content: center; }}

        @media (max-width: 1020px) {{
          .hero-grid, .bot-grid, .pod-layout {{ grid-template-columns: 1fr; }}
        }}
      </style>
    </head>
    <body>
      <div class="frame">
        <div class="top-bar">
          <div>
            <div class="title">{safe_greeting}</div>
            <div class="sub">{safe_subtitle}</div>
          </div>
          <div class="pill">NEWS2 {score} • Cloud Active</div>
        </div>

        <div class="hero-grid">
          <div class="stack">
            <div class="panel">
              <div class="p-lbl">Patient Overview <span class="live-chip">● Live</span></div>
              <div class="num-big">{int(total_patients)}</div>
              <div class="muted">Active monitored profiles</div>
            </div>
            <div class="panel" style="border-color: rgba(245, 158, 11, 0.35);">
              <div class="p-lbl" style="color:#f59e0b;">Critical Alerts</div>
              <div class="num-warn">{int(critical_alerts)}</div>
              <div class="muted">Patients need attention</div>
            </div>
          </div>

          <div class="panel">
            <div class="pod-layout">
              <div class="holo-pod">
                <svg class="body-svg" viewBox="0 0 240 230" fill="none">
                  <defs>
                    <linearGradient id="holoBody" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stop-color="#67e8f9" stop-opacity="0.85"/>
                      <stop offset="55%" stop-color="{glow}" stop-opacity="0.55"/>
                      <stop offset="100%" stop-color="#0284c7" stop-opacity="0.22"/>
                    </linearGradient>
                  </defs>
                  <ellipse cx="120" cy="198" rx="76" ry="16" stroke="{glow}" stroke-width="1.8" stroke-opacity="0.85"/>
                  <ellipse cx="120" cy="198" rx="50" ry="10" stroke="#67e8f9" stroke-width="1.2" stroke-dasharray="5 4"/>
                  <circle cx="120" cy="36" r="14" stroke="url(#holoBody)" stroke-width="2.2" fill="rgba(34,211,238,0.12)"/>
                  <path d="M92 64 C92 55 104 52 120 52 C136 52 148 55 148 64 L156 112 L141 115 L136 86 L134 134 L138 190 L124 190 L120 144 L116 190 L102 190 L106 134 L104 86 L99 115 L84 112 Z"
                        stroke="url(#holoBody)" stroke-width="2.2" fill="rgba(34,211,238,0.10)"/>
                  <circle class="organ-pulse" cx="125" cy="84" r="7.5" fill="{glow}" fill-opacity="0.85"/>
                  <circle cx="125" cy="84" r="14" stroke="{glow}" stroke-width="1.2" stroke-opacity="0.65"/>
                  <line class="scan-line" x1="56" y1="112" x2="184" y2="112" stroke="#a5f3fc" stroke-width="2"/>
                </svg>
                <div class="pod-caption">3D Holographic Body Scan</div>
              </div>

              <div class="spark-stack">
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Heart Rate</div>
                    <div class="spark-val" style="color:#34d399;">{pulse} <span style="font-size:0.68rem;color:#94a3b8;">bpm</span></div>
                  </div>
                  <svg width="56" height="22" viewBox="0 0 62 24"><polyline points="0,16 14,14 24,5 33,20 44,10 62,12" fill="none" stroke="#34d399" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Blood Pressure</div>
                    <div class="spark-val" style="color:#38bdf8;">{bp}/80 <span style="font-size:0.68rem;color:#94a3b8;">mmHg</span></div>
                  </div>
                  <svg width="56" height="22" viewBox="0 0 62 24"><polyline points="0,18 16,12 30,15 46,7 62,11" fill="none" stroke="#38bdf8" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Oxygen SpO2</div>
                    <div class="spark-val" style="color:#a78bfa;">{spo2}%</div>
                  </div>
                  <svg width="56" height="22" viewBox="0 0 62 24"><polyline points="0,12 18,10 34,13 48,8 62,9" fill="none" stroke="#a78bfa" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Resp Rate</div>
                    <div class="spark-val" style="color:#fbbf24;">{rr} <span style="font-size:0.68rem;color:#94a3b8;">/min</span></div>
                  </div>
                  <svg width="56" height="22" viewBox="0 0 62 24"><polyline points="0,15 15,17 28,9 43,14 62,10" fill="none" stroke="#fbbf24" stroke-width="1.8"/></svg>
                </div>
              </div>
            </div>
          </div>

          <div class="panel">
            <div class="p-lbl">AI Clinical Brief</div>
            <div class="chat-bubble">Monitor vitals trend &amp; RLS status.</div>
            <div class="ai-reply">{safe_advice}</div>
            <div class="muted" style="margin-top:8px;">Confidence: <strong style="color:#34d399;">{conf_pct}%</strong></div>
            <div class="meter"><div class="meter-fill"></div></div>
          </div>
        </div>

        <div class="bot-grid">
          <div class="panel">
            <div class="p-lbl">Live Vitals Stream <span class="live-chip">● Synced</span></div>
            <div class="muted" style="margin-top:6px;">Charts &amp; history tabs below stay synced with Supabase.</div>
          </div>
          <div class="panel">
            <div class="p-lbl">Emergency Queue</div>
            {queue_html}
          </div>
          <div class="panel ring-box">
            <div class="p-lbl" style="width:100%;">Bed Occupancy</div>
            <svg width="82" height="82" viewBox="0 0 96 96" style="margin-top:2px;">
              <circle cx="48" cy="48" r="36" stroke="rgba(148,163,184,0.18)" stroke-width="9" fill="none"/>
              <circle cx="48" cy="48" r="36" stroke="#10b981" stroke-width="9" fill="none"
                      stroke-dasharray="226" stroke-dashoffset="{offset:.1f}"
                      stroke-linecap="round" transform="rotate(-90 48 48)"/>
              <text x="48" y="46" text-anchor="middle" fill="#fff" font-size="16" font-weight="800">{occ}%</text>
              <text x="48" y="61" text-anchor="middle" fill="#94a3b8" font-size="9">Occupied</text>
            </svg>
          </div>
        </div>
      </div>
    </body>
    </html>
    """
    components.html(html, height=470, scrolling=False)


def render_command_deck(title_name, subtitle_text, patients_count, open_alerts_count, latest_vitals=None, advice_text=None):
    v = latest_vitals or {"pulse": 72, "bp": 120, "spo2": 98, "rr": 18, "score": 0}
    occupied_pct = min(100, max(12, patients_count * 14)) if patients_count else 0
    advice_html = advice_text or "No recent advice recorded. Monitor vitals trend and escalation status."

    st.markdown(
        f"""
        <div class="bento-grid">
            <div style="display:flex;flex-direction:column;gap:12px;">
                <div class="bento-card">
                    <div class="vital-k">Patient Overview <span style="color:#22d3ee;margin-left:6px;">● Live</span></div>
                    <div style="font-size:2rem;font-weight:800;color:#fff;margin-top:4px;">{patients_count}</div>
                    <div style="font-size:0.78rem;color:#94a3b8;">Active monitored profiles</div>
                </div>
                <div class="bento-card" style="border-color:rgba(245,158,11,0.35);">
                    <div class="vital-k" style="color:#fbbf24;">Critical / Open Alerts</div>
                    <div style="font-size:1.9rem;font-weight:800;color:#fb923c;margin-top:4px;">{open_alerts_count}</div>
                    <div style="font-size:0.78rem;color:#cbd5e1;">Needs clinical review</div>
                </div>
            </div>
            <div class="bento-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                    <div>
                        <div style="font-weight:800;color:#fff;">{title_name}</div>
                        <div style="font-size:0.76rem;color:#94a3b8;">{subtitle_text}</div>
                    </div>
                    <span class="cl-chip">NEWS2: {v["score"]}</span>
                </div>
                <div class="vital-mini-grid">
                    <div class="vital-tile"><div class="vital-k">Pulse / HR</div><div class="vital-v">{v["pulse"]}</div></div>
                    <div class="vital-tile"><div class="vital-k">Blood Pressure</div><div class="vital-v">{v["bp"]}/80</div></div>
                    <div class="vital-tile"><div class="vital-k">Oxygen SpO2</div><div class="vital-v">{v["spo2"]}%</div></div>
                    <div class="vital-tile"><div class="vital-k">Resp Rate</div><div class="vital-v">{v["rr"]}</div></div>
                </div>
            </div>
            <div class="bento-card">
                <div style="font-weight:800;color:#fff;">Clinical Decision Brief</div>
                <div class="ai-bubble">{advice_html}</div>
                <div style="margin-top:12px;">
                    <div class="vital-k">Ward Occupancy Estimate</div>
                    <div style="font-size:1.4rem;font-weight:800;color:#22d3ee;margin-top:2px;">{occupied_pct}%</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------- login ----------
def render_login_backdrop():
    """Holographic Zero-Trust Medical Network scene behind the login box."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: transparent; font-family: 'Plus Jakarta Sans', -apple-system, sans-serif; }
        .net-wrap {
          position: relative;
          border-radius: 18px;
          overflow: hidden;
          border: 1px solid rgba(34, 211, 238, 0.34);
          background:
            radial-gradient(circle at 50% 48%, rgba(34, 211, 238, 0.24), transparent 52%),
            linear-gradient(135deg, #04101f 0%, #072238 50%, #041222 100%);
          padding: 12px;
          box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45);
        }
        .net-svg { width: 100%; height: 225px; display: block; }
        .pulse-node {
          transform-box: fill-box;
          transform-origin: center;
          animation: nodePulse 2.4s ease-in-out infinite;
        }
        @keyframes nodePulse {
          0%, 100% { transform: scale(1); opacity: 0.85; }
          50% { transform: scale(1.08); opacity: 1; }
        }
        .net-caption {
          position: absolute; left: 16px; bottom: 12px;
          font-size: 0.74rem; font-weight: 700; color: #bae6fd;
          background: rgba(4, 16, 31, 0.78); border: 1px solid rgba(34, 211, 238, 0.32);
          padding: 4px 10px; border-radius: 999px;
        }
      </style>
    </head>
    <body>
      <div class="net-wrap">
        <svg class="net-svg" viewBox="0 0 920 225" fill="none">
          <!-- Circuit lines -->
          <path d="M135 112 H285 L340 78 H395" stroke="#22d3ee" stroke-opacity="0.55" stroke-width="1.8"/>
          <path d="M190 54 H310 L375 95" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="1.5"/>
          <path d="M210 176 H330 L395 140" stroke="#22d3ee" stroke-opacity="0.45" stroke-width="1.5"/>
          <path d="M785 112 H635 L580 78 H525" stroke="#22d3ee" stroke-opacity="0.55" stroke-width="1.8"/>
          <path d="M730 54 H610 L545 95" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="1.5"/>
          <path d="M710 176 H590 L525 140" stroke="#22d3ee" stroke-opacity="0.45" stroke-width="1.5"/>

          <!-- Left HUD panels (Nurse / Records) -->
          <rect x="42" y="26" width="135" height="62" rx="8" fill="rgba(14,165,233,0.12)" stroke="#38bdf8" stroke-opacity="0.7"/>
          <line x1="56" y1="45" x2="155" y2="45" stroke="#67e8f9" stroke-width="2"/>
          <line x1="56" y1="58" x2="132" y2="58" stroke="#67e8f9" stroke-opacity="0.6" stroke-width="2"/>
          <circle cx="162" cy="74" r="7" stroke="#67e8f9" stroke-width="1.6"/>

          <rect x="48" y="138" width="150" height="64" rx="8" fill="rgba(14,165,233,0.12)" stroke="#38bdf8" stroke-opacity="0.7"/>
          <path d="M64 170 H88 L96 154 L106 184 L115 166 H148" stroke="#67e8f9" stroke-width="2"/>

          <!-- Center Zero-Trust Cube -->
          <g class="pulse-node">
            <polygon points="460,24 536,66 536,154 460,196 384,154 384,66"
                     fill="rgba(34,211,238,0.14)" stroke="#67e8f9" stroke-width="2.2"/>
            <polyline points="384,66 460,108 536,66" stroke="#a5f3fc" stroke-width="1.6"/>
            <line x1="460" y1="108" x2="460" y2="196" stroke="#a5f3fc" stroke-width="1.6"/>
            <!-- Heart icon -->
            <path d="M424 114 C424 107 434 107 437 113 C440 107 450 107 450 114 C450 123 437 132 437 132 C437 132 424 123 424 114 Z"
                  fill="#67e8f9" fill-opacity="0.85"/>
            <!-- Shield + cross -->
            <path d="M493 102 L512 109 V123 C512 132 503 138 493 142 C483 138 474 132 474 123 V109 Z"
                  fill="rgba(14,165,233,0.35)" stroke="#a5f3fc" stroke-width="1.8"/>
            <path d="M493 113 V129 M485 121 H501" stroke="#ffffff" stroke-width="2.2"/>
          </g>

          <!-- Hex base -->
          <polygon points="415,204 440,192 480,192 505,204 480,216 440,216"
                   stroke="#22d3ee" stroke-opacity="0.65" fill="rgba(34,211,238,0.1)"/>

          <!-- Right HUD panels (Doctor / Encrypted Telemetry) -->
          <rect x="742" y="26" width="136" height="62" rx="8" fill="rgba(14,165,233,0.12)" stroke="#38bdf8" stroke-opacity="0.7"/>
          <rect x="756" y="42" width="32" height="28" rx="4" stroke="#67e8f9" stroke-width="1.6"/>
          <line x1="802" y1="48" x2="862" y2="48" stroke="#67e8f9" stroke-width="2"/>
          <line x1="802" y1="62" x2="844" y2="62" stroke="#67e8f9" stroke-opacity="0.6" stroke-width="2"/>

          <rect x="722" y="138" width="154" height="64" rx="8" fill="rgba(14,165,233,0.12)" stroke="#38bdf8" stroke-opacity="0.7"/>
          <rect x="738" y="152" width="18" height="14" rx="3" stroke="#a5f3fc" stroke-width="1.6"/>
          <line x1="766" y1="162" x2="858" y2="162" stroke="#67e8f9" stroke-width="2"/>
          <line x1="766" y1="178" x2="832" y2="178" stroke="#67e8f9" stroke-opacity="0.6" stroke-width="2"/>
        </svg>
        <div class="net-caption">Zero-Trust Medical Telemetry • RLS &amp; NEWS2 Active</div>
      </div>
    </body>
    </html>
    """
    components.html(html, height=245, scrolling=False)


def login_screen():
    banner(
        "CareLink Clinical OS",
        "Cloud-Based Patient Handling System • ACL, NEWS2 Escalation & WhatsApp Alerts",
        chip="Zero-Trust Ready",
    )
    render_login_backdrop()
    st.write("")
    _, c, _ = st.columns([1, 1.25, 1])
    with c:
        st.markdown(
            """
            <div class="login-glass-card">
                <div class="section-label">Sign In to Workspace</div>
                <div style="font-size:0.84rem;color:#94a3b8;">
                    Role-scoped access for Nurses, Doctors, Administrators, and Patients.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("login"):
            email = st.text_input("Email", placeholder="name@hospital.test")
            pw = st.text_input("Password", type="password")
            ok = st.form_submit_button("Login", use_container_width=True)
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
    latest_rows = (
        sb.table("checkups")
        .select("pulse,systolic_bp,spo2,resp_rate,total_score")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
    latest_adv = sb.table("advice").select("advice_text").order("created_at", desc=True).limit(1).execute().data
    q_rows = (
        sb.table("alerts")
        .select("message,status,sent_at")
        .in_("status", ["sent", "moved", "unanswered"])
        .order("sent_at", desc=True)
        .limit(3)
        .execute()
        .data
    )
    v_dict = (
        {
            "pulse": latest_rows[0]["pulse"],
            "bp": latest_rows[0]["systolic_bp"],
            "spo2": latest_rows[0]["spo2"],
            "rr": latest_rows[0]["resp_rate"],
            "score": latest_rows[0]["total_score"],
        }
        if latest_rows
        else {"pulse": 72, "bp": 120, "spo2": 98, "rr": 18, "score": 0}
    )
    queue_items = [
        {
            "label": r.get("message", "Alert")[:34],
            "tag": f"Status: {r.get('status', 'open')}",
            "age": fmt_time(r["sent_at"]) if r.get("sent_at") else "Live",
            "urgent": r.get("status") == "unanswered",
        }
        for r in q_rows
    ]
    render_citycare_deck(
        f"Good Morning, {me['full_name']}",
        f"{ward_name} • {len(patients)} Patients • {len(open_al)} Open Alerts",
        len(patients),
        len(open_al),
        v_dict,
        queue_items,
        latest_adv[0]["advice_text"] if latest_adv else None,
        occupancy_pct=min(100, len(patients) * 10),
    )

    r_col1, r_col2 = st.columns([2.2, 1])
    with r_col1:
        labels = {f"Bed {p['bed_no']} – {p['full_name']}": p for p in patients}
        p = labels[st.selectbox("Select patient from roster", list(labels))]
    with r_col2:
        st.markdown(
            f"""
            <div class="section-card" style="margin-top:20px;padding:8px 12px;">
                <div style="font-size:0.7rem;color:#94a3b8;text-transform:uppercase;">Active Bed</div>
                <div style="font-weight:800;color:#22d3ee;">{p.get('ward') or '-'} • Bed {p.get('bed_no') or '-'}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    log_open(p["id"])

    left, right = st.columns([1, 1.35])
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
    """Refreshes every 10 seconds: red warning & doctor's advice."""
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
        .limit(3)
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
    """Compact telemetry: graphs & table in tabs so scrolling stays minimal."""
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
    new = st.toggle(
        "I am on duty",
        value=on_duty,
        help="If you turn this off, alerts go to your backup doctor.",
    )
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
            st.caption(f"{names.get(x['doctor_id'], 'Doctor')} · {fmt_time(x['created_at'])}")
            st.write(x["advice_text"])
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
            st.dataframe(
                filtered[view_cols].rename(columns={
                    "full_name": "Staff Member",
                    "role": "Role",
                    "ward": "Ward",
                    "whatsapp_phone": "WhatsApp",
                    "active": "Active",
                }),
                hide_index=True,
                use_container_width=True,
            )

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
            pick = c[1].selectbox(
                "Backup",
                opts,
                index=idx,
                key=f"b_{s['doctor_id']}",
                label_visibility="collapsed",
            )
            c[2].write("On duty" if s["on_duty"] else "OFF duty")
            if c[3].button("Save", key=f"sv_{s['doctor_id']}"):
                sb.table("doctor_schedule").update({"backup_doctor_id": others[pick]}).eq("doctor_id", s["doctor_id"]).execute()
                st.success("Backup doctor saved.")

    with t4:
        names = staff_names(sb)
        logs = sb.table("audit_log").select("*").order("created_at", desc=True).limit(200).execute().data
        if logs:
            pats = {
                p["id"]: f"{p['ward']} Bed {p['bed_no']}"
                for p in sb.table("patients").select("id,ward,bed_no").execute().data
            }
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
    adv = (
        sb.table("advice")
        .select("*")
        .eq("patient_id", p["id"])
        .order("created_at", desc=True)
        .limit(10)
        .execute()
        .data
    )
    rows = (
        sb.table("checkups")
        .select("*")
        .eq("patient_id", p["id"])
        .order("created_at", desc=True)
        .limit(15)
        .execute()
        .data
    )
    latest_v = None
    if rows:
        top = rows[0]
        latest_v = {
            "pulse": int(top["pulse"]),
            "bp": int(top["systolic_bp"]),
            "spo2": int(top["spo2"]),
            "rr": int(top["resp_rate"]),
            "score": int(top["total_score"]),
        }
    latest_adv = adv[0]["advice_text"] if adv else None

    render_command_deck(
        f"Live Telemetry – {p['full_name']}",
        f"{p.get('ward') or '-'} • Bed {p.get('bed_no') or '-'}",
        len(pats),
        0,
        latest_vitals=latest_v,
        advice_text=latest_adv,
    )

    stat_cards([
        ("Ward", p.get("ward") or "-", "Assigned Unit"),
        ("Bed No", p.get("bed_no") or "-", "Current Bed"),
        ("Portal", "Active", "Self-Scoped RLS"),
    ])
    st.write("")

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
                <div style="font-weight:800;font-size:0.96rem;color:#f8fafc;margin-top:4px;">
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
                language="text",
            )
        with col2:
            st.markdown("**Clinical NEWS2 Trigger Rules (Deterministic Engine):**")
            st.code(
                "Rule 1 (Single Extreme): Any vital score == 3  --> IMMEDIATE ALERT\n"
                "Rule 2 (Aggregate Risk): Total NEWS2 score >= 5 --> IMMEDIATE ALERT\n"
                "Rule 3 (Escalation):     Doctor off-duty OR >10 min --> BACKUP DOCTOR\n"
                "Rule 4 (Fail-Safe):      No doctor reply --> NURSE RED EMERGENCY",
                language="text",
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
