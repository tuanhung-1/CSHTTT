"""Install/migrate hooks for source-controlled application configuration."""

import json
from pathlib import Path

import frappe


def before_migrate():
	# New sites need these roles before DocType permissions and workflow sync.
	roles = json.loads(Path(frappe.get_app_path("social_welfare", "fixtures", "role.json")).read_text())
	for role in roles:
		if not frappe.db.exists("Role", role["role_name"]):
			frappe.get_doc(role).insert(ignore_permissions=True)


def configure_vietnamese():
	"""Apply the site's Vietnamese display language to existing welfare accounts."""
	from frappe.core.doctype.system_settings.system_settings import clear_system_settings_cache
	from frappe.translate import set_default_language
	from social_welfare.permissions import ROLES

	if not frappe.db.get_value("Language", "vi", "enabled"):
		frappe.db.set_value("Language", "vi", "enabled", 1, update_modified=False)

	if frappe.db.get_single_value("System Settings", "language") != "vi":
		frappe.db.set_single_value("System Settings", "language", "vi")
		clear_system_settings_cache()
		frappe.local.system_settings = None
	if frappe.db.get_default("language") != "vi":
		frappe.db.set_default("language", "vi")
	set_default_language("vi")

	users = set(frappe.get_all(
		"Has Role", filters={"parenttype": "User", "role": ["in", sorted(ROLES)]}, pluck="parent"
	))
	users.update(("Administrator", "Guest"))
	for user in sorted(users):
		if frappe.db.get_value("User", user, "language") != "vi":
			frappe.db.set_value("User", user, "language", "vi", update_modified=False)


def localize_guest_auth():
	"""Render login and reset pages in Vietnamese regardless of browser language."""
	if frappe.request.path.rstrip("/") in ("/login", "/update-password") and frappe.session.user == "Guest":
		frappe.local.lang = "vi"
		frappe.local.cookie_manager.set_cookie("preferred_language", "vi", deduplicate=True)


def after_migrate():
	# Reset only this app's DocPerm rows, so existing sites receive the new matrix.
	from frappe.permissions import reset_perms
	from social_welfare.rag import create_tables

	configure_vietnamese()
	create_tables()

	for doctype in (
		"Household",
		"Citizen",
		"Residential Group",
		"Support Program",
		"Support Application",
		"Household Classification",
		"Target Group",
		"Target Group Assignment",
		"Policy",
		"Policy Version",
		"Policy Rule",
		"Eligibility Run",
		"Eligibility Result",
		"Verification Case",
		"Verification History",
		"Approval Batch",
		"Disbursement",
	):
		reset_perms(doctype)
	frappe.clear_cache()


def after_install():
	# Frappe marks patches complete on first install rather than executing them.
	from social_welfare.patches.v0_1.migrate_legacy_classifications import execute
	from social_welfare.patches.v0_2.backfill_program_beneficiaries import execute as backfill_beneficiaries
	from social_welfare.patches.v0_3.setup_resident_catalogs import execute as setup_resident_catalogs

	execute()
	backfill_beneficiaries()
	setup_resident_catalogs()
	after_migrate()
