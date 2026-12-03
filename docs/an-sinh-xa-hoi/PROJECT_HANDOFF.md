# Bàn giao ứng dụng an sinh xã hội phường

Cập nhật ngày **03/12/2026**. Dự án dùng **ERPNext/Frappe + MariaDB**. App nghiệp vụ là `social_welfare`, source được theo dõi trực tiếp trên nhánh `thang` của repo nhóm.

- [Hướng dẫn code-first](CODE_FIRST.md) có lệnh sao lưu, cập nhật schema và khởi động.
- [Kịch bản demo toàn bộ](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md) có dữ liệu giả lập, bước thao tác và kết quả mong đợi.
- [Tổng quan theo vai trò](TONG_QUAN_CHUC_NANG_VA_LUONG_VAI_TRO.md) có ma trận quyền và cách xử lý từng luồng.

## 1. Source và môi trường

Repo nhóm là [CSHTTT](https://github.com/tuanhung-1/CSHTTT). `origin` trỏ tới repo nhóm, còn `upstream` theo dõi Frappe Docker. Cấu hình Dev Container dùng `.devcontainer/devcontainer.json` và `.devcontainer/docker-compose.yml`.

| Thành phần | Cấu hình |
|---|---|
| App nghiệp vụ | `development/frappe-bench/apps/social_welfare/` |
| Nền tảng | Frappe và ERPNext version-16, Python từ 3.14 theo khai báo app |
| Cơ sở dữ liệu và hàng đợi | MariaDB, Redis cache và Redis queue |
| Bench trong Dev Container | `/workspace/development/frappe-bench` |
| Site phát triển | `development.localhost` |
| Cổng web, realtime, watcher | 8000, 9000, 6787 |

Mở thư mục repo riêng bằng VS Code rồi chọn **Dev Containers: Reopen in Container**. Nếu site và app đã được cài, làm theo [hướng dẫn code-first](CODE_FIRST.md) rồi vào [Công việc của tôi](http://development.localhost:8000/desk/an-sinh-xa-hoi). Clone mới cần chuẩn bị Bench, site và đăng ký/cài app trước khi migrate. Giữ thư mục chứa source riêng của app khi khởi tạo Bench. `pwd.yml` của Frappe Docker phục vụ demo ERPNext nền tảng.

## 2. Vị trí mã nguồn

Các đường dẫn bên dưới tính từ thư mục app.

| Đường dẫn | Trách nhiệm |
|---|---|
| `social_welfare/hooks.py`, `migrations.py`, `patches.txt` | Điểm nạp app, quyền, fixtures và danh sách patch |
| `social_welfare/permissions.py` | Quyền theo vai trò, phạm vi hồ sơ Reviewer và menu Desk |
| `social_welfare/api.py` | Công việc theo vai trò, lịch sử và danh sách phân nhóm |
| `social_welfare/classification.py`, `verification.py` | Gợi ý phân loại, hàng đợi Reviewer, kết luận và tự động gán nhóm |
| `social_welfare/eligibility.py`, `bulk.py` | Rà soát, lập đợt, quyết định, xác nhận chi và báo cáo |
| `social_welfare/social_welfare/doctype/` | Schema JSON, controller Python và form JavaScript |
| `social_welfare/social_welfare/page/` | Công việc của tôi, Hàng đợi xác minh, Phân nhóm đối tượng và Báo cáo tài chính |
| `social_welfare/workspace_sidebar/social_welfare.json` | Sidebar nghiệp vụ tiếng Việt |
| `social_welfare/fixtures/`, `social_welfare/patches/` | Vai trò, workflow đơn lẻ và chuyển đổi dữ liệu |
| `social_welfare/public/`, `social_welfare/translations/vi.csv` | Giao diện dùng chung và bản dịch |
| `social_welfare/tests/` và test trong từng DocType | Kiểm thử nghiệp vụ và dữ liệu demo |

Các thư mục Docker, CI và tài liệu hạ tầng ở repo gốc phục vụ phần nền tảng Frappe.

## 3. Các luồng hiện hành

- **Hồ sơ dân cư.** Officer lưu hộ với thu nhập bình quân bắt buộc và chọn tổ dân phố từ danh mục. Nếu thu nhập bằng 0, xác nhận hộ không có thu nhập. Sau khi lưu hộ, thêm công dân và liên kết chủ hộ. App đếm thành viên theo liên kết hộ, chuẩn hóa định danh và kiểm tra ràng buộc chủ hộ.
- **Xác minh nhóm.** Officer chọn nhóm đúng loại hộ/công dân và gửi vào hàng đợi chung. Reviewer nhận hồ sơ, đối chiếu rồi lưu kết luận và căn cứ. Khi xác nhận có căn cứ, hệ thống tạo hoặc dùng lại bản gán đang bao phủ thời gian đã xác minh. Lịch sử liên kết nguồn và hiệu lực. Hồ sơ cũ đã phân công tiếp tục thuộc người đã được giao.
- **Phân loại hộ.** Officer xem gợi ý theo bộ chuẩn và chỉ số thiếu hụt rồi gửi phiếu. Reviewer nhận và xác nhận. Officer ghi nhận kỳ chính thức từ hồ sơ đã xác minh với khoảng hiệu lực. App kiểm tra chồng kỳ, giữ lịch sử và cho Manager hủy hiệu lực có lý do. Bản cũ chưa rõ kỳ vẫn tra cứu được.
- **Hỗ trợ theo đợt.** Manager kích hoạt phiên bản chính sách. Officer chạy rà soát, đối chiếu căn cứ, xử lý xác minh bổ sung rồi lập đợt từ các kết quả đủ điều kiện. Manager quyết định đợt. Khi duyệt, hệ thống sinh khoản chờ chi. Finance xác nhận chi và báo cáo tổng hợp theo chương trình/tháng.
- **Hồ sơ đơn lẻ.** Officer chọn **Người xác minh hồ sơ đơn lẻ** trên hộ đã lưu và trình hồ sơ. Reviewer được phân công xác minh, Manager quyết định, Finance ghi nhận `Paid`. Báo cáo tài chính theo đợt lấy số liệu từ `Disbursement`. Xem [hướng dẫn một vòng đơn lẻ](HUONG_DAN_MOT_VONG.md).

Các tài khoản, mật khẩu, tệp tải lên và dữ liệu nghiệp vụ thuộc từng site. Tạo tài khoản riêng cho Officer, Reviewer, Manager và Finance khi kiểm tra quyền. Administrator phục vụ quản trị Frappe.

## 4. Kiểm tra và nâng cấp

- Đợt 1–3 đã được người dùng kiểm tra trên giao diện site phát triển. Đợt 4 đã sao lưu database và tệp, nạp schema, kiểm tra 39 điểm chỉ đọc về danh mục, quyền theo vai trò, workflow đơn lẻ và dữ liệu dùng khi rà soát.
- Dùng [kịch bản demo toàn bộ](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md) để nghiệm thu xuyên suốt trên giao diện. Dữ liệu mẫu có mã riêng để kiểm tra nhiều lượt.
- Khi cập nhật schema hoặc quyền, sao lưu site và migrate từ mã nguồn. Kiểm tra lại menu sau khi đăng xuất và đăng nhập. Các patch chuyển đổi dữ liệu được ghi nhận trong `Patch Log`.
- Chạy suite nghiệp vụ trên site test riêng đã cài app và bật `allow_tests`.

```bash
bench --site test_ward.localhost run-tests --app social_welfare --skip-before-tests
```

Đọc phần tổng kết test trong log. Khi chuẩn bị Git, chỉ chọn mã nguồn, cấu hình chia sẻ và tài liệu; giữ dữ liệu site, bản sao lưu và thông tin đăng nhập ở môi trường local.
