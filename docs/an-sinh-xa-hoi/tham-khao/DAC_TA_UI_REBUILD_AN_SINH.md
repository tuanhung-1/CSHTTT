# Đặc tả thiết kế lại giao diện An sinh xã hội phường

Tài liệu tham khảo cho giai đoạn phác thảo UI, đối chiếu mã nguồn nhánh `thang` tại `5789807`. Các tuyến đường, trạng thái, quyền và nút nghiệp vụ bên dưới phản ánh mốc thiết kế đó. Tra [tổng quan nghiệp vụ](../TONG_QUAN_CHUC_NANG_VA_LUONG_VAI_TRO.md) và [kịch bản demo](../HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md) để dùng luồng hiện tại.

## 1. Mục tiêu và phạm vi

- Thiết kế ứng dụng web độc lập về diện mạo, mang tên **An sinh xã hội phường**. Vẫn dùng Frappe/ERPNext và MariaDB hiện tại cho dữ liệu, đăng nhập, quyền và nghiệp vụ.
- Dự án cần tiếp nhận hộ và công dân, phân loại và xác minh dữ liệu, cấu hình chính sách, rà soát hàng loạt, lập đợt, phê duyệt, ghi nhận chi và theo dõi báo cáo. Giữ luồng hồ sơ đơn lẻ để xử lý dữ liệu cũ.
- Thiết kế cho cán bộ phường thao tác hằng ngày. Ưu tiên biết **đang xử lý hồ sơ nào**, **vì sao có kết quả này**, **việc tiếp theo là gì**, **ai có quyền làm**.
- Toàn bộ giao diện nghiệp vụ gồm **15 danh sách, 15 màn hình hồ sơ, các biến thể tạo/sửa theo quyền, 2 trang Page riêng và 2 bảng con**. Thêm giao diện phiên đăng nhập, menu, trang đích workspace và các tình huống lỗi. Trang chính nghiệp vụ hiện có là `/desk/an-sinh-xa-hoi`, báo cáo là `/desk/bao-cao-tai-chinh`.
- Các màn hình quản trị chung của Frappe/ERPNext như User, Role, DocType, Customize Form, System Settings, Accounts, Stock và CRM thuộc hệ thống quản trị. Khi cần, giữ đường dẫn quản trị có phân quyền sang Desk cũ. Không đưa chúng vào sidebar của cán bộ. Nhóm không có trang tự phục vụ cho công dân, công cụ kế toán hay cổng chuyển tiền trong app này.
- RAG nằm ở nhánh khác và chưa tích hợp với `social_welfare`. Không đặt tab Chatbot, nút hỏi AI hoặc hiển thị câu trả lời AI trong bộ thiết kế này.
- Tài liệu chỉ dùng mã và dữ liệu minh họa. Khi thiết kế, không tải lên công cụ ngoài dữ liệu dân cư, giấy tờ, mật khẩu hoặc tệp sao lưu thật.

## 2. Bản đồ điều hướng và danh mục màn hình

### 2.1. Điều hướng theo vai trò hiện tại

Ký hiệu **O** = Officer / Cán bộ an sinh, **R** = Reviewer / Người xác minh, **M** = Manager / Lãnh đạo phường, **F** = Finance / Cán bộ tài chính. Mã role phía máy chủ lần lượt là `Social Welfare Officer`, `Social Welfare Reviewer`, `Social Welfare Manager`, `Social Welfare Finance`. Administrator dùng cho vận hành, kiểm tra hoặc quản trị.

Bảng này phản ánh **menu chính**, quyền truy cập thực tế còn do DocType và máy chủ kiểm tra. Ví dụ Finance có thể đọc hộ qua hồ sơ liên quan nhưng không cần thấy danh mục hộ ở menu. Reviewer có thể mở một kết quả rà soát được phép qua hồ sơ xác minh nhưng không được xem danh sách toàn bộ lần rà soát. Người dùng nhiều vai trò có thể thấy hợp các mục được cấp quyền, vẫn chịu ràng buộc tách người yêu cầu với người kết luận và tách người trình với người quyết định.

| Nhóm menu | Mục | O | R | M | F |
|---|---|:--:|:--:|:--:|:--:|
| Trang chính | Công việc của tôi | ✓ | ✓ | ✓ | ✓ |
| Hồ sơ dân cư | Hộ gia đình | ✓ | ✓ | | |
| Hồ sơ dân cư | Công dân | ✓ | ✓ | | |
| Hồ sơ dân cư | Phân nhóm đối tượng | ✓ | ✓ | | |
| Hồ sơ dân cư | Lịch sử phân loại hộ | ✓ | ✓ | | |
| Chương trình và rà soát | Chương trình hỗ trợ | ✓ | | ✓ | |
| Chương trình và rà soát | Lần rà soát | ✓ | | ✓ | |
| Chương trình và rà soát | Kết quả rà soát | ✓ | | ✓ | |
| Xác minh dữ liệu | Hồ sơ xác minh | ✓ | ✓ | ✓ | |
| Trình và phê duyệt | Đợt trình duyệt | ✓ | | ✓ | |
| Tài chính | Khoản chi | | | | ✓ |
| Tài chính | Báo cáo tài chính | | | ✓ | ✓ |
| Thiết lập chính sách | Chính sách | ✓ | | ✓ | |
| Thiết lập chính sách | Phiên bản chính sách | ✓ | | ✓ | |
| Thiết lập chính sách | Quy tắc xét duyệt | ✓ | | ✓ | |
| Thiết lập chính sách | Danh mục nhóm đối tượng | ✓ | | ✓ | |
| Hồ sơ đơn lẻ | Hồ sơ hỗ trợ đơn lẻ | ✓ | ✓ | ✓ | ✓ |

### 2.2. Màn hình cấp trang

Các route đề xuất để Stitch vẽ và frontend sau này tham chiếu. `:id` là `name` của bản ghi, cần mã hóa URL. Route Frappe hiện tại cho DocType là `/desk/<slug>` khi mở danh sách và `/desk/<slug>/<name>` khi mở bản ghi. Route mới chỉ là tên đề xuất, không phải URL đang chạy.

| ID | Màn hình hoặc biến thể | Route mới gợi ý | Tính chất |
|---|---|---|---|
| A01 | Đăng nhập bằng email/tên và mật khẩu | `/login` | Đang dùng giao diện login của Frappe có lớp nhận diện an sinh |
| A02 | Quên mật khẩu, trạng thái đã gửi yêu cầu | `/login/quen-mat-khau` | Frappe hiện dùng `/login#forgot` |
| A03 | Đăng nhập bằng liên kết email, đã gửi/hết hạn | `/login/lien-ket-email` | Giữ nếu cấu hình hệ thống bật. Hiện dùng chế độ trong `/login` |
| A04 | Đặt lại mật khẩu từ liên kết, thành công hoặc token không hợp lệ | `/dat-lai-mat-khau` | Luồng chuẩn Frappe `/update-password`. Có thể giữ route backend |
| A05 | Phiên hết hạn, chuyển về đăng nhập và trở lại trang hợp lệ | Guard toàn ứng dụng | Biến thể phiên, có thể dùng modal hoặc thông báo; có xác nhận khi đăng xuất với form chưa lưu |
| A06 | Không có quyền với app/trang/bản ghi | `/khong-co-quyen` hoặc trạng thái tại route | Guard và trạng thái 403 |
| A07 | Không tìm thấy trang/bản ghi | Trạng thái tại route hoặc `/404` | Trạng thái 404 với đường về trang chính |
| A08 | Lỗi kết nối/máy chủ | Trạng thái tại trang | Hiển thị lý do phù hợp, giữ dữ liệu nhập và có thể thử lại |
| P01 | Công việc của tôi — 4 biến thể O/R/M/F, thêm khả năng nhiều vai trò | `/an-sinh` | Page riêng, hiện là `an-sinh-xa-hoi` |
| P02 | Báo cáo tài chính | `/an-sinh/tai-chinh/bao-cao` | Page riêng, hiện là `bao-cao-tai-chinh` |
| P03 | Điểm vào ứng dụng từ Apps/Workspace Social Welfare | `/an-sinh` hoặc trang chuyển hướng | Có Workspace và mục app hiện tại. Có thể thay điểm vào bằng dashboard mới; giữ liên kết cũ khi chuyển đổi |

### 2.3. Danh sách, chi tiết và chế độ tạo/sửa của toàn bộ DocType chính

Mỗi dòng dưới đây cần **ít nhất hai khung thiết kế**: danh sách và hồ sơ. Mọi màn hình tạo/sửa liệt kê là biến thể của hồ sơ, có thể dùng route riêng hoặc chung layout. Với bản ghi sinh từ tác vụ, dựng màn hình đọc và hộp thoại tác vụ tương ứng.

| ID | DocType | Slug Desk hiện tại | Route mới gợi ý cho danh sách | Biến thể hồ sơ/tạo |
|---|---|---|---|---|
| D01 | `Household` — Hộ gia đình | `household` | `/an-sinh/dan-cu/ho` | Tạo hộ, xem, sửa, lưu trữ; từ hộ mở form công dân và kỳ phân loại |
| D02 | `Citizen` — Công dân | `citizen` | `/an-sinh/dan-cu/cong-dan` | Tạo trực tiếp/từ hộ, xem, sửa, lưu trữ, mở hộ |
| D03 | `Household Classification` — Kỳ phân loại hộ | `household-classification` | `/an-sinh/dan-cu/phan-loai-ho` | Tạo kỳ, xem lịch sử, dữ liệu cũ, hủy hiệu lực |
| D04 | `Target Group` — Danh mục nhóm đối tượng | `target-group` | `/an-sinh/chinh-sach/nhom-doi-tuong` | Tạo, xem, sửa và bật/tắt danh mục |
| D05 | `Target Group Assignment` — Phân nhóm đối tượng | `target-group-assignment` | `/an-sinh/dan-cu/phan-nhom` | Tạo từ hộ/công dân, xem bản gán mới/cũ, hủy hiệu lực |
| D06 | `Policy` — Chính sách | `policy` | `/an-sinh/chinh-sach` | Tạo, xem, sửa và bật/tắt chính sách |
| D07 | `Policy Version` — Phiên bản chính sách | `policy-version` | `/an-sinh/chinh-sach/phien-ban` | Tạo nháp, sửa nháp, xem phiên bản, kích hoạt/hết hiệu lực |
| D08 | `Policy Rule` — Quy tắc xét duyệt | `policy-rule` | `/an-sinh/chinh-sach/quy-tac` | Tạo hoặc sửa quy tắc khi phiên bản nháp; xem khi phiên bản đã khóa |
| D09 | `Support Program` — Chương trình hỗ trợ | `support-program` | `/an-sinh/chuong-trinh` | Tạo/sửa, xem biến thể hộ/công dân, tiền/hiện vật, chạy/tái rà soát |
| D10 | `Eligibility Run` — Lần rà soát | `eligibility-run` | `/an-sinh/ra-soat/lan` | Chi tiết với kết quả, bộ lọc và chọn dòng lập đợt; sinh từ chương trình |
| D11 | `Eligibility Result` — Kết quả rà soát | `eligibility-result` | `/an-sinh/ra-soat/ket-qua` | Chi tiết đủ/không đủ/cần xác minh, dữ liệu có căn cứ; sinh từ lần chạy |
| D12 | `Verification Case` — Hồ sơ xác minh | `verification-case` | `/an-sinh/xac-minh` | Chi tiết chờ/đã hoàn tất; yêu cầu sinh từ đối tượng hoặc kết quả rà soát |
| D13 | `Approval Batch` — Đợt trình duyệt | `approval-batch` | `/an-sinh/dot-trinh` | Xem, sửa đợt nháp, trình, duyệt/trả/từ chối; sinh từ lần rà soát |
| D14 | `Disbursement` — Khoản chi | `disbursement` | `/an-sinh/tai-chinh/khoan-chi` | Chi tiết tiền/hiện vật, chờ/đã chi; sinh từ đợt đã duyệt |
| D15 | `Support Application` — Hồ sơ hỗ trợ đơn lẻ | `support-application` | `/an-sinh/ho-so-don-le` | Tạo nháp, xem/sửa theo vai trò và chuyển trạng thái của hồ sơ đơn lẻ |

Hai bảng con **không có route độc lập**:

| ID | Bảng con | Nằm trong | Phần UI |
|---|---|---|---|
| C01 | `Eligibility Rule Detail` | `Eligibility Result.rule_details` | Bảng giải thích từng điều kiện, chỉ đọc |
| C02 | `Approval Batch Item` | `Approval Batch.items` | Bảng đề xuất, mở dòng chi tiết/biên tập khi đợt còn nháp |

Nếu dùng router dựa trên prefix, khai báo route `/phien-ban`, `/quy-tac`, `/nhom-doi-tuong` và `/moi` trước route động `/:id`, hoặc dùng cấu trúc tránh trùng. Mỗi danh sách cần hỗ trợ mở bản ghi qua link trực tiếp và quay lại bộ lọc trước đó.

## 3. Quy chuẩn thiết kế chung

### 3.1. Giao diện và thành phần tái sử dụng

