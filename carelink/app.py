    with right:
        live_panel(sb, p)

    st.write("")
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
        .limit(5)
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
    """Full-width telemetry stage, checkups table & side-by-side graphs."""
    st.markdown('<div class="section-card"><div class="section-label">Telemetry Stage & History</div>', unsafe_allow_html=True)
    al = (
        sb.table("alerts")
        .select("*")
        .eq("patient_id", p["id"])
        .order("sent_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
    adv = (
        sb.table("advice")
        .select("*")
        .eq("patient_id", p["id"])
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
    df = show_checkups(sb, p["id"], 10)
    if df is not None and not df.empty:
        latest = df.iloc[0]
        alert_state = al[0]["status"] if al else ("unsafe" if bool(latest["is_unsafe"]) else "safe")
        adv_text = adv[0]["advice_text"] if adv else None
        render_pulse_stage(
            p["full_name"],
            f"{p.get('ward') or '-'} • Bed {p.get('bed_no') or '-'}",
            {
                "pulse": int(latest["Pulse"]),
                "bp": int(latest["BP"]),
                "spo2": int(latest["SpO2"]),
                "rr": int(latest["Breathing"]),
                "temp": float(latest["Temp"]),
                "score": int(latest["Score"]),
            },
            alert_status=alert_state,
            advice_snippet=adv_text,
        )
        fig1, fig2 = build_vitals_figures(df, p["full_name"])
        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(fig1, use_container_width=True)
        with g2:
            st.plotly_chart(fig2, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)
