(() => {
    const escape = value => frappe.utils.escape_html(String(value == null ? "" : value));
    function conversationId() {
        const key = `social_welfare:chat:${frappe.session.user}`;
        const fresh = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, "0")).join("");
        try {
            let id = sessionStorage.getItem(key);
            if (!id || !/^[a-f0-9]{32}$/.test(id)) {
                id = fresh();
                sessionStorage.setItem(key, id);
            }
            return id;
        } catch {
            return fresh();
        }
    }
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
    function mountChat() {
        const canManage = frappe.session.user === "Administrator" || (frappe.user_roles || []).includes("Social Welfare Manager");
        const chat = $('<div class="ward-chat-root"></div>').html(`
            <div class="ward-chat-widget">
                <div class="ward-chat-launchers">
                    <button type="button" class="ward-rag-trigger ward-rag-shortcut" aria-haspopup="dialog" aria-controls="ward-rag-dialog">Tài liệu RAG</button>
                    <button type="button" class="ward-chat-launcher" aria-label="Mở trợ lý an sinh" aria-expanded="false" aria-controls="ward-chat-panel"><span aria-hidden="true">✦</span><span>Hỏi trợ lý</span></button>
                </div>
                <section class="ward-chat-panel" id="ward-chat-panel" aria-label="Trợ lý tài liệu an sinh" hidden>
                    <header class="ward-chat-heading"><span class="ward-chat-avatar" aria-hidden="true">AS</span>
                        <div class="ward-chat-identity"><h2>Trợ lý an sinh</h2><p><span class="ward-chat-dot"></span> Tài liệu và dữ liệu ERP theo quyền</p></div>
                        <button type="button" class="ward-chat-manage ward-rag-trigger" aria-haspopup="dialog" aria-controls="ward-rag-dialog" aria-label="${canManage ? "Quản lý" : "Xem"} tài liệu RAG">Tài liệu</button>
                        <button type="button" class="ward-chat-close" aria-label="Thu gọn trợ lý">×</button>
                    </header>
                    <div class="ward-chat-messages" role="log" aria-live="polite">
                        <div class="ward-chat-message ward-chat-answer ward-chat-hint">Xin chào! Bạn có thể hỏi về chính sách hoặc số liệu hộ gia đình trong ERP.</div>
                        <div class="ward-chat-suggestions" aria-label="Câu hỏi gợi ý"><button type="button">Xin chào</button><button type="button">Bạn có thể giúp gì?</button><button type="button">Có bao nhiêu hộ nghèo và cận nghèo?</button><button type="button">Liệt kê hộ có thu nhập dưới 1 triệu</button><button type="button">Điều kiện nhận hỗ trợ là gì?</button></div>
                    </div>
                    <div class="ward-chat-attachment" hidden><span class="ward-chat-attachment-name"></span><button type="button" class="ward-chat-attachment-remove" aria-label="Bỏ tệp đính kèm">×</button></div>
                    <form class="ward-chat-form"><button type="button" class="ward-chat-upload" title="Đính kèm tệp cho câu hỏi" aria-label="Đính kèm tệp cho câu hỏi">＋</button><input class="ward-chat-input" type="text" maxlength="2000" required placeholder="Nhập câu hỏi của bạn…" aria-label="Câu hỏi" />
                    <button type="submit" class="ward-chat-send" aria-label="Gửi câu hỏi">➤</button></form>
                    <p class="ward-chat-status" aria-live="polite"></p>
                </section>
            </div>
            <div class="ward-rag-backdrop" hidden>
                <section class="ward-rag-dialog" id="ward-rag-dialog" role="dialog" aria-modal="true" aria-label="${canManage ? "Quản lý" : "Xem"} tài liệu RAG">
                    <header class="ward-rag-heading"><div><h2>${canManage ? "Quản lý" : "Xem"} tài liệu RAG</h2><p>${canManage ? "Nạp, xem và xóa tài liệu trong kho tri thức của trợ lý." : "Xem các tài liệu trong kho tri thức của trợ lý."}</p></div>
                        <button type="button" class="ward-rag-close" aria-label="Đóng bảng tài liệu">×</button></header>
                    <div class="ward-rag-toolbar"><div class="ward-rag-counts" aria-live="polite"></div>
                        <div class="ward-rag-tools"><input class="ward-rag-search" type="search" placeholder="Tìm tên tài liệu…" aria-label="Tìm tài liệu" />
                            <select class="ward-rag-category" aria-label="Lọc tài liệu theo mục"><option value="auto">Tất cả tài liệu</option><option value="subject">Đối tượng</option><option value="individual">Chính sách cá nhân</option><option value="household">Chính sách hộ gia đình</option></select>
                            ${canManage ? '<button type="button" class="ward-rag-upload">＋ Nạp tài liệu</button>' : ""}<button type="button" class="ward-rag-refresh">Làm mới</button></div>
                        <p class="ward-rag-upload-status" aria-live="polite"></p></div>
                    <div class="ward-rag-list" aria-live="polite"></div>
                </section>
            </div>
            <div class="ward-preview-backdrop" hidden>
                <section class="ward-preview-dialog" role="dialog" aria-modal="true" aria-label="Đọc tài liệu nguồn">
                    <header class="ward-preview-heading">
                        <h2 class="ward-preview-title">Tài liệu nguồn</h2>
                        <a class="ward-preview-download ward-rag-action" download>Tải tệp gốc</a>
                        <button type="button" class="ward-preview-close" aria-label="Đóng tài liệu">×</button>
                    </header>
                    <div class="ward-preview-body"></div>
                </section>
            </div>`).appendTo(document.body);
        bindChatPanel(chat);
        bindChatPreview(chat);
        bindChatDocuments(chat, canManage);
        const state = {
            attachment: null,
            conversationId: conversationId(),
        };
        bindChatAsk(chat, state);
        bindChatAttachment(chat, state);
    }

    function bindChatPanel(chat) {
        const panel = chat.find(".ward-chat-panel");
        const launcher = chat.find(".ward-chat-launcher");
        const launchers = chat.find(".ward-chat-launchers");
        const setChatOpen = open => {
            panel.prop("hidden", !open);
            launchers.prop("hidden", open);
            launcher.attr("aria-expanded", String(open));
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
        const body = chat.find(".ward-preview-body");
        const download = chat.find(".ward-preview-download").hide();
        let opener;
        let request = 0;
        let wordPreviewUrl;
        const clearBody = () => {
            body.empty();
            if (wordPreviewUrl) URL.revokeObjectURL(wordPreviewUrl);
            wordPreviewUrl = undefined;
        };
        const closePreview = () => {
            request++;
            preview.prop("hidden", true);
            clearBody();
            opener?.focus();
        };
        chat.find(".ward-preview-close").on("click", closePreview);
        preview.on("click", event => { if (event.target === preview[0]) closePreview(); });
        preview.on("keydown", event => { if (event.key === "Escape") closePreview(); });
        chat.on("click", ".ward-source-link, .ward-rag-preview", async function (event) {
            event.preventDefault();
            opener = this;
            const currentRequest = ++request;
            const document = decodeURIComponent(this.dataset.document);
            const pageNumber = this.dataset.page;
            download.hide();
            preview.prop("hidden", false);
            chat.find(".ward-preview-title").text("Đang mở tài liệu…");
            clearBody();
            body.text("Đang tải nội dung…");
            chat.find(".ward-preview-close").trigger("focus");
            try {
                const {message: source} = await frappe.call({method: "social_welfare.rag.source_preview", args: {document}});
                if (currentRequest !== request) return;
                chat.find(".ward-preview-title").text(source.filename);
                download.attr("href", sourceUrl({document, filename: source.filename})).show();
                body.empty();
                if (source.pdf) {
                    const pdfSource = sourceUrl({document, page: pageNumber, filename: source.filename});
                    $('<iframe title="Tài liệu PDF"></iframe>').attr("src", pdfSource).appendTo(body);
                    return;
                }
                if (source.filename.toLowerCase().endsWith(".docx")) {
                    body.text("Đang dựng bản xem Word…");
                    const params = new URLSearchParams({document});
                    const response = await fetch("/api/method/social_welfare.rag.source_word_preview?" + params)
                        .catch(() => null);
                    if (response?.ok && response.headers.get("Content-Type")?.startsWith("application/pdf")) {
                        const pdf = await response.blob();
                        if (currentRequest !== request) return;
                        wordPreviewUrl = URL.createObjectURL(pdf);
                        $('<iframe title="Bản xem tài liệu Word"></iframe>').attr("src", wordPreviewUrl).appendTo(body.empty());
                        return;
                    }
                    if (currentRequest !== request) return;
                    $('<p class="ward-preview-note">Chưa mở được bố cục Word. Bạn có thể đọc văn bản bên dưới hoặc tải tệp gốc.</p>').appendTo(body.empty());
                }
                $('<div class="ward-preview-text"></div>').text(source.content || "Tài liệu không có nội dung văn bản.").appendTo(body);
                if (source.truncated) $('<p class="ward-preview-note">Nội dung quá dài; bản xem trước hiển thị 300.000 ký tự đầu.</p>').appendTo(body);
            } catch (error) {
                if (currentRequest === request) body.text("Không mở được tài liệu. Vui lòng thử lại.");
            }
        });
    }

    function bindChatDocuments(chat, canManage) {
        const backdrop = chat.find(".ward-rag-backdrop");
        const list = chat.find(".ward-rag-list");
        const search = chat.find(".ward-rag-search");
        const categoryFilter = chat.find(".ward-rag-category");
        let documents = [];
        const statusLabel = {ready: "Sẵn sàng", pending: "Đang xử lý", failed: "Có lỗi"};
        const categories = [{value: "subject", label: "Đối tượng"}, {value: "individual", label: "Chính sách cá nhân"}, {value: "household", label: "Chính sách hộ gia đình"}];
        let opener;
        const close = () => { backdrop.prop("hidden", true); opener?.focus(); };

        function render() {
            const selectedCategory = categoryFilter.val();
            const query = search.val().trim().toLocaleLowerCase("vi");
            const categoryOf = row => categories.some(item => item.value === row.category) ? row.category : "subject";
            const rows = documents.filter(row =>
                (selectedCategory === "auto" || categoryOf(row) === selectedCategory)
                && row.file_name.toLocaleLowerCase("vi").includes(query));
            const counts = chat.find(".ward-rag-counts").empty();
            const totals = {
                ready: rows.filter(row => row.status === "ready").length,
                pending: rows.filter(row => row.status === "pending").length,
                failed: rows.filter(row => row.status === "failed").length,
            };
            $(`<span class="ward-rag-count">Tổng ${rows.length}</span>`).appendTo(counts);
            Object.entries(totals).forEach(([status, count]) => {
                if (count) $('<span class="ward-rag-count"></span>').text(`${statusLabel[status]} ${count}`).appendTo(counts);
            });
            list.empty();
            if (!rows.length && query) {
                $('<div class="ward-rag-empty"></div>').text("Không tìm thấy tài liệu phù hợp.").appendTo(list);
                return;
            }
            categories.filter(category => selectedCategory === "auto" || category.value === selectedCategory).forEach(category => {
                const sectionRows = rows.filter(row => categoryOf(row) === category.value);
                const section = $('<section class="ward-rag-section"></section>').appendTo(list);
                $('<h3 class="ward-rag-section-title"></h3>').text(`${category.label} (${sectionRows.length})`).appendTo(section);
                if (!sectionRows.length) {
                    $('<p class="ward-rag-section-empty"></p>').text("Chưa có tài liệu trong mục này.").appendTo(section);
                }
                sectionRows.forEach(row => {
                    const card = $('<article class="ward-rag-item"></article>').appendTo(section);
                    const main = $('<div class="ward-rag-item-main"></div>').appendTo(card);
                    $('<span class="ward-rag-file-icon" aria-hidden="true">▣</span>').appendTo(main);
                    const info = $('<div class="ward-rag-file-info"></div>').appendTo(main);
                    $('<h3></h3>').text(row.file_name).appendTo(info);
                    const meta = $('<div class="ward-rag-file-meta"></div>').appendTo(info);
                    $('<span class="ward-rag-state"></span>').addClass(`ward-rag-state-${row.status}`).text(statusLabel[row.status] || row.status).appendTo(meta);
                    if (row.created_at) $('<span></span>').text(String(row.created_at)).appendTo(meta);
                    if (row.error) $('<p class="ward-rag-error"></p>').text(row.error).appendTo(card);
                    const actions = $('<div class="ward-rag-actions"></div>').appendTo(card);
                    if (row.status === "ready" || canManage) {
                        $('<button type="button" class="ward-rag-action ward-rag-preview" aria-haspopup="dialog">Mở xem</button>')
                            .attr("data-document", encodeURIComponent(row.name))
                            .attr("aria-label", "Mở xem " + row.file_name)
                            .appendTo(actions);
                    } else {
                        $('<span class="ward-rag-unavailable">Chưa sẵn sàng</span>').appendTo(actions);
                    }
                    if (canManage) {
                        $('<button type="button" class="ward-rag-action ward-rag-delete">Xóa khỏi RAG</button>')
                            .attr("data-document", row.name)
                            .prop("disabled", row.status === "pending")
                            .attr("title", row.status === "pending" ? "Chờ xử lý xong rồi xóa" : "Xóa tài liệu và chỉ mục tìm kiếm")
                            .appendTo(actions);
                    }
                });
            });
        }

        async function refresh() {
            list.empty().text("Đang tải danh sách tài liệu…");
            try {
                const {message: rows} = await frappe.call({method: "social_welfare.rag.manage_documents"});
                documents = rows || [];
                render();
            } catch (error) {
                list.empty().text("Không tải được danh sách tài liệu. Hãy thử lại.");
            }
        }

        chat.find(".ward-rag-trigger").on("click", event => {
            opener = event.currentTarget;
            backdrop.prop("hidden", false);
            search.val("");
            chat.find(".ward-rag-close").trigger("focus");
            void refresh();
        });
        chat.find(".ward-rag-close").on("click", close);
        backdrop.on("click", event => { if (event.target === backdrop[0]) close(); });
        backdrop.on("keydown", event => { if (event.key === "Escape") close(); });
        search.on("input", render);
        categoryFilter.on("change", render);
        chat.find(".ward-rag-refresh").on("click", refresh);
        if (!canManage) return;
        chat.find(".ward-rag-upload").on("click", () => {
            const status = chat.find(".ward-rag-upload-status");
            const category = categoryFilter.val();
            const categoryLabel = categories.find(item => item.value === category)?.label || "tự nhận diện theo mã tệp";
            const uploader = new frappe.ui.FileUploader({
                dialog_title: `Nạp tài liệu: ${categoryLabel}`,
                make_attachments_public: false,
                allow_toggle_private: false,
                disable_file_browser: true,
                allow_web_link: false,
                allow_take_photo: false,
                allow_google_drive: false,
                allow_multiple: false,
                restrictions: {allowed_file_types: [".pdf", ".docx", ".txt", ".md"], max_file_size: 12 * 1024 * 1024, max_number_of_files: 1},
                upload_notes: category === "auto"
                    ? "Hệ thống tự phân loại theo mã tệp. Tài liệu dùng chung cho mọi tài khoản đã đăng nhập."
                    : `Tài liệu thuộc mục ${categoryLabel} và dùng chung cho mọi tài khoản đã đăng nhập.`,
                on_success: async file => {
                    status.text(`Đang lập chỉ mục ${file.file_name || "tài liệu"}…`);
                    try {
                        const args = {file_url: file.file_url};
                        if (category !== "auto") args.category = category;
                        const {message: indexed} = await frappe.call({method: "social_welfare.rag.index_file", args, type: "POST"});
                        await refresh();
                        for (let attempt = 0; attempt < 240; attempt++) {
                            await new Promise(resolve => setTimeout(resolve, 5000));
                            const {message: row} = await frappe.call({method: "social_welfare.rag.document_status", args: {document: indexed.name}});
                            if (row.status === "pending") continue;
                            status.text(row.status === "ready" ? `Đã nạp ${row.file_name} vào RAG.` : `Không xử lý được ${row.file_name}: ${row.error || "Vui lòng thử lại."}`);
                            await refresh();
                            return;
                        }
                        status.text("Tài liệu vẫn đang được xử lý. Bấm Làm mới để xem trạng thái.");
                    } catch (error) {
                        status.text("Không thể nạp tài liệu vào RAG. Hãy kiểm tra tệp và thử lại.");
                    }
                },
            });
            uploader.dialog.$wrapper.addClass("ward-rag-upload-dialog");
        });
        list.on("click", ".ward-rag-delete", async function () {
            const button = $(this);
            const document = button.attr("data-document");
            const row = documents.find(item => item.name === document);
            if (!row) return;
            if (!window.confirm(`Xóa “${row.file_name}” khỏi RAG? Tài liệu sẽ không còn được dùng để trả lời.`)) return;
            button.prop("disabled", true);
            try {
                await frappe.call({method: "social_welfare.rag.delete_document", args: {document}, type: "POST"});
                await refresh();
            } catch (error) {
                button.prop("disabled", false);
                chat.find(".ward-rag-upload-status").text("Không xóa được tài liệu. Hãy thử lại.");
            }
        });
    }

    function bindChatAsk(chat, state) {
        const messages = chat.find(".ward-chat-messages");
        chat.find(".ward-chat-form").on("submit", async function (event) {
            event.preventDefault();
            const input = chat.find(".ward-chat-input");
            const question = input.val().trim();
            if (!question) return;
            const attachment = state.attachment;
            const button = $(this).find(".ward-chat-send");
            button.prop("disabled", true);
            messages.find(".ward-chat-hint, .ward-chat-suggestions").remove();
            messages.append($('<div class="ward-chat-message ward-chat-user"></div>').text(question + (attachment ? `\n📎 ${attachment.filename}` : "")));
            input.val("");
            chat.find(".ward-chat-status").text(attachment ? "Đang đọc tệp đính kèm và tạo câu trả lời…" : "Đang tìm tài liệu và tạo câu trả lời…");
            try {
                const args = {question, conversation_id: state.conversationId};
                if (attachment) args.attachment = attachment.name;
                const {message: result} = await frappe.call({method: "social_welfare.rag.ask", args, type: "POST"});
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
                if (result.erp_sources?.length) {
                    const records = $('<small class="ward-chat-sources"></small>').appendTo(reply);
                    $('<span class="ward-chat-sources-label">Căn cứ trong ERP:</span>').appendTo(records);
                    result.erp_sources.forEach(record => {
                        $('<a target="_blank" rel="noopener noreferrer"></a>')
                            .attr("href", frappe.utils.get_form_link(record.doctype, record.name))
                            .text(record.name)
                            .appendTo(records);
                    });
                }
                if (result.attachment_truncated) $('<small class="ward-chat-truncated"></small>').text("Tệp dài; trợ lý đã đọc 60.000 ký tự đầu.").appendTo(reply);
                messages.append(reply);
                if (attachment && state.attachment?.name === attachment.name) {
                    state.attachment = null;
                    chat.find(".ward-chat-attachment").prop("hidden", true);
                }
                chat.find(".ward-chat-status").text("");
            } catch (error) {
                messages.append($('<div class="ward-chat-message ward-chat-answer"></div>').text("Không thể trả lời lúc này. Vui lòng thử lại."));
                if (!input.val()) input.val(question);
                chat.find(".ward-chat-status").text("");
            } finally {
                button.prop("disabled", false);
                messages.scrollTop(messages[0].scrollHeight);
                input.trigger("focus");
            }
        });
    }

    function bindChatAttachment(chat, state) {
        const chip = chat.find(".ward-chat-attachment");
        chat.find(".ward-chat-attachment-remove").on("click", () => {
            state.attachment = null;
            chip.prop("hidden", true);
            chat.find(".ward-chat-input").trigger("focus");
        });
        chat.find(".ward-chat-upload").on("click", () => {
            const uploader = new frappe.ui.FileUploader({
                dialog_title: "Đính kèm tệp cho câu hỏi",
                make_attachments_public: false,
                allow_toggle_private: false,
                disable_file_browser: true,
                allow_web_link: false,
                allow_take_photo: false,
                allow_google_drive: false,
                allow_multiple: false,
                restrictions: {allowed_file_types: [".pdf", ".docx", ".txt", ".md"], max_file_size: 12 * 1024 * 1024, max_number_of_files: 1},
                upload_notes: "Tệp riêng tư này chỉ dùng cho câu hỏi kế tiếp, không thêm vào kho RAG.",
                on_success: file => {
                    if (!file.name) {
                        frappe.msgprint("Không lấy được mã tệp đính kèm. Hãy thử lại.");
                        return;
                    }
                    state.attachment = {name: file.name, filename: file.file_name || "Tài liệu"};
                    chat.find(".ward-chat-attachment-name").text(`📎 ${state.attachment.filename}`);
                    chip.prop("hidden", false);
                    chat.find(".ward-chat-input").trigger("focus");
                },
            });
            uploader.dialog.$wrapper.addClass("ward-chat-attach-dialog");
        });
    }

    function ensureChat() {
        if (!frappe.session?.user || frappe.session.user === "Guest" || document.querySelector(".ward-chat-root")) return;
        mountChat();
    }

    $(document).on("page-change.ward-chat", ensureChat);
    $(ensureChat);
})();