- Desktop là ưu tiên cho bảng nghiệp vụ. Dựng thêm khung tablet và mobile cho đăng nhập, dashboard, tìm hồ sơ, xem chi tiết và thực hiện tác vụ chính. Sidebar desktop có thể thu lại, mobile dùng drawer. Hiển thị nhóm đang mở và trang hiện tại. Không sao chép sidebar mặc định, menu dấu ba chấm hoặc hệ màu mặc định của ERPNext.
- Hướng hình ảnh gợi ý: hiện đại, rõ ràng, phù hợp một ứng dụng hành chính. Dùng một màu chính tiết chế (xanh lục lam hoặc xanh dương đậm), nền sáng, chữ tối, khoảng cách nhất quán. Có thể dùng lại biểu trưng sẵn `social-welfare.svg` hoặc thay nhận diện ở frontend. Nút chính phải dễ phân biệt với nút từ chối, hủy và điều hướng.
- Header chung có breadcrumb, tiêu đề trang, mã hồ sơ nếu có, nhãn vai trò và nút **Đăng xuất** hoặc menu tài khoản dễ thấy. “Tìm hồ sơ” tìm trong phạm vi được cấp quyền. Chỉ hiển thị thông báo nếu dùng kênh thông báo được nối thực tế, hoặc giữ liên kết sang tính năng Frappe có sẵn. Dashboard đã có hàng đợi việc, không đồng nghĩa với trung tâm thông báo mới.
- Danh sách cần tiêu đề, mô tả ngắn nếu thật sự hữu ích, nút tạo đúng quyền, thanh tìm kiếm, lọc, sắp xếp và phân trang. Với trang nhiều nhu cầu lọc dùng chip/tabs trạng thái và nút **Xóa bộ lọc**. Dòng kết quả bấm được; liên kết trường như “Công dân làm chủ hộ” phải tách khỏi hành động lọc hoặc mở dòng.
- Không dựng lại cột hoạt động chung từng dòng như thời gian sửa, bình luận và tim. Nếu cần truy vết, đưa thông tin người/thời điểm/sự kiện nghiệp vụ vào phần **Lịch sử** của bản ghi. Bình luận và tệp đính kèm của Desk chỉ là tiện ích nền tảng, có thể giữ trong khu kỹ thuật hoặc triển khai riêng nếu được yêu cầu.
- Trang chi tiết đặt mã, tên, trạng thái, trường nhận diện và nút chính ở đầu. Chia phần bằng tab, card hoặc section; dùng sidebar tóm tắt khi phù hợp. Giữ liên kết về dữ liệu nguồn, không bắt quay đi quay lại qua danh sách.
- Thành phần cần mẫu: bảng có header sticky, tag trạng thái, phân trang, form, Link autocomplete, DatePicker, ô tiền, vùng tải tệp, xác nhận thao tác, cảnh báo trường lỗi, hộp kết luận, hàng đợi việc, KPI, biểu đồ thanh, stepper theo trạng thái thực. Bảng rộng có cuộn trong vùng chứa hoặc chuyển card ở mobile; đừng ẩn lý do, trạng thái hay nút chính.
- Vai trò không có quyền thì ẩn tác vụ. Vai trò có quyền nhưng hồ sơ chưa đủ điều kiện thì hiển thị lỗi/hướng dẫn rõ hoặc disable với lý do. Ví dụ “Chọn ít nhất một kết quả đủ điều kiện”, “Hộ chưa được giao người xác minh”, “Lưu đợt trước khi trình”.
- Ngày hiển thị `dd/mm/yyyy`, gửi schema `YYYY-MM-DD`; thời gian theo timezone site, tiền dùng format `vi-VN` và `₫`. Mã nghiệp vụ `HH…`, `ER…`, `AB…`… giữ nguyên. Tên trường và nhãn nghiệp vụ tiếng Việt, mã enum truyền API giữ nguyên chính tả và chữ hoa.
- Font cần đủ dấu tiếng Việt. Form có label rõ, focus, điều hướng bàn phím, modal chặn đúng focus và có Esc để đóng nếu an toàn. Trạng thái có chữ và biểu tượng, tránh dùng màu như dấu hiệu duy nhất. Hỗ trợ tương phản WCAG AA như mục tiêu thiết kế, không khẳng định đã kiểm thử.

### 3.2. State chung phải vẽ và bàn giao

| State | Yêu cầu hiển thị và phản hồi |
|---|---|
| Đang tải | Skeleton đúng bố cục hoặc loading có thông báo. Với tác vụ trình/duyệt/chi, disable nút gửi để chặn thao tác lặp |
| Không có bản ghi | Giải thích dữ liệu chưa có, hiển thị cách tạo hồ sơ cho đúng người có quyền |
| Không có kết quả do lọc | Giữ bộ lọc đang dùng, gợi ý giảm lọc hoặc xóa bộ lọc |
| Thiếu dữ liệu liên kết | Hiện “Chưa có dữ liệu”, giúp mở bản ghi nguồn hoặc hướng dẫn tạo hộ trước khi tạo công dân |
| Form bẩn | Nhắc khi rời trang/đăng xuất và có lựa chọn ở lại. Khi lưu lỗi phải giữ giá trị người dùng vừa nhập |
| Thành công | Thông báo ngắn và cung cấp mã/đường dẫn đầu ra. Ví dụ chạy rà soát thành công mở `ER-…` |
| Lỗi nghiệp vụ | Gắn lỗi vào trường hoặc tác vụ. Ví dụ chồng ngày hiệu lực, thiếu lý do, ngày chốt ngoài khoảng triển khai |
| Từ chối quyền | Không để lộ thông tin hồ sơ trong UI lỗi. Có đường về dashboard và giải thích cần đúng vai trò/phạm vi |
| Phiên hết hạn / mất mạng | Hiển thị trạng thái riêng, có thể thử lại. Nếu hết phiên, đưa qua đăng nhập và quay về URL nội bộ hợp lệ |
| Bản ghi chỉ đọc | Dấu hiệu trực quan “Chỉ xem” và lý do khóa. Đừng hiển thị nút Lưu khi toàn bộ bản ghi do hệ thống sinh |
| Xác nhận có hệ quả | Các modal hiển thị mã đối tượng, chương trình, số lượng/kinh phí nếu liên quan, hành động sẽ thực hiện và nút hủy |
| Đính kèm | Đang tải, thành công, lỗi, không có quyền hoặc tệp không còn. Với minh chứng riêng tư, mở qua backend đã xác thực |

## 4. Đăng nhập, khung ứng dụng và dashboard

### A01–A08 — Xác thực và trang hệ thống

- **Đăng nhập:** màn hình thương hiệu riêng. Hai trường **Email hoặc tên đăng nhập** và **Mật khẩu**, nút **Đăng nhập**, liên kết **Quên mật khẩu** và biến thể **Đăng nhập bằng liên kết email** nếu bật. Có hiện/ẩn mật khẩu, lỗi sai thông tin, lỗi mạng, trạng thái đang gửi, hỗ trợ Enter. Thành công tự định tuyến vào dashboard hoặc trang nội bộ yêu cầu ban đầu. App nghiệp vụ dùng tài khoản được cấp, không thêm đăng ký công khai.
- **Quên mật khẩu:** email, gửi yêu cầu, quay lại đăng nhập. Màn hình đã gửi dùng thông báo trung tính và có điều hướng quay lại. **Đăng nhập bằng email** là luồng khác, cần email, trạng thái đã gửi và thông báo nếu liên kết đã hết hạn. Hai luồng phụ thuộc cấu hình mail và cơ chế Frappe hiện hành.
- **Đặt lại mật khẩu:** nhận token qua route của Frappe, thiết kế trường mật khẩu mới, xác nhận, kiểm tra nhập khớp, trạng thái thành công, token không hợp lệ/hết hạn và đường về đăng nhập. Nếu môi trường bật OTP/2FA, dành chỗ cho thử thách xác thực chuẩn Frappe; không tự triển khai cơ chế xác thực khác trong bản mockup.
- **Đăng xuất:** qua phiên backend, quay về login. Form bẩn hỏi có bỏ thay đổi hay ở lại. Nếu thất bại vẫn cho bấm lại. Sau đăng xuất, không hiển thị cached thông tin tài khoản/hồ sơ trong bộ nhớ frontend.
- **Workspace:** vị trí vào app từ Desk/Apps của Frappe hiện có các shortcut Trang chính, Household, Citizen, Support Program, Support Application, Lịch sử phân loại. Với thiết kế mới có thể cho Workspace chuyển hướng tới dashboard mới và tránh dựng thêm một trang nội dung trùng dashboard.
- **403 / 404 / 5xx:** mỗi state có thông điệp tiếng Việt. Không hiện stack trace. Nếu cần mã lỗi để báo nội bộ, dùng mã tham chiếu an toàn. Có nút quay lại hoặc về Công việc của tôi.

### P01 — Công việc của tôi

Bố cục: tiêu đề theo vai trò, các KPI bấm mở danh sách đã lọc, hàng đợi công việc mới nhất, thao tác nhanh, nút **Làm mới**. Mỗi dòng hàng đợi có mã, thông tin phụ (chương trình hoặc mã đối tượng) và badge trạng thái. Nếu tài khoản có nhiều role thì hiển thị những nhóm việc hợp lệ; không bổ sung nút quyết định ngoài quyền server.

| Vai trò | KPI hiện có | Hàng đợi / Thao tác nhanh |
|---|---|---|
| Officer | Hộ, công dân, chương trình chưa lưu trữ; đợt nháp/trả bổ sung; hồ sơ chờ xác minh | Việc đợt cần hoàn thiện; nút Tiếp nhận hộ, Thêm công dân, Rà soát chương trình, Xem các lần rà soát, Theo dõi xác minh |
| Reviewer | Hộ được giao; hồ sơ chờ kết luận; hồ sơ đơn lẻ cần xác minh | Hồ sơ xác minh `AWAITING_REVIEW` được giao và đơn lẻ `Submitted/Reviewing`; mở hộ được giao |
| Manager | Đợt chờ duyệt; phiên bản nháp; hồ sơ xác minh đang chờ | Đợt `SUBMITTED`, hồ sơ đơn lẻ `Pending Approval`; mở phiên bản chính sách và báo cáo |
| Finance | Khoản `PENDING` và `PAID` | Khoản chờ xác nhận và hồ sơ đơn lẻ `Approved`; mở báo cáo |
| Administrator / nhiều role | Dữ liệu tổng hợp theo quyền | Dựng biến thể không giả định mọi tài khoản đều có quyền quản trị |

API hiện có là `social_welfare.api.dashboard`. Dùng `home_title`, `overview`, `queues`, `quick_actions` cho bố cục mới. Có thể làm mới nhiều khu vực cùng lúc từ cùng dữ liệu. Thiết kế ba tình huống riêng: có việc, chỉ có KPI nhưng hàng đợi trống, lỗi tải và nút thử lại.

### P02 — Báo cáo tài chính

Cho Manager và Finance. Bố cục gồm:

1. **Đã duyệt**: tổng tiền của các khoản thuộc đợt đã phê duyệt. **Đã chi**: tiền của khoản `PAID`. **Chờ chi**: tiền của khoản `PENDING`. Có thể hiện số lượng khoản bên dưới để không lẫn tổng tiền và số trường hợp.
2. **Chi thực tế theo tháng**: biểu đồ thanh tiền đã xác nhận, nhóm theo tháng xác nhận `paid_on`. Có nhãn tháng, tiền và thông báo khi chưa có dữ liệu.
3. **Theo chương trình**: tên chương trình, đã duyệt, đã chi, chờ chi, số khoản đã chi. Có nút **Làm mới**. Nếu vẽ bộ lọc, đánh dấu là cải tiến đề xuất, API hiện không nhận tham số lọc.
4. Ghi chú cho nghiệp vụ: hỗ trợ hiện vật được tính theo số khoản, không cộng vào tổng tiền. Hồ sơ `Support Application` cũ ở trạng thái `Paid` không được tính nếu chưa có `Disbursement`. Đây là báo cáo ghi nhận chi hỗ trợ, chưa có hạch toán ERPNext Accounts, chuyển tiền, đối soát hay xuất Excel riêng trong Page này.
5. Trạng thái cần vẽ: không có đợt đã duyệt, có khoản chờ nhưng chưa có chi theo tháng, có cả đã chi và chờ, chỉ có hiện vật, lỗi quyền hoặc lỗi mạng.

Nguồn: `social_welfare.bulk.financial_report` trả `totals`, `programs`, `months`, `legacy_note`. Dùng số thực tế do máy chủ trả về.

## 5. Đặc tả từng danh sách và hồ sơ

Các cột/bộ lọc dưới đây là bố cục gợi ý dựa trên dữ liệu hiện có. Chỉ triển khai bộ lọc khi API cho phép truy vấn trường đó. Phụ lục schema ghi đủ các trường kể cả trường ẩn và chỉ đọc. Phân biệt **đang xem bản ghi**, **đang tạo mới** và **đang sửa** để quyết định có nút Lưu hay không.

### D01 — Hộ gia đình / Household

- **Danh sách:** mã hộ, họ tên chủ hộ, tổ dân phố, địa chỉ rút gọn, số thành viên, người được giao xác minh nếu được phép, trạng thái lưu trữ. Tìm theo mã, tên hoặc tổ; lọc tổ dân phố và đã lưu trữ. Thu nhập nằm trong hồ sơ, cân nhắc không đặt ở cột chính.
- **Tạo hộ:** nhập mã hoặc để hệ thống sinh, họ tên chủ hộ bắt buộc, địa chỉ, tổ dân phố, thu nhập bình quân và người được giao xác minh. `head_citizen` ẩn ở bước tạo, số thành viên ban đầu `0` do hệ thống tính. Sau lưu cho thấy CTA **Thêm công dân vào hộ** và có thể quay về danh sách.
- **Chi tiết:** phần thông tin hộ; liên kết công dân làm chủ hộ; bảng **Lịch sử phân loại hộ** có phân loại hiện tại, kỳ, hiệu lực, căn cứ, trạng thái dữ liệu cũ/hủy; bảng **Nhóm đối tượng chính sách** với nhóm, hiệu lực, hồ sơ xác minh và trạng thái. Có thể có lối tắt đến danh sách công dân lọc theo hộ, đây là cách điều hướng đề xuất, không phải DocType mới.
- **Thao tác Officer:** sửa dữ liệu hộ, giao Reviewer, lưu trữ, **Thêm công dân vào hộ**, **Thêm kỳ phân loại**, **Gửi xác minh nhóm**, **Gán nhóm đã xác minh**. Lọc chọn chủ hộ theo công dân thuộc chính hộ, phía máy chủ yêu cầu quan hệ `Head`. Khi chưa có thành viên, CTA thêm công dân có thể điền sẵn tên chủ hộ và quan hệ Chủ hộ.
- **Biến thể:** hộ mới chưa có công dân; hộ đã liên kết chủ hộ; hộ chưa được giao Reviewer; hộ có hồ sơ xác minh đang chờ nên không thể đổi người xác minh; hồ sơ lưu trữ; người xem không được coi lịch sử/phân nhóm. Reviewer chỉ đọc hộ được giao. Finance có quyền đọc hộ theo schema nhưng không hiện menu hộ và không mặc định được xem lịch sử/phân nhóm.

### D02 — Công dân / Citizen

