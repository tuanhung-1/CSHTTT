frappe.pages["an-sinh-xa-hoi"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Công việc của tôi", single_column: true});
    const root = $('<div class="ward-dashboard"></div>').appendTo(page.main);
    const escape = wardUI.escape;
    const sourceUrl = source => {
        const url = `/api/method/social_welfare.rag.source_file?document=${encodeURIComponent(source.document)}`;
        return source.page && /^\d+$/.test(source.page) && source.filename.toLowerCase().endsWith(".pdf")
            ? `${url}#page=${source.page}` : url;
    };
    const renderAnswer = value => {
        const cleanAnswer = String(value || "")
            .replace(/(?:\s*\[\d+\](?:\s*[,;]\s*)?)+/g, "")
            .replace(/\s+([.,;:!?])/g, "$1");
        const inline = line => escape(line)
            .replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>")
            .replace(/`([^`\n]+)`/g, "<code>$1</code>");
        return cleanAnswer.split(/\r?\n/).map(line => {
            const bullet = line.match(/^\s*[-*]\s+(.+)$/);
            if (bullet) return `<div class="ward-chat-bullet">${inline(bullet[1])}</div>`;
            if (!line.trim()) return '<div class="ward-chat-break"></div>';
            return `<div>${inline(line)}</div>`;
        }).join("");
    };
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

    // The assistant is mounted once, outside the dashboard body, so a refresh keeps the conversation.
    function mountChat() {
        const isAdmin = frappe.session.user === "Administrator";
        const chat = $('<div class="ward-chat-root"></div>').html(`
            <div class="ward-chat-widget">
                <button type="button" class="ward-chat-launcher" aria-label="Mở trợ lý an sinh" aria-expanded="false" aria-controls="ward-chat-panel"><span aria-hidden="true">✦</span><span>Hỏi trợ lý</span></button>
                <section class="ward-chat-panel" id="ward-chat-panel" aria-label="Trợ lý tài liệu an sinh" hidden>
                    <header class="ward-chat-heading"><span class="ward-chat-avatar" aria-hidden="true">AS</span>
                        <div class="ward-chat-identity"><h2>Trợ lý an sinh</h2><p><span class="ward-chat-dot"></span> Tài liệu và dữ liệu ERP theo quyền</p></div>
                        ${isAdmin ? '<button type="button" class="ward-chat-upload" title="Nạp tài liệu" aria-label="Nạp tài liệu">＋</button>' : ""}
                        <button type="button" class="ward-chat-close" aria-label="Thu gọn trợ lý">×</button>
                    </header>
                    <div class="ward-chat-messages" role="log" aria-live="polite"><div class="ward-chat-message ward-chat-answer ward-chat-hint">Xin chào! Bạn có thể hỏi về chính sách hoặc số liệu hộ gia đình trong ERP.</div></div>
                    <div class="ward-chat-suggestions"><button type="button">Có bao nhiêu hộ nghèo và cận nghèo?</button><button type="button">Liệt kê hộ có thu nhập dưới 1 triệu</button><button type="button">Điều kiện nhận hỗ trợ là gì?</button></div>
                    <form class="ward-chat-form"><input class="ward-chat-input" type="text" maxlength="2000" required placeholder="Nhập câu hỏi của bạn…" aria-label="Câu hỏi" />
                    <button type="submit" class="ward-chat-send" aria-label="Gửi câu hỏi">➤</button></form>
                    <p class="ward-chat-status" aria-live="polite"></p>
                </section>
            </div>
            <div class="ward-preview-backdrop" hidden>
                <section class="ward-preview-dialog" role="dialog" aria-modal="true" aria-label="Đọc tài liệu nguồn">
                    <header class="ward-preview-heading"><h2 class="ward-preview-title">Tài liệu nguồn</h2><button type="button" class="ward-preview-close" aria-label="Đóng tài liệu">×</button></header>
                    <div class="ward-preview-body"></div>
                </section>
            </div>`).appendTo(page.main);
        bindChatPanel(chat);
        bindChatPreview(chat);
        bindChatAsk(chat);
        bindChatUpload(chat);
    }

    function bindChatPanel(chat) {
        const panel = chat.find(".ward-chat-panel");
        const launcher = chat.find(".ward-chat-launcher");
        const setChatOpen = open => {
            panel.prop("hidden", !open);
            launcher.prop("hidden", open).attr("aria-expanded", String(open));
            if (open) chat.find(".ward-chat-input").trigger("focus");
            else launcher.trigger("focus");
        };
        launcher.on("click", () => setChatOpen(true));
        chat.find(".ward-chat-close").on("click", () => setChatOpen(false));
        chat.find(".ward-chat-suggestions button").on("click", function () {
            chat.find(".ward-chat-input").val($(this).text()).trigger("focus");
        });
    }

    function bindChatPreview(chat) {
        const preview = chat.find(".ward-preview-backdrop");
        const closePreview = () => { preview.prop("hidden", true); chat.find(".ward-preview-body").empty(); };
        chat.find(".ward-preview-close").on("click", closePreview);
        preview.on("click", event => { if (event.target === preview[0]) closePreview(); });
        preview.on("keydown", event => { if (event.key === "Escape") closePreview(); });
        chat.on("click", ".ward-source-link", async function (event) {
            if ((this.dataset.filename || "").toLowerCase().endsWith(".docx")) return;
            event.preventDefault();
            const document = decodeURIComponent(this.dataset.document);
            const pageNumber = this.dataset.page;
            preview.prop("hidden", false);
            chat.find(".ward-preview-title").text("Đang mở tài liệu…");
            chat.find(".ward-preview-body").text("Đang tải nội dung…");
            chat.find(".ward-preview-close").trigger("focus");
            try {
                const {message: source} = await frappe.call({method: "social_welfare.rag.source_preview", args: {document}});
                chat.find(".ward-preview-title").text(source.filename);
                const body = chat.find(".ward-preview-body").empty();
                if (source.pdf) {
                    const pdfSource = sourceUrl({document, page: pageNumber, filename: source.filename});
                    $('<iframe title="Tài liệu PDF"></iframe>').attr("src", pdfSource).appendTo(body);
                } else {
                    $('<div class="ward-preview-text"></div>').text(source.content || "Tài liệu không có nội dung văn bản.").appendTo(body);
                    if (source.truncated) $('<p class="ward-preview-note">Nội dung quá dài; bản xem trước hiển thị 300.000 ký tự đầu.</p>').appendTo(body);
                }
            } catch (error) {
                chat.find(".ward-preview-body").text("Không mở được tài liệu. Vui lòng thử lại.");
            }
        });
    }

    function bindChatAsk(chat) {
        const messages = chat.find(".ward-chat-messages");
        chat.find(".ward-chat-form").on("submit", async function (event) {
            event.preventDefault();
            const input = chat.find(".ward-chat-input");
            const question = input.val().trim();
            if (!question) return;
            const button = $(this).find("button");
            button.prop("disabled", true);
            messages.find(".ward-chat-hint").remove();
            messages.append($('<div class="ward-chat-message ward-chat-user"></div>').text(question));
            input.val("");
            chat.find(".ward-chat-status").text("Đang tìm tài liệu và tạo câu trả lời…");
            try {
                const {message: result} = await frappe.call({method: "social_welfare.rag.ask", args: {question}});
                const reply = $('<div class="ward-chat-message ward-chat-answer"></div>');
                $("<div></div>").html(renderAnswer(result.answer)).appendTo(reply);
                if (result.sources.length) {
                    const sources = $('<small class="ward-chat-sources"></small>').appendTo(reply);
                    $('<span class="ward-chat-sources-label">Tài liệu tham khảo:</span>').appendTo(sources);
                    result.sources.forEach(source => {
                        $('<a class="ward-source-link" target="_blank" rel="noopener noreferrer"></a>')
                            .attr("href", sourceUrl(source))
                            .attr("data-document", encodeURIComponent(source.document))
                            .attr("data-page", source.page || "")
                            .attr("data-filename", source.filename)
                            .text(source.filename.replaceAll("_", " "))
                            .appendTo(sources);
                    });
                }
                messages.append(reply);
                chat.find(".ward-chat-status").text("");
            } catch (error) {
                messages.append($('<div class="ward-chat-message ward-chat-answer"></div>').text("Không thể trả lời lúc này. Vui lòng thử lại."));
                chat.find(".ward-chat-status").text("");
            } finally {
                button.prop("disabled", false);
                messages.scrollTop(messages[0].scrollHeight);
                input.trigger("focus");
            }
        });
    }

    function bindChatUpload(chat) {
        chat.find(".ward-chat-upload").on("click", () => {
            new frappe.ui.FileUploader({
                is_private: 1,
                on_success: async file => {
                    try {
                        await frappe.call({method: "social_welfare.rag.index_file", args: {file_url: file.file_url}});
                        frappe.show_alert({message: "Đã nhận tài liệu. Hệ thống đang tạo chỉ mục.", indicator: "green"});
                    } catch (error) {
                        frappe.msgprint("Không thể nạp tài liệu. Hãy kiểm tra định dạng tệp và cấu hình trợ lý tài liệu.");
                    }
                },
            });
        });
    }

    mountChat();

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
