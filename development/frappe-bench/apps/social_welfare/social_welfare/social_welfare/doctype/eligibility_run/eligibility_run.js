frappe.ui.form.on("Eligibility Run", {
    refresh(frm) {
        const e = wardUI.escape;
        const runName = frm.doc.name;
        const saved = !frm.is_new();
        const officer = frappe.session.user === "Administrator" || frappe.user_roles.includes("Social Welfare Officer");
        const completed = frm.doc.status === "COMPLETED";
        const canCreate = saved && completed && officer;
        if (!frm.ward_run_view || frm.ward_run_view.name !== runName) {
            frm.ward_run_view = {name: runName, filter: "ALL", query: "", selected: new Set()};
        }
        const view = frm.ward_run_view;
        const load = view.load = Symbol();
        const isCurrent = () => frm.doc.name === runName && view.load === load;
        const {selected} = view;
        if (!canCreate) selected.clear();
        let resultsReady = false;

        frm.fields_dict.ward_flow_panel.$wrapper.html(wardUI.overview({
            active: 1, eyebrow: "Lần rà soát", title: saved ? runName : "Lần rà soát mới",
            statusValue: frm.doc.status || "QUEUED",
            description: "Kết quả phản ánh dữ liệu và quy tắc tại ngày chốt của lần rà soát.",
            meta: [
                {label: "Chương trình", value: frm.doc.support_program || "Chưa chọn"},
                {label: "Ngày chốt xét hưởng", value: frm.doc.cutoff_date ? frappe.datetime.str_to_user(frm.doc.cutoff_date) : "Chưa chọn"},
            ],
        }));
        const number = value => Number(value || 0).toLocaleString("vi-VN");
        const $summary = frm.fields_dict.ward_run_summary.$wrapper;
        $summary.html(`<div class="ward-summary-grid">
            ${wardUI.metric("Đã rà soát", number(frm.doc.total_count))}
            ${wardUI.metric("Đủ điều kiện", number(frm.doc.eligible_count))}
            ${wardUI.metric("Cần xác minh", number(frm.doc.need_verification_count))}
            ${wardUI.metric("Không đủ điều kiện", number(frm.doc.not_eligible_count))}
        </div><p class="ward-result-hint"><strong>Đủ điều kiện</strong> là kết quả rà soát. Lãnh đạo quyết định phê duyệt ở bước đợt trình.</p>
        <div class="ward-related"><div><strong>Hồ sơ liên quan</strong><span>Mở chương trình hoặc đợt trình của lần rà soát này.</span></div>
        ${frm.doc.support_program ? '<button type="button" class="btn btn-default ward-open-program">Mở chương trình →</button>' : ""}<span class="ward-batch-link"></span></div>`);
        $summary.find(".ward-open-program").on("click", () => frappe.set_route("Form", "Support Program", frm.doc.support_program));

        const $preview = frm.fields_dict.result_preview.$wrapper;
        if (!saved) {
            wardUI.mountActions(frm, []);
            $preview.empty();
            return;
        }

        const actionLabel = () => `Lập đợt trình (${selected.size} đã chọn)`;
        wardUI.mountActions(frm, canCreate ? [{
            label: actionLabel(), kind: "primary", disabled: () => !resultsReady || !selected.size,
            onClick: async () => {
                if (!resultsReady || !selected.size) return frappe.msgprint("Hãy chọn ít nhất một đối tượng đủ điều kiện.");
                const {message: name} = await frappe.call({method: "social_welfare.bulk.create_batch", args: {run_name: runName, selected_results: [...selected]}, freeze: true});
                selected.clear();
                frappe.set_route("Form", "Approval Batch", name);
            },
        }] : [], "Chọn các dòng đủ điều kiện sau khi xem căn cứ. Đối tượng đã có đợt đã trình hoặc đã duyệt của chương trình sẽ được hiển thị ngay trong danh sách.", {title: "Lập đợt trình từ kết quả"});
        const $button = frm.fields_dict.ward_action_panel.$wrapper.find(".ward-inline-actions-buttons .btn");
        const updateAction = () => $button.text(actionLabel()).prop("disabled", !resultsReady || !selected.size);

        $preview.html('<p class="ward-empty" role="status">Đang tải danh sách kết quả…</p>');
        frappe.db.get_list("Approval Batch", {fields: ["name", "status"], filters: {eligibility_run: runName}, order_by: "creation desc", limit: 1}).then(batches => {
            if (!isCurrent() || !batches?.length) return;
            const batch = batches[0];
            const $link = $summary.find(".ward-batch-link");
            $link.html(`<button type="button" class="btn btn-default">Đợt trình ${e(batch.name)} · ${e(wardUI.label(batch.status))} →</button>`);
            $link.find("button").on("click", () => frappe.set_route("Form", "Approval Batch", batch.name));
        });

        frappe.call({method: "social_welfare.eligibility.get_run_results", args: {run_name: runName}}).then(({message: rows}) => {
            if (!isCurrent()) return;
            rows = rows || [];
            const eligibleRows = rows.filter(row => row.result_status === "ELIGIBLE");
            const selectable = new Set(eligibleRows.filter(row => !row.already_in_batch).map(row => row.name));
            for (const name of selected) {
                if (!selectable.has(name)) selected.delete(name);
            }
            resultsReady = true;

            const options = [
                ["ALL", "Tất cả", rows.length],
                ["ELIGIBLE", "Đủ điều kiện", eligibleRows.length],
                ["IN_BATCH", "Đã có đợt trình", rows.filter(row => row.already_in_batch).length],
                ["NEED_VERIFICATION", "Cần xác minh", rows.filter(row => row.result_status === "NEED_VERIFICATION").length],
                ["NOT_ELIGIBLE", "Không đủ điều kiện", rows.filter(row => row.result_status === "NOT_ELIGIBLE").length],
            ];
            $preview.html(`<section class="ward-results">
                <div class="ward-results-head"><div><h3>Danh sách đã rà soát</h3></div>
                    <label class="ward-search-label">Tìm đối tượng, lý do hoặc mã đợt<input type="search" class="form-control ward-result-search" value="${e(view.query)}" placeholder="Nhập mã đối tượng, đợt hoặc lý do…"></label>
                </div>
                <div class="ward-filter-tabs" role="group" aria-label="Lọc kết quả">
                    ${options.map(([key, label, count]) => `<button type="button" class="ward-filter-tab" data-filter="${e(key)}">${e(label)} <strong>${number(count)}</strong></button>`).join("")}
                </div>
                <div class="table-responsive"><table class="table ward-results-table"><thead><tr>
                    ${canCreate ? '<th scope="col">Chọn</th>' : ""}<th scope="col">Đối tượng</th><th scope="col">Kết quả</th><th scope="col">Lý do</th><th scope="col">Đợt trình</th><th scope="col">Căn cứ</th>
                </tr></thead><tbody></tbody></table></div>
                <p class="ward-empty ward-results-empty" hidden>Không có đối tượng phù hợp với bộ lọc.</p>
                <div class="ward-results-footer" role="status"></div>
            </section>`);

            const $filters = $preview.find(".ward-filter-tab");
            const $rows = $preview.find("tbody");
            const $footer = $preview.find(".ward-results-footer");
            const $empty = $preview.find(".ward-results-empty");
            let visibleCount = 0;
            const updateFooter = () => $footer.text(
                `Hiển thị ${number(visibleCount)} / ${number(rows.length)} kết quả${canCreate ? ` · ${number(selected.size)} đã chọn` : ""}`
            );
            const renderRows = () => {
                const search = view.query.toLocaleLowerCase("vi");
                const shown = rows.filter(row => {
                    const matchesFilter = view.filter === "ALL" || row.result_status === view.filter
                        || (view.filter === "IN_BATCH" && row.already_in_batch);
                    if (!matchesFilter || !search) return matchesFilter;
                    const batchNames = (row.approval_batches || []).map(batch => batch.name).join(" ");
                    const text = `${row.citizen || row.household} ${row.reason_summary || ""} ${wardUI.reason(row.reason_summary)} ${batchNames}`;
                    return text.toLocaleLowerCase("vi").includes(search);
                });
                visibleCount = shown.length;
                $filters.each(function () {
                    const active = view.filter === this.dataset.filter;
                    $(this).toggleClass("is-active", active).attr("aria-pressed", String(active));
                });
                $rows.html(shown.map(row => {
                    const subject = e(row.citizen || row.household);
                    const checkbox = selectable.has(row.name) ? `<input class="ward-result-select" type="checkbox" value="${e(row.name)}" aria-label="Chọn ${subject}" ${selected.has(row.name) ? "checked" : ""}>` : "";
                    const batches = row.approval_batches || [];
                    const batchLinks = batches.length ? batches.map(batch =>
                        `<small><a href="/desk/approval-batch/${encodeURIComponent(batch.name)}">${e(batch.name)}</a> · ${e(wardUI.label(batch.status))}</small>`
                    ).join("") : (row.already_in_batch ? '<small>Đã có đợt trình</small>' : "—");
                    return `<tr>${canCreate ? `<td>${checkbox}</td>` : ""}
                        <td><strong>${subject}</strong><small>${e(wardUI.label(row.beneficiary_type))}</small></td>
                        <td>${wardUI.status(row.result_status)}</td><td>${e(wardUI.reason(row.reason_summary))}</td>
                        <td>${batchLinks}</td>
                        <td><button type="button" class="btn btn-default ward-open-result" data-name="${e(row.name)}" aria-label="Xem căn cứ của ${subject}">Xem căn cứ</button></td></tr>`;
                }).join(""));
                $empty.prop("hidden", Boolean(shown.length));
                updateFooter();
            };

            $preview.find(".ward-result-search").on("input", function () { view.query = this.value; renderRows(); });
            $filters.on("click", function () { view.filter = this.dataset.filter; renderRows(); });
            $rows.on("change", ".ward-result-select", function () {
                if (this.checked) selected.add(this.value); else selected.delete(this.value);
                updateFooter();
                updateAction();
            });
            $rows.on("click", ".ward-open-result", function () { frappe.set_route("Form", "Eligibility Result", this.dataset.name); });
            renderRows();
            updateAction();
        }).catch(() => {
            if (isCurrent()) $preview.html('<p class="ward-empty" role="alert">Không tải được danh sách kết quả. Hãy làm mới trang.</p>');
        });
    },
});
