"""Rebuild the history of verification cases created before Verification History existed."""

import frappe


def execute():
	from social_welfare.social_welfare.doctype.verification_history.verification_history import record_event

	logged = {
		(row.verification_case, row.event_type)
		for row in frappe.get_all("Verification History", fields=["verification_case", "event_type"])
	}
	for name in frappe.get_all("Verification Case", pluck="name", order_by="creation asc"):
		case = frappe.get_doc("Verification Case", name)
		# Each event is written with the status the case had right after it, as far as it can be told.
		events = [("REQUESTED", case.requested_by, case.requested_at, "AWAITING_REVIEW")]
		if case.assigned_reviewer:
			events.append(("CLAIMED", case.assigned_reviewer, case.review_started_at, "IN_REVIEW"))
		if case.status == "COMPLETED":
			events.append(("CONCLUDED", case.completed_by, case.completed_at, "COMPLETED"))
		for event_type, user, at, status in events:
			if (case.name, event_type) in logged:
				continue
			final_status = case.status
			case.status = status
			try:
				record_event(case, event_type, user=user, at=at or case.creation)
			finally:
				case.status = final_status
