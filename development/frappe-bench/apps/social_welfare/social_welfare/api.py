from collections import Counter

import frappe
from frappe.utils import cint, getdate

from social_welfare import has_chat_permission
from social_welfare.permissions import FINANCE, LEADER, OFFICER, VERIFIER, is_admin
from social_welfare.social_welfare.doctype.household_classification.household_classification import (
	get_effective_classification,
)
from social_welfare.social_welfare.doctype.target_group_assignment.target_group_assignment import lock_group_subject
from social_welfare.verification import OPEN_STATUSES


@frappe.whitelist()
def household_history(household):
	frappe.get_doc("Household", household).check_permission("read")
	if not frappe.has_permission("Household Classification", "read"):
		frappe.throw("Bạn không có quyền xem lịch sử phân loại.", frappe.PermissionError)
	return {
		"current": get_effective_classification(household),
		"history": frappe.get_list(
			"Household Classification",
			filters={"household": household},
			fields=[
				"name",
				"classification",
				"period",
				"valid_from",
				"valid_to",
				"basis",
				"verification_case",
				"classification_standard",
				"is_legacy",
				"is_void",
				"void_reason",
			],
			order_by="valid_from desc, creation desc",
			limit=100,
		),
	}


@frappe.whitelist()
def household_members(household):
	"""Citizens of one household, head first, for the member list on the household form."""
	frappe.get_doc("Household", household).check_permission("read")
	if not frappe.has_permission("Citizen", "read"):
		frappe.throw("Bạn không có quyền xem công dân.", frappe.PermissionError)
	head = frappe.db.get_value("Household", household, "head_citizen")
	members = frappe.get_list(
		"Citizen", filters={"household": household},
		fields=["name", "full_name", "relationship", "date_of_birth", "is_archived"],
		order_by="full_name asc", limit_page_length=200,
	)
	for member in members:
		member.is_head = member.name == head or member.relationship == "Head"
	members.sort(key=lambda member: not member.is_head)
	return members


@frappe.whitelist()
def target_group_history(beneficiary_type, name):
	if beneficiary_type not in ("Household", "Citizen"):
		frappe.throw("Loại đối tượng không hợp lệ.")
	frappe.get_doc(beneficiary_type, name).check_permission("read")
	if not frappe.has_permission("Target Group Assignment", "read"):
		frappe.throw("Bạn không có quyền xem nhóm đối tượng.", frappe.PermissionError)
	field = "household" if beneficiary_type == "Household" else "citizen"
	rows = frappe.get_list("Target Group Assignment", filters={field: name}, fields=["name", "target_group", "verification_case", "valid_from", "valid_to", "status", "void_reason"], order_by="valid_from desc", limit=100)
	if rows:
		groups = frappe.get_list("Target Group", filters={"name": ["in", sorted({row.target_group for row in rows})]}, fields=["name", "group_name"], limit=100)
		labels = {group.name: group.group_name for group in groups}
		for row in rows:
			row.target_group_name = labels.get(row.target_group)
	annotate_assignments(rows)
	return rows


def annotate_assignments(rows):
	today = getdate()
	for row in rows:
		row.source_label = "Đã xác minh" if row.verification_case else "Dữ liệu cũ"
		if row.status == "VOID":
			row.validity_label = "Đã hủy"
		elif not row.valid_from or not row.valid_to:
			row.validity_label = "Chưa rõ hiệu lực"
		elif today < getdate(row.valid_from):
			row.validity_label = "Chưa đến hiệu lực"
		elif today > getdate(row.valid_to):
			row.validity_label = "Hết hiệu lực"
		else:
			row.validity_label = "Đang hiệu lực"


