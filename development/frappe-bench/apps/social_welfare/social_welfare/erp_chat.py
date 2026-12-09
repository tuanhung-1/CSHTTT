"""Read-only household questions scoped by Frappe's row permissions."""

import re
import unicodedata

import frappe
from frappe.utils import nowdate

from social_welfare.social_welfare.doctype.household_classification.household_classification import (
	get_effective_classification,
)

LABELS = {
	"Poor Household": "hộ nghèo",
	"Near-poor Household": "hộ cận nghèo",
	"Normal": "hộ không thuộc diện nghèo/cận nghèo",
}


def _plain(value):
	value = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
	return "".join(char for char in value if unicodedata.category(char) != "Mn")


def _intent(question):
	plain = _plain(question)
	code = re.search(r"\bHH-\d{4}-\d+\b", question, re.IGNORECASE)
	if code:
		return "code", code.group(0).upper()
	if re.search(r"\b(thuoc ho gi|phan loai|thu nhap|dien ho gi|thanh vien|dia chi|to dan pho)\b", plain):
		match = re.search(
			r"\b(?:nhà|nha|hộ|ho|gia đình|gia dinh|chủ hộ|chu ho)\s+(.+?)"
			r"(?=\s+(?:thuộc|thuoc|có|co|là|la|được|duoc|thu nhập|thu nhap|phân loại|phan loai)|[?.!,]|$)",
			question,
			re.IGNORECASE,
		)
		if match:
			name = re.sub(r"[^\w\sÀ-ỹ-]", "", match.group(1), flags=re.UNICODE).strip()
			if len(name) >= 3 and _plain(name).split()[0] not in {"nao", "nhung", "cac", "bao", "la", "co", "ngheo", "can", "trong", "duoi", "tren"}:
				return "household", name[:100]
	if re.search(r"\b(chinh sach|ho tro|dieu kien|quy dinh|thu tuc|giay to|tro cap)\b", plain):
		return None, None
	if re.search(r"\b(ho|chu ho|gia dinh)\b", plain):
		if "thu nhap" in plain and ("cao nhat" in plain or "thap nhat" in plain or (
			re.search(r"\b(trung binh|binh quan)\b", plain)
			and re.search(r"\b(cua|trong)\s+(?:cac\s+)?ho\b", plain)
		)):
			return "query", ("income_stats", plain)
		if re.search(r"\b(bao nhieu|so luong|thong ke|dem)\b", plain):
			return "query", ("count", plain)
		if re.search(r"\b(liet ke|danh sach|ke ten|ten cua|ho nao|ho ngheo nao|ho can ngheo nao|nhung ho|cac ho)\b", plain):
			return "query", ("list", plain)
		if any(_household_filters(plain)):
			return "query", ("list", plain)
		return "household_help", None
	return None, None


def _reply(answer, llm_literals=None, llm_count=None):
	result = {"answer": answer, "sources": []}
	required = [*(llm_literals or []), *re.findall(r"\bHH-\d{4}-\d+\b", answer)]
	if required:
		result["_llm_literals"] = list(dict.fromkeys(str(value) for value in required if value is not None and str(value)))
		if llm_count is not None:
			result["_llm_count"] = llm_count
	return result


def _income(value):
	if value is None:
		return "chưa ghi nhận"
	return f"{float(value):,.0f}".replace(",", ".") + " đồng"


def _number(text, unit):
	value = text.replace(".", "").replace(",", ".") if unit else text.replace(".", "").replace(",", "")
	try:
		amount = float(value)
	except ValueError:
		return None
	return amount * {"trieu": 1000000, "nghin": 1000, "ngan": 1000}.get(unit, 1)


def _household_filters(plain):
	classification = None
	if "khong ngheo" in plain or "binh thuong" in plain:
		classification = ("Normal",)
	elif "can ngheo" in plain and "ho ngheo" in plain:
		classification = ("Poor Household", "Near-poor Household")
	elif "can ngheo" in plain:
		classification = ("Near-poor Household",)
	elif "ho ngheo" in plain:
		classification = ("Poor Household",)
	group = re.search(r"\bto dan pho\s*(?:so\s*)?(\d+)\b", plain)
	income = None
	if "thu nhap" in plain:
		match = re.search(r"\b(duoi|nho hon|tren|lon hon|tu|it nhat)\s+([\d.,]+)\s*(trieu|nghin|ngan|dong)?\b", plain)
		if match:
			income = (match.group(1), _number(match.group(2), match.group(3)))
	members = re.search(r"\b(duoi|tren|tu|it nhat|co)\s+(\d+)\s+thanh vien\b", plain)
	return classification, group.group(1) if group else None, income, (members.group(1), int(members.group(2))) if members else None


