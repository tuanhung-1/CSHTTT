"""Shared verification queue and reviewer conclusions for welfare eligibility facts."""

import frappe
from frappe.utils import cint, getdate, now_datetime, nowdate

from social_welfare.classification import assess_household
from social_welfare.permissions import OFFICER, VERIFIER, is_admin
from social_welfare.social_welfare.doctype.household_classification.household_classification import CLASSIFICATIONS
from social_welfare.social_welfare.doctype.target_group.target_group import validate_target_group_type
from social_welfare.social_welfare.doctype.target_group_assignment.target_group_assignment import (
	ensure_verified_assignment,
	lock_group_subject,
)
from social_welfare.social_welfare.doctype.verification_history.verification_history import record_event

QUESTION_TYPES = {"TARGET_GROUP", "RESIDENCY", "CLASSIFICATION", "OTHER"}
CONCLUSIONS = {"CONFIRMED", "NOT_CONFIRMED", "INSUFFICIENT"}
OPEN_STATUSES = ("AWAITING_REVIEW", "IN_REVIEW")


def require_officer():
	if not is_admin() and OFFICER not in frappe.get_roles():
		frappe.throw("Chỉ cán bộ an sinh được gửi yêu cầu xác minh.", frappe.PermissionError)


def require_reviewer():
	if not is_admin() and VERIFIER not in frappe.get_roles():
		frappe.throw("Chỉ người xác minh được nhận hồ sơ và ghi kết luận.", frappe.PermissionError)


@frappe.whitelist()
def get_verification_queue(start=0):
	require_reviewer()
	user = frappe.session.user
	filters = {"status": "AWAITING_REVIEW", "assigned_reviewer": ["is", "not set"]}
	if not is_admin():
		filters["requested_by"] = ["!=", user]
	page_length = 25
	rows = frappe.get_all(
		"Verification Case",
		filters=filters,
		fields=["name", "beneficiary_type", "question_type", "target_group", "requested_at"],
		order_by="requested_at asc, name asc",
		limit_start=max(0, cint(start)),
		limit_page_length=page_length + 1,
	)
	visible = rows[:page_length]
	group_names = {row.target_group for row in visible if row.target_group}
	if group_names:
		groups = frappe.get_all("Target Group", filters={"name": ["in", sorted(group_names)]}, fields=["name", "group_name"])
		labels = {group.name: group.group_name for group in groups}
		for row in visible:
			row.target_group_name = labels.get(row.target_group, row.target_group)
	return {"rows": visible, "has_more": len(rows) > page_length, "page_length": page_length}


@frappe.whitelist(methods=["POST"])
def claim_verification(name):
	require_reviewer()
	case = frappe.get_doc("Verification Case", name, for_update=True)
	if not is_admin() and case.requested_by == frappe.session.user:
		frappe.throw("Người yêu cầu không được nhận hồ sơ của mình.", frappe.PermissionError)
	if case.status != "AWAITING_REVIEW" or case.assigned_reviewer:
		frappe.throw("Hồ sơ đã có người nhận hoặc đã hoàn tất. Hãy làm mới hàng đợi.")

	case.assigned_reviewer, case.review_started_at, case.status = frappe.session.user, now_datetime(), "IN_REVIEW"
	save_verification_case(case)
	record_event(case, "CLAIMED", at=case.review_started_at)
	return case.name


def save_verification_case(case):
	previous = frappe.flags.social_welfare_verification_action
	frappe.flags.social_welfare_verification_action = case.name
	try:
		case.save(ignore_permissions=True)
	finally:
		frappe.flags.social_welfare_verification_action = previous


def negative_target_group_verified(beneficiary_type, name, target_group, fact_date):
	"""A documented negative conclusion changes missing group data to a known failure."""
	field = "citizen" if beneficiary_type == "Citizen" else "household"
	rows = frappe.get_all(
		"Verification Case",
		filters={"beneficiary_type": beneficiary_type, field: name, "target_group": target_group,
			"question_type": "TARGET_GROUP", "fact_date": getdate(fact_date), "status": "COMPLETED"},
		fields=["conclusion"], order_by="completed_at desc, creation desc", limit=1,
	)
	return bool(rows and rows[0].conclusion == "NOT_CONFIRMED")


def verification_subject(eligibility_result, beneficiary_type, beneficiary, assessment_date=None):
	if eligibility_result:
		result = frappe.get_doc("Eligibility Result", eligibility_result)
		result.check_permission("read")
		if result.result_status != "NEED_VERIFICATION":
			frappe.throw("Chỉ kết quả cần xác minh mới được gửi từ lần rà soát.")
		beneficiary_type = result.beneficiary_type
		beneficiary = result.citizen or result.household
		fact_date = frappe.db.get_value("Eligibility Run", result.eligibility_run, "cutoff_date")
	else:
		fact_date = assessment_date or nowdate()
	if beneficiary_type not in {"Household", "Citizen"} or not beneficiary:
		frappe.throw("Chọn một hộ hoặc công dân cần xác minh.")
	subject = frappe.get_doc(beneficiary_type, beneficiary)
	subject.check_permission("read")
	household = beneficiary if beneficiary_type == "Household" else subject.household
	if not household:
		frappe.throw("Công dân chưa thuộc hộ gia đình.")
	return beneficiary_type, beneficiary, household, getdate(fact_date)


