from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta

import pandas as pd

from app.data.loaders import load_global_properties
from app.services.market_pipeline import load_price_history_from_postgres, postgres_available


def _stable_ratio(seed: str, minimum: float, maximum: float) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    value = int(digest[:8], 16) / 0xFFFFFFFF
    return minimum + (maximum - minimum) * value


def load_market_inventory() -> pd.DataFrame:
    global_df = load_global_properties().copy()
    global_df = global_df.rename(columns={"price_numeric": "price", "city": "market_city"})
    global_df["locality"] = global_df["locality"].fillna(global_df["market_city"])
    global_df["country"] = global_df["country"].fillna("")
    global_df["continent"] = global_df["continent"].fillna("")
    global_df["currency"] = global_df["currency"].fillna("")
    global_df["listing_url"] = global_df["listing_url"].fillna("")
    global_df["source"] = global_df["source"].fillna("")
    global_df["image_url"] = global_df["image_url"].fillna("")
    global_df["search_blob"] = (
        global_df["title"].fillna("").astype(str)
        + " | "
        + global_df["summary"].fillna("").astype(str)
        + " | "
        + global_df["highlights"].fillna("").astype(str)
        + " | "
        + global_df["locality"].fillna("").astype(str)
    ).str.lower()
    return global_df[
        [
            "id",
            "title",
            "market_city",
            "locality",
            "country",
            "continent",
            "currency",
            "price",
            "property_type",
            "bedrooms",
            "bathrooms",
            "area_sqft",
            "status",
            "summary",
            "highlights",
            "listing_url",
            "source",
            "image_url",
            "search_blob",
        ]
    ]


def build_price_history(days: int = 60) -> pd.DataFrame:
    inventory = load_market_inventory()
    today = date.today()
    rows: list[dict] = []

    for _, item in inventory.iterrows():
        base_price = float(item["price"])
        trend_strength = _stable_ratio(f"{item['id']}:trend", -0.0018, 0.0024)
        cyclical_strength = _stable_ratio(f"{item['id']}:cycle", 0.003, 0.015)
        shock_strength = _stable_ratio(f"{item['id']}:shock", -0.018, 0.018)
        cycle_offset = _stable_ratio(f"{item['id']}:offset", 0, math.pi * 2)
        recent_shock_day = int(_stable_ratio(f"{item['id']}:shockday", 6, max(days - 2, 7)))

        multipliers: list[float] = []
        for back in range(days - 1, -1, -1):
            day_index = days - back
            trend_component = 1 - (trend_strength * back)
            cycle_component = 1 + math.sin((day_index / 6.5) + cycle_offset) * cyclical_strength
            shock_component = 1.0
            if back == recent_shock_day:
                shock_component += shock_strength
            multipliers.append(max(0.65, trend_component * cycle_component * shock_component))

        normalization = multipliers[-1] if multipliers[-1] else 1.0

        for idx, back in enumerate(range(days - 1, -1, -1)):
            captured_at = today - timedelta(days=back)
            normalized_multiplier = multipliers[idx] / normalization
            price_value = round(base_price * normalized_multiplier, 2)
            previous_multiplier = multipliers[idx - 1] / normalization if idx > 0 else normalized_multiplier
            previous_price = base_price * previous_multiplier
            delta_value = price_value - previous_price
            delta_pct = ((price_value - previous_price) / previous_price * 100) if previous_price else 0.0
            rows.append(
                {
                    "property_id": item["id"],
                    "title": item["title"],
                    "city": item["market_city"],
                    "locality": item["locality"],
                    "country": item["country"],
                    "continent": item["continent"],
                    "currency": item["currency"],
                    "property_type": item["property_type"],
                    "status": item["status"],
                    "captured_at": pd.Timestamp(captured_at),
                    "price": price_value,
                    "delta_value": round(delta_value, 2),
                    "delta_pct": round(delta_pct, 2),
                    "listing_url": item["listing_url"],
                    "source": item["source"],
                    "image_url": item["image_url"],
                }
            )

    return pd.DataFrame(rows)


def load_price_history(days: int = 60) -> tuple[pd.DataFrame, str]:
    if postgres_available():
        try:
            postgres_history = load_price_history_from_postgres()
            if postgres_history is not None and not postgres_history.empty:
                return postgres_history, "postgres"
        except Exception:
            # If Postgres is configured but unavailable, keep the dashboard usable
            # by falling back to the local synthetic market history.
            pass
    return build_price_history(days=days), "synthetic"


