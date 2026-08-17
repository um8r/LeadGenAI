"""LeadGenAI - Streamlit dashboard.

Talks to the FastAPI backend (see backend/main.py) over HTTP via
api_client.py. Run with:  streamlit run frontend/app.py
(with the backend already running, e.g. `python run.py`)
"""
import json

import pandas as pd
import plotly.express as px
import streamlit as st

import api_client as api

st.set_page_config(page_title="LeadGenAI", page_icon="🎯", layout="wide")

# ---------------------------------------------------------------- styling --
st.markdown(
    """
    <style>
    .stApp { background-color: #0e1117; }
    div[data-testid="stMetric"] {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 14px 16px;
    }
    .status-badge {
        display: inline-block; padding: 3px 10px; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600;
    }
    .badge-hot { background: rgba(255,70,70,0.18); color: #ff6b6b; }
    .badge-qualified { background: rgba(60,180,120,0.18); color: #4dd68a; }
    .badge-potential { background: rgba(255,190,60,0.18); color: #ffcc55; }
    .badge-low { background: rgba(150,150,150,0.18); color: #b5b5b5; }
    </style>
    """,
    unsafe_allow_html=True,
)

STATUS_BADGE_CLASS = {
    "Hot": "badge-hot",
    "Qualified": "badge-qualified",
    "Potential": "badge-potential",
    "Low Priority": "badge-low",
}


def status_badge(status: str) -> str:
    cls = STATUS_BADGE_CLASS.get(status, "badge-low")
    return f'<span class="status-badge {cls}">{status}</span>'


def safe_json(text, default):
    try:
        return json.loads(text) if text else default
    except (json.JSONDecodeError, TypeError):
        return default


# ------------------------------------------------------------ sidebar nav --
st.sidebar.title("🎯 LeadGenAI")
st.sidebar.caption("AI-Powered B2B Lead Generation & Intelligent Outreach Automation")

root_info = api.get("/") or {}
if root_info.get("demo_mode"):
    st.sidebar.warning("Demo Mode is ON — leads shown may include demo data.")
if not root_info.get("claude_configured"):
    st.sidebar.info("No ANTHROPIC_API_KEY configured — AI steps use rule-based fallbacks.")

page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Create Campaign", "Leads", "Analytics"],
    label_visibility="collapsed",
)

if "selected_lead_id" not in st.session_state:
    st.session_state.selected_lead_id = None

# ------------------------------------------------------------------------ #
# DASHBOARD
# ------------------------------------------------------------------------ #
if page == "Dashboard":
    st.title("Dashboard")

    analytics = api.get("/api/analytics")
    if analytics:
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Leads", analytics["total_leads"])
        c2.metric("Hot Leads", analytics["hot_leads"])
        c3.metric("Qualified Leads", analytics["qualified_leads"])
        c4.metric("Potential Leads", analytics["potential_leads"])
        c5.metric("Avg Lead Score", analytics["average_score"])
        c6.metric("Conversion-ready", analytics["hot_leads"] + analytics["qualified_leads"])

        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            status_counts = {
                "Hot": analytics["hot_leads"],
                "Qualified": analytics["qualified_leads"],
                "Potential": analytics["potential_leads"],
                "Low Priority": analytics["low_priority_leads"],
            }
            df_status = pd.DataFrame({"Status": status_counts.keys(), "Count": status_counts.values()})
            fig = px.pie(df_status, names="Status", values="Count", title="Lead Status Distribution", hole=0.45)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            if analytics["leads_by_industry"]:
                df_ind = pd.DataFrame(
                    {"Industry": analytics["leads_by_industry"].keys(), "Count": analytics["leads_by_industry"].values()}
                )
                fig2 = px.bar(df_ind, x="Industry", y="Count", title="Leads by Industry")
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No leads yet — create a campaign to get started.")

        col3, col4 = st.columns(2)
        with col3:
            leads = api.get("/api/leads") or []
            if leads:
                df_scores = pd.DataFrame({"Score": [l["lead_score"] for l in leads]})
                fig3 = px.histogram(df_scores, x="Score", nbins=20, title="Score Distribution")
                st.plotly_chart(fig3, use_container_width=True)

        with col4:
            if analytics["leads_by_campaign"]:
                df_camp = pd.DataFrame(
                    {"Campaign": analytics["leads_by_campaign"].keys(), "Count": analytics["leads_by_campaign"].values()}
                )
                fig4 = px.bar(df_camp, x="Campaign", y="Count", title="Leads by Campaign")
                st.plotly_chart(fig4, use_container_width=True)
    else:
        st.info("Backend not reachable yet, or no data. Make sure `python run.py` is running.")

