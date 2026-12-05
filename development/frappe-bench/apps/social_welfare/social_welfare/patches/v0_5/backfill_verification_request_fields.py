"""Fill the request-form fields that older verification cases never stored."""

import frappe


def execute():
	from social_welfare.social_welfare.doctype.verification_case.verification_case import subject_text

	cases = frappe.get_all(
		"Verification Case",
		fields=["name", "beneficiary_type", "household", "citizen", "subject_label", "case_code"],
	)
	for case in cases:
		updates = {}
		if not case.case_code:
			updates["case_code"] = case.name
		if not case.subject_label:
			updates["subject_label"] = subject_text(case.beneficiary_type, case.citizen or case.household)
		if updates:
			frappe.db.set_value("Verification Case", case.name, updates, update_modified=False)
