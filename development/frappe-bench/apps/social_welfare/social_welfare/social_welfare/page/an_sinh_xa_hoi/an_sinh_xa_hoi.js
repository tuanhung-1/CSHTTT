frappe.pages["an-sinh-xa-hoi"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({parent: wrapper, title: "Công việc an sinh", single_column: true});
    const root = $('<div class="ward-app" aria-live="polite"></div>').appendTo(page.main);
    const escape = frappe.utils.escape_html;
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
    const roleLabels = {
        "Social Welfare Officer": "Cán bộ an sinh", "Social Welfare Reviewer": "Người xác minh",
        "Social Welfare Manager": "Lãnh đạo phường", "Social Welfare Finance": "Cán bộ tài chính",
    };
    const list = (doctype, filters = {}) => {
        frappe.route_options = Object.keys(filters).length ? filters : null;
        frappe.set_route("List", doctype);
    };
    page.add_inner_button("Làm mới", () => wrapper.load_ward_dashboard());
    wrapper.load_ward_dashboard = async () => {
        root.html('<p class="ward-empty">Đang tải công việc của bạn…</p>');
        try {
            const {message: data} = await frappe.call("social_welfare.api.dashboard");
            const roles = data.roles.filter(role => roleLabels[role]);
            root.html(`
                <section class="ward-hero">
                    <div><div class="ward-eyebrow">AN SINH XÃ HỘI PHƯỜNG</div>
                    <h1>${escape(data.home_title)}</h1>
                    <p>Chọn công việc cần xử lý hoặc mở một danh sách để xem hồ sơ theo quyền của bạn.</p>
                    <div class="ward-role-list">${frappe.session.user === "Administrator" ? '<span>Quản trị hệ thống</span>' : roles.map(role => `<span>${escape(roleLabels[role])}</span>`).join("")}</div></div>
                    <div class="ward-hero-mark" aria-hidden="true">AS<br><small>AN SINH XÃ HỘI</small></div>
                </section>
                <section class="ward-cards" aria-label="Tổng quan công việc">${data.overview.map((card, index) => `
                    <button class="ward-card" data-doctype="${escape(card.doctype)}" data-filters="${escape(JSON.stringify(card.filters || {}))}">
                        <span class="ward-card-index">${String(index + 1).padStart(2, "0")}</span><strong>${Number(card.count).toLocaleString("vi-VN")}</strong>
                        <span class="ward-card-label">${escape(card.label)}</span><span class="ward-card-link">Mở danh sách →</span>
                    </button>`).join("")}</section>
                <div class="ward-body"><section class="ward-work"><div class="ward-section-title"><h2>Công việc cần xử lý</h2><span>Chỉ hiển thị việc thuộc vai trò của bạn</span></div>
                    ${data.queues.length ? data.queues.map(queue => `<article class="ward-task"><div class="ward-task-heading"><h3>${escape(queue.title)}</h3><button class="btn btn-sm btn-default ward-all" data-doctype="${escape(queue.doctype)}" data-filters="${escape(JSON.stringify(queue.filters || {}))}">Xem tất cả →</button></div>
                    ${queue.items.length ? `<div class="ward-task-list">${queue.items.map(item => `<button class="ward-task-row" data-doctype="${escape(queue.doctype)}" data-name="${escape(item.name)}"><div><strong>${escape(item.name)}</strong><small>${escape(item.subtitle || "")}</small></div><span class="ward-state">${escape(wardUI.label(item.status))}</span></button>`).join("")}</div>` : '<p class="ward-empty">Hiện chưa có mục nào cần xử lý.</p>'}</article>`).join("") : '<p class="ward-empty">Hiện chưa có hàng đợi cho vai trò này.</p>'}
                </section><aside class="ward-side"><h2>Thao tác nhanh</h2>
                    ${data.quick_actions.map((action, index) => `<button class="btn ${index === 0 ? "btn-primary" : "btn-default"} btn-block ward-quick-action" data-target="${escape(action.target)}" data-type="${escape(action.type)}" data-filters="${escape(JSON.stringify(action.filters || {}))}">${escape(action.label)}</button>`).join("")}
                    <div class="ward-guidance"><h3>Luồng hỗ trợ</h3><p>Tiếp nhận dữ liệu → Rà soát → Lập đợt trình → Lãnh đạo quyết định → Tài chính xác nhận chi.</p></div>
                </aside></div>
                <div class="ward-chat-widget">
                    <button type="button" class="ward-chat-launcher" aria-label="Mở trợ lý an sinh" aria-expanded="false" aria-controls="ward-chat-panel"><span aria-hidden="true">✦</span><span>Hỏi trợ lý</span></button>
                    <section class="ward-chat-panel" id="ward-chat-panel" aria-label="Trợ lý tài liệu an sinh" hidden>
                        <header class="ward-chat-heading"><span class="ward-chat-avatar" aria-hidden="true">AS</span>
                            <div class="ward-chat-identity"><h2>Trợ lý an sinh</h2><p><span class="ward-chat-dot"></span> Tài liệu và dữ liệu ERP theo quyền</p></div>
                            ${frappe.session.user === "Administrator" ? '<button type="button" class="ward-chat-upload" title="Nạp tài liệu" aria-label="Nạp tài liệu">＋</button>' : ""}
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
                </div>`);
            root.find(".ward-card,.ward-all").on("click", function () { list(this.dataset.doctype, JSON.parse(this.dataset.filters)); });
            root.find(".ward-task-row").on("click", function () { frappe.set_route("Form", this.dataset.doctype, this.dataset.name); });
            root.find(".ward-quick-action").on("click", function () {
                const {target, type, filters} = this.dataset;
                if (type === "new") frappe.new_doc(target);
                else if (type === "page") frappe.set_route(target);
                else list(target, JSON.parse(filters));
            });
            const messages = root.find(".ward-chat-messages");
            const panel = root.find(".ward-chat-panel");
            const launcher = root.find(".ward-chat-launcher");
            const setChatOpen = open => {
                panel.prop("hidden", !open);
                launcher.prop("hidden", open).attr("aria-expanded", String(open));
                if (open) root.find(".ward-chat-input").trigger("focus");
                else launcher.trigger("focus");
            };
            launcher.on("click", () => setChatOpen(true));
            root.find(".ward-chat-close").on("click", () => setChatOpen(false));
            root.find(".ward-chat-suggestions button").on("click", function () {
                root.find(".ward-chat-input").val($(this).text()).trigger("focus");
            });
            const preview = root.find(".ward-preview-backdrop");
            const closePreview = () => { preview.prop("hidden", true); root.find(".ward-preview-body").empty(); };
            root.find(".ward-preview-close").on("click", closePreview);
            preview.on("click", event => { if (event.target === preview[0]) closePreview(); });
            preview.on("keydown", event => { if (event.key === "Escape") closePreview(); });
            root.off("click.wardSource").on("click.wardSource", ".ward-source-link", async function (event) {
                if ((this.dataset.filename || "").toLowerCase().endsWith(".docx")) return;
                event.preventDefault();
                const document = decodeURIComponent(this.dataset.document);
                const pageNumber = this.dataset.page;
                preview.prop("hidden", false);
                root.find(".ward-preview-title").text("Đang mở tài liệu…");
                root.find(".ward-preview-body").text("Đang tải nội dung…");
                root.find(".ward-preview-close").trigger("focus");
                try {
                    const {message: source} = await frappe.call({method: "social_welfare.rag.source_preview", args: {document}});
                    root.find(".ward-preview-title").text(source.filename);
                    const body = root.find(".ward-preview-body").empty();
                    if (source.pdf) {
                        const pdfSource = sourceUrl({document, page: pageNumber, filename: source.filename});
                        $('<iframe title="Tài liệu PDF"></iframe>').attr("src", pdfSource).appendTo(body);
                    } else {
                        $('<div class="ward-preview-text"></div>').text(source.content || "Tài liệu không có nội dung văn bản.").appendTo(body);
                        if (source.truncated) $('<p class="ward-preview-note">Nội dung quá dài; bản xem trước hiển thị 300.000 ký tự đầu.</p>').appendTo(body);
                    }
                } catch (error) {
                    root.find(".ward-preview-body").text("Không mở được tài liệu. Vui lòng thử lại.");
                }
            });
            root.find(".ward-chat-form").on("submit", async function (event) {
                event.preventDefault();
                const input = root.find(".ward-chat-input");
                const question = input.val().trim();
                if (!question) return;
                const button = $(this).find("button");
                button.prop("disabled", true);
                messages.find(".ward-chat-hint").remove();
                messages.append($('<div class="ward-chat-message ward-chat-user"></div>').text(question));
                input.val("");
                root.find(".ward-chat-status").text("Đang tìm tài liệu và tạo câu trả lời…");
                try {
                    const {message: result} = await frappe.call({method: "social_welfare.rag.ask", args: {question}});
                    const reply = $('<div class="ward-chat-message ward-chat-answer"></div>');
                    $('<div></div>').html(renderAnswer(result.answer)).appendTo(reply);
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
                    root.find(".ward-chat-status").text("");
                } catch (error) {
                    messages.append($('<div class="ward-chat-message ward-chat-answer"></div>').text("Không thể trả lời lúc này. Vui lòng thử lại."));
                    root.find(".ward-chat-status").text("");
                } finally {
                    button.prop("disabled", false);
                    messages.scrollTop(messages[0].scrollHeight);
                    input.trigger("focus");
                }
            });
            root.find(".ward-chat-upload").on("click", () => {
                new frappe.ui.FileUploader({
                    is_private: 1,
                    on_success: async file => {
                        try {
                            await frappe.call({method: "social_welfare.rag.index_file", args: {file_url: file.file_url}});
                            frappe.show_alert({message: "Đã nhận tài liệu. Hệ thống đang tạo chỉ mục.", indicator: "green"});
                        } catch (error) {
                            frappe.msgprint("Không thể nạp tài liệu. Hãy kiểm tra định dạng và cấu hình RAG.");
                        }
                    },
                });
            });
        } catch (error) {
            root.html('<p class="ward-empty">Không tải được công việc. Hãy kiểm tra kết nối và chọn Làm mới.</p>');
        }
    };
};
frappe.pages["an-sinh-xa-hoi"].on_page_show = wrapper => {
    frappe.app.sidebar?.show_sidebar_for_module("Social Welfare");
    wrapper.load_ward_dashboard?.();
};
