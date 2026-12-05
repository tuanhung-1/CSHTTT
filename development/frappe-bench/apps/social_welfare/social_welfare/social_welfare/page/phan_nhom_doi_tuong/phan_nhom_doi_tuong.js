frappe.pages["phan-nhom-doi-tuong"].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Phân loại đối tượng", single_column: true});
    const $root = $('<div class="ward-form"></div>').appendTo(page.main);
    const $filters = $('<form class="ward-target-actions ward-assignment-search" role="search"></form>').appendTo($root);
    const $search = $('<input type="search" class="form-control" aria-label="Mã bản gán" placeholder="Mã bản gán, ví dụ TGA-00001">').appendTo($filters);
    $filters.append('<button type="submit" class="btn btn-default">Tìm bản gán</button>');
    const $results = $('<div class="ward-results table-responsive" aria-live="polite"></div>').appendTo($root);
    const $pager = $('<div class="ward-target-actions ward-assignment-pager"></div>').appendTo($root);
    const $prev = $('<button type="button" class="btn btn-default">Trang trước</button>').appendTo($pager);
    const $next = $('<button type="button" class="btn btn-default">Trang sau</button>').appendTo($pager);
    const e = wardUI.escape;
    const date = value => value ? e(frappe.datetime.str_to_user(value)) : "—";
    let start = 0;
    let pageLength = 25;
    let code = "";
    let revision = 0;

    async function load(offset = 0) {
        const request = ++revision;
        $results.html('<p class="ward-empty">Đang tải bản gán…</p>');
        $pager.hide();
        try {
            const {message} = await frappe.call("social_welfare.api.target_group_assignments", {start: offset, assignment_code: code});
            if (request !== revision) return;
            start = offset;
            pageLength = message.page_length;
            if (!message.rows.length) {
                if (offset > 0) return load(Math.max(0, offset - pageLength));
                $results.html('<p class="ward-empty">Không tìm thấy bản gán phù hợp.</p>');
                return;
            }
            $results.html(`<table class="table ward-results-table">
                <thead><tr><th scope="col">Tên nhóm</th><th scope="col">Loại đối tượng</th><th scope="col">Đối tượng</th>
                    <th scope="col">Hiệu lực từ</th><th scope="col">Hiệu lực đến</th><th scope="col">Nguồn gán</th><th scope="col">Trạng thái</th></tr></thead>
                <tbody>${message.rows.map(row => `<tr>
                    <td><a href="/desk/target-group-assignment/${encodeURIComponent(row.name)}">${e(row.group_name)}</a>
                        <br><small class="text-muted">${e(row.name)}</small></td>
                    <td>${e(row.subject_type)}</td><td>${e(row.subject)}</td><td>${date(row.valid_from)}</td><td>${date(row.valid_to)}</td>
                    <td>${e(row.source_label)}</td><td>${e(row.validity_label)}</td></tr>`).join("")}</tbody></table>`);
            $prev.prop("disabled", start === 0);
            $next.prop("disabled", !message.has_more);
            $pager.toggle(start > 0 || message.has_more);
        } catch {
            if (request === revision) $results.html('<p class="ward-empty">Không tải được bản gán. Bấm Làm mới để thử lại.</p>');
        }
    }

    $filters.on("submit", event => {
        event.preventDefault();
        code = $search.val().trim();
        load();
    });
    $search.on("search", () => {
        if ($search.val()) return;
        code = "";
        load();
    });
    $prev.on("click", () => load(Math.max(0, start - pageLength)));
    $next.on("click", () => load(start + pageLength));
    page.set_secondary_action("Làm mới", () => load(start), "refresh");
    wrapper.load_group_assignments = () => load(start);
};

frappe.pages["phan-nhom-doi-tuong"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_group_assignments?.();
};