def _compare(value, operation, threshold):
	if threshold is None:
		return True
	if operation in {"duoi", "nho hon"}:
		return value < threshold
	if operation in {"tren", "lon hon"}:
		return value > threshold
	if operation in {"tu", "it nhat"}:
		return value >= threshold
	return value == threshold


def _query_households(action, plain):
	if not frappe.has_permission("Household", "read"):
		return _reply("Vai trò của bạn không có quyền xem hồ sơ hộ gia đình.")
	classification, group, income, members = _household_filters(plain)
	classification_allowed = frappe.has_permission("Household Classification", "read")
	if (classification or "ngheo" in plain) and not classification_allowed:
		return _reply("Vai trò của bạn không có quyền xem phân loại hộ gia đình.")
	if action == "list" and not any((classification, group, income, members)):
		return _list_household_heads()
	rows = frappe.get_list(
		"Household", filters={"is_archived": 0},
		fields=["name", "head_name", "member_count", "average_income", "residential_group"],
		order_by="name asc", limit_page_length=0,
	)
	selected = []
	for row in rows:
		if group and not re.search(rf"(?<!\d){re.escape(group)}(?!\d)", _plain(row.residential_group or "")):
			continue
		if income and not _compare(float(row.average_income or 0), *income):
			continue
		if members and not _compare(int(row.member_count or 0), *members):
			continue
		if classification:
			current = get_effective_classification(row.name)
			if not current or current.classification not in classification:
				continue
		selected.append(row)
	if action == "count" and classification == ("Poor Household", "Near-poor Household") and not any((group, income, members)):
		return _count_households()
	if action == "count" and not any((classification, group, income, members)) and classification_allowed:
		return _count_households()
	if action == "count":
		return _reply(f"Có {len(selected)} hộ phù hợp trong phạm vi bạn được xem.", [f"{len(selected)} hộ phù hợp"], len(selected))
	if action == "income_stats":
		if not selected:
			return _reply("Không có hộ phù hợp để tính thu nhập.")
		if "cao nhat" in plain or "thap nhat" in plain:
			row = (max if "cao nhat" in plain else min)(selected, key=lambda item: float(item.average_income or 0))
			label = "cao nhất" if "cao nhat" in plain else "thấp nhất"
			return _reply(f"Hộ có thu nhập bình quân {label}: "
				f"{row.name}, chủ hộ {row.head_name}; {_income(row.average_income)}.",
				[label, row.name, row.head_name or "", _income(row.average_income)])
		mean = sum(float(row.average_income or 0) for row in selected) / len(selected)
		return _reply(f"Thu nhập bình quân của {len(selected)} hộ bạn có quyền xem: {_income(mean)}.",
			[len(selected), _income(mean)], len(selected))
	if not selected:
		return _reply("Không có hộ phù hợp trong phạm vi bạn được xem.")
	lines = [f"{index}. {row.head_name or 'Chưa ghi tên chủ hộ'} (mã {row.name}; "
		f"{row.member_count or 0} thành viên; thu nhập {_income(row.average_income)})"
		for index, row in enumerate(selected[:50], 1)]
	intro = f"Có {len(selected)} hộ phù hợp trong phạm vi bạn được xem:"
	if len(selected) > 50:
		intro += " Hiển thị 50 hộ đầu tiên."
	literals = [str(len(selected))]
	for row in selected[:50]:
		literals.extend((row.name, row.head_name or "Chưa ghi tên chủ hộ", str(row.member_count or 0), _income(row.average_income)))
	return _reply(intro + "\n" + "\n".join(lines), literals, len(selected))


def _count_households():
	if not frappe.has_permission("Household", "read") or not frappe.has_permission("Household Classification", "read"):
		return _reply("Vai trò của bạn không có quyền xem phân loại hộ gia đình.")
	# get_list applies the current user's Household row permissions before any classification is read.
	households = frappe.get_list("Household", filters={"is_archived": 0}, pluck="name", limit_page_length=0)
	counts = {key: 0 for key in LABELS}
	unclassified = 0
	for household in households:
		current = get_effective_classification(household)
		if current and current.classification in counts:
			counts[current.classification] += 1
		else:
			unclassified += 1
	as_of = nowdate()
	return _reply(
		f"Theo phân loại còn hiệu lực ngày {as_of}, trong {len(households)} hộ bạn có quyền xem: "
		f"{counts['Poor Household']} hộ nghèo, {counts['Near-poor Household']} hộ cận nghèo, "
		f"{counts['Normal']} hộ không thuộc hai diện này. "
		f"{unclassified} hộ chưa có phân loại còn hiệu lực.",
		[as_of, f"{len(households)} hộ", f"{counts['Poor Household']} hộ nghèo",
			f"{counts['Near-poor Household']} hộ cận nghèo",
			f"{counts['Normal']} hộ không thuộc hai diện này",
			f"{unclassified} hộ chưa có phân loại còn hiệu lực"], len(households),
	)


