frappe.listview_settings["Policy Rule"] = {
    add_fields: ["condition_type"],
    formatters: {
        condition_type: value => frappe.utils.escape_html(wardUI.label(value)),
        operator: (value, _df, doc) => frappe.utils.escape_html(wardUI.ruleOperator(value, doc?.condition_type)),
        missing_behavior: value => frappe.utils.escape_html(wardUI.label(value)),
    },
};
