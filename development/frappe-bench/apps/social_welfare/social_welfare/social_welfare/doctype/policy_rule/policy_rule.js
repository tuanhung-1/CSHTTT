frappe.ui.form.on("Policy Rule", {
    setup(frm) {
        frm.set_query("target_groups", () => wardUI.targetGroupQuery(frm.doc.beneficiary_type));
        frm.set_query("residential_groups", () => ({filters: {is_active: 1}}));
    },
    onload(frm) {
        // Frappe lists only 10 link options by default; there are 50+ residential groups to choose from.
        for (const fieldname of ["target_groups", "residential_groups"]) {
            const control = frm.fields_dict[fieldname];
            if (!control || control._wardFullList) continue;
            control._wardFullList = true;
            const getSearchArgs = control.get_search_args.bind(control);
            control.get_search_args = txt => {
                const args = getSearchArgs(txt);
                if (args) args.page_length = 100;
                return args;
            };
        }
    },
    async refresh(frm) {
        wardUI.localizeForm(frm);
        await frm.trigger("fill_beneficiary_from_policy");
        frm.trigger("toggle_conditions");
    },
    async policy_version(frm) {
        await frm.trigger("fill_beneficiary_from_policy");
    },
    beneficiary_type(frm) {
        // Groups belong to one kind of beneficiary, so a changed choice clears them.
        frm.clear_table("target_groups");
        frm.refresh_field("target_groups");
        if (frm.doc.beneficiary_type !== "Citizen") {
            frm.set_value({age_operator: "", age_from: 0, age_to: 0});
        }
        frm.trigger("toggle_conditions");
    },
    age_operator(frm) {
        if (frm.doc.age_operator !== "BETWEEN") frm.set_value("age_to", 0);
        frm.trigger("toggle_conditions");
    },
    async fill_beneficiary_from_policy(frm) {
        // A policy for one kind of beneficiary fixes the choice; a policy for both leaves it open.
        if (!frm.doc.policy_version) return;
        const version = await frappe.db.get_value("Policy Version", frm.doc.policy_version, "policy");
        if (!version.message?.policy) return;
        const policy = await frappe.db.get_value("Policy", version.message.policy, "policy_type");
        const type = policy.message?.policy_type;
        if (type === "Citizen" || type === "Household") {
            if (frm.doc.beneficiary_type !== type) await frm.set_value("beneficiary_type", type);
            frm.set_df_property("beneficiary_type", "read_only", 1);
        } else {
            frm.set_df_property("beneficiary_type", "read_only", 0);
        }
        frm.trigger("toggle_conditions");
    },
    toggle_conditions(frm) {
        const type = frm.doc.beneficiary_type;
        const labels = {
            target_groups: type === "Household" ? "Nhóm hộ gia đình" : "Nhóm cư dân",
            residential_groups: "Tổ dân phố",
        };
        for (const [fieldname, label] of Object.entries(labels)) frm.set_df_property(fieldname, "label", label);
        frm.set_df_property("age_from", "label", frm.doc.age_operator === "BETWEEN" ? "Từ tuổi" : "Tuổi");
        const showAge = type === "Citizen";
        frm.toggle_display("age_section", showAge);
        frm.toggle_display("age_operator", showAge);
        for (const fieldname of ["target_group_section", "target_groups", "residency_section", "residential_groups"]) {
            frm.toggle_display(fieldname, Boolean(type));
        }
        frm.toggle_display("age_from", showAge && Boolean(frm.doc.age_operator));
        frm.toggle_display("age_to", showAge && frm.doc.age_operator === "BETWEEN");
        frm.toggle_reqd("age_from", showAge && Boolean(frm.doc.age_operator));
        frm.toggle_reqd("age_to", showAge && frm.doc.age_operator === "BETWEEN");
    },
});
