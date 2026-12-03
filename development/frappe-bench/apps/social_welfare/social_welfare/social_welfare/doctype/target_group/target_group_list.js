frappe.listview_settings["Target Group"] = {
    formatters: {
        beneficiary_type: value => wardUI.label(value) || "Cần phân loại",
    },
};
