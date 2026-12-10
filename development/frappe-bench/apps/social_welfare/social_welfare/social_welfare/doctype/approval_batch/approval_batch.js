function render_ward_batch_summary(frm) {
    const items = frm.doc.items || [];
    const chosen = items.filter(item => item.selection_status === "SELECTED");
    const removed = items.filter(item => item.selection_status === "REMOVED");
    const amount = chosen.reduce((sum, item) => sum + Number(item.proposed_amount || 0), 0);
    const program = frm.doc.support_program;
    const active = {DRAFT: 2, RETURNED: 2, SUBMITTED: 3, APPROVED: 4, REJECTED: 3}[frm.doc.status] ?? 2;
    const descriptions = {
        DRAFT: "Kiểm tra danh sách và kinh phí. Lưu thay đổi rồi trình lãnh đạo.",
        RETURNED: "Lãnh đạo yêu cầu bổ sung. Đọc ý kiến, đưa về nháp, sửa và trình lại.",
        SUBMITTED: "Danh sách đã khóa để lãnh đạo xem và quyết định cả đợt.",
        APPROVED: "Đợt đã được phê duyệt. Cán bộ tài chính theo dõi chi trả của đợt.",
        REJECTED: "Đợt đã bị từ chối. Xem ý kiến quyết định bên dưới.",
    };
    frm.fields_dict.ward_flow_panel.$wrapper.html(wardUI.overview({
        active, eyebrow: "Đợt trình duyệt", title: frm.is_new() ? "Đợt trình mới" : frm.doc.name,
        statusValue: frm.doc.status || "DRAFT",
        description: descriptions[frm.doc.status] || "Kiểm tra thông tin của đợt trình.",
        meta: [
            {label: "Chương trình", value: program || "Chưa chọn",
                href: program && frappe.model.can_read("Support Program") ? `/desk/support-program/${encodeURIComponent(program)}` : null},
            {label: "Lần rà soát", value: frm.doc.eligibility_run || "Chưa chọn"},
            ...(frm.doc.submitted_by ? [{label: "Cán bộ trình", value: frm.doc.submitted_by}] : []),
        ],
    }) + `<div class="ward-summary-grid">
        ${wardUI.metric("Đối tượng đề xuất", chosen.length)}
        ${wardUI.metric("Đã loại khỏi đợt", removed.length)}
        ${wardUI.metric("Tổng tiền đề xuất", `${amount.toLocaleString("vi-VN")} ₫`)}
    </div>`);
    const note = frm.doc.decision_note ? `<div class="ward-decision-note"><strong>Ý kiến của lãnh đạo</strong><p>${wardUI.escape(frm.doc.decision_note)}</p></div>` : "";
    const incomplete = removed.filter(item => !item.change_reason).length;
    frm.fields_dict.ward_batch_summary.$wrapper.html(`${note}
    ${incomplete ? `<p class="ward-help-note ward-help-warning">${incomplete} dòng đã loại chưa có lý do thay đổi. Hãy bổ sung trước khi lưu.</p>` : ""}
    <p class="ward-help-note">Mở mã <strong>Kết quả rà soát</strong> trong danh sách đề xuất để xem căn cứ của từng đối tượng.</p>
    <div class="ward-related"><div><strong>Căn cứ của đợt trình</strong><span>Mở lần rà soát để xem toàn bộ đối tượng và lý do xét.</span></div>
        ${frm.doc.eligibility_run ? '<button type="button" class="btn btn-default ward-open-source-run">Xem lần rà soát →</button>' : ""}</div>`);
    frm.fields_dict.ward_batch_summary.$wrapper.find(".ward-open-source-run").on("click", () => frappe.set_route("Form", "Eligibility Run", frm.doc.eligibility_run));
}

