frappe.ui.form.on("Policy Version", {
    refresh(frm) {
        const canChangeStatus = frappe.session.user === "Administrator" ||
            frappe.user_roles.includes("Social Welfare Manager");
        frm.set_df_property("status", "read_only", !canChangeStatus);
    },
});
