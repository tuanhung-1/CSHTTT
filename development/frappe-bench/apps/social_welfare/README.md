### Social Welfare

Ward-level social welfare management system

### Installation

App này nằm trong monorepo ERPNext/MariaDB của nhóm. Đọc [hướng dẫn code-first](../../../../docs/an-sinh-xa-hoi/CODE_FIRST.md) và [tài liệu bàn giao](../../../../docs/an-sinh-xa-hoi/PROJECT_HANDOFF.md).

Khi Bench đã đăng ký package `social_welfare` và site đã được tạo:

```bash
cd /workspace/development/frappe-bench
bench --site development.localhost install-app social_welfare
bench --site development.localhost migrate
```

Lệnh trên không tạo môi trường Bench mới. Không dùng `bench get-app` trỏ vào repo monorepo gốc; đây không phải repository độc lập của riêng app. User và dữ liệu nghiệp vụ do mỗi máy tự tạo.

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/social_welfare
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit

### Hỏi đáp dữ liệu ERP

`social_welfare.rag.ask(question, attachment=None, conversation_id=None)` định tuyến xã giao,
đối chiếu chính sách, truy vấn ERP và tìm tài liệu. Tầng ERP dùng `erp_questions.py`; hợp đồng
17 DocType và các trường được đọc nằm trong `erp_chat_schema.py`.

- Gemini phân tích câu tự nhiên thành JSON: đối tượng, hành động, bộ lọc, mã/tên, liên kết,
  thời điểm, nhóm thống kê. Python kiểm tra rồi thực thi; mô hình không được gửi SQL.
- Khi Gemini không hoạt động, bộ nhận diện tiếng Việt trong `recognize()` xử lý các mẫu đã hỗ trợ.
  Bộ quy tắc này không bảo đảm hiểu mọi cách diễn đạt hoặc mọi điều kiện phối hợp.
- Hỗ trợ xem chi tiết, danh sách, đếm, tổng/trung bình/min/max, đếm theo nhóm,
  lý do kết quả rà soát và danh sách con của đợt phê duyệt.
- Lọc trạng thái theo đúng từng DocType; giới tính, tuổi, thu nhập, thành viên, tổ dân phố,
  thời gian (hôm nay/hôm qua/tháng/năm), người được giao và hồ sơ liên quan.
- Các liên kết được giải quyết qua tối đa ba bước, kiểm tra quyền ở mỗi bước.
  Ví dụ chương trình → phiên bản chính sách; hộ → chi trả; công dân → nhóm đối tượng.
- Phân loại hộ dùng lịch sử còn hiệu lực, bỏ bản cũ chưa rõ kỳ và bản đã hủy.
- `conversation_id` do giao diện tạo, lưu truy vấn gần nhất (DocType, mã liên quan, bộ lọc,
  ngày hiệu lực và số kết quả) trong cache theo thời hạn phiên đăng nhập Frappe, tách theo
  người dùng và phiên đăng nhập. Mọi hoạt động đã đăng nhập gia hạn ngữ cảnh theo phiên;
  đăng xuất sẽ xóa ngữ cảnh của phiên đó. Mã cuộc chat lưu trong sessionStorage để tải lại
  trang trong cùng tab vẫn tiếp tục được truy vấn trước; không còn hạn riêng 30 phút.
  Sau câu đếm, có thể hỏi tiếp “liệt kê giúp tôi”, “kể tên các phiên bản đó” hoặc “cho tôi
  xem danh sách” để đổi sang liệt kê cùng phạm vi. Mỗi lượt vẫn truy vấn lại và kiểm tra
  quyền hiện tại; không dùng câu trả lời cũ làm dữ liệu. Nếu chỉ có một kết quả, lưu thêm
  mã để hiểu “hộ này”; không chọn ngầm một hồ sơ từ danh sách nhiều kết quả. Câu hỏi ERP
  độc lập thay truy vấn trước; chuyển sang câu hỏi tài liệu sẽ xóa ngữ cảnh ERP.
- Tất cả truy vấn dùng `frappe.get_list`, giữ quyền dòng và quyền trường. Danh sách trường
  loại trừ CCCD, điện thoại, tệp, JSON snapshot và bảng hệ thống. Bảng con được đọc qua
  bản ghi cha đã kiểm tra quyền. Tối đa 50 kết quả hiển thị; vượt 10.000 bản ghi phải thu hẹp,
  không tính tổng/đếm trên dữ liệu bị cắt rồi coi là kết quả đầy đủ.
- Kết quả ERP được trình bày trực tiếp từ dữ kiện đã kiểm tra. Không tìm thấy khoản chi
  không đồng nghĩa với chưa nhận tiền. Chatbot không ghi, duyệt hoặc chi trả hồ sơ.

Một số câu thử:

| Nhóm | Câu hỏi |
| --- | --- |
| Hộ/công dân | Hộ HH-2026-001 có bao nhiêu thành viên? / Liệt kê công dân nữ từ 60 tuổi |
| Phân loại | Có bao nhiêu hộ nghèo và cận nghèo? / Phân loại hộ HH-2026-001 tại ngày 01/12/2026 |
| Nhóm đối tượng | Công dân CT-001 thuộc nhóm nào? |
| Chương trình | Chương trình nào đang mở? |
| Hồ sơ | Liệt kê hồ sơ hỗ trợ chờ phê duyệt / Hồ sơ mã HS-001 đang ở bước nào? |
| Rà soát | Đợt ER-00001 có bao nhiêu người đủ điều kiện? / Vì sao kết quả RES-00001 cần xác minh? |
| Xác minh | Hồ sơ xác minh nào giao cho tôi? / Lịch sử xử lý của hộ HH-2026-001 |
| Phê duyệt | Danh sách đối tượng trong đợt phê duyệt AB-00001 |
| Chi trả | Hộ HH-2026-001 đã nhận tiền chưa? / Tổng chi trả đã nhận tháng này |
| Chính sách ERP | Chương trình mã CTHT-001 áp dụng phiên bản chính sách nào? |
| Hội thoại tiếp | Sau khi tra một hộ: Hộ này đã nhận tiền chưa? |

