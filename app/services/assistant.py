from dataclasses import asdict

from app.data.loaders import load_company_knowledge, load_faqs, load_properties
from app.services.extractor import (
    LeadState,
    extract_entities,
    is_valid_phone,
    lead_completion_status,
    merge_states,
)
from app.services.llm import LLMService
from app.services.recommender import recommend_properties
from app.services.retrieval import (
    build_knowledge_documents,
    build_retrieval_context,
    search_faqs,
    semantic_search,
)
from app.services.vector_store import ChromaRetrievalStore


def build_recommendation_details(recommendations) -> tuple[str, str]:
    if recommendations is None or recommendations.empty:
        return "", ""

    cards = []
    links = []
    for _, row in recommendations.head(3).iterrows():
        cards.append(
            f"{row['title']} in {row['location']} for Rs. {int(row['price']):,} ({row['bedrooms']} BHK {row['property_type']})"
        )
        listing_url = str(row.get("listing_url", "") or "").strip()
        if listing_url:
            links.append(f"{row['title']}: {listing_url}")

    recommendation_text = " Matching options: " + " | ".join(cards) if cards else ""
    link_text = "\n\nProperty links:\n" + "\n".join(links) if links else ""
    return recommendation_text, link_text


class RealEstateAssistant:
    def __init__(self):
        self.properties = load_properties()
        self.faqs = load_faqs()
        self.company_knowledge = load_company_knowledge()
        self.llm = LLMService()
        self.vector_store = ChromaRetrievalStore()
        documents = build_knowledge_documents(self.faqs, self.company_knowledge, self.properties)
        self.vector_store.build_index(documents)

    def update_lead(self, lead: LeadState, message: str) -> LeadState:
        return merge_states(lead, extract_entities(message))

    def detect_handoff(self, message: str) -> bool:
        lowered = message.lower()
        triggers = ["legal", "agreement", "negotiate", "negotiation", "discount", "lawyer"]
        return any(trigger in lowered for trigger in triggers)

    def is_faq_query(self, message: str, lead: LeadState) -> bool:
        lowered = message.lower()
        faq_signals = ["what", "how", "can", "documents", "loan", "process", "required"]
        has_property_signals = any(
            [
                lead.preferred_location,
                lead.budget,
                lead.bedrooms,
                lead.property_type,
                lead.intent,
            ]
        )
        return any(signal in lowered for signal in faq_signals) and not has_property_signals

    def has_inventory_for_location(self, location: str) -> bool:
        if not location:
            return False
        location_query = location.lower().strip()
        return self.properties["location_normalized"].str.contains(location_query, na=False).any()

    def answer(self, lead: LeadState, message: str) -> dict:
        lead = self.update_lead(lead, message)
        recommendations = recommend_properties(self.properties, lead)
        handoff = self.detect_handoff(message)
        semantic_hits = semantic_search(message, self.vector_store, top_k=6)
        retrieval_context = build_retrieval_context(
            query=message,
            lead=lead,
            faqs=self.faqs,
            company_knowledge=self.company_knowledge,
            recommendations=recommendations,
            semantic_hits=semantic_hits,
        )
        lead_snapshot = asdict(lead)

        if handoff:
            return {
                "lead": lead,
                "response": "I can help collect your requirements, but negotiations and legal guidance should go to a human agent. I can arrange a callback right away.",
                "recommendations": recommendations,
                "handoff": True,
                "retrieval_context": retrieval_context,
                "generator_mode": "rules",
                "retrieval_mode": "chroma" if self.vector_store.available else "lexical",
            }

        faq_hits = search_faqs(message, self.faqs)

        missing = []
        if not lead.intent:
            missing.append("whether you want to buy, rent, or invest")
        if not lead.preferred_location:
            missing.append("preferred location")
        if not lead.budget:
            missing.append("budget")

        matched_locations = []
        if not recommendations.empty:
            matched_locations = recommendations["location"].dropna().astype(str).unique().tolist()
        primary_location = matched_locations[0] if matched_locations else lead.preferred_location
        has_exact_location_inventory = self.has_inventory_for_location(lead.preferred_location)

        recommendation_text, recommendation_links = build_recommendation_details(recommendations)

        llm_response = self.llm.generate_response(
            user_message=message,
            lead_snapshot=lead_snapshot,
            retrieved_context=retrieval_context,
            handoff=False,
        )

        if llm_response:
            response = llm_response + recommendation_links
            generator_mode = "llm"
        elif lead.preferred_location and not has_exact_location_inventory:
            requested_bedrooms = f"{lead.bedrooms} BHK " if lead.bedrooms else ""
            response = (
                f"I don't have exact live inventory in {lead.preferred_location} right now, "
                f"but I found similar {requested_bedrooms}options in other cities you can review."
                + recommendation_text
                + recommendation_links
                + " If you'd like, I can also arrange a callback and note your preference for "
                + lead.preferred_location
                + "."
            )
            generator_mode = "rules"
        elif faq_hits and self.is_faq_query(message, lead):
            faq_text = " ".join(hit["answer"] for hit in faq_hits[:1])
            response = faq_text + recommendation_text + recommendation_links
            generator_mode = "rules"
        elif missing:
            missing_phrase = ", ".join(missing[:2])
            if missing_phrase.startswith("whether"):
                missing_phrase = "intent (" + missing_phrase + ")"
            location_prompt = ""
            if primary_location and has_exact_location_inventory:
                location_prompt = f" for {primary_location}"
            response = (
                f"I can help with that{location_prompt}. To shortlist the best properties, please share your "
                + missing_phrase
                + "."
                + recommendation_text
                + recommendation_links
            )
            generator_mode = "rules"
        else:
            location_phrase = f" in {primary_location}" if primary_location else ""
            response = (
                f"I found relevant options{location_phrase} for your {lead.intent or 'property'} inquiry."
                + recommendation_text
                + " I can also book a callback or site visit once you share your name and phone number."
                + recommendation_links
            )
            generator_mode = "rules"

        return {
            "lead": lead,
            "response": response,
            "recommendations": recommendations,
            "handoff": False,
            "lead_snapshot": lead_snapshot,
            "retrieval_context": retrieval_context,
            "generator_mode": generator_mode,
            "retrieval_mode": "chroma" if self.vector_store.available else "lexical",
        }


