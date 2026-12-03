import frappe
from frappe.model.document import Document


class TargetGroup(Document):
	pass


def validate_target_group_type(name, beneficiary_type, require_active=True):
	group = frappe.db.get_value("Target Group", name, ["group_name", "beneficiary_type", "is_active"], as_dict=True)
	if not group or (require_active and not group.is_active):
		frappe.throw("Chọn một nhóm đối tượng đang áp dụng." if require_active else "Nhóm đối tượng không tồn tại.")
	allowed_types = {"Household", "Citizen"} if beneficiary_type == "Both" else {beneficiary_type}
	if not group.beneficiary_type or group.beneficiary_type not in allowed_types:
		frappe.throw(f"Nhóm {group.group_name} chưa được phân loại phù hợp với đối tượng của hồ sơ.")
