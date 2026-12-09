frappe.pages["ket-qua-ra-soat"].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Kết quả rà soát", single_column: true});
    const e = wardUI.escape;
    const runPageSize = 20;
    const resultPageSize = 25;
    const formatDate = value => value ? e(frappe.datetime.str_to_user(value)) : "—";
    const number = value => Number(value || 0).toLocaleString("vi-VN");
    const $root = $('<div class="ward-form ward-run-index"></div>').appendTo(page.main);
    const $searchForm = $('<form class="ward-target-actions" role="search"></form>').appendTo($root);
    const $search = $('<input type="search" class="form-control" aria-label="Mã lần rà soát hoặc mã chương trình" placeholder="Mã lần rà soát hoặc mã chương trình">').appendTo($searchForm);
    $searchForm.append('<button type="submit" class="btn btn-default">Tìm kiếm</button>');
    const $runs = $('<div class="ward-run-index-list" aria-live="polite"></div>').appendTo($root);
    const $message = $('<p class="text-muted" role="status"></p>').appendTo($root);
    const $moreRuns = $('<button type="button" class="btn btn-default">Xem thêm lần rà soát</button>').hide().appendTo($root);
    let runStart = 0;
    let revision = 0;

    function resultRow(row) {
        const batches = row.approval_batches || [];
        const related = batches.length ? batches.map(batch =>
            `<div><a href="/desk/approval-batch/${encodeURIComponent(batch.name)}">${e(batch.name)}</a> · ${e(wardUI.label(batch.status))}</div>`
        ).join("") : (row.already_in_batch ? "Đã có đợt trình" : "—");
        return `<tr>
            <td><strong>${e(row.citizen || row.household)}</strong><small>${e(wardUI.label(row.beneficiary_type))}</small></td>
            <td>${wardUI.status(row.result_status)}</td>
            <td>${e(wardUI.reason(row.reason_summary))}</td>
            <td>${related}</td>
            <td><a href="/desk/eligibility-result/${encodeURIComponent(row.name)}">Xem căn cứ</a></td>
        </tr>`;
    }

    function addRun(run) {
        const $group = $(`<details class="ward-run-group">
            <summary>
                <span class="ward-run-group-heading">
                    <strong>${e(run.name)} · ${e(run.support_program)}</strong>
                    <small>Ngày chốt ${formatDate(run.cutoff_date)}</small>
                </span>
                <span class="ward-run-group-totals">
                    <span>${number(run.total_count)} hồ sơ</span>
                    <span>${number(run.eligible_count)} đủ điều kiện</span>
                    <span>${number(run.need_verification_count)} cần xác minh</span>
                    <span>${number(run.not_eligible_count)} không đủ điều kiện</span>
                </span>
                ${wardUI.status(run.status)}
            </summary>
            <div class="ward-run-group-body">
                <div class="ward-target-actions">
                    <a class="btn btn-default" href="/desk/eligibility-run/${encodeURIComponent(run.name)}">Mở lần rà soát</a>
                </div>
                <p class="ward-run-group-message text-muted" role="status"></p>
                <div class="table-responsive" hidden>
                    <table class="table ward-results-table">
                        <thead><tr><th scope="col">Đối tượng</th><th scope="col">Kết quả</th><th scope="col">Lý do</th>
                        <th scope="col">Đợt trình</th><th scope="col">Căn cứ</th></tr></thead>
                        <tbody></tbody>
                    </table>
                </div>
                <button type="button" class="btn btn-default ward-run-more-results" hidden>Xem thêm hồ sơ</button>
            </div>
        </details>`).appendTo($runs);
        const $notice = $group.find(".ward-run-group-message");
        const $table = $group.find(".table-responsive");
        const $more = $group.find(".ward-run-more-results");
        let start = 0;
        let loaded = false;
        let loading = false;

        async function loadResults() {
            if (loading) return;
            loading = true;
            $more.prop("disabled", true);
            $notice.text("Đang tải kết quả…").show();
            try {
                const {message: matches} = await frappe.call("social_welfare.eligibility.get_run_results", {
                    run_name: run.name, start, page_length: resultPageSize + 1,
                });
                const rows = matches.slice(0, resultPageSize);
                $table.find("tbody").append(rows.map(resultRow).join(""));
                start += rows.length;
                loaded = true;
                $table.prop("hidden", !start);
                $notice.text(start ? "" : "Lần rà soát này chưa có kết quả để hiển thị.").toggle(!start);
                $more.text("Xem thêm hồ sơ").prop("hidden", matches.length <= resultPageSize);
            } catch {
                $notice.text("Không tải được kết quả của lần rà soát này.");
                $more.text("Thử lại").prop("hidden", false);
            } finally {
                loading = false;
                $more.prop("disabled", false);
            }
        }

        $group[0].addEventListener("toggle", () => {
            if ($group[0].open && !loaded) void loadResults();
        });
        $more.on("click", loadResults);
    }

    async function loadRuns(reset = true) {
        const request = ++revision;
        if (reset) {
            runStart = 0;
            $runs.empty();
        }
        $moreRuns.prop("disabled", true).hide();
        $message.text("Đang tải các lần rà soát…");
        try {
            const query = $search.val().trim();
            const {message} = await frappe.call("frappe.desk.reportview.get_list", {
                doctype: "Eligibility Run",
                fields: ["name", "support_program", "cutoff_date", "status", "total_count",
                    "eligible_count", "need_verification_count", "not_eligible_count"],
                order_by: "creation desc, name desc",
                limit_start: runStart,
                limit: runPageSize + 1,
                or_filters: query ? [["name", "like", `%${query}%`], ["support_program", "like", `%${query}%`]] : [],
            });
            if (request !== revision) return;
            const rows = message.slice(0, runPageSize);
            rows.forEach(addRun);
            runStart += rows.length;
            $message.text(runStart ? "" : "Không tìm thấy lần rà soát phù hợp.");
            $moreRuns.text("Xem thêm lần rà soát").toggle(message.length > runPageSize);
        } catch {
            if (request !== revision) return;
            $message.text("Không tải được danh sách lần rà soát.");
            $moreRuns.text("Thử lại").show();
        } finally {
            if (request === revision) $moreRuns.prop("disabled", false);
        }
    }

    $searchForm.on("submit", event => { event.preventDefault(); void loadRuns(); });
    $moreRuns.on("click", () => loadRuns(false));
    page.set_secondary_action("Làm mới", () => loadRuns(), "refresh");
    wrapper.load_screening_runs = loadRuns;
};

frappe.pages["ket-qua-ra-soat"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_screening_runs?.();
};