def summarize_preferences(lead: LeadState) -> list[str]:
    preferences: list[str] = []
    preferences.extend(lead.preferred_amenities)
    if lead.furnishing:
        preferences.append(lead.furnishing)
    if lead.ready_to_move:
        preferences.append("ready to move")
    if lead.gated_community and "gated community" not in preferences:
        preferences.append("gated community")
    if lead.parking_needed and "parking" not in preferences:
        preferences.append("parking")
    if lead.metro_access_needed and "metro access" not in preferences:
        preferences.append("metro access")
    if lead.investment_goal:
        preferences.append(lead.investment_goal)
    return preferences


def compute_lead_intelligence(lead: LeadState, recommendations) -> dict[str, str | int]:
    score = 0
    completion = lead_completion_status(lead)

    if lead.name:
        score += 8
    if is_valid_phone(lead.phone):
        score += 22
    if completion["intent"]:
        score += 10
    if completion["budget"]:
        score += 16
    if completion["preferred_location"]:
        score += 12
    if completion["property_type"]:
        score += 10
    if completion["bedrooms"]:
        score += 10
    if lead.timeline:
        score += 8
    if lead.site_visit_requested:
        score += 16
    elif lead.callback_requested:
        score += 10
    if summarize_preferences(lead):
        score += 8

    score = min(score, 100)
    lowered_timeline = lead.timeline.lower()
    if lead.site_visit_requested or lowered_timeline in {
        "asap",
        "immediately",
        "this weekend",
        "this week",
    }:
        urgency = "high"
    elif lead.callback_requested or lead.timeline:
        urgency = "medium"
    else:
        urgency = "low"

    if score >= 75 or (is_valid_phone(lead.phone) and lead.site_visit_requested and lead.budget):
        priority = "hot"
    elif score >= 45:
        priority = "warm"
    else:
        priority = "cold"

    return {
        "score": score,
        "urgency": urgency,
        "priority": priority,
    }


def build_summary(lead: LeadState, recommendations) -> tuple[str, str, int, str]:
    intelligence = compute_lead_intelligence(lead, recommendations)
    top_listing = ""
    if recommendations is not None and not recommendations.empty:
        top_listing = recommendations.iloc[0]["title"]
    preference_summary = ", ".join(summarize_preferences(lead)) or "no advanced preferences captured"

    summary = (
        f"{str(intelligence['priority']).title()} lead. "
        f"Lead score: {intelligence['score']}/100. "
        f"Urgency: {intelligence['urgency']}. "
        f"Intent: {lead.intent or 'not captured'}. "
        f"Prefers {lead.bedrooms or 'unspecified'} BHK {lead.property_type or 'property'} "
        f"in {lead.preferred_location or 'unspecified location'}. "
        f"Budget: {('Rs. ' + format(lead.budget, ',')) if lead.budget else 'not shared'}. "
        f"Timeline: {lead.timeline or 'not shared'}. "
        f"Preference signals: {preference_summary}. "
        f"Next action: "
        f"{'site visit requested' if lead.site_visit_requested else 'callback requested' if lead.callback_requested else 'follow-up required'}. "
        f"Top match: {top_listing or 'none yet'}."
    )
    return summary, str(intelligence["priority"]), int(intelligence["score"]), str(intelligence["urgency"])
