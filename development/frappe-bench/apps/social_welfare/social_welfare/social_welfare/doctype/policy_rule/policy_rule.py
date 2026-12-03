import frappe
from frappe.model.document import Document
from social_welfare.social_welfare.doctype.target_group.target_group import validate_target_group_type


class PolicyRule(Document):
	def validate(self):
		previous = self.get_doc_before_save()
		if previous and self.policy_version != previous.policy_version:
			frappe.throw("Không chuyển quy tắc sang phiên bản khác; hãy tạo quy tắc mới.")
		if frappe.db.get_value("Policy Version", self.policy_version, "status") != "DRAFT":
			frappe.throw("Chỉ được sửa quy tắc khi phiên bản chính sách ở trạng thái DRAFT.")
		if self.operator in ("EQ", "IN") and not self.expected_value:
			frappe.throw("Phép kiểm tra EQ/IN cần giá trị yêu cầu.")
		if self.condition_type == "TARGET_GROUP" and self.operator in {"EQ", "IN"} and any(
			self.has_value_changed(field) for field in ("condition_type", "operator", "expected_value")
		):
			policy = frappe.db.get_value("Policy Version", self.policy_version, "policy")
			policy_type = frappe.db.get_value("Policy", policy, "policy_type")
			groups = [value.strip() for value in self.expected_value.split(",") if value.strip()]
			if not groups or (self.operator == "EQ" and len(groups) != 1):
				frappe.throw("Chọn một nhóm cho phép Bằng hoặc chọn các nhóm cho phép Thuộc một trong.")
			for group in groups:
				validate_target_group_type(group, policy_type)
			self.expected_value = ",".join(groups)
		if frappe.db.exists("Policy Rule", {"policy_version": self.policy_version, "rule_code": self.rule_code, "name": ["!=", self.name]}):
			frappe.throw("Mã điều kiện đã tồn tại trong phiên bản này.")

	def on_trash(self):
		if frappe.db.get_value("Policy Version", self.policy_version, "status") != "DRAFT":
			frappe.throw("Không xóa quy tắc của phiên bản đã kích hoạt.")