- **Danh sách:** mã công dân, họ tên, hộ, quan hệ, ngày sinh/giới tính nếu phù hợp, trạng thái hồ sơ. Trường định danh, điện thoại và thu nhập liên quan chỉ trình bày khi cần nghiệp vụ, không dùng dữ liệu thật trong prototype. Tìm theo họ tên/mã, lọc hộ và lưu trữ; chỉ bật tìm định danh nếu có nhu cầu và quyền.
- **Form:** mã công dân tùy nhập khi tạo; họ tên và hộ bắt buộc; số định danh/CCCD, ngày sinh, giới tính, quan hệ chủ hộ, điện thoại, cờ lưu trữ. Khi mở từ hộ thì điền sẵn hộ. Công dân tạo độc lập cần chọn hộ đã có, cung cấp lối tắt **Tạo hộ gia đình trước** cho Officer nếu cần.
- **Chi tiết:** nhóm thông tin cá nhân, quan hệ trong hộ, nút **Xem hộ gia đình**, khối nhóm và lịch sử tương tự hồ sơ hộ. Hai CTA **Gửi xác minh nhóm** và **Gán nhóm đã xác minh** phải truyền loại `Citizen` và mã công dân.
- **Ràng buộc cần phản hồi:** số định danh trùng bị từ chối, có cảnh báo khả năng trùng theo tên/ngày sinh hoặc điện thoại, ngày sinh tương lai bị từ chối, một hộ tối đa một người mang quan hệ Chủ hộ. Không chuyển hộ hoặc đổi quan hệ nếu người đó vẫn là chủ hộ đang liên kết. Công dân có yêu cầu xác minh đang chờ không được chuyển hộ. Reviewer chỉ đọc công dân thuộc hộ được giao; Finance không có quyền đọc DocType này.

### D03 — Lịch sử phân loại hộ / Household Classification

- **Danh sách:** mã/kỳ, hộ, phân loại, hiệu lực từ/đến, tại sao bản ghi cũ cần rà soát, trạng thái đã hủy. Bộ lọc gợi ý: hộ, phân loại, kỳ, cờ dữ liệu cũ và hủy.
- **Tạo kỳ:** chọn hộ, phân loại, kỳ, ngày bắt đầu, ngày kết thúc, căn cứ, tệp minh chứng và ghi chú. Các ngày là bắt buộc theo controller cho kỳ mới dù cờ `reqd` trong JSON để trống. Ngày từ phải trước hoặc bằng ngày đến, kỳ hiệu lực cùng hộ không được chồng lấn, kể cả ngày biên.
- **Chi tiết:** chế độ xem lịch sử; ghim trạng thái, kỳ, ngày và căn cứ, mở hộ liên quan. Dữ liệu cũ `is_legacy` hiển thị “Chưa rõ kỳ – cần rà soát” và không tính là phân loại hiện tại. Bản `is_void` hiển thị lý do, người và thời điểm hủy.
- **Thao tác:** Officer thêm kỳ mới và xem lịch sử; Manager được **Hủy hiệu lực** bản chưa hủy, qua modal lý do bắt buộc và xác nhận. Giữ bản ghi đã lưu, không có chỉnh sửa/xóa lịch sử. Thêm bản thay thế khi cần.

### D04 — Danh mục nhóm đối tượng / Target Group

- **Danh sách:** mã nhóm, tên nhóm, đang áp dụng/ngừng áp dụng. Tìm theo mã/tên, lọc cờ hoạt động. Ví dụ dữ liệu demo: `DISABILITY` — Người khuyết tật, `CHILDREN` — Trẻ em, `TEST_DISASTER_AFFECTED` — Hộ ảnh hưởng thiên tai.
- **Form:** mã nhóm duy nhất, tên nhóm bắt buộc, mô tả, đang áp dụng. Khi tạo mã là định danh bản ghi; không thiết kế chức năng đổi mã bản ghi. Officer tạo/sửa, Manager có quyền sửa danh mục theo schema. Đọc phục vụ Link có thể được cấp cho Reviewer/Finance, nhưng không thêm vào menu của họ.
- **Quan hệ:** danh mục mô tả nhóm; danh sách người/hộ thuộc nhóm nằm ở D05. Ngừng áp dụng dùng cờ hoạt động, không thiết kế thao tác xóa cứng.

### D05 — Phân nhóm đối tượng / Target Group Assignment

- **Danh sách:** mã `TGA`, nhóm, loại đối tượng suy từ Link hộ/công dân, mã đối tượng, ngày hiệu lực từ/đến, hồ sơ xác minh nếu có, trạng thái. Bộ lọc theo nhóm, hộ/công dân hoặc `ACTIVE/VOID`.
- **Tạo:** ưu tiên mở từ hồ sơ hộ/công dân đã lưu. Chỉ chọn **một** đối tượng. Hộp chọn hồ sơ xác minh lọc `question_type=TARGET_GROUP` + `status=COMPLETED` + `conclusion=CONFIRMED` và đúng đối tượng. Chọn hồ sơ để điền nhóm và khoảng hiệu lực, có thể thu hẹp thời gian, không được mở rộng ngoài kết luận. Có thể đính kèm minh chứng.
- **Chi tiết:** hiển thị mã, tên nhóm, đối tượng, hai mốc ngày, liên kết kết luận xác minh, minh chứng nếu có, trạng thái và lý do hủy. Bản lịch sử trước nâng cấp có thể không có `verification_case`, ghi rõ “Bản ghi cũ”. Ngày hiệu lực và badge `ACTIVE` là hai thông tin khác nhau; lựa chọn theo ngày chốt phải dùng bộ lọc thời gian.
- **Thao tác và lỗi:** Officer tạo, Manager hủy bản đang hoạt động với lý do bắt buộc. Chặn nhóm ngừng áp dụng, khoảng ngày đảo ngược, nhóm/đối tượng không khớp, khoảng hiệu lực chồng lấn, sửa hoặc xóa bản đã lưu. Reviewer xem bản gán của hộ/công dân thuộc hộ được giao.

### D06 — Chính sách / Policy

- **Danh sách:** mã, tên, loại đối tượng, đang áp dụng, thao tác mở. Lọc `Household`, `Citizen`, `Both` hoặc trạng thái hoạt động.
- **Form:** mã duy nhất, tên, nội dung, loại đối tượng và cờ đang áp dụng. Officer tạo và sửa, Manager có thể sửa theo schema. Mã chính sách là khóa dùng khi liên kết phiên bản.
- **Chi tiết:** thông tin chính sách và lối tắt đề xuất đến danh sách phiên bản lọc theo chính sách, cùng nút **Tạo phiên bản** nếu có quyền. Tình huống chính sách tắt phải nói rõ vì không thể kích hoạt phiên bản mới. Không tự cấu hình ngày hiệu lực ở cấp Policy, ngày thuộc Policy Version.
- **Trạng thái UI:** tạo mới, đang áp dụng, ngừng áp dụng. Không dựng xử lý pháp lý hoặc tóm tắt AI.

### D07 — Phiên bản chính sách / Policy Version

- **Danh sách:** mã `PV`, chính sách, số phiên bản, hiệu lực, trạng thái, người phê duyệt nếu phù hợp. Lọc chính sách và `DRAFT/ACTIVE/EXPIRED`.
- **Form/chi tiết:** link chính sách, số phiên bản, ngày hiệu lực từ/đến, căn cứ pháp lý, văn bản đính kèm, trạng thái và người/thời điểm phê duyệt chỉ đọc. Có khu vực quy tắc liên quan hoặc link danh sách đã lọc, CTA thêm quy tắc chỉ khi Officer và phiên bản nháp.
- **Hành động:** Officer tạo phiên bản nháp và điều chỉnh nội dung khi còn nháp. Manager kích hoạt hoặc kết thúc phiên bản. Hiện hệ thống thao tác qua trường `status` và Lưu, UI mới có thể chuyển thành nút rõ ràng nhưng phải gọi cập nhật qua controller.
- **Điều kiện:** cần chính sách đang hoạt động, ít nhất một quy tắc, số phiên bản duy nhất trong chính sách và không chồng với phiên bản ACTIVE. Sau khi kích hoạt, các nội dung gốc không sửa; `ACTIVE` chỉ có thể sang `EXPIRED`. Phiên bản hết hiệu lực không kích hoạt lại. Không xóa lịch sử.

### D08 — Quy tắc xét duyệt / Policy Rule

- **Danh sách:** phiên bản, mã, tên, loại, phép so, chế độ khi thiếu, thứ tự, bắt buộc. Có lọc phiên bản, loại điều kiện, thứ tự. Khuyến nghị sắp xếp theo `priority` trong phạm vi phiên bản.
- **Form:** phiên bản chính sách, mã điều kiện, tên, loại, phép kiểm tra, giá trị yêu cầu, cách xử lý khi thiếu, thứ tự, checkbox bắt buộc, giải thích. Mã điều kiện không trùng trong một phiên bản. Không đổi phiên bản của quy tắc đã lưu.
- **Loại điều kiện:** `CLASSIFICATION` — Phân loại hộ, `TARGET_GROUP` — Nhóm đối tượng, `RESIDENCY` — Địa bàn cư trú, `DUPLICATE` — Khoản hỗ trợ trước đó. Đừng đưa tùy chọn Xác minh khác vào loại quy tắc.
- **Phép kiểm tra:** `EQ` — Bằng, `IN` — Thuộc một trong, `EXISTS` — Có dữ liệu, `NOT_EXISTS` — Không có dữ liệu. `EQ/IN` buộc nhập giá trị yêu cầu. `IN` lưu giá trị dạng chuỗi phân cách dấu phẩy; frontend có thể dùng chips nhưng phải chuyển lại đúng dạng trước khi gửi. `EXISTS/NOT_EXISTS` không cần giá trị. Thiếu dữ liệu chọn `NEED_VERIFICATION` hoặc `FAIL`. Quy tắc tham khảo vẫn có chi tiết nhưng không chặn kết quả tổng.
- **Chế độ sửa:** Officer tạo/sửa khi phiên bản `DRAFT`. Phiên bản đã kích hoạt dùng chế độ đọc. Giữ nhãn tiếng Việt, ví dụ “Chưa có khoản hỗ trợ” thay vì lấy mã làm tiêu đề cho người dùng.

### D09 — Chương trình hỗ trợ / Support Program

- **Danh sách:** mã, tên, đối tượng, hình thức, khoảng triển khai, mức hỗ trợ, trạng thái rà soát, đang triển khai/lưu trữ. Lọc người nhận, hình thức, chiến dịch đang hoạt động, lưu trữ. Nút **Tạo chương trình** chỉ Officer trong các vai trò nghiệp vụ.
- **Form:** chia nhóm thông tin chương trình; đối tượng; chính sách/ngày chốt; hình thức/ngân sách; trạng thái. Chọn **Hộ gia đình** thì có trường nhóm hộ tương thích cũ `poor/near_poor/disaster/policy/other`; chọn **Công dân** thì ẩn trường hộ cũ và yêu cầu `target_group_ref` đang áp dụng. Đổi loại đối tượng cần đặt lại trường nhóm không còn phù hợp. Phiên bản chính sách phải có loại phù hợp hoặc `Both`.
- **Tiền/hiện vật:** cả hai dùng `support_type`. Với tiền, mức hỗ trợ là đầu vào tự điền khi lập đợt. Với hiện vật, sản phẩm và số lượng được nhập trong dòng đợt trình, tránh gợi ý rằng hệ thống cấp kho tự động. Ngân sách dự kiến không âm và không phải số đã chi.
- **Chi tiết:** stepper **Cấu hình → Rà soát → Lập đợt trình → Lãnh đạo duyệt → Chi trả**, liên kết phiên bản chính sách, lần rà soát mới nhất và đợt liên quan. Có chỉ dẫn nếu chưa có lần chạy. Nút **Chạy rà soát hàng loạt** chỉ với Officer, chương trình đã lưu, đang triển khai, chưa lưu trữ và đã chọn phiên bản. Backend còn kiểm tra phiên bản ACTIVE đã phê duyệt, hiệu lực, quy tắc và ngày chốt trong phạm vi triển khai.
- **Hành động:** confirm trước chạy; đợi máy chủ trả mã `ER`; mở lần chạy. Chạy lại tạo bản mới, giữ lịch sử lần trước. Sau khi đã có lần rà soát, các trường đối tượng/nhóm, phiên bản, ngày chốt, hình thức/mức và khoảng triển khai bị khóa bởi controller. Không đổi cấu hình nhằm làm mới bản ghi cũ; muốn đổi tạo chương trình khác.
- **State:** đang cấu hình hoặc nháp dữ liệu, đang chạy, hoàn tất, lỗi, đã lưu trữ, có đợt đã trình/đã duyệt. Phân biệt **Đã rà soát** với **Đã chi**. Các mã trạng thái máy chủ nằm ở phụ lục.

### D10 — Lần rà soát / Eligibility Run

- **Danh sách:** mã `ER`, chương trình, phiên bản chính sách, ngày chốt, trạng thái, tổng đã xét và ba nhóm kết quả nếu tải được. Lọc chương trình, trạng thái, ngày chốt. Bản ghi sinh từ chương trình, không có nút tạo bằng form.
- **Chi tiết:** stepper, chương trình và liên kết quay lại, ngày chốt, thời gian bắt đầu/kết thúc, người chạy, bốn KPI **Đã rà soát / Đủ điều kiện / Cần xác minh / Không đủ điều kiện**, liên kết đợt gần nhất nếu có. Phần kỹ thuật lưu snapshot quy tắc và thông tin lỗi, có thể thu gọn và chỉ đọc.
- **Bảng kết quả trong lần chạy:** tab `Tất cả` + ba kết quả, số lượng từng nhóm, tìm theo mã đối tượng hoặc lý do, loại đối tượng, badge, lý do tóm tắt, link **Xem lý do**. Không trộn bảng xem trước của lần chạy với danh sách D11 toàn site. Nếu dữ liệu bị giới hạn bởi API, tách số tổng của lần chạy khỏi số dòng đang hiển thị.
- **Chọn lập đợt:** chỉ Officer, chỉ khi lần chạy `COMPLETED`, chỉ kết quả `ELIGIBLE`. Giữ lựa chọn khi đổi tab/từ khóa; có số lượng đang chọn và nút **Lập đợt trình (n đã chọn)**. Khi chọn 0 thì không gửi. API nhận ID bản ghi kết quả chứ không phải ID hộ hoặc công dân. Sau khi thành công mở `AB` mới. Hiện không có “chọn mọi bản ghi trên toàn site”.
- **State:** chưa hoàn tất thì chưa cho lập đợt; không có đối tượng phù hợp, lỗi tải kết quả, không có kết quả đủ điều kiện, đối tượng đã nằm trong đợt đang trình/đã duyệt cùng lần chạy. Luồng hiện tại thực hiện rà soát đồng bộ trong request, màn loading phải chờ kết quả thật và không tự đoán phần trăm.

