window.wardTargets = {
    render(frm, beneficiaryType) {
        const field = frm.fields_dict.target_group_history;
        if (!field) return;
        if (frm.is_new()) {
            field.$wrapper.html('<p class="text-muted">Lưu hồ sơ trước khi gửi xác minh nhóm đối tượng.</p>');
            return;
        }
        if (!frappe.model.can_read("Target Group Assignment")) {
            frm.toggle_display("target_group_section", false);
            return;
        }
        const canRequest = frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Officer");
        frappe.call({method: "social_welfare.api.target_group_history", args: {beneficiary_type: beneficiaryType, name: frm.doc.name}})
            .then(({message: rows}) => {
                const e = frappe.utils.escape_html;
                field.$wrapper.html(`${canRequest ? '<div class="ward-target-actions"><button type="button" class="btn btn-primary ward-request-target">Gửi xác minh nhóm</button></div>' : ""}${rows.length ? `<div class="table-responsive ward-results"><table class="table ward-results-table">
                    <thead><tr><th scope="col">Nhóm đối tượng</th><th scope="col">Hiệu lực</th><th scope="col">Nguồn gán</th><th scope="col">Trạng thái</th></tr></thead><tbody>
                    ${rows.map(row => `<tr><td><a href="/desk/target-group-assignment/${encodeURIComponent(row.name)}">${e(row.target_group_name || row.target_group)}</a></td>
                    <td>${e(frappe.datetime.str_to_user(row.valid_from))} – ${e(frappe.datetime.str_to_user(row.valid_to))}</td>
                    <td>${row.verification_case ? `<a href="/desk/verification-case/${encodeURIComponent(row.verification_case)}">${e(row.source_label)}</a>` : e(row.source_label)}</td>
                    <td>${e(row.validity_label)}${row.void_reason ? `<br><small>${e(row.void_reason)}</small>` : ""}</td></tr>`).join("")}
                    </tbody></table></div>` : '<p class="text-muted">Chưa có nhóm đối tượng chính sách.</p>'}`);
                field.$wrapper.find(".ward-request-target").on("click", () => {
                    const isHousehold = beneficiaryType === "Household";
                    const subjectName = isHousehold ? frm.doc.head_name : frm.doc.full_name;
                    // Same layout as a Target Group Assignment. Only the subject that matches this form is shown:
                    // a household request hides the citizen field, a citizen request hides the household field.
                    const dialog = new frappe.ui.Dialog({title: "Yêu cầu xác minh nhóm đối tượng", size: "large", fields: [
                        {fieldname: "assignment_subject_section", label: "Đối tượng và hồ sơ xác minh", fieldtype: "Section Break"},
                        {fieldname: "target_group", label: "Nhóm đối tượng", fieldtype: "Link", options: "Target Group",
                            reqd: 1, only_select: 1, get_query: () => wardUI.targetGroupQuery(beneficiaryType)},
                        {fieldname: "subject", label: wardUI.label(beneficiaryType), fieldtype: "Data", read_only: 1},
                        {fieldname: "assignment_case_column", fieldtype: "Column Break"},
                        {fieldname: "verification_case", label: "Hồ sơ xác minh", fieldtype: "Data", read_only: 1,
                            description: "Hệ thống tạo hồ sơ khi bạn gửi vào hàng đợi."},
                        {fieldname: "status", label: "Trạng thái", fieldtype: "Data", read_only: 1},
                        {fieldname: "assignment_validity_section", label: "Hiệu lực và minh chứng", fieldtype: "Section Break"},
                        {fieldname: "valid_from", label: "Hiệu lực từ", fieldtype: "Date", reqd: 1, default: frappe.datetime.get_today()},
                        {fieldname: "valid_to", label: "Hiệu lực đến", fieldtype: "Date", reqd: 1,
                            description: "Khoảng hiệu lực phải bao gồm ngày hôm nay. Người xác minh có thể điều chỉnh khi kết luận."},
                        {fieldname: "assignment_evidence_column", fieldtype: "Column Break"},
                        {fieldname: "evidence_file", label: "Tệp minh chứng", fieldtype: "Attach",
                            description: "Tải lên ở chế độ riêng tư bằng tài khoản của bạn."},
                        {fieldname: "assignment_request_section", label: "Yêu cầu đối chiếu", fieldtype: "Section Break"},
                        {fieldname: "request_note", label: "Lý do và nội dung cần đối chiếu", fieldtype: "Small Text", reqd: 1},
                    ], primary_action_label: "Gửi vào hàng đợi", primary_action: async ({target_group, request_note, valid_from, valid_to, evidence_file}) => {
                        const {message: name} = await frappe.call({method: "social_welfare.verification.create_verification_request",
                            args: {beneficiary_type: beneficiaryType, beneficiary: frm.doc.name, question_type: "TARGET_GROUP", target_group, request_note,
                                proposed_from: valid_from, proposed_to: valid_to, evidence_file}, freeze: true});
                        dialog.hide();
                        frappe.set_route("Form", "Verification Case", name);
                    }});
                    dialog.$wrapper.addClass("ward-grouped-dialog");
                    dialog.get_field("target_group").$wrapper.addClass("ward-target-name-only");
                    dialog.set_value("subject", [frm.doc.name, subjectName].filter(Boolean).join(" · "));
                    dialog.set_value("verification_case", "Tự động tạo khi gửi");
                    dialog.set_value("status", "Chờ xác minh");
                    dialog.show();
                });
            });
    },
};
