import frappe
from frappe.model.document import Document
from frappe.utils import getdate
from social_welfare.social_welfare.doctype.target_group.target_group import validate_target_group_type


def lock_group_subject(beneficiary_type, name):
	doctype = "Citizen" if beneficiary_type == "Citizen" else "Household"
	frappe.db.get_value(doctype, name, "name", for_update=True)


def ensure_verified_assignment(case):
	"""Reuse an assignment covering the verified interval or create one from the conclusion."""
	if case.status != "COMPLETED" or case.conclusion != "CONFIRMED" or case.question_type != "TARGET_GROUP":
		frappe.throw("Hồ sơ xác minh chưa xác nhận nhóm đối tượng.")
	validate_target_group_type(case.target_group, case.beneficiary_type)
	lock_group_subject(case.beneficiary_type, case.citizen or case.household)
	field = "citizen" if case.citizen else "household"
	covering = frappe.db.get_value("Target Group Assignment", {
		field: case.get(field), "target_group": case.target_group, "status": "ACTIVE",
		"valid_from": ["<=", case.verified_from], "valid_to": [">=", case.verified_to],
	}, "name", for_update=True)
	if covering:
		return covering

	previous = frappe.flags.social_welfare_automatic_target_assignment
	frappe.flags.social_welfare_automatic_target_assignment = case.name
	try:
		assignment = frappe.get_doc({
			"doctype": "Target Group Assignment", field: case.get(field),
			"target_group": case.target_group, "verification_case": case.name,
			"valid_from": case.verified_from, "valid_to": case.verified_to,
		}).insert(ignore_permissions=True)
	finally:
		frappe.flags.social_welfare_automatic_target_assignment = previous
	return assignment.name


class TargetGroupAssignment(Document):
	def validate(self):
		if bool(self.citizen) == bool(self.household):
			frappe.throw("Chọn đúng một đối tượng: Công dân hoặc Hộ gia đình.")
		if getdate(self.valid_from) > getdate(self.valid_to):
			frappe.throw("Ngày bắt đầu hiệu lực không được sau ngày kết thúc.")
		if self.is_new():
			if not self.verification_case or frappe.flags.social_welfare_automatic_target_assignment != self.verification_case:
				frappe.throw("Hệ thống tự gán nhóm khi hồ sơ xác minh có kết luận xác nhận.", frappe.PermissionError)
			if self.status != "ACTIVE" or self.void_reason:
				frappe.throw("Bản gán nhóm mới phải ở trạng thái đang có hiệu lực.")
			verification = frappe.get_doc("Verification Case", self.verification_case, for_update=True)
			verification.check_permission("read")
			if verification.status != "COMPLETED" or verification.conclusion != "CONFIRMED" or verification.question_type != "TARGET_GROUP":
				frappe.throw("Hồ sơ xác minh chưa xác nhận nhóm đối tượng.")
			if (
				verification.target_group != self.target_group
				or (verification.citizen or None) != (self.citizen or None)
				or (verification.household or None) != (self.household or None)
			):
				frappe.throw("Hồ sơ xác minh không khớp nhóm hoặc đối tượng được gán.")
			if getdate(self.valid_from) < getdate(verification.verified_from) or getdate(self.valid_to) > getdate(verification.verified_to):
				frappe.throw("Khoảng hiệu lực gán nhóm phải nằm trong thời gian đã được xác minh.")
			validate_target_group_type(self.target_group, "Citizen" if self.citizen else "Household")
			field = "citizen" if self.citizen else "household"
			lock_group_subject("Citizen" if self.citizen else "Household", self.get(field))
			overlap = frappe.db.get_value("Target Group Assignment", {
				field: self.get(field), "target_group": self.target_group, "status": "ACTIVE",
				"valid_from": ["<=", self.valid_to], "valid_to": [">=", self.valid_from],
			}, "name", for_update=True)
			if overlap:
				frappe.throw(f"Khoảng xác minh chồng lấn với bản gán {overlap}. Hãy đối chiếu lại ngày hiệu lực.")
			return
		previous = self.get_doc_before_save()
		protected = ("target_group", "citizen", "household", "verification_case", "valid_from", "valid_to", "evidence")
		if any(self.has_value_changed(field) for field in protected):
			frappe.throw("Lịch sử gán nhóm đã lưu không được sửa. Hãy tạo bản ghi mới.")
		if any(self.has_value_changed(field) for field in ("status", "void_reason")):
			if not (
				frappe.flags.social_welfare_void_target_group_assignment == self.name
				and previous.status == "ACTIVE" and self.status == "VOID" and self.void_reason
			):
				frappe.throw("Chỉ được hủy hiệu lực có lý do qua thao tác được phân quyền.")

	def on_trash(self):
		frappe.throw("Không xóa lịch sử gán nhóm đối tượng.")