### D11 — Kết quả rà soát / Eligibility Result

- **Danh sách toàn site:** mã `RES`, lần rà soát, loại đối tượng, hộ/công dân, trạng thái, lý do, thời điểm. Có thể đi vào danh sách đã lọc từ chương trình hoặc lần rà soát. Reviewer có thể mở kết quả được phép qua Verification Case, không đưa danh sách toàn site vào menu Reviewer.
- **Chi tiết:** kết luận và thông tin đối tượng, lý do chung, lớp hiển thị dữ liệu snapshot. Bảng con C01 gồm mã/tên điều kiện, giá trị ghi nhận, giá trị yêu cầu, `PASS/FAIL/UNKNOWN` và giải thích. Dữ liệu gốc kỹ thuật có thể mở rộng bằng disclosure, chỉ xem. Tạo liên kết về lần chạy khi người dùng có quyền đọc, không đưa Reviewer sang trang họ không được phép.
- **Hồ sơ xác minh liên quan:** danh sách mã `VC`, nội dung, người được giao, trạng thái và kết luận. Có empty state, loading và hành động mở từng hồ sơ.
- **Thao tác:** chỉ Officer mới được bấm **Gửi yêu cầu xác minh** từ kết quả `NEED_VERIFICATION`. Đủ điều kiện chỉ là kết quả xét, chưa phải quyết định đã duyệt. Không có nút sửa kết quả, duyệt tại dòng hay cập nhật kết quả cũ sau khi bổ sung. Sau khi xử lý dữ liệu phải chạy một lần mới.
- **State bắt buộc:** **Đủ điều kiện**, **Cần xác minh**, **Không đủ điều kiện**, lỗi thiếu dữ liệu chi tiết. Một điều kiện bắt buộc không đạt có thể khiến bản ghi không đủ điều kiện ngay cả khi điều kiện khác thiếu dữ liệu.

### D12 — Hồ sơ xác minh / Verification Case

- **Danh sách:** mã `VC`, hộ/công dân, nội dung cần xác minh, trạng thái, người được giao, ngày cần đối chiếu, kết luận. Reviewer chỉ thấy hồ sơ được giao. Officer và Manager xem theo quyền, Officer gửi yêu cầu, Manager không thay Reviewer kết luận.
- **Chi tiết:** khối nguồn liên kết với hộ/công dân và kết quả lần rà soát nếu có; nội dung cần xác minh, nhóm, ngày cần xác minh, lý do, người gửi, người nhận và thời điểm. Khối kết luận gồm lựa chọn, giá trị hoặc thời hạn theo loại, nội dung, căn cứ, minh chứng riêng tư, người/thời điểm kết luận.
- **Tạo qua modal:** từ hộ/công dân dùng `TARGET_GROUP` cố định và ngày site hôm nay. Từ kết quả cần xác minh cho chọn `TARGET_GROUP/RESIDENCY/CLASSIFICATION/OTHER`, ngày theo ngày chốt của lần rà soát. Hộ phải có Reviewer đang hoạt động, cấm tự xác minh yêu cầu mình gửi và chặn yêu cầu cùng nội dung/ngày đang chờ.
- **Kết luận qua modal:** Reviewer được giao thao tác khi `AWAITING_REVIEW`. Chọn `CONFIRMED/NOT_CONFIRMED/INSUFFICIENT`, ghi nội dung và căn cứ. Nếu xác nhận nhóm thì yêu cầu khoảng ngày bao phủ ngày cần xác minh; nếu xác nhận địa bàn/phân loại thì yêu cầu giá trị. Tệp minh chứng không bắt buộc, nếu tải phải là tệp riêng tư do chính Reviewer tải lên (ngoại lệ quản trị do backend). Thành công `COMPLETED` và giữ lịch sử.
- **Sau kết luận:** Officer mới gán nhóm hoặc cập nhật dữ liệu nguồn theo căn cứ; kết quả đã rà soát không tự đổi. Kết luận không thuộc nhóm có thể được xét là không đạt khi chạy lại, nếu khớp nhóm/đối tượng/ngày mà backend dùng. Không hứa đồng bộ tự động địa bàn hoặc kỳ phân loại.

### D13 — Đợt trình duyệt / Approval Batch

- **Danh sách:** mã `AB`, chương trình, lần rà soát, đối tượng đề xuất, tổng kinh phí, trạng thái, người trình và ngày trình nếu phù hợp. Lọc chương trình/lần rà soát/trạng thái; các role phụ điều hướng qua liên kết khi được phép.
- **Chi tiết:** stepper, tóm tắt đối tượng đề xuất, đã loại, tổng tiền; bảng con C02 ở trung tâm; liên kết chương trình/lần rà soát và từng kết quả. Có khu vực ý kiến quyết định, người trình/duyệt và thời gian. Thể hiện số dự tính ở nháp và số lưu chính thức sau lưu.
- **Nháp:** Officer được sửa nội dung dòng trong phạm vi nghiệp vụ. Nêu rõ dòng `SELECTED/REMOVED`. Loại hoặc khôi phục dòng, hay đổi số tiền, cần lý do mới khi backend yêu cầu. Với tiền, số tiền đề xuất phải > 0 khi trình. Với hiện vật, tên hiện vật và số lượng > 0 khi trình; số tiền có thể 0. Không xóa dòng đã lưu, dùng “Đã loại khỏi đợt”. Không đổi chương trình/lần rà soát. Đợt sinh từ lần rà soát và không có nút tạo rỗng.
- **Gửi:** Officer bấm **Trình lãnh đạo** khi đợt `DRAFT` đã lưu và có dòng hợp lệ. `RETURNED` có CTA **Đưa về bản nháp**, sửa rồi trình lại. Dòng từ kết quả đã nằm trong đợt đang trình/đã duyệt cùng lần chạy bị chặn.
- **Quyết định:** Manager xem đợt `SUBMITTED` và chọn một trong **Phê duyệt đợt**, **Yêu cầu bổ sung**, **Từ chối đợt**. Mỗi lựa chọn bắt buộc ý kiến. Người trình không được tự quyết định. Sau duyệt sinh khoản chi cho dòng được chọn; hai quyết định còn lại không sinh khoản chi. Giữ danh sách chỉ đọc khi đã trình.
- **Biến thể thiết kế:** nháp có dòng tiền, nháp có dòng hiện vật, dòng đã loại và lý do, chờ duyệt, đã duyệt có lối tắt đến khoản chi, bị trả bổ sung, bị từ chối. Lối tắt sang danh sách khoản theo đợt là đề xuất điều hướng, không tạo API chi mới.

### D14 — Khoản chi / Disbursement

- **Danh sách:** mã `DIS`, đợt, hộ/công dân, hình thức, tiền hoặc hiện vật/số lượng, trạng thái, ngày xác nhận. Lọc `PENDING/PAID`, đợt và hình thức. Không có nút tạo trực tiếp.
- **Chi tiết:** chương trình có thể xác định qua đợt; link đợt và kết quả gốc ở mức quyền; loại đối tượng; tiền **hoặc** tên hiện vật và số lượng; trạng thái; ghi chú, biên nhận, người và ngày xác nhận. Đảm bảo Finance vẫn thấy mã đối tượng cần xử lý khi không có quyền mở hồ sơ Citizen.
- **Thao tác:** Finance trong trạng thái `PENDING` bấm **Xác nhận đã chi**. Modal có mã khoản, chủ thể, tiền/hiện vật, ghi chú bắt buộc và tệp biên nhận nếu có. Backend ghi `PAID`, thời điểm và người xác nhận; không xác nhận lặp. `PAID` chỉ đọc. Schema có `FAILED/CANCELLED`, cần badge nếu có dữ liệu nhưng chưa có thao tác nghiệp vụ UI chuyển sang hai trạng thái này.
- **Giải thích:** hành động xác nhận là ghi nhận nghiệp vụ. Không hiển thị nút chuyển tiền, nhập tài khoản ngân hàng, hạch toán, xóa hoặc hủy chi khi backend chưa triển khai.

### D15 — Hồ sơ hỗ trợ đơn lẻ / Support Application

- **Danh sách:** mã `APP`, loại đối tượng, hộ/công dân, chương trình, ngày, số tiền đề nghị, số tiền duyệt, trạng thái workflow. Lọc theo trạng thái, hộ, chương trình. Tạo mới chỉ Officer.
- **Nhập hồ sơ:** mã có thể tự sinh, chọn loại hộ/công dân, hộ, chương trình, ngày hồ sơ, số tiền đề nghị, lý do. Nếu là công dân, yêu cầu chọn người thuộc hộ đã chọn và đúng loại chương trình. Trên bản nháp có lối tắt tạo hộ và chương trình khi có quyền. Cùng đối tượng chỉ có một hồ sơ trên mỗi chương trình theo kiểm tra của controller. Với hộ nghèo/cận nghèo kiểm tra kỳ tại ngày hồ sơ; với công dân kiểm tra nhóm hiệu lực theo chương trình.
- **Chi tiết:** các khối yêu cầu, xác minh, quyết định, chi trả và lịch sử. Hiển thị đúng trường được chỉnh theo vai trò và trạng thái: Officer sửa thông tin đề nghị ở nháp/trả bổ sung; Reviewer ghi `verification_note` ở đã tiếp nhận/đang xác minh; Manager ghi `review_note` và `approved_amount` khi chờ duyệt; Finance ghi `payment_note` ở đã duyệt. Người trình, người quyết định, thời gian, người xác nhận và thời gian do backend ghi.
- Khóa các phần còn lại, hướng dẫn **lưu ghi chú/số tiền trước khi bấm hành động** nếu frontend tích hợp theo hai request riêng. Dùng Workflow của Frappe, không gọi API của Approval Batch và không chuyển bằng cập nhật tùy tiện `workflow_state`.
- Hồ sơ đơn lẻ ở `Paid` là ghi nhận xác nhận trong workflow cũ. Đừng gộp thành khoản chi theo đợt trong báo cáo hoặc dựng liên kết đến `Disbursement` không tồn tại.

| Trạng thái trước | Hành động nút tiếng Việt | Giá trị action gửi Frappe | Ai / điều kiện | Trạng thái sau |
|---|---|---|---|---|
| `Draft` | Chuyển xác minh | `Submit` | Officer | `Submitted` |
| `Submitted` | Bắt đầu xác minh | `Start Review` | Reviewer theo phạm vi được giao | `Reviewing` |
| `Reviewing` | Hoàn tất xác minh | `Complete Verification` | Reviewer, cần có kết quả xác minh | `Pending Approval` |
| `Pending Approval` | Phê duyệt | `Approve` | Manager, cần ý kiến, không tự duyệt hồ sơ mình trình | `Approved` |
| `Pending Approval` | Từ chối | `Reject` | Manager, cần ý kiến | `Rejected` |
| `Pending Approval` | Yêu cầu bổ sung | `Return for Supplement` | Manager, cần ý kiến | `Returned` |
| `Returned` hoặc `Rejected` | Đưa về nháp | `Reset to Draft` | Officer | `Draft` |
| `Approved` | Xác nhận đã chi | `Mark as Paid` | Finance, cần ghi chú | `Paid` |

Đối với hồ sơ đơn lẻ cá nhân, quyền Reviewer hiện vẫn gắn với hộ trên hồ sơ. Hai thuật ngữ “Đã tiếp nhận” (hồ sơ đơn lẻ) và “Đã trình lãnh đạo” (đợt hàng loạt) phải giữ phân biệt. Các bước của hồ sơ đơn lẻ đều dùng `docstatus=0` trong workflow hiện tại.

## 6. Hộp thoại, biểu mẫu nhánh và trạng thái chuyển tiếp

Dựng các khung dưới đây, dù công cụ thiết kế chỉ gọi chúng là overlay, drawer hoặc component state. Không đưa tất cả hành động vào menu phụ.

