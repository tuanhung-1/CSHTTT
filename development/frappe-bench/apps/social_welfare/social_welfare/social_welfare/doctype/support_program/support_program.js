frappe.ui.form.on("Support Program", {
    setup(frm) {
        frm.set_query("target_group_ref", () => wardUI.targetGroupQuery(frm.doc.beneficiary_type));
    },
    refresh(frm) {
        const individual = frm.doc.beneficiary_type === "Citizen";
        frm.toggle_display("target_group_ref", individual);
        frm.toggle_display("target_group", !individual);
        const officer = frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Officer");
        const ready = !frm.is_new() && Boolean(frm.doc.policy_version) && frm.doc.active && !frm.doc.is_archived;
        const audience = wardUI.label(frm.doc.beneficiary_type || "Household");
        const target = individual ? frm.doc.target_group_ref : wardUI.label(frm.doc.target_group);
        const blockers = [];
        if (!frm.doc.policy_version) blockers.push("chọn phiên bản chính sách trong mục Căn cứ rà soát");
        if (!frm.doc.active) blockers.push("bật Đang triển khai");
        if (frm.doc.is_archived) blockers.push("bỏ Đã lưu trữ nếu muốn tiếp tục chương trình");
        if (frm.is_new()) frm.set_intro("Lưu chương trình trước khi chạy rà soát.", "blue");
        else frm.set_intro("");
        const flow = frm.fields_dict.ward_flow_panel.$wrapper;
        const e = wardUI.escape;
        const render = (run, batch) => {
            const active = batch ? ({DRAFT: 2, RETURNED: 2, SUBMITTED: 3, APPROVED: 4, REJECTED: 3}[batch.status] ?? 2) : run ? 1 : 0;
            const description = batch
                ? `Lần rà soát mới nhất đã có đợt trình ${wardUI.label(batch.status).toLowerCase()}.`
                : run ? `Lần rà soát mới nhất ${wardUI.label(run.status).toLowerCase()}. Xem kết quả trước khi lập đợt trình.`
                    : "Chưa có lần rà soát nào. Cấu hình chương trình rồi chạy rà soát hàng loạt.";
            flow.html(wardUI.overview({active, eyebrow: "Chương trình hỗ trợ", title: frm.doc.program_name || "Chương trình mới", description,
                meta: [
                    {label: "Đối tượng", value: audience},
                    {label: "Phiên bản chính sách", value: frm.doc.policy_version || "Chưa chọn"},
                    {label: "Ngày chốt xét hưởng", value: frm.doc.cutoff_date ? frappe.datetime.str_to_user(frm.doc.cutoff_date) : "Chưa chọn"},
                    {label: "Nhóm áp dụng", value: target || "Theo quy tắc chính sách"},
                ]}) + `<div class="ward-related">
                <div><strong>Lần rà soát gần nhất</strong><span>${run ? `${e(run.name)} · ${e(wardUI.label(run.status))}` : "Chưa có lần rà soát"}</span></div>
                ${run ? '<button type="button" class="btn btn-default ward-open-run">Xem kết quả →</button>' : ""}
                ${batch ? `<button type="button" class="btn btn-default ward-open-batch">Đợt trình · ${e(batch.name)} →</button>` : ""}
            </div>`);
            flow.find(".ward-open-run").on("click", () => frappe.set_route("Form", "Eligibility Run", run.name));
            flow.find(".ward-open-batch").on("click", () => frappe.set_route("Form", "Approval Batch", batch.name));
        };
        render(null, null);
        if (!frm.is_new()) {
            const programName = frm.doc.name;
            frappe.db.get_list("Eligibility Run", {fields: ["name", "status"], filters: {support_program: programName}, order_by: "creation desc", limit: 1})
                .then(async runs => {
                    if (frm.doc.name !== programName || !runs?.length) return;
                    const batches = await frappe.db.get_list("Approval Batch", {fields: ["name", "status"], filters: {eligibility_run: runs[0].name}, order_by: "creation desc", limit: 1});
                    if (frm.doc.name === programName) render(runs[0], batches?.[0]);
                })
                .catch(() => { if (frm.doc.name === programName) render(null, null); });
        }
        wardUI.mountActions(frm, officer && !frm.is_new() ? [{
            label: "Chạy rà soát hàng loạt", kind: "primary", disabled: !ready,
            onClick: () => frm.trigger("confirm_screening"),
        }] : [], ready ? "Mỗi lần chạy lưu một bộ kết quả riêng theo ngày chốt." : `Hãy ${blockers.join(", ")} rồi lưu chương trình.`, {
            title: "Rà soát chương trình",
            warning: !ready,
        });
    },
    async confirm_screening(frm) {
        if (frm.is_dirty()) return frappe.msgprint("Hãy lưu chương trình trước khi rà soát.");
        const programName = frm.doc.name;
        const args = {program_name: programName};
        const {message: report} = await frappe.call({
            method: "social_welfare.eligibility.screening_preflight", args, freeze: true,
            freeze_message: "Đang kiểm tra hồ sơ cần xác minh…",
        });
        if (frm.doc.name !== programName) return;

        async function run() {
            if (frm.doc.name !== programName || frm.is_dirty()) {
                return frappe.msgprint("Hãy mở và lưu chương trình trước khi rà soát.");
            }
            const {message: name} = await frappe.call({
                method: "social_welfare.eligibility.screen_program", args, freeze: true,
                freeze_message: "Đang rà soát đối tượng…",
            });
            frappe.set_route("Form", "Eligibility Run", name);
        }

        const rows = report.warnings;
        if (!rows.length) {
            frappe.confirm("Chạy rà soát và lưu một lần kết quả mới cho chương trình này?", run);
            return;
        }

        const e = wardUI.escape;
        const reviewedCount = rows.filter(row => row.pending.length).length;
        const missingCount = rows.filter(row => row.missing.length).length;
        const cutoff = frappe.datetime.str_to_user(report.cutoff_date);
        const route = report.beneficiary_type === "Citizen" ? "citizen" : "household";
        const rowHtml = rows.map(row => {
            const pending = row.pending.map(item => `<li>
                <a href="/desk/verification-case/${encodeURIComponent(item.name)}">${e(item.name)}</a>
                · ${e(item.condition)} · ${e(wardUI.label(item.status))}
                <small>Ngày dữ liệu ${e(frappe.datetime.str_to_user(item.fact_date))}</small>
            </li>`).join("");
            const household = route === "citizen" && row.household
                ? `<br><small>Hộ <a href="/desk/household/${encodeURIComponent(row.household)}">${e(row.household)}</a></small>`
                : "";
            return `<tr>
                <td><a href="/desk/${route}/${encodeURIComponent(row.name)}">${e(row.name)}</a>
                ${row.label ? `<br><small>${e(row.label)}</small>` : ""}${household}</td>
                <td>${pending ? `<ul class="mb-0 pl-3">${pending}</ul>` : "—"}</td>
                <td>${row.missing.map(e).join("<br>") || "—"}</td>
            </tr>`;
        }).join("");

        const dialog = new frappe.ui.Dialog({
            title: "Kiểm tra hồ sơ trước khi rà soát",
            size: "large",
            fields: [{fieldname: "preflight_report", fieldtype: "HTML", options: `
                <p><strong>${rows.length} hồ sơ cần xem lại</strong> tại ngày chốt ${e(cutoff)}.
                Có ${reviewedCount} hồ sơ đang có yêu cầu xác minh và ${missingCount} hồ sơ còn thiếu căn cứ.
                Một hồ sơ có thể có cả hai.</p>
                <p>Bạn có thể mở hồ sơ để đối chiếu hoặc tiếp tục chạy rà soát.</p>
                <details>
                    <summary class="mb-3">Xem hồ sơ cần xác minh</summary>
                    <div class="table-responsive" style="max-height: 50vh; overflow-y: auto">
                        <table class="table ward-results-table">
                            <thead><tr><th scope="col">Đối tượng</th><th scope="col">Yêu cầu đang xử lý</th><th scope="col">Căn cứ còn thiếu</th></tr></thead>
                            <tbody>${rowHtml}</tbody>
                        </table>
                    </div>
                </details>`}],
            primary_action_label: "Tiếp tục rà soát",
            primary_action: async () => {
                const button = dialog.get_primary_btn();
                button.prop("disabled", true);
                try {
                    await run();
                    dialog.hide();
                } finally {
                    button.prop("disabled", false);
                }
            },
            secondary_action_label: "Quay lại",
            secondary_action: () => dialog.hide(),
        });
        dialog.show();
    },
    beneficiary_type(frm) {
        frm.set_value("target_group_ref", null);
        frm.set_value("target_group", null);
        frm.trigger("refresh");
    },
});