@frappe.whitelist()
def target_group_assignments(start=0, assignment_code=None):
	if not frappe.has_permission("Target Group Assignment", "read"):
		frappe.throw("Bạn không có quyền xem phân nhóm đối tượng.", frappe.PermissionError)
	filters = {"name": assignment_code.strip()} if assignment_code and assignment_code.strip() else {}
	page_length = 25
	rows = frappe.get_list(
		"Target Group Assignment", filters=filters,
		fields=["name", "citizen", "household", "target_group", "verification_case", "valid_from", "valid_to", "status"],
		order_by="creation desc, name desc", start=max(0, cint(start)), page_length=page_length + 1,
	)
	visible = rows[:page_length]
	labels = {}
	for doctype, field, label in (
		("Target Group", "target_group", "group_name"),
		("Citizen", "citizen", "full_name"),
		("Household", "household", "head_name"),
	):
		names = sorted({row[field] for row in visible if row[field]})
		labels[field] = {
			item.name: item[label]
			for item in frappe.get_all(doctype, filters={"name": ["in", names]}, fields=["name", label])
		} if names else {}
	for row in visible:
		row.group_name = labels["target_group"].get(row.target_group) or row.target_group
		row.subject_type = "Công dân" if row.citizen else "Hộ gia đình"
		row.subject = (
			labels["citizen"].get(row.citizen) or row.citizen if row.citizen
			else " · ".join(filter(None, [row.household, labels["household"].get(row.household)]))
		)
	annotate_assignments(visible)
	return {"rows": visible, "has_more": len(rows) > page_length, "page_length": page_length}


@frappe.whitelist()
def verification_history(verification_case):
	"""Every logged event for the household or citizen of one case, newest first."""
	require_read("Verification History", "Bạn không có quyền xem lịch sử xác minh.")
	frappe.get_doc("Verification Case", verification_case).check_permission("read")
	case = frappe.db.get_value("Verification Case", verification_case, ["household", "citizen", "beneficiary_type"], as_dict=True)
	field = "citizen" if case.citizen else "household"
	return frappe.get_list(
		"Verification History", filters={field: case[field]},
		fields=["name", "verification_case", "event_type", "event_label", "event_at", "event_by", "status_after",
			"question_type", "target_group", "conclusion", "verified_value", "proposed_from", "proposed_to",
			"evidence_file", "request_note", "finding", "basis"],
		order_by="event_at desc, name desc", limit_page_length=200,
	)


@frappe.whitelist(methods=["POST"])
def void_target_group_assignment(name, reason):
	if not is_admin() and LEADER not in frappe.get_roles():
		frappe.throw("Chỉ lãnh đạo được hủy hiệu lực nhóm đối tượng.", frappe.PermissionError)
	if not (reason or "").strip():
		frappe.throw("Cần nhập lý do hủy hiệu lực.")
	doc = frappe.get_doc("Target Group Assignment", name)
	doc.check_permission("read")
	lock_group_subject("Citizen" if doc.citizen else "Household", doc.citizen or doc.household)
	doc = frappe.get_doc("Target Group Assignment", name, for_update=True)
	if doc.status != "ACTIVE":
		frappe.throw("Bản gán nhóm không còn hiệu lực.")
	doc.status, doc.void_reason = "VOID", reason.strip()
	previous = frappe.flags.social_welfare_void_target_group_assignment
	frappe.flags.social_welfare_void_target_group_assignment = doc.name
	try:
		doc.save(ignore_permissions=True)
	finally:
		frappe.flags.social_welfare_void_target_group_assignment = previous
	return doc.name


@frappe.whitelist(methods=["POST"])
def void_classification(name, reason):
	if not is_admin() and LEADER not in frappe.get_roles():
		frappe.throw("Chỉ lãnh đạo được hủy hiệu lực phân loại.", frappe.PermissionError)
	if not reason or not reason.strip():
		frappe.throw("Cần nhập lý do hủy hiệu lực.")
	from frappe.utils import now_datetime

	doc = frappe.get_doc("Household Classification", name)
	doc.check_permission("read")
	if doc.is_void:
		frappe.throw("Bản phân loại đã bị hủy hiệu lực.")
	doc.is_void, doc.void_reason = 1, reason.strip()
	doc.voided_by, doc.voided_at = frappe.session.user, now_datetime()
	previous_flag = frappe.flags.social_welfare_void_classification
	frappe.flags.social_welfare_void_classification = doc.name
	try:
		doc.save(ignore_permissions=True)
	finally:
		frappe.flags.social_welfare_void_classification = previous_flag
	return doc.name


