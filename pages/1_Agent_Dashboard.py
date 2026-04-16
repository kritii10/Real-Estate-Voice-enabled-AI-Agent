import streamlit as st

from app.core.config import APP_TITLE
from app.core.database import init_db
from app.services.dashboard import (
    fetch_appointments,
    fetch_appointments_for_lead,
    fetch_conversations,
    fetch_conversations_for_lead,
    fetch_lead_by_id,
    fetch_leads,
    filter_leads,
)
from app.services.storage import log_message, mark_last_contacted, update_lead_workflow


st.set_page_config(page_title=f"{APP_TITLE} | Dashboard", page_icon="📋", layout="wide")
init_db()

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Cormorant+Garamond:wght@600;700&display=swap');

    .stApp {
        background:
            radial-gradient(circle at top left, rgba(255, 196, 95, 0.20), transparent 28%),
            radial-gradient(circle at top right, rgba(64, 118, 255, 0.18), transparent 24%),
            linear-gradient(180deg, #f8f2e8 0%, #f5efe7 42%, #ffffff 100%);
    }

    html, body, [class*="css"]  {
        font-family: 'Manrope', sans-serif;
        color: #182230;
    }

    h1, h2, h3, h4, h5, h6,
    p, label, span, div {
        color: inherit;
    }

    [data-testid="stHeadingWithActionElements"] h1,
    [data-testid="stHeadingWithActionElements"] h2,
    [data-testid="stHeadingWithActionElements"] h3 {
        color: #182230 !important;
    }

    .stCaption,
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #546173 !important;
    }

    [data-testid="stMetricLabel"] {
        color: #6a7688 !important;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #182230 !important;
    }

    button[data-baseweb="tab"] {
        color: #6a7688 !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: #b4441e !important;
    }

    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        color: #182230;
    }

    [data-testid="stTextInput"] label,
    [data-testid="stSelectbox"] label {
        color: #182230 !important;
        font-weight: 600;
    }

    .hero-shell {
        padding: 1.6rem 1.8rem;
        border-radius: 28px;
        background: linear-gradient(135deg, rgba(20, 25, 38, 0.94), rgba(37, 44, 66, 0.88));
        color: #f8f4ed;
        box-shadow: 0 30px 80px rgba(31, 32, 50, 0.18);
        border: 1px solid rgba(255,255,255,0.08);
        margin-bottom: 1rem;
    }

    .hero-kicker {
        text-transform: uppercase;
        letter-spacing: 0.18em;
        font-size: 0.76rem;
        opacity: 0.72;
        margin-bottom: 0.35rem;
    }

    .hero-title {
        font-family: 'Cormorant Garamond', serif;
        font-size: 3rem;
        line-height: 0.92;
        margin: 0;
    }

    .hero-copy {
        max-width: 760px;
        color: rgba(248, 244, 237, 0.78);
        margin-top: 0.8rem;
        font-size: 1rem;
    }

    .metric-strip {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.9rem;
        margin-top: 1.3rem;
    }

    .metric-card {
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 22px;
        padding: 1rem 1rem 0.9rem;
        backdrop-filter: blur(16px);
    }

    .metric-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        opacity: 0.7;
    }

    .metric-value {
        font-size: 1.55rem;
        font-weight: 800;
        margin-top: 0.2rem;
    }

    .section-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.18em;
        color: #7a7268;
        margin-bottom: 0.45rem;
    }

    .property-card {
        position: relative;
        overflow: hidden;
        border-radius: 26px;
        padding: 1.15rem;
        min-height: 420px;
        color: #fffaf2;
        box-shadow: 0 28px 60px rgba(32, 34, 48, 0.14);
        margin-bottom: 1rem;
    }

    .property-image {
        width: 100%;
        height: 190px;
        object-fit: cover;
        border-radius: 18px;
        position: relative;
        z-index: 1;
        margin-bottom: 0.95rem;
        box-shadow: 0 14px 30px rgba(16, 21, 31, 0.20);
    }

    .property-card::before {
        content: "";
        position: absolute;
        inset: 0;
        background:
            linear-gradient(160deg, rgba(255,255,255,0.14), transparent 28%),
            linear-gradient(180deg, rgba(17, 17, 17, 0.02), rgba(17, 17, 17, 0.34));
        pointer-events: none;
    }

    .property-topline {
        display: flex;
        justify-content: space-between;
        gap: 0.8rem;
        align-items: center;
        position: relative;
        z-index: 1;
    }

    .property-pill {
        padding: 0.38rem 0.7rem;
        border-radius: 999px;
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.16);
        font-size: 0.72rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .property-price {
        font-size: 1.05rem;
        font-weight: 800;
    }

    .property-title {
        position: relative;
        z-index: 1;
        font-size: 1.45rem;
        font-weight: 800;
        margin-top: 1.2rem;
        line-height: 1.08;
    }

    .property-location {
        position: relative;
        z-index: 1;
        margin-top: 0.25rem;
        color: rgba(255,250,242,0.82);
        font-size: 0.95rem;
    }

    .property-summary {
        position: relative;
        z-index: 1;
        margin-top: 0.95rem;
        color: rgba(255,250,242,0.85);
        font-size: 0.93rem;
        line-height: 1.55;
    }

    .property-stats {
        position: relative;
        z-index: 1;
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-top: 1rem;
    }

    .property-stat {
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.16);
        padding: 0.42rem 0.68rem;
        border-radius: 999px;
        font-size: 0.78rem;
    }

    .property-footer {
        position: relative;
        z-index: 1;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 1.1rem;
        font-size: 0.82rem;
    }

    .property-footer a {
        color: #fffaf2;
        text-decoration: none;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Agent Dashboard")
st.caption("Lead intelligence and sales workflow in one place")

leads = fetch_leads()
appointments = fetch_appointments()
conversations = fetch_conversations()

metric_col1, metric_col2, metric_col3 = st.columns(3)
metric_col1.metric("Total leads", len(leads))
metric_col2.metric("Appointments", len(appointments))
metric_col3.metric("Messages logged", len(conversations))

st.markdown(
    f"""
    <section class="hero-shell">
        <div class="hero-kicker">Sales Operations</div>
        <h1 class="hero-title">Agent workflow,<br/>qualification, and follow-up.</h1>
        <div class="hero-copy">
            Manage qualified leads, agent assignments, conversation history, and appointments from one clean dashboard.
            The Bangalore property showcase now lives on the main app page, while this view stays focused on operations.
        </div>
        <div class="metric-strip">
            <div class="metric-card"><div class="metric-label">New Leads</div><div class="metric-value">{len(leads[leads['status'].fillna('new') == 'new']) if not leads.empty else 0}</div></div>
            <div class="metric-card"><div class="metric-label">Qualified Leads</div><div class="metric-value">{len(leads[leads['status'].fillna('') == 'qualified']) if not leads.empty else 0}</div></div>
            <div class="metric-card"><div class="metric-label">Visit Scheduled</div><div class="metric-value">{len(leads[leads['status'].fillna('') == 'visit_scheduled']) if not leads.empty else 0}</div></div>
            <div class="metric-card"><div class="metric-label">Avg Lead Score</div><div class="metric-value">{int(leads['lead_score'].fillna(0).mean()) if not leads.empty else 0}</div></div>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

pipeline_tab, ops_tab = st.tabs(["Lead Pipeline", "Operations"])

with pipeline_tab:
    filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
    search_query = filter_col1.text_input("Search leads")
    priority_filter = filter_col2.selectbox("Priority", ["All", "hot", "warm", "cold"])
    status_filter = filter_col3.selectbox(
        "Status",
        ["All", "new", "contacted", "qualified", "visit_scheduled", "closed", "lost"],
    )
    intent_filter = filter_col4.selectbox("Intent", ["All", "buy", "rent", "invest"])

    filtered_leads = filter_leads(
        leads,
        query=search_query,
        priority=priority_filter,
        status=status_filter,
        intent=intent_filter,
    )

    st.subheader("Lead Queue")
    st.dataframe(filtered_leads, use_container_width=True)

    lead_options = ["None"]
    if not filtered_leads.empty:
        lead_options.extend(
            [
                f"{int(row['id'])} - {row['name'] or 'Unknown'} - {row['priority'] or 'unscored'}"
                for _, row in filtered_leads.iterrows()
            ]
        )

    selected_label = st.selectbox("Open lead", lead_options)
    selected_lead_id = None
    if selected_label != "None":
        selected_lead_id = int(selected_label.split(" - ", 1)[0])

    if selected_lead_id is not None:
        selected_lead = fetch_lead_by_id(selected_lead_id)
        lead_conversations = fetch_conversations_for_lead(selected_lead_id)
        lead_appointments = fetch_appointments_for_lead(selected_lead_id)

        detail_col1, detail_col2 = st.columns([1.2, 1])
        with detail_col1:
            st.subheader("Lead Details")
            metric_col1, metric_col2, metric_col3 = st.columns(3)
            metric_col1.metric("Priority", (selected_lead.get("priority") or "cold").title())
            metric_col2.metric("Lead Score", str(selected_lead.get("lead_score") or 0))
            metric_col3.metric("Urgency", (selected_lead.get("urgency") or "low").title())
            st.markdown(f"**Summary:** {selected_lead.get('summary') or 'No summary available yet.'}")
            st.dataframe(
                {
                    "Field": [
                        "Name",
                        "Phone",
                        "Intent",
                        "Budget",
                        "Preferred Location",
                        "Property Type",
                        "Bedrooms",
                        "Timeline",
                        "Status",
                        "Assigned To",
                    ],
                    "Value": [
                        selected_lead.get("name") or "Not captured",
                        selected_lead.get("phone") or "Not captured",
                        selected_lead.get("intent") or "Not captured",
                        selected_lead.get("budget") or "Not captured",
                        selected_lead.get("preferred_location") or "Not captured",
                        selected_lead.get("property_type") or "Not captured",
                        selected_lead.get("bedrooms") or "Not captured",
                        selected_lead.get("timeline") or "Not captured",
                        selected_lead.get("status") or "new",
                        selected_lead.get("assigned_to") or "Unassigned",
                    ],
                },
                hide_index=True,
                use_container_width=True,
            )

            st.subheader("Conversation")
            if lead_conversations.empty:
                st.caption("No conversation linked to this lead yet.")
            else:
                for _, row in lead_conversations.iterrows():
                    with st.chat_message(row["role"]):
                        st.markdown(row["message"])

        with detail_col2:
            st.subheader("Workflow Actions")
            status_value = st.selectbox(
                "Update status",
                ["new", "contacted", "qualified", "visit_scheduled", "closed", "lost"],
                index=["new", "contacted", "qualified", "visit_scheduled", "closed", "lost"].index(
                    selected_lead.get("status") or "new"
                )
                if (selected_lead.get("status") or "new") in ["new", "contacted", "qualified", "visit_scheduled", "closed", "lost"]
                else 0,
            )
            assigned_to = st.text_input("Assigned agent", value=selected_lead.get("assigned_to") or "")
            follow_up_notes = st.text_area(
                "Follow-up notes",
                value=selected_lead.get("follow_up_notes") or "",
                height=140,
            )
            if st.button("Save workflow update", use_container_width=True):
                update_lead_workflow(selected_lead_id, status_value, assigned_to, follow_up_notes)
                st.success("Lead workflow updated.")
                st.rerun()

            if st.button("Mark contacted now", use_container_width=True):
                mark_last_contacted(selected_lead_id)
                log_message("assistant", "Agent follow-up marked from dashboard.", selected_lead_id)
                st.success("Last contacted timestamp updated.")
                st.rerun()

            st.subheader("Appointments for Lead")
            if lead_appointments.empty:
                st.caption("No appointments for this lead.")
            else:
                st.dataframe(lead_appointments, use_container_width=True)

with ops_tab:
    st.subheader("Appointments")
    st.dataframe(appointments, use_container_width=True)

    st.subheader("Conversation Log")
    st.dataframe(conversations, use_container_width=True)
