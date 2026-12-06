# Copyright (c) 2026, Student Project and contributors
# For license information, please see license.txt

from decimal import Decimal, InvalidOperation

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.naming import make_autoname


class Household(Document):
	def before_naming(self):
		if not self.household_code:
			self.household_code = make_autoname("HH-.YYYY.-.#####", doctype=self.doctype)

	def after_insert(self):
		if not self.get("create_head_member"):
			return
		citizen = frappe.get_doc({
			"doctype": "Citizen",
			"full_name": self.head_name,
			"date_of_birth": self.get("head_member_date_of_birth"),
			"gender": self.get("head_member_gender"),
			"national_id": self.get("head_member_national_id"),
			"phone": self.get("head_member_phone"),
			"household": self.name,
			"relationship": "Head",
		}).insert()
		# Citizen.after_insert persists the household link and count; keep this response in sync.
		self.head_citizen = citizen.name
		self.member_count = 1
		# The lasting personal details belong to Citizen, not the household form.
		form_fields = {
			"head_member_date_of_birth": None,
			"head_member_gender": None,
			"head_member_national_id": None,
			"head_member_phone": None,
			"create_head_member": 0,
		}
		frappe.db.set_value("Household", self.name, form_fields, update_modified=False)
		self.update(form_fields)

	def validate(self):
		self.validate_average_income()
		self.set_residential_group_name()
		self.validate_head_citizen()
		self.set_member_count()
		self.validate_legacy_classification()

	def validate_legacy_classification(self):
		previous = self.get_doc_before_save()
		if (previous and self.poverty_status != previous.poverty_status) or (
			self.is_new() and self.poverty_status
		):
			frappe.throw("Hãy ghi phân loại trong Lịch sử phân loại; không sửa nhãn phân loại cũ.")

	def validate_average_income(self):
		if self.average_income is None or not str(self.average_income).strip():
			frappe.throw("Vui lòng nhập thu nhập bình quân đầu người/tháng.")
		try:
			income = Decimal(str(self.average_income))
		except InvalidOperation:
			frappe.throw("Thu nhập bình quân phải là một số hợp lệ.")
		if not income.is_finite() or income < 0:
			frappe.throw("Thu nhập bình quân phải từ 0 đồng trở lên.")
		if income == 0 and not self.income_zero_confirmed:
			frappe.throw("Nhập thu nhập bình quân hoặc chọn Xác nhận hộ không có thu nhập.")
		if income > 0:
			self.income_zero_confirmed = 0

	def set_residential_group_name(self):
		if not self.has_value_changed("residential_group_ref"):
			if self.residential_group_ref:
				self.residential_group = self.get_doc_before_save().residential_group
			return
		if self.residential_group_ref:
			group = frappe.get_doc("Residential Group", self.residential_group_ref)
			if not group.is_active:
				frappe.throw("Hãy chọn một tổ dân phố đang áp dụng.")
			self.residential_group = group.group_name
		elif self.get_doc_before_save() and self.get_doc_before_save().residential_group_ref:
			self.residential_group = None

	def validate_head_citizen(self):
		if not self.head_citizen:
			return

		citizen = frappe.db.get_value("Citizen", self.head_citizen, ["household", "full_name", "relationship"], as_dict=True)
		if not citizen or citizen.household != self.name:
			frappe.throw(_("The head citizen must be a member of this household."))
		if citizen.relationship != "Head":
			frappe.throw("Công dân được chọn làm chủ hộ phải có quan hệ Chủ hộ.")
		self.head_name = citizen.full_name

	def set_member_count(self):
		self.member_count = frappe.db.count("Citizen", {"household": self.name}) if not self.is_new() else 0
