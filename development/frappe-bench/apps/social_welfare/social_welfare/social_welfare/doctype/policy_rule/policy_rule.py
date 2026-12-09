import frappe
from frappe.model.document import Document
from social_welfare.social_welfare.doctype.target_group.target_group import validate_target_group_type


AGE_OPERATORS = {"GTE", "LTE", "EQ", "BETWEEN"}
HOUSEHOLD_CLASSIFICATION_OPTIONS = {
	"Poor Household": ("Poor Household",),
	"Near-poor Household": ("Near-poor Household",),
	"Poor or Near-poor Household": ("Poor Household", "Near-poor Household"),
}


def age_text(operator, age_from, age_to):
	return {
		"GTE": f"từ {age_from} tuổi trở lên",
		"LTE": f"đến {age_from} tuổi trở xuống",
		"EQ": f"đúng {age_from} tuổi",
		"BETWEEN": f"từ {age_from} đến {age_to} tuổi",
	}.get(operator, "")


class PolicyRule(Document):
	def validate(self):
		previous = self.get_doc_before_save()
		if previous and self.policy_version != previous.policy_version:
			frappe.throw("Không chuyển quy tắc sang phiên bản khác; hãy tạo quy tắc mới.")
		if frappe.db.get_value("Policy Version", self.policy_version, "status") != "DRAFT":
			frappe.throw("Chỉ được sửa quy tắc khi phiên bản chính sách ở trạng thái bản nháp.")
		self.validate_beneficiary_type()
		self.validate_target_groups()
		self.validate_age()
		self.validate_residential_groups()
		if self.household_classification and self.household_classification not in HOUSEHOLD_CLASSIFICATION_OPTIONS:
			frappe.throw("Chọn diện hộ được xét hợp lệ.")
		if not (self.target_groups or self.age_operator or self.household_classification or self.residential_groups):
			frappe.throw("Chọn ít nhất một điều kiện trong nhóm đối tượng, độ tuổi, phân loại hộ gia đình hoặc nơi lưu trú.")
		if not self.rule_code:
			self.rule_code = self.name
		if frappe.db.exists("Policy Rule", {"policy_version": self.policy_version, "rule_code": self.rule_code, "name": ["!=", self.name]}):
			frappe.throw("Mã điều kiện đã tồn tại trong phiên bản này.")

	def validate_beneficiary_type(self):
		policy = frappe.db.get_value("Policy Version", self.policy_version, "policy")
		policy_type = frappe.db.get_value("Policy", policy, "policy_type")
		if policy_type != "Both" and policy_type != self.beneficiary_type:
			frappe.throw("Loại hỗ trợ của quy tắc phải trùng với loại đối tượng của chính sách.")

	def validate_target_groups(self):
		groups = list(dict.fromkeys(row.target_group for row in self.target_groups))
		for group in groups:
			validate_target_group_type(group, self.beneficiary_type)
		self.set("target_groups", [{"target_group": group} for group in groups])

	def validate_age(self):
		if self.beneficiary_type == "Household" or not self.age_operator:
			self.age_operator, self.age_from, self.age_to = None, 0, 0
			return
		if self.age_operator not in AGE_OPERATORS:
			frappe.throw("Cách so sánh tuổi không hợp lệ.")
		if (self.age_from or 0) < 0 or (self.age_to or 0) < 0:
			frappe.throw("Tuổi không được âm.")
		if self.age_operator == "BETWEEN":
			if (self.age_to or 0) < (self.age_from or 0):
				frappe.throw("Tuổi bắt đầu không được lớn hơn tuổi kết thúc.")
		else:
			self.age_to = 0

	def validate_residential_groups(self):
		groups = list(dict.fromkeys(row.residential_group for row in self.residential_groups))
		for group in groups:
			if not frappe.db.get_value("Residential Group", group, "is_active"):
				frappe.throw(f"Tổ dân phố {group} không tồn tại hoặc đã ngừng áp dụng.")
		self.set("residential_groups", [{"residential_group": group} for group in groups])

	def on_trash(self):
		if frappe.db.get_value("Policy Version", self.policy_version, "status") != "DRAFT":
			frappe.throw("Không xóa quy tắc của phiên bản đã kích hoạt.")
