frappe.pages["thiet-lap-chinh-sach"].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Thiết lập chính sách", single_column: true});
    const $root = $('<div class="ward-form ward-policy-tree"></div>').appendTo(page.main);
    const e = wardUI.escape;
    const date = value => value ? e(frappe.datetime.str_to_user(value)) : "—";
    const canCreate = doctype => frappe.model.can_create(doctype);
    const cache = {};

    // Each level loads once, the first time it is opened. "Làm mới" clears the cache.
    async function fetchOnce(key, method, args) {
        if (!cache[key]) cache[key] = frappe.call({method, args}).then(({message}) => message);
        try {
            return await cache[key];
        } catch (error) {
            delete cache[key];
            throw error;
        }
    }

    function toggle($item, open) {
        $item.toggleClass("is-open", open);
        $item.children(".ward-policy-row").children(".ward-policy-head").attr("aria-expanded", String(open));
        $item.children(".ward-policy-body").prop("hidden", !open);
    }

    function node(level, headHtml, actionsHtml) {
        return $(`<section class="ward-policy-item ward-policy-${level}">
            <div class="ward-policy-row">
                <button type="button" class="ward-policy-head" aria-expanded="false">
                    <span class="ward-policy-caret" aria-hidden="true">${frappe.utils.icon("chevron-right", "sm")}</span>
                    ${headHtml}
                </button>
                <div class="ward-policy-actions">${actionsHtml}</div>
            </div>
            <div class="ward-policy-body" hidden></div>
        </section>`);
    }

    function bindLoad($item, load) {
        let loaded = false;
        $item.children(".ward-policy-row").children(".ward-policy-head").on("click", async () => {
            const open = !$item.hasClass("is-open");
            toggle($item, open);
            if (!open || loaded) return;
            const $body = $item.children(".ward-policy-body");
            $body.html('<p class="ward-empty">Đang tải…</p>');
            try {
                await load($body);
                loaded = true;
            } catch {
                $body.html('<p class="ward-empty">Không tải được dữ liệu. Đóng và mở lại để thử lại.</p>');
            }
        });
    }

    function ruleCard(rule) {
        const lines = [];
        if (rule.target_group_labels?.length) lines.push(`Thuộc nhóm: ${rule.target_group_labels.join(", ")}`);
        if (rule.age_operator) lines.push(`Độ tuổi: ${wardUI.ruleAge(rule.age_operator, rule.age_from, rule.age_to)}`);
        if (rule.household_classification) lines.push("Phân loại hộ gia đình · " + wardUI.label(rule.household_classification));
        if (rule.residential_group_labels?.length) lines.push(`Nơi lưu trú: ${rule.residential_group_labels.join(", ")}`);
        return `<article class="ward-rule-card">
            <div class="ward-rule-main">
                <strong>${e(rule.rule_name)}</strong>
                <span class="ward-rule-code">${e(wardUI.ruleBeneficiary(rule.beneficiary_type))} · ${e(rule.rule_code)}</span>
            </div>
            ${lines.map(line => `<p class="ward-rule-sentence">${e(line)}</p>`).join("")}
            ${rule.message ? `<p class="ward-rule-message">${e(rule.message)}</p>` : ""}
            <div class="ward-rule-meta">
                <span>Thứ tự kiểm tra: <b>${e(rule.priority)}</b></span>
                <span>${rule.is_required ? "Bắt buộc" : "Không bắt buộc"}</span>
                <span>Khi thiếu dữ liệu: <b>${e(wardUI.label(rule.missing_behavior))}</b></span>
                <a href="/desk/policy-rule/${encodeURIComponent(rule.name)}">Mở quy tắc →</a>
            </div>
        </article>`;
    }

    function renderRules($body, version, rules) {
        const addRule = version.status === "DRAFT" && canCreate("Policy Rule")
            ? '<button type="button" class="btn btn-xs btn-default ward-add-rule">Thêm quy tắc</button>' : "";
        $body.html(`${rules.length ? `<div class="ward-rule-list">${rules.map(ruleCard).join("")}</div>`
            : '<p class="ward-empty">Phiên bản này chưa có quy tắc.</p>'}
            ${addRule ? `<div class="ward-target-actions">${addRule}</div>` : ""}`);
        $body.find(".ward-add-rule").on("click", () => frappe.new_doc("Policy Rule", {policy_version: version.name}));
    }

    function versionNode(version) {
        const until = version.effective_to ? date(version.effective_to) : "không thời hạn";
        const $item = node("version", `
            <span class="ward-policy-title"><strong>Phiên bản ${e(version.version_number)}</strong>
                <small>${date(version.effective_from)} – ${until} · ${e(version.legal_reference || "")}</small></span>
            <span class="ward-policy-count">${e(version.rule_count)} quy tắc</span>
            ${wardUI.status(version.status)}`,
            `<a class="btn btn-xs btn-default" href="/desk/policy-version/${encodeURIComponent(version.name)}">Mở phiên bản</a>`);
        bindLoad($item, async $body => renderRules($body, version, await fetchOnce(
            `rules:${version.name}`, "social_welfare.api.policy_rules", {policy_version: version.name})));
        return $item;
    }

    function renderVersions($body, policy, versions) {
        $body.empty();
        if (versions.length) versions.forEach(version => $body.append(versionNode(version)));
        else $body.append('<p class="ward-empty">Chính sách này chưa có phiên bản.</p>');
        if (!canCreate("Policy Version")) return;
        const $add = $('<button type="button" class="btn btn-xs btn-default">Thêm phiên bản</button>');
        $add.on("click", () => frappe.new_doc("Policy Version", {policy: policy.name}));
        $('<div class="ward-target-actions"></div>').append($add).appendTo($body);
    }

    function policyNode(policy) {
        const tone = policy.is_active ? "ward-tone-positive" : "ward-tone-neutral";
        const $item = node("policy", `
            <span class="ward-policy-title"><strong>${e(policy.policy_name)}</strong>
                <small>${e(policy.policy_code)} · ${e(wardUI.label(policy.policy_type))}</small></span>
            <span class="ward-policy-count">${e(policy.version_count)} phiên bản</span>
            <span class="ward-status ${tone}">${policy.is_active ? "Đang áp dụng" : "Ngừng áp dụng"}</span>`,
            `<a class="btn btn-xs btn-default" href="/desk/policy/${encodeURIComponent(policy.name)}">Mở chính sách</a>`);
        bindLoad($item, async $body => renderVersions($body, policy, await fetchOnce(
            `versions:${policy.name}`, "social_welfare.api.policy_versions", {policy: policy.name})));
        return $item;
    }

    async function load() {
        $root.html('<p class="ward-empty">Đang tải chính sách…</p>');
        try {
            const policies = await fetchOnce("policies", "social_welfare.api.policy_catalog");
            $root.empty();
            if (!policies.length) {
                $root.html('<p class="ward-empty">Chưa có chính sách nào.</p>');
                return;
            }
            policies.forEach(policy => $root.append(policyNode(policy)));
        } catch {
            $root.html('<p class="ward-empty">Không tải được chính sách. Bấm Làm mới để thử lại.</p>');
        }
    }

    const reload = () => {
        Object.keys(cache).forEach(key => delete cache[key]);
        return load();
    };
    page.set_secondary_action("Làm mới", reload, "refresh");
    if (canCreate("Policy")) page.set_primary_action("Thêm chính sách", () => frappe.new_doc("Policy"), "add");
    wrapper.load_policy_tree = reload;
};

frappe.pages["thiet-lap-chinh-sach"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_policy_tree?.();
};

