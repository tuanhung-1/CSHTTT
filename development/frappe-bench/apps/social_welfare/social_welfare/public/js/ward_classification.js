(() => {
    const indicatorLabels = {MISSING: "Chưa xác định", MET: "Không thiếu", DEFICIENT: "Thiếu"};
    const e = wardUI.escape;
    const money = value => new Intl.NumberFormat("vi-VN").format(Number(value)) + " đ";

    function render(snapshot) {
        const status = snapshot.suggestion ? "Gợi ý: " + wardUI.label(snapshot.suggestion) : "Chưa đủ dữ liệu để gợi ý";
        const unknownIncome = snapshot.income === null;
        return `<section class="ward-result-explanation">
            <div class="ward-result-table-title">
                <div><h3>${e(status)}</h3><p>${e(snapshot.standard_label)} · Kỳ ${e(snapshot.period)} · ${e(frappe.datetime.str_to_user(snapshot.fact_date))}</p></div>
            </div>
            <div class="ward-result-table-title">
                <span>Thu nhập đang lưu khi đối chiếu: ${unknownIncome ? "Cần xác nhận thu nhập" : e(money(snapshot.income))}</span>
                <span>Ngưỡng: ${e(money(snapshot.income_limit))}/người/tháng</span>
                <span>Thiếu ${snapshot.deficits}/${snapshot.indicators.length} chỉ số · Mốc phân biệt: ${snapshot.deficit_limit}</span>
            </div>
            ${snapshot.missing.length ? `<p class="ward-result-table-title text-muted">Chưa xác định: ${e(snapshot.missing.join(", "))}.</p>` : ""}
            <details class="ward-result-table-title">
                <summary>Xem từng chỉ số và căn cứ bộ chuẩn</summary>
                <ul>${snapshot.indicators.map(row => `<li>${e(row.label)} · ${e(indicatorLabels[row.state])}</li>`).join("")}</ul>
                <a href="${e(snapshot.reference)}" target="_blank" rel="noopener noreferrer">Văn bản và phụ lục của bộ chuẩn ↗</a>
            </details>
        </section>`;
    }

    async function show({household, eligibilityResult, requestNote} = {}) {
        const {message: standards} = await frappe.call("social_welfare.classification.get_classification_standards");
        let preview = null;
        let busy = false;
        const dialog = new frappe.ui.Dialog({
            title: "Kiểm tra phân loại hộ",
            size: "large",
            fields: [
                {fieldname: "assessment_scope", label: "Kỳ và bộ chuẩn", fieldtype: "Section Break"},
                {fieldname: "standard", label: "Bộ chuẩn", fieldtype: "Select", reqd: 1, options: [
                    {value: "", label: ""}, ...Object.entries(standards).map(([value, option]) => ({value, label: option.label})),
                ]},
                {fieldname: "assessment_column", fieldtype: "Column Break"},
                {fieldname: "period", label: "Kỳ phân loại", fieldtype: "Data", reqd: 1},
                {fieldname: "assessment_date", label: "Ngày dữ liệu", fieldtype: "Date",
                    default: eligibilityResult ? null : frappe.datetime.get_today(),
                    reqd: eligibilityResult ? 0 : 1, hidden: eligibilityResult ? 1 : 0},
                {fieldname: "indicators_section", label: "Mức thiếu hụt dịch vụ xã hội", fieldtype: "Section Break"},
                {fieldname: "indicators", fieldtype: "HTML"},
                {fieldname: "request_section", label: "Nội dung gửi xác minh", fieldtype: "Section Break"},
                {fieldname: "request_note", label: "Nội dung cần đối chiếu", fieldtype: "Small Text", reqd: 1, default: requestNote},
                {fieldname: "request_evidence_column", fieldtype: "Column Break"},
                {fieldname: "evidence_file", label: "Tệp minh chứng", fieldtype: "Attach",
                    description: "Tải lên ở chế độ riêng tư bằng tài khoản của bạn (nếu có)."},
                {fieldname: "assessment_preview", fieldtype: "HTML"},
            ],
            primary_action_label: "Xem gợi ý phân loại",
            primary_action: async values => {
                if (busy) return;
                const indicators = Object.fromEntries(Array.from($indicators.find("select[data-indicator]"),
                    select => [select.dataset.indicator, select.value]));
                const args = {beneficiary: household, eligibility_result: eligibilityResult,
                    assessment_date: values.assessment_date,
                    classification_inputs: {standard: values.standard, period: values.period.trim(), indicators}};
                const key = JSON.stringify(args);
                busy = true;
                try {
                    if (preview?.key === key && preview.snapshot.income !== null) {
                        const {message: name} = await frappe.call({
                            method: "social_welfare.verification.create_verification_request",
                            args: {...args, beneficiary_type: "Household", question_type: "CLASSIFICATION",
                                request_note: values.request_note, expected_income: preview.snapshot.income,
                                evidence_file: values.evidence_file},
                            freeze: true,
                        });
                        dialog.hide();
                        frappe.set_route("Form", "Verification Case", name);
                        return;
                    }
                    const {message: snapshot} = await frappe.call({
                        method: "social_welfare.verification.preview_classification", args, freeze: true,
                    });
                    preview = {key, snapshot};
                    $preview.html(render(snapshot) + (snapshot.income === null
                        ? '<p class="text-muted">Cập nhật thu nhập trên hồ sơ hộ trước khi gửi.</p>'
                        : '<p class="text-muted">Reviewer sẽ nhận các chỉ số, phần chưa xác định và căn cứ đang hiển thị.</p>'));
                    dialog.get_primary_btn().text(snapshot.income === null ? "Xem lại gợi ý" : "Gửi xác minh phân loại");
                    $preview[0].scrollIntoView({block: "nearest"});
                } catch {
                    clearPreview();
                } finally {
                    busy = false;
                }
            },
        });
        dialog.$wrapper.addClass("ward-grouped-dialog");
        const $indicators = dialog.fields_dict.indicators.$wrapper;
        const $preview = dialog.fields_dict.assessment_preview.$wrapper;
        function clearPreview() {
            preview = null;
            $preview.empty();
            dialog.get_primary_btn().text("Xem gợi ý phân loại");
        }
        function loadIndicators() {
            clearPreview();
            const standard = standards[dialog.get_value("standard")];
            $indicators.html(standard ? `<div class="ward-classification-indicators">
                ${Object.entries(standard.indicators).map(([code, label]) => `
                    <label><span>${e(label)}</span><select class="form-control" data-indicator="${e(code)}">
                        ${Object.entries(indicatorLabels).map(([value, caption]) => `<option value="${e(value)}">${e(caption)}</option>`).join("")}
                    </select></label>`).join("")}
                </div><p><a href="${e(standard.reference)}" target="_blank" rel="noopener noreferrer">Xem cách xác định từng chỉ số trong văn bản ↗</a></p>`
                : '<p class="text-muted">Chọn bộ chuẩn để hiện các chỉ số cần đánh giá.</p>');
        }
        dialog.fields_dict.standard.$input.on("change", loadIndicators);
        dialog.fields_dict.period.$input.on("input", clearPreview);
        dialog.fields_dict.assessment_date.$input?.on("change", clearPreview);
        $indicators.on("change", "select", clearPreview);
        dialog.show();
        loadIndicators();
    }

    window.wardClassification = {show, render};
})();
