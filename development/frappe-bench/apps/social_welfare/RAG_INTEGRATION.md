# Trợ lý tài liệu trong app An sinh xã hội

Chat box xuất hiện trên mọi trang Desk cho tài khoản đã đăng nhập, không phụ thuộc role, và giữ cuộc trò chuyện khi chuyển trang trong Desk. Guest không được dùng chat. Phần RAG tra cứu tài liệu chính sách do Administrator hoặc Social Welfare Manager nạp. Tài liệu nạp là nguồn dùng chung cho mọi người dùng đã đăng nhập; chỉ nạp nội dung được phép chia sẻ cho họ.
Các câu hỏi gợi ý hiện ngay dưới lời chào khi mới mở chat và biến mất sau câu hỏi đầu tiên. Các lời chào, cảm ơn, tạm biệt và câu hỏi ngắn về trợ lý được Gemini trả lời mà không tìm tài liệu; cần cấu hình API key. Câu hỏi có nội dung nghiệp vụ vẫn đi qua luồng ERP/RAG. Nếu không có tài liệu hoặc không có trích dẫn kiểm chứng được, Gemini trả lời theo tình trạng thiếu nguồn và không được tự bịa dữ kiện chính sách hay ERP.
Chat còn trả lời câu hỏi ERP về số hộ nghèo/cận nghèo theo phân loại đang có hiệu lực, danh sách tên chủ hộ, và tra cứu hộ theo tên chủ hộ hoặc mã `HH-...`. Các truy vấn này dùng quyền Frappe của người hỏi. Gemini dùng kết quả đã lọc theo quyền để trả lời thẳng câu hỏi. Khi liệt kê nhiều kết quả ERP, mỗi mục được trình bày trên một dòng riêng. Ví dụ, khi hỏi một hộ gồm những ai, câu trả lời nêu tên các thành viên được xem. Nếu chưa tạo được câu trả lời hợp lệ, chat dùng thông báo ngắn. Tên khớp nhiều hộ sẽ yêu cầu xác định rõ hơn.
Có thể hỏi thêm về bản ghi ERP theo mã hoặc yêu cầu liệt kê/đếm các DocType an sinh như Chính sách, Phiên bản chính sách, Chương trình hỗ trợ, Nhóm đối tượng, Công dân và Hồ sơ hỗ trợ. Ví dụ: “Chính sách mã 111 là gì?” hoặc “Liệt kê các chính sách”. Luồng này chỉ đọc qua `frappe.get_list`, giữ quyền DocType và quyền từng bản ghi của người hỏi; không thực thi SQL do mô hình tạo. Mọi kết quả truy vấn DocType và đối chiếu theo cấu hình ERP đều được gửi đến Gemini để giải thích, kể cả trường hợp không có dữ liệu hoặc thiếu quyền. Câu hỏi yêu cầu giải thích một mã chính sách HG/CN có tài liệu RAG sẵn sàng sẽ dùng đúng tài liệu đó và dẫn nguồn.
Câu hỏi như “Liệt kê các tài liệu trong RAG” đọc trực tiếp danh mục tài liệu đã nạp, hiển thị đủ tên và trạng thái của từng tệp. Câu “Có bao nhiêu chính sách trong RAG?” đếm các mã CN/HG duy nhất có tài liệu sẵn sàng, đồng thời cho biết số tệp tương ứng. Các câu này không được suy ra từ một vài đoạn tìm kiếm vector; không cần gọi Gemini.
Có thể đếm hoặc liệt kê hộ theo phân loại, thu nhập, số thành viên và tổ dân phố; hỏi thu nhập bình quân, hộ có thu nhập cao nhất/thấp nhất trong phạm vi được xem. Các câu hỏi Household chưa hỗ trợ sẽ hiện gợi ý những cách hỏi có thể dùng thay vì chuyển sang tìm tài liệu.

## Kích hoạt trên site đã có

Trong Dev Container, tại `/workspace/development/frappe-bench`:

```bash
bench --site development.localhost migrate
bench --site development.localhost clear-cache
bench start
```

Đặt `gemini_api_key` trong `sites/development.localhost/site_config.json` (hoặc biến môi trường `GEMINI_API_KEY` của tiến trình Bench). Có thể đặt thêm `rag_chat_model` và `rag_embed_model`; mặc định lần lượt là `gemini-3.5-flash-lite` và `gemini-embedding-001`. Không commit API key. Trên máy phát triển hiện tại, key và tên model đã được sao từ cấu hình RAG cục bộ sang site config.

