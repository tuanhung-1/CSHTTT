"""Ward roles and assignment-based access, applied to lists and direct reads."""

import frappe

OFFICER = "Social Welfare Officer"
VERIFIER = "Social Welfare Reviewer"  # Retain the existing role ID and users.
LEADER = "Social Welfare Manager"
FINANCE = "Social Welfare Finance"
ROLES = {OFFICER, VERIFIER, LEADER, FINANCE}


def is_admin(user=None):
	return (user or frappe.session.user) == "Administrator"


def reviewer_case_scope(doctype, user):
	matches = {
		"Household": "COALESCE(NULLIF(vc.household, ''), c.household) = `tabHousehold`.name",
		"Citizen": "(vc.citizen = `tabCitizen`.name OR vc.household = `tabCitizen`.household)",
		"Household Classification": "COALESCE(NULLIF(vc.household, ''), c.household) = `tabHousehold Classification`.household",
		"Target Group Assignment": "(vc.citizen = `tabTarget Group Assignment`.citizen OR vc.household = `tabTarget Group Assignment`.household)",
		"Eligibility Result": "vc.eligibility_result = `tabEligibility Result`.name",
	}
	if doctype not in matches:
		return "1=0"
	return (
		"EXISTS (SELECT 1 FROM `tabVerification Case` vc LEFT JOIN `tabCitizen` c ON c.name = vc.citizen "
		f"WHERE vc.assigned_reviewer = {frappe.db.escape(user)} AND {matches[doctype]})"
	)


def assigned_condition(doctype, user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_admin(user) or roles.intersection({OFFICER, LEADER}):
		return ""
	if FINANCE in roles and doctype in {"Household", "Support Program", "Support Application"}:
		return ""
	if VERIFIER not in roles:
		return "1=0"
	if doctype == "Support Program":
		return ""
	# A reviewer reaches records only through the verification cases they claimed from the shared queue.
	return reviewer_case_scope(doctype, user)


def household_query(user=None):
	return assigned_condition("Household", user)


def citizen_query(user=None):
	return assigned_condition("Citizen", user)


def classification_query(user=None):
	return assigned_condition("Household Classification", user)


def application_query(user=None):
	return assigned_condition("Support Application", user)


def target_group_assignment_query(user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_admin(user) or roles.intersection({OFFICER, LEADER}):
		return ""
	if VERIFIER not in roles:
		return "1=0"
	return reviewer_case_scope("Target Group Assignment", user)


def eligibility_result_query(user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_admin(user) or roles.intersection({OFFICER, LEADER, FINANCE}):
		return ""
	if VERIFIER not in roles:
		return "1=0"
	return reviewer_case_scope("Eligibility Result", user)


def verification_history_query(user=None):
	"""A reviewer reads the history of the households and citizens whose cases they claimed."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_admin(user) or roles.intersection({OFFICER, LEADER}):
		return ""
	if VERIFIER not in roles:
		return "1=0"
	return (
		"EXISTS (SELECT 1 FROM `tabVerification Case` vc LEFT JOIN `tabCitizen` c ON c.name = vc.citizen "
		f"WHERE vc.assigned_reviewer = {frappe.db.escape(user)} AND ("
		"(`tabVerification History`.household IS NOT NULL AND `tabVerification History`.household != '' "
		"AND COALESCE(NULLIF(vc.household, ''), c.household) = `tabVerification History`.household) "
		"OR (`tabVerification History`.citizen IS NOT NULL AND `tabVerification History`.citizen != '' "
		"AND vc.citizen = `tabVerification History`.citizen)))"
	)


def verification_case_query(user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if is_admin(user) or roles.intersection({OFFICER, LEADER}):
		return ""
	if VERIFIER in roles:
		return f"`tabVerification Case`.assigned_reviewer={frappe.db.escape(user)}"
	return "1=0"


def document_permission(doc, user=None, ptype=None, **kwargs):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if (
		doc.doctype == "Household Classification"
		and ptype == "write"
		and not doc.is_new()
		and not is_admin(user)
	):
		return False  # Write is needed to fill a new form, never to edit saved history.
	if is_admin(user) or roles.intersection({OFFICER, LEADER}):
		return True  # The DocType matrix remains the upper permission bound.
	if doc.doctype == "Eligibility Result" and FINANCE in roles:
		return True
	if doc.doctype == "Verification Case":
		return VERIFIER in roles and doc.get("assigned_reviewer") == user
	if doc.doctype == "Verification History":
		if VERIFIER not in roles:
			return False
		scope = verification_history_query(user)
		return bool(frappe.db.sql(
			f"SELECT 1 FROM `tabVerification History` WHERE name=%s AND {scope} LIMIT 1", (doc.name,)
		))
	if FINANCE in roles and doc.doctype in {"Household", "Support Program", "Support Application"}:
		return True
	if VERIFIER in roles:
		scope = reviewer_case_scope(doc.doctype, user)
		if scope != "1=0" and frappe.db.sql(
			f"SELECT 1 FROM `tab{doc.doctype}` WHERE name=%s AND {scope} LIMIT 1", (doc.name,)
		):
			return True
		if doc.doctype == "Support Program":
			return True
	return False


def prevent_delete(doc, method=None):
	frappe.throw("Không xóa hồ sơ nghiệp vụ. Hãy sử dụng chức năng lưu trữ để giữ lịch sử.")


def boot_session(bootinfo):
	roles = set(frappe.get_roles())
	if not is_admin() and ROLES.intersection(roles):
		bootinfo.home_page = "an-sinh-xa-hoi"
	ward_sidebar = (bootinfo.get("module_sidebars") or {}).get("Social Welfare")
	if not ward_sidebar:
		ward_sidebar = (bootinfo.get("workspace_sidebar_item") or {}).get("social welfare")
	if not ward_sidebar:
		return
	ward_sidebar["label"] = "An sinh xã hội phường"
	if is_admin():
		return
	allowed_by_role = {
		OFFICER: {"an-sinh-xa-hoi", "Household", "Citizen", "Residential Group", "phan-nhom-doi-tuong", "Household Classification", "Support Program", "Eligibility Run", "ket-qua-ra-soat", "Eligibility Result", "Verification Case", "Verification History", "Approval Batch", "Policy", "Policy Version", "Policy Rule", "Target Group", "thiet-lap-chinh-sach", "Support Application"},
		VERIFIER: {"an-sinh-xa-hoi", "Household", "Citizen", "phan-nhom-doi-tuong", "Household Classification", "hang-doi-xac-minh", "Verification Case", "Verification History", "Support Application"},
		LEADER: {"an-sinh-xa-hoi", "Household", "Citizen", "Residential Group", "phan-nhom-doi-tuong", "Support Program", "Eligibility Run", "ket-qua-ra-soat", "Eligibility Result", "Verification Case", "Verification History", "Approval Batch", "Policy", "Policy Version", "Policy Rule", "Target Group", "thiet-lap-chinh-sach", "bao-cao-tai-chinh", "Support Application"},
		FINANCE: {"an-sinh-xa-hoi", "Disbursement", "bao-cao-tai-chinh", "Support Application"},
	}
	allowed = set().union(*(links for role, links in allowed_by_role.items() if role in roles))
	filtered, section = [], None
	for item in ward_sidebar["items"]:
		if item["type"] == "Section Break":
			section = item.copy()
			continue
		if item.get("link_to") not in allowed:
			continue
		if section is not None:
			if not filtered or filtered[-1] is not section:
				filtered.append(section)
			section = None
		filtered.append(item)
	ward_sidebar["items"] = filtered
