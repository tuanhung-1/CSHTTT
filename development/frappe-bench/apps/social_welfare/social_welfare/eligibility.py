"""Deterministic, explainable screening of household and citizen beneficiaries."""

import json
from collections import defaultdict
from contextlib import contextmanager

import frappe
from frappe.utils import cint, getdate, now_datetime, nowdate

from social_welfare.permissions import OFFICER, is_admin
from social_welfare.verification import OPEN_STATUSES, negative_target_group_verified
from social_welfare.social_welfare.doctype.household_classification.household_classification import (
	get_effective_classification,
)
from social_welfare.social_welfare.doctype.policy_rule.policy_rule import HOUSEHOLD_CLASSIFICATION_OPTIONS


@contextmanager
def bulk_action(value):
	previous = frappe.flags.social_welfare_bulk_action
	frappe.flags.social_welfare_bulk_action = value
	try:
		yield
	finally:
		frappe.flags.social_welfare_bulk_action = previous


def require_officer():
	if not is_admin() and OFFICER not in frappe.get_roles():
		frappe.throw("Chỉ cán bộ an sinh được rà soát và lập đợt trình.", frappe.PermissionError)


def active_groups(beneficiary_type, name, cutoff):
	field = "citizen" if beneficiary_type == "Citizen" else "household"
	assignments = frappe.get_all(
		"Target Group Assignment",
		filters={field: name, "status": "ACTIVE", "valid_from": ["<=", cutoff], "valid_to": [">=", cutoff]},
		pluck="target_group",
	)
	return sorted(set(assignments))


def age_at(date_of_birth, cutoff):
	"""Full years of age on the cutoff date; None when the birth date is missing or after the cutoff."""
	if not date_of_birth:
		return None
	born, day = getdate(date_of_birth), getdate(cutoff)
	if born > day:
		return None
	return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def evaluate_age(age, operator, age_from, age_to, missing_behavior="NEED_VERIFICATION"):
	if age is None:
		return "UNKNOWN" if missing_behavior == "NEED_VERIFICATION" else "FAIL"
	if operator == "GTE":
		passed = age >= age_from
	elif operator == "LTE":
		passed = age <= age_from
	elif operator == "EQ":
		passed = age == age_from
	elif operator == "BETWEEN":
		passed = age_from <= age <= age_to
	else:
		frappe.throw("Cách so sánh tuổi không hỗ trợ: " + str(operator))
	return "PASS" if passed else "FAIL"


def load_rules(policy_version):
	"""Rules of one version with their group lists expanded, ready to evaluate and to snapshot."""
	rules = frappe.get_all(
		"Policy Rule", filters={"policy_version": policy_version},
		fields=[
			"name", "rule_code", "rule_name", "beneficiary_type", "age_operator", "age_from", "age_to",
			"household_classification", "missing_behavior", "priority", "is_required", "message",
		],
		order_by="priority asc, name asc",
	)
	for rule in rules:
		rule["target_groups"] = frappe.get_all("Policy Rule Target Group", filters={"parent": rule.name, "parenttype": "Policy Rule"}, pluck="target_group", order_by="idx asc")
		rule["residential_groups"] = frappe.get_all("Policy Rule Residential Group", filters={"parent": rule.name, "parenttype": "Policy Rule"}, pluck="residential_group", order_by="idx asc")
		# Households may only hold the area name as text, so names are matched as well as codes.
		rule["residential_names"] = [frappe.db.get_value("Residential Group", code, "group_name") or code for code in rule["residential_groups"]]
	return rules


def residential_actual(snapshot):
	"""Values that can identify the household's area: group code and group name."""
	return [value for value in (snapshot["residential_group_ref"], snapshot["residential_group"]) if value]


def candidate_snapshot(beneficiary_type, name, cutoff):
	if beneficiary_type == "Citizen":
		citizen = frappe.db.get_value("Citizen", name, ["full_name", "household", "date_of_birth"], as_dict=True)
		household_name = citizen.household
		label = citizen.full_name
		age = age_at(citizen.date_of_birth, cutoff)
	else:
		household_name = name
		label = frappe.db.get_value("Household", name, "head_name")
		age = None  # A household has no age, so age conditions are skipped for it.
	household = frappe.db.get_value("Household", household_name, ["residential_group", "residential_group_ref", "address"], as_dict=True)
	classification = get_effective_classification(household_name, cutoff)
	return {
		"name": name,
		"label": label,
		"household": household_name,
		"age": age,
		"classification": classification.classification if classification else None,
		"classification_record": classification.name if classification else None,
		"target_groups": active_groups(beneficiary_type, name, cutoff),
		"residential_group": household.residential_group if household else None,
		"residential_group_ref": household.residential_group_ref if household else None,
		"address": household.address if household else None,
	}


