import re
from dataclasses import dataclass, field


LOCATIONS = [
    "whitefield",
    "sarjapur",
    "brookefield",
    "electronic city",
    "hebbal",
    "indiranagar",
    "jayanagar",
    "koramangala",
    "hsr layout",
    "sadashivanagar",
    "rajajinagar",
    "bangalore",
    "bengaluru",
    "mumbai",
    "andheri west",
    "bandra",
    "powai",
    "thane",
    "gurugram",
    "gurgaon",
    "sector 80",
    "sector 3",
    "hyderabad",
    "padmarao nagar",
    "gachibowli",
    "jubilee hills",
    "pune",
    "dighi alandi road",
    "hinjawadi",
    "chennai",
    "egmore",
    "adyar",
    "noida",
    "sector 151",
    "kolkata",
    "hindustan park",
    "ahmedabad",
    "new ranip",
    "ranchi",
    "new delhi",
    "delhi",
    "jaipur",
    "lucknow",
    "bhopal",
    "patna",
    "bhubaneswar",
    "chandigarh",
    "kochi",
    "thiruvananthapuram",
    "trivandrum",
    "goa",
    "panaji",
    "surat",
    "indore",
    "nagpur",
    "visakhapatnam",
]

PROPERTY_TYPES = ["apartment", "villa", "plot", "studio", "penthouse", "house", "townhouse", "bungalow", "duplex", "builder floor"]
AMENITY_KEYWORDS = {
    "gym": ["gym", "fitness center", "fitness"],
    "parking": ["parking", "car park", "covered parking"],
    "metro access": ["metro access", "near metro", "metro station", "metro"],
    "gated community": ["gated community", "gated society", "gated"],
    "pool": ["pool", "swimming pool"],
    "clubhouse": ["clubhouse", "club house"],
    "security": ["security", "safe community"],
    "garden": ["garden", "green space", "park-facing"],
    "power backup": ["power backup", "backup power"],
    "lift": ["lift", "elevator"],
    "children play area": ["children play area", "kids play area", "play area"],
}
FURNISHING_KEYWORDS = {
    "furnished": ["fully furnished", "furnished"],
    "semi-furnished": ["semi-furnished", "semi furnished"],
    "unfurnished": ["unfurnished"],
}
READY_TO_MOVE_KEYWORDS = [
    "ready to move",
    "ready-to-move",
    "move in ready",
    "immediate possession",
    "possession soon",
]
NAME_STOPWORDS = {
    "and",
    "want",
    "need",
    "looking",
    "searching",
    "for",
    "to",
    "a",
    "an",
    "the",
    "buy",
    "rent",
    "invest",
    "in",
}
LOCATION_BREAKWORDS = {
    "under",
    "below",
    "around",
    "near",
    "with",
    "for",
    "budget",
    "price",
    "cost",
    "apartment",
    "villa",
    "plot",
    "studio",
    "penthouse",
    "bhk",
    "bedroom",
    "bedrooms",
    "buy",
    "rent",
    "invest",
    "callback",
    "call",
    "visit",
    "site",
    "phone",
    "name",
}
TIMELINE_PATTERNS = [
    r"this weekend",
    r"next weekend",
    r"this week",
    r"next week",
    r"this month",
    r"next month",
    r"immediately",
    r"asap",
    r"within \d+\s+(?:day|days|week|weeks|month|months)",
    r"in \d+\s+(?:day|days|week|weeks|month|months)",
]


@dataclass
class LeadState:
    name: str = ""
    phone: str = ""
    intent: str = ""
    budget: int | None = None
    preferred_location: str = ""
    property_type: str = ""
    bedrooms: int | None = None
    timeline: str = ""
    furnishing: str = ""
    preferred_amenities: list[str] = field(default_factory=list)
    ready_to_move: bool = False
    gated_community: bool = False
    parking_needed: bool = False
    metro_access_needed: bool = False
    investment_goal: str = ""
    site_visit_requested: bool = False
    callback_requested: bool = False
    notes: list[str] = field(default_factory=list)


def _normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _normalize_name(value: str) -> str:
    cleaned = _normalize_whitespace(value)
    if not cleaned:
        return ""
    parts = [part.capitalize() for part in cleaned.split(" ") if part]
    return " ".join(parts)


def _extract_budget(text: str) -> int | None:
    lowered = text.lower()
    if any(token in lowered for token in ["rent", "rental", "/month", "per month", "monthly"]):
        rental_match = re.search(r"(?:under|below|budget|around|upto|up to)?\s*₹?\s*(\d{4,6})", lowered)
        if rental_match:
            return int(rental_match.group(1))
    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|lacs)", lowered)
    crore_match = re.search(r"(\d+(?:\.\d+)?)\s*(crore|crores|cr)", lowered)
    raw_match = re.search(r"(?:under|below|budget|around|upto|up to)?\s*₹?\s*(\d{5,8})", lowered)
    if crore_match:
        return int(float(crore_match.group(1)) * 10000000)
    if lakh_match:
        return int(float(lakh_match.group(1)) * 100000)
    if raw_match:
        return int(raw_match.group(1))
    return None


