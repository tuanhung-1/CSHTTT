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
                    const dialog = new frappe.ui.Dialog({title: "Yêu cầu xác minh nhóm đối tượng", fields: [
                        {fieldname: "subject", label: wardUI.label(beneficiaryType), fieldtype: "Data", read_only: 1},
                        {fieldname: "target_group", label: "Nhóm cần xác minh", fieldtype: "Link", options: "Target Group",
                            reqd: 1, only_select: 1, get_query: () => wardUI.targetGroupQuery(beneficiaryType)},
                        {fieldname: "request_note", label: "Lý do và nội dung cần đối chiếu", fieldtype: "Small Text", reqd: 1},
                    ], primary_action_label: "Gửi vào hàng đợi", primary_action: async ({target_group, request_note}) => {
                        const {message: name} = await frappe.call({method: "social_welfare.verification.create_verification_request",
                            args: {beneficiary_type: beneficiaryType, beneficiary: frm.doc.name, question_type: "TARGET_GROUP", target_group, request_note}, freeze: true});
                        dialog.hide();
                        frappe.set_route("Form", "Verification Case", name);
                    }});
                    dialog.set_value("subject", [frm.doc.name, subjectName].filter(Boolean).join(" · "));
                    dialog.show();
                });
            });
    },
};