Kiểm tra ngoại tuyến từ thư mục gốc repository (dùng schema thật, mô phỏng Frappe và Gemini,
không sửa database):

```bash
python3 development/frappe-bench/apps/social_welfare/social_welfare/tests/test_erp_questions.py
```

Khi triển khai, cập nhật mã Python và asset `ward_chat.js`; khởi động lại web/worker theo
cách chạy Bench của môi trường để tiến trình nhận mã mới. Không cần thay schema database.

### Đối chiếu hồ sơ với chính sách

Tầng `policy_comparison.py` chạy trước truy vấn ERP trong `rag.ask()`. Nhận diện ý định
đối chiếu thay vì chỉ dựa vào việc câu chứa hai mã. Hỗ trợ hộ, công dân và hồ sơ liên kết
(`Support Application`, `Eligibility Result`, `Verification Case`), đối chiếu với:

- `Policy`: chọn duy nhất phiên bản đã phê duyệt, đang hoạt động và có hiệu lực tại ngày xét.
- `Policy Version`: kiểm tra đúng phiên bản người dùng chọn; không tự đổi bản nháp sang bản khác.
- `Support Program`: dùng phiên bản và ngày chốt đã gắn cho chương trình, đồng thời xét điều
  kiện đối tượng của chương trình.
- Tài liệu có mã `CN…` hoặc `HG…`: lấy tài liệu đã nạp, đưa các dữ kiện ERP được phép đọc cho
  Gemini và yêu cầu trích dẫn. Đây là đối chiếu tham khảo từ văn bản.

Nhánh ERP không cần LLM để kết luận phép kiểm tra. Quy tắc được kiểm tra theo nhóm đối
tượng, tuổi tròn, phân loại hộ còn hiệu lực và mã tổ dân phố. Kết quả phân biệt `PASS`,
`FAIL`, `UNKNOWN` ở từng điều kiện, với trạng thái tổng hợp `MATCH`, `NOT_MATCH`,
`INSUFFICIENT`. Quy tắc không bắt buộc không chặn kết quả chung. Thiếu dữ liệu được xử lý
theo cấu hình `missing_behavior`, nhưng dữ liệu không có quyền đọc luôn là chưa đủ căn cứ.
Danh sách nhóm trống không chứng minh không thuộc nhóm. Kết luận âm về nhóm phải có căn cứ
xác minh; người chỉ đọc phạm vi hồ sơ được giao không được suy ra kết luận âm từ dữ liệu thiếu.

Câu hỏi mẫu:

- Đối chiếu hộ HH-2026-001 với chính sách DEMO-POLICY-DISASTER-2026.
- Công dân CT-000001 có đủ điều kiện theo PV-00010 tại ngày 10/12/2026 không?
- Đối chiếu hồ sơ mã HS-001 với chính sách CS-01.
- Hộ HH-2026-001 có phù hợp chương trình mã CTHT-01 không?
- Hộ HH-2026-001 có đủ điều kiện theo tài liệu HG01 không?
- Câu tiếp: Vì sao? / Thiếu thông tin gì? / Liệt kê điều kiện chưa đạt. / Dùng PV-00010.

Ngữ cảnh đối chiếu sử dụng cùng phiên chat ERP: giữ hồ sơ, chính sách và ngày xét, truy vấn
lại dữ kiện theo quyền mỗi lượt. Nếu thiếu mã thì hỏi lại; nhiều hồ sơ/chính sách trong một
lượt hoặc nhiều phiên bản đồng thời hiệu lực phải được xác định rõ trước khi kết luận.
Tài liệu trùng mã phải chọn tên tệp trong dấu ngoặc kép, ví dụ `Dùng "HG01-a.pdf"`.
Giới hạn tài liệu là 40 đoạn hoặc 48.000 ký tự; phần bị giới hạn phải được nêu rõ và không
được coi là đã kiểm tra toàn bộ điều kiện. Câu trả lời thiếu trích dẫn không được dùng.

Chatbot không tạo kết quả rà soát, gửi xác minh, phê duyệt hoặc chi trả khi đối chiếu.
Kết quả chỉ mô tả mức khớp dữ kiện với cấu hình hoặc tài liệu đã đọc, không thay thế quyết
định nghiệp vụ chính thức. Giao diện có liên kết tới chính sách, phiên bản và quy tắc làm căn cứ.

Nếu site cũ chưa có `Policy Rule.household_classification`, đồng bộ riêng DocType bằng
`frappe.reload_doc("social_welfare", "doctype", "policy_rule", force=True)` hoặc quy trình
migrate của môi trường. Quy tắc cũ chưa có `beneficiary_type` sẽ được báo cần rà soát cấu
hình, không tự bỏ qua hoặc tự suy đoán loại đối tượng. Trên dữ liệu DEMO đã kiểm tra,
`PR-00011` của `DEMO-POLICY-DISASTER-2026` đang thiếu trường này.