| ID | Hộp thoại hoặc trạng thái | Khởi phát ở | Nội dung và nút |
|---|---|---|---|
| M01 | Rời form / đăng xuất khi chưa lưu | Mọi form | “Hồ sơ có thay đổi chưa lưu”; **Ở lại** hoặc **Bỏ thay đổi và tiếp tục** |
| M02 | Thêm công dân từ hộ | D01 → D02 | Hiển thị hộ đã chọn, tự điền thông tin chủ hộ nếu hộ chưa có thành viên; lưu quay về hộ hoặc công dân |
| M03 | Thêm kỳ phân loại từ hộ | D01 → D03 | Điền sẵn hộ, ngày từ/đến, căn cứ và minh chứng, có lỗi khoảng thời gian chồng nhau |
| M04 | Hủy hiệu lực phân loại | D03 | Mã hồ sơ, lưu lịch sử, lý do bắt buộc, **Xác nhận hủy hiệu lực** |
| M05 | Gửi xác minh nhóm từ hộ/công dân | D01/D02 | Đối tượng, nhóm Link đang áp dụng, lý do bắt buộc, người Reviewer nếu tải được an toàn, **Gửi cho người xác minh** |
| M06 | Gửi xác minh từ kết quả | D11 | Kết quả gốc, ngày chốt, nội dung xác minh, nhóm chỉ khi chọn xác minh nhóm, vấn đề cần đối chiếu |
| M07A | Kết luận xác minh nhóm | D12 | Kết luận, hai ngày khi xác nhận, nội dung, căn cứ, minh chứng riêng tư, **Lưu kết luận** |
| M07B | Kết luận địa bàn/phân loại/khác | D12 | Kết luận, giá trị xác minh (bắt buộc nếu địa bàn/phân loại được xác nhận), nội dung, căn cứ, minh chứng |
| M08 | Gán nhóm đã xác minh | D01/D02 → D05 | Chọn hồ sơ đủ điều kiện, điền nhóm và ngày, lưu hoặc quay lại |
| M09 | Hủy bản gán nhóm | D05 | Mã và đối tượng, lý do bắt buộc, **Xác nhận hủy hiệu lực** |
| M10 | Kích hoạt/kết thúc phiên bản | D07 | Mã phiên bản, hiệu lực và hệ quả khóa nội dung; nút của Manager. Confirm là đề xuất UI |
| M11 | Chạy hoặc chạy lại rà soát | D09 | Mã chương trình, loại đối tượng, phiên bản, ngày chốt, giải thích tạo lần mới; loading và lỗi riêng |
| M12 | Chọn/lập đợt | D10 | Số dòng được chọn, dữ liệu lần chạy, xác nhận hoặc CTA ngay trên trang; chỉ chọn được `ELIGIBLE` |
| M13 | Chi tiết dòng đề xuất | D13/C02 | Đối tượng và nguồn chỉ đọc, tiền hoặc tên/số lượng hiện vật, trạng thái chọn/loại, ghi chú, lý do khi sửa/khôi phục |
| M14 | Trình lãnh đạo | D13 | Kiểm tra số đối tượng, tổng tiền hoặc hiện vật, nhắc lưu nếu còn thay đổi. Xác nhận là cải tiến UI, API giữ nguyên |
| M15A | Phê duyệt đợt | D13 | Ý kiến bắt buộc, tóm tắt đợt và hệ quả tạo khoản chờ chi |
| M15B | Yêu cầu bổ sung | D13 | Ý kiến bắt buộc về nội dung cần bổ sung |
| M15C | Từ chối đợt | D13 | Lý do bắt buộc, nhấn mạnh kết thúc đợt theo quyết định |
| M16 | Đưa đợt về nháp | D13 | Chỉ từ trạng thái `RETURNED` bằng Officer, giữ thông tin ý kiến để sửa |
| M17 | Xác nhận đã chi | D14 | Mã khoản, tiền hoặc hiện vật, ghi chú bắt buộc và biên nhận tùy chọn |
| M18 | Chuyển bước hồ sơ đơn lẻ | D15 | CTA tiếng Việt theo workflow, thông tin đầu vào và lý do tương ứng. Sửa dữ liệu trước nếu action chưa đủ điều kiện |
| M19 | Lưu trữ / đưa về hoạt động | D01/D02/D09 | Mã đối tượng, tác động lên danh sách và đối tượng rà soát; dùng trường `is_archived`, yêu cầu quyền sửa |
| M20 | Tải và xem tệp | D03/D05/D07/D12/D14 | Chọn tệp, tải, lỗi, xem/tải nếu có quyền. Giữ phiên đang đăng nhập và quy tắc riêng tư của từng loại |
| M21 | Bộ lọc, tìm kiếm và chọn Link | Các danh sách/form | Nhập từ khóa, kiểm tra không có kết quả, phân trang lọc server, hiển thị mã và tên, xóa lựa chọn |
| M22 | Làm mới khi dữ liệu thay đổi | Dashboard, báo cáo, hồ sơ | Nếu record đổi bởi người khác, báo “Dữ liệu đã thay đổi”, cho tải lại, không ghi đè tự động |

## 7. Thuật ngữ UI và mã gửi backend

Ngoài bảng sau, dùng các tùy chọn gốc ở phụ lục schema. Dùng nhãn nhất quán giữa dropdown, badge, danh sách, lịch sử và hộp thoại. Cùng giá trị ví dụ `ACTIVE` hoặc `COMPLETED` có thể cần nhãn riêng theo ngữ cảnh.

| Nhóm | Mã và nhãn |
|---|---|
| Đối tượng | `Household` → Hộ gia đình; `Citizen` → Công dân; `Both` → Cả hộ và công dân (chỉ trên loại chính sách) |
| Hình thức hỗ trợ | `CASH` → Hỗ trợ tiền; `IN_KIND` → Hỗ trợ hiện vật |
| Giới tính | `Male` → Nam; `Female` → Nữ; `Other` → Khác |
| Quan hệ chủ hộ | `Head` → Chủ hộ; `Spouse` → Vợ/chồng; `Child` → Con; `Parent` → Cha/mẹ; `Other` → Khác |
| Kỳ phân loại | `Poor Household` → Hộ nghèo; `Near-poor Household` → Hộ cận nghèo; `Normal` → Không thuộc hộ nghèo/cận nghèo |
| Nhóm hộ tương thích cũ | `poor` → Hộ nghèo; `near_poor` → Hộ cận nghèo; `disaster` → Ảnh hưởng thiên tai; `policy` → Diện chính sách; `other` → Khác |
| Loại điều kiện | `CLASSIFICATION` → Phân loại hộ; `TARGET_GROUP` → Nhóm đối tượng; `RESIDENCY` → Địa bàn cư trú; `DUPLICATE` → Khoản hỗ trợ trước đó |
| Phép kiểm tra | `EQ` → Bằng; `IN` → Thuộc một trong; `EXISTS` → Có dữ liệu; `NOT_EXISTS` → Không có dữ liệu/bản ghi |
| Khi thiếu dữ liệu | `NEED_VERIFICATION` → Cần xác minh; `FAIL` → Không đạt |
| Kết quả từng điều kiện | `PASS` → Đạt; `FAIL` → Không đạt; `UNKNOWN` → Thiếu dữ liệu |
| Kết quả tổng | `ELIGIBLE` → Đủ điều kiện; `NOT_ELIGIBLE` → Không đủ điều kiện; `NEED_VERIFICATION` → Cần xác minh |
| Rà soát | `NOT_RUN` → Chưa rà soát (chương trình); `QUEUED` → Đang chờ (lần chạy); `RUNNING` → Đang rà soát; `COMPLETED` → Đã hoàn tất; `FAILED` → Rà soát thất bại |
| Phiên bản chính sách | `DRAFT` → Bản nháp; `ACTIVE` → Đang hiệu lực; `EXPIRED` → Hết hiệu lực |
| Gán nhóm | `ACTIVE` → Đang ghi nhận; `VOID` → Đã hủy hiệu lực |
| Nội dung xác minh | `TARGET_GROUP` → Nhóm đối tượng; `RESIDENCY` → Địa bàn cư trú; `CLASSIFICATION` → Phân loại hộ; `OTHER` → Thông tin khác |
| Hồ sơ xác minh | `AWAITING_REVIEW` → Chờ xác minh; `COMPLETED` → Đã hoàn tất |
| Kết luận | `CONFIRMED` → Xác nhận có căn cứ; `NOT_CONFIRMED` → Không xác nhận/không thuộc; `INSUFFICIENT` → Chưa đủ căn cứ |
| Đợt trình | `DRAFT` → Bản nháp; `SUBMITTED` → Đã trình lãnh đạo; `APPROVED` → Đã phê duyệt; `RETURNED` → Yêu cầu bổ sung; `REJECTED` → Đã từ chối |
| Dòng trong đợt | `SELECTED` → Được chọn; `REMOVED` → Đã loại khỏi đợt |
| Khoản chi | `PENDING` → Chờ chi; `PAID` → Đã chi; `FAILED` → Thất bại; `CANCELLED` → Đã hủy |
| Hồ sơ đơn lẻ | `Draft` → Nháp; `Submitted` → Đã tiếp nhận; `Reviewing` → Đang xác minh; `Pending Approval` → Chờ lãnh đạo duyệt; `Returned` → Yêu cầu bổ sung; `Approved` → Đã phê duyệt; `Rejected` → Đã từ chối; `Paid` → Đã xác nhận chi |

## 8. Hợp đồng để nối thiết kế vào Frappe

Đây là hướng dẫn bàn giao frontend, không bắt công cụ dựng UI phải truy cập hệ thống đang chạy. Có thể dùng React, Vue hoặc frontend phù hợp khi triển khai. Ưu tiên cùng origin với site Frappe hoặc reverse proxy cùng origin để giữ phiên, quyền và upload. Tạo layout độc lập của app, không import CSS Desk rồi sửa đè giao diện. Quyết định framework và cách đóng gói thực hiện khi có mã xuất từ công cụ.

### 8.1. API tài nguyên và phiên

| Nhu cầu | Điểm tích hợp |
|---|---|
| Đăng nhập/đăng xuất | Dùng xác thực Frappe hiện có. `POST /api/method/login` với `usr` và `pwd` theo cơ chế hiện hành, `/api/method/logout` để kết thúc phiên. Kiểm tra cấu hình OTP, email link và route đặt lại trước khi triển khai từng biến thể |
| Xác định phiên | Frappe có `/api/method/frappe.auth.get_logged_user`. UI cần một nguồn tin cậy cho user, roles và capabilities. Dashboard trả `roles` và cờ `can_create` chung. Có thể cần một endpoint bootstrap nhỏ để trả quyền theo từng DocType/tác vụ, đánh dấu là việc tích hợp, chưa có API bootstrap riêng trong app |
| Danh sách | `GET /api/resource/<DocType>`, có `fields`, `filters`, `order_by`, `limit_start`, `limit_page_length` theo API. Chọn danh sách trường tối thiểu, lọc và phân trang trên server |
| Chi tiết | `GET /api/resource/<DocType>/<name>`, mã hóa thành phần URL. Không tự mở rộng toàn bộ Link nếu có thể gặp bản ghi người dùng không đọc được |
| Tạo/sửa bản ghi thông thường | `POST /api/resource/<DocType>` và `PUT /api/resource/<DocType>/<name>` chỉ dành cho dữ liệu được phép như hộ, công dân, kỳ mới, quy tắc, chương trình. Lấy phản hồi để xác định mã và trường do server ghi. Không dùng chung cho thao tác quyết định, ghi kết luận hoặc xác nhận chi trả |
| Link autocomplete | Có thể dùng `frappe.desk.search.search_link` hoặc API danh sách có giới hạn và filter. Giữ phạm vi quyền; lọc ứng viên đúng hộ, nhóm đang áp dụng và đúng hồ sơ xác minh |
| Đính kèm | `POST /api/method/upload_file` multipart theo cơ chế Frappe. Lấy `file_url` để gửi trường Attach. Với Verification Case, dùng `is_private=1` và đúng chủ tệp. Kiểm chứng upload theo context và quyền DocType trước khi chọn chiến lược gắn tệp vào bản ghi chỉ đọc |
| Workflow hồ sơ đơn lẻ | Dùng `frappe.model.workflow.get_transitions` để hiển thị hành động hợp lệ và `frappe.model.workflow.apply_workflow` với document/action. Lưu trường cần sửa qua luồng được phép trước khi chuyển. Không truyền nhãn tiếng Việt thay cho giá trị action |
| Xử lý phản hồi | API resource thường bọc tài liệu trong `data`; RPC thường dùng `message`. Xử lý validation, lỗi quyền và hết phiên, tránh hiển thị traceback hoặc coi có HTTP response là tác vụ thành công |

- Giữ cookie phiên do Frappe cấp và cơ chế CSRF; dùng `X-Frappe-CSRF-Token` đúng cấu hình khi cần. Không lưu mật khẩu, secret, token quản trị trong JavaScript, mock data, mã export, localStorage hay repo.
- Quyền ghi do server xác nhận. Ẩn nút ở UI chỉ giảm nhiễu. Không dựa vào lựa chọn vai trò do người dùng tự nhập, không tạo endpoint dùng quyền quản trị chung để trả dữ liệu cho mọi người.
- Không tải toàn bộ Citizen vào bộ nhớ để tìm kiếm. Cẩn trọng với CCCD, địa chỉ, số điện thoại và giấy tờ. Các trang đọc kèm liên kết có thể trả về 403 cho từng tài nguyên liên quan.
- Ánh xạ tên route mới với đúng `doctype` và `name`. Sau mỗi tác vụ, reload tài liệu và các số đếm phụ thuộc; không chỉnh màu trạng thái rồi giả định server đã lưu. Với `Approval Batch.items`, giữ nhận diện dòng đã lưu (đặc biệt `name`), cập nhật qua bản ghi cha và không làm mất những dòng không sửa.
- Khi backend không cung cấp bộ lọc/chỉ số hoặc capability, đánh dấu rõ phần cần bổ sung. Prototype có thể hiển thị dữ liệu mẫu nhưng không được để dữ liệu giả trở thành nguồn thật sau khi nối API.

### 8.2. RPC nghiệp vụ có sẵn

Các method gọi dưới `/api/method/<đường.dẫn.method>`, không gọi trực tiếp qua database từ trình duyệt.

| UI | Method | Kiểu gọi đề xuất và tham số | Phản hồi / chuyển tiếp |
|---|---|---|---|
| P01 | `social_welfare.api.dashboard` | GET, không tham số | `home_title, overview, queues, quick_actions, roles, can_create`; còn `cards, tasks` tương thích |
| D01, lịch sử phân loại | `social_welfare.api.household_history` | GET `household` | `current` và `history`; hiện giới hạn 100 dòng lịch sử |
| D01/D02, lịch sử nhóm | `social_welfare.api.target_group_history` | GET `beneficiary_type, name` | Nhóm, ngày, minh chứng qua hồ sơ xác minh, trạng thái và lý do; tối đa 100 dòng |
| D03 | `social_welfare.api.void_classification` | POST `name, reason` | Mã kỳ, reload lịch sử |
| D05 | `social_welfare.api.void_target_group_assignment` | POST `name, reason` | Mã bản gán, reload lịch sử |
| D09 | `social_welfare.eligibility.screen_program` | POST `program_name` | Mã lần chạy `ER`, chuyển D10. Không phải job polling trong code hiện tại |
| D10 | `social_welfare.eligibility.get_run_results` | GET `run_name` | Tối đa 5.000 dòng gồm `name, beneficiary_type, household, citizen, result_status, reason_summary` |
| D01/D02/D11 | `social_welfare.verification.create_verification_request` | POST `question_type, request_note, target_group?` và `eligibility_result` **hoặc** `beneficiary_type, beneficiary` | Mã `VC`, chuyển D12 |
| D12 | `social_welfare.verification.complete_verification` | POST `name, conclusion, finding, basis, verified_value?, verified_from?, verified_to?, evidence_file?` | Mã `VC`, reload kết luận |
| D10 → D13 | `social_welfare.bulk.create_batch` | POST `run_name, selected_results` (mảng mã `RES`) | Mã `AB`, mở đợt nháp |
| D13, trình | `social_welfare.bulk.submit_batch` | POST `name` | Mã đợt, trạng thái `SUBMITTED` |
| D13, trả về nháp | `social_welfare.bulk.reset_batch` | POST `name` | Mã đợt, trạng thái `DRAFT` nếu trước đó `RETURNED` |
| D13, quyết định | `social_welfare.bulk.decide_batch` | POST `name, decision, note`; `decision` = `APPROVED/REJECTED/RETURNED` | Mã đợt, reload và tải khoản chi nếu duyệt |
| D14 | `social_welfare.bulk.confirm_disbursement` | POST `name, payment_note, receipt_file?` | Mã khoản, reload trạng thái `PAID`, cập nhật báo cáo |
| P02 | `social_welfare.bulk.financial_report` | GET, không tham số | `totals`, `programs` theo mã/tên, `months` theo tháng, `legacy_note` |

