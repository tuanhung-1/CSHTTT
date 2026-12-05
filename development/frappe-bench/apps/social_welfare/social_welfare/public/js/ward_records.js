(() => {
    const {label, overview} = wardUI;
    const date = value => value ? frappe.datetime.str_to_user(value) : "—";
    const activeLabel = value => Number(value) ? "Đang áp dụng" : "Ngừng áp dụng";
    const archivedLabel = value => Number(value) ? "Đã lưu trữ" : "";
    const field = (label, value) => ({label, value});
    const assignmentStatus = doc => {
        if (doc.status === "VOID") return "VOID";
        if (!doc.valid_from || !doc.valid_to) return "Chưa rõ hiệu lực";
        const today = frappe.datetime.get_today();
        if (doc.valid_from > today) return "Chưa đến hiệu lực";
        return doc.valid_to < today ? "Hết hiệu lực" : "Đang hiệu lực";
    };

    const records = {
        "Household": {
            label: "Hộ gia đình",
            deferHistory: true,
            summary: doc => ({
                title: doc.head_name,
                statusValue: archivedLabel(doc.is_archived),
                meta: [field("Mã hộ gia đình", doc.household_code || doc.name),
                    field("Tổ dân phố", doc.residential_group), field("Số thành viên", doc.member_count)],
            }),
        },
        "Citizen": {
            label: "Công dân",
            deferHistory: true,
            summary: doc => ({
                title: doc.full_name,
                statusValue: archivedLabel(doc.is_archived),
                meta: [field("Mã công dân", doc.citizen_code || doc.name), field("Hộ gia đình", doc.household),
                    field("Quan hệ với chủ hộ", label(doc.relationship))],
            }),
        },
        "Household Classification": {
            label: "Lịch sử phân loại hộ (nghèo / cận nghèo)",
            newTitle: "Thêm kỳ phân loại",
            summary: doc => ({
                title: doc.period,
                statusValue: Number(doc.is_void) ? "VOID" : Number(doc.is_legacy) ? "Dữ liệu cũ" : "",
                meta: [field("Hộ gia đình", doc.household), field("Phân loại", label(doc.classification)),
                    field("Hiệu lực từ", date(doc.valid_from)), field("Hiệu lực đến", date(doc.valid_to))],
            }),
        },
        "Target Group": {
            label: "Nhóm đối tượng",
            summary: doc => ({
                title: doc.group_name, statusValue: activeLabel(doc.is_active),
                meta: [field("Mã nhóm", doc.group_code || doc.name)],
            }),
        },
        "Target Group Assignment": {
            label: "Phân loại đối tượng",
            newTitle: "Gán nhóm đối tượng",
            summary: doc => ({
                title: doc.target_group,
                statusValue: assignmentStatus(doc),
                meta: [doc.citizen ? field("Công dân", doc.citizen) : field("Hộ gia đình", doc.household),
                    field("Nguồn gán", doc.verification_case ? "Đã xác minh" : "Dữ liệu cũ"),
                    field("Hồ sơ xác minh", doc.verification_case),
                    field("Hiệu lực từ", date(doc.valid_from)), field("Hiệu lực đến", date(doc.valid_to))],
            }),
        },
        "Policy": {
            label: "Chính sách",
            summary: doc => ({
                title: doc.policy_name, statusValue: activeLabel(doc.is_active),
                meta: [field("Mã chính sách", doc.policy_code || doc.name), field("Đối tượng", label(doc.policy_type))],
            }),
        },
        "Policy Version": {
            label: "Phiên bản chính sách",
            summary: doc => ({
                title: doc.version_number ? `Phiên bản ${doc.version_number}` : doc.name,
                statusValue: doc.status,
                meta: [field("Chính sách", doc.policy), field("Hiệu lực từ", date(doc.effective_from)),
                    field("Hiệu lực đến", date(doc.effective_to))],
            }),
        },
        "Policy Rule": {
            label: "Quy tắc xét duyệt",
            summary: doc => ({
                title: doc.rule_name,
                meta: [field("Phiên bản chính sách", doc.policy_version), field("Hỗ trợ cho", wardUI.ruleBeneficiary(doc.beneficiary_type)),
                    field("Khi thiếu dữ liệu", label(doc.missing_behavior))],
            }),
        },
        "Support Application": {
            label: "Hồ sơ hỗ trợ đơn lẻ",
            summary: doc => ({
                title: doc.application_code || doc.name,
                statusValue: doc.workflow_state,
                meta: [doc.beneficiary_type === "Citizen" ? field("Công dân", doc.citizen) : field("Hộ gia đình", doc.household),
                    field("Chương trình hỗ trợ", doc.program), field("Ngày hồ sơ", date(doc.application_date))],
            }),
        },
    };

    function renderRecord(frm, record) {
        const layout = frm.layout?.wrapper;
        if (!layout?.length) return;

        const isNew = frm.is_new();
        $(frm.wrapper)
            .addClass("ward-form ward-record-form ward-grouped-form")
            .toggleClass("ward-resident-new", Boolean(record.deferHistory && isNew));
        let header = layout.children(".ward-record-overview");
        if (!header.length) header = $('<div class="ward-record-overview"></div>').prependTo(layout);
        const details = isNew ? {title: record.newTitle || `Thêm ${record.label.toLowerCase()}`} : record.summary(frm.doc);
        header.html(overview({...details, eyebrow: record.label, title: details.title || frm.doc.name}));
    }

    $(document).on("form-refresh.ward-records", (_event, frm) => {
        if (frm && Object.hasOwn(records, frm.doctype)) renderRecord(frm, records[frm.doctype]);
    });
})();