def require_read(doctype, message):
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(message, frappe.PermissionError)


@frappe.whitelist()
def policy_catalog():
	"""Policies with their version counts, for the accordion on the policy setup page."""
	require_read("Policy", "Bạn không có quyền xem chính sách.")
	policies = frappe.get_list(
		"Policy", fields=["name", "policy_code", "policy_name", "policy_type", "is_active", "description"],
		order_by="is_active desc, policy_name asc", limit_page_length=200,
	)
	counts = Counter()
	if policies and frappe.has_permission("Policy Version", "read"):
		counts = Counter(frappe.get_list(
			"Policy Version", filters={"policy": ["in", [policy.name for policy in policies]]},
			pluck="policy", limit_page_length=0,
		))
	for policy in policies:
		policy.version_count = counts.get(policy.name, 0)
	return policies


@frappe.whitelist()
def policy_versions(policy):
	"""Versions of one policy, newest first, with how many rules each holds."""
	require_read("Policy Version", "Bạn không có quyền xem phiên bản chính sách.")
	frappe.get_doc("Policy", policy).check_permission("read")
	versions = frappe.get_list(
		"Policy Version", filters={"policy": policy},
		fields=["name", "version_number", "effective_from", "effective_to", "status", "legal_reference", "approved_by", "approved_on"],
		order_by="effective_from desc, creation desc", limit_page_length=100,
	)
	counts = Counter()
	if versions and frappe.has_permission("Policy Rule", "read"):
		counts = Counter(frappe.get_list(
			"Policy Rule", filters={"policy_version": ["in", [version.name for version in versions]]},
			pluck="policy_version", limit_page_length=0,
		))
	for version in versions:
		version.rule_count = counts.get(version.name, 0)
	return versions


@frappe.whitelist()
def policy_rules(policy_version):
	"""Rules of one policy version in checking order, with target group codes turned into names."""
	require_read("Policy Rule", "Bạn không có quyền xem quy tắc xét duyệt.")
	frappe.get_doc("Policy Version", policy_version).check_permission("read")
	rules = frappe.get_list(
		"Policy Rule", filters={"policy_version": policy_version},
		fields=[
			"name", "rule_code", "rule_name", "beneficiary_type", "age_operator", "age_from", "age_to",
			"household_classification", "missing_behavior", "priority", "is_required", "message",
		],
		order_by="priority asc, name asc", limit_page_length=200,
	)
	names = [rule.name for rule in rules]
	groups, areas = {}, {}
	if names:
		for row in frappe.get_all("Policy Rule Target Group", filters={"parent": ["in", names], "parenttype": "Policy Rule"}, fields=["parent", "target_group"], order_by="idx asc"):
			groups.setdefault(row.parent, []).append(row.target_group)
		for row in frappe.get_all("Policy Rule Residential Group", filters={"parent": ["in", names], "parenttype": "Policy Rule"}, fields=["parent", "residential_group"], order_by="idx asc"):
			areas.setdefault(row.parent, []).append(row.residential_group)
	group_names = {
		group.name: group.group_name
		for group in frappe.get_all("Target Group", filters={"name": ["in", sorted({code for codes in groups.values() for code in codes})]}, fields=["name", "group_name"])
	} if groups else {}
	area_names = {
		area.name: area.group_name
		for area in frappe.get_all("Residential Group", filters={"name": ["in", sorted({code for codes in areas.values() for code in codes})]}, fields=["name", "group_name"])
	} if areas else {}
	for rule in rules:
		rule.target_group_labels = [group_names.get(code, code) for code in groups.get(rule.name, [])]
		rule.residential_group_labels = [area_names.get(code, code) for code in areas.get(rule.name, [])]
	return rules


