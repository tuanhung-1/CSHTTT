frappe.ui.form.on("Policy Rule", {
    refresh(frm) {
        frm.trigger("show_target_group_picker");
    },
    condition_type(frm) {
        wardUI.localizeForm(frm);
        frm.trigger("show_target_group_picker");
    },
    operator(frm) {
        frm.trigger("show_target_group_picker");
    },
    policy_version(frm) {
        frm.trigger("show_target_group_picker");
    },
    show_target_group_picker(frm) {
        const label = "Chọn nhóm đối tượng";
        frm.remove_custom_button(label);
        if (!frm.doc.policy_version || frm.doc.condition_type !== "TARGET_GROUP" ||
            !["EQ", "IN"].includes(frm.doc.operator) || !frappe.model.can_write("Policy Rule")) return;

        frm.add_custom_button(label, async () => {
            const version = await frappe.db.get_value("Policy Version", frm.doc.policy_version, ["policy", "status"]);
            if (version.message?.status !== "DRAFT") {
                frappe.msgprint("Chỉ chọn nhóm khi phiên bản chính sách ở trạng thái Nháp.");
                return;
            }
            const policy = await frappe.db.get_value("Policy", version.message.policy, "policy_type");
            const beneficiaryType = policy.message?.policy_type;
            const multiple = frm.doc.operator === "IN";
            const dialog = new frappe.ui.Dialog({
                title: label,
                fields: [multiple ? {
                    fieldname: "groups", label: "Nhóm áp dụng", fieldtype: "MultiSelectList", reqd: 1,
                    get_data: search => frappe.db.get_link_options("Target Group", search, wardUI.targetGroupQuery(beneficiaryType).filters),
                } : {
                    fieldname: "groups", label: "Nhóm áp dụng", fieldtype: "Link", options: "Target Group", reqd: 1, only_select: 1,
                    get_query: () => wardUI.targetGroupQuery(beneficiaryType),
                }],
                primary_action_label: "Áp dụng",
                primary_action: async ({groups}) => {
                    await frm.set_value("expected_value", Array.isArray(groups) ? groups.join(",") : groups);
                    dialog.hide();
                },
            });
            dialog.show();
        });
    },
});