# ------------------------------------------------------------------------ #
# CREATE CAMPAIGN
# ------------------------------------------------------------------------ #
elif page == "Create Campaign":
    st.title("Create Campaign")

    with st.form("campaign_form"):
        name = st.text_input("Campaign Name", placeholder="e.g. AI Automation for Restaurants")
        col1, col2 = st.columns(2)
        with col1:
            target_industry = st.text_input("Target Industry", placeholder="Restaurants")
            keywords = st.text_input("Keywords", placeholder="AI customer support, automation")
            target_role = st.text_input("Target Decision Maker", placeholder="Owner")
        with col2:
            target_location = st.text_input("Target Location", placeholder="Austin, TX")
            min_size = st.number_input("Minimum Company Size", min_value=0, value=1)
            max_size = st.number_input("Maximum Company Size", min_value=0, value=200)
        ideal_customer = st.text_area(
            "Ideal Customer Profile",
            placeholder="Describe the kind of business that's a great fit...",
        )
        lead_count = st.slider("Number of leads to generate", 5, 15, 15)
        submitted = st.form_submit_button("Generate Leads", type="primary")

    if submitted:
        if not name:
            st.error("Campaign name is required.")
        else:
            campaign = api.post("/api/campaigns", json_body={
                "name": name,
                "target_industry": target_industry,
                "target_location": target_location,
                "target_keywords": keywords,
                "ideal_customer_description": ideal_customer,
                "target_role": target_role,
                "min_company_size": int(min_size),
                "max_company_size": int(max_size),
            })
            if campaign:
                steps = [
                    "Discovering companies",
                    "Researching companies",
                    "AI qualification",
                    "Lead scoring",
                    "Personalizing outreach",
                    "Saving leads",
                ]
                progress = st.progress(0, text=steps[0])
                for i, step in enumerate(steps[:-1]):
                    progress.progress(int((i + 1) / len(steps) * 100), text=step)
                leads = api.post(f"/api/campaigns/{campaign['id']}/generate", params={"limit": lead_count})
                progress.progress(100, text="Saving leads")

                if leads is not None:
                    st.success(f"Generated {len(leads)} leads for '{name}'.")
                    df = pd.DataFrame([{
                        "Company": l["company_name"],
                        "Industry": l["industry"],
                        "Location": l["location"],
                        "Score": l["lead_score"],
                        "Status": l["lead_status"],
                    } for l in leads])
                    st.dataframe(df, use_container_width=True)

