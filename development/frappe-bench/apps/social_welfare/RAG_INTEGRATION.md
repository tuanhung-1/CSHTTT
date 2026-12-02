# Trợ lý tài liệu trong app An sinh xã hội

Trang **Công việc an sinh xã hội** có hộp chat cho Administrator và bốn role của app. Phần RAG tra cứu tài liệu chính sách do Administrator nạp. Tài liệu nạp là nguồn dùng chung cho mọi role; chỉ nạp nội dung được phép chia sẻ cho cả bốn role.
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

Administrator mở trang home, chọn **Nạp tài liệu**, tải PDF có lớp chữ, DOCX, TXT hoặc Markdown. Tệp được lưu riêng tư trong Frappe; tác vụ nền `long` tách đoạn, gọi Gemini embedding 768 chiều, rồi lưu đoạn và vector trong hai bảng `sw_rag_document` và `sw_rag_chunk` thuộc MariaDB của site. Chờ tác vụ hoàn tất trước khi đặt câu hỏi. Câu hỏi và các đoạn nguồn tìm thấy được gửi đến Gemini API.

Không đưa tài liệu chứa dữ liệu cá nhân lên kho nguồn chung. Nếu đổi embedding model hoặc số chiều embedding, cần tạo lại chỉ mục và cập nhật schema vector tương ứng.