def evaluate(actual, operator, expected, missing_behavior="NEED_VERIFICATION"):
	if actual is None or actual == "" or actual == []:
		if operator == "NOT_EXISTS":
			return "PASS"
		return "UNKNOWN" if missing_behavior == "NEED_VERIFICATION" else "FAIL"
	values = actual if isinstance(actual, list) else [actual]
	expected_values = [part.strip() for part in (expected or "").split(",") if part.strip()]
	if operator == "EXISTS":
		passed = bool(values)
	elif operator == "NOT_EXISTS":
		passed = not bool(values)
	elif operator == "EQ":
		passed = expected in values
	elif operator == "IN":
		passed = bool(set(str(value) for value in values) & set(expected_values))
	else:
		frappe.throw("Phép kiểm tra chính sách không hỗ trợ: " + str(operator))
	return "PASS" if passed else "FAIL"


def evaluate_target_groups(beneficiary_type, name, actual, expected, cutoff, *,
		required=True, missing_behavior="NEED_VERIFICATION"):
	if set(actual).intersection(expected):
		return "PASS", None
	if (required or not actual) and all(
		negative_target_group_verified(beneficiary_type, name, group, cutoff) for group in expected
	):
		return "FAIL", "Đã xác minh không thuộc nhóm đối tượng yêu cầu tại ngày chốt."
	if required:
		return "UNKNOWN", "Chưa đủ căn cứ xác định có thuộc nhóm yêu cầu tại ngày chốt."
	return evaluate(actual, "IN", ",".join(expected), missing_behavior), None


