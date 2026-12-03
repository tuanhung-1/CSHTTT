frappe.ui.form.on("Target Group Assignment", {
    refresh(frm) {
        frm.disable_form();
        frm.set_intro("Hệ thống ghi nhận nhóm đối tượng sau khi người xác minh lưu kết luận có căn cứ.", "blue");
        if (frm.is_new()) return;
        if (frm.doc.status === "ACTIVE" && (frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Manager"))) {
            frm.add_custom_button("Hủy hiệu lực", () => frappe.prompt({fieldname: "reason", fieldtype: "Small Text", label: "Lý do hủy", reqd: 1}, async values => {
                await frappe.call({method: "social_welfare.api.void_target_group_assignment", args: {name: frm.doc.name, reason: values.reason}});
                frm.reload_doc();
            }, "Hủy hiệu lực nhóm đối tượng", "Xác nhận"));
        }
    },
});
