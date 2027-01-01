import html as _html
import streamlit.components.v1 as components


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
        for item in queue_items[:4]:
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
          border-radius: 18px;
          padding: 16px;
        }}
        .top-bar {{
          display: flex; justify-content: space-between; align-items: center;
          margin-bottom: 14px; gap: 12px;
        }}
        .title {{ font-size: 1.25rem; font-weight: 800; color: #f8fafc; }}
        .sub {{ font-size: 0.78rem; color: #94a3b8; margin-top: 2px; }}
        .pill {{
          padding: 5px 12px; border-radius: 999px; font-size: 0.73rem; font-weight: 700;
          color: {glow}; background: rgba(15, 23, 42, 0.85); border: 1px solid {glow};
          white-space: nowrap;
        }}
        .hero-grid {{
          display: grid;
          grid-template-columns: 0.82fr 2.05fr 0.96fr;
          gap: 12px;
          margin-bottom: 12px;
        }}
        .stack {{ display: flex; flex-direction: column; gap: 12px; }}
        .panel {{
          background: rgba(11, 17, 24, 0.92);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 15px;
          padding: 14px;
          box-shadow: inset 0 1px 0 rgba(255,255,255,0.04);
        }}
        .p-lbl {{ font-size: 0.78rem; color: #94a3b8; font-weight: 700; display:flex; justify-content:space-between; align-items:center; }}
        .live-chip {{ font-size: 0.68rem; color: #34d399; background: rgba(16,185,129,0.14); padding: 2px 8px; border-radius: 999px; }}
        .num-big {{ font-size: 2.05rem; font-weight: 800; color: #fff; margin-top: 8px; }}
        .num-warn {{ font-size: 2rem; font-weight: 800; color: #f59e0b; margin-top: 8px; }}
        .muted {{ font-size: 0.73rem; color: #64748b; margin-top: 4px; }}

        .pod-layout {{
          display: grid;
          grid-template-columns: 1.55fr 0.95fr;
          gap: 12px;
          align-items: center;
        }}
        .holo-pod {{
          position: relative;
          min-height: 268px;
          border-radius: 15px;
          background:
            radial-gradient(circle at 50% 62%, {glow_soft}, transparent 58%),
            linear-gradient(180deg, rgba(6,16,26,0.95) 0%, rgba(3,8,14,0.99) 100%);
          border: 1px solid rgba(34, 211, 238, 0.25);
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          overflow: hidden;
        }}
        .holo-svg {{
          width: 230px; height: 215px;
          filter: drop-shadow(0 0 18px {glow_soft});
          animation: pulsePod 2.8s ease-in-out infinite;
        }}
        @keyframes pulsePod {{
          0%, 100% {{ transform: translateY(0px) scale(1); }}
          50% {{ transform: translateY(-4px) scale(1.02); }}
        }}
        .pod-caption {{
          font-size: 0.75rem; color: #cbd5e1; letter-spacing: 0.04em;
          margin-top: -6px; padding-bottom: 10px;
        }}
        .spark-stack {{ display: flex; flex-direction: column; gap: 8px; }}
        .spark-card {{
          background: rgba(15, 23, 34, 0.95);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 12px;
          padding: 9px 11px;
          display: flex; justify-content: space-between; align-items: center;
        }}
        .spark-val {{ font-size: 1.15rem; font-weight: 800; color: #f8fafc; margin-top: 2px; }}

        .chat-bubble {{
          background: rgba(20, 30, 42, 0.92);
          border: 1px solid rgba(148, 163, 184, 0.16);
          border-radius: 12px;
          padding: 10px 11px;
          font-size: 0.76rem;
          color: #cbd5e1;
          margin-top: 8px;
          line-height: 1.4;
        }}
        .ai-reply {{
          background: rgba(16, 185, 129, 0.08);
          border: 1px solid rgba(16, 185, 129, 0.28);
          border-radius: 12px;
          padding: 11px;
          font-size: 0.78rem;
          color: #e2e8f0;
          margin-top: 8px;
          line-height: 1.45;
        }}
        .meter {{ height: 6px; border-radius: 999px; background: rgba(148,163,184,0.18); margin-top: 8px; overflow: hidden; }}
        .meter-fill {{ height: 100%; width: {conf_pct}%; background: linear-gradient(90deg, #10b981, #22d3ee); }}

        .bot-grid {{
          display: grid;
          grid-template-columns: 1.4fr 1.05fr 0.85fr;
          gap: 12px;
        }}
        .q-item {{
          display: flex; justify-content: space-between; align-items: center;
          padding: 8px 0; border-bottom: 1px solid rgba(148,163,184,0.12);
          font-size: 0.78rem;
        }}
        .q-item:last-child {{ border-bottom: none; }}
        .q-name {{ font-weight: 700; color: #f1f5f9; display: flex; align-items: center; gap: 7px; }}
        .q-dot {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; }}
        .q-tag {{ font-size: 0.7rem; color: #94a3b8; margin-left: 14px; }}
        .q-age {{ font-size: 0.74rem; color: #cbd5e1; font-weight: 700; }}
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
                <svg class="holo-svg" viewBox="0 0 240 220" fill="none">
                  <defs>
                    <linearGradient id="podGlass" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stop-color="{glow}" stop-opacity="0.32"/>
                      <stop offset="55%" stop-color="#0ea5e9" stop-opacity="0.10"/>
                      <stop offset="100%" stop-color="{glow}" stop-opacity="0.38"/>
                    </linearGradient>
                    <radialGradient id="cloudCore" cx="50%" cy="50%" r="55%">
                      <stop offset="0%" stop-color="#a5f3fc" stop-opacity="0.95"/>
                      <stop offset="55%" stop-color="{glow}" stop-opacity="0.45"/>
                      <stop offset="100%" stop-color="#082f49" stop-opacity="0.1"/>
                    </radialGradient>
                  </defs>
                  <ellipse cx="120" cy="24" rx="58" ry="9" fill="#0f172a" stroke="{glow}" stroke-width="1.5"/>
                  <path d="M62 24 L62 178 C62 192 178 192 178 178 L178 24" stroke="url(#podGlass)" stroke-width="2" fill="url(#podGlass)" fill-opacity="0.22"/>
                  <ellipse cx="120" cy="110" rx="68" ry="18" stroke="{glow}" stroke-opacity="0.55" stroke-width="1.3" stroke-dasharray="6 5"/>
                  <path d="M78 128 H162 C175 128 184 119 184 107 C184 96 175 87 164 86 C159 73 147 64 133 64 C117 64 104 74 100 88 C97 87 94 87 91 87 C77 87 67 97 67 110 C67 120 72 128 78 128 Z"
                        fill="url(#cloudCore)" stroke="#e0f2fe" stroke-width="1.8"/>
                  <polyline points="82,107 102,107 111,91 122,123 134,99 145,107 160,107"
                            stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                  <ellipse cx="120" cy="182" rx="76" ry="17" fill="#061322" stroke="{glow}" stroke-width="2"/>
                  <ellipse cx="120" cy="182" rx="46" ry="9" fill="{glow}" fill-opacity="0.28"/>
                </svg>
                <div class="pod-caption">Cloud Telemetry &amp; Escalation Pod</div>
              </div>

              <div class="spark-stack">
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Heart Rate</div>
                    <div class="spark-val" style="color:#34d399;">{pulse} <span style="font-size:0.7rem;color:#94a3b8;">bpm</span></div>
                  </div>
                  <svg width="62" height="24" viewBox="0 0 62 24"><polyline points="0,16 14,14 24,5 33,20 44,10 62,12" fill="none" stroke="#34d399" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Blood Pressure</div>
                    <div class="spark-val" style="color:#38bdf8;">{bp}/80 <span style="font-size:0.7rem;color:#94a3b8;">mmHg</span></div>
                  </div>
                  <svg width="62" height="24" viewBox="0 0 62 24"><polyline points="0,18 16,12 30,15 46,7 62,11" fill="none" stroke="#38bdf8" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Oxygen SpO2</div>
                    <div class="spark-val" style="color:#a78bfa;">{spo2}%</div>
                  </div>
                  <svg width="62" height="24" viewBox="0 0 62 24"><polyline points="0,12 18,10 34,13 48,8 62,9" fill="none" stroke="#a78bfa" stroke-width="1.8"/></svg>
                </div>
                <div class="spark-card">
                  <div>
                    <div class="p-lbl">Resp Rate</div>
                    <div class="spark-val" style="color:#fbbf24;">{rr} <span style="font-size:0.7rem;color:#94a3b8;">/min</span></div>
                  </div>
                  <svg width="62" height="24" viewBox="0 0 62 24"><polyline points="0,15 15,17 28,9 43,14 62,10" fill="none" stroke="#fbbf24" stroke-width="1.8"/></svg>
                </div>
              </div>
            </div>
          </div>

          <div class="panel">
            <div class="p-lbl">AI Clinical Brief</div>
            <div class="chat-bubble">Monitor vitals trend &amp; RLS escalation status.</div>
            <div class="ai-reply">{safe_advice}</div>
            <div class="muted" style="margin-top:12px;">Confidence Score: <strong style="color:#34d399;">{conf_pct}%</strong></div>
            <div class="meter"><div class="meter-fill"></div></div>
          </div>
        </div>

        <div class="bot-grid">
          <div class="panel">
            <div class="p-lbl">Live Vitals Stream <span class="live-chip">● Synced</span></div>
            <div class="muted" style="margin-top:8px;">Real-time Plotly risk &amp; snapshot charts appear below with live Supabase rows.</div>
          </div>
          <div class="panel">
            <div class="p-lbl">Emergency Queue</div>
            {queue_html}
          </div>
          <div class="panel ring-box">
            <div class="p-lbl" style="width:100%;">Bed Occupancy</div>
            <svg width="96" height="96" viewBox="0 0 96 96" style="margin-top:4px;">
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
    components.html(html, height=560, scrolling=False)