def _extract_bedrooms(text: str) -> int | None:
    match = re.search(r"(\d+)\s*(?:bhk|bed|bedroom)", text.lower())
    return int(match.group(1)) if match else None


def _extract_phone(text: str) -> str:
    match = re.search(r"(\+?\d[\d\s-]{8,}\d)", text)
    if not match:
        return ""
    normalized = re.sub(r"[^\d+]", "", match.group(1))
    if normalized.startswith("+"):
        digits = "+" + re.sub(r"\D", "", normalized[1:])
    else:
        digits = re.sub(r"\D", "", normalized)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[-10:]
    return digits


def _extract_name(text: str) -> str:
    patterns = [
        r"(?:my name is|i am|this is)\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
        r"(?:myself)\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            candidate = _normalize_whitespace(match.group(1))
            words = []
            for token in candidate.split(" "):
                if token.lower() in NAME_STOPWORDS:
                    break
                words.append(token)
            return _normalize_name(" ".join(words))
    return ""


def _extract_location(text: str) -> str:
    lowered = text.lower()
    for location in LOCATIONS:
        if location in lowered:
            return location.title()

    match = re.search(r"\b(?:in|at|near)\s+([a-z\s]{2,40})", lowered)
    if not match:
        return ""

    words = []
    for token in _normalize_whitespace(match.group(1)).split(" "):
        if token in LOCATION_BREAKWORDS:
            break
        words.append(token)

    location = " ".join(words).strip()
    return location.title() if location else ""


def _extract_timeline(text: str) -> str:
    lowered = text.lower()
    for pattern in TIMELINE_PATTERNS:
        match = re.search(pattern, lowered)
        if match:
            return match.group(0)
    return ""


def _extract_preferred_amenities(text: str) -> list[str]:
    lowered = text.lower()
    matches: list[str] = []
    for amenity, phrases in AMENITY_KEYWORDS.items():
        if any(phrase in lowered for phrase in phrases):
            matches.append(amenity)
    return matches


def _extract_furnishing(text: str) -> str:
    lowered = text.lower()
    for furnishing, phrases in FURNISHING_KEYWORDS.items():
        if any(phrase in lowered for phrase in phrases):
            return furnishing
    return ""


def _extract_investment_goal(text: str) -> str:
    lowered = text.lower()
    if "rental yield" in lowered or "rental income" in lowered or "rental demand" in lowered:
        return "rental yield"
    if "capital appreciation" in lowered or "appreciation" in lowered:
        return "capital appreciation"
    return ""


def extract_entities(text: str) -> LeadState:
    lowered = text.lower()
    state = LeadState()
    state.budget = _extract_budget(text)
    state.bedrooms = _extract_bedrooms(text)
    state.phone = _extract_phone(text)
    state.name = _extract_name(text)
    state.furnishing = _extract_furnishing(text)
    state.preferred_amenities = _extract_preferred_amenities(text)
    state.ready_to_move = any(keyword in lowered for keyword in READY_TO_MOVE_KEYWORDS)
    state.gated_community = "gated community" in lowered or "gated society" in lowered
    state.parking_needed = "parking" in lowered or "car park" in lowered
    state.metro_access_needed = "metro" in lowered
    state.investment_goal = _extract_investment_goal(text)

    state.preferred_location = _extract_location(text)

    for prop_type in PROPERTY_TYPES:
        if prop_type in lowered:
            state.property_type = prop_type
            break

    if "buy" in lowered or "purchase" in lowered:
        state.intent = "buy"
    elif "rent" in lowered or "rental" in lowered:
        state.intent = "rent"
    elif "invest" in lowered:
        state.intent = "invest"
    elif state.investment_goal:
        state.intent = "invest"
    elif state.budget and "rent" not in lowered:
        # In real estate inquiries, a capital budget usually implies purchase intent.
        state.intent = "buy"

    if "site visit" in lowered or "visit" in lowered:
        state.site_visit_requested = True
    if "callback" in lowered or "call me" in lowered:
        state.callback_requested = True

    state.timeline = _extract_timeline(text)

    return state


def lead_completion_status(lead: LeadState) -> dict[str, bool]:
    return {
        "name": bool(lead.name),
        "phone": bool(is_valid_phone(lead.phone)),
        "intent": bool(lead.intent),
        "budget": lead.budget is not None,
        "preferred_location": bool(lead.preferred_location),
        "property_type": bool(lead.property_type),
        "bedrooms": lead.bedrooms is not None,
    }


def is_valid_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone or "")
    return len(digits) == 10


def merge_states(current: LeadState, update: LeadState) -> LeadState:
    for field_name in current.__dataclass_fields__:
        new_value = getattr(update, field_name)
        if isinstance(new_value, bool):
            setattr(current, field_name, getattr(current, field_name) or new_value)
        elif isinstance(new_value, list):
            current_list = getattr(current, field_name)
            for item in new_value:
                if item not in current_list:
                    current_list.append(item)
        elif new_value not in ("", None):
            setattr(current, field_name, new_value)
    return current
