"""Permission-aware, read-only answers about Social Welfare records."""

import re
import unicodedata

import frappe
from frappe.utils import nowdate


# Only parent DocTypes in this app are exposed. Child rows and system tables are excluded.
ENTITIES = (
	("Policy Version", ("phien ban chinh sach", "policy version"), ("policy", "version_number", "status", "effective_from", "effective_to")),
	("Policy Rule", ("quy tac chinh sach", "policy rule"), ("rule_code", "rule_name", "policy_version", "is_required")),
	("Policy", ("chinh sach", "policy"), ("policy_code", "policy_name", "policy_type", "is_active")),
	("Support Program", ("chuong trinh ho tro", "chuong trinh", "support program"), ("code", "program_name", "beneficiary_type", "active")),
	("Target Group Assignment", ("gan nhom doi tuong", "target group assignment"), ("target_group", "citizen", "household", "status")),
	("Target Group", ("nhom doi tuong", "target group"), ("group_code", "group_name", "beneficiary_type", "is_active")),
	("Residential Group", ("to dan pho", "residential group"), ("group_code", "group_name", "is_active")),
	("Household Classification", ("phan loai ho", "household classification"), ("household", "classification", "period", "valid_from", "valid_to")),
	("Support Application", ("ho so ho tro", "ho so de nghi", "don ho tro", "support application"), ("application_code", "household", "citizen", "workflow_state")),
	("Eligibility Run", ("lan ra soat", "dot ra soat", "eligibility run"), ("support_program", "cutoff_date", "status", "eligible_count")),
	("Eligibility Result", ("ket qua ra soat", "eligibility result"), ("eligibility_run", "household", "citizen", "result_status")),
	("Approval Batch", ("dot phe duyet", "approval batch"), ("support_program", "status", "total_beneficiaries", "total_amount")),
	("Disbursement", ("chi tra", "giai ngan", "disbursement"), ("household", "citizen", "amount", "status")),
	("Verification Case", ("ho so xac minh", "verification case"), ("case_code", "household", "citizen", "status")),
	("Citizen", ("cong dan", "nguoi dan", "citizen"), ("citizen_code", "full_name", "household")),
	("Household", ("ho gia dinh", "chu ho", "household"), ("household_code", "head_name", "member_count", "average_income")),
)

ENTITY_LABELS = {
	"Policy Version": "Phiên bản chính sách", "Policy Rule": "Quy tắc chính sách",
	"Policy": "Chính sách", "Support Program": "Chương trình hỗ trợ",
	"Target Group Assignment": "Bản gán nhóm đối tượng", "Target Group": "Nhóm đối tượng",
	"Residential Group": "Tổ dân phố", "Household Classification": "Phân loại hộ",
	"Support Application": "Hồ sơ hỗ trợ", "Eligibility Run": "Lần rà soát",
	"Eligibility Result": "Kết quả rà soát", "Approval Batch": "Đợt phê duyệt",
	"Disbursement": "Chi trả", "Verification Case": "Hồ sơ xác minh",
	"Citizen": "Công dân", "Household": "Hộ gia đình",
}

SAFE_TYPES = {"Data", "Select", "Link", "Int", "Float", "Currency", "Date", "Datetime", "Check", "Small Text", "Text"}
ID_FIELDS = {"policy_code", "code", "group_code", "application_code", "citizen_code", "household_code", "case_code", "rule_code"}
MAX_LIST = 50


def _plain(value):
	value = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
	return "".join(char for char in value if unicodedata.category(char) != "Mn")


