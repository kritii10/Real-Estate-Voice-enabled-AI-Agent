import pandas as pd

from app.core.database import get_connection
from app.data.loaders import load_global_properties


def fetch_leads() -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM leads ORDER BY created_at DESC", conn)


def fetch_appointments() -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM appointments ORDER BY created_at DESC", conn)


def fetch_conversations() -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query("SELECT * FROM conversations ORDER BY created_at DESC", conn)


def fetch_lead_by_id(lead_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        return dict(row) if row else None


def fetch_conversations_for_lead(lead_id: int) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM conversations WHERE lead_id = ? ORDER BY created_at ASC",
            conn,
            params=(lead_id,),
        )


def fetch_appointments_for_lead(lead_id: int) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM appointments WHERE lead_id = ? ORDER BY created_at DESC",
            conn,
            params=(lead_id,),
        )


def filter_leads(
    leads: pd.DataFrame,
    query: str = "",
    priority: str = "All",
    status: str = "All",
    intent: str = "All",
):
    filtered = leads.copy()
    if query:
        needle = query.lower()
        filtered = filtered[
            filtered.astype(str).apply(
                lambda row: row.str.lower().str.contains(needle, regex=False).any(),
                axis=1,
            )
        ]
    if priority != "All":
        filtered = filtered[filtered["priority"].fillna("").str.lower() == priority.lower()]
    if status != "All":
        filtered = filtered[filtered["status"].fillna("").str.lower() == status.lower()]
    if intent != "All":
        filtered = filtered[filtered["intent"].fillna("").str.lower() == intent.lower()]
    return filtered


def fetch_global_properties() -> pd.DataFrame:
    return load_global_properties()


def filter_global_properties(
    properties: pd.DataFrame,
    query: str = "",
    continent: str = "All",
    property_type: str = "All",
    country: str = "All",
):
    filtered = properties.copy()
    if query:
        needle = query.lower()
        filtered = filtered[
            filtered.astype(str).apply(
                lambda row: row.str.lower().str.contains(needle, regex=False).any(),
                axis=1,
            )
        ]
    if continent != "All":
        filtered = filtered[filtered["continent"] == continent]
    if property_type != "All":
        filtered = filtered[filtered["property_type"] == property_type]
    if country != "All":
        filtered = filtered[filtered["country"] == country]
    return filtered
