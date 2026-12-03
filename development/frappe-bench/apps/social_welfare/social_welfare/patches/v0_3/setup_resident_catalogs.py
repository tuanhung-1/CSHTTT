"""Install the Hòa Khánh demo catalog and classify existing target groups."""

from collections import defaultdict
from unicodedata import normalize

import frappe


# Keep the order stable to preserve identifiers. Hòa Phú is also a distinct unnumbered group.
RESIDENTIAL_GROUPS = (
	"An Ngãi Đông", "An Ngãi Tây 1", "An Ngãi Tây 2",
	*(f"Chơn Tâm {number}" for number in range(1, 8)),
	*(f"Đà Sơn {number}" for number in range(1, 9)),
	"Đại La", "Hòa Khê",
	*(f"Hòa Mỹ {number}" for number in range(1, 8)),
	"Hòa Phú",
	*(f"Hòa Phú {number}" for number in range(1, 13)),
	*(f"Khánh Sơn {number}" for number in range(1, 4)),
	"Phú Hạ", "Phú Thượng",
	*(f"Phước Lý {number}" for number in range(1, 4)),
	"Trung Nghĩa 1", "Trung Nghĩa 2", "Tùng Sơn", "Xuân Phú",
)

DEFAULT_TARGET_GROUPS = (
	("MERITORIOUS_PERSON", "Người có công", "Citizen"),
	("MERITORIOUS_RELATIVE", "Thân nhân người có công", "Citizen"),
	("SOCIAL_PROTECTION", "Đối tượng bảo trợ xã hội", "Citizen"),
	("DISABILITY", "Người khuyết tật", "Citizen"),
	("CHILDREN", "Trẻ em", "Citizen"),
	("HOUSEHOLD_MERITORIOUS", "Hộ có người có công hoặc thân nhân người có công", "Household"),
	("HOUSEHOLD_DISASTER", "Hộ bị ảnh hưởng bởi thiên tai", "Household"),
	("HOUSEHOLD_EMERGENCY", "Hộ gặp khó khăn đột xuất", "Household"),
	("HOUSEHOLD_HOUSING", "Hộ cần hỗ trợ về nhà ở", "Household"),
)


def execute():
	setup_residential_groups()
	setup_target_groups()


def comparable_name(value):
	return normalize("NFC", " ".join((value or "").split())).casefold()


def setup_residential_groups():
	for index, name in enumerate(RESIDENTIAL_GROUPS, 1):
		if not frappe.db.exists("Residential Group", {"group_name": name}):
			frappe.get_doc({
				"doctype": "Residential Group", "group_code": f"HK-{index:03}", "group_name": name,
			}).insert(ignore_permissions=True)

	by_name = defaultdict(set)
	for group in frappe.get_all("Residential Group", fields=["name", "group_name"]):
		by_name[comparable_name(group.group_name)].add(group.name)
	for household in frappe.get_all("Household", fields=["name", "residential_group", "residential_group_ref"]):
		matches = by_name.get(comparable_name(household.residential_group), ())
		if not household.residential_group_ref and len(matches) == 1:
			frappe.db.set_value(
				"Household", household.name, "residential_group_ref", next(iter(matches)), update_modified=False,
			)


def setup_target_groups():
	types = defaultdict(set)
	for code, label, beneficiary_type in DEFAULT_TARGET_GROUPS:
		types[code].add(beneficiary_type)
		if not frappe.db.exists("Target Group", code):
			frappe.get_doc({
				"doctype": "Target Group", "group_code": code,
				"group_name": label, "beneficiary_type": beneficiary_type,
			}).insert(ignore_permissions=True)

	# Keep older groups used for both subjects available in history until staff classify them.
	types["TEST_DISASTER_AFFECTED"].add("Household")
	for doctype in ("Target Group Assignment", "Verification Case"):
		for row in frappe.get_all(doctype, fields=["target_group", "citizen", "household"]):
			if row.target_group:
				types[row.target_group].add("Citizen" if row.citizen else "Household")
	for program in frappe.get_all("Support Program", fields=["target_group_ref", "beneficiary_type"]):
		if program.target_group_ref and program.beneficiary_type in {"Household", "Citizen"}:
			types[program.target_group_ref].add(program.beneficiary_type)
	for group in frappe.get_all("Target Group", fields=["name", "beneficiary_type"]):
		observed = types[group.name]
		if not group.beneficiary_type and len(observed) == 1:
			frappe.db.set_value("Target Group", group.name, "beneficiary_type", next(iter(observed)), update_modified=False)
