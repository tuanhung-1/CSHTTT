(() => {
    const wardModule = "Social Welfare";
    const wardPages = new Set(["an-sinh-xa-hoi", "bao-cao-tai-chinh", "hang-doi-xac-minh", "phan-nhom-doi-tuong", "ket-qua-ra-soat", "thiet-lap-chinh-sach"]);
    const roleLabels = {
        "Social Welfare Officer": "Cán bộ an sinh",
        "Social Welfare Reviewer": "Người xác minh",
        "Social Welfare Manager": "Lãnh đạo phường",
        "Social Welfare Finance": "Cán bộ tài chính",
    };
    const sidebarIconNames = new Map([
        ["check-circle", "circle-check"],
        ["check-square", "square-check"],
        ["bar-chart", "chart-column"],
    ]);
    let header;

    function updateSidebarIcons() {
        const sidebar = frappe.boot.workspace_sidebar_item?.[wardModule.toLowerCase()];
        // Existing sites can still have the previous icon names in Workspace Sidebar.
        for (const item of sidebar?.items || []) {
            const icon = sidebarIconNames.get(item.icon);
            if (icon) item.icon = icon;
        }
    }

    function isWardRoute(view, doctype) {
        if (wardPages.has(view)) return true;
        if (view === "Workspaces") return doctype?.toLowerCase() === wardModule.toLowerCase();
        if (!doctype || (view !== "List" && view !== "Form")) return false;

        const module = frappe.get_meta(doctype)?.module;
        if (module) return module === wardModule;
        const sidebar = frappe.boot.workspace_sidebar_item?.[wardModule.toLowerCase()];
        return Boolean(sidebar?.items?.some(item => item.link_type === "DocType" && item.link_to === doctype));
    }

    function showWardShell() {
        const [view, doctype] = frappe.get_route() || [];
        // Desk can render its configured home page without putting the page name in the URL.
        const homePage = view ? "" : frappe.container?.page?.page_name;
        const active = isWardRoute(view || homePage, doctype);
        document.body.classList.toggle("ward-desk", active);
        if (active && homePage) document.body.dataset.wardHomePage = homePage;
        else delete document.body.dataset.wardHomePage;
        if (!active || header || !frappe.session?.user) return;

        const roles = (frappe.user_roles || []).filter(role => roleLabels[role]).map(role => roleLabels[role]);
        const userLabel = frappe.session.user === "Administrator"
            ? "Quản trị hệ thống"
            : roles.join(" · ") || frappe.session.user_fullname || frappe.session.user;
        const initials = userLabel.split(" ").slice(0, 2).map(word => word[0]).join("").toUpperCase();

        header = $(`
            <header class="ward-shell-header">
                <div class="ward-shell-brand">
                    <span class="ward-shell-mark" aria-hidden="true">${frappe.utils.icon("heart-handshake", "md")}</span>
                    <strong>An sinh xã hội phường</strong>
                </div>
                <div class="ward-shell-user">
                    <span class="ward-shell-avatar" aria-hidden="true"></span>
                    <span class="ward-shell-role"></span>
                </div>
            </header>
        `);
        header.find(".ward-shell-avatar").text(initials);
        header.find(".ward-shell-role").text(userLabel).attr("title", userLabel);
        header.insertBefore(".main-section");
    }

    updateSidebarIcons();
    $(document).on("sidebar_setup.ward-shell", updateSidebarIcons);
    $(document).on("page-change.ward-shell form-refresh.ward-shell", showWardShell);
    frappe.router.on("change", showWardShell);
    $(showWardShell);
})();
