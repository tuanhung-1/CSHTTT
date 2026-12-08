// Every sent request, claim and conclusion for this household or citizen, read from Verification History.
async function renderHistory(frm) {
    const $log = frm.fields_dict.ward_verification_log.$wrapper;
    if (!frappe.model.can_read("Verification History")) {
        frm.toggle_display("history_section", false);
        return;
    }
    const e = wardUI.escape;
    const caseName = frm.doc.name;
    $log.html('<p class="ward-help-note">Đang tải lịch sử xác minh…</p>');
    let rows;
    try {
        ({message: rows} = await frappe.call("social_welfare.api.verification_history", {verification_case: caseName}));
    } catch {
        $log.html('<p class="ward-help-note">Không tải được lịch sử xác minh.</p>');
        return;
    }
    if (frm.doc.name !== caseName) return;
    if (!rows.length) {
        $log.html('<p class="ward-help-note">Chưa có lịch sử xác minh.</p>');
        return;
    }
    const date = value => value ? e(frappe.datetime.str_to_user(value)) : "—";
    const detail = row => {
        const lines = [];
        if (row.event_type === "REQUESTED") {
            if (row.proposed_from || row.proposed_to) lines.push(`Hiệu lực đề xuất: ${date(row.proposed_from)} – ${date(row.proposed_to)}`);
            if (row.request_note) lines.push(`Lý do: ${e(row.request_note)}`);
            lines.push(row.evidence_file
                ? `Tệp minh chứng: <a href="${e(row.evidence_file)}" target="_blank" rel="noopener noreferrer">${e(decodeURIComponent(row.evidence_file.split("/").pop()))}</a>`
                : "Không đính kèm tệp");
        } else if (row.event_type === "CONCLUDED") {
            lines.push(`Kết luận: ${e(wardUI.label(row.conclusion))}${row.verified_value ? ` · ${e(wardUI.label(row.verified_value))}` : ""}`);
            if (row.finding) lines.push(`Nội dung: ${e(row.finding)}`);
            if (row.basis) lines.push(`Căn cứ: ${e(row.basis)}`);
        }
        return lines.join("<br>");
    };
    $log.html(`<div class="table-responsive"><table class="table ward-results-table"><thead><tr>
        <th>Thời điểm</th><th>Sự kiện</th><th>Hồ sơ</th><th>Nội dung</th><th>Người thực hiện</th></tr></thead><tbody>
        ${rows.map(row => `<tr${row.verification_case === caseName ? ' class="is-current"' : ""}>
            <td>${e(frappe.datetime.str_to_user(row.event_at))}</td>
            <td><a href="/desk/verification-history/${encodeURIComponent(row.name)}">${e(wardUI.label(row.event_type))}</a>${row.target_group ? `<br><small>${e(row.target_group)}</small>` : ""}</td>
            <td><a href="/desk/verification-case/${encodeURIComponent(row.verification_case)}">${e(row.verification_case)}</a></td>
            <td>${detail(row)}</td><td>${e(row.event_by || "")}</td></tr>`).join("")}</tbody></table></div>`);
}

