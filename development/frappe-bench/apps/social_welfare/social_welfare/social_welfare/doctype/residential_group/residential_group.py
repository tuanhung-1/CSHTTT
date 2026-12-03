import frappe
from frappe.model.document import Document


class ResidentialGroup(Document):
	def validate(self):
		self.group_name = " ".join((self.group_name or "").split())
		previous = self.get_doc_before_save()
		if previous and previous.group_name != self.group_name:
			ensure_unused(previous.name, previous.group_name)

	def on_trash(self):
		ensure_unused(self.name, self.group_name)


def ensure_unused(name, group_name):
	if (
		frappe.db.exists("Household", {"residential_group_ref": name})
		or frappe.db.exists("Household", {"residential_group": group_name})
		or frappe.db.sql(
			"""SELECT name FROM `tabEligibility Result`
			WHERE JSON_UNQUOTE(JSON_EXTRACT(IF(JSON_VALID(input_snapshot), input_snapshot, NULL),
				'$.residential_group')) = %s LIMIT 1""",
			(group_name,),
		)
	):
		frappe.throw("Tổ dân phố đã được dùng trong hồ sơ hoặc kết quả rà soát. Hãy chọn ngừng áp dụng để giữ lịch sử.")
