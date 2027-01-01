def render_command_deck(title_name, subtitle_text, patients, open_alerts_count, latest_vitals=None, advice_text=None):
    """Bento-style dark command deck inspired by the reference dashboard."""
    v = latest_vitals or {"pulse": 72, "bp": 120, "spo2": 98, "rr": 18, "score": 0}
    occupied_pct = min(100, max(12, len(patients) * 14)) if patients else 0

    st.markdown(
        f"""
        <style>
            .bento-grid {{
                display: grid;
                grid-template-columns: 1.05fr 1.7fr 0.95fr;
                gap: 14px;
                margin-bottom: 14px;
            }}
            .bento-card {{
                background: linear-gradient(180deg, rgba(14, 24, 38, 0.96) 0%, rgba(7, 13, 22, 0.98) 100%);
                border: 1px solid rgba(45, 212, 191, 0.22);
                border-radius: 16px;
                padding: 16px;
                box-shadow: 0 14px 30px rgba(0, 0, 0, 0.42);
            }}
            .holo-stage {{
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                min-height: 255px;
                background: radial-gradient(circle at 50% 45%, rgba(16, 185, 129, 0.22), rgba(6, 182, 212, 0.06) 55%, transparent 75%);
                border-radius: 14px;
                border: 1px solid rgba(16, 185, 129, 0.2);
            }}
            .vital-mini-grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 10px;
                margin-top: 12px;
            }}
            .vital-tile {{
                background: rgba(15, 23, 42, 0.9);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 12px;
                padding: 10px 12px;
            }}
            .vital-k {{ font-size: 0.7rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.06em; }}
            .vital-v {{ font-size: 1.35rem; font-weight: 800; color: #34d399; margin-top: 2px; }}
            .ai-bubble {{
                background: rgba(16, 185, 129, 0.1);
                border-left: 3px solid #10b981;
                border-radius: 10px;
                padding: 10px 12px;
                font-size: 0.84rem;
                color: #e2e8f0;
                margin-top: 8px;
            }}
            @media (max-width: 1100px) {{
                .bento-grid {{ grid-template-columns: 1fr; }}
            }}
        </style>
        <div class="bento-grid">
            <div style="display:flex;flex-direction:column;gap:14px;">
                <div class="bento-card">
                    <div class="vital-k">Patient Overview <span style="color:#34d399;margin-left:6px;">● Live</span></div>
                    <div style="font-size:2.1rem;font-weight:800;color:#fff;margin-top:4px;">{len(patients)}</div>
                    <div style="font-size:0.8rem;color:#94a3b8;">Active monitored profiles</div>
                </div>
                <div class="bento-card" style="border-color:rgba(245,158,11,0.35);">
                    <div class="vital-k" style="color:#fbbf24;">Critical / Open Alerts</div>
                    <div style="font-size:2rem;font-weight:800;color:#fb923c;margin-top:4px;">{open_alerts_count}</div>
                    <div style="font-size:0.8rem;color:#cbd5e1;">Needs clinical review</div>
                </div>
            </div>

            <div class="bento-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <div>
                        <div style="font-weight:800;color:#fff;">{title_name}</div>
                        <div style="font-size:0.78rem;color:#94a3b8;">{subtitle_text}</div>
                    </div>
                    <span class="cl-chip">NEWS2: {v['score']}</span>
                </div>
                <div class="holo-stage">
                    <svg width="118" height="118" viewBox="0 0 120 120" fill="none">
                        <circle cx="60" cy="60" r="52" stroke="rgba(16,185,129,0.28)" stroke-width="1.5" stroke-dasharray="5 5"/>
                        <path d="M60 96C60 96 24 72 24 46C24 34 33 26 44 26C51 26 57 30 60 36C63 30 69 26 76 26C87 26 96 34 96 46C96 72 60 96 60 96Z"
                              fill="rgba(16,185,129,0.22)" stroke="#34d399" stroke-width="2.5"/>
                        <polyline points="34,60 48,60 54,46 63,76 70,56 86,56"
                                  stroke="#6ee7b7" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                    <div style="font-size:0.76rem;color:#6ee7b7;letter-spacing:0.08em;text-transform:uppercase;margin-top:6px;">
                        Telemetry Core Active
                    </div>
                </div>
                <div class="vital-mini-grid">
                    <div class="vital-tile"><div class="vital-k">Pulse / HR</div><div class="vital-v">{v['pulse']} <span style="font-size:0.75rem;color:#94a3b8;">bpm</span></div></div>
                    <div class="vital-tile"><div class="vital-k">Blood Pressure</div><div class="vital-v">{v['bp']}/80 <span style="font-size:0.75rem;color:#94a3b8;">mmHg</span></div></div>
                    <div class="vital-tile"><div class="vital-k">Oxygen SpO2</div><div class="vital-v">{v['spo2']}%</div></div>
                    <div class="vital-tile"><div class="vital-k">Resp Rate</div><div class="vital-v">{v['rr']} <span style="font-size:0.75rem;color:#94a3b8;">/min</span></div></div>
                </div>
            </div>

            <div class="bento-card">
                <div style="font-weight:800;color:#fff;">Clinical Decision Brief</div>
                <div style="font-size:0.78rem;color:#94a3b8;margin-top:2px;">NEWS2 + Doctor Guidance</div>
                <div class="ai-bubble">
                    {advice_text or "No recent advice recorded. Monitor vitals trend and escalation status."}
                </div>
                <div style="margin-top:16px;">
                    <div class="vital-k">Ward Occupancy Estimate</div>
                    <div style="font-size:1.5rem;font-weight:800;color:#34d399;margin-top:2px;">{occupied_pct}%</div>
                    <div style="height:8px;background:#1e293b;border-radius:999px;overflow:hidden;margin-top:6px;">
                        <div style="width:{occupied_pct}%;height:100%;background:linear-gradient(90deg,#10b981,#06b6d4);"></div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
