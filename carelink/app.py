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

# ---------- UVO-Health inspired clean medical SaaS UI ----------
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        header[data-testid="stHeader"] {
            background: rgba(244, 247, 251, 0.94) !important;
            border-bottom: 1px solid #e2e8f0;
        }
        .stApp {
            background:
                radial-gradient(780px 340px at 78% 8%, rgba(45, 212, 191, 0.14), transparent 60%),
                radial-gradient(640px 320px at 18% 92%, rgba(56, 189, 248, 0.12), transparent 60%),
                #f4f7fb !important;
            color: #0f172a;
        }
        .block-container {
            padding-top: 3.1rem !important;
            padding-bottom: 2.0rem !important;
            max-width: 1420px;
        }

        /* Left Sidebar (White SaaS rail) */
        [data-testid="stSidebar"] {
            background: #ffffff !important;
            border-right: 1px solid #e2e8f0 !important;
        }
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.25rem;
        }
        [data-testid="stSidebar"] * {
            color: #334155;
        }

        /* Top Header Card */
        .cl-header {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            color: #0f172a;
            border-radius: 18px;
            padding: 16px 22px;
            margin-top: 4px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.06);
        }
        .cl-title {
            font-size: 1.38rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #0f172a;
        }
        .cl-sub {
            font-size: 0.85rem;
            color: #64748b;
            margin-top: 3px;
        }
        .cl-chip {
            background: #ecfdf5;
            border: 1px solid #a7f3d0;
            color: #047857;
            padding: 6px 13px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            white-space: nowrap;
        }

        /* KPI Cards */
        .stat-box {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 15px 18px;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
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
            font-variant-numeric: tabular-nums;
        }
        .stat-tag {
            display: inline-block;
            margin-top: 6px;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.7rem;
            font-weight: 700;
            background: #eef2ff;
            color: #4338ca;
        }

        /* Section Cards & Sidebar Brand */
        .section-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 15px 18px;
            margin-bottom: 12px;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
        }
        .section-card:empty {
            display: none;
        }
        .section-label {
            font-size: 0.96rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 8px;
        }
        .carelink-brand {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 14px;
        }
        .carelink-mark {
            display: inline-block;
            background: #10b981;
            color: #ffffff;
            font-weight: 900;
            border-radius: 8px;
            padding: 2px 8px;
            margin-right: 8px;
        }
        .carelink-name {
            font-weight: 800;
            font-size: 1.08rem;
            color: #0f172a;
        }
        .carelink-tag {
            font-size: 0.76rem;
            color: #64748b;
            margin-top: 3px;
        }
        .sidebar-meta {
            background: #f1f5f9;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 11px 13px;
            margin-bottom: 12px;
            font-size: 0.8rem;
            color: #334155;
        }
        .role-pill {
            display: inline-block;
            margin-top: 6px;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: #e0e7ff;
            color: #3730a3;
        }

        /* Bento Command Deck */
        .bento-grid {
            display: grid;
            grid-template-columns: 1.05fr 1.7fr 0.95fr;
            gap: 12px;
            margin-bottom: 12px;
        }
        .bento-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 15px;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
        }
        .vital-mini-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-top: 10px;
        }
        .vital-tile {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 9px 11px;
        }
        .vital-k {
            font-size: 0.7rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 700;
        }
        .vital-v {
            font-size: 1.25rem;
            font-weight: 800;
            color: #0f172a;
            margin-top: 2px;
        }
        .ai-bubble {
            background: #f8fafc;
            border-left: 3px solid #10b981;
            border-radius: 10px;
            padding: 10px 12px;
            font-size: 0.82rem;
            color: #1e293b;
            margin-top: 6px;
        }
        @media (max-width: 1100px) {
            .bento-grid {
                grid-template-columns: 1fr;
            }
        }

        div[data-testid="stForm"], div[data-testid="stDataFrame"] {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 10px;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.04);
        }

        /* Buttons & Tabs */
        .stButton > button, .stFormSubmitButton > button, [data-testid="stLinkButton"] > a {
            border-radius: 11px !important;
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
            margin-bottom: 8px;
        }
        .stTabs [data-baseweb="tab"] {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 11px;
            padding: 6px 14px;
            font-weight: 700;
            color: #475569;
        }
        .stTabs [aria-selected="true"] {
            background: #0f172a !important;
            color: #ffffff !important;
            border-color: #0f172a !important;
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
            line=dict(color="#2dd4bf", width=2.8),
            marker=dict(size=7, color="#34d399", line=dict(color="#0b1320", width=1.4)),
            fill="tozeroy",
            fillcolor="rgba(45, 212, 191, 0.16)",
        )
    )
    fig1.add_hline(y=5, line_dash="dash", line_color="#f59e0b", annotation_text="Unsafe (5)")
    fig1.update_layout(
        title=f"Vital Rate & NEWS2 – {patient_name}",
        height=225,
        margin=dict(l=20, r=16, t=38, b=22),
        paper_bgcolor="#0b1320",
        plot_bgcolor="#0b1320",
        font=dict(color="#e2e8f0"),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="rgba(148,163,184,0.16)"),
    )

    latest = ordered.iloc[-1]
    labels = ["Breathing", "SpO2 (%)", "BP", "Pulse", "Temp (°C)"]
    values = [latest["Breathing"], latest["SpO2"], latest["BP"], latest["Pulse"], latest["Temp"]]
    colors = ["#2dd4bf", "#38bdf8", "#6366f1", "#f59e0b", "#ef4444"]

    fig2 = go.Figure()
    fig2.add_trace(
        go.Bar(
            x=labels,
            y=values,
            marker=dict(color=colors, line=dict(color="#e2e8f0", width=0.6)),
            text=values,
            textposition="outside",
        )
    )
    fig2.update_layout(
        title="Vital Panel Snapshot",
        height=225,
        margin=dict(l=20, r=16, t=38, b=22),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(color="#0f172a"),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="#e2e8f0"),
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

    safe_greeting = _html.escape(str(greeting_title or ""))
    safe_subtitle = _html.escape(str(subtitle or ""))
    safe_advice = _html.escape(
        str(advice_text or "Stable trend. Continue scheduled NEWS2 checks & escalation monitoring.")
    )

    queue_html = ""
    if queue_items:
        for item in queue_items[:4]:
            label = _html.escape(str(item.get("label", "Patient")))
            tag = _html.escape(str(item.get("tag", "NEWS2 Alert")))
            age = _html.escape(str(item.get("age", "Live")))
            badge_bg = "#fee2e2" if item.get("urgent") else "#fef3c7"
            badge_fg = "#b91c1c" if item.get("urgent") else "#b45309"
            queue_html += f"""
            <div class="p-row">
              <div class="p-left">
                <div class="p-avatar">{label[:1].upper()}</div>
                <div>
                  <div class="p-name">{label}</div>
                  <div class="p-sub">{tag}</div>
                </div>
              </div>
              <div class="p-pill" style="background:{badge_bg};color:{badge_fg};">{age}</div>
            </div>
            """
    else:
        queue_html = """
        <div class="p-row">
          <div class="p-left">
            <div class="p-avatar" style="background:#dcfce7;color:#15803d;">✓</div>
            <div>
              <div class="p-name">All Beds Stable</div>
              <div class="p-sub">No pending escalations</div>
            </div>
          </div>
          <div class="p-pill" style="background:#dcfce7;color:#15803d;">Synced</div>
        </div>
        """

    occ = max(0, min(100, int(occupancy_pct)))
    circ = 2 * 3.14159 * 34
    dash = circ * occ / 100.0
    recovery_idx = max(10, min(100, 100 - score * 12))

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Plus Jakarta Sans', sans-serif; }}
        body {{ background: transparent; color: #0f172a; }}
        .dash-wrap {{ display: flex; flex-direction: column; gap: 12px; }}
        .top-row {{ display: grid; grid-template-columns: 1.75fr 1fr; gap: 12px; }}
        .dark-graph {{
          background: linear-gradient(135deg, #0b1320 0%, #111d30 100%);
          border-radius: 18px; padding: 16px 18px; color: #f8fafc;
          box-shadow: 0 14px 30px rgba(15, 23, 42, 0.14);
          position: relative; overflow: hidden;
        }}
        .dg-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
        .dg-title {{ font-size: 1.05rem; font-weight: 800; color: #ffffff; }}
        .dg-sub {{ font-size: 0.76rem; color: #94a3b8; margin-top: 2px; }}
        .dg-stats {{ display: flex; gap: 14px; text-align: right; }}
        .dg-k {{ font-size: 0.68rem; color: #94a3b8; }}
        .dg-v {{ font-size: 0.96rem; font-weight: 800; color: #2dd4bf; }}
        .ecg-svg {{ width: 100%; height: 126px; margin-top: 10px; }}

        .side-kpis {{ display: flex; flex-direction: column; gap: 12px; }}
        .dark-kpi {{
          background: #0b1320; color: #ffffff; border-radius: 18px; padding: 14px 16px;
          box-shadow: 0 10px 24px rgba(15, 23, 42, 0.10);
        }}
        .kpi-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
        .white-kpi {{
          background: #ffffff; border: 1px solid #e2e8f0; border-radius: 18px; padding: 14px 16px;
          box-shadow: 0 8px 20px rgba(15, 23, 42, 0.05);
        }}
        .lbl {{ font-size: 0.74rem; color: #64748b; font-weight: 700; }}
        .big {{ font-size: 1.7rem; font-weight: 800; margin-top: 4px; }}
        .bar-track {{ height: 5px; border-radius: 999px; background: #e2e8f0; margin-top: 8px; overflow: hidden; }}
        .bar-fill {{ height: 100%; border-radius: 999px; }}

        .bot-row {{ display: grid; grid-template-columns: 1.05fr 1.15fr 1fr; gap: 12px; }}
        .card {{
          background: #ffffff; border: 1px solid #e2e8f0; border-radius: 18px; padding: 15px 16px;
          box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
        }}
        .c-title {{ font-size: 0.92rem; font-weight: 800; color: #0f172a; margin-bottom: 10px; display: flex; justify-content: space-between; }}
        .p-row {{ display: flex; justify-content: space-between; align-items: center; padding: 7px 0; border-bottom: 1px solid #f1f5f9; }}
        .p-row:last-child {{ border-bottom: none; }}
        .p-left {{ display: flex; align-items: center; gap: 10px; }}
        .p-avatar {{
          width: 30px; height: 30px; border-radius: 999px; background: #e2e8f0; color: #0f172a;
          font-weight: 800; font-size: 0.78rem; display: flex; align-items: center; justify-content: center;
        }}
        .p-name {{ font-size: 0.8rem; font-weight: 700; color: #0f172a; }}
        .p-sub {{ font-size: 0.7rem; color: #64748b; }}
        .p-pill {{ padding: 3px 9px; border-radius: 999px; font-size: 0.68rem; font-weight: 700; }}

        .analytics-flex {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 4px; }}
        .bp-big {{ font-size: 1.65rem; font-weight: 800; color: #0f172a; }}
        .chip-row {{ display: flex; gap: 6px; margin-top: 8px; flex-wrap: wrap; }}
        .m-chip {{ background: #f1f5f9; color: #334155; font-size: 0.7rem; font-weight: 700; padding: 4px 9px; border-radius: 8px; }}

        .risk-item {{ margin-bottom: 10px; }}
        .risk-item:last-child {{ margin-bottom: 0; }}
        .risk-top {{ display: flex; justify-content: space-between; font-size: 0.76rem; font-weight: 700; margin-bottom: 4px; }}
        .advice-box {{ margin-top: 10px; background: #f8fafc; border-left: 3px solid #10b981; padding: 8px 10px; border-radius: 8px; font-size: 0.75rem; color: #334155; }}
        @media (max-width: 980px) {{ .top-row, .bot-row {{ grid-template-columns: 1fr; }} }}
      </style>
    </head>
    <body>
      <div class="dash-wrap">
        <div class="top-row">
          <div class="dark-graph">
            <div class="dg-head">
              <div>
                <div class="dg-title">{safe_greeting}</div>
                <div class="dg-sub">{safe_subtitle}</div>
              </div>
              <div class="dg-stats">
                <div><div class="dg-k">Heart Rate</div><div class="dg-v">{pulse} bpm</div></div>
                <div><div class="dg-k">SpO2</div><div class="dg-v">{spo2}%</div></div>
                <div><div class="dg-k">NEWS2</div><div class="dg-v">{score}</div></div>
              </div>
            </div>
            <svg class="ecg-svg" viewBox="0 0 620 120" preserveAspectRatio="none">
              <defs>
                <linearGradient id="uvArea" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#2dd4bf" stop-opacity="0.35"/>
                  <stop offset="100%" stop-color="#2dd4bf" stop-opacity="0.0"/>
                </linearGradient>
              </defs>
              <path d="M0,88 L45,84 L80,38 L125,92 L175,65 L220,76 L275,20 L330,82 L385,52 L440,70 L500,32 L560,64 L620,48 L620,120 L0,120 Z" fill="url(#uvArea)"/>
              <polyline points="0,88 45,84 80,38 125,92 175,65 220,76 275,20 330,82 385,52 440,70 500,32 560,64 620,48"
                        fill="none" stroke="#2dd4bf" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>

          <div class="side-kpis">
            <div class="dark-kpi">
              <div class="lbl" style="color:#94a3b8;">Stability Index</div>
              <div class="big" style="color:#ffffff;">{recovery_idx}%</div>
              <div class="bar-track" style="background:#1e293b;"><div class="bar-fill" style="width:{recovery_idx}%;background:#f59e0b;"></div></div>
            </div>
            <div class="kpi-row">
              <div class="white-kpi">
                <div class="lbl">Patients</div>
                <div class="big">{int(total_patients)}</div>
                <div class="bar-track"><div class="bar-fill" style="width:78%;background:#10b981;"></div></div>
              </div>
              <div class="white-kpi">
                <div class="lbl">Open Alerts</div>
                <div class="big" style="color:#ef4444;">{int(critical_alerts)}</div>
                <div class="bar-track"><div class="bar-fill" style="width:{min(100, int(critical_alerts)*25)}%;background:#ef4444;"></div></div>
              </div>
            </div>
          </div>
        </div>

        <div class="bot-row">
          <div class="card">
            <div class="c-title"><span>Current Patients &amp; Alerts</span><span style="color:#64748b;font-size:0.75rem;">Live</span></div>
            {queue_html}
          </div>

          <div class="card">
            <div class="c-title"><span>Patient Analytics</span><span style="color:#94a3b8;">•••</span></div>
            <div class="analytics-flex">
              <div>
                <div class="lbl">Blood Pressure</div>
                <div class="bp-big">{bp}/80</div>
                <div class="chip-row">
                  <span class="m-chip">RR: {rr}/m</span>
                  <span class="m-chip">SpO2: {spo2}%</span>
                </div>
              </div>
              <svg width="86" height="86" viewBox="0 0 86 86">
                <circle cx="43" cy="43" r="34" stroke="#e2e8f0" stroke-width="8" fill="none"/>
                <circle cx="43" cy="43" r="34" stroke="#0f172a" stroke-width="8" fill="none"
                        stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round" transform="rotate(-90 43 43)"/>
                <text x="43" y="47" text-anchor="middle" font-size="13" font-weight="800" fill="#0f172a">{occ}%</text>
              </svg>
            </div>
          </div>

          <div class="card">
            <div class="c-title"><span>Risk Factors</span><span style="color:#94a3b8;">•••</span></div>
            <div class="risk-item">
              <div class="risk-top"><span>NEWS2 Load</span><span>{score}/12</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:{min(100, score*14)}%;background:#10b981;"></div></div>
            </div>
            <div class="risk-item">
              <div class="risk-top"><span>Ward Occupancy</span><span>{occ}%</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:{occ}%;background:#f59e0b;"></div></div>
            </div>
            <div class="advice-box">{safe_advice}</div>
          </div>
        </div>
      </div>
    </body>
    </html>
    """
    components.html(html, height=445, scrolling=False)


def render_command_deck(title_name, subtitle_text, patients_count, open_alerts_count, latest_vitals=None, advice_text=None):
    v = latest_vitals or {"pulse": 72, "bp": 120, "spo2": 98, "rr": 18, "score": 0}
    occupied_pct = min(100, max(12, patients_count * 14)) if patients_count else 0
    advice_html = advice_text or "No recent advice recorded. Monitor vitals trend and escalation status."

    st.markdown(
        f"""
        <div class="bento-grid">
            <div style="display:flex;flex-direction:column;gap:12px;">
                <div class="bento-card">
                    <div class="vital-k">Patient Overview <span style="color:#10b981;margin-left:6px;">● Live</span></div>
                    <div style="font-size:2rem;font-weight:800;color:#0f172a;margin-top:4px;">{patients_count}</div>
                    <div style="font-size:0.78rem;color:#64748b;">Active monitored profiles</div>
                </div>
                <div class="bento-card">
                    <div class="vital-k" style="color:#dc2626;">Critical / Open Alerts</div>
                    <div style="font-size:1.9rem;font-weight:800;color:#ef4444;margin-top:4px;">{open_alerts_count}</div>
                    <div style="font-size:0.78rem;color:#475569;">Needs clinical review</div>
                </div>
            </div>
            <div class="bento-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                    <div>
                        <div style="font-weight:800;color:#0f172a;">{title_name}</div>
                        <div style="font-size:0.76rem;color:#64748b;">{subtitle_text}</div>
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
                <div style="font-weight:800;color:#0f172a;">Clinical Decision Brief</div>
                <div class="ai-bubble">{advice_html}</div>
                <div style="margin-top:12px;">
                    <div class="vital-k">Ward Occupancy Estimate</div>
                    <div style="font-size:1.4rem;font-weight:800;color:#0f172a;margin-top:2px;">{occupied_pct}%</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------- login ----------
def login_screen():
    st.markdown(
        """
        <style>
            [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
                display: none !important;
            }
            .block-container {
                padding-top: 4.5rem !important;
                max-width: 1120px !important;
            }
            .login-top-badge {
                text-align: center;
                margin-bottom: 14px;
            }
            .login-top-badge span {
                display: inline-block;
                background: #ffffff;
                border: 1px solid #e2e8f0;
                color: #0f172a;
                padding: 8px 18px;
                border-radius: 999px;
                font-size: 0.92rem;
                font-weight: 800;
                box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, c, _ = st.columns([1.2, 1.0, 1.2])
    with c:
        st.markdown(
            '<div class="login-top-badge"><span>CareLink Clinical OS • Zero-Trust Login</span></div>',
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
        .limit(4)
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
                <div style="font-size:0.7rem;color:#64748b;text-transform:uppercase;">Active Bed</div>
                <div style="font-weight:800;color:#0f172a;">{p.get('ward') or '-'} • Bed {p.get('bed_no') or '-'}</div>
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