Mọi tài khoản đã đăng nhập có thể bấm dấu **+** cạnh ô nhập chat để đính kèm một tệp PDF có lớp chữ, DOCX, TXT hoặc Markdown cho câu hỏi kế tiếp. Tệp được tải lên dưới chế độ riêng tư, chỉ chủ tệp được dùng làm ngữ cảnh câu hỏi, và không được thêm vào kho RAG. Chat hiện tên tệp đã chọn và có nút bỏ đính kèm. Nếu nội dung dài, trợ lý dùng 60.000 ký tự đầu và báo rõ trong câu trả lời. Nội dung tệp đính kèm và câu hỏi được gửi đến Gemini API.

Administrator hoặc Social Welfare Manager bấm **Nạp tài liệu RAG** trong dashboard để đưa tài liệu vào kho dùng chung. Tệp tải mới được Frappe lưu riêng tư, không có lựa chọn đổi sang public; bản sao tệp gốc, thông tin tệp, các đoạn nội dung và vector được lưu trong MariaDB của site. Mọi role đã đăng nhập có thể hỏi và mở tài liệu qua endpoint RAG; Guest không được truy cập chat hoặc endpoint này. Tác vụ nền `long` tách đoạn, gọi Gemini embedding 768 chiều rồi cập nhật trạng thái tài liệu. Dashboard hiện trạng thái xử lý hoặc lỗi, và thông báo khi tài liệu sẵn sàng. Chờ tác vụ hoàn tất trước khi đặt câu hỏi RAG. Câu hỏi và các đoạn nguồn tìm thấy được gửi đến Gemini API.

Mọi tài khoản đã đăng nhập có thể bấm **Tài liệu** trên đầu chatbox để mở bảng tài liệu RAG, lọc theo mục, tìm kiếm và mở tệp đã sẵn sàng. Chỉ Administrator hoặc Social Welfare Manager thấy nút **Nạp tài liệu** và **Xóa khỏi RAG**; API cũng kiểm tra quyền này. Ô chọn mục lọc ngay danh sách và số lượng hiển thị: **Tất cả tài liệu** hiện ba mục; **Đối tượng**, **Chính sách cá nhân** hoặc **Chính sách hộ gia đình** chỉ hiện tài liệu thuộc mục đã chọn. Tài liệu cũ có mã CN được xếp vào chính sách cá nhân, mã HG vào chính sách hộ gia đình; tài liệu khác vào Đối tượng. Khi nạp tài liệu mới, lựa chọn mục hiện tại cũng quyết định mục lưu; nếu đang chọn **Tất cả tài liệu**, hệ thống tự nhận diện theo mã tệp. **Mở xem** mở tài liệu ngay trong cửa sổ RAG. Bản xem PDF và DOCX hiển thị theo bố cục trang. Ứng dụng dùng LibreOffice trong container để tạo bản xem PDF tạm thời từ DOCX. Tệp TXT và Markdown hiển thị văn bản. Chọn **Tải tệp gốc** trong khung xem để lưu tệp. Xóa loại bỏ bản sao và vector khỏi bảng RAG; tệp Frappe riêng tư gốc vẫn được giữ để tránh xóa nhầm tệp đang dùng ở nơi khác. Không thể xóa tài liệu khi tác vụ lập chỉ mục còn chạy. Guest không thể mở bảng hoặc tệp nguồn.

Để bật bản xem Word trên container Debian, cài LibreOffice Writer và phông chữ tương thích:

    sudo apt-get update
    sudo apt-get install --no-install-recommends libreoffice-writer-nogui fonts-crosextra-carlito fonts-crosextra-caladea

Nếu công cụ dựng trang chưa có hoặc không đọc được tệp, ứng dụng hiển thị bản văn bản và vẫn cho tải tệp gốc.


Chỉ nạp tài liệu được phép chia sẻ cho mọi role đã đăng nhập; không đưa dữ liệu cá nhân lên kho nguồn chung. Các tệp đã tải lên ở chế độ public trước thay đổi này vẫn cần được chuyển sang private trên site. Nếu đổi embedding model hoặc số chiều embedding, cần tạo lại chỉ mục và cập nhật schema vector tương ứng.