def evaluate_candidate(program, rules, beneficiary_type, name, cutoff):
	snapshot = candidate_snapshot(beneficiary_type, name, cutoff)
	details = []
	if beneficiary_type == "Citizen":
		required_group = program.target_group_ref
		if required_group:
			actual = snapshot["target_groups"]
			outcome, reason = evaluate_target_groups(beneficiary_type, name, actual, (required_group,), cutoff)
			details.append({
				"rule_code": "PROGRAM_TARGET", "rule_name": "Nhóm đối tượng chương trình",
				"actual_value": ", ".join(actual), "expected_value": required_group,
				"evaluation": outcome, "reason": reason or "Có nhóm còn hiệu lực",
			})
	elif program.target_group in ("poor", "near_poor"):
		expected = "Poor Household" if program.target_group == "poor" else "Near-poor Household"
		result = evaluate(snapshot["classification"], "EQ", expected)
		details.append({"rule_code": "PROGRAM_TARGET", "rule_name": "Phân loại hộ của chương trình", "actual_value": snapshot["classification"] or "", "expected_value": expected, "evaluation": result, "reason": "Phân loại tại ngày chốt" if result == "PASS" else "Phân loại thiếu hoặc không phù hợp"})
	rule_start = len(details)
	required_flags = []
	for rule in rules:
		if rule.beneficiary_type != beneficiary_type:
			continue  # Rule written for the other kind of beneficiary (policy type Both).
		checks = []
		if rule.target_groups:
			actual = snapshot["target_groups"]
			outcome, reason = evaluate_target_groups(
				beneficiary_type, name, actual, rule.target_groups, cutoff,
				required=bool(rule.is_required), missing_behavior=rule.missing_behavior,
			)
			checks.append(("NHOM", "Thuộc nhóm đối tượng", ", ".join(actual), ", ".join(rule.target_groups), outcome, reason))
		if rule.age_operator and beneficiary_type == "Citizen":
			age = snapshot["age"]
			outcome = evaluate_age(age, rule.age_operator, rule.age_from, rule.age_to, rule.missing_behavior)
			expected = {"GTE": f">= {rule.age_from}", "LTE": f"<= {rule.age_from}", "EQ": f"= {rule.age_from}", "BETWEEN": f"{rule.age_from} - {rule.age_to}"}[rule.age_operator]
			checks.append(("TUOI", "Độ tuổi", "" if age is None else str(age), expected, outcome, None))
		if rule.household_classification:
			actual = snapshot["classification"]
			accepted = HOUSEHOLD_CLASSIFICATION_OPTIONS[rule.household_classification]
			outcome = evaluate(actual, "IN", ", ".join(accepted), rule.missing_behavior)
			reason = "Chưa có kỳ phân loại hộ còn hiệu lực tại ngày chốt." if not actual else None
			checks.append(("PHAN_LOAI_HO", "Phân loại hộ gia đình", actual or "", rule.household_classification, outcome, reason))
		if rule.residential_groups:
			actual = residential_actual(snapshot)
			outcome = evaluate(actual, "IN", ",".join([*rule.residential_groups, *rule.residential_names]), rule.missing_behavior)
			checks.append(("NOI_O", "Nơi lưu trú", snapshot["residential_group"] or "", ", ".join(rule.residential_names), outcome, None))
		for suffix, title, actual_text, expected_text, outcome, reason in checks:
			note = reason or rule.message or {"PASS": "Đạt", "FAIL": "Không đạt", "UNKNOWN": "Cần xác minh dữ liệu"}[outcome]
			if not rule.is_required:
				note += " (tham khảo, không chặn kết quả)"
			details.append({"rule_code": f"{rule.rule_code}:{suffix}", "rule_name": f"{rule.rule_name} - {title}", "actual_value": actual_text, "expected_value": expected_text, "evaluation": outcome, "reason": note})
			required_flags.append(bool(rule.is_required))
	blocking = [detail for detail in details if detail["rule_code"] == "PROGRAM_TARGET"] + [
		detail for detail, required in zip(details[rule_start:], required_flags) if required
	]
	if any(detail["evaluation"] == "FAIL" for detail in blocking):
		status = "NOT_ELIGIBLE"
	elif any(detail["evaluation"] == "UNKNOWN" for detail in blocking):
		status = "NEED_VERIFICATION"
	else:
		status = "ELIGIBLE"
	return status, details, snapshot


def iter_candidates(beneficiary_type, *, respect_permissions=False):
	get_records = frappe.get_list if respect_permissions else frappe.get_all
	start = 0
	while True:
		rows = get_records(beneficiary_type, filters={"is_archived": 0}, pluck="name", order_by="name asc", offset=start, limit=200)
		if not rows:
			break
		yield from rows
		start += len(rows)


def screening_context(program_name):
	require_officer()
	program = frappe.get_doc("Support Program", program_name)
	program.check_permission("read")
	if not program.active or program.is_archived:
		frappe.throw("Chương trình chưa hoạt động hoặc đã lưu trữ.")
	if not program.policy_version:
		frappe.throw("Cần chọn phiên bản chính sách trước khi rà soát hàng loạt.")
	cutoff = getdate(program.cutoff_date or nowdate())
	if getdate(program.start_date) > cutoff or getdate(program.end_date) < cutoff:
		frappe.throw("Ngày chốt phải nằm trong khoảng triển khai của chương trình.")
	version = frappe.get_doc("Policy Version", program.policy_version)
	if version.status != "ACTIVE" or not version.approved_by or not version.approved_on:
		frappe.throw("Chỉ dùng phiên bản chính sách đã được phê duyệt và đang có hiệu lực.")
	if getdate(version.effective_from) > cutoff or (version.effective_to and getdate(version.effective_to) < cutoff):
		frappe.throw("Phiên bản chính sách không có hiệu lực tại ngày chốt.")
	rules = load_rules(version.name)
	if not any(rule.beneficiary_type == program.beneficiary_type for rule in rules):
		frappe.throw("Phiên bản chưa có quy tắc xét hưởng cho đối tượng của chương trình.")
	return program, cutoff, version, rules