### 8.3. Dữ liệu và logic cần giữ khi đổi giao diện

- **Rà soát:** phạm vi toàn bộ hộ chưa lưu trữ hoặc công dân chưa lưu trữ theo loại chương trình. Hộ nghèo/cận nghèo có tiêu chí nhóm hộ ngầm, chương trình công dân có tiêu chí nhóm công dân bắt buộc. Các quy tắc do backend xét trên dữ liệu ngày chốt. Điều kiện bắt buộc `FAIL` ưu tiên hơn `UNKNOWN`. `DUPLICATE` hiện kiểm tra khoản `PENDING/PAID` của cùng chương trình.
- **Lịch sử:** mỗi lần xét là một snapshot. Việc gửi/kết luận xác minh hoặc thay đổi dữ liệu nguồn không sửa snapshot cũ. Theo dõi lần trước/lần sau bằng mã `ER` riêng.
- **Quyết định:** `ELIGIBLE` là kết quả xét. `APPROVED` là quyết định đợt. `PAID` là đã xác nhận khoản. Không gộp ba trạng thái thành một badge “Hoàn tất”.
- **Tính tiền:** báo cáo dựa lên Disbursement của đợt `APPROVED`. Hiện vật vẫn có lượng và số khoản, giá trị tiền không cộng vào KPI. Phần mềm không có chức năng chuyển tiền hoặc kế toán tự động.
- **Phân quyền:** theo schema cộng với guard máy chủ. Những DocType có quyền đọc ngoài menu chỉ mở từ đường dẫn hợp lệ khi cần. Các màn nhiều vai trò phải kiểm tra các điều kiện tách nhiệm vụ. Đường dẫn truy cập trực tiếp không thay quyền.
- **Tương thích dữ liệu:** để nhãn dữ liệu cũ có cảnh báo, giữ trường ẩn trong DB. Không ép mọi bản gán lịch sử phải có Verification Case ở chế độ xem. Không yêu cầu người dùng nhập mã, thời điểm, số đếm hoặc thông tin audit mà server tự điền.

## 9. Dữ liệu mock và kịch bản kiểm tra thiết kế

Bộ mẫu dưới đây phục vụ thiết kế, không phải snapshot database. Giữ tên, mã và số liệu nhất quán qua các màn hình xuất ra.

| Đối tượng | Dữ liệu mock |
|---|---|
| Hộ mẫu | `DEMO-HH-01` ở Tổ 01, có nhóm thiên tai đã xác minh; `DEMO-HH-02` ở Tổ 03, ngoài địa bàn; `DEMO-HH-03` ở Tổ 02, chưa có kết luận nhóm |
| Công dân mẫu | `DEMO-CT-01` Chủ hộ của `DEMO-HH-01` và `DEMO-CT-02` thành viên. Dùng tên/địa chỉ giả lập, có liên kết hai chiều |
| Chương trình | `DEMO-CT-TT-2026`, Hỗ trợ thiên tai năm 2026, đối tượng Hộ gia đình, tiền `2.000.000 ₫/hộ`, ngày chốt `09/11/2026`, gắn `PV-00031` trong mẫu |
| Lần rà soát đầu | `ER-DEMO-01`, hộ 01 đủ, hộ 02 không đủ, hộ 03 cần xác minh. Cho thấy lý do dữ liệu cụ thể |
| Xác minh và lần sau | `VC-DEMO-01` cho hộ 03, người xác minh có căn cứ, Officer gán nhóm. `ER-DEMO-02` có hai hộ đủ điều kiện |
| Đợt và báo cáo | `AB-DEMO-01` đề xuất hai dòng, tổng `4.000.000 ₫`. Sau duyệt, một dòng đã chi `2.000.000 ₫`, một dòng chờ chi `2.000.000 ₫` |
| Công dân và hiện vật | Chương trình khác loại `Citizen`, chọn nhóm `CHILDREN`, cấp 1 bộ dụng cụ. Dòng hiện vật có tên và số lượng. Báo cáo số khoản tăng, tiền giữ 0 |
| Hồ sơ đơn lẻ | `APP-DEMO-01` ở `Reviewing`, Reviewer thấy ô kết quả. Thêm biến thể `Pending Approval` cho Manager và `Approved` cho Finance |

Kịch bản cần thấy trên prototype:

1. Officer đăng nhập → tạo hộ trước → từ hộ thêm công dân → trở lại hộ thấy thành viên/chủ hộ.
2. Officer mở chính sách và phiên bản, chọn quy tắc; Manager kích hoạt; Officer tạo chương trình.
3. Officer rà soát, mở một dòng `NEED_VERIFICATION`; Reviewer nhận việc và kết luận; Officer gán nhóm và chạy lại, có hai lần khác nhau.
4. Officer chọn dòng đủ điều kiện, lưu/trình đợt; Manager thấy ý kiến quyết định bắt buộc, Officer không thấy nút duyệt. Sau duyệt Finance mở khoản, xác nhận và xem KPI tăng.
5. Dựng nhánh trả bổ sung, từ chối, hết phiên, không có quyền, bản cũ không có ngày và form có lỗi. Kiểm tra ở viewport desktop và mobile.
6. Dựng một nhánh hiện vật và một luồng hồ sơ đơn lẻ theo đúng trạng thái. Bảng con luôn đi cùng hồ sơ cha.

## 10. Đoạn yêu cầu có thể đưa cho GPT soạn prompt thiết kế

~~~text
Đọc toàn bộ file đặc tả UI này. Hãy tạo một prompt tổng và các prompt
theo cụm màn hình cho Stitch. Đây là ứng dụng tiếng Việt An sinh xã hội
phường. Thiết kế giao diện riêng, chuyên nghiệp và dễ thao tác cho Officer,
Reviewer, Manager và Finance. Mỗi màn hình phải giữ các trường dữ liệu,
liên kết, điều kiện hiển thị và hành động đúng đặc tả. Dùng mock data nhất
quán, xác định rõ trạng thái giả lập và hành động cần nối API.

Kiểm tra có đủ A01–A08, P01–P03, D01–D15 và C01–C02. Mỗi D có danh sách
và chi tiết, kèm biến thể tạo/sửa nếu được phép. Các M01–M22 phải xuất hiện
dưới dạng modal, drawer hoặc component state tại đúng màn hình. Dashboard
phải có bốn biến thể vai trò. Khai báo rõ các khung responsive và luồng
đi từ hồ sơ nguồn đến báo cáo. Dữ liệu demo giả lập hoàn toàn.

Xuất ra bảng tên màn hình, route gợi ý, quyền, thành phần, hành động và
state. Dùng đúng enum/API ở đặc tả khi đặt annotation bàn giao. Không
tự tạo thêm trang quản trị ERP, AI, chuyển tiền ngân hàng, tính tiền
kế toán hay cổng đăng ký công dân. Các tiện ích chưa có backend phải
được đánh dấu là đề xuất và không nhầm với chức năng đang chạy.
~~~

Có thể chia công cụ thiết kế thành **5 lượt** để giảm nguy cơ bỏ màn hình. Dùng cùng design tokens và sidebar cho tất cả:

| Lượt | Màn hình cần xuất |
|---|---|
| 1 | A01–A08, P01–P03, app shell, header, navigation, thiết kế mobile và các trạng thái chung |
| 2 | D01–D05, thêm hộ/công dân, lịch sử phân loại, xác minh từ đối tượng và gán nhóm |
| 3 | D06–D11, C01, cấu hình chính sách/chương trình, lần chạy, bảng chọn và lý do |
| 4 | D12–D15, C02, P02 hoàn chỉnh, các modal kết luận/quyết định/xác nhận chi và workflow đơn lẻ |
| 5 | Rà lại đủ route và các M01–M22, xuất component/token, liên kết giữa các khung, chú thích API và data mock để bàn giao tích hợp |

**Bàn giao lại cho đội triển khai:** bản xuất thiết kế hoặc mã frontend, danh sách route tương ứng ID, file token màu/khoảng cách/font, component tái sử dụng, ảnh khung desktop/mobile, mock data tập trung và danh sách chức năng chưa nối API. Không xuất server/ORM mới thay Frappe trong lượt thiết kế. Khi có mã mới, bắt đầu nối bằng read-only dashboard/danh sách, sau đó form dân cư, chính sách, rà soát, xác minh, đợt, chi và workflow đơn lẻ.

### Checklist nghiệm thu thiết kế

- [ ] Có đủ 15 danh sách và 15 chi tiết, các biến thể tạo/sửa đúng quyền, hai bảng con ở đúng hồ sơ.
- [ ] Dashboard bốn vai trò có hàng đợi, KPI, thao tác nhanh và không có mục trái quyền.
- [ ] Login/quên mật khẩu/liên kết email nếu bật, đăng xuất, hết phiên, 403, 404, lỗi mạng và dữ liệu trống đều có phương án.
- [ ] Giao diện tiếng Việt, mọi trường nghiệp vụ có nguyên fieldname/enum trong tài liệu hoặc annotation.
- [ ] Tạo hộ trước rồi thêm công dân được thực hiện bằng luồng rõ ràng. Link chủ hộ và công dân mở đúng hồ sơ.
- [ ] Có cả chương trình hộ/công dân và tiền/hiện vật. Xác minh thực hiện từ hai điểm vào; dữ liệu ảnh chụp lần cũ và lần mới nhìn phân biệt được.
- [ ] Có đủ tạo nháp/trình/duyệt/trả bổ sung/từ chối và các điều kiện ngăn thao tác sai. Báo cáo phản ánh số tiền và số khoản tương ứng.
- [ ] Đã đặc tả luồng hồ sơ đơn lẻ riêng, tệp minh chứng riêng tư, giới hạn quyền Reviewer và phiên làm việc.
- [ ] Các CTA thực sự điều hướng hoặc có hook/API dự kiến, không phải nút trang trí. Dữ liệu giả được thay khi nối backend.
- [ ] Có sơ đồ đối chiếu với Frappe API và danh sách chỗ còn cần adapter. Chưa khai báo thành công chức năng chỉ có mock.

## 11. Vị trí mã nguồn để kỹ thuật đối chiếu

Các đường dẫn dưới đây tính từ `development/frappe-bench/apps/social_welfare/social_welfare/`, trừ khi ghi khác.

| Vị trí | Nội dung cần đọc |
|---|---|
| `hooks.py`, `__init__.py` | Định danh app, điểm vào Apps, JS/CSS toàn cục, boot hook, fixtures và kiểm tra quyền app |
| `public/js/ward_login.js`, `public/css/ward_login.css`, `public/images/social-welfare.svg` | Đăng nhập, nhận diện đã có |
| `public/js/ward_session.js`, `public/css/ward_session.css` | Đăng xuất, chống rời form bẩn, bố cục component nghiệp vụ và cột hoạt động đã được ẩn ở một số list |
| `public/js/ward_ui.js`, `public/js/ward_targets.js`, `translations/vi.csv` | Nhãn enum, component tiến độ/trạng thái, thao tác và lịch sử nhóm |
| `workspace_sidebar/social_welfare.json`, `social_welfare/workspace/social_welfare/social_welfare.json` | Sidebar và Workspace |
| `social_welfare/page/an_sinh_xa_hoi/` và `social_welfare/page/bao_cao_tai_chinh/` | Hai Page riêng, quyền Page, template JS và CSS |
| `social_welfare/doctype/<slug_underscore>/` | Metadata `.json`, controller Python, form JS, list JS nếu có |
| `permissions.py`, `api.py` | Quyền, phạm vi bản ghi, dashboard, lịch sử và hủy hiệu lực |
| `eligibility.py`, `verification.py`, `bulk.py` | Rà soát, xác minh, đợt, xác nhận chi và tổng hợp tài chính |
| `fixtures/zz_support_application_workflow.json` | Các bước hồ sơ đơn lẻ, role và action gốc |
| [Kịch bản demo toàn bộ](../HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md) | Trình tự test thủ công và mẫu dữ liệu của app hiện tại |

Phạm vi đã kiểm kê dựa trên mã nguồn app và các điểm vào Frappe mà app sử dụng. Tài liệu này là đặc tả để thiết kế lại, không phải xác nhận giao diện mới đã được dựng hoặc chạy với dữ liệu thật.

## Phụ lục A — Ma trận quyền DocType gốc

Trích từ các file JSON của app ở mức quyền 0. **Đ** = đọc, **T** = tạo, **S** = sửa theo metadata, **BC** = quyền báo cáo của DocType, **X** = xóa nếu có. Quyền trên metadata là một lớp kiểm tra. Hook, controller, workflow và API tiếp tục giới hạn bản ghi, trường và thao tác. Hai bảng con dùng quyền của cha.

| DocType | Officer | Reviewer | Manager | Finance |
|---|---|---|---|---|
| `Household` | Đ, T, S, BC | Đ, BC | Đ, BC | Đ, BC |
| `Citizen` | Đ, T, S, BC | Đ, BC | Đ, BC | — |
| `Household Classification` | Đ, T, S, BC | Đ, BC | Đ, BC | — |
| `Target Group` | Đ, T, S, BC | Đ | Đ, S, BC | Đ |
| `Target Group Assignment` | Đ, T, S, BC | Đ | Đ, BC | — |
| `Policy` | Đ, T, S, BC | Đ | Đ, S, BC | Đ |
| `Policy Version` | Đ, T, S, BC | Đ | Đ, S, BC | Đ |
| `Policy Rule` | Đ, T, S, BC | Đ | Đ, BC | Đ |
| `Support Program` | Đ, T, S, BC | Đ, BC | Đ, BC | Đ, BC |
| `Eligibility Run` | Đ, BC | — | Đ, BC | Đ |
| `Eligibility Result` | Đ, BC | Đ | Đ, BC | Đ |
| `Verification Case` | Đ, BC | Đ, BC | Đ, BC | — |
| `Approval Batch` | Đ, S, BC | Đ | Đ, BC | Đ, BC |
| `Disbursement` | Đ, BC | Đ | Đ, BC | Đ, BC |
| `Support Application` | Đ, T, S, BC | Đ, S, BC | Đ, S, BC | Đ, S, BC |

