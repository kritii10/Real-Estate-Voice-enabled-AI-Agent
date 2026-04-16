from app.core.database import get_connection
from app.services.extractor import LeadState


def save_lead(lead: LeadState, summary: str, priority: str, lead_score: int, urgency: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO leads (
                name, phone, intent, budget, preferred_location, property_type, bedrooms,
                timeline, site_visit_requested, callback_requested, summary, priority, lead_score, urgency
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lead.name,
                lead.phone,
                lead.intent,
                lead.budget,
                lead.preferred_location,
                lead.property_type,
                lead.bedrooms,
                lead.timeline,
                int(lead.site_visit_requested),
                int(lead.callback_requested),
                summary,
                priority,
                lead_score,
                urgency,
            ),
        )
        return int(cursor.lastrowid)


def log_message(role: str, message: str, lead_id: int | None = None):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO conversations (lead_id, role, message) VALUES (?, ?, ?)",
            (lead_id, role, message),
        )


def create_appointment(lead_id: int, property_id: str, date: str, time: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO appointments (lead_id, property_id, date, time, status)
            VALUES (?, ?, ?, ?, 'requested')
            """,
            (lead_id, property_id, date, time),
        )
        return int(cursor.lastrowid)


def update_lead_workflow(lead_id: int, status: str, assigned_to: str, follow_up_notes: str):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE leads
            SET status = ?, assigned_to = ?, follow_up_notes = ?
            WHERE id = ?
            """,
            (status, assigned_to, follow_up_notes, lead_id),
        )


def mark_last_contacted(lead_id: int):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE leads
            SET last_contacted_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (lead_id,),
        )
