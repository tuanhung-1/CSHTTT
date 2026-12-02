frappe.pages["bao-cao-tai-chinh"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Báo cáo tài chính", single_column: true});
    const root = $('<div class="ward-finance"></div>').appendTo(page.main);
    const escape = wardUI.escape;
    const number = value => Number(value || 0).toLocaleString("vi-VN");
    const money = value => `${number(value)} ₫`;
    const metric = (text, value, detail) => `<div><dt>${text}</dt><dd><strong>${money(value)}</strong><small>${detail}</small></dd></div>`;

    function renderMonthly(rows) {
        if (!rows.length) return '<p class="ward-finance-state">Chưa có khoản chi tiền được xác nhận.</p>';

        const maximum = Math.max(1, ...rows.map(row => Number(row.amount)));
        return `<div class="ward-finance-chart">${rows.map(row => {
            const width = Math.min(100, Math.max(0, Number(row.amount || 0) / maximum * 100));
            return `<div class="ward-finance-bar-row">
                <span>${escape(row.month)}</span>
                <span class="ward-finance-track" aria-hidden="true"><span style="width:${width}%"></span></span>
                <strong class="ward-finance-number">${money(row.amount)}</strong>
            </div>`;
        }).join("")}</div>`;
    }

    function renderPrograms(rows) {
        if (!rows.length) return '<p class="ward-finance-state">Chưa có đợt hỗ trợ được duyệt.</p>';

        return `<div class="table-responsive">
            <table class="table ward-finance-table">
                <thead><tr>
                    <th scope="col">Chương trình</th>
                    <th scope="col" class="ward-finance-number">Đã duyệt</th>
                    <th scope="col" class="ward-finance-number">Đã chi</th>
                    <th scope="col" class="ward-finance-number">Chờ chi</th>
                    <th scope="col" class="ward-finance-number">Số khoản đã chi</th>
                </tr></thead>
                <tbody>${rows.map(row => `<tr>
                    <th scope="row">${escape(row.label)}</th>
                    <td class="ward-finance-number">${money(row.approved)}</td>
                    <td class="ward-finance-number">${money(row.paid)}</td>
                    <td class="ward-finance-number">${money(row.pending)}</td>
                    <td class="ward-finance-number">${number(row.paid_count)}</td>
                </tr>`).join("")}</tbody>
            </table>
        </div>`;
    }

    let requestId = 0;
    wrapper.load_ward_finance = async () => {
        const currentRequest = ++requestId;
        root.html('<p class="ward-finance-state" role="status">Đang tải số liệu…</p>');
        try {
            const {message: data} = await frappe.call("social_welfare.bulk.financial_report");
            if (currentRequest !== requestId) return;

            root.html(`
                <header class="ward-finance-heading">
                    <p class="ward-finance-app-name">An sinh xã hội phường</p>
                    <h1>Báo cáo tài chính</h1>
                    <p>Theo dõi kinh phí đã duyệt, đã chi và đang chờ chi của các chương trình hỗ trợ.</p>
                </header>
                <dl class="ward-finance-metrics" aria-label="Tổng hợp kinh phí">
                    ${metric("Đã duyệt", data.totals.approved, "Hỗ trợ tiền của các đợt đã duyệt")}
                    ${metric("Đã chi", data.totals.paid, `${number(data.totals.paid_count)} khoản đã xác nhận`)}
                    ${metric("Chờ chi", data.totals.pending, `${number(data.totals.pending_count)} khoản đang chờ`)}
                </dl>
                <section class="ward-finance-panel" aria-labelledby="ward-finance-program-title">
                    <h2 id="ward-finance-program-title">Theo chương trình</h2>
                    ${renderPrograms(data.programs)}
                </section>
                <section class="ward-finance-panel" aria-labelledby="ward-finance-month-title">
                    <h2 id="ward-finance-month-title">Chi thực tế theo tháng</h2>
                    ${renderMonthly(data.months)}
                </section>
                <p class="ward-finance-note">${escape(data.legacy_note)} Hỗ trợ hiện vật được đếm theo số khoản, không cộng vào tổng tiền.</p>`);
        } catch (error) {
            if (currentRequest !== requestId) return;
            root.html('<p class="ward-finance-state" role="alert">Không tải được báo cáo. Hãy kiểm tra quyền hoặc kết nối và chọn Làm mới.</p>');
        }
    };
    page.add_inner_button("Làm mới", wrapper.load_ward_finance);
};

frappe.pages["bao-cao-tai-chinh"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_ward_finance?.();
};
