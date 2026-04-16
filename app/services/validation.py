from __future__ import annotations

from datetime import date

from app.services.extractor import LeadState, is_valid_phone, lead_completion_status


def validate_lead_for_save(lead: LeadState) -> list[str]:
    issues = []
    status = lead_completion_status(lead)

    if not status["intent"]:
        issues.append("Select or capture whether the lead wants to buy, rent, or invest.")
    if not status["preferred_location"]:
        issues.append("Preferred location is missing.")
    if not status["budget"]:
        issues.append("Budget is missing.")
    if not status["phone"]:
        issues.append("A valid 10-digit phone number is required before saving.")

    return issues


def validate_booking_request(
    lead: LeadState,
    action_type: str,
    visit_date: date,
    property_id: str,
) -> list[str]:
    issues = []
    if action_type == "None":
        return issues

    if not lead.name:
        issues.append("Lead name is required for callback or site visit requests.")
    if not is_valid_phone(lead.phone):
        issues.append("A valid 10-digit phone number is required for callback or site visit requests.")
    if visit_date < date.today():
        issues.append("Booking date cannot be in the past.")
    if action_type == "Site Visit" and not property_id:
        issues.append("A recommended property is required before requesting a site visit.")

    return issues
