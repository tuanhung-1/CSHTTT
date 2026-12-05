import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

EVENT_LABELS = {
	"REQUESTED": "Cán bộ gửi yêu cầu xác minh",
	"CLAIMED": "Người xác minh nhận hồ sơ",
	"CONCLUDED": "Người xác minh ghi kết luận",
}

# Everything the sender typed in the request form, kept as it was when the case was sent.
FORM_FIELDS = (
	"beneficiary_type", "household", "citizen", "subject_label", "question_type", "target_group",
	"fact_date", "proposed_from", "proposed_to", "request_evidence_file", "request_note",
	"eligibility_result", "classification_standard", "classification_period",
)


def record_event(case, event_type, user=None, at=None):
	"""Append one line to the case history. Lines are never edited or removed."""
	user = user or frappe.session.user
	snapshot = {field: case.get(field) for field in FORM_FIELDS}
	if case.get("classification_snapshot"):
		snapshot["classification_snapshot"] = frappe.parse_json(case.classification_snapshot)
	values = {
		"doctype": "Verification History", "event_type": event_type, "event_label": EVENT_LABELS[event_type],
		"verification_case": case.name, "event_at": at or now_datetime(), "event_by": user,
		"status_after": case.status, "beneficiary_type": case.beneficiary_type,
		"household": case.household, "citizen": case.citizen, "subject_label": case.subject_label,
		"question_type": case.question_type, "target_group": case.target_group, "fact_date": case.fact_date,
		"proposed_from": case.proposed_from, "proposed_to": case.proposed_to,
		"evidence_file": case.request_evidence_file, "request_note": case.request_note,
		"form_snapshot": frappe.as_json(snapshot),
	}
	if event_type == "CONCLUDED":
		snapshot.update(conclusion=case.conclusion, verified_value=case.verified_value, finding=case.finding, basis=case.basis)
		values.update(
			conclusion=case.conclusion, verified_value=case.verified_value, verified_from=case.verified_from,
			verified_to=case.verified_to, finding=case.finding, basis=case.basis,
			conclusion_evidence_file=case.evidence_file, form_snapshot=frappe.as_json(snapshot),
		)
	previous = frappe.flags.social_welfare_history_write
	frappe.flags.social_welfare_history_write = True
	try:
		return frappe.get_doc(values).insert(ignore_permissions=True).name
	finally:
		frappe.flags.social_welfare_history_write = previous


class VerificationHistory(Document):
	def validate(self):
		if not frappe.flags.social_welfare_history_write:
			frappe.throw("Lịch sử xác minh được ghi tự động; không tạo hoặc sửa trực tiếp.", frappe.PermissionError)
		if not self.is_new():
			frappe.throw("Lịch sử xác minh đã ghi không được sửa.")

	def on_trash(self):
		frappe.throw("Không xóa lịch sử xác minh.")
