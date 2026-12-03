# Kịch bản chạy thử và báo cáo giảng viên — An sinh xã hội phường

**Thời gian trình bày** khoảng 12–15 phút. Mục **Chuẩn bị** làm trước buổi báo cáo. Mục **Trình bày** là thứ tự thao tác trực tiếp và kết quả mong đợi. Xem [kịch bản kiểm thử đợt 4](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md) để chạy đủ cả luồng hồ sơ đơn lẻ.

Câu mở đầu: “Nhóm xây ứng dụng An sinh xã hội phường trong hệ sinh thái ERPNext. Ứng dụng dùng Desk, DocType, phân quyền và cơ chế lưu dữ liệu của Frappe. Nhóm tự xây nghiệp vụ quản lý dân cư, xét hưởng, xác minh, phê duyệt và ghi nhận chi.”

## 1. Mở ứng dụng

1. Mở Docker Desktop. Trong VS Code, mở riêng thư mục `erpnext-system` bằng **File → Open Folder**, rồi chọn **Dev Containers: Reopen in Container**.
2. Trong terminal của Dev Container, chạy lệnh dưới đây nếu site `development.localhost` đã được cài và nâng cấp trước đó:

   ```bash
   cd /workspace/development/frappe-bench
   bench use development.localhost
   bench start
   ```

