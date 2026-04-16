import json
import re
from html import escape
from textwrap import dedent

import streamlit as st
import streamlit.components.v1 as components

from app.core.config import APP_TAGLINE, APP_TITLE
from app.core.database import init_db
from app.data.loaders import load_global_properties
from app.services.assistant import (
    RealEstateAssistant,
    build_summary,
    compute_lead_intelligence,
    summarize_preferences,
)
from app.services.extractor import LeadState, is_valid_phone, lead_completion_status
from app.services.storage import create_appointment, log_message, save_lead
from app.services.validation import validate_booking_request, validate_lead_for_save
from app.services.voice import VoiceTranscriptionError, transcribe_audio


st.set_page_config(page_title=APP_TITLE, page_icon="🏠", layout="wide")
init_db()

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,700&display=swap');

    .stApp {
        background:
            radial-gradient(circle at top left, rgba(52, 152, 219, 0.14), transparent 25%),
            radial-gradient(circle at top right, rgba(255, 179, 71, 0.18), transparent 22%),
            linear-gradient(180deg, #fbf7f0 0%, #f6f0e7 48%, #ffffff 100%);
    }

    html, body, [class*="css"] {
        font-family: 'Manrope', sans-serif;
        color: #182230;
    }

    .hero-panel {
        padding: 1.5rem 1.7rem;
        border-radius: 28px;
        background:
            linear-gradient(135deg, rgba(15, 23, 42, 0.94), rgba(30, 41, 59, 0.90)),
            linear-gradient(120deg, #1d3557, #314e7d);
        color: #fffaf2;
        box-shadow: 0 30px 80px rgba(21, 25, 40, 0.18);
        border: 1px solid rgba(255,255,255,0.08);
        margin-bottom: 1rem;
        overflow: hidden;
    }

    .hero-kicker {
        text-transform: uppercase;
        letter-spacing: 0.18em;
        font-size: 0.75rem;
        color: rgba(255, 250, 242, 0.82);
    }

    .hero-live {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.38rem 0.7rem;
        border-radius: 999px;
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.1);
        margin-bottom: 0.85rem;
        font-size: 0.74rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: rgba(255, 250, 242, 0.86);
        font-weight: 700;
    }

    .hero-live-dot {
        width: 0.55rem;
        height: 0.55rem;
        border-radius: 999px;
        background: #ff9f1c;
        box-shadow: 0 0 0 rgba(255,159,28,0.55);
        animation: pulseGlow 1.8s infinite;
    }

    .hero-title {
        font-family: 'Fraunces', serif;
        font-size: 3rem;
        line-height: 0.95;
        margin: 0.45rem 0 0;
        max-width: 760px;
    }

    .hero-copy {
        max-width: 760px;
        margin-top: 0.9rem;
        color: rgba(255,250,242,0.92);
        line-height: 1.65;
        font-size: 1rem;
    }

    .panel-card {
        background: rgba(255,255,255,0.92);
        border: 1px solid rgba(16, 24, 40, 0.10);
        border-radius: 24px;
        padding: 1rem;
        box-shadow: 0 18px 42px rgba(29, 35, 55, 0.06);
        margin-bottom: 1rem;
        color: #182230;
    }

    .section-kicker {
        text-transform: uppercase;
        letter-spacing: 0.16em;
        font-size: 0.72rem;
        color: #5f6b7a;
        margin-bottom: 0.3rem;
    }

    .snapshot-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.7rem;
        margin-top: 0.7rem;
    }

    .snapshot-item {
        background: linear-gradient(180deg, rgba(244,247,251,0.96), rgba(255,255,255,0.98));
        border: 1px solid rgba(24, 34, 48, 0.08);
        border-radius: 18px;
        padding: 0.8rem 0.85rem;
    }

    .snapshot-label {
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        color: #6a7688;
        margin-bottom: 0.25rem;
    }

    .snapshot-value {
        color: #182230;
        font-size: 1rem;
        font-weight: 700;
        line-height: 1.35;
    }

    .chip-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.8rem;
    }

    .info-chip {
        padding: 0.42rem 0.7rem;
        border-radius: 999px;
        background: #eef3f8;
        border: 1px solid rgba(24, 34, 48, 0.08);
        color: #314055;
        font-size: 0.78rem;
        font-weight: 600;
    }

    .panel-card p,
    .panel-card li,
    .panel-card div,
    .panel-card label,
    .panel-card span {
        color: #182230;
    }

    .stCaption {
        color: #445065 !important;
    }

    [data-testid="stMarkdownContainer"] p {
        color: #182230;
    }

    [data-testid="stChatMessageContent"] p {
        color: #182230;
    }

    [data-testid="stSelectbox"] label,
    [data-testid="stDateInput"] label,
    [data-testid="stTextInput"] label,
    [data-testid="stTextArea"] label,
    [data-testid="stToggle"] label {
        color: #182230 !important;
        font-weight: 600;
    }

    .rec-card {
        position: relative;
        overflow: hidden;
        border-radius: 24px;
        padding: 1rem 1rem 0.95rem;
        margin-bottom: 0.9rem;
        background:
            radial-gradient(circle at top right, rgba(255,255,255,0.16), transparent 25%),
            linear-gradient(145deg, #335c67, #1c2a38 70%);
        color: #fff8f0;
        box-shadow: 0 22px 50px rgba(24, 32, 46, 0.14);
    }

    .rec-thumb {
        height: 160px;
        border-radius: 18px;
        padding: 0.9rem;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        position: relative;
        overflow: hidden;
    }

    .rec-thumb-image {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
    }

    .rec-thumb::before {
        content: "";
        position: absolute;
        inset: 0;
        background:
            linear-gradient(135deg, rgba(255,255,255,0.12), transparent 40%),
            linear-gradient(180deg, rgba(13,17,23,0.08), rgba(13,17,23,0.45));
        z-index: 1;
    }

    .rec-thumb::after {
        content: "";
        position: absolute;
        inset: 0;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.12), transparent);
        transform: translateX(-100%);
        animation: shimmer 3.2s infinite;
        z-index: 2;
    }

    .rec-thumb-top {
        position: relative;
        z-index: 1;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .rec-thumb-badge {
        padding: 0.35rem 0.6rem;
        border-radius: 999px;
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.18);
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #fffaf2;
    }

    .rec-thumb-icon {
        width: 2.2rem;
        height: 2.2rem;
        border-radius: 14px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.16);
        font-size: 1rem;
    }

    .rec-thumb-bottom {
        position: relative;
        z-index: 1;
    }

    .rec-thumb-title {
        font-size: 1rem;
        font-weight: 800;
        color: #fffaf2;
    }

    .rec-thumb-sub {
        margin-top: 0.2rem;
        font-size: 0.82rem;
        color: rgba(255,250,242,0.82);
    }

    .rec-title {
        font-size: 1.2rem;
        font-weight: 800;
        line-height: 1.1;
    }

    .rec-location {
        margin-top: 0.28rem;
        color: rgba(255,248,240,0.8);
        font-size: 0.92rem;
    }

    .rec-price {
        margin-top: 0.85rem;
        font-size: 1.1rem;
        font-weight: 800;
    }

    .rec-stats {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.8rem;
    }

    .rec-pill {
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.14);
        border-radius: 999px;
        padding: 0.36rem 0.62rem;
        font-size: 0.78rem;
    }

    .rec-copy {
        margin-top: 0.85rem;
        color: rgba(255,248,240,0.86);
        line-height: 1.55;
        font-size: 0.9rem;
    }

    .showcase-grid {
        margin-top: 0.7rem;
    }

    .showcase-card {
        position: relative;
        overflow: hidden;
        border-radius: 26px;
        padding: 1rem;
        background: linear-gradient(145deg, #17324b, #101a29 72%);
        color: #fff9f0;
        box-shadow: 0 22px 52px rgba(18, 24, 36, 0.16);
        min-height: 395px;
        margin-bottom: 0.8rem;
    }

    .showcase-image {
        width: 100%;
        height: 190px;
        object-fit: cover;
        border-radius: 18px;
        margin-bottom: 0.9rem;
    }

    .showcase-pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.8rem;
    }

    .showcase-pill {
        border-radius: 999px;
        padding: 0.35rem 0.62rem;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.12);
        font-size: 0.77rem;
    }

    .showcase-title {
        font-size: 1.25rem;
        font-weight: 800;
        line-height: 1.12;
        color: #fff9f0;
    }

    .showcase-location {
        margin-top: 0.2rem;
        color: rgba(255,249,240,0.8);
        font-size: 0.92rem;
    }

    .showcase-summary {
        margin-top: 0.75rem;
        color: rgba(255,249,240,0.86);
        line-height: 1.52;
        font-size: 0.9rem;
    }

    .detail-card {
        border-radius: 24px;
        padding: 1rem;
        background: linear-gradient(180deg, rgba(250,252,255,0.98), rgba(243,247,252,0.98));
        border: 1px solid rgba(24, 34, 48, 0.08);
        box-shadow: 0 16px 38px rgba(29, 35, 55, 0.06);
        margin-top: 0.9rem;
    }

    .chat-stack {
        display: flex;
        flex-direction: column;
        gap: 0.9rem;
        margin-top: 0.8rem;
        margin-bottom: 0.8rem;
    }

    .chat-row {
        display: flex;
        width: 100%;
    }

    .chat-row.assistant {
        justify-content: flex-start;
    }

    .chat-row.user {
        justify-content: flex-end;
    }

    .chat-bubble {
        max-width: 82%;
        border-radius: 22px;
        padding: 0.95rem 1rem;
        box-shadow: 0 18px 34px rgba(26, 33, 48, 0.08);
        display: flex;
        gap: 0.8rem;
        align-items: flex-start;
    }

    .chat-row.assistant .chat-bubble {
        background: linear-gradient(180deg, rgba(255,250,243,0.98), rgba(250,242,230,0.98));
        border: 1px solid rgba(201, 154, 92, 0.24);
        color: #2a3443;
    }

    .chat-row.user .chat-bubble {
        background: linear-gradient(145deg, #243b67, #17263f);
        border: 1px solid rgba(36, 59, 103, 0.16);
        color: #f8f4ed;
    }

    .chat-role {
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        margin-bottom: 0.4rem;
        font-weight: 800;
    }

    .chat-icon {
        flex: 0 0 auto;
        width: 2rem;
        height: 2rem;
        border-radius: 14px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.95rem;
        margin-top: 0.1rem;
    }

    .chat-row.assistant .chat-icon {
        background: rgba(255, 165, 0, 0.14);
        border: 1px solid rgba(201, 154, 92, 0.24);
    }

    .chat-row.user .chat-icon {
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.16);
    }

    .chat-content {
        min-width: 0;
    }

    .chat-row.assistant .chat-role {
        color: #a45b1f;
    }

    .chat-row.user .chat-role {
        color: rgba(248, 244, 237, 0.78);
    }

    .chat-text {
        line-height: 1.6;
        font-size: 0.96rem;
        white-space: pre-wrap;
    }

    .input-shell {
        margin-top: 0.95rem;
        padding: 1rem;
        border-radius: 22px;
        background: linear-gradient(180deg, rgba(247,249,252,0.96), rgba(255,255,255,0.98));
        border: 1px solid rgba(24, 34, 48, 0.08);
        box-shadow: 0 12px 32px rgba(29, 35, 55, 0.06);
    }

    .input-title {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.16em;
        color: #6a7688;
        margin-bottom: 0.35rem;
        font-weight: 800;
    }

    .input-copy {
        color: #556274;
        font-size: 0.92rem;
        line-height: 1.55;
        margin-bottom: 0.8rem;
    }

    [data-testid="stAudioInput"] {
        background: linear-gradient(145deg, #1f2937, #111827);
        border-radius: 18px;
        padding: 0.35rem 0.55rem;
        border: 1px solid rgba(255,255,255,0.06);
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.04);
    }

    [data-testid="stAudioInput"] label,
    [data-testid="stAudioInput"] span,
    [data-testid="stAudioInput"] p {
        color: #f5f7fb !important;
    }

    [data-testid="stAudioInput"] button {
        border-radius: 999px !important;
    }

    [data-testid="stChatInput"] {
        background: linear-gradient(145deg, #1f2937, #111827);
        border-radius: 18px;
        padding: 0.15rem 0.4rem;
        border: 1px solid rgba(255,255,255,0.06);
        box-shadow: 0 14px 28px rgba(17, 24, 39, 0.16);
    }

    [data-testid="stChatInput"] textarea,
    [data-testid="stChatInput"] input {
        color: #f9fafb !important;
        background: transparent !important;
    }

    [data-testid="stChatInput"] textarea::placeholder,
    [data-testid="stChatInput"] input::placeholder {
        color: rgba(249, 250, 251, 0.62) !important;
    }

    [data-testid="stChatInput"] button {
        background: linear-gradient(145deg, #f4a261, #e76f51) !important;
        color: white !important;
        border-radius: 12px !important;
        border: none !important;
    }

    .stButton > button {
        background: linear-gradient(145deg, #24324a, #162033) !important;
        color: #f8fafc !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 18px !important;
        font-weight: 700 !important;
        box-shadow: 0 14px 32px rgba(15, 23, 42, 0.18) !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease !important;
    }

    .stButton > button:hover {
        background: linear-gradient(145deg, #2f4363, #1f2c44) !important;
        color: #ffffff !important;
        transform: translateY(-1px);
        box-shadow: 0 18px 34px rgba(15, 23, 42, 0.24) !important;
    }

    .stButton > button p,
    .stButton > button span,
    .stButton > button div {
        color: #f8fafc !important;
    }

    .mic-tip {
        margin-top: 0.55rem;
        color: #6c7888;
        font-size: 0.84rem;
    }

    @keyframes pulseGlow {
        0% { box-shadow: 0 0 0 0 rgba(255,159,28,0.55); }
        70% { box-shadow: 0 0 0 10px rgba(255,159,28,0); }
        100% { box-shadow: 0 0 0 0 rgba(255,159,28,0); }
    }

    @keyframes shimmer {
        0% { transform: translateX(-100%); }
        100% { transform: translateX(100%); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_session():
    if "assistant" not in st.session_state:
        st.session_state.assistant = RealEstateAssistant()
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Hello! I can help you buy, rent, or invest in property. Tell me your budget, preferred location, property type, and whether you want a callback or site visit.",
            }
        ]
    if "lead" not in st.session_state:
        st.session_state.lead = LeadState()
    if "recommendations" not in st.session_state:
        st.session_state.recommendations = None
    if "saved_lead_id" not in st.session_state:
        st.session_state.saved_lead_id = None
    if "last_audio_hash" not in st.session_state:
        st.session_state.last_audio_hash = None
    if "tts_enabled" not in st.session_state:
        st.session_state.tts_enabled = True
    if "last_spoken_message" not in st.session_state:
        st.session_state.last_spoken_message = ""
    if "generator_mode" not in st.session_state:
        st.session_state.generator_mode = "rules"
    if "retrieval_context" not in st.session_state:
        st.session_state.retrieval_context = ""
    if "retrieval_mode" not in st.session_state:
        st.session_state.retrieval_mode = "lexical"
    if "selected_showcase_property" not in st.session_state:
        st.session_state.selected_showcase_property = None


init_session()


@st.cache_data(show_spinner=False)
def load_bangalore_showcase() -> dict[str, list[dict]]:
    df = load_global_properties().copy()
    bangalore = df[df["city"].isin(["Bengaluru", "Bangalore"])].copy()
    category_map = {
        "2 BHK": bangalore[(bangalore["bedrooms"] == 2) & (bangalore["property_type"].str.lower().isin(["apartment", "builder floor"]))],
        "3 BHK": bangalore[(bangalore["bedrooms"] == 3) & (bangalore["property_type"].str.lower() == "apartment")],
        "Duplex": bangalore[bangalore["property_type"].str.lower() == "duplex"],
        "Villas": bangalore[bangalore["property_type"].str.lower() == "villa"],
    }
    return {label: frame.to_dict("records") for label, frame in category_map.items() if not frame.empty}


def property_showcase_card(property_item: dict) -> str:
    return f"""
    <div class="showcase-card" style="background: linear-gradient(145deg, {property_item['accent']}, #121a28 72%);">
        <img class="showcase-image" src="{property_item['image_url']}" alt="{escape(property_item['title'])}" />
        <div class="showcase-title">{escape(property_item['title'])}</div>
        <div class="showcase-location">{escape(property_item['locality'])}, Bangalore</div>
        <div class="showcase-summary">{escape(property_item['summary'])}</div>
        <div class="showcase-pill-row">
            <span class="showcase-pill">{escape(property_item['property_type'])}</span>
            <span class="showcase-pill">{int(property_item['bedrooms'])} BHK</span>
            <span class="showcase-pill">{int(property_item['bathrooms'])} bath</span>
            <span class="showcase-pill">{int(property_item['area_sqft']):,} sq ft</span>
            <span class="showcase-pill">{escape(property_item['status'])}</span>
        </div>
        <div class="showcase-summary"><strong>Price:</strong> {escape(property_item['price_display'])}</div>
    </div>
    """


def available_cities_markup() -> str:
    city_names = sorted(load_global_properties()["city"].dropna().astype(str).unique().tolist())
    city_text = ", ".join(city_names)
    return (
        '<div class="mic-tip"><strong>Available cities in this demo:</strong> '
        + escape(city_text)
        + ".</div><div class=\"mic-tip\"><strong>Available property types:</strong> 2 BHK, 3 BHK, Duplex, Villa.</div>"
    )


def handle_user_message(user_prompt: str):
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    log_message("user", user_prompt, st.session_state.saved_lead_id)
    result = st.session_state.assistant.answer(st.session_state.lead, user_prompt)
    st.session_state.lead = result["lead"]
    st.session_state.recommendations = result["recommendations"]
    st.session_state.generator_mode = result.get("generator_mode", "rules")
    st.session_state.retrieval_context = result.get("retrieval_context", "")
    st.session_state.retrieval_mode = result.get("retrieval_mode", "lexical")
    st.session_state.messages.append({"role": "assistant", "content": result["response"]})
    log_message("assistant", result["response"], st.session_state.saved_lead_id)


def render_tts(text: str):
    payload = json.dumps(text)
    components.html(
        f"""
        <script>
        const text = {payload};
        const key = "assistant_tts_last_spoken";
        const previous = window.sessionStorage.getItem(key);
        if (text && previous !== text) {{
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            window.speechSynthesis.speak(utterance);
            window.sessionStorage.setItem(key, text);
        }}
        </script>
        """,
        height=0,
    )


def snapshot_markup(lead: LeadState) -> str:
    values = {
        "Name": lead.name or "Not captured",
        "Phone": lead.phone or "Not captured",
        "Intent": lead.intent.title() if lead.intent else "Not captured",
        "Budget": f"Rs. {lead.budget:,}" if lead.budget else "Not captured",
        "Location": lead.preferred_location or "Not captured",
        "Property Type": lead.property_type.title() if lead.property_type else "Not captured",
        "Bedrooms": f"{lead.bedrooms} BHK" if lead.bedrooms else "Not captured",
        "Timeline": lead.timeline.title() if lead.timeline else "Not captured",
    }
    items = "".join(
        f'<div class="snapshot-item"><div class="snapshot-label">{escape(label)}</div><div class="snapshot-value">{escape(str(value))}</div></div>'
        for label, value in values.items()
    )
    return f'<div class="snapshot-grid">{items}</div>'


def render_chat_history(messages: list[dict]) -> str:
    def linkify(text: str) -> str:
        escaped = escape(text).replace("\n", "<br />")
        return re.sub(
            r"(https?://[^\s<]+)",
            r'<a href="\1" target="_blank" style="color:#f4a261;text-decoration:underline;">\1</a>',
            escaped,
        )

    rows = []
    for message in messages:
        role = message["role"]
        label = "Property Guide" if role == "assistant" else "Client"
        icon = "🏠" if role == "assistant" else "✍️"
        safe_content = linkify(message["content"])
        rows.append(
            f'<div class="chat-row {escape(role)}"><div class="chat-bubble"><div class="chat-icon">{icon}</div><div class="chat-content"><div class="chat-role">{escape(label)}</div><div class="chat-text">{safe_content}</div></div></div></div>'
        )
    return '<div class="chat-stack">' + "".join(rows) + "</div>"

st.markdown(
    f"""
    <section class="hero-panel">
        <div class="hero-live"><span class="hero-live-dot"></span>Live AI Workspace</div>
        <div class="hero-kicker">Voice AI For Real Estate</div>
        <h1 class="hero-title">{APP_TITLE}</h1>
        <div class="hero-copy">
            A polished lead-qualification assistant that speaks, listens, recommends properties, captures structured buyer intent,
            and hands clean summaries to sales teams. Designed for live demos and practical workflow automation.
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)
st.caption(APP_TAGLINE)

col1, col2 = st.columns([2, 1])

with col2:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">Lead Snapshot</div>', unsafe_allow_html=True)
    st.toggle("Speak assistant replies", key="tts_enabled")
    st.caption(f"Response engine: {st.session_state.generator_mode.upper()}")
    st.caption(f"Retrieval mode: {st.session_state.retrieval_mode.upper()}")
    lead = st.session_state.lead
    completion = lead_completion_status(lead)
    intelligence = compute_lead_intelligence(lead, st.session_state.recommendations)
    preference_signals = summarize_preferences(lead)
    st.markdown(snapshot_markup(lead), unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="chip-row">
            <span class="info-chip">Priority: {str(intelligence['priority']).title()}</span>
            <span class="info-chip">Lead score: {int(intelligence['score'])}/100</span>
            <span class="info-chip">Urgency: {str(intelligence['urgency']).title()}</span>
            <span class="info-chip">Lead completeness: {sum(completion.values())}/{len(completion)}</span>
            <span class="info-chip">Lead ID: {st.session_state.saved_lead_id or 'Not saved yet'}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if preference_signals:
        st.markdown(
            """
            <div class="section-kicker" style="margin-top: 0.9rem;">Preference Signals</div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="chip-row">'
            + "".join(
                f'<span class="info-chip">{escape(preference.title())}</span>'
                for preference in preference_signals
            )
            + "</div>",
            unsafe_allow_html=True,
        )
    st.progress(sum(completion.values()) / len(completion), text="Lead completeness")
    if not completion["phone"] and lead.phone:
        st.warning("Phone number should be a valid 10-digit number.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">Book Action</div>', unsafe_allow_html=True)
    action_type = st.selectbox("Action", ["None", "Callback", "Site Visit"])
    visit_date = st.date_input("Preferred date")
    visit_time = st.selectbox("Preferred time", ["10:00 AM", "12:00 PM", "03:00 PM", "05:00 PM"])
    if st.button("Save Lead / Request Booking", use_container_width=True):
        lead.callback_requested = action_type == "Callback"
        lead.site_visit_requested = action_type == "Site Visit"
        property_id = ""
        if st.session_state.recommendations is not None and not st.session_state.recommendations.empty:
            property_id = st.session_state.recommendations.iloc[0]["id"]

        lead_issues = validate_lead_for_save(lead)
        booking_issues = validate_booking_request(lead, action_type, visit_date, property_id)
        issues = lead_issues + booking_issues

        if issues:
            for issue in issues:
                st.error(issue)
        else:
            summary, priority, lead_score, urgency = build_summary(lead, st.session_state.recommendations)
            lead_id = save_lead(lead, summary, priority, lead_score, urgency)
            st.session_state.saved_lead_id = lead_id
            if action_type != "None":
                create_appointment(lead_id, property_id, str(visit_date), visit_time)
            st.success("Lead saved successfully.")
            st.info(summary)
    st.markdown("</div>", unsafe_allow_html=True)

with col1:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">Conversation</div>', unsafe_allow_html=True)
    st.markdown(render_chat_history(st.session_state.messages), unsafe_allow_html=True)

    latest_assistant_message = next(
        (message["content"] for message in reversed(st.session_state.messages) if message["role"] == "assistant"),
        "",
    )
    if st.session_state.tts_enabled and latest_assistant_message:
        render_tts(latest_assistant_message)

    st.markdown(
        """
        <div class="input-shell">
            <div class="input-title">Talk To The Assistant</div>
            <div class="input-copy">
                Speak naturally for live transcription, or type into the message composer below for faster edits and retries.
            </div>
        """,
        unsafe_allow_html=True,
    )
    audio_value = st.audio_input("Speak your inquiry")
    if audio_value is not None:
        audio_bytes = audio_value.getvalue()
        audio_hash = hash(audio_bytes)
        if audio_hash != st.session_state.last_audio_hash:
            try:
                with st.spinner("Transcribing voice input..."):
                    transcript = transcribe_audio(audio_bytes)
                st.session_state.last_audio_hash = audio_hash
                st.caption(f"Voice transcription: {transcript}")
                handle_user_message(transcript)
                st.rerun()
            except VoiceTranscriptionError as exc:
                st.warning(str(exc))

    user_prompt = st.chat_input(
        "Example: Hi, I'm Kriti Sharma. I need a 2 BHK apartment in Mumbai under 1.5 crore, my phone is 9876543210, and I want to visit this weekend."
    )
    if user_prompt:
        handle_user_message(user_prompt)
        st.rerun()
    st.markdown(
        (
            '<div class="mic-tip">Tip: use voice for the first inquiry, then refine requirements with typed follow-ups.</div>'
            + available_cities_markup()
            + "</div>"
        ),
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">Most Popular In Bangalore</div>', unsafe_allow_html=True)
    st.markdown(
        "Browse high-demand Bangalore properties by category. Click any card to view the full property details.",
    )
    showcase_categories = load_bangalore_showcase()
    showcase_tabs = st.tabs(list(showcase_categories.keys()))
    for tab, (category_label, property_rows) in zip(showcase_tabs, showcase_categories.items()):
        with tab:
            if not property_rows:
                st.caption("No properties available in this category right now.")
                continue
            card_cols = st.columns(2)
            for idx, property_item in enumerate(property_rows):
                with card_cols[idx % 2]:
                    st.markdown(property_showcase_card(property_item), unsafe_allow_html=True)
                    if st.button(
                        f"View details: {property_item['title']}",
                        key=f"showcase_{property_item['id']}",
                        use_container_width=True,
                    ):
                        st.session_state.selected_showcase_property = property_item
                        st.rerun()

    selected_property = st.session_state.selected_showcase_property
    if selected_property:
        st.markdown('<div class="detail-card">', unsafe_allow_html=True)
        detail_col1, detail_col2 = st.columns([1.2, 1])
        with detail_col1:
            st.markdown(f"### {selected_property['title']}")
            st.caption(f"{selected_property['locality']}, Bangalore")
            st.write(selected_property["summary"])
            st.write(f"**Highlights:** {selected_property['highlights'].replace('|', ', ')}")
            st.write(f"**Status:** {selected_property['status']}")
            st.write(f"**Source:** {selected_property['source']}")
        with detail_col2:
            st.image(selected_property["image_url"], use_container_width=True)
            st.write(f"**Price:** {selected_property['price_display']}")
            st.write(f"**Type:** {selected_property['property_type']}")
            st.write(f"**Bedrooms:** {int(selected_property['bedrooms'])} BHK")
            st.write(f"**Bathrooms:** {int(selected_property['bathrooms'])}")
            st.write(f"**Area:** {int(selected_property['area_sqft']):,} sq ft")
            st.link_button("Open source listing", selected_property["listing_url"], use_container_width=True)
        if st.button("Close property details", key="close_showcase_detail", use_container_width=True):
            st.session_state.selected_showcase_property = None
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.recommendations is not None and not st.session_state.recommendations.empty:
        st.markdown('<div class="section-kicker">Recommended Properties</div>', unsafe_allow_html=True)
        for _, row in st.session_state.recommendations.iterrows():
            st.markdown(
                f"""
                <div class="rec-card">
                    <div class="rec-thumb">
                        <img class="rec-thumb-image" src="{row['image_url']}" alt="{row['title']}" />
                        <div class="rec-thumb-top">
                            <span class="rec-thumb-badge">{row['property_type']}</span>
                            <span class="rec-thumb-icon">🏢</span>
                        </div>
                        <div class="rec-thumb-bottom">
                            <div class="rec-thumb-title">{row['title']}</div>
                            <div class="rec-thumb-sub">{row['location']} • {row['id']}</div>
                        </div>
                    </div>
                    <div class="rec-title">{row['title']}</div>
                    <div class="rec-location">{row['location']} • {row['id']}</div>
                    <div class="rec-price">Rs. {int(row['price']):,}</div>
                    <div class="rec-stats">
                        <span class="rec-pill">{row['property_type']}</span>
                        <span class="rec-pill">{int(row['bedrooms'])} BHK</span>
                        <span class="rec-pill">{int(row['bathrooms'])} bath</span>
                        <span class="rec-pill">{int(row['area_sqft']):,} sq ft</span>
                    </div>
                    <div class="rec-copy">{row['description']}</div>
                    <div class="rec-copy"><strong>Amenities:</strong> {row['amenities'].replace("|", ", ")}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