@frappe.whitelist()
def dashboard():
	if not has_chat_permission():
		frappe.throw("Bạn không có quyền truy cập ứng dụng an sinh.", frappe.PermissionError)
	roles = set(frappe.get_roles())
	cards = []
	definitions = [
		("Household", "Hộ gia đình", {"is_archived": 0}, "household"),
		("Citizen", "Công dân", {"is_archived": 0}, "citizen"),
		("Household Classification", "Lịch sử phân loại", {}, "classification"),
		("Support Program", "Chương trình hỗ trợ", {"is_archived": 0}, "program"),
		("Support Application", "Hồ sơ hỗ trợ", {}, "application"),
	]
	for doctype, label, filters, key in definitions:
		if frappe.has_permission(doctype, "read"):
			count = frappe.get_list(doctype, filters=filters, fields=[{"COUNT": "name", "as": "total"}])[
				0
			].total
			cards.append({"doctype": doctype, "label": label, "count": count, "key": key})
	tasks = []
	for role, states, title in [
		(OFFICER, ["Draft", "Returned"], "Hồ sơ cần hoàn thiện"),
		(VERIFIER, ["Submitted", "Reviewing"], "Hồ sơ đang chờ xác minh"),
		(LEADER, ["Pending Approval"], "Hồ sơ chờ phê duyệt"),
		(FINANCE, ["Approved"], "Hồ sơ chờ xác nhận chi trả"),
	]:
		if role in roles or is_admin():
			tasks.append(
				{
					"title": title,
					"states": states,
					"items": frappe.get_list(
						"Support Application",
						filters={"workflow_state": ["in", states]},
						fields=["name", "household", "program", "workflow_state"],
						order_by="modified desc",
						limit=8,
					),
				}
			)
	role_pages = [
		(OFFICER, "Công việc cán bộ an sinh", [
			("Hộ gia đình", "Household", {"is_archived": 0}),
			("Công dân", "Citizen", {"is_archived": 0}),
			("Chương trình", "Support Program", {"is_archived": 0}),
			("Đợt cần hoàn thiện", "Approval Batch", {"status": ["in", ["DRAFT", "RETURNED"]]}),
			("Hồ sơ chờ xác minh", "Verification Case", {"status": ["in", OPEN_STATUSES]}),
		], [
			("Đợt trình cần hoàn thiện", "Approval Batch", {"status": ["in", ["DRAFT", "RETURNED"]]}),
		], [
			("Tiếp nhận hộ gia đình", "Household", "new", {}),
			("Thêm công dân", "Citizen", "new", {}),
			("Rà soát chương trình", "Support Program", "list", {}),
			("Xem các lần rà soát", "Eligibility Run", "list", {}),
			("Theo dõi hồ sơ xác minh", "Verification Case", "list", {}),
		]),
		(VERIFIER, "Hồ sơ xác minh của tôi", [
			("Hộ thuộc hồ sơ đã nhận", "Household", {"is_archived": 0}),
			("Hồ sơ cần kết luận", "Verification Case", {"status": "IN_REVIEW", "assigned_reviewer": frappe.session.user}),
			("Hồ sơ đơn lẻ cần xác minh", "Support Application", {"workflow_state": ["in", ["Submitted", "Reviewing"]]}),
		], [
			("Hồ sơ đã nhận", "Verification Case", {"status": "IN_REVIEW", "assigned_reviewer": frappe.session.user}),
			("Hồ sơ đơn lẻ đang chờ xác minh", "Support Application", {"workflow_state": ["in", ["Submitted", "Reviewing"]]}),
		], [
			("Mở hàng đợi xác minh", "hang-doi-xac-minh", "page", {}),
			("Xem hồ sơ đã nhận", "Verification Case", "list", {"status": "IN_REVIEW", "assigned_reviewer": frappe.session.user}),
			("Xem hộ thuộc hồ sơ đã nhận", "Household", "list", {}),
			("Xem hồ sơ cần xác minh", "Support Application", "list", {"workflow_state": ["in", ["Submitted", "Reviewing"]]}),
		]),
		(LEADER, "Công việc chờ lãnh đạo quyết định", [
			("Đợt chờ phê duyệt", "Approval Batch", {"status": "SUBMITTED"}),
			("Chính sách đang soạn", "Policy Version", {"status": "DRAFT"}),
			("Hồ sơ xác minh đang chờ", "Verification Case", {"status": ["in", OPEN_STATUSES]}),
		], [
			("Đợt trình chờ quyết định", "Approval Batch", {"status": "SUBMITTED"}),
			("Hồ sơ đơn lẻ chờ duyệt", "Support Application", {"workflow_state": "Pending Approval"}),
		], [
			("Xem đợt chờ duyệt", "Approval Batch", "list", {"status": "SUBMITTED"}),
			("Xem phiên bản chính sách", "Policy Version", "list", {}),
			("Báo cáo tài chính", "bao-cao-tai-chinh", "page", {}),
		]),
		(FINANCE, "Công việc chi trả", [
			("Khoản đang chờ chi", "Disbursement", {"status": "PENDING"}),
			("Khoản đã xác nhận chi", "Disbursement", {"status": "PAID"}),
		], [
			("Khoản chờ xác nhận chi", "Disbursement", {"status": "PENDING"}),
			("Hồ sơ đơn lẻ chờ chi", "Support Application", {"workflow_state": "Approved"}),
		], [
			("Xem khoản chờ chi", "Disbursement", "list", {"status": "PENDING"}),
			("Báo cáo tài chính", "bao-cao-tai-chinh", "page", {}),
		]),
	]
	selected_pages = [page for page in role_pages if page[0] in roles]
	if is_admin():
		selected_pages = role_pages
	home_title = selected_pages[0][1] if len(selected_pages) == 1 else "Công việc an sinh xã hội"
	overview, queues, quick_actions = [], [], []
	seen_cards, seen_queues, seen_actions = set(), set(), set()
	if is_admin() or VERIFIER in roles:
		# The shared queue is the reviewer's starting point; a reviewer cannot list unclaimed cases, so count them here.
		waiting = {"status": "AWAITING_REVIEW", "assigned_reviewer": ["is", "not set"]}
		if not is_admin():
			waiting["requested_by"] = ["!=", frappe.session.user]
		overview.append({
			"label": "Hồ sơ chờ nhận", "count": frappe.db.count("Verification Case", waiting),
			"doctype": "Verification Case", "filters": {}, "page": "hang-doi-xac-minh",
		})
	for _role, _title, card_defs, queue_defs, action_defs in selected_pages:
		for label, doctype, filters in card_defs:
			key = (doctype, label)
			if key in seen_cards or not frappe.has_permission(doctype, "read"):
				continue
			seen_cards.add(key)
			count = frappe.get_list(doctype, filters=filters, fields=[{"COUNT": "name", "as": "total"}])[0].total
			overview.append({"label": label, "count": count, "doctype": doctype, "filters": filters})
		for title, doctype, filters in queue_defs:
			key = (doctype, title)
			if key in seen_queues or not frappe.has_permission(doctype, "read"):
				continue
			seen_queues.add(key)
			if doctype == "Approval Batch":
				fields = ["name", "support_program", "status", "total_beneficiaries"]
			elif doctype == "Disbursement":
				fields = ["name", "household", "citizen", "status", "amount"]
			elif doctype == "Verification Case":
				fields = ["name", "household", "citizen", "status", "question_type"]
			else:
				fields = ["name", "household", "program", "workflow_state"]
			items = frappe.get_list(doctype, filters=filters, fields=fields, order_by="modified desc", limit=6)
			queues.append({"title": title, "doctype": doctype, "filters": filters, "items": [
				{"name": item.name, "status": item.get("status") or item.get("workflow_state"),
				 "subtitle": item.get("support_program") or item.get("citizen") or item.get("household") or item.get("program") or ""}
				for item in items
			]})
		for label, target, action_type, filters in action_defs:
			key = (target, action_type, label)
			if key in seen_actions:
				continue
			if action_type == "new" and not frappe.has_permission(target, "create"):
				continue
			if action_type == "list" and not frappe.has_permission(target, "read"):
				continue
			seen_actions.add(key)
			quick_actions.append({"label": label, "target": target, "type": action_type, "filters": filters})
	return {
		"cards": cards,
		"tasks": tasks,
		"roles": list(roles),
		"can_create": is_admin() or OFFICER in roles,
		"home_title": home_title,
		"overview": overview,
		"queues": queues,
		"quick_actions": quick_actions,
	}
