(() => {
    const labels = {
        Household: "Hộ gia đình", Citizen: "Công dân", Both: "Hộ và công dân", CASH: "Hỗ trợ tiền", IN_KIND: "Hỗ trợ hiện vật",
        CLASSIFICATION: "Phân loại hộ", TARGET_GROUP: "Nhóm đối tượng", RESIDENCY: "Địa bàn cư trú", OTHER: "Thông tin khác",
        EQ: "Bằng", IN: "Thuộc một trong", EXISTS: "Có dữ liệu", NOT_EXISTS: "Không có dữ liệu",
        GTE: "Từ tuổi trở lên", LTE: "Đến tuổi trở xuống", BETWEEN: "Trong khoảng tuổi",
        NEED_VERIFICATION: "Cần xác minh", FAIL: "Không đạt", PASS: "Đạt", UNKNOWN: "Thiếu dữ liệu",
        ELIGIBLE: "Đủ điều kiện", NOT_ELIGIBLE: "Không đủ điều kiện",
        DRAFT: "Bản nháp", ACTIVE: "Đang hiệu lực", EXPIRED: "Hết hiệu lực", VOID: "Đã hủy hiệu lực",
        NOT_RUN: "Chưa rà soát", QUEUED: "Đang chờ rà soát", RUNNING: "Đang rà soát", COMPLETED: "Đã hoàn tất",
        SUBMITTED: "Đã trình lãnh đạo", APPROVED: "Đã phê duyệt", REJECTED: "Đã từ chối", RETURNED: "Yêu cầu bổ sung",
        REQUESTED: "Cán bộ gửi yêu cầu", CLAIMED: "Người xác minh nhận hồ sơ", CONCLUDED: "Người xác minh ghi kết luận",
        SELECTED: "Được chọn", REMOVED: "Đã loại khỏi đợt", PENDING: "Chờ chi", PAID: "Đã chi", FAILED: "Thất bại", CANCELLED: "Đã hủy",
        AWAITING_REVIEW: "Chờ nhận xác minh", IN_REVIEW: "Đang xác minh", CONFIRMED: "Đã xác nhận", NOT_CONFIRMED: "Không xác nhận", INSUFFICIENT: "Chưa đủ căn cứ",
        Draft: "Nháp", Submitted: "Đã tiếp nhận", Reviewing: "Đang xác minh", "Pending Approval": "Chờ lãnh đạo duyệt",
        Returned: "Yêu cầu bổ sung", Approved: "Đã phê duyệt", Rejected: "Đã từ chối", Paid: "Đã xác nhận chi",
        poor: "Hộ nghèo", near_poor: "Hộ cận nghèo", disaster: "Ảnh hưởng thiên tai", policy: "Diện chính sách", other: "Khác",
        "Poor Household": "Hộ nghèo", "Near-poor Household": "Hộ cận nghèo", Normal: "Không thuộc hộ nghèo/cận nghèo", EXISTING: "Đã có khoản hỗ trợ",
        Normal: "Không thuộc hộ nghèo/cận nghèo",
        Male: "Nam", Female: "Nữ", Other: "Khác", Head: "Chủ hộ", Spouse: "Vợ hoặc chồng",
        Child: "Con", Parent: "Cha hoặc mẹ",
    };
    const fieldsByDoctype = {
        "Policy": ["policy_type"],
        "Policy Version": ["status"],
        "Policy Rule": ["beneficiary_type", "age_operator", "missing_behavior"],
        "Citizen": ["gender", "relationship"],
        "Target Group": ["beneficiary_type"],
        "Household Classification": ["classification"],
        "Support Program": ["beneficiary_type", "target_group", "support_type", "screening_status"],
        "Target Group Assignment": ["status"],
        "Verification Case": ["status", "beneficiary_type", "question_type", "conclusion"],
        "Verification History": ["event_type", "status_after", "beneficiary_type", "question_type", "conclusion"],
        "Eligibility Run": ["status"],
        "Eligibility Result": ["beneficiary_type", "result_status"],
        "Approval Batch": ["status"],
        "Disbursement": ["beneficiary_type", "support_type", "status"],
        "Support Application": ["beneficiary_type"],
    };
    const label = value => labels[value] || value || "";
    const ageOperators = {GTE: "Từ tuổi trở lên", LTE: "Đến tuổi trở xuống", EQ: "Đúng tuổi", BETWEEN: "Trong khoảng tuổi"};
    const ruleBeneficiaries = {Citizen: "Cư dân", Household: "Hộ gia đình"};
    const ruleBeneficiary = value => ruleBeneficiaries[value] || "";
    const ruleAge = (operator, from, to) => ({
        GTE: `từ ${from} tuổi trở lên`, LTE: `đến ${from} tuổi trở xuống`,
        EQ: `đúng ${from} tuổi`, BETWEEN: `từ ${from} đến ${to} tuổi`,
    }[operator] || "");
    const reason = value => String(value || "").replace(/\b(PASS|FAIL|UNKNOWN)\b/g, code => label(code));
    const escape = value => frappe.utils.escape_html(String(value == null ? "" : value));
    const displayValue = value => String(value || "").split(",").map(part => label(part.trim())).join(", ") || "Chưa có dữ liệu";
    const targetGroupQuery = beneficiaryType => ({
        filters: {
            is_active: 1,
            beneficiary_type: beneficiaryType === "Both" ? ["in", ["Household", "Citizen"]] : beneficiaryType || "",
        },
    });
    const steps = ["Cấu hình", "Rà soát", "Lập đợt trình", "Lãnh đạo duyệt", "Chi trả"];

    function overview({eyebrow, title, description, statusValue, meta = [], active}) {
        const progress = active == null ? "" : `<ol class="ward-journey-steps" aria-label="Tiến độ xử lý">${steps.map((step, index) =>
            `<li class="${index === active ? "is-current" : ""}" ${index === active ? 'aria-current="step"' : ""}>
                <span class="ward-journey-number" aria-hidden="true">${index < active ? "✓" : index + 1}</span><span>${step}</span>
            </li>`).join("")}</ol>`;
        return `<section class="ward-journey" aria-label="${escape(eyebrow)}">
            <div class="ward-journey-head">
                <div><p class="ward-journey-eyebrow">${escape(eyebrow)}</p><h2>${escape(title)}</h2>
                ${description ? `<p class="ward-journey-description">${escape(description)}</p>` : ""}</div>
                ${statusValue ? status(statusValue) : ""}
            </div>
            ${meta.length ? `<dl class="ward-journey-meta">${meta.map(item =>
                `<div><dt>${escape(item.label)}</dt><dd>${escape(item.value === "" ? "—" : item.value ?? "—")}</dd></div>`).join("")}</dl>` : ""}
            ${progress}
        </section>`;
    }

    function metric(labelText, value) {
        return `<div class="ward-metric"><span>${escape(labelText)}</span><strong>${escape(value)}</strong></div>`;
    }

    function status(value) {
        const tone = {ELIGIBLE: "positive", APPROVED: "positive", PAID: "positive", PASS: "positive", NOT_ELIGIBLE: "negative", REJECTED: "negative", FAIL: "negative", NEED_VERIFICATION: "warning", UNKNOWN: "warning", RETURNED: "warning"}[value] || "neutral";
        return `<span class="ward-status ward-tone-${tone}">${escape(label(value))}</span>`;
    }

    function localizeForm(frm) {
        for (const fieldname of fieldsByDoctype[frm.doctype] || []) {
            const control = frm.fields_dict[fieldname];
            if (!control || control.df.fieldtype !== "Select") continue;
            if (!control._wardOriginalOptions) {
                control._wardOriginalOptions = typeof control.df.options === "string"
                    ? control.df.options.split("\n")
                    : (control.df.options || []).map(option => typeof option === "string" ? option : option.value);
            }
            control.df.options = control._wardOriginalOptions.map(value => ({
                value, label: fieldname === "age_operator" ? (ageOperators[value] || "")
                    : frm.doctype === "Policy Rule" && fieldname === "beneficiary_type" ? ruleBeneficiary(value)
                    : label(value),
            }));
            control.refresh();
        }
    }

    function mountActions(frm, actions, description, {title = "Thao tác tiếp theo", summary = "", warning = false} = {}) {
        const field = frm.fields_dict.ward_action_panel;
        if (!field) return;
        frm.toggle_display("ward_action_panel", Boolean(actions.length || summary));
        const actionPanel = actions.length ? `<div class="ward-inline-actions">
            <div class="ward-inline-actions-copy"><strong>${escape(title)}</strong>
            ${description ? `<span class="${warning ? "ward-action-warning" : ""}">${escape(description)}</span>` : ""}</div>
            <div class="ward-inline-actions-buttons"></div>
        </div>` : "";
        field.$wrapper.html(summary + actionPanel);
        const $buttons = field.$wrapper.find(".ward-inline-actions-buttons");
        for (const action of actions) {
            const disabled = () => typeof action.disabled === "function" ? action.disabled() : Boolean(action.disabled);
            const $button = $('<button type="button"></button>')
                .addClass(`btn ${action.kind === "primary" ? "btn-primary" : action.kind === "danger" ? "btn-danger" : "btn-default"}`)
                .text(action.label).prop("disabled", disabled())
                .appendTo($buttons);
            $button.on("click", async () => {
                $button.prop("disabled", true);
                try { await action.onClick(); } finally { $button.prop("disabled", disabled()); }
            });
        }
    }

    const workflowForms = new Set(["Support Program", "Eligibility Run", "Eligibility Result", "Verification Case", "Approval Batch", "Disbursement"]);
    window.wardUI = {label, ruleAge, ruleBeneficiary, reason, displayValue, escape, overview, metric, status, localizeForm, mountActions, targetGroupQuery};
    $(document).on("form-refresh.ward-ui", (_event, frm) => {
        if (!frm) return;
        localizeForm(frm);
        if (workflowForms.has(frm.doctype)) $(frm.wrapper).addClass("ward-form ward-grouped-form");
    });
})();
