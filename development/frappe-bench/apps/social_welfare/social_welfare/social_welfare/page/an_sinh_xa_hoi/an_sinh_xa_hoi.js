frappe.pages["an-sinh-xa-hoi"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Công việc của tôi", single_column: true});
    const root = $('<div class="ward-dashboard"></div>').appendTo(page.main);
    const escape = wardUI.escape;
    const icons = {
        "Household": "house",
        "Citizen": "users",
        "Support Program": "gift",
        "Eligibility Run": "search",
        "Approval Batch": "square-check",
        "Verification Case": "circle-check",
        "Support Application": "files",
        "Disbursement": "credit-card",
        "Policy Version": "history",
        "bao-cao-tai-chinh": "chart-column",
        "hang-doi-xac-minh": "list",
    };

    const icon = key => `<span class="ward-dashboard-icon" aria-hidden="true">${frappe.utils.icon(icons[key] || "list", "sm")}</span>`;
    const filterData = filters => escape(JSON.stringify(filters || {}));
    const list = (doctype, filters = {}) => {
        frappe.route_options = Object.keys(filters).length ? filters : null;
        frappe.set_route("List", doctype);
    };

    function renderOverview(cards) {
        if (!cards.length) return "";

        return `
            <section class="ward-dashboard-overview" aria-label="Tổng quan công việc">
                ${cards.map(card => `
                    <button type="button" class="ward-dashboard-metric ${card.page ? "ward-dashboard-page" : "ward-dashboard-list"}"
                        data-doctype="${escape(card.doctype)}" data-filters="${filterData(card.filters)}"
                        ${card.page ? `data-page="${escape(card.page)}"` : ""}>
                        <span class="ward-dashboard-metric-top">
                            ${icon(card.page || card.doctype)}
                            <span class="ward-dashboard-arrow" aria-hidden="true">→</span>
                        </span>
                        <span class="ward-dashboard-metric-label">${escape(card.label)}</span>
                        <strong>${Number(card.count).toLocaleString("vi-VN")}</strong>
                    </button>
                `).join("")}
            </section>`;
    }

    function renderQueues(queues) {
        return `
            <section class="ward-dashboard-panel" aria-labelledby="ward-queues-heading">
                <h2 id="ward-queues-heading">Tiếp tục xử lý</h2>
                ${queues.length ? queues.map(queue => `
                    <section class="ward-dashboard-queue">
                        <div class="ward-dashboard-queue-header">
                            <h3>${escape(queue.title)}</h3>
                            <button type="button" class="ward-dashboard-list ward-dashboard-link"
                                data-doctype="${escape(queue.doctype)}" data-filters="${filterData(queue.filters)}">Xem tất cả</button>
                        </div>
                        ${queue.items.length ? queue.items.map(item => `
                            <button type="button" class="ward-dashboard-row ward-dashboard-record"
                                data-doctype="${escape(queue.doctype)}" data-name="${escape(item.name)}">
                                ${icon(queue.doctype)}
                                <span class="ward-dashboard-row-text">
                                    <strong>${escape(item.name)}</strong>
                                    ${item.subtitle ? `<small>${escape(item.subtitle)}</small>` : ""}
                                </span>
                                ${item.status ? wardUI.status(item.status) : ""}
                                <span class="ward-dashboard-arrow" aria-hidden="true">→</span>
                            </button>
                        `).join("") : '<p class="ward-dashboard-state">Hiện chưa có mục nào cần xử lý.</p>'}
                    </section>
                `).join("") : '<p class="ward-dashboard-state">Hiện chưa có công việc cho vai trò này.</p>'}
            </section>`;
    }

    function renderQuickActions(actions) {
        if (!actions.length) return "";

        return `
            <section class="ward-dashboard-panel" aria-labelledby="ward-quick-actions-heading">
                <h2 id="ward-quick-actions-heading">Thao tác nhanh</h2>
                <div class="ward-dashboard-quick-actions">
                    ${actions.map(action => `
                        <button type="button" class="ward-dashboard-row ward-dashboard-quick"
                            data-target="${escape(action.target)}" data-action="${escape(action.type)}" data-filters="${filterData(action.filters)}">
                            ${icon(action.target)}
                            <span class="ward-dashboard-row-text"><strong>${escape(action.label)}</strong></span>
                            <span class="ward-dashboard-arrow" aria-hidden="true">→</span>
                        </button>
                    `).join("")}
                </div>
            </section>`;
    }

    root.on("click", ".ward-dashboard-list", function () {
        list(this.dataset.doctype, JSON.parse(this.dataset.filters));
    });
    root.on("click", ".ward-dashboard-page", function () {
        frappe.set_route(this.dataset.page);
    });
    root.on("click", ".ward-dashboard-record", function () {
        frappe.set_route("Form", this.dataset.doctype, this.dataset.name);
    });
    root.on("click", ".ward-dashboard-quick", function () {
        const {target, action, filters} = this.dataset;
        if (action === "new") frappe.new_doc(target);
        else if (action === "page") frappe.set_route(target);
        else list(target, JSON.parse(filters));
    });

    let requestId = 0;
    wrapper.load_ward_dashboard = async () => {
        const currentRequest = ++requestId;
        root.html('<p class="ward-dashboard-state" role="status">Đang tải công việc của bạn…</p>');
        try {
            const {message: data} = await frappe.call("social_welfare.api.dashboard");
            if (currentRequest !== requestId) return;

            root.html(`
                <header class="ward-dashboard-heading">
                    <h1>Công việc của tôi</h1>
                    <p>Hồ sơ cần theo dõi và các thao tác thường dùng.</p>
                </header>
                ${renderOverview(data.overview)}
                <div class="ward-dashboard-workspace">
                    ${renderQueues(data.queues)}
                    ${renderQuickActions(data.quick_actions)}
                </div>
            `);
        } catch (error) {
            if (currentRequest !== requestId) return;
            root.html('<p class="ward-dashboard-state" role="alert">Không tải được công việc. Hãy kiểm tra kết nối và chọn Làm mới.</p>');
        }
    };
    page.add_inner_button("Làm mới", () => wrapper.load_ward_dashboard());
};

frappe.pages["an-sinh-xa-hoi"].on_page_show = wrapper => {
    if (typeof frappe.app.sidebar?.show_sidebar_for_module === "function") {
        frappe.app.sidebar.show_sidebar_for_module("Social Welfare");
    }
    wrapper.load_ward_dashboard?.();
};
