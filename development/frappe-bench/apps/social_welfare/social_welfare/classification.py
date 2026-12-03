"""Preliminary urban poverty assessment using a saved household income."""

from decimal import Decimal

import frappe
from frappe.utils import getdate

from social_welfare.permissions import OFFICER, is_admin

# Nghị định 07/2021/NĐ-CP, Điều 3; Nghị định 351/2025/NĐ-CP, Điều 2–3 và Phụ lục.
STANDARDS = {
	"NATIONAL_2022_2025": {
		"label": "Chuẩn quốc gia 2022–2025 (đô thị)",
		"income_limit": 2_000_000,
		"reference": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2021/01/07.signed.pdf",
		"additional": {"information_devices": "Phương tiện tiếp cận thông tin"},
	},
	"NATIONAL_2027_2030": {
		"label": "Chuẩn quốc gia 2027–2030 (đô thị)",
		"income_limit": 2_800_000,
		"reference": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/12/351-ndcp.signed.pdf",
		"additional": {"digital_services": "Dịch vụ số cơ bản", "waste_disposal": "Xử lý rác thải"},
	},
}
INDICATORS = {
	"employment": "Việc làm",
	"dependants": "Người phụ thuộc",
	"nutrition": "Dinh dưỡng",
	"health_insurance": "Bảo hiểm y tế",
	"adult_education": "Trình độ giáo dục của người lớn",
	"school_attendance": "Tình trạng đi học của trẻ em",
	"housing_quality": "Chất lượng nhà ở",
	"housing_area": "Diện tích nhà ở bình quân",
	"water": "Nguồn nước sinh hoạt",
	"sanitation": "Nhà tiêu hợp vệ sinh",
	"telecom": "Sử dụng dịch vụ viễn thông",
}
DEFICIT_LIMIT = 3
INDICATOR_STATES = {"MISSING", "DEFICIENT", "MET"}


@frappe.whitelist()
def get_classification_standards():
	if not is_admin() and OFFICER not in frappe.get_roles():
		frappe.throw("Chỉ cán bộ an sinh được lập phiếu đánh giá phân loại.", frappe.PermissionError)
	return {
		code: {"label": standard["label"], "reference": standard["reference"],
			"indicators": INDICATORS | standard["additional"]}
		for code, standard in STANDARDS.items()
	}


def assess_household(household, inputs, fact_date):
	"""Record the input, threshold and result as a point-in-time snapshot."""
	inputs = frappe.parse_json(inputs) if isinstance(inputs, str) else inputs
	if not isinstance(inputs, dict):
		frappe.throw("Chọn bộ chuẩn, kỳ và nhập chỉ số thiếu hụt trước khi gửi xác minh phân loại.")
	standard_code = inputs.get("standard")
	period = str(inputs.get("period") or "").strip()
	if not isinstance(standard_code, str) or standard_code not in STANDARDS or not period or len(period) > 140:
		frappe.throw("Chọn bộ chuẩn và nhập kỳ phân loại hợp lệ.")
	standard = STANDARDS[standard_code]
	indicators = INDICATORS | standard["additional"]
	values = inputs.get("indicators")
	if not isinstance(values, dict) or any(
		key not in indicators or not isinstance(value, str) or value not in INDICATOR_STATES
		for key, value in values.items()
	):
		frappe.throw("Chỉ số hoặc giá trị đánh giá không thuộc bộ chuẩn đã chọn.")
	rows = [{"code": code, "label": label, "state": values.get(code, "MISSING")} for code, label in indicators.items()]
	deficits = sum(row["state"] == "DEFICIENT" for row in rows)
	missing = [row["label"] for row in rows if row["state"] == "MISSING"]
	income = Decimal(str(household.average_income or 0))
	known_income = income > 0 or (income == 0 and household.income_zero_confirmed)
	income_limit = standard["income_limit"]
	suggestion = None
	if known_income and not missing:
		if income > income_limit:
			suggestion = "Normal"
		else:
			suggestion = "Poor Household" if deficits >= DEFICIT_LIMIT else "Near-poor Household"
	return {
		"household": household.name,
		"standard": standard_code,
		"standard_label": standard["label"],
		"reference": standard["reference"],
		"period": period,
		"fact_date": getdate(fact_date).isoformat(),
		"income": str(income) if known_income else None,
		"income_limit": income_limit,
		"deficit_limit": DEFICIT_LIMIT,
		"deficits": deficits,
		"missing": missing,
		"indicators": rows,
		"suggestion": suggestion,
	}