- Reviewer đọc hộ, công dân, phân loại, nhóm gán và kết quả được cấp theo phạm vi hộ. Hồ sơ xác minh theo người nhận gắn trên chính yêu cầu.
- Quyền **S** trên kỳ phân loại và bản gán nhóm phục vụ tạo dữ liệu mới. Controller khóa nội dung bản đã lưu. Một số tác vụ đặc biệt chạy bằng API có kiểm tra vai trò dù biểu mẫu chỉ có quyền đọc.
- Quyền **S** của bốn role trên Support Application không đồng nghĩa cùng được sửa mọi trường. D15 ghi rõ trường theo workflow.
- Không dùng ma trận quyền này để cho phép thao tác xóa hoặc sửa trạng thái ngay trên UI. Kiểm tra API/action và các điều kiện ở phần màn hình.

## Phụ lục B — Đủ trường cho 17 DocType

Trích từ JSON tại commit nêu đầu tài liệu, theo thứ tự schema. Các field dạng HTML/Section/Column/Tab là vị trí hoặc vùng bố cục. Có thể vẽ lại nhưng không biến thành giá trị gửi khi lưu. Bỏ qua các field mặc định do framework tự quản như `name`, `owner`, `creation`, `modified`, `modified_by`, `docstatus`, `idx` trong form nhập. `name` vẫn được dùng làm mã bản ghi khi gọi API.

**Cách đọc:** cấu hình mặc định chỉ ghi khi JSON khai báo. “Bắt buộc schema” chỉ nói về cờ `reqd`. Điều kiện bắt buộc từ controller phải đọc cùng mục D01–D15. “Chỉ đọc” và “Ẩn” ở đây là thuộc tính JSON; JavaScript hoặc controller có thể áp thêm điều kiện. Cột danh sách/filter là đánh dấu trong Desk hiện có, bố cục mới dùng đề xuất ở phần 5.

### D01 — Household

Định danh theo schema `field:household_code`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_action_panel` | Thao tác hộ gia đình | `HTML` | — | — |
| `identity_section` | Thông tin hộ gia đình | `Section Break` | — | — |
| `household_code` | Mã hộ gia đình | `Data` | — | Duy nhất; Cột danh sách; Lọc nhanh; Chỉ đọc khi `eval:!doc.__islocal` |
| `head_name` | Họ tên chủ hộ | `Data` | — | Bắt buộc schema; Cột danh sách |
| `head_citizen` | Công dân làm chủ hộ | `Link` · `Citizen` | — | Cột danh sách |
| `identity_column` | (Bố cục) | `Column Break` | — | — |
| `residential_group` | Tổ dân phố | `Data` | — | Cột danh sách; Lọc nhanh |
| `address` | Địa chỉ | `Data` | — | Cột danh sách |
| `is_archived` | Đã lưu trữ | `Check` | `0` | Lọc nhanh |
| `verification_section` | Thành viên và phân công | `Section Break` | — | — |
| `member_count` | Số thành viên | `Int` | `0` | Chỉ đọc; Cột danh sách |
| `average_income` | Thu nhập bình quân | `Currency` | `0` | Không âm; Cột danh sách |
| `verification_column` | (Bố cục) | `Column Break` | — | — |
| `assigned_verifier` | Người được giao xác minh | `Link` · `User` | — | — |
| `poverty_status` | Phân loại cũ (chưa rõ kỳ hiệu lực) | `Select` · `Poor Household`, `Near-poor Household`, `Normal` (có lựa chọn trống) | — | Chỉ đọc; Ẩn |
| `classification_section` | Lịch sử phân loại | `Section Break` | — | — |
| `classification_history` | Lịch sử | `HTML` | — | — |
| `target_group_section` | Nhóm đối tượng chính sách của hộ | `Section Break` | — | — |
| `target_group_history` | Lịch sử nhóm | `HTML` | — | — |

### D02 — Citizen

Định danh theo schema `field:citizen_code`. Tiêu đề bản ghi lấy từ `full_name`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `citizen_code` | Mã công dân | `Data` | — | Duy nhất; Cột danh sách; Lọc nhanh; Chỉ đọc khi `eval:!doc.__islocal` |
| `national_id` | Số định danh / CCCD | `Data` | — | Duy nhất; Cột danh sách; Lọc nhanh |
| `full_name` | Họ và tên | `Data` | — | Bắt buộc schema; Cột danh sách |
| `date_of_birth` | Ngày sinh | `Date` | — | Cột danh sách |
| `gender` | Giới tính | `Select` · `Male`, `Female`, `Other` (có lựa chọn trống) | — | Cột danh sách |
| `relationship` | Quan hệ với chủ hộ | `Select` · `Head`, `Spouse`, `Child`, `Parent`, `Other` (có lựa chọn trống) | — | Cột danh sách |
| `phone` | Số điện thoại | `Data` · `Phone` | — | Cột danh sách |
| `household` | Hộ gia đình | `Link` · `Household` | — | Bắt buộc schema; Cột danh sách; Lọc nhanh |
| `is_archived` | Đã lưu trữ | `Check` | `0` | Lọc nhanh |
| `target_group_section` | Nhóm đối tượng chính sách | `Section Break` | — | — |
| `target_group_history` | Lịch sử nhóm | `HTML` | — | — |

### D03 — Household Classification

Định danh theo schema `format:HC-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `household` | Hộ gia đình | `Link` · `Household` | — | Bắt buộc schema; Cột danh sách; Lọc nhanh |
| `classification` | Phân loại | `Select` · `Poor Household`, `Near-poor Household`, `Normal` (có lựa chọn trống) | — | Bắt buộc schema; Cột danh sách |
| `period` | Kỳ phân loại | `Data` | — | Bắt buộc schema; Cột danh sách |
| `valid_from` | Hiệu lực từ | `Date` | — | Cột danh sách; Bắt buộc khi `eval:!doc.is_legacy` |
| `valid_to` | Hiệu lực đến | `Date` | — | Cột danh sách; Bắt buộc khi `eval:!doc.is_legacy` |
| `basis` | Căn cứ phân loại | `Small Text` | — | Bắt buộc schema |
| `evidence` | Tệp minh chứng | `Attach` | — | — |
| `notes` | Ghi chú | `Small Text` | — | — |
| `is_legacy` | Dữ liệu cũ cần rà soát | `Check` | `0` | Chỉ đọc; Cột danh sách |
| `is_void` | Đã hủy hiệu lực | `Check` | — | Chỉ đọc |
| `void_reason` | Lý do hủy hiệu lực | `Small Text` | — | Chỉ đọc |
| `voided_by` | Người hủy hiệu lực | `Link` · `User` | — | Chỉ đọc |
| `voided_at` | Thời điểm hủy hiệu lực | `Datetime` | — | Chỉ đọc |

### D04 — Target Group

Định danh theo schema `field:group_code`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `group_code` | Mã nhóm | `Data` | — | Bắt buộc schema; Duy nhất; Cột danh sách |
| `group_name` | Tên nhóm đối tượng | `Data` | — | Bắt buộc schema; Cột danh sách |
| `description` | Mô tả | `Text` | — | — |
| `is_active` | Đang áp dụng | `Check` | `1` | Cột danh sách |

### D05 — Target Group Assignment

Định danh theo schema `format:TGA-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `target_group` | Nhóm đối tượng | `Link` · `Target Group` | — | Bắt buộc schema; Cột danh sách |
| `citizen` | Công dân | `Link` · `Citizen` | — | Cột danh sách |
| `household` | Hộ gia đình | `Link` · `Household` | — | Cột danh sách |
| `verification_case` | Hồ sơ xác minh | `Link` · `Verification Case` | — | — |
| `valid_from` | Hiệu lực từ | `Date` | — | Bắt buộc schema; Cột danh sách |
| `valid_to` | Hiệu lực đến | `Date` | — | Bắt buộc schema |
| `evidence` | Tệp minh chứng | `Attach` | — | — |
| `status` | Trạng thái | `Select` · `ACTIVE`, `VOID` | `ACTIVE` | Chỉ đọc; Cột danh sách |
| `void_reason` | Lý do hủy hiệu lực | `Small Text` | — | Chỉ đọc |

### D06 — Policy

Định danh theo schema `field:policy_code`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `policy_code` | Mã chính sách | `Data` | — | Bắt buộc schema; Duy nhất; Cột danh sách |
| `policy_name` | Tên chính sách | `Data` | — | Bắt buộc schema; Cột danh sách |
| `description` | Nội dung chính sách | `Text` | — | — |
| `policy_type` | Loại đối tượng | `Select` · `Household`, `Citizen`, `Both` | — | Bắt buộc schema; Cột danh sách |
| `is_active` | Đang áp dụng | `Check` | `1` | Cột danh sách |

### D07 — Policy Version

Định danh theo schema `format:PV-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `policy` | Chính sách | `Link` · `Policy` | — | Bắt buộc schema; Cột danh sách |
| `version_number` | Số phiên bản | `Data` | — | Bắt buộc schema; Cột danh sách |
| `effective_from` | Hiệu lực từ | `Date` | — | Bắt buộc schema; Cột danh sách |
| `effective_to` | Hiệu lực đến | `Date` | — | — |
| `legal_reference` | Căn cứ pháp lý | `Data` | — | Bắt buộc schema |
| `document_file` | Văn bản chính sách | `Attach` | — | — |
| `status` | Trạng thái | `Select` · `DRAFT`, `ACTIVE`, `EXPIRED` | `DRAFT` | Bắt buộc schema; Cột danh sách |
| `approved_by` | Người phê duyệt | `Link` · `User` | — | Chỉ đọc |
| `approved_on` | Thời điểm phê duyệt | `Datetime` | — | Chỉ đọc |

### D08 — Policy Rule

Định danh theo schema `format:PR-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `policy_version` | Phiên bản chính sách | `Link` · `Policy Version` | — | Bắt buộc schema; Cột danh sách |
| `rule_code` | Mã điều kiện | `Data` | — | Bắt buộc schema; Cột danh sách |
| `rule_name` | Tên điều kiện | `Data` | — | Bắt buộc schema; Cột danh sách |
| `condition_type` | Loại điều kiện | `Select` · `CLASSIFICATION`, `TARGET_GROUP`, `RESIDENCY`, `DUPLICATE` | — | Bắt buộc schema; Cột danh sách |
| `operator` | Phép kiểm tra | `Select` · `EQ`, `IN`, `EXISTS`, `NOT_EXISTS` | — | Bắt buộc schema |
| `expected_value` | Giá trị yêu cầu | `Data` | — | — |
| `missing_behavior` | Khi thiếu dữ liệu | `Select` · `NEED_VERIFICATION`, `FAIL` | `NEED_VERIFICATION` | Bắt buộc schema |
| `priority` | Thứ tự kiểm tra | `Int` | `10` | Bắt buộc schema |
| `is_required` | Bắt buộc | `Check` | `1` | — |
| `message` | Giải thích | `Small Text` | — | — |

### D09 — Support Program

Định danh theo schema `field:code`. Tiêu đề bản ghi lấy từ `program_name`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_overview_section` | Tổng quan chương trình | `Section Break` | — | — |
| `ward_flow_panel` | Tiến độ chương trình | `HTML` | — | — |
| `ward_action_panel` | Thao tác chương trình | `HTML` | — | — |
| `program_identity_section` | 1. Thông tin chương trình | `Section Break` | — | — |
| `code` | Mã chương trình | `Data` | — | Bắt buộc schema; Duy nhất; Cột danh sách; Lọc nhanh |
| `program_name` | Tên chương trình | `Data` | — | Bắt buộc schema; Cột danh sách |
| `description` | Mô tả | `Text` | — | — |
| `program_audience_section` | 2. Đối tượng được hỗ trợ | `Section Break` | — | — |
| `beneficiary_type` | Đối tượng nhận hỗ trợ | `Select` · `Household`, `Citizen` | `Household` | Bắt buộc schema; Cột danh sách |
| `target_group` | Nhóm hộ (tương thích dữ liệu cũ) | `Select` · `poor`, `near_poor`, `disaster`, `policy`, `other` (có lựa chọn trống) | — | Cột danh sách |
| `target_group_ref` | Nhóm đối tượng chính sách | `Link` · `Target Group` | — | — |
| `program_policy_section` | 3. Căn cứ rà soát | `Section Break` | — | — |
| `policy_version` | Phiên bản chính sách | `Link` · `Policy Version` | — | — |
| `cutoff_date` | Ngày chốt xét hưởng | `Date` | `Today` | — |
| `program_support_section` | 4. Hình thức và nguồn lực | `Section Break` | — | — |
| `start_date` | Ngày bắt đầu | `Date` | — | Bắt buộc schema; Cột danh sách |
| `end_date` | Ngày kết thúc | `Date` | — | Bắt buộc schema; Cột danh sách |
| `support_type` | Hình thức hỗ trợ | `Select` · `CASH`, `IN_KIND` | `CASH` | Bắt buộc schema |
| `support_amount` | Mức hỗ trợ | `Float` | `0` | Không âm; Cột danh sách |
| `budget_estimate` | Ngân sách dự kiến | `Currency` | — | Không âm |
| `program_status_section` | 5. Tình trạng chương trình | `Section Break` | — | — |
| `screening_status` | Trạng thái rà soát | `Select` · `NOT_RUN`, `RUNNING`, `COMPLETED`, `FAILED` | `NOT_RUN` | Chỉ đọc; Cột danh sách |
| `active` | Đang triển khai | `Check` | `1` | Cột danh sách |
| `is_archived` | Đã lưu trữ | `Check` | `0` | Lọc nhanh |

### D10 — Eligibility Run

