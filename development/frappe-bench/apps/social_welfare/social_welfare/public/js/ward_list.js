(() => {
    const layouts = {
        "Household": {
            title: "Hộ gia đình",
            subjectLabel: "Mã hộ gia đình",
            hideNameFilter: true,
            columns: ["head_name", "residential_group", "member_count"],
        },
        "Citizen": {
            title: "Công dân",
            columns: ["citizen_code", "household", "relationship"],
        },
        "Residential Group": {
            title: "Tổ dân phố",
            columns: ["group_code", "is_active"],
        },
        "Household Classification": {
            title: "Lịch sử phân loại hộ (nghèo / cận nghèo)",
            columns: ["household", "classification", "period", "valid_from"],
        },
        "Target Group": {
            title: "Nhóm đối tượng",
            columns: ["beneficiary_type", "is_active"],
        },
        "Target Group Assignment": {
            title: "Phân loại đối tượng",
            columns: ["citizen", "household", "target_group", "status"],
        },
        "Support Program": {
            title: "Chương trình hỗ trợ",
            columns: ["code", "beneficiary_type", "screening_status", "active"],
        },
        "Eligibility Run": {
            title: "Lần rà soát",
            columns: ["support_program", "cutoff_date", "status"],
        },
        "Eligibility Result": {
            title: "Kết quả rà soát",
            columns: ["eligibility_run", "household", "citizen", "result_status"],
        },
        "Verification Case": {
            title: "Hồ sơ xác minh",
            columns: ["household", "citizen", "question_type", "status"],
        },
        "Verification History": {
            title: "Lịch sử xác minh",
            columns: ["verification_case", "event_type", "event_at", "event_by"],
        },
        "Approval Batch": {
            title: "Đợt trình duyệt",
            columns: ["support_program", "eligibility_run", "status"],
        },
        "Disbursement": {
            title: "Khoản chi",
            columns: ["household", "citizen", "amount", "status"],
        },
        "Policy": {
            title: "Chính sách",
            columns: ["policy_name", "policy_type", "is_active"],
        },
        "Policy Version": {
            title: "Phiên bản chính sách",
            columns: ["policy", "version_number", "effective_from", "status"],
        },
        "Policy Rule": {
            title: "Quy tắc xét duyệt",
            columns: ["rule_name", "policy_version", "beneficiary_type"],
        },
        "Support Application": {
            title: "Hồ sơ hỗ trợ",
            columns: ["program", "household", "citizen", "workflow_state"],
        },
    };

    function applyColumns(list, layout) {
        const hasSavedColumns = Boolean(list.list_view_settings?.fields);
        list.$page.toggleClass("ward-compact-list", !hasSavedColumns);
        if (hasSavedColumns) return;

        // Narrow native columns after Frappe has resolved the fields and permissions.
        const [subject, ...columns] = list.columns;
        const availableFields = new Map(
            columns
                .filter((column) => column.type === "Field")
                .map((column) => [column.df.fieldname, column])
        );
        const orderedFields = layout.columns.map((fieldname) => availableFields.get(fieldname)).filter(Boolean);
        const tagColumn = columns.find((column) => column.type === "Tag");
        const statusColumn = columns.find((column) => column.type === "Status");
        const workflow = frappe.workflow.workflows[list.doctype];
        const nativeWorkflowIndicator =
            statusColumn && workflow && !workflow.override_status ? list.workflow_state_fieldname : null;
        const subjectColumn = layout.subjectLabel
            ? { ...subject, df: { ...subject.df, label: layout.subjectLabel } }
            : subject;

        list.columns = [
            subjectColumn,
            tagColumn,
            ...orderedFields.filter((column) => column.df.fieldname !== nativeWorkflowIndicator),
            statusColumn,
        ].filter(Boolean);
    }

    function renameCreateButton(list) {
        const button = list.page.btn_primary;
        if (!list.can_create || frappe.boot.read_only || button.hasClass("hide")) return;

        // Frappe adds a separate text node for the create label on mobile.
        button.contents().filter((_, node) => node.nodeType === Node.TEXT_NODE).remove();
        button.find("span.hidden-xs").removeClass("hidden-xs").text("Thêm mới");
        button.attr("aria-label", "Thêm mới");
    }

    function decorateList(list, layout) {
        if (list.view_name !== "List" || frappe.router.doctype_layout) return;

        list.$page.addClass("ward-clean-list");
        list.page_title = layout.title;
        list.set_title();

        const setupColumns = list.setup_columns.bind(list);
        list.setup_columns = () => {
            setupColumns();
            applyColumns(list, layout);
        };
        applyColumns(list, layout);
        list.render_header(true);

        const setPrimaryAction = list.set_primary_action.bind(list);
        list.set_primary_action = () => {
            setPrimaryAction();
            renameCreateButton(list);
        };
        renameCreateButton(list);
    }

    // Metadata can load from a form or a link before the list is opened.
    for (const [doctype, layout] of Object.entries(layouts)) {
        const settings = frappe.listview_settings[doctype] ||= {};
        if (settings.wardCleanList) continue;
        settings.wardCleanList = true;

        if (layout.hideNameFilter) {
            settings.hide_name_filter = true;
        }

        const onload = settings.onload;
        settings.onload = function (list) {
            onload?.call(this, list);
            decorateList(list, layout);
        };

        const refresh = settings.refresh;
        settings.refresh = function (list) {
            refresh?.call(this, list);
            if (list.page_name === frappe.get_route_str() && list.$page.hasClass("ward-clean-list")) {
                list.set_title();
            }
        };
    }
})();
