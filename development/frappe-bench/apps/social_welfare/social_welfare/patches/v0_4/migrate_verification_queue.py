import frappe


def execute():
	frappe.db.set_value(
		"Verification Case",
		{"status": "AWAITING_REVIEW", "assigned_reviewer": ["is", "set"]},
		"status",
		"IN_REVIEW",
		update_modified=False,
	)
	linked = frappe.db.sql(
		"""
		SELECT vc.name, MIN(assignment.name) AS assignment
		  FROM `tabVerification Case` vc
		  JOIN `tabTarget Group Assignment` assignment ON assignment.verification_case = vc.name
		 WHERE vc.status = 'COMPLETED' AND vc.conclusion = 'CONFIRMED'
		   AND vc.question_type = 'TARGET_GROUP' AND COALESCE(vc.result_assignment, '') = ''
		 GROUP BY vc.name
		HAVING COUNT(*) = 1
		""",
		as_dict=True,
	)
	for row in linked:
		frappe.db.set_value(
			"Verification Case", row.name, "result_assignment", row.assignment, update_modified=False
		)