frappe.ui.form.on("Verification Case", {
    refresh(frm) {
        if (frm.is_new()) {
            wardUI.mountActions(frm, []);
            return;
        }
        const e = wardUI.escape;
        const subject = frm.doc.citizen || frm.doc.household;
        // An empty read-only field is hidden by the site setting, so say explicitly whether the sender attached a file.
        const evidence = frm.doc.request_evidence_file;
        frm.fields_dict.request_evidence_view.$wrapper.html(evidence
            ? `<div class="ward-evidence"><a href="${e(evidence)}" target="_blank" rel="noopener noreferrer">${frappe.utils.icon("attachment", "sm")} ${e(decodeURIComponent(evidence.split("/").pop()))}</a></div>`
            : '<p class="text-muted">Cán bộ gửi không đính kèm tệp minh chứng.</p>');
        // Same wording as the request form: the subject field is named after what was sent (household or citizen).
        frm.set_df_property("subject_label", "label", wardUI.label(frm.doc.beneficiary_type) || "Đối tượng");
        const closed = frm.doc.status === "COMPLETED";
        const assigned = Boolean(frm.doc.assigned_reviewer);
        const assessment = frm.doc.classification_snapshot ? JSON.parse(frm.doc.classification_snapshot) : null;
        frm.fields_dict.ward_classification_assessment.$wrapper.html(assessment ? wardClassification.render(assessment) : "");
        let description = "Yêu cầu đang ở hàng đợi chung và sẽ được người xác minh nhận.";
        if (assigned) description = "Đối chiếu hồ sơ gốc trước khi ghi kết luận và căn cứ.";
        if (closed) description = frm.doc.result_assignment
            ? "Kết luận đã lưu và nhóm đối tượng đã được ghi nhận theo khoảng hiệu lực xác nhận."
            : "Kết luận và căn cứ đã được lưu trong hồ sơ xác minh.";
        renderHistory(frm);
        frm.fields_dict.ward_case_summary.$wrapper.html(wardUI.overview({
            eyebrow: "Hồ sơ xác minh",
            title: frm.doc.name,
            statusValue: frm.doc.status,
            description,
            meta: [
                {label: wardUI.label(frm.doc.beneficiary_type) || "Đối tượng", value: subject},
                {label: "Nội dung cần xác minh", value: [wardUI.label(frm.doc.question_type), frm.doc.target_group].filter(Boolean).join(" · ")},
                {label: "Ngày cần xác minh", value: frm.doc.fact_date ? frappe.datetime.str_to_user(frm.doc.fact_date) : "—"},
                {label: "Người nhận xác minh", value: frm.doc.assigned_reviewer || "Chưa có người nhận"},
                ...(assessment && frm.doc.verified_value
                    ? [{label: "Phân loại đã xác minh", value: wardUI.label(frm.doc.verified_value)}] : []),
            ],
        }) + `<div class="ward-related"><div><strong>Hồ sơ liên quan</strong><span>Đối tượng và kết quả rà soát đã phát sinh yêu cầu.</span></div>
            <button type="button" class="btn btn-default ward-open-subject">Mở ${e(wardUI.label(frm.doc.beneficiary_type))} →</button>
            ${frm.doc.eligibility_result ? '<button type="button" class="btn btn-default ward-open-result">Xem kết quả gốc →</button>' : ""}
            ${frm.doc.result_assignment ? '<button type="button" class="btn btn-default ward-open-assignment">Xem bản gán nhóm →</button>' : ""}</div>`);
        frm.fields_dict.ward_case_summary.$wrapper.find(".ward-open-subject").on("click", () => frappe.set_route("Form", frm.doc.beneficiary_type, subject));
        frm.fields_dict.ward_case_summary.$wrapper.find(".ward-open-result").on("click", () => frappe.set_route("Form", "Eligibility Result", frm.doc.eligibility_result));
        frm.fields_dict.ward_case_summary.$wrapper.find(".ward-open-assignment").on("click", () => frappe.set_route("Form", "Target Group Assignment", frm.doc.result_assignment));
        const reviewer = frappe.session.user === "Administrator" ||
            (frappe.user_roles.includes("Social Welfare Reviewer") && frm.doc.assigned_reviewer === frappe.session.user);
        const actions = !closed && assigned && reviewer ? [{
            label: "Ghi kết luận xác minh", kind: "primary", onClick: () => {
                const fields = [
                    {fieldname: "verification_outcome_section", label: "Kết quả đối chiếu", fieldtype: "Section Break"},
                    {fieldname: "conclusion", label: "Kết luận", fieldtype: "Select", reqd: 1,
                        options: [{value: "CONFIRMED", label: "Xác nhận có căn cứ"}, {value: "NOT_CONFIRMED", label: "Xác nhận không thuộc / không đúng"}, {value: "INSUFFICIENT", label: "Chưa đủ căn cứ"}]},
                    {fieldname: "verification_scope_column", fieldtype: "Column Break"},
                ];
                if (frm.doc.question_type === "TARGET_GROUP") fields.push(
                    {fieldname: "verified_from", label: "Nhóm được xác minh từ ngày", fieldtype: "Date", default: frm.doc.proposed_from || frm.doc.fact_date},
                    {fieldname: "verified_to", label: "Nhóm được xác minh đến ngày", fieldtype: "Date", default: frm.doc.proposed_to,
                        description: "Khoảng hiệu lực phải bao gồm ngày cần xác minh. Khi lưu kết luận xác nhận, hệ thống tự gán nhóm."},
                );
                else if (assessment) fields.push({
                    fieldname: "verified_value", label: "Phân loại đã xác minh", fieldtype: "Select",
                    options: ["", "Poor Household", "Near-poor Household", "Normal"].map(value => ({value, label: wardUI.label(value)})),
                    depends_on: "eval:doc.conclusion === 'CONFIRMED'", mandatory_depends_on: "eval:doc.conclusion === 'CONFIRMED'",
                });
                else fields.push({fieldname: "verified_value", label: "Giá trị đã xác minh (nếu xác nhận)", fieldtype: "Data"});
                fields.push(
                    {fieldname: "verification_evidence_section", label: "Nội dung và căn cứ xác minh", fieldtype: "Section Break"},
                    {fieldname: "finding", label: "Nội dung kết luận", fieldtype: "Small Text", reqd: 1},
                    {fieldname: "verification_evidence_column", fieldtype: "Column Break"},
                    {fieldname: "basis", label: "Căn cứ xác minh", fieldtype: "Small Text", reqd: 1,
                        description: "Ghi số giấy tờ, biên bản, nguồn đối chiếu hoặc người cung cấp thông tin."},
                    {fieldname: "evidence_file", label: "Tệp minh chứng riêng tư (nếu có)", fieldtype: "Attach",
                        description: "Tải lên tệp ở chế độ riêng tư bằng tài khoản của bạn."},
                );
                const dialog = new frappe.ui.Dialog({title: "Kết luận hồ sơ xác minh", size: "large", fields,
                    primary_action_label: "Lưu kết luận", primary_action: async values => {
                        await frappe.call({method: "social_welfare.verification.complete_verification", args: {name: frm.doc.name, ...values}, freeze: true});
                        dialog.hide();
                        frappe.show_alert({message: "Đã lưu kết luận xác minh.", indicator: "green"});
                        frm.reload_doc();
                    },
                });
                dialog.$wrapper.addClass("ward-grouped-dialog");
                dialog.show();
            },
        }] : [];
        if (closed && assessment && frm.doc.conclusion === "CONFIRMED") {
            if (frm.doc.classification_record) {
                actions.push({label: "Xem kỳ phân loại đã ghi nhận", kind: "secondary",
                    onClick: () => frappe.set_route("Form", "Household Classification", frm.doc.classification_record)});
            } else if (frappe.model.can_create("Household Classification")) {
                actions.push({label: "Ghi nhận kỳ phân loại", kind: "primary", onClick: () => {
                    frappe.new_doc("Household Classification", {
                        household: assessment.household, period: assessment.period,
                        classification: frm.doc.verified_value, verification_case: frm.doc.name,
                        classification_standard: assessment.standard_label, basis: frm.doc.name + " — " + frm.doc.basis,
                    });
                }});
            }
        }
        wardUI.mountActions(frm, actions, closed && assessment
            ? "Kỳ phân loại chỉ có hiệu lực sau khi được ghi nhận với đầy đủ ngày hiệu lực."
            : "Kết luận cần nêu rõ nội dung và căn cứ; sau khi lưu sẽ không sửa trực tiếp.");
    },
});