def validate_group_proposal(question_type, fact_date, proposed_from, proposed_to, evidence_file):
	"""Check the validity period and private evidence a submitter proposes for a target-group request.

	A classification request carries evidence only; it has no proposed validity period.
	"""
	if question_type == "CLASSIFICATION":
		proposed_from = proposed_to = None
	elif question_type != "TARGET_GROUP":
		return None, None, None
	if bool(proposed_from) != bool(proposed_to):
		frappe.throw("Nhập đủ ngày bắt đầu và ngày kết thúc hiệu lực đề xuất.")
	if proposed_from:
		if getdate(proposed_from) > getdate(proposed_to):
			frappe.throw("Ngày bắt đầu hiệu lực không được sau ngày kết thúc.")
		if getdate(proposed_from) > fact_date or getdate(proposed_to) < fact_date:
			frappe.throw(f"Khoảng hiệu lực đề xuất phải bao gồm ngày dữ liệu cần xác minh ({fact_date.strftime('%d/%m/%Y')}).")
	if evidence_file:
		file = frappe.db.get_value("File", {"file_url": evidence_file}, ["is_private", "owner"], as_dict=True)
		if not file or not file.is_private or (not is_admin() and file.owner != frappe.session.user):
			frappe.throw("Chỉ dùng tệp riêng tư do chính bạn tải lên.")
	return proposed_from or None, proposed_to or None, evidence_file or None


@frappe.whitelist()
def preview_classification(classification_inputs, beneficiary=None, eligibility_result=None, assessment_date=None):
	require_officer()
	_, _, household, fact_date = verification_subject(eligibility_result, "Household", beneficiary, assessment_date)
	doc = frappe.get_doc("Household", household)
	doc.check_permission("read")
	return assess_household(doc, classification_inputs, fact_date)


@frappe.whitelist(methods=["POST"])
def create_verification_request(question_type, request_note, target_group=None, eligibility_result=None,
		beneficiary_type=None, beneficiary=None, classification_inputs=None, assessment_date=None, expected_income=None,
		proposed_from=None, proposed_to=None, evidence_file=None):
	require_officer()
	if question_type not in QUESTION_TYPES or not (request_note or "").strip():
		frappe.throw("Chọn nội dung và ghi rõ yêu cầu xác minh.")
	beneficiary_type, beneficiary, household, fact_date = verification_subject(
		eligibility_result, beneficiary_type, beneficiary, assessment_date if question_type == "CLASSIFICATION" else None
	)
	if question_type == "TARGET_GROUP":
		validate_target_group_type(target_group, beneficiary_type)
	else:
		target_group = None
	field = "citizen" if beneficiary_type == "Citizen" else "household"
	lock_group_subject(beneficiary_type, beneficiary)
	snapshot = None
	if question_type == "CLASSIFICATION":
		if beneficiary_type == "Citizen":
			household = frappe.db.get_value("Citizen", beneficiary, "household", for_update=True)
			if not household:
				frappe.throw("Công dân chưa thuộc hộ gia đình.")
		doc = frappe.get_doc("Household", household, for_update=True)
		doc.check_permission("read")
		snapshot = assess_household(doc, classification_inputs, fact_date)
		if snapshot["income"] is None:
			frappe.throw("Hãy cập nhật thu nhập trong hồ sơ hộ hoặc xác nhận hộ không có thu nhập trước khi gửi.")
		if expected_income != snapshot["income"]:
			frappe.throw("Thu nhập đã thay đổi hoặc chưa được đối chiếu. Hãy xem lại gợi ý trước khi gửi.")
	duplicate_filters = {
		field: beneficiary, "question_type": question_type, "target_group": target_group,
		"fact_date": fact_date, "status": ["in", OPEN_STATUSES],
	}
	if snapshot:
		duplicate_filters.update(classification_standard=snapshot["standard"], classification_period=snapshot["period"])
	if frappe.db.get_value("Verification Case", duplicate_filters, "name", for_update=True):
		frappe.throw("Đã có yêu cầu xác minh đang chờ cho nội dung này.")
	proposed_from, proposed_to, evidence_file = validate_group_proposal(
		question_type, fact_date, proposed_from, proposed_to, evidence_file
	)
	case = frappe.get_doc({
		"doctype": "Verification Case", "eligibility_result": eligibility_result,
		"beneficiary_type": beneficiary_type, field: beneficiary,
		"question_type": question_type, "target_group": target_group, "fact_date": fact_date,
		"proposed_from": proposed_from, "proposed_to": proposed_to, "request_evidence_file": evidence_file,
		"request_note": request_note.strip(),
		"requested_by": frappe.session.user, "requested_at": now_datetime(), "status": "AWAITING_REVIEW",
		"classification_standard": snapshot["standard"] if snapshot else None,
		"classification_period": snapshot["period"] if snapshot else None,
		"classification_snapshot": frappe.as_json(snapshot) if snapshot else None,
	})
	previous = frappe.flags.social_welfare_verification_action
	frappe.flags.social_welfare_verification_action = "create"
	try:
		case.insert(ignore_permissions=True)
	finally:
		frappe.flags.social_welfare_verification_action = previous
	if evidence_file:
		# A private file nobody has attached can only be opened by its owner; attach it so reviewers can read it.
		frappe.db.set_value("File", {"file_url": evidence_file}, {
			"attached_to_doctype": "Verification Case", "attached_to_name": case.name,
			"attached_to_field": "request_evidence_file",
		}, update_modified=False)
	record_event(case, "REQUESTED", at=case.requested_at)
	return case.name


