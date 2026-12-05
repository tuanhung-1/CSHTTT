frappe.listview_settings["Policy Rule"] = {
    add_fields: ["beneficiary_type"],
    formatters: {
        beneficiary_type: value => frappe.utils.escape_html(wardUI.ruleBeneficiary(value)),
        missing_behavior: value => frappe.utils.escape_html(wardUI.label(value)),
    },
};
