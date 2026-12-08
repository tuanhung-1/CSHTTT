# Trợ lý tài liệu trong app An sinh xã hội

Chat box xuất hiện trên mọi trang Desk cho tài khoản đã đăng nhập, không phụ thuộc role, và giữ cuộc trò chuyện khi chuyển trang trong Desk. Guest không được dùng chat. Phần RAG tra cứu tài liệu chính sách do Administrator nạp. Tài liệu nạp là nguồn dùng chung cho mọi người dùng đã đăng nhập; chỉ nạp nội dung được phép chia sẻ cho họ.
Các câu hỏi gợi ý hiện ngay dưới lời chào khi mới mở chat và biến mất sau câu hỏi đầu tiên. Các lời chào, cảm ơn, tạm biệt và câu hỏi ngắn về trợ lý được trả lời ngay, kể cả khi chưa có API key hoặc tài liệu. Câu hỏi có nội dung nghiệp vụ vẫn đi qua luồng ERP/RAG.
Chat còn trả lời trực tiếp câu hỏi ERP về số hộ nghèo/cận nghèo theo phân loại đang có hiệu lực, danh sách tên chủ hộ, và tra cứu hộ theo tên chủ hộ hoặc mã `HH-...`. Các truy vấn này dùng quyền Frappe của người hỏi; câu trả lời ERP được tạo từ dữ liệu truy vấn, không gửi hồ sơ hộ cho Gemini. Tên khớp nhiều hộ sẽ yêu cầu xác định rõ hơn.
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

Administrator bấm **Nạp tài liệu RAG** trong dashboard để đưa tài liệu vào kho dùng chung. Tệp tải mới được Frappe lưu riêng tư, không có lựa chọn đổi sang public; bản sao tệp gốc, thông tin tệp, các đoạn nội dung và vector được lưu trong MariaDB của site. Mọi role đã đăng nhập có thể hỏi và mở tài liệu qua endpoint RAG; Guest không được truy cập chat hoặc endpoint này. Tác vụ nền `long` tách đoạn, gọi Gemini embedding 768 chiều rồi cập nhật trạng thái tài liệu. Dashboard hiện trạng thái xử lý hoặc lỗi, và thông báo khi tài liệu sẵn sàng. Chờ tác vụ hoàn tất trước khi đặt câu hỏi RAG. Câu hỏi và các đoạn nguồn tìm thấy được gửi đến Gemini API.

Administrator bấm nút **Tài liệu** trên đầu chatbox để mở bảng danh sách toàn bộ tài liệu đã nạp. Bảng chia thành ba mục **Đối tượng**, **Chính sách cá nhân** và **Chính sách hộ gia đình**. Tài liệu cũ có mã CN được xếp vào chính sách cá nhân, mã HG vào chính sách hộ gia đình; tài liệu khác vào Đối tượng. Khi nạp tài liệu mới, có thể để **Tự nhận diện theo mã tệp** hoặc chọn mục trước khi bấm **Nạp vào mục**. Bảng có tìm kiếm theo tên, trạng thái, nút **Mở xem** và **Xóa khỏi RAG**. **Mở xem** truy cập trực tiếp tệp gốc: PDF mở trong tab trình duyệt; DOCX có thể được tải xuống để mở bằng ứng dụng tài liệu. Xóa loại bỏ bản sao và vector khỏi bảng RAG; tệp Frappe riêng tư gốc vẫn được giữ để tránh xóa nhầm tệp đang dùng ở nơi khác. Không thể xóa tài liệu khi tác vụ lập chỉ mục còn chạy. Người dùng khác không có quyền mở bảng hoặc gọi API xóa.

Chỉ nạp tài liệu được phép chia sẻ cho mọi role đã đăng nhập; không đưa dữ liệu cá nhân lên kho nguồn chung. Các tệp đã tải lên ở chế độ public trước thay đổi này vẫn cần được chuyển sang private trên site. Nếu đổi embedding model hoặc số chiều embedding, cần tạo lại chỉ mục và cập nhật schema vector tương ứng.