3. Mở [trang công việc an sinh](http://development.localhost:8000/desk/an-sinh-xa-hoi). Giữ terminal chạy trong lúc trình bày.

Nếu đây là lần đầu chạy sau khi pull và site chưa được cập nhật, dừng `bench start` đang chạy bằng `Ctrl+C`. Từ thư mục Bench, chạy các lệnh dưới đây. Sau đó khởi động lại theo bước 2.

```bash
bench --site development.localhost backup --with-files
bench --site development.localhost migrate
bench --site development.localhost clear-cache
```

Trước buổi báo cáo, kiểm tra đăng nhập bằng bốn tài khoản riêng. Các email dưới đây là gợi ý. Dùng tài khoản đã tạo trên site của bạn và kiểm tra mỗi tài khoản có đúng role tương ứng.

| Tài khoản gợi ý | Role Frappe | Dùng để trình bày |
|---|---|---|
| `officer@example.com` | `Social Welfare Officer` | Nhập dữ liệu, rà soát, gửi xác minh, lập và trình đợt |
| `reviewer@example.com` | `Social Welfare Reviewer` | Nhận hồ sơ từ hàng đợi chung, ghi kết luận và căn cứ |
| `manager@example.com` | `Social Welfare Manager` | Kích hoạt chính sách, quyết định đợt trình |
| `finance@example.com` | `Social Welfare Finance` | Xác nhận chi, xem báo cáo |

Dùng bốn hồ sơ trình duyệt riêng hoặc đăng xuất khi đổi vai trò. Demo trên site phát triển với dữ liệu giả lập. Tài khoản `Administrator` có quyền đặc biệt, vì vậy hãy dùng bốn tài khoản trên để minh họa quyền nghiệp vụ.

## 2. Chuẩn bị dữ liệu trước buổi báo cáo

Quy ước `D` là **ngày chuẩn bị dữ liệu**, ví dụ `2026-12-01`. Dùng ngày này cho **Ngày chốt xét hưởng**. Chọn ngày bắt đầu và kết thúc của chính sách, chương trình và gán nhóm bao phủ `D`. Với `D = 2026-12-01`, có thể nhập `2026-01-01` đến `2026-12-31`. Khi chạy lại trên cùng site, dùng hậu tố mới như `-R2` cho mã hộ, nhóm đối tượng, chính sách và chương trình. Dùng các mã mới ở cả trường liên kết và giá trị yêu cầu của quy tắc `GROUP`. Bạn cũng có thể chuẩn bị trên một site demo riêng.

### A. Tạo hộ, công dân và kỳ phân loại — Officer

| Mã hộ | Họ tên chủ hộ và công dân | Tổ dân phố | Địa chỉ giả lập | Thu nhập bình quân/tháng | Ngày sinh | Giới tính |
|---|---|---|---|---:|---|---|
| `BC-HH-01` | Nguyễn Minh An | `Chơn Tâm 1` | `01 Đường Demo` | 1.800.000 đ | `1980-03-15` | Nam |
| `BC-HH-02` | Trần Thị Bình | `Chơn Tâm 3` | `02 Đường Demo` | 1.900.000 đ | `1982-07-20` | Nữ |
| `BC-HH-03` | Lê Văn Cường | `Chơn Tâm 2` | `03 Đường Demo` | 1.850.000 đ | `1978-11-10` | Nam |

1. Tại **Hộ gia đình**, tạo và lưu từng hộ với tên, tổ dân phố, địa chỉ và thu nhập theo bảng. Để trống **Công dân làm chủ hộ** khi lưu lần đầu.
2. Mở từng hộ → **Thêm công dân vào hộ**. Nhập họ tên, ngày sinh, giới tính theo bảng, chọn quan hệ **Chủ hộ** (`Head`). Để hệ thống sinh mã công dân, để trống CCCD và điện thoại. Mở lại hộ và kiểm tra số thành viên là `1` và liên kết chủ hộ đã có.
3. Trên `BC-HH-01`, bấm **Kiểm tra phân loại hộ**, chọn bộ chuẩn đô thị 2022–2025 cho ngày mẫu trong năm 2026, nhập kỳ `BC-2026` và ngày dữ liệu `D`. Chọn **Thiếu** ở Việc làm, Bảo hiểm y tế và Chất lượng nhà ở, các mục khác **Không thiếu**. Nhập `Đối chiếu phiếu giả lập PKS-BC-01`, xem gợi ý **Hộ nghèo** rồi gửi. Reviewer nhận từ hàng đợi, xác nhận **Hộ nghèo** và ghi căn cứ `Phiếu giả lập PKS-BC-01`. Officer mở lại hồ sơ hoàn tất, **Ghi nhận kỳ phân loại**, nhập khoảng hiệu lực bao phủ `D` rồi lưu. Kỳ này dùng để trình bày phân loại. Quy tắc chương trình thiên tai bên dưới xét nhóm ảnh hưởng và địa bàn.

### B. Chuẩn bị một hộ có nhóm đã xác minh — Officer → Reviewer → Officer

1. Officer vào **Danh mục nhóm đối tượng**, tạo nhóm mã `BC_THIEN_TAI`, tên `BC Hộ ảnh hưởng thiên tai`, **Áp dụng cho → Hộ gia đình**, chọn **Đang áp dụng**.
2. Mở `BC-HH-01` → **Gửi xác minh nhóm**. Chọn `BC_THIEN_TAI`, ghi `Đối chiếu biên bản thiệt hại DEMO-01` rồi **Gửi vào hàng đợi**.
3. Reviewer vào **Hàng đợi xác minh**, bấm **Nhận xác minh** trên đúng mã `VC-…` rồi **Ghi kết luận xác minh**. Chọn **Xác nhận có căn cứ**, nhập khoảng hiệu lực bao phủ ngày yêu cầu và `D`, nội dung `Hộ có ghi nhận ảnh hưởng thiên tai`, căn cứ `Biên bản khảo sát giả lập DEMO-01`. Lưu kết luận.
4. Officer mở lại `BC-HH-01` và kiểm tra bản gán tự động trong lịch sử nhóm. Giữ `BC-HH-02` và `BC-HH-03` chưa có nhóm để lần rà soát đầu có đủ ba loại kết quả.

### C. Tạo chính sách và chương trình — Officer → Manager → Officer

1. Officer tạo **Chính sách** mã `BC-CS-TT`, tên `BC Chính sách hỗ trợ thiên tai`, loại **Hộ gia đình**, chọn **Đang áp dụng**.
2. Tạo **Phiên bản chính sách**, chọn `BC-CS-TT`, số phiên bản `1`, khoảng hiệu lực bao phủ `D`, căn cứ `DEMO-VB-01 — văn bản giả lập`, giữ trạng thái `DRAFT`. Ghi lại mã `PV-_____`.
3. Tạo ba **Quy tắc xét duyệt** cùng liên kết với phiên bản vừa tạo. Đánh dấu **Bắt buộc** và chọn **Cần xác minh** (`NEED_VERIFICATION`) ở cột **Khi thiếu dữ liệu** cho cả ba.

   | Mã | Tên điều kiện | Loại điều kiện | Phép kiểm tra | Giá trị yêu cầu | Thứ tự |
   |---|---|---|---|---|---:|
   | `GROUP` | Có ghi nhận ảnh hưởng thiên tai | Nhóm đối tượng (`TARGET_GROUP`) | Bằng (`EQ`) | `BC_THIEN_TAI` | 10 |
   | `AREA` | Thuộc địa bàn hỗ trợ | Địa bàn (`RESIDENCY`) | Thuộc một trong (`IN`) | `Chơn Tâm 1,Chơn Tâm 2` | 20 |
   | `NO-DUP` | Chưa có khoản hỗ trợ cùng chương trình | Khoản hỗ trợ trước đó (`DUPLICATE`) | Không tồn tại (`NOT_EXISTS`) | Để trống | 30 |

4. Manager mở `PV-_____`, đổi trạng thái sang **Đang hiệu lực** (`ACTIVE`) và lưu. Kiểm tra thông tin người và thời điểm phê duyệt.
5. Officer tạo **Chương trình hỗ trợ** theo bảng dưới đây.

   | Trường | Dữ liệu |
   |---|---|
   | Mã chương trình / tên | `BC-CT-TT` / `BC Hỗ trợ hộ ảnh hưởng thiên tai` |
   | Đối tượng nhận hỗ trợ | Hộ gia đình (`Household`) |
   | Nhóm hộ tương thích dữ liệu cũ | Ảnh hưởng thiên tai (`disaster`) |
   | Phiên bản chính sách | `PV-_____` đã kích hoạt |
   | Ngày chốt / ngày bắt đầu / ngày kết thúc | `D` / khoảng triển khai bao phủ `D` |
   | Hình thức / mức hỗ trợ | Hỗ trợ tiền (`CASH`) / `2000000` |
   | Ngân sách dự kiến | `4000000` |
   | Đang triển khai / Đã lưu trữ | Có / Không |

**Điểm dừng trước buổi báo cáo:** Ba hộ và công dân đã lưu, hộ `01` có nhóm đã xác minh, chính sách đã kích hoạt, chương trình đã lưu. Nếu muốn tập từ đầu đến cuối, dùng một bộ mã khác để buổi báo cáo bắt đầu với dữ liệu chưa được trình duyệt hoặc ghi nhận chi.

## 3. Trình bày trực tiếp trên ứng dụng

### 1. Trang chủ, dữ liệu dân cư và phân loại — Officer · 2 phút

- Mở **Công việc của tôi** để giới thiệu menu của Officer. Mở `BC-HH-01`, chỉ vào chủ hộ, số thành viên, kỳ phân loại và nhóm đã xác minh. Mở liên kết công dân từ hồ sơ hộ nếu cần minh họa hai hồ sơ liên quan.
- **Đạt khi** hộ hiển thị đúng công dân và lịch sử phân loại có kỳ, thời gian, căn cứ.
- **Nói với thầy:** “Form, danh sách và trường `Link` là khả năng có sẵn của Frappe Desk. Nhóm định nghĩa `Household`, `Citizen` và `Household Classification`, tự viết quy tắc đồng bộ chủ hộ, đếm thành viên và kiểm tra kỳ phân loại.”

### 2. Chính sách và chương trình — Officer · 2 phút

- Mở `BC-CT-TT`, chỉ vào **Đối tượng nhận hỗ trợ**, **Ngày chốt xét hưởng** và đường dẫn tới phiên bản chính sách. Mở một quy tắc và giải thích `EQ` là so bằng, `IN` là thuộc danh sách, `NOT_EXISTS` là chưa có bản ghi khoản hỗ trợ cùng chương trình.
- **Đạt khi** chương trình tham chiếu phiên bản `ACTIVE` đúng ngày chốt và hiển thị nút **Chạy rà soát hàng loạt**.
- **Nói với thầy:** “Nhóm dùng DocType, trường `Link`, `Select`, `Date` và Python controller của Frappe để cấu hình dữ liệu. Các điều kiện xét và việc khóa quy tắc của phiên bản đã kích hoạt do nhóm xây.”

### 3. Rà soát lần đầu — Officer · 2 phút

- Trong chương trình, bấm **Chạy rà soát hàng loạt**. Ghi mã `ER-_____`. Tìm `BC-HH-` trong **Danh sách đã rà soát**, nếu có thêm hộ từ dữ liệu khác. Mở **Xem lý do** để cho thầy xem giá trị thực tế, điều kiện và kết quả từng dòng.

   | Hộ | Lần 1 | Lý do |
   |---|---|---|
   | `BC-HH-01` | Đủ điều kiện | Đã có nhóm còn hiệu lực, thuộc Chơn Tâm 1, chưa có khoản hỗ trợ cùng chương trình |
   | `BC-HH-02` | Không đủ điều kiện | Chơn Tâm 3 nằm ngoài địa bàn. Điều kiện bắt buộc không đạt quyết định kết quả dù nhóm còn thiếu |
   | `BC-HH-03` | Cần xác minh | Thuộc Chơn Tâm 2 và còn thiếu thông tin về nhóm |

- **Đạt khi** ba hộ có đúng kết quả trên. Số tổng trên màn hình có thể lớn hơn ba vì lần chạy xét toàn bộ hộ chưa lưu trữ trên site.
- **Nói với thầy:** “Nhóm tự viết bộ xét điều kiện. Hệ thống dùng Frappe Document và bảng con để lưu `Eligibility Run`, từng `Eligibility Result`, dữ liệu tại lần xét và chi tiết từng quy tắc.”

### 4. Xác minh bổ sung và rà soát lại — Officer → Reviewer → Officer · 3 phút

1. Officer mở kết quả của `BC-HH-03` → **Gửi yêu cầu xác minh**. Chọn **Nhóm đối tượng**, chọn `BC_THIEN_TAI`, nhập `Đối chiếu biên bản thiệt hại DEMO-03`.
2. Chuyển sang Reviewer, nhận hồ sơ từ **Hàng đợi xác minh**. Bấm **Ghi kết luận xác minh**, chọn **Xác nhận có căn cứ**, nhập khoảng ngày bao phủ `D`, nội dung `Hộ thuộc nhóm hỗ trợ thiên tai`, căn cứ `Biên bản khảo sát giả lập DEMO-03`. Lưu kết luận và cho xem liên kết tới bản gán nhóm.
3. Đổi về Officer, mở hộ `BC-HH-03` để thấy nhóm đã tự gán. Về chương trình, bấm **Chạy rà soát hàng loạt** lần hai.
4. **Đạt khi** hộ `03` chuyển từ **Cần xác minh** ở lần 1 sang **Đủ điều kiện** ở lần 2. Hộ `01` vẫn đủ điều kiện, hộ `02` vẫn không đủ điều kiện. Mở lại lần 1 để chứng minh kết quả cũ được giữ.

**Nói với thầy:** “`Verification Case` là DocType nhóm tự xây. Frappe cung cấp User, Role, hộp thoại và cơ chế gọi API; nhóm kiểm tra ở máy chủ rằng chỉ Reviewer được giao mới có thể ghi kết luận và việc gán nhóm phải có kết luận phù hợp.”

### 5. Lập và phê duyệt đợt — Officer → Manager · 2 phút

1. Ở lần rà soát 2, lọc **Đủ điều kiện**. Chọn đúng `BC-HH-01` và `BC-HH-03`. Bấm **Lập đợt trình (2 đã chọn)**. Kiểm tra hai dòng, mỗi hộ `2.000.000 ₫`. Ghi mã `AB-_____`, bấm **Trình lãnh đạo**.
2. Chuyển sang Manager → **Đợt trình duyệt** → mở `AB-_____`. Chỉ vào các lựa chọn **Phê duyệt đợt**, **Yêu cầu bổ sung**, **Từ chối đợt**. Chọn **Phê duyệt đợt**, nhập `Đồng ý danh sách và mức hỗ trợ theo hồ sơ DEMO`.
3. **Đạt khi** đợt chuyển sang **Đã phê duyệt** và hệ thống sinh hai khoản **Chờ chi**. Officer chỉ làm bước trình, còn nút quyết định xuất hiện khi mở đợt đã trình bằng Manager.

**Nói với thầy:** “Đợt trình dùng DocType chính và Child Table cho danh sách đối tượng. Các nút đổi trạng thái, kiểm tra vai trò và chặn tự phê duyệt là logic Python của app. Luồng hồ sơ đơn lẻ dùng Frappe Workflow để cấu hình các chuyển trạng thái.”

### 6. Xác nhận chi và đối chiếu báo cáo — Finance · 2 phút

1. Có thể mở **Báo cáo tài chính** trước để chụp mốc **Đã duyệt 4.000.000 ₫**, **Đã chi 0 ₫**, **Chờ chi 4.000.000 ₫** của chương trình. Sau đó mở **Khoản chi**, lọc theo đợt `AB-_____`. Chọn khoản của hộ `01`, bấm **Xác nhận đã chi**, nhập `Ghi nhận chi thử cho hộ BC-HH-01`, rồi xác nhận. Giữ khoản hộ `03` ở **Chờ chi**.
2. Mở **Báo cáo tài chính** → **Làm mới**. Trong bảng **Theo chương trình**, tìm dòng `BC Hỗ trợ hộ ảnh hưởng thiên tai`.
3. **Đạt khi** dòng chương trình hiện **Đã duyệt 4.000.000 ₫**, **Đã chi 2.000.000 ₫**, **Chờ chi 2.000.000 ₫**. Nếu xác nhận tiếp khoản của hộ `03`, kết quả đổi thành **Đã chi 4.000.000 ₫**, **Chờ chi 0 ₫**. Các thẻ tổng ở đầu trang có thể cộng cả chương trình khác trên site.

**Nói với thầy:** “`Disbursement` là hồ sơ ghi nhận chi nghiệp vụ. Trang báo cáo dùng Frappe Desk Page và API của app để tính số tiền từ các khoản chi. Bản hiện tại ghi nhận người và thời điểm xác nhận, chưa hạch toán vào ERPNext Accounts hay chuyển tiền qua ngân hàng.”

## 4. Chức năng có thể mở thêm khi thầy hỏi

| Câu hỏi | Thao tác trên ứng dụng và kết quả mong đợi |
|---|---|
| App có chương trình cho công dân không? | Officer mở một công dân và phần **Nhóm đối tượng chính sách** để chỉ cách gửi xác minh và gán nhóm. Mở form **Chương trình hỗ trợ**, chọn đối tượng **Công dân** và chỉ trường **Nhóm đối tượng chính sách**. Khi chạy với phiên bản chính sách dành cho Công dân hoặc Cả hai, hệ thống xét các công dân chưa lưu trữ. Nhóm được chọn trên chương trình là điều kiện bắt buộc. |
| Có xử lý từng hồ sơ không? | Mở **Hồ sơ hỗ trợ đơn lẻ** với một bản ghi demo. Trình bày chuỗi **Nháp → Đã tiếp nhận → Đang xác minh → Chờ lãnh đạo duyệt → Đã phê duyệt → Đã xác nhận chi**. Frappe Workflow điều phối trạng thái và role. Trạng thái `Paid` của luồng cũ chưa được cộng vào báo cáo khoản chi theo đợt. |
| Giao diện thay đổi theo quyền như thế nào? | So sánh trang công việc của Officer, Reviewer và Finance. Chỉ Officer có thao tác tạo hộ trong các tài khoản demo. Reviewer thấy hồ sơ được giao, Finance thấy khoản chi và báo cáo. Dùng cùng một đợt đã trình để so sánh các nút Officer và Manager thấy. |
| Phân loại hộ có kiểm tra dữ liệu sai không? | Trên hộ `01`, thử thêm kỳ mới có ngày chồng kỳ đã lưu và đầy đủ căn cứ. **Đạt khi** máy chủ từ chối lưu. Đóng form chưa lưu sau khi minh họa. |

## 5. Ghi kết quả chạy thử

| Điểm cần kiểm tra | Mã hồ sơ / giá trị thực tế | Kết quả |
|---|---|---|
| Hộ, công dân và kỳ phân loại xuất hiện đúng | | ☐ Đạt ☐ Chưa đạt |
| Phiên bản chính sách đã kích hoạt | `PV-_____` | ☐ Đạt ☐ Chưa đạt |
| Lần 1 có đủ ba kết quả trên ba hộ mẫu | `ER-_____` | ☐ Đạt ☐ Chưa đạt |
| Reviewer có kết luận và căn cứ, hệ thống tự gán nhóm | `VC-_____` / `TGA-_____` | ☐ Đạt ☐ Chưa đạt |
| Lần 2 đổi kết quả hộ 03, lần 1 được giữ | `ER-_____` | ☐ Đạt ☐ Chưa đạt |
| Manager duyệt đợt, sinh hai khoản chi | `AB-_____` | ☐ Đạt ☐ Chưa đạt |
| Báo cáo đúng số tiền trước và sau xác nhận | | ☐ Đạt ☐ Chưa đạt |
| Menu và nút phù hợp với từng vai trò | | ☐ Đạt ☐ Chưa đạt |

Nếu sidebar hiện **No Sidebar Items**, kiểm tra role, đăng xuất rồi đăng nhập lại và tải lại trang bằng `Ctrl+Shift+R`. Nếu vẫn trống, có thể mở các danh sách được cấp quyền bằng ô **Search** (`Ctrl+K`), tìm theo tên DocType trong kịch bản, đồng thời ghi riêng lỗi menu trong phiếu chạy thử. Nếu không thấy nút nghiệp vụ, kiểm tra trạng thái hồ sơ, tài khoản đang dùng và phiên bản đã migrate/build. Mục **Kết quả** để trống cho đến khi thao tác trên app.

Đọc thêm [bộ test đầy đủ và các tình huống bị chặn](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md), [các DocType nghiệp vụ](TONG_QUAN_CHUC_NANG_VA_LUONG_VAI_TRO.md), [tài liệu DocType của Frappe](https://docs.frappe.io/framework/user/en/basics/doctypes) và [tài liệu bảng con](https://docs.frappe.io/framework/user/en/basics/doctypes/child-doctype).