frappe.ui.form.on("Approval Batch", {
    async refresh(frm) {
        frm.fields_dict.items?.grid.update_docfield_property("selection_status", "options", [
            {value: "SELECTED", label: "Được chọn"},
            {value: "REMOVED", label: "Đã loại khỏi đợt"},
        ]);
        render_ward_batch_summary(frm);
        if (frm.is_new()) {
            wardUI.mountActions(frm, []);
            return;
        }
        const officer = frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Officer");
        const leader = frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Manager");
        const finance = frappe.session.user !== "Administrator" && frappe.user_roles.includes("Social Welfare Finance");
        if (frm.doc.status === "APPROVED" && finance) {
            const batchName = frm.doc.name;
            const count = await frappe.db.count("Disbursement", {filters: {approval_batch: batchName, status: "PENDING"}});
            if (frm.doc.name !== batchName || frm.doc.status !== "APPROVED") return;
            wardUI.mountActions(frm, [{
                label: "Xác nhận đã chi hàng loạt", kind: "primary", disabled: !count,
                onClick: () => frappe.prompt([
                    {fieldname: "payment_note", fieldtype: "Small Text", label: "Ghi chú xác nhận chi", reqd: 1},
                    {fieldname: "receipt_file", fieldtype: "Attach", label: "Tệp biên nhận chung"},
                ], async ({payment_note, receipt_file}) => {
                    const {message: confirmed} = await frappe.call({
                        method: "social_welfare.bulk.confirm_batch_disbursements",
                        args: {name: batchName, payment_note, receipt_file},
                        freeze: true,
                    });
                    frappe.show_alert({
                        message: confirmed ? `Đã xác nhận chi cho ${confirmed} khoản.` : "Đợt này không còn khoản chờ chi.",
                        indicator: confirmed ? "green" : "blue",
                    });
                    frm.reload_doc();
                }, "Xác nhận đã chi hàng loạt", "Xác nhận"),
            }], count
                ? `Có ${count} khoản chờ chi. Chỉ xác nhận sau khi đã chi cho toàn bộ các khoản đang chờ.`
                : "Đợt này không còn khoản chờ chi.", {title: "Xác nhận chi trả"});
            return;
        }
        const actions = [];
        if (frm.doc.status === "DRAFT" && officer) actions.push({
            label: "Trình lãnh đạo", kind: "primary", onClick: async () => {
                if (frm.is_dirty()) return frappe.msgprint("Hãy lưu các thay đổi trong danh sách trước khi trình.");
                await frappe.call({method: "social_welfare.bulk.submit_batch", args: {name: frm.doc.name}});
                frm.reload_doc();
            },
        });
        if (frm.doc.status === "RETURNED" && officer) actions.push({
            label: "Đưa về bản nháp", kind: "primary", onClick: async () => {
                await frappe.call({method: "social_welfare.bulk.reset_batch", args: {name: frm.doc.name}});
                frm.reload_doc();
            },
        });
        if (frm.doc.status === "SUBMITTED" && leader) {
            for (const [label, decision, kind] of [["Phê duyệt đợt", "APPROVED", "primary"], ["Yêu cầu bổ sung", "RETURNED", "secondary"], ["Từ chối đợt", "REJECTED", "danger"]]) {
                actions.push({label, kind, onClick: () => frappe.prompt({fieldname: "note", fieldtype: "Small Text", label: "Ý kiến quyết định", reqd: 1}, async values => {
                    await frappe.call({method: "social_welfare.bulk.decide_batch", args: {name: frm.doc.name, decision, note: values.note}});
                    frm.reload_doc();
                }, label, "Xác nhận")});
            }
        }
        wardUI.mountActions(frm, actions, {
            DRAFT: "Kiểm tra danh sách và lưu mọi thay đổi trước khi trình.",
            SUBMITTED: "Đối chiếu danh sách và kinh phí. Cần ghi ý kiến khi xác nhận quyết định.",
            RETURNED: "Đưa về nháp để bổ sung danh sách và trình lại.",
        }[frm.doc.status], {
            title: frm.doc.status === "SUBMITTED" ? "Quyết định cho cả đợt" : "Xử lý đợt trình",
        });
    },
    support_program(frm) { render_ward_batch_summary(frm); },
    items_add(frm) { render_ward_batch_summary(frm); },
    items_remove(frm) { render_ward_batch_summary(frm); },
});

frappe.ui.form.on("Approval Batch Item", {
    selection_status(frm) { render_ward_batch_summary(frm); },
    proposed_amount(frm) { render_ward_batch_summary(frm); },
    change_reason(frm) { render_ward_batch_summary(frm); },
});
