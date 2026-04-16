from pathlib import Path
import sys


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


from app.core.database import init_db, get_connection


LEADS = [
    {
        "name": "Kriti Sharma",
        "phone": "9876543210",
        "intent": "buy",
        "budget": 9000000,
        "preferred_location": "Whitefield",
        "property_type": "apartment",
        "bedrooms": 2,
        "timeline": "this weekend",
        "site_visit_requested": 1,
        "callback_requested": 0,
        "summary": "Hot lead. Buyer interested in 2 BHK in Whitefield under 90 lakhs. Requested a site visit this weekend.",
        "priority": "hot",
        "status": "qualified",
        "assigned_to": "Aarav Mehta",
        "follow_up_notes": "Confirmed interest in metro-connected projects. Prefers Saturday afternoon visit.",
    },
    {
        "name": "Rohan Kapoor",
        "phone": "9810012345",
        "intent": "buy",
        "budget": 28000000,
        "preferred_location": "Gurugram",
        "property_type": "apartment",
        "bedrooms": 3,
        "timeline": "next week",
        "site_visit_requested": 0,
        "callback_requested": 1,
        "summary": "Warm lead. Buyer comparing 3 BHK options in Gurugram around 2.8 crore and asked for an agent callback.",
        "priority": "warm",
        "status": "contacted",
        "assigned_to": "Sana Verma",
        "follow_up_notes": "Asked about ready-to-move inventory and clubhouse amenities.",
    },
    {
        "name": "Meera Nair",
        "phone": "9898989898",
        "intent": "rent",
        "budget": 55000,
        "preferred_location": "Indiranagar",
        "property_type": "apartment",
        "bedrooms": 2,
        "timeline": "immediately",
        "site_visit_requested": 0,
        "callback_requested": 1,
        "summary": "Warm rental lead. Looking for a 2 BHK in Indiranagar with immediate move-in and requested a callback.",
        "priority": "warm",
        "status": "new",
        "assigned_to": "",
        "follow_up_notes": "",
    },
]

CONVERSATIONS = {
    1: [
        ("user", "I need a 2 BHK in Whitefield under 90 lakhs and I want a site visit this weekend."),
        ("assistant", "I found matching options in Whitefield and can help book a site visit once I have your name and phone number."),
        ("user", "My name is Kriti Sharma and my phone is 9876543210."),
        ("assistant", "Perfect. I have saved your lead and marked this as a hot site-visit request."),
    ],
    2: [
        ("user", "I want a 3 BHK in Gurugram around 2.8 crore."),
        ("assistant", "I found a few family-scale apartments in Gurugram and can arrange a callback to discuss shortlisted projects."),
    ],
}

APPOINTMENTS = [
    {"lead_index": 1, "property_id": "P001", "date": "2026-04-12", "time": "03:00 PM", "status": "requested"},
]


def main():
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM appointments")
        conn.execute("DELETE FROM conversations")
        conn.execute("DELETE FROM leads")

        lead_ids = []
        for lead in LEADS:
            cursor = conn.execute(
                """
                INSERT INTO leads (
                    name, phone, intent, budget, preferred_location, property_type, bedrooms,
                    timeline, site_visit_requested, callback_requested, summary, priority,
                    status, assigned_to, follow_up_notes, last_contacted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    lead["name"],
                    lead["phone"],
                    lead["intent"],
                    lead["budget"],
                    lead["preferred_location"],
                    lead["property_type"],
                    lead["bedrooms"],
                    lead["timeline"],
                    lead["site_visit_requested"],
                    lead["callback_requested"],
                    lead["summary"],
                    lead["priority"],
                    lead["status"],
                    lead["assigned_to"],
                    lead["follow_up_notes"],
                ),
            )
            lead_ids.append(int(cursor.lastrowid))

        for idx, messages in CONVERSATIONS.items():
            lead_id = lead_ids[idx - 1]
            for role, message in messages:
                conn.execute(
                    "INSERT INTO conversations (lead_id, role, message) VALUES (?, ?, ?)",
                    (lead_id, role, message),
                )

        for appointment in APPOINTMENTS:
            lead_id = lead_ids[appointment["lead_index"] - 1]
            conn.execute(
                """
                INSERT INTO appointments (lead_id, property_id, date, time, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    lead_id,
                    appointment["property_id"],
                    appointment["date"],
                    appointment["time"],
                    appointment["status"],
                ),
            )

    print("Demo data seeded successfully.")


if __name__ == "__main__":
    main()