def required_evidence(program, rules):
	required = [
		rule for rule in rules if rule.beneficiary_type == program.beneficiary_type and rule.is_required
	]
	groups = [tuple(sorted(rule.target_groups)) for rule in required if rule.target_groups]
	if program.beneficiary_type == "Citizen" and program.target_group_ref:
		groups.insert(0, (program.target_group_ref,))
	return {
		"groups": tuple(dict.fromkeys(groups)),
		"age": program.beneficiary_type == "Citizen" and any(rule.age_operator for rule in required),
		"classification": (
			program.beneficiary_type == "Household" and program.target_group in ("poor", "near_poor")
		) or any(rule.household_classification for rule in required),
		"residency": any(rule.residential_groups for rule in required),
	}


def open_cases_for_cutoff(evidence, cutoff, group_codes):
	question_types = []
	if group_codes:
		question_types.append("TARGET_GROUP")
	if evidence["classification"]:
		question_types.append("CLASSIFICATION")
	if evidence["residency"]:
		question_types.append("RESIDENCY")
	if not question_types:
		return {}

	cases = frappe.get_list(
		"Verification Case",
		filters={"status": ["in", OPEN_STATUSES], "question_type": ["in", question_types]},
		fields=[
			"name", "household", "citizen", "question_type", "target_group", "status",
			"fact_date", "proposed_from", "proposed_to", "classification_snapshot",
		],
		order_by="requested_at asc, name asc", limit_page_length=0,
	)
	citizens = {case.citizen for case in cases if case.citizen and case.question_type != "TARGET_GROUP"}
	households = dict(frappe.get_list(
		"Citizen", filters={"name": ["in", sorted(citizens)]}, fields=["name", "household"],
		as_list=True, limit_page_length=0,
	)) if citizens else {}

	by_subject = defaultdict(list)
	for case in cases:
		if case.question_type == "TARGET_GROUP":
			if case.target_group not in group_codes:
				continue
			if case.proposed_from and case.proposed_to:
				if not getdate(case.proposed_from) <= cutoff <= getdate(case.proposed_to):
					continue
			elif getdate(case.fact_date) != cutoff:
				continue
			subject = case.citizen or case.household
		else:
			if getdate(case.fact_date) > cutoff:
				continue
			subject = case.household or households.get(case.citizen)
			if case.question_type == "CLASSIFICATION" and case.classification_snapshot:
				try:
					snapshot = frappe.parse_json(case.classification_snapshot)
				except ValueError:
					snapshot = None
				if isinstance(snapshot, dict):
					subject = snapshot.get("household") or subject
		if subject:
			group = case.target_group if case.question_type == "TARGET_GROUP" else None
			by_subject[(case.question_type, subject, group)].append(case)
	return by_subject


@frappe.whitelist()
def screening_preflight(program_name):
	program, cutoff, _, rules = screening_context(program_name)
	evidence = required_evidence(program, rules)
	group_codes = {group for groups in evidence["groups"] for group in groups}
	group_labels = dict(frappe.get_list(
		"Target Group", filters={"name": ["in", sorted(group_codes)]}, fields=["name", "group_name"],
		as_list=True, limit_page_length=0,
	)) if group_codes else {}
	open_cases = open_cases_for_cutoff(evidence, cutoff, group_codes)
	beneficiary_type = program.beneficiary_type
	warnings = []
	for name in iter_candidates(beneficiary_type, respect_permissions=True):
		snapshot = candidate_snapshot(beneficiary_type, name, cutoff)
		household = snapshot["household"]
		active = set(snapshot["target_groups"])
		pending, missing = {}, []

		def add_cases(cases, label):
			for case in cases:
				pending[case.name] = {
					"name": case.name, "status": case.status, "fact_date": case.fact_date,
					"condition": label,
				}

		for groups in evidence["groups"]:
			if active.intersection(groups):
				continue
			cases = [
				case for group in groups for case in open_cases.get(("TARGET_GROUP", name, group), [])
				if (case.citizen if beneficiary_type == "Citizen" else case.household) == name
			]
			for case in cases:
				add_cases([case], group_labels.get(case.target_group, case.target_group))
			if not cases:
				outcome, _ = evaluate_target_groups(beneficiary_type, name, active, groups, cutoff)
				if outcome == "UNKNOWN":
					missing.append("Nhóm đối tượng · " + " hoặc ".join(group_labels.get(group, group) for group in groups))

		if evidence["age"] and snapshot["age"] is None:
			missing.append("Ngày sinh để đối chiếu độ tuổi")

		for required, question_type, label, has_data in (
			(evidence["classification"], "CLASSIFICATION", "Kỳ phân loại hộ còn hiệu lực", snapshot["classification"]),
			(evidence["residency"], "RESIDENCY", "Tổ dân phố", residential_actual(snapshot)),
		):
			if not required:
				continue
			cases = open_cases.get((question_type, household, None), [])
			if cases:
				add_cases(cases, label)
			elif not has_data:
				missing.append(label)

		if pending or missing:
			warnings.append({
				"name": name, "label": snapshot["label"], "household": household,
				"pending": list(pending.values()), "missing": list(dict.fromkeys(missing)),
			})

	return {"beneficiary_type": beneficiary_type, "cutoff_date": cutoff, "warnings": warnings}