# ------------------------------------------------------------------------ #
# LEADS
# ------------------------------------------------------------------------ #
elif page == "Leads":
    st.title("Leads")

    campaigns = api.get("/api/campaigns") or []
    campaign_options = {"All Campaigns": None}
    campaign_options.update({c["name"]: c["id"] for c in campaigns})

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        status_filter = st.selectbox("Status", ["All", "Hot", "Qualified", "Potential", "Low Priority"])
    with f2:
        industry_filter = st.text_input("Industry contains")
    with f3:
        location_filter = st.text_input("Location contains")
    with f4:
        campaign_filter = st.selectbox("Campaign", list(campaign_options.keys()))

    params = {}
    if status_filter != "All":
        params["status"] = status_filter
    if industry_filter:
        params["industry"] = industry_filter
    if location_filter:
        params["location"] = location_filter
    if campaign_options[campaign_filter]:
        params["campaign_id"] = campaign_options[campaign_filter]

    colx, coly, colz = st.columns(3)
    if colx.button("⬇️ Export All"):
        csv_bytes = api.get_csv("/api/leads/export", params={"scope": "all"})
        if csv_bytes:
            st.download_button("Download all_leads.csv", csv_bytes, "all_leads.csv", "text/csv")
    if coly.button("⬇️ Export Qualified"):
        csv_bytes = api.get_csv("/api/leads/export", params={"scope": "qualified"})
        if csv_bytes:
            st.download_button("Download qualified_leads.csv", csv_bytes, "qualified_leads.csv", "text/csv")
    if colz.button("⬇️ Export Hot"):
        csv_bytes = api.get_csv("/api/leads/export", params={"scope": "hot"})
        if csv_bytes:
            st.download_button("Download hot_leads.csv", csv_bytes, "hot_leads.csv", "text/csv")

    leads = api.get("/api/leads", params=params) or []

    if not leads:
        st.info("No leads match these filters yet.")
    else:
        for lead in leads:
            with st.container(border=True):
                c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 1, 1])
                c1.markdown(f"**{lead['company_name']}**  \n{lead['website'] or '—'}")
                c2.write(lead["industry"] or "—")
                c3.write(lead["location"] or "—")
                c4.metric("Score", lead["lead_score"], label_visibility="collapsed")
                c4.markdown(status_badge(lead["lead_status"]), unsafe_allow_html=True)
                if c5.button("View", key=f"view_{lead['id']}"):
                    st.session_state.selected_lead_id = lead["id"]
                    st.rerun()

    if st.session_state.selected_lead_id:
        lead_id = st.session_state.selected_lead_id
        lead = api.get(f"/api/leads/{lead_id}")
        if lead:
            st.divider()
            st.subheader(f"📋 {lead['company_name']}")
            if st.button("✕ Close detail view"):
                st.session_state.selected_lead_id = None
                st.rerun()

            d1, d2 = st.columns([2, 1])
            with d1:
                st.markdown(f"**Website:** {lead['website'] or 'Unknown'}")
                st.markdown(f"**Industry:** {lead['industry'] or 'Unknown'}")
                st.markdown(f"**Location:** {lead['location'] or 'Unknown'}")
                st.markdown(f"**Company size:** {lead['company_size'] or 'Unknown'}")
                st.markdown(f"**Decision maker:** {lead['contact_name'] or 'Unknown'} ({lead['contact_role'] or 'Unknown'})")
                st.markdown("**Company description:**")
                st.write(lead["company_description"] or "Not available.")

                st.markdown("**AI summary:**")
                st.write(lead["ai_summary"] or "Not available.")

                pain_points = safe_json(lead["pain_points"], [])
                st.markdown("**Pain points:**")
                st.write("\n".join(f"- {p}" for p in pain_points) or "None identified.")

            with d2:
                st.metric("Lead Score", lead["lead_score"])
                st.markdown(status_badge(lead["lead_status"]), unsafe_allow_html=True)
                breakdown = safe_json(lead["score_breakdown"], {})
                if breakdown:
                    st.markdown("**Score breakdown:**")
                    for k, v in breakdown.items():
                        if k != "total":
                            st.write(f"- {k.replace('_', ' ').title()}: {v}")

            st.markdown("**Qualification reason:**")
            st.write(lead["qualification_reason"] or "Not available.")

            m1, m2 = st.columns(2)
            with m1:
                st.markdown("**Matching factors:**")
                for f in safe_json(lead["matching_factors"], []):
                    st.write(f"✅ {f}")
            with m2:
                st.markdown("**Negative factors:**")
                for f in safe_json(lead["negative_factors"], []):
                    st.write(f"⚠️ {f}")

            st.divider()
            st.markdown("### ✉️ AI-generated outreach — Review required")
            with st.form(f"outreach_form_{lead_id}"):
                subject = st.text_input("Subject", value=lead["personalized_subject"])
                message = st.text_area("Message", value=lead["personalized_message"], height=200)
                save_col, approve_col, reject_col = st.columns(3)
                save_clicked = save_col.form_submit_button("Save Edits")
                approve_clicked = approve_col.form_submit_button("✅ Approve")
                reject_clicked = reject_col.form_submit_button("❌ Reject")

            if save_clicked:
                api.put(f"/api/leads/{lead_id}", json_body={
                    "personalized_subject": subject, "personalized_message": message,
                })
                st.success("Saved.")
                st.rerun()
            if approve_clicked:
                api.post(f"/api/leads/{lead_id}/approve-outreach", params={"decision": "Approved"})
                st.success("Outreach approved. Sending is disabled unless a real email provider is configured.")
                st.rerun()
            if reject_clicked:
                api.post(f"/api/leads/{lead_id}/approve-outreach", params={"decision": "Rejected"})
                st.warning("Outreach rejected.")
                st.rerun()

            st.caption(f"Outreach status: **{lead['outreach_status']}**")

            st.divider()
            a1, a2, a3 = st.columns(3)
            if a1.button("Mark as Contacted"):
                api.put(f"/api/leads/{lead_id}", json_body={"lead_status": lead["lead_status"], "outreach_status": "Contacted"})
                st.rerun()
            if a2.button("Mark as Qualified"):
                api.put(f"/api/leads/{lead_id}", json_body={"lead_status": "Qualified"})
                st.rerun()
            if a3.button("Reject Lead"):
                api.put(f"/api/leads/{lead_id}", json_body={"lead_status": "Low Priority"})
                st.rerun()

# ------------------------------------------------------------------------ #
# ANALYTICS
# ------------------------------------------------------------------------ #
elif page == "Analytics":
    st.title("Analytics")
    analytics = api.get("/api/analytics")
    if not analytics:
        st.info("No analytics available yet.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Qualification Rate", f"{analytics['qualification_rate']}%")
        c2.metric("Average Score", analytics["average_score"])
        c3.metric("Total Leads", analytics["total_leads"])

        if analytics["leads_by_day"]:
            df_trend = pd.DataFrame(
                {"Date": list(analytics["leads_by_day"].keys()), "Leads": list(analytics["leads_by_day"].values())}
            ).sort_values("Date")
            st.plotly_chart(px.line(df_trend, x="Date", y="Leads", title="Lead Creation Trend", markers=True),
                             use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            if analytics["leads_by_industry"]:
                df = pd.DataFrame({"Industry": analytics["leads_by_industry"].keys(),
                                    "Count": analytics["leads_by_industry"].values()})
                st.plotly_chart(px.bar(df, x="Industry", y="Count", title="Leads by Industry"), use_container_width=True)
        with col2:
            if analytics["leads_by_location"]:
                df = pd.DataFrame({"Location": analytics["leads_by_location"].keys(),
                                    "Count": analytics["leads_by_location"].values()})
                st.plotly_chart(px.bar(df, x="Location", y="Count", title="Leads by Location"), use_container_width=True)