def _entity(question):
	plain = _plain(question)
	for doctype, aliases, list_fields in ENTITIES:
		if any(re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", plain) for alias in aliases):
			return doctype, list_fields
	return None, ()


def _code(question):
	candidates = [match for match in re.finditer(r"(?<![\w])([A-Za-z0-9][A-Za-z0-9_.-]{0,99})", question)
		if any(char.isdigit() for char in match.group(1))]
	marker = re.search(r"\b(?:mã|ma|code|id)\b", question, re.IGNORECASE)
	if marker:
		for match in candidates:
			if match.start() > marker.end():
				return match.group(1).rstrip(".-")
	mixed = [match.group(1).rstrip(".-") for match in candidates if re.search(r"[A-Za-z]", match.group(1))]
	return max(mixed, key=len) if mixed else (candidates[0].group(1).rstrip(".-") if candidates else None)


def _action(question, doctype, code):
	plain = _plain(question)
	if code and doctype:
		# A supplied record code takes priority over verbs such as "liệt kê".
		# A bare four-digit year is not a record code unless the user says "mã".
		is_year = code.isdigit() and len(code) == 4 and not re.search(r"\b(ma|code|id)\b", plain)
		if not is_year:
			return "detail"
	if doctype and re.search(r"\b(bao nhieu|so luong|dem|thong ke)\b", plain):
		return "count"
	if doctype and re.search(r"\b(liet ke|danh sach|ke ten|tat ca|hien thi)\b", plain):
		return "list"
	if code and (re.search(r"\b(ma|code|id)\b", plain) or question.strip().startswith(code)):
		return "detail"
	return None


def _allowed_fields(doctype):
	meta = frappe.get_meta(doctype)
	return {
		field.fieldname: field for field in meta.fields
		if field.fieldname and field.fieldtype in SAFE_TYPES
		and not field.hidden and not int(field.permlevel or 0)
	}


def policy_subject_facts(code):
	"""Read only the subject fields needed for a policy comparison, using the caller's permissions."""
	from social_welfare.eligibility import age_at

	is_citizen = code.startswith("CT-")
	doctype, link = ("Citizen", "citizen") if is_citizen else ("Household", "household")
	if not frappe.has_permission(doctype, "read"):
		return None
	desired = ("date_of_birth", "gender") if is_citizen else ("member_count", "average_income")
	allowed = _allowed_fields(doctype)
	fields = [field for field in desired if field in allowed]
	rows = frappe.get_list(doctype, filters={"name": code, "is_archived": 0}, fields=["name", *fields], limit_page_length=1)
	if not rows:
		return None

	row = rows[0]
	as_of = nowdate()
	facts = {"Mã hồ sơ": row.name, "Ngày đối chiếu": as_of}
	for field in fields:
		if field == "date_of_birth":
			facts["Tuổi tròn"] = age_at(row.get(field), as_of)
		else:
			facts[allowed[field].label or field] = row.get(field) if row.get(field) not in (None, "") else None
	if frappe.has_permission("Target Group Assignment", "read") and "target_group" in _allowed_fields("Target Group Assignment"):
		groups = frappe.get_list("Target Group Assignment", filters={
			link: row.name, "status": "ACTIVE", "valid_from": ["<=", as_of], "valid_to": [">=", as_of],
		}, pluck="target_group", order_by="target_group asc", limit_page_length=51)
		facts["Mã nhóm còn hiệu lực đọc được"] = list(dict.fromkeys(groups[:50]))
		if len(groups) > 50:
			facts["Danh sách nhóm bị giới hạn"] = True
	if not is_citizen and frappe.has_permission("Household Classification", "read") and "classification" in _allowed_fields("Household Classification"):
		classification = frappe.get_list("Household Classification", filters={
			"household": row.name, "is_legacy": 0, "is_void": 0, "valid_from": ["<=", as_of], "valid_to": [">=", as_of],
		}, pluck="classification", order_by="valid_from desc", limit_page_length=1)
		facts["Phân loại hộ còn hiệu lực đọc được"] = classification[0] if classification else None
	return facts


def _text(value, field=None):
	if value is None or value == "":
		return "chưa ghi nhận"
	if field and field.fieldtype == "Check":
		return "Có" if int(value) else "Không"
	if field and field.fieldname in {"policy_type", "beneficiary_type"}:
		return {"Citizen": "Cá nhân", "Household": "Hộ gia đình", "Both": "Cá nhân và hộ gia đình"}.get(value, str(value))
	return str(value).replace("\n", " ")[:300]


def _reply(answer, llm_literals=None, llm_count=None):
	result = {"answer": answer, "sources": []}
	if llm_literals:
		result["_llm_literals"] = list(dict.fromkeys(str(value) for value in llm_literals if value is not None and str(value)))
		if llm_count is not None:
			result["_llm_count"] = llm_count
	return result


def _lookup(doctype, code, allow_partial=True):
	if not frappe.has_permission(doctype, "read"):
		return _reply(f"Bạn không có quyền xem {ENTITY_LABELS[doctype]}.")
	allowed = _allowed_fields(doctype)
	fields = ["name", *list(allowed)[:30]]
	identifiers = ["name", *[name for name in ID_FIELDS if name in allowed]]
	rows = []
	for identifier in identifiers:
		rows = frappe.get_list(doctype, filters={identifier: code}, fields=fields, limit_page_length=2)
		if rows:
			break
	if not rows and allow_partial and len(code) >= 3 and re.search(r"[A-Za-z]", code):
		for identifier in identifiers:
			rows = frappe.get_list(doctype, filters={identifier: ["like", f"%{code}%"]}, fields=fields, limit_page_length=2)
			if rows:
				break
	if not rows:
		return None
	if len(rows) > 1:
		return _reply(f"Có nhiều bản ghi {ENTITY_LABELS[doctype]} khớp “{code}”. Hãy nhập mã đầy đủ.")
	row = rows[0]
	lines = [f"{ENTITY_LABELS[doctype]} {row.name}:"]
	literals = [str(row.name)]
	for name, field in allowed.items():
		value = row.get(name)
		if value is not None and value != "" and not (name in ID_FIELDS and str(value) == row.name):
			displayed = _text(value, field)
			lines.append(f"{field.label or name}: {displayed}")
			literals.append(displayed)
	return _reply("\n".join(lines), literals)


def _listing(doctype, action, list_fields):
	if not frappe.has_permission(doctype, "read"):
		return _reply(f"Bạn không có quyền xem {ENTITY_LABELS[doctype]}.")
	if action == "count":
		rows = frappe.get_list(doctype, pluck="name", limit_page_length=0)
		return _reply(f"Có {len(rows)} bản ghi {ENTITY_LABELS[doctype]} trong phạm vi bạn được xem.", [f"{len(rows)}"], len(rows))
	allowed = _allowed_fields(doctype)
	selected = [name for name in list_fields if name in allowed]
	rows = frappe.get_list(doctype, fields=["name", *selected], order_by="modified desc", limit_page_length=MAX_LIST + 1)
	if not rows:
		return _reply(f"Không có bản ghi {ENTITY_LABELS[doctype]} trong phạm vi bạn được xem.")
	lines = []
	for index, row in enumerate(rows[:MAX_LIST], 1):
		parts = [f"{field.label or name}: {_text(row.get(name), field)}" for name in selected if (field := allowed[name]) and row.get(name) not in (None, "") and not (name in ID_FIELDS and str(row.get(name)) == row.name)]
		lines.append(f"{index}. {row.name}" + (" — " + "; ".join(parts) if parts else ""))
	intro = f"Các bản ghi {ENTITY_LABELS[doctype]} bạn được xem" + (f" (hiển thị {MAX_LIST} bản ghi đầu):" if len(rows) > MAX_LIST else f" ({len(rows)}):")
	literals = [str(row.name) for row in rows[:MAX_LIST]]
	for row in rows[:MAX_LIST]:
		literals.extend(_text(row.get(name), allowed[name]) for name in selected if row.get(name) not in (None, "") and not (name in ID_FIELDS and str(row.get(name)) == row.name))
	return _reply(intro + "\n" + "\n".join(lines), literals, min(len(rows), MAX_LIST))


def answer_database_question(question):
	"""Answer list/count/code lookups without exposing arbitrary SQL to the model."""
	doctype, list_fields = _entity(question)
	code = _code(question)
	action = _action(question, doctype, code)
	if action in {"list", "count"}:
		return _listing(doctype, action, list_fields)
	if action == "detail" and doctype:
		result = _lookup(doctype, code)
		if result:
			return result
		if re.fullmatch(r"(?:CN|HG)\d+", code, re.IGNORECASE):
			return None  # Policy document codes belong to the RAG collection.
		return _reply(f"Không tìm thấy {ENTITY_LABELS[doctype]} mã {code} trong phạm vi bạn được xem.")
	if action == "detail" and code:
		matches = []
		for candidate, _, _ in ENTITIES:
			if frappe.has_permission(candidate, "read"):
				result = _lookup(candidate, code, allow_partial=False)
				if result:
					matches.append((candidate, result))
		if len(matches) == 1:
			return matches[0][1]
		if matches:
			return _reply("Mã này khớp nhiều loại dữ liệu. Hãy ghi rõ: " + ", ".join(ENTITY_LABELS[name] for name, _ in matches) + ".")
	return None