@frappe.whitelist(methods=["POST"])
def screen_program(program_name):
	program, cutoff, version, rules = screening_context(program_name)
	frappe.db.sql("SELECT name FROM `tabSupport Program` WHERE name=%s FOR UPDATE", program.name)
	run = frappe.get_doc({"doctype": "Eligibility Run", "support_program": program.name, "policy_version": version.name, "cutoff_date": cutoff, "status": "QUEUED", "started_by": frappe.session.user, "started_at": now_datetime(), "rule_snapshot": json.dumps([dict(rule) for rule in rules], default=str, ensure_ascii=False)})
	with bulk_action("create"):
		run.insert(ignore_permissions=True)
	run.status = "RUNNING"
	with bulk_action(run.name):
		run.save(ignore_permissions=True)
	frappe.db.set_value("Support Program", program.name, "screening_status", "RUNNING")
	counts = {"ELIGIBLE": 0, "NOT_ELIGIBLE": 0, "NEED_VERIFICATION": 0}
	for name in iter_candidates(program.beneficiary_type):
		status, details, snapshot = evaluate_candidate(program, rules, program.beneficiary_type, name, cutoff)
		result = frappe.get_doc({"doctype": "Eligibility Result", "eligibility_run": run.name, "beneficiary_type": program.beneficiary_type, "household": name if program.beneficiary_type == "Household" else None, "citizen": name if program.beneficiary_type == "Citizen" else None, "result_status": status, "reason_summary": "; ".join(detail["rule_name"] + ": " + detail["evaluation"] for detail in details if detail["evaluation"] != "PASS") or "Đạt các điều kiện bắt buộc", "evaluated_at": now_datetime(), "input_snapshot": json.dumps(snapshot, default=str, ensure_ascii=False), "rule_details": details})
		with bulk_action("create"):
			result.insert(ignore_permissions=True)
		counts[status] += 1
	run.status = "COMPLETED"
	run.total_count = sum(counts.values())
	run.eligible_count = counts["ELIGIBLE"]
	run.not_eligible_count = counts["NOT_ELIGIBLE"]
	run.need_verification_count = counts["NEED_VERIFICATION"]
	run.completed_at = now_datetime()
	with bulk_action(run.name):
		run.save(ignore_permissions=True)
	frappe.db.set_value("Support Program", program.name, "screening_status", "COMPLETED")
	return run.name


@frappe.whitelist()
def get_run_results(run_name, start=0, page_length=5000):
	run = frappe.get_doc("Eligibility Run", run_name)
	run.check_permission("read")
	from social_welfare.bulk import active_batches_by_beneficiary, beneficiary_key, readable_batch_names

	rows = frappe.get_list(
		"Eligibility Result", filters={"eligibility_run": run_name},
		fields=["name", "beneficiary_type", "household", "citizen", "result_status", "reason_summary"],
		order_by="result_status asc, name asc", limit_start=max(0, cint(start)), limit=min(5000, max(1, cint(page_length))),
	)
	if not rows or not frappe.has_permission("Approval Batch", "read"):
		return rows

	matches = active_batches_by_beneficiary(run.support_program)
	row_batches = [matches.get(beneficiary_key(row), []) for row in rows]
	readable = readable_batch_names({batch["name"] for batches in row_batches for batch in batches})
	for row, batches in zip(rows, row_batches):
		row.already_in_batch = bool(batches)
		row.approval_batches = [batch for batch in batches if batch["name"] in readable]
	return rows