def build_city_metrics(price_history: pd.DataFrame) -> pd.DataFrame:
    latest_date = price_history["captured_at"].max()
    latest = price_history[price_history["captured_at"] == latest_date]
    week_cutoff = latest_date - pd.Timedelta(days=7)
    month_cutoff = latest_date - pd.Timedelta(days=30)
    week_history = price_history[price_history["captured_at"] >= week_cutoff]
    month_history = price_history[price_history["captured_at"] >= month_cutoff]

    rows: list[dict] = []
    for city, city_latest in latest.groupby("city"):
        city_all = price_history[price_history["city"] == city].sort_values("captured_at")
        current_avg = city_latest["price"].mean()

        week_points = week_history[week_history["city"] == city].groupby("captured_at")["price"].mean().sort_index()
        month_points = month_history[month_history["city"] == city].groupby("captured_at")["price"].mean().sort_index()

        week_change = 0.0
        if len(week_points) >= 2 and week_points.iloc[0]:
            week_change = ((week_points.iloc[-1] - week_points.iloc[0]) / week_points.iloc[0]) * 100

        month_change = 0.0
        if len(month_points) >= 2 and month_points.iloc[0]:
            month_change = ((month_points.iloc[-1] - month_points.iloc[0]) / month_points.iloc[0]) * 100

        city_volatility = (
            city_all.groupby("captured_at")["price"].mean().pct_change().dropna().std() * 100
            if len(city_all) > 3
            else 0.0
        )

        if month_change >= 4:
            market_signal = "Heating Up"
        elif month_change <= -3:
            market_signal = "Cooling"
        else:
            market_signal = "Stable"

        investment_score = min(
            100,
            max(
                0,
                round(55 + (month_change * 5) - (city_volatility * 1.8) + (len(city_latest) * 1.5)),
            ),
        )

        rows.append(
            {
                "city": city,
                "country": city_latest["country"].iloc[0],
                "continent": city_latest["continent"].iloc[0],
                "currency": city_latest["currency"].iloc[0],
                "active_listings": len(city_latest),
                "avg_price": round(current_avg, 2),
                "week_change_pct": round(week_change, 2),
                "month_change_pct": round(month_change, 2),
                "volatility_pct": round(float(city_volatility or 0.0), 2),
                "market_signal": market_signal,
                "investment_score": investment_score,
            }
        )

    return pd.DataFrame(rows).sort_values(["investment_score", "month_change_pct"], ascending=[False, False])


def build_city_trend(price_history: pd.DataFrame, city: str) -> pd.DataFrame:
    city_history = price_history[price_history["city"] == city].copy()
    if city_history.empty:
        return city_history
    trend = (
        city_history.groupby("captured_at")["price"]
        .mean()
        .reset_index()
        .rename(columns={"price": "avg_price"})
        .sort_values("captured_at")
    )
    trend["rolling_7d"] = trend["avg_price"].rolling(7, min_periods=1).mean()
    trend["daily_change_pct"] = trend["avg_price"].pct_change().fillna(0) * 100
    return trend


def build_locality_breakdown(price_history: pd.DataFrame, city: str) -> pd.DataFrame:
    city_history = price_history[price_history["city"] == city].copy()
    latest_date = city_history["captured_at"].max()
    latest = city_history[city_history["captured_at"] == latest_date]
    month_cutoff = latest_date - pd.Timedelta(days=30)
    month_history = city_history[city_history["captured_at"] >= month_cutoff]
    rows: list[dict] = []
    for locality, locality_latest in latest.groupby("locality"):
        locality_points = (
            month_history[month_history["locality"] == locality]
            .groupby("captured_at")["price"]
            .mean()
            .sort_index()
        )
        month_change = 0.0
        if len(locality_points) >= 2 and locality_points.iloc[0]:
            month_change = ((locality_points.iloc[-1] - locality_points.iloc[0]) / locality_points.iloc[0]) * 100
        rows.append(
            {
                "locality": locality,
                "avg_price": round(locality_latest["price"].mean(), 2),
                "listings": len(locality_latest),
                "month_change_pct": round(month_change, 2),
            }
        )
    return pd.DataFrame(rows).sort_values(["month_change_pct", "avg_price"], ascending=[False, False])


def build_top_movers(price_history: pd.DataFrame, latest_days: int = 7) -> pd.DataFrame:
    latest_date = price_history["captured_at"].max()
    cutoff = latest_date - pd.Timedelta(days=latest_days)
    window = price_history[price_history["captured_at"] >= cutoff]
    rows: list[dict] = []
    for property_id, group in window.groupby("property_id"):
        group = group.sort_values("captured_at")
        start_price = group["price"].iloc[0]
        end_price = group["price"].iloc[-1]
        change_pct = ((end_price - start_price) / start_price * 100) if start_price else 0.0
        rows.append(
            {
                "property_id": property_id,
                "title": group["title"].iloc[-1],
                "city": group["city"].iloc[-1],
                "locality": group["locality"].iloc[-1],
                "change_pct": round(change_pct, 2),
                "current_price": round(end_price, 2),
            }
        )
    return pd.DataFrame(rows).sort_values("change_pct", ascending=False)


def build_event_feed(price_history: pd.DataFrame, limit: int = 12) -> pd.DataFrame:
    latest = price_history.sort_values("captured_at", ascending=False).copy()
    latest = latest[latest["delta_pct"].abs() > 0.15]
    latest["event_label"] = latest["delta_pct"].apply(
        lambda value: "Spike" if value > 0.6 else "Drop" if value < -0.6 else "Movement"
    )
    return latest[
        ["captured_at", "city", "locality", "title", "price", "delta_pct", "event_label", "source"]
    ].head(limit)
