import pandas as pd

from app.services.extractor import LeadState


def _prepare_search_blob(df: pd.DataFrame) -> pd.Series:
    return (
        df["title"].fillna("").astype(str)
        + " | "
        + df["location"].fillna("").astype(str)
        + " | "
        + df["amenities"].fillna("").astype(str)
        + " | "
        + df["status"].fillna("").astype(str)
        + " | "
        + df["description"].fillna("").astype(str)
    ).str.lower()


def recommend_properties(properties: pd.DataFrame, lead: LeadState, limit: int = 3) -> pd.DataFrame:
    df = properties.copy()
    df["search_blob"] = _prepare_search_blob(df)
    df["match_score"] = 0.0
    df["budget_gap"] = 0.0
    df["location_match"] = 0
    df["bedroom_match"] = 0

    if lead.preferred_location:
        location_query = lead.preferred_location.lower()
        exact_location = df["location_normalized"] == location_query
        partial_location = df["location_normalized"].str.contains(location_query, na=False)
        df["location_match"] = exact_location.astype(int) * 2 + partial_location.astype(int)
        df["match_score"] += exact_location.astype(int) * 40 + partial_location.astype(int) * 26

    if lead.property_type:
        type_match = df["property_type_normalized"] == lead.property_type.lower()
        df["match_score"] += type_match.astype(int) * 16

    if lead.bedrooms:
        df["bedroom_match"] = (df["bedrooms"] == lead.bedrooms).astype(int)
        near_bedroom_match = (df["bedrooms"] - lead.bedrooms).abs() == 1
        df["match_score"] += df["bedroom_match"] * 18 + near_bedroom_match.astype(int) * 8

    if lead.budget:
        df["budget_gap"] = (df["price"] - lead.budget).abs()
        within_budget = df["price"] <= lead.budget
        near_budget = df["price"] <= (lead.budget * 1.1)
        df["match_score"] += within_budget.astype(int) * 16 + near_budget.astype(int) * 8
        df["match_score"] -= (df["budget_gap"] / max(lead.budget, 1)) * 12

    requested_preferences = list(lead.preferred_amenities)
    if lead.parking_needed and "parking" not in requested_preferences:
        requested_preferences.append("parking")
    if lead.metro_access_needed and "metro access" not in requested_preferences:
        requested_preferences.append("metro access")
    if lead.gated_community and "gated community" not in requested_preferences:
        requested_preferences.append("gated community")

    for preference in requested_preferences:
        preference_match = df["search_blob"].str.contains(preference.lower(), na=False)
        df["match_score"] += preference_match.astype(int) * 7

    if lead.ready_to_move:
        ready_match = df["search_blob"].str.contains("ready-to-move|ready to move|available", regex=True, na=False)
        df["match_score"] += ready_match.astype(int) * 10

    if lead.furnishing:
        furnishing_match = df["search_blob"].str.contains(lead.furnishing.lower(), na=False)
        df["match_score"] += furnishing_match.astype(int) * 8

    if lead.intent == "invest" or lead.investment_goal:
        invest_match = df["search_blob"].str.contains(
            "rental demand|rental yield|investment|appreciation|yield",
            regex=True,
            na=False,
        )
        df["match_score"] += invest_match.astype(int) * 10

    if lead.intent == "rent":
        rent_friendly = df["price"] < 500000 if df["price"].max() > 1000000 else df["price"] > 0
        df["match_score"] += rent_friendly.astype(int) * 5

    df = df.sort_values(
        ["match_score", "location_match", "bedroom_match", "budget_gap"],
        ascending=[False, False, False, True],
    )
    return df.head(limit)