Định danh theo schema `format:ER-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_overview_section` | Tổng quan và kết quả rà soát | `Section Break` | — | — |
| `ward_flow_panel` | Tiến độ rà soát | `HTML` | — | — |
| `ward_action_panel` | Thao tác rà soát | `HTML` | — | — |
| `ward_run_summary` | Tổng hợp kết quả | `HTML` | — | — |
| `result_preview` | Danh sách kết quả | `HTML` | — | — |
| `run_context_section` | Thông tin và dữ liệu gốc của lần rà soát | `Section Break` | — | — |
| `support_program` | Chương trình hỗ trợ | `Link` · `Support Program` | — | Bắt buộc schema; Cột danh sách |
| `policy_version` | Phiên bản chính sách | `Link` · `Policy Version` | — | — |
| `cutoff_date` | Ngày chốt | `Date` | — | Bắt buộc schema; Cột danh sách |
| `status` | Trạng thái | `Select` · `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED` | `QUEUED` | Bắt buộc schema; Cột danh sách |
| `total_count` | Tổng đã rà soát | `Int` | — | Chỉ đọc |
| `eligible_count` | Đủ điều kiện | `Int` | — | Chỉ đọc |
| `not_eligible_count` | Không đủ điều kiện | `Int` | — | Chỉ đọc |
| `need_verification_count` | Cần xác minh | `Int` | — | Chỉ đọc |
| `started_by` | Người chạy | `Link` · `User` | — | Chỉ đọc |
| `started_at` | Bắt đầu | `Datetime` | — | Chỉ đọc |
| `completed_at` | Hoàn tất | `Datetime` | — | Chỉ đọc |
| `rule_snapshot` | Bản sao quy tắc | `JSON` | — | Chỉ đọc; Ẩn |

### D11 — Eligibility Result

Định danh theo schema `format:RES-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_overview_section` | Tổng quan kết quả | `Section Break` | — | — |
| `ward_flow_panel` | Tiến độ xét hưởng | `HTML` | — | — |
| `ward_action_panel` | Thao tác xác minh | `HTML` | — | — |
| `ward_result_details` | Giải thích kết quả | `HTML` | — | — |
| `ward_verification_history` | Lịch sử xác minh | `HTML` | — | — |
| `result_context_section` | Thông tin gốc của kết quả | `Section Break` | — | — |
| `eligibility_run` | Lần rà soát | `Link` · `Eligibility Run` | — | Bắt buộc schema; Cột danh sách |
| `beneficiary_type` | Loại đối tượng | `Select` · `Household`, `Citizen` | — | Bắt buộc schema; Cột danh sách |
| `household` | Hộ gia đình | `Link` · `Household` | — | Cột danh sách |
| `citizen` | Công dân | `Link` · `Citizen` | — | Cột danh sách |
| `result_status` | Kết quả | `Select` · `ELIGIBLE`, `NOT_ELIGIBLE`, `NEED_VERIFICATION` | — | Bắt buộc schema; Cột danh sách |
| `reason_summary` | Tóm tắt lý do | `Small Text` | — | Ẩn |
| `evaluated_at` | Thời điểm đánh giá | `Datetime` | — | Chỉ đọc |
| `input_snapshot` | Dữ liệu tại lúc rà soát | `JSON` | — | Chỉ đọc; Ẩn |
| `rule_details` | Chi tiết điều kiện | `Table` · `Eligibility Rule Detail` | — | Ẩn |

### D12 — Verification Case

Định danh theo schema `format:VC-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `overview_section` | Hồ sơ xác minh | `Section Break` | — | — |
| `ward_case_summary` | Tóm tắt xác minh | `HTML` | — | — |
| `ward_action_panel` | Thao tác xác minh | `HTML` | — | — |
| `status` | Trạng thái | `Select` · `AWAITING_REVIEW`, `COMPLETED` | `AWAITING_REVIEW` | Chỉ đọc; Cột danh sách |
| `request_section` | Nội dung được yêu cầu xác minh | `Section Break` | — | — |
| `eligibility_result` | Kết quả rà soát gốc | `Link` · `Eligibility Result` | — | Chỉ đọc |
| `beneficiary_type` | Loại đối tượng | `Select` · `Household`, `Citizen` | — | Bắt buộc schema; Chỉ đọc |
| `household` | Hộ gia đình | `Link` · `Household` | — | Chỉ đọc; Cột danh sách |
| `citizen` | Công dân | `Link` · `Citizen` | — | Chỉ đọc; Cột danh sách |
| `question_type` | Nội dung xác minh | `Select` · `TARGET_GROUP`, `RESIDENCY`, `CLASSIFICATION`, `OTHER` | — | Bắt buộc schema; Chỉ đọc; Cột danh sách |
| `target_group` | Nhóm đối tượng cần xác minh | `Link` · `Target Group` | — | Chỉ đọc |
| `fact_date` | Ngày dữ liệu cần xác minh | `Date` | — | Bắt buộc schema; Chỉ đọc |
| `request_note` | Lý do và yêu cầu xác minh | `Small Text` | — | Bắt buộc schema; Chỉ đọc |
| `assigned_reviewer` | Người được giao xác minh | `Link` · `User` | — | Bắt buộc schema; Chỉ đọc; Cột danh sách |
| `requested_by` | Cán bộ yêu cầu | `Link` · `User` | — | Chỉ đọc |
| `requested_at` | Thời điểm yêu cầu | `Datetime` | — | Chỉ đọc |
| `conclusion_section` | Kết luận và căn cứ | `Section Break` | — | — |
| `conclusion` | Kết luận | `Select` · `CONFIRMED`, `NOT_CONFIRMED`, `INSUFFICIENT` | — | Chỉ đọc; Cột danh sách |
| `verified_value` | Giá trị đã xác minh | `Data` | — | Chỉ đọc |
| `verified_from` | Nhóm được xác minh từ | `Date` | — | Chỉ đọc |
| `verified_to` | Nhóm được xác minh đến | `Date` | — | Chỉ đọc |
| `finding` | Nội dung kết luận | `Small Text` | — | Chỉ đọc |
| `basis` | Căn cứ xác minh | `Small Text` | — | Chỉ đọc |
| `evidence_file` | Tệp minh chứng (nếu có) | `Attach` | — | Chỉ đọc |
| `completed_by` | Người kết luận | `Link` · `User` | — | Chỉ đọc |
| `completed_at` | Thời điểm kết luận | `Datetime` | — | Chỉ đọc |

### D13 — Approval Batch

Định danh theo schema `format:AB-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_overview_section` | Tổng quan đợt trình | `Section Break` | — | — |
| `ward_flow_panel` | Tiến độ đợt trình | `HTML` | — | — |
| `ward_action_panel` | Thao tác đợt trình | `HTML` | — | — |
| `ward_batch_summary` | Tóm tắt đề xuất | `HTML` | — | — |
| `batch_items_section` | Danh sách đề xuất | `Section Break` | — | — |
| `items` | Danh sách đối tượng | `Table` · `Approval Batch Item` | — | Bắt buộc schema |
| `batch_details_section` | Thông tin trình và quyết định | `Section Break` | — | — |
| `support_program` | Chương trình hỗ trợ | `Link` · `Support Program` | — | Bắt buộc schema; Cột danh sách |
| `eligibility_run` | Lần rà soát | `Link` · `Eligibility Run` | — | Bắt buộc schema; Cột danh sách |
| `status` | Trạng thái | `Select` · `DRAFT`, `SUBMITTED`, `APPROVED`, `REJECTED`, `RETURNED` | `DRAFT` | Bắt buộc schema; Chỉ đọc; Cột danh sách |
| `total_beneficiaries` | Số đối tượng đề xuất | `Int` | — | Chỉ đọc |
| `total_amount` | Tổng kinh phí đề xuất | `Currency` | — | Chỉ đọc |
| `submitted_by` | Cán bộ trình | `Link` · `User` | — | Chỉ đọc |
| `submitted_at` | Thời điểm trình | `Datetime` | — | Chỉ đọc |
| `decided_by` | Người quyết định | `Link` · `User` | — | Chỉ đọc |
| `decided_at` | Thời điểm quyết định | `Datetime` | — | Chỉ đọc |
| `decision_note` | Ý kiến quyết định | `Text` | — | Chỉ đọc |

### D14 — Disbursement

Định danh theo schema `format:DIS-{#####}`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `ward_action_panel` | Thao tác chi trả | `HTML` | — | — |
| `approval_batch` | Đợt phê duyệt | `Link` · `Approval Batch` | — | Bắt buộc schema; Cột danh sách |
| `eligibility_result` | Kết quả rà soát | `Link` · `Eligibility Result` | — | Bắt buộc schema |
| `beneficiary_type` | Loại đối tượng | `Select` · `Household`, `Citizen` | — | Bắt buộc schema; Cột danh sách |
| `household` | Hộ gia đình | `Link` · `Household` | — | Cột danh sách |
| `citizen` | Công dân | `Link` · `Citizen` | — | Cột danh sách |
| `support_type` | Loại hỗ trợ | `Select` · `CASH`, `IN_KIND` | — | Bắt buộc schema |
| `amount` | Số tiền | `Currency` | — | Cột danh sách |
| `item_description` | Hiện vật | `Data` | — | — |
| `quantity` | Số lượng | `Float` | — | — |
| `status` | Trạng thái | `Select` · `PENDING`, `PAID`, `FAILED`, `CANCELLED` | `PENDING` | Bắt buộc schema; Cột danh sách |
| `paid_on` | Thời điểm chi trả | `Datetime` | — | Chỉ đọc |
| `confirmed_by` | Người xác nhận | `Link` · `User` | — | Chỉ đọc |
| `payment_note` | Ghi chú chi trả | `Small Text` | — | Chỉ đọc |
| `receipt_file` | Tệp biên nhận | `Attach` | — | Chỉ đọc |

### D15 — Support Application

Định danh theo schema `field:application_code`.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `application_code` | Mã hồ sơ | `Data` | — | Duy nhất; Cột danh sách; Lọc nhanh; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `beneficiary_type` | Đối tượng nhận hỗ trợ | `Select` · `Household`, `Citizen` | `Household` | Bắt buộc schema; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `household` | Hộ gia đình | `Link` · `Household` | — | Bắt buộc schema; Cột danh sách; Lọc nhanh; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `citizen` | Công dân nhận hỗ trợ | `Link` · `Citizen` | — | Cột danh sách; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `program` | Chương trình hỗ trợ | `Link` · `Support Program` | — | Bắt buộc schema; Cột danh sách; Lọc nhanh; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `application_date` | Ngày hồ sơ | `Date` | `Today` | Cột danh sách; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `requested_amount` | Số tiền đề nghị | `Float` | `0` | Không âm; Cột danh sách; Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `approved_amount` | Số tiền phê duyệt | `Float` | `0` | Không âm; Cột danh sách; Chỉ đọc khi `eval:doc.workflow_state != 'Pending Approval'` |
| `reason` | Lý do đề nghị | `Text` | — | Chỉ đọc khi `eval:!['Draft','Returned'].includes(doc.workflow_state)` |
| `review_note` | Ý kiến của lãnh đạo | `Text` | — | Chỉ đọc khi `eval:doc.workflow_state != 'Pending Approval'` |
| `workflow_state` | Trạng thái | `Select` · `Draft`, `Submitted`, `Reviewing`, `Pending Approval`, `Returned`, `Approved`, `Rejected`, `Paid` | `Draft` | Bắt buộc schema; Chỉ đọc; Cột danh sách; Lọc nhanh |
| `verification_note` | Kết quả xác minh | `Small Text` | — | Chỉ đọc khi `eval:!['Submitted','Reviewing'].includes(doc.workflow_state)` |
| `payment_note` | Ghi chú xác nhận chi trả | `Small Text` | — | Chỉ đọc khi `eval:doc.workflow_state != 'Approved'` |
| `submitted_by` | Người trình | `Link` · `User` | — | Chỉ đọc |
| `decided_by` | Người quyết định | `Link` · `User` | — | Chỉ đọc |
| `decided_at` | Thời điểm quyết định | `Datetime` | — | Chỉ đọc |
| `paid_by` | Người xác nhận chi | `Link` · `User` | — | Chỉ đọc |
| `paid_at` | Thời điểm xác nhận chi | `Datetime` | — | Chỉ đọc |

### C01 — Eligibility Rule Detail

Bảng con, thuộc bản ghi cha.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `rule_code` | Mã điều kiện | `Data` | — | Bắt buộc schema; Cột danh sách |
| `rule_name` | Tên điều kiện | `Data` | — | Bắt buộc schema; Cột danh sách |
| `actual_value` | Giá trị thực tế | `Small Text` | — | — |
| `expected_value` | Giá trị yêu cầu | `Data` | — | — |
| `evaluation` | Kết quả | `Select` · `PASS`, `FAIL`, `UNKNOWN` | — | Bắt buộc schema; Cột danh sách |
| `reason` | Giải thích | `Small Text` | — | Cột danh sách |

### C02 — Approval Batch Item

Bảng con, thuộc bản ghi cha.

| Fieldname | Nhãn hiện có | Kiểu và lựa chọn/quan hệ | Mặc định | Cờ và điều kiện trong schema |
|---|---|---|---|---|
| `beneficiary_type` | Loại đối tượng | `Select` · `Household`, `Citizen` | — | Bắt buộc schema; Cột danh sách |
| `household` | Hộ gia đình | `Link` · `Household` | — | Cột danh sách |
| `citizen` | Công dân | `Link` · `Citizen` | — | Cột danh sách |
| `eligibility_result` | Kết quả rà soát | `Link` · `Eligibility Result` | — | Bắt buộc schema; Cột danh sách |
| `proposed_amount` | Số tiền đề xuất | `Currency` | — | Cột danh sách |
| `item_description` | Hiện vật đề xuất | `Data` | — | — |
| `quantity` | Số lượng | `Float` | — | — |
| `remarks` | Ghi chú | `Small Text` | — | — |
| `selection_status` | Chọn/loại | `Select` · `SELECTED`, `REMOVED` | `SELECTED` | Bắt buộc schema; Cột danh sách |
| `change_reason` | Lý do thay đổi | `Small Text` | — | — |
| `modified_by_user` | Người sửa gần nhất | `Link` · `User` | — | Chỉ đọc |
| `modified_at` | Thời điểm sửa | `Datetime` | — | Chỉ đọc |
