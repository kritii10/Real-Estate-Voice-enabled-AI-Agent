from __future__ import annotations

import json
from typing import Iterable

import pandas as pd

from app.core.config import MARKET_DATABASE_URL


MARKET_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS market_price_events (
    id BIGSERIAL PRIMARY KEY,
    event_key TEXT NOT NULL UNIQUE,
    property_id TEXT NOT NULL,
    title TEXT NOT NULL,
    city TEXT NOT NULL,
    locality TEXT,
    country TEXT,
    continent TEXT,
    currency TEXT,
    property_type TEXT,
    status TEXT,
    price NUMERIC NOT NULL,
    delta_value NUMERIC DEFAULT 0,
    delta_pct NUMERIC DEFAULT 0,
    captured_at TIMESTAMP NOT NULL,
    event_type TEXT NOT NULL DEFAULT 'price_update',
    source TEXT,
    listing_url TEXT,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_market_price_events_city_time
ON market_price_events(city, captured_at DESC);

CREATE INDEX IF NOT EXISTS idx_market_price_events_property_time
ON market_price_events(property_id, captured_at DESC);

CREATE TABLE IF NOT EXISTS market_listing_snapshots (
    property_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    city TEXT NOT NULL,
    locality TEXT,
    country TEXT,
    continent TEXT,
    currency TEXT,
    property_type TEXT,
    status TEXT,
    latest_price NUMERIC NOT NULL,
    latest_delta_pct NUMERIC DEFAULT 0,
    latest_delta_value NUMERIC DEFAULT 0,
    last_event_at TIMESTAMP NOT NULL,
    source TEXT,
    listing_url TEXT,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def postgres_available() -> bool:
    """Return True if a MARKET_DATABASE_URL is configured and a short test
    connection to Postgres succeeds.

    This avoids assuming Postgres is available just because an env var is set
    (which would otherwise lead to immediate OperationalError when the DB is
    down). The test uses a short timeout so it returns quickly.
    """
    if not MARKET_DATABASE_URL:
        return False
    try:
        import psycopg
    except ImportError:  # pragma: no cover - optional dependency path
        return False

    try:
        # Attempt a quick connection; the short timeout keeps this fast.
        conn = psycopg.connect(MARKET_DATABASE_URL, timeout=2)
        conn.close()
        return True
    except Exception:
        return False


def get_market_connection():
    if not MARKET_DATABASE_URL:
        raise RuntimeError("MARKET_DATABASE_URL is not configured.")
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError("psycopg is required for Postgres market storage.") from exc

    try:
        return psycopg.connect(MARKET_DATABASE_URL)
    except Exception as exc:
        # Wrap low-level connection errors in a clearer RuntimeError so the
        # caller can handle it more gracefully (or we can provide a nice
        # message to the user) instead of allowing an unhandled
        # psycopg.OperationalError to bubble up.
        raise RuntimeError(
            f"Could not connect to Postgres at {MARKET_DATABASE_URL!r}: {exc}"
        ) from exc


def init_market_schema():
    with get_market_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(MARKET_SCHEMA_SQL)
        conn.commit()


def _event_from_row(row: pd.Series) -> dict:
    return {
        "event_key": f"{row['property_id']}::{pd.Timestamp(row['captured_at']).isoformat()}",
        "event_type": "price_update",
        "property_id": row["property_id"],
        "title": row["title"],
        "city": row["city"],
        "locality": row.get("locality", ""),
        "country": row.get("country", ""),
        "continent": row.get("continent", ""),
        "currency": row.get("currency", ""),
        "property_type": row.get("property_type", ""),
        "status": row.get("status", ""),
        "price": float(row["price"]),
        "delta_value": float(row.get("delta_value", 0) or 0),
        "delta_pct": float(row.get("delta_pct", 0) or 0),
        "captured_at": pd.Timestamp(row["captured_at"]).to_pydatetime(),
        "source": row.get("source", ""),
        "listing_url": row.get("listing_url", ""),
        "payload": json.dumps(
            {
                "property_id": row["property_id"],
                "city": row["city"],
                "locality": row.get("locality", ""),
                "price": float(row["price"]),
                "delta_pct": float(row.get("delta_pct", 0) or 0),
                "captured_at": pd.Timestamp(row["captured_at"]).isoformat(),
            }
        ),
    }


def publish_price_events(price_history: pd.DataFrame, batch_size: int = 50) -> int:
    rows = [_event_from_row(row) for _, row in price_history.sort_values("captured_at").iterrows()]
    if not rows:
        return 0

    insert_sql = """
        INSERT INTO market_price_events (
            event_key, event_type, property_id, title, city, locality, country, continent,
            currency, property_type, status, price, delta_value, delta_pct,
            captured_at, source, listing_url, payload
        ) VALUES (
            %(event_key)s, %(event_type)s, %(property_id)s, %(title)s, %(city)s, %(locality)s, %(country)s, %(continent)s,
            %(currency)s, %(property_type)s, %(status)s, %(price)s, %(delta_value)s, %(delta_pct)s,
            %(captured_at)s, %(source)s, %(listing_url)s, %(payload)s::jsonb
        )
        ON CONFLICT (event_key) DO NOTHING
    """
    snapshot_sql = """
        INSERT INTO market_listing_snapshots (
            property_id, title, city, locality, country, continent, currency,
            property_type, status, latest_price, latest_delta_pct, latest_delta_value,
            last_event_at, source, listing_url, updated_at
        ) VALUES (
            %(property_id)s, %(title)s, %(city)s, %(locality)s, %(country)s, %(continent)s, %(currency)s,
            %(property_type)s, %(status)s, %(price)s, %(delta_pct)s, %(delta_value)s,
            %(captured_at)s, %(source)s, %(listing_url)s, CURRENT_TIMESTAMP
        )
        ON CONFLICT (property_id) DO UPDATE SET
            title = EXCLUDED.title,
            city = EXCLUDED.city,
            locality = EXCLUDED.locality,
            country = EXCLUDED.country,
            continent = EXCLUDED.continent,
            currency = EXCLUDED.currency,
            property_type = EXCLUDED.property_type,
            status = EXCLUDED.status,
            latest_price = EXCLUDED.latest_price,
            latest_delta_pct = EXCLUDED.latest_delta_pct,
            latest_delta_value = EXCLUDED.latest_delta_value,
            last_event_at = EXCLUDED.last_event_at,
            source = EXCLUDED.source,
            listing_url = EXCLUDED.listing_url,
            updated_at = CURRENT_TIMESTAMP
    """

    with get_market_connection() as conn:
        with conn.cursor() as cur:
            for start in range(0, len(rows), batch_size):
                batch = rows[start : start + batch_size]
                cur.executemany(insert_sql, batch)
                cur.executemany(snapshot_sql, batch)
        conn.commit()
    return len(rows)


def load_price_history_from_postgres() -> pd.DataFrame | None:
    if not postgres_available():
        return None
    query = """
        SELECT
            property_id,
            title,
            city,
            locality,
            country,
            continent,
            currency,
            property_type,
            status,
            captured_at,
            price,
            delta_value,
            delta_pct,
            listing_url,
            source
        FROM market_price_events
        ORDER BY captured_at ASC, property_id ASC
    """
    with get_market_connection() as conn:
        history = pd.read_sql_query(query, conn)
    if history.empty:
        return None
    history["captured_at"] = pd.to_datetime(history["captured_at"])
    return history


def iter_price_event_messages(price_history: pd.DataFrame) -> Iterable[dict]:
    for _, row in price_history.sort_values("captured_at").iterrows():
        yield _event_from_row(row)