@frappe.whitelist(methods=["POST"])
def complete_verification(name, conclusion, finding, basis, verified_value=None,
		verified_from=None, verified_to=None, evidence_file=None):
	require_reviewer()
	if conclusion not in CONCLUSIONS or not (finding or "").strip() or not (basis or "").strip():
		frappe.throw("Chọn kết luận và ghi nội dung cùng căn cứ xác minh.")
	case = frappe.get_doc("Verification Case", name)
	case.check_permission("read")
	confirm_group = conclusion == "CONFIRMED" and case.question_type == "TARGET_GROUP"
	if confirm_group:
		lock_group_subject(case.beneficiary_type, case.citizen or case.household)
	case = frappe.get_doc("Verification Case", name, for_update=True)
	if not case.assigned_reviewer:
		frappe.throw("Hãy nhận hồ sơ xác minh trước khi ghi kết luận.", frappe.PermissionError)
	if not is_admin() and case.assigned_reviewer != frappe.session.user:
		frappe.throw("Hồ sơ này được giao cho người xác minh khác.", frappe.PermissionError)
	if not is_admin() and case.requested_by == frappe.session.user:
		frappe.throw("Người yêu cầu không được tự kết luận hồ sơ mình đã gửi.", frappe.PermissionError)
	if case.status not in OPEN_STATUSES:
		frappe.throw("Hồ sơ đã có kết luận; không được sửa lịch sử.")
	if confirm_group:
		if not verified_from or not verified_to or getdate(verified_from) > getdate(case.fact_date) or getdate(verified_to) < getdate(case.fact_date):
			frappe.throw("Nhập khoảng hiệu lực đã xác minh, bao gồm ngày dữ liệu cần xác minh.")
		if getdate(verified_from) > getdate(verified_to):
			frappe.throw("Ngày bắt đầu hiệu lực không được sau ngày kết thúc.")
	if conclusion == "CONFIRMED" and case.question_type in {"RESIDENCY", "CLASSIFICATION"} and not (verified_value or "").strip():
		frappe.throw("Nhập giá trị địa bàn hoặc phân loại đã xác minh.")
	if (conclusion == "CONFIRMED" and case.question_type == "CLASSIFICATION"
			and case.classification_snapshot and verified_value.strip() not in CLASSIFICATIONS):
		frappe.throw("Chọn phân loại đã xác minh hợp lệ.")
	if evidence_file:
		file = frappe.db.get_value("File", {"file_url": evidence_file}, ["is_private", "owner"], as_dict=True)
		if not file or not file.is_private or (not is_admin() and file.owner != frappe.session.user):
			frappe.throw("Chỉ dùng tệp riêng tư do chính người xác minh tải lên.")
	case.status, case.conclusion = "COMPLETED", conclusion
	case.finding, case.basis = finding.strip(), basis.strip()
	case.verified_value = (verified_value or "").strip() if conclusion == "CONFIRMED" else None
	case.verified_from = verified_from if conclusion == "CONFIRMED" and case.question_type == "TARGET_GROUP" else None
	case.verified_to = verified_to if conclusion == "CONFIRMED" and case.question_type == "TARGET_GROUP" else None
	case.evidence_file = evidence_file or None
	case.completed_by, case.completed_at = frappe.session.user, now_datetime()
	savepoint = "verification_conclusion"
	frappe.db.savepoint(savepoint)
	try:
		save_verification_case(case)
		if confirm_group:
			assignment = ensure_verified_assignment(case)
			case.db_set("result_assignment", assignment, update_modified=False)
		record_event(case, "CONCLUDED", at=case.completed_at)
	except Exception:
		frappe.db.rollback(save_point=savepoint)
		raise
	else:
		frappe.db.release_savepoint(savepoint)
	return case.name