def _list_household_heads():
	if not frappe.has_permission("Household", "read"):
		return _reply("Vai trò của bạn không có quyền xem hồ sơ hộ gia đình.")
	rows = frappe.get_list(
		"Household", filters={"is_archived": 0}, fields=["name", "head_name"],
		order_by="name asc", limit_page_length=51,
	)
	if not rows:
		return _reply("Không có hộ gia đình nào trong phạm vi bạn được xem.")
	lines = [f"{index}. {row.head_name or 'Chưa ghi tên chủ hộ'} (mã {row.name})" for index, row in enumerate(rows[:50], 1)]
	intro = f"Tên chủ hộ trong {len(rows)} hộ bạn có quyền xem:"
	if len(rows) > 50:
		intro = "Danh sách dài; đây là 50 hộ đầu tiên bạn có quyền xem:"
	literals = [value for row in rows[:50] for value in (row.name, row.head_name or "Chưa ghi tên chủ hộ")]
	return _reply(intro + "\n" + "\n".join(lines), literals, min(len(rows), 50))


def _lookup_code(code):
	if not frappe.has_permission("Household", "read"):
		return _reply("Vai trò của bạn không có quyền xem hồ sơ hộ gia đình.")
	rows = frappe.get_list(
		"Household", filters={"name": code, "is_archived": 0},
		fields=["name", "head_name", "member_count", "average_income", "address", "residential_group"],
		limit_page_length=1,
	)
	if not rows:
		return _reply(f"Không tìm thấy hộ mã {code} trong phạm vi bạn được xem.")
	row = rows[0]
	if frappe.has_permission("Household Classification", "read"):
		current = get_effective_classification(row.name)
		classification = LABELS.get(current.classification, current.classification) if current else "chưa có phân loại còn hiệu lực"
	else:
		classification = "bạn không có quyền xem phân loại"
	parts = [
		f"Hộ {row.name}",
		f"Chủ hộ: {row.head_name or 'chưa ghi nhận'}",
		f"Phân loại hiện tại: {classification}",
		f"Số thành viên: {row.member_count or 0}",
		f"Thu nhập bình quân: {_income(row.average_income)}",
	]
	if row.address:
		parts.append(f"Địa chỉ: {row.address}")
	if row.residential_group:
		parts.append(f"Tổ dân phố: {row.residential_group}")
	literals = [row.name, row.head_name or "chưa ghi nhận", classification, str(row.member_count or 0), _income(row.average_income)]
	if row.address:
		literals.append(row.address)
	if row.residential_group:
		literals.append(row.residential_group)
	return _reply("\n".join(parts), literals)


def _lookup_household(head_name):
	if not frappe.has_permission("Household", "read"):
		return _reply("Vai trò của bạn không có quyền xem hồ sơ hộ gia đình.")
	candidates = frappe.get_list(
		"Household",
		filters={"head_name": head_name, "is_archived": 0},
		fields=["name", "head_name", "average_income"],
		limit_page_length=6,
	)
	rows = [row for row in candidates if _plain((row.head_name or "").strip()) == _plain(head_name)]
	if not rows:
		return _reply(f"Không tìm thấy hộ có chủ hộ tên “{head_name}” trong phạm vi bạn được xem.")
	if len(rows) > 1:
		options = "; ".join(f"{row.name} ({row.head_name})" for row in rows[:5])
		return _reply(f"Có nhiều hộ khớp tên “{head_name}”. Hãy dùng mã hộ để xác định: {options}.")
	row = rows[0]
	if frappe.has_permission("Household Classification", "read"):
		current = get_effective_classification(row.name)
		classification = LABELS.get(current.classification, current.classification) if current else "chưa có phân loại còn hiệu lực"
	else:
		classification = "bạn không có quyền xem phân loại"
	return _reply(
		f"Hộ {row.name}, chủ hộ {row.head_name}: {classification}. "
		f"Thu nhập bình quân đang ghi trong hồ sơ: {_income(row.average_income)}.",
		[row.name, row.head_name, classification, _income(row.average_income)],
	)


def answer_erp_question(question):
	"""Return None for document questions; never let the model run arbitrary ERP SQL."""
	intent, value = _intent(question)
	if intent == "code":
		return _lookup_code(value)
	if intent == "query":
		return _query_households(*value)
	if intent == "household_help":
		return _reply("Tôi có thể tra cứu hộ theo mã HH-... hoặc tên chủ hộ; đếm và liệt kê hộ theo phân loại, "
			"thu nhập, số thành viên, tổ dân phố; và tính thu nhập bình quân của các hộ bạn được xem.")
	if intent == "list":
		return _list_household_heads()
	if intent == "count":
		return _count_households()
	if intent == "household":
		return _lookup_household(value)
	return None
