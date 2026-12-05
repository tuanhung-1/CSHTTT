frappe.ui.form.on("Verification Case", {
    refresh(frm) {
        if (frm.is_new()) {
            wardUI.mountActions(frm, []);
            return;
        }
        const e = wardUI.escape;
        const subject = frm.doc.citizen || frm.doc.household;
        const closed = frm.doc.status === "COMPLETED";
        const assigned = Boolean(frm.doc.assigned_reviewer);
        const assessment = frm.doc.classification_snapshot ? JSON.parse(frm.doc.classification_snapshot) : null;
        frm.fields_dict.ward_classification_assessment.$wrapper.html(assessment ? wardClassification.render(assessment) : "");
        let description = "Yêu cầu đang ở hàng đợi chung và sẽ được người xác minh nhận.";
        if (assigned) description = "Đối chiếu hồ sơ gốc trước khi ghi kết luận và căn cứ.";
        if (closed) description = frm.doc.result_assignment
            ? "Kết luận đã lưu và nhóm đối tượng đã được ghi nhận theo khoảng hiệu lực xác nhận."
            : "Kết luận và căn cứ đã được lưu trong hồ sơ xác minh.";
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
