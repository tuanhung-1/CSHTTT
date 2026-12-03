frappe.pages["hang-doi-xac-minh"].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Hàng đợi xác minh", single_column: true});
    const $queue = $('<div class="ward-form"></div>').appendTo(page.main);
    $queue.append(wardUI.overview({
        title: "Hàng đợi xác minh",
        description: "Nhận yêu cầu để mở hồ sơ gốc, đối chiếu dữ liệu và ghi kết luận.",
    }));
    const $list = $('<div class="ward-results table-responsive" aria-live="polite"></div>').appendTo($queue);
    const $pager = $('<div class="ward-target-actions"></div>').appendTo($queue);
    const $previous = $('<button type="button" class="btn btn-default">Trang trước</button>').appendTo($pager);
    const $next = $('<button type="button" class="btn btn-default">Trang sau</button>').appendTo($pager);
    const escape = wardUI.escape;
    let start = 0;
    let pageLength = 25;
    let version = 0;

    async function loadQueue(offset = start) {
        const request = ++version;
        $list.html('<p class="text-muted">Đang tải hàng đợi…</p>');
        $pager.hide();
        try {
            const {message} = await frappe.call("social_welfare.verification.get_verification_queue", {start: offset});
            if (request !== version) return;
            const {rows, page_length, has_more} = message;
            if (!rows.length && offset > 0) {
                return loadQueue(Math.max(0, offset - page_length));
            }
            start = offset;
            pageLength = page_length;
            if (!rows.length) {
                $list.html('<p class="text-muted">Hiện chưa có hồ sơ chờ bạn nhận.</p>');
                return;
            }
            $list.html(`<table class="table ward-results-table">
                <thead><tr><th scope="col">Mã hồ sơ</th><th scope="col">Đối tượng</th>
                    <th scope="col">Nội dung xác minh</th><th scope="col">Thời điểm gửi</th><th scope="col">Thao tác</th></tr></thead>
                <tbody>${rows.map(row => `<tr>
                    <td><strong>${escape(row.name)}</strong></td>
                    <td>${escape(wardUI.label(row.beneficiary_type))}</td>
                    <td>${escape(wardUI.label(row.question_type))}${row.target_group_name ? `<br><span class="text-muted">${escape(row.target_group_name)}</span>` : ""}</td>
                    <td>${escape(frappe.datetime.str_to_user(row.requested_at))}</td>
                    <td><button type="button" class="btn btn-primary ward-claim" data-case="${escape(row.name)}">Nhận xác minh</button></td>
                </tr>`).join("")}</tbody></table>`);
            $previous.prop("disabled", start === 0);
            $next.prop("disabled", !has_more);
            $pager.toggle(start > 0 || has_more);
        } catch {
            if (request === version) $list.html('<p class="text-muted">Không tải được hàng đợi. Bấm Làm mới để thử lại.</p>');
        }
    }

    $previous.on("click", () => loadQueue(Math.max(0, start - pageLength)));
    $next.on("click", () => loadQueue(start + pageLength));
    $list.on("click", ".ward-claim", async event => {
        const name = event.currentTarget.dataset.case;
        $list.find(".ward-claim").prop("disabled", true);
        try {
            const {message} = await frappe.call({
                method: "social_welfare.verification.claim_verification", args: {name}, freeze: true,
            });
            frappe.show_alert({message: "Đã nhận hồ sơ xác minh.", indicator: "green"});
            frappe.set_route("Form", "Verification Case", message);
        } catch {
            loadQueue();
        }
    });
    page.set_secondary_action("Làm mới", () => loadQueue(0), "refresh");
    wrapper.load_verification_queue = () => loadQueue(0);
};

frappe.pages["hang-doi-xac-minh"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_verification_queue?.();
};
