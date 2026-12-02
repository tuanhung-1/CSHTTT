frappe.ui.form.on("Verification Case", {
    refresh(frm) {
        if (frm.is_new()) {
            wardUI.mountActions(frm, []);
            return;
        }
        const e = wardUI.escape;
        const subject = frm.doc.citizen || frm.doc.household;
        const closed = frm.doc.status === "COMPLETED";
        frm.fields_dict.ward_case_summary.$wrapper.html(wardUI.overview({
            eyebrow: "Hồ sơ xác minh",
            title: frm.doc.name,
            statusValue: frm.doc.status,
            description: closed
                ? "Kết luận đã được lưu. Cán bộ dùng kết luận để cập nhật dữ liệu nguồn hoặc gán nhóm trước khi rà soát lại."
                : "Đối chiếu hồ sơ gốc trước khi ghi kết luận và căn cứ.",
            meta: [
                {label: wardUI.label(frm.doc.beneficiary_type) || "Đối tượng", value: subject},
                {label: "Nội dung cần xác minh", value: [wardUI.label(frm.doc.question_type), frm.doc.target_group].filter(Boolean).join(" · ")},
                {label: "Ngày cần xác minh", value: frm.doc.fact_date ? frappe.datetime.str_to_user(frm.doc.fact_date) : "—"},
                {label: "Người được giao", value: frm.doc.assigned_reviewer},
            ],
        }) + `<div class="ward-related"><div><strong>Hồ sơ liên quan</strong><span>Đối tượng và kết quả rà soát đã phát sinh yêu cầu.</span></div>
            <button type="button" class="btn btn-default ward-open-subject">Mở ${e(wardUI.label(frm.doc.beneficiary_type))} →</button>
            ${frm.doc.eligibility_result ? '<button type="button" class="btn btn-default ward-open-result">Xem kết quả gốc →</button>' : ""}</div>`);
        frm.fields_dict.ward_case_summary.$wrapper.find(".ward-open-subject").on("click", () => frappe.set_route("Form", frm.doc.beneficiary_type, subject));
        frm.fields_dict.ward_case_summary.$wrapper.find(".ward-open-result").on("click", () => frappe.set_route("Form", "Eligibility Result", frm.doc.eligibility_result));
        const reviewer = frappe.session.user === "Administrator" ||
            (frappe.user_roles.includes("Social Welfare Reviewer") && frm.doc.assigned_reviewer === frappe.session.user);
        wardUI.mountActions(frm, !closed && reviewer ? [{
            label: "Ghi kết luận xác minh", kind: "primary", onClick: () => {
                const fields = [
                    {fieldname: "verification_outcome_section", label: "Kết quả đối chiếu", fieldtype: "Section Break"},
                    {fieldname: "conclusion", label: "Kết luận", fieldtype: "Select", reqd: 1,
                        options: [{value: "CONFIRMED", label: "Xác nhận có căn cứ"}, {value: "NOT_CONFIRMED", label: "Xác nhận không thuộc / không đúng"}, {value: "INSUFFICIENT", label: "Chưa đủ căn cứ"}]},
                    {fieldname: "verification_scope_column", fieldtype: "Column Break"},
                ];
                if (frm.doc.question_type === "TARGET_GROUP") fields.push(
                    {fieldname: "verified_from", label: "Nhóm được xác minh từ ngày", fieldtype: "Date", default: frm.doc.fact_date},
                    {fieldname: "verified_to", label: "Nhóm được xác minh đến ngày", fieldtype: "Date",
                        description: "Chỉ ghi đến ngày có căn cứ xác nhận; ngày này phải bao gồm ngày cần xác minh."},
                );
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
                        frm.reload_doc();
                    },
                });
                dialog.$wrapper.addClass("ward-grouped-dialog");
                dialog.show();
            },
        }] : [], "Kết luận cần nêu rõ nội dung và căn cứ; sau khi lưu sẽ không sửa trực tiếp.");
    },
});
