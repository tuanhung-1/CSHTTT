# Kịch bản demo và kiểm thử toàn bộ ứng dụng An sinh xã hội phường

Tài liệu này dùng để:

- demo chức năng trước giảng viên;
- giúp thành viên nhóm nhập một bộ dữ liệu thống nhất;
- kiểm tra luồng xuyên suốt từ dữ liệu dân cư đến rà soát, xác minh, phê duyệt, chi trả và báo cáo;
- kiểm tra phân quyền của bốn vai trò nghiệp vụ.

Toàn bộ tên người, địa chỉ, căn cứ và mã trong tài liệu là **dữ liệu giả lập**. Không dùng để ra quyết định hoặc chi trả thực tế.

Ứng dụng sử dụng **ERPNext/Frappe và MariaDB**. Dữ liệu nằm trong database của từng site, không tự đi theo Git.

Kịch bản dùng **ngày chốt là ngày chạy demo**, ví dụ `03/12/2026`. Khi chạy ngày khác, thay ngày mẫu ở các bước bên dưới bằng ngày trên site và chọn các khoảng hiệu lực bao phủ ngày đó. Yêu cầu nhóm gửi từ hộ hoặc công dân dùng ngày gửi. Giữ hai lần rà soát cùng ngày chốt để kết luận âm của hộ 02 vẫn khớp ngày cần xác minh.

---

## 1. Phạm vi chức năng được kiểm tra

| Phân hệ | Nội dung kiểm tra |
|---|---|
| Hộ gia đình | Tạo hộ với thu nhập bắt buộc, chọn tổ dân phố từ danh mục, lưu lịch sử |
| Công dân | Tạo chủ hộ và thành viên, tự tính số thành viên, liên kết chủ hộ |
| Phân loại hộ | Xem gợi ý theo bộ chuẩn và chỉ số thiếu hụt, gửi xác minh, ghi kỳ chính thức và kiểm tra chồng lấn |
| Nhóm đối tượng | Lọc theo hộ/công dân, tự gán sau kết luận xác nhận, xem nguồn và hiệu lực bản gán |
| Hồ sơ xác minh | Officer gửi yêu cầu, Reviewer nhận từ hàng đợi chung rồi ghi kết luận và căn cứ |
| Chính sách | Tạo chính sách, phiên bản, quy tắc; Manager kích hoạt phiên bản |
| Chương trình hỗ trợ | Chọn đối tượng, chính sách, ngày chốt, hình thức và mức hỗ trợ |
| Rà soát hàng loạt | Quét đối tượng, sinh ba kết quả và giải thích từng điều kiện |
| Đợt trình duyệt | Chọn đối tượng đủ điều kiện, điều chỉnh có lý do, trình lãnh đạo |
| Phê duyệt | Manager phê duyệt, từ chối hoặc yêu cầu bổ sung cả đợt |
| Chi trả | Tạo khoản chi sau phê duyệt; Finance xác nhận đã chi |
| Báo cáo tài chính | Tổng đã duyệt, đã chi, chờ chi và số liệu theo chương trình/tháng |
| Hồ sơ đơn lẻ cũ | Kiểm tra workflow cũ từ Draft đến Paid để bảo đảm tương thích |
| Phân quyền | Menu, danh sách, nút thao tác và truy cập trực tiếp theo vai trò |

Luồng chính để demo là:

`Dữ liệu dân cư → Kiểm tra phân loại và xác minh nhóm → Chính sách → Chương trình → Rà soát → Xác minh bổ sung → Rà soát lại → Đợt trình → Phê duyệt → Chi trả → Báo cáo`

---

## 2. Chuẩn bị môi trường

### 2.1. Sau khi pull code

Mở terminal bên trong Dev Container và chạy từ Bench. Nếu đang ở PowerShell trên Windows, có thể vào container bằng `docker exec -it -w /workspace/development/frappe-bench erpnext-system_devcontainer-frappe-1 bash`. Thay tên container nếu `docker ps` hiển thị tên khác.

```bash
cd /workspace/development/frappe-bench
bench --site development.localhost backup --with-files
bench --site development.localhost migrate
bench --site development.localhost clear-cache
```

Các DocType, Page và quyền của app được nạp từ mã nguồn. Bản sao lưu ở `sites/development.localhost/private/backups`. Nếu site chưa chạy, dùng `bench use development.localhost` rồi `bench start` và giữ terminal đó mở. Nếu Bench đang chạy, mở trang [Công việc của tôi](http://development.localhost:8000/desk/an-sinh-xa-hoi).

Sau khi migrate, đăng xuất, đăng nhập lại và nhấn `Ctrl + Shift + R`. Nếu site thiếu bundle CSS hoặc JS, chạy `bench build` trong Bench rồi tải lại.

### 2.2. Tài khoản

Mỗi người tự tạo tài khoản trên site của mình. Không ghi mật khẩu vào Git hoặc tài liệu.

| Tài khoản gợi ý | Role duy nhất cần gán | Vai trò trong demo |
|---|---|---|
| `officer@example.com` | `Social Welfare Officer` | Cán bộ an sinh nhập dữ liệu, gửi xác minh, rà soát và trình |
| `reviewer@example.com` | `Social Welfare Reviewer` | Nhận hồ sơ từ hàng đợi chung, ghi kết luận và xử lý hồ sơ đơn lẻ được phân công |
| `manager@example.com` | `Social Welfare Manager` | Lãnh đạo kích hoạt chính sách và quyết định đợt trình |
| `finance@example.com` | `Social Welfare Finance` | Cán bộ tài chính xác nhận chi và xem báo cáo |

Không dùng `Administrator` để chứng minh phân quyền. Administrator có quyền đặc biệt của Frappe.

### 2.3. Quy ước mã dữ liệu demo

Trước khi nhập, tìm mã trong danh sách tương ứng. Nếu chạy lại, thêm hậu tố `-R2` cho mã hộ, công dân (nếu nhập tay), chính sách và chương trình, thêm `_R2` cho mã nhóm. Thay các mã liên quan trong quy tắc, yêu cầu xác minh và bước chọn hồ sơ theo cùng bộ mã. Dùng chương trình mới để các khoản chi của lần demo trước không ảnh hưởng quy tắc chống trùng.

| Loại dữ liệu | Mã dùng trong kịch bản |
|---|---|
| Nhóm đối tượng | `DEMO_DISASTER_AFFECTED` |
| Chính sách | `DEMO-POLICY-DISASTER-2026` |
| Chương trình hàng loạt | `DEMO-FULL-HH-2026` |
| Chương trình đơn lẻ cũ | `DEMO-LEGACY-POOR-2026` |
| Hộ gia đình | `DEMO-HH-01` đến `DEMO-HH-06` |
| Công dân | Để hệ thống tự sinh mã hoặc dùng `DEMO-CT-01` đến `DEMO-CT-06` |

Tạo một bảng ghi kết quả khi demo:

| Dữ liệu | Mã thực tế được tạo |
|---|---|
| Policy Version | `PV-_____` |
| Lần rà soát 1 | `ER-_____` |
| Lần rà soát 2 | `ER-_____` |
| Đợt trình | `AB-_____` |
| Hồ sơ xác minh của hộ 03 | `VC-_____` |
| Hồ sơ xác minh địa bàn hộ 05 | `VC-_____` |
| Hồ sơ xác minh phân loại hộ 06 | `VC-_____` |
| Kỳ phân loại hộ 06 | `HC-_____` |
| Khoản chi hộ 01, 03, 05 | `DIS-_____` / `DIS-_____` / `DIS-_____` |
| Hồ sơ hỗ trợ đơn lẻ hộ 06 | `APP-_____` |

---

## 3. Bộ dữ liệu hộ và kết quả mong đợi

Năm hộ đầu dùng cho luồng rà soát hàng loạt. Hộ thứ sáu dùng cho workflow đơn lẻ cũ.

| Mã hộ | Chủ hộ giả lập | Tổ dân phố ban đầu | Nhóm tại lần rà soát 1 | Kết quả lần 1 | Xử lý giữa hai lần | Kết quả lần 2 |
|---|---|---|---|---|---|---|
| `DEMO-HH-01` | Nguyễn Minh An | `Chơn Tâm 1` | Hệ thống đã gán | Đủ điều kiện | Giữ dữ liệu | Đủ điều kiện |
| `DEMO-HH-02` | Trần Thị Bình | `Chơn Tâm 1` | Reviewer xác nhận **không thuộc nhóm** | Không đủ điều kiện | Giữ dữ liệu | Không đủ điều kiện |
| `DEMO-HH-03` | Lê Văn Cường | `Chơn Tâm 2` | Chưa có dữ liệu | Cần xác minh | Reviewer xác nhận để hệ thống gán | Đủ điều kiện |
| `DEMO-HH-04` | Phạm Thị Dung | `Chơn Tâm 3` | Hệ thống đã gán | Không đủ điều kiện | Giữ dữ liệu | Không đủ điều kiện |
| `DEMO-HH-05` | Võ Văn Em | Để trống | Hệ thống đã gán | Cần xác minh | Xác minh địa bàn, cập nhật `Chơn Tâm 2` | Đủ điều kiện |
| `DEMO-HH-06` | Đặng Thị Phương | `Chơn Tâm 1` | Chưa có nhóm thiên tai | Cần xác minh, bỏ qua trong luồng chính | Dùng kỳ Hộ nghèo cho luồng đơn lẻ | Cần xác minh, bỏ qua khi lập đợt |

Lưu ý: rà soát hàng loạt xét **toàn bộ hộ chưa lưu trữ trên site**, không chỉ năm hộ demo. Khi kiểm tra, dùng ô tìm kiếm để lọc các mã bắt đầu bằng `DEMO-HH-`.

---

## 4. Giai đoạn A — Nhập dữ liệu dân cư

Thực hiện bằng tài khoản **Officer**.

### 4.1. Tạo sáu hộ gia đình

Vào **Hộ gia đình → Add Household**. Với mỗi hộ, nhập:

| Trường | HH-01 | HH-02 | HH-03 | HH-04 | HH-05 | HH-06 |
|---|---|---|---|---|---|---|
| Mã hộ gia đình | `DEMO-HH-01` | `DEMO-HH-02` | `DEMO-HH-03` | `DEMO-HH-04` | `DEMO-HH-05` | `DEMO-HH-06` |
| Họ tên chủ hộ | Nguyễn Minh An | Trần Thị Bình | Lê Văn Cường | Phạm Thị Dung | Võ Văn Em | Đặng Thị Phương |
| Ngày sinh chủ hộ | `1980-03-15` | `1982-07-20` | `1978-11-10` | `1985-01-25` | `1975-09-05` | `1984-06-18` |
| Giới tính chủ hộ | Nam | Nữ | Nam | Nữ | Nam | Nữ |
| Tổ dân phố | `Chơn Tâm 1` | `Chơn Tâm 1` | `Chơn Tâm 2` | `Chơn Tâm 3` | Để trống | `Chơn Tâm 1` |
| Địa chỉ | `01 Đường Demo, phường Hòa Khánh` | `02 Đường Demo, phường Hòa Khánh` | `03 Đường Demo, phường Hòa Khánh` | `04 Đường Demo, phường Hòa Khánh` | Để trống | `06 Đường Demo, phường Hòa Khánh` |
| Thu nhập bình quân | `800000` | `900000` | `850000` | `950000` | `700000` | `650000` |
| Người xác minh hồ sơ đơn lẻ | Để trống | Để trống | Để trống | Để trống | Để trống | Sau khi lưu hộ, mở lại và chọn `reviewer@example.com` |
| Đã lưu trữ | Không chọn | Không chọn | Không chọn | Không chọn | Không chọn | Không chọn |

Để trống số định danh/CCCD và số điện thoại chủ hộ nếu không có dữ liệu mẫu. Khi lưu hộ, hệ thống tạo công dân Chủ hộ từ thông tin vừa nhập.

Kết quả mong đợi:

- hộ lưu thành công;
- số thành viên bằng `1`, công dân Chủ hộ đã được liên kết;
- danh mục tổ dân phố tìm được theo tên;
- hồ sơ nhóm và phân loại sẽ đi qua hàng đợi chung. Người xác minh đặt trên hộ 06 chỉ dùng cho luồng hồ sơ đơn lẻ.

### 4.2. Kiểm tra công dân Chủ hộ

Mở từng hộ, kiểm tra công dân Chủ hộ đã xuất hiện trong **Danh sách thành viên** với tên, ngày sinh và giới tính đã nhập ở bước 4.1. Không tạo lại công dân Chủ hộ.

| Hộ | Họ và tên | Ngày sinh | Giới tính | Quan hệ với chủ hộ |
|---|---|---|---|---|
| `DEMO-HH-01` | Nguyễn Minh An | `1980-03-15` | Nam | Chủ hộ |
| `DEMO-HH-02` | Trần Thị Bình | `1982-07-20` | Nữ | Chủ hộ |
| `DEMO-HH-03` | Lê Văn Cường | `1978-11-10` | Nam | Chủ hộ |
| `DEMO-HH-04` | Phạm Thị Dung | `1985-01-25` | Nữ | Chủ hộ |
| `DEMO-HH-05` | Võ Văn Em | `1975-09-05` | Nam | Chủ hộ |
| `DEMO-HH-06` | Đặng Thị Phương | `1984-06-18` | Nữ | Chủ hộ |

Kết quả mong đợi:

- số thành viên bằng `1`;
- công dân được liên kết làm chủ hộ;
- tên chủ hộ đồng bộ;
- một hộ không thể có hai công dân cùng quan hệ Chủ hộ.

Để demo số thành viên, thêm một thành viên vào `DEMO-HH-01`:

| Trường | Dữ liệu |
|---|---|
| Họ và tên | Nguyễn Thị Lan |
| Ngày sinh | `1983-08-22` |
| Giới tính | Nữ |
| Quan hệ với chủ hộ | Vợ/chồng |
| Hộ gia đình | `DEMO-HH-01` |

Kết quả mong đợi: số thành viên của `DEMO-HH-01` bằng `2`.

### 4.3. Kiểm tra phân loại và ghi kỳ chính thức cho `DEMO-HH-06`

Officer mở hộ đã lưu → **Kiểm tra phân loại hộ**.

| Trường | Dữ liệu |
|---|---|
| Bộ chuẩn | **Chuẩn quốc gia 2022–2025 (đô thị)** cho ngày mẫu trong năm 2026 |
| Kỳ phân loại | `DEMO-2026` |
| Ngày dữ liệu | Ngày demo, ví dụ `03/12/2026` |
| Nội dung cần đối chiếu | `Đối chiếu thu nhập 650.000 đồng/người/tháng và ba chỉ số thiếu hụt của hộ 06 theo phiếu giả lập PKS-DEMO-06.` |

| Chỉ số | Đánh giá |
|---|---|
| Việc làm | **Thiếu** |
| Người phụ thuộc | Không thiếu |
| Dinh dưỡng | Không thiếu |
| Bảo hiểm y tế | **Thiếu** |
| Trình độ giáo dục của người lớn | Không thiếu |
| Tình trạng đi học của trẻ em | Không thiếu |
| Chất lượng nhà ở | **Thiếu** |
| Diện tích nhà ở bình quân | Không thiếu |
| Nguồn nước sinh hoạt | Không thiếu |
| Nhà tiêu hợp vệ sinh | Không thiếu |
| Sử dụng dịch vụ viễn thông | Không thiếu |
| Phương tiện tiếp cận thông tin | Không thiếu |

1. Bấm **Xem gợi ý phân loại**. Kết quả mong đợi là **Hộ nghèo**, thu nhập `650.000 đ`, ngưỡng `2.000.000 đ/người/tháng` và **thiếu 3/12 chỉ số**. Nếu dùng bộ chuẩn 2027–2030, đánh giá thêm **Dịch vụ số cơ bản** và **Xử lý rác thải** là Không thiếu. Chỉ số **Phương tiện tiếp cận thông tin** được thay bằng chỉ số dịch vụ số, nên số mục của bộ này là 13.
2. Bấm **Gửi xác minh phân loại**. Ghi mã `VC-…`. Kiểm tra hộ chưa có kỳ phân loại mới.
3. Reviewer vào **Xác minh dữ liệu → Hàng đợi xác minh → Nhận xác minh** trên đúng hồ sơ. Mở phiếu để kiểm tra bộ chuẩn, thu nhập và các chỉ số tại thời điểm gửi.
4. Bấm **Ghi kết luận xác minh**, chọn **Xác nhận có căn cứ** và **Hộ nghèo**. Nhập nội dung `Xác nhận thu nhập và ba chỉ số thiếu hụt theo phiếu PKS-DEMO-06`, căn cứ `Phiếu giả lập PKS-DEMO-06 và biên bản BB-DEMO-06`, để trống tệp rồi **Lưu kết luận**.
5. Officer mở lại hồ sơ `VC-…` đã hoàn tất và bấm **Ghi nhận kỳ phân loại**. Kiểm tra hộ, kỳ, bộ chuẩn, phân loại và căn cứ đã được điền. Nhập hiệu lực `01/01/2026–31/12/2026` hoặc khoảng bao phủ ngày hồ sơ đơn lẻ ở mục 15, rồi **Lưu**. Ghi mã `HC-…`.
6. Mở hộ và đối chiếu dòng trong **Lịch sử phân loại**. Từ `HC-…` có thể truy ngược `VC-…`; từ hồ sơ xác minh dùng **Xem kỳ phân loại đã ghi nhận**. Thử lưu một kỳ khác bị chồng ngày cho cùng hộ phải nhận thông báo chặn.

Nếu cần minh họa trường hợp chưa đủ dữ liệu, đổi một chỉ số thành **Chưa xác định** và bấm xem gợi ý trước khi gửi. Nếu cần kiểm tra ranh giới cận nghèo, đánh dấu đủ các mục và chỉ giữ hai chỉ số **Thiếu**. Các lần xem gợi ý không tạo kỳ mới.

---

## 5. Giai đoạn B — Danh mục nhóm và xác minh trước rà soát

### 5.1. Tạo danh mục nhóm đối tượng

Officer vào **Danh mục nhóm đối tượng → Add Target Group**.

| Trường | Dữ liệu |
|---|---|
| Mã nhóm | `DEMO_DISASTER_AFFECTED` |
| Tên nhóm đối tượng | `DEMO Hộ bị ảnh hưởng thiên tai` |
| Áp dụng cho | Hộ gia đình |
| Mô tả | `Nhóm giả lập phục vụ demo quy trình xác minh và hỗ trợ` |
| Đang áp dụng | Chọn |

Danh mục nhóm chỉ định nghĩa tên nhóm; nó không tự chứng minh hộ thuộc nhóm.

### 5.2. Gửi yêu cầu xác minh trực tiếp từ hộ

Với `DEMO-HH-01`, `DEMO-HH-02`, `DEMO-HH-04`, `DEMO-HH-05`:

1. Officer mở hộ.
2. Tại **Nhóm đối tượng chính sách của hộ**, bấm **Gửi xác minh nhóm**.
3. Chọn nhóm `DEMO_DISASTER_AFFECTED`.
4. Nhập `Đối chiếu biên bản khảo sát ảnh hưởng thiên tai DEMO-BB-2026 tại ngày chốt.`
5. Bấm **Gửi vào hàng đợi**.

Mỗi hộ có một `Verification Case` ở trạng thái **Chờ nhận xác minh** và chưa có người nhận. Lưu mã `VC-…` của từng hộ để chọn đúng dòng.

### 5.3. Reviewer ghi kết luận

Đăng nhập **Reviewer**, vào [Hàng đợi xác minh](http://development.localhost:8000/desk/hang-doi-xac-minh), bấm **Nhận xác minh** theo từng mã. Sau khi nhận, hồ sơ ở **Đang xác minh** và có thể mở lại từ **Công việc của tôi → Xem hồ sơ đã nhận**.

#### Hộ 01, 04 và 05 — xác nhận thuộc nhóm

Mở từng hồ sơ và bấm **Ghi kết luận xác minh**:

| Trường | Dữ liệu |
|---|---|
| Kết luận | Xác nhận có căn cứ (`CONFIRMED`) |
| Nhóm được xác minh từ ngày | `2026-01-01` |
| Nhóm được xác minh đến ngày | `2026-12-31` |
| Nội dung kết luận | `Đã đối chiếu biên bản khảo sát DEMO; hộ có ghi nhận ảnh hưởng thiên tai.` |
| Căn cứ xác minh | `Biên bản khảo sát DEMO-BB-2026, dữ liệu giả lập` |
| Tệp minh chứng riêng tư | Có thể để trống; nếu tải thì chọn tệp riêng tư do Reviewer tải lên |

#### Hộ 02 — xác nhận không thuộc nhóm

| Trường | Dữ liệu |
|---|---|
| Kết luận | Xác nhận không thuộc / không đúng (`NOT_CONFIRMED`) |
| Ngày hiệu lực | Để trống |
| Nội dung kết luận | `Không tìm thấy căn cứ xác nhận hộ bị ảnh hưởng thiên tai tại ngày chốt.` |
| Căn cứ xác minh | `Đối chiếu biên bản DEMO-BB-2026 và danh sách khảo sát giả lập` |

Kết quả mong đợi:

- trạng thái hồ sơ thành **Đã hoàn tất**;
- hệ thống ghi người và thời điểm kết luận;
- kết luận không sửa trực tiếp;
- Reviewer không thể kết luận hồ sơ được giao cho người khác.

### 5.4. Kiểm tra bản gán tự động

Trên hồ sơ đã xác nhận của hộ 01, 04 và 05, bấm **Xem bản gán nhóm**. Đối chiếu đúng hộ, nhóm `DEMO_DISASTER_AFFECTED`, hiệu lực theo ngày Reviewer nhập và liên kết `VC-…`. Đăng nhập Officer, mở lại mỗi hộ và xác nhận lịch sử nhóm đã có dòng mới. Hộ 02 chỉ có kết luận âm, hộ 03 sẽ xử lý ở mục 9.

Mở [Phân nhóm đối tượng](http://development.localhost:8000/desk/phan-nhom-doi-tuong), tìm một mã `TGA-…` vừa ghi nhận. Kết quả cần có **Loại đối tượng** là Hộ gia đình, **Đối tượng** là mã hộ và tên chủ hộ, **Nguồn gán** là Đã xác minh và **Trạng thái** là Đang hiệu lực nếu ngày trên site nằm trong khoảng đã xác nhận.

### 5.5. Kiểm tra nhóm Công dân

Officer mở công dân chủ hộ 01 → **Gửi xác minh nhóm**. Chọn **Người khuyết tật** (`DISABILITY`) và nhập `Đề nghị đối chiếu giấy xác nhận giả lập GXN-DEMO-01.` Reviewer nhận theo mã `VC-…`, chọn **Xác nhận có căn cứ**, điền khoảng hiệu lực bao phủ ngày demo, nội dung `Xác nhận công dân thuộc nhóm Người khuyết tật` và căn cứ `Giấy xác nhận giả lập GXN-DEMO-01`. Lưu rồi kiểm tra bản gán xuất hiện ở **Công dân**. Lịch sử nhóm của hộ chỉ có nhóm thiên tai đã xác minh riêng. Thử tìm nhóm thiên tai của hộ trong ô chọn nhóm Công dân để kiểm tra bộ lọc đúng loại.

---

## 6. Giai đoạn C — Tạo chính sách và quy tắc

### 6.1. Tạo chính sách

Officer vào **Chính sách → Add Policy**.

| Trường | Dữ liệu |
|---|---|
| Mã chính sách | `DEMO-POLICY-DISASTER-2026` |
| Tên chính sách | `DEMO Chính sách hỗ trợ hộ ảnh hưởng thiên tai 2026` |
| Nội dung chính sách | `Chính sách giả lập dùng để demo hệ thống, không phải văn bản pháp lý` |
| Loại đối tượng | Hộ gia đình |
| Đang áp dụng | Chọn |

### 6.2. Tạo phiên bản chính sách

Officer vào **Phiên bản chính sách → Add Policy Version**.

| Trường | Dữ liệu |
|---|---|
| Chính sách | `DEMO-POLICY-DISASTER-2026` |
| Số phiên bản | `1` |
| Hiệu lực từ | `2026-01-01` |
| Hiệu lực đến | `2026-12-31` |
| Căn cứ pháp lý | `DEMO-VB-01/2026 - văn bản giả lập` |
| Văn bản chính sách | Có thể để trống |
| Trạng thái | Bản nháp (`DRAFT`) |

Lưu và ghi lại mã `PV-_____`.

### 6.3. Tạo ba quy tắc

Khi phiên bản còn **Bản nháp**, Officer tạo ba `Policy Rule`:

| Trường | Quy tắc 1 | Quy tắc 2 | Quy tắc 3 |
|---|---|---|---|
| Phiên bản chính sách | `PV-_____` | `PV-_____` | `PV-_____` |
| Mã điều kiện | `DEMO-AFFECTED` | `DEMO-AREA` | `DEMO-NO-DUP` |
| Tên điều kiện | Có ghi nhận ảnh hưởng thiên tai | Thuộc địa bàn hỗ trợ | Chưa nhận hỗ trợ trùng |
| Loại điều kiện | Nhóm đối tượng | Địa bàn cư trú | Khoản hỗ trợ trước đó |
| Phép kiểm tra | Bằng (`EQ`) | Thuộc một trong (`IN`) | Không tồn tại (`NOT_EXISTS`) |
| Giá trị yêu cầu | `DEMO_DISASTER_AFFECTED` | `Chơn Tâm 1,Chơn Tâm 2` | Để trống |
| Khi thiếu dữ liệu | Cần xác minh | Cần xác minh | Cần xác minh |
| Thứ tự kiểm tra | `10` | `20` | `30` |
| Bắt buộc | Chọn | Chọn | Chọn |
| Giải thích | `Đối chiếu nhóm đã xác minh` | `Phạm vi DEMO gồm Chơn Tâm 1 và Chơn Tâm 2` | `Không hỗ trợ trùng trong cùng chương trình` |

Ý nghĩa nhanh:

| Mã | Nghĩa nghiệp vụ |
|---|---|
| `EQ` | Giá trị thực tế phải bằng giá trị yêu cầu |
| `IN` | Giá trị thực tế phải thuộc một trong các giá trị ngăn cách bằng dấu phẩy |
| `NOT_EXISTS` | Không được có bản ghi/khoản hỗ trợ trước đó |
| `NEED_VERIFICATION` | Đánh dấu kết quả Cần xác minh. Officer mở kết quả và gửi yêu cầu nếu cần |

### 6.4. Manager kích hoạt phiên bản

Đăng nhập Manager, mở `PV-_____`, đổi trạng thái từ **Bản nháp** sang **Đang hiệu lực** và lưu.

Kết quả mong đợi:

- hệ thống tự ghi người và thời điểm phê duyệt;
- phiên bản cần ít nhất một quy tắc mới được kích hoạt;
- chỉ Manager hoặc Administrator được kích hoạt;
- quy tắc của phiên bản đã kích hoạt không sửa được;
- muốn thay chính sách phải tạo phiên bản mới.

---

## 7. Giai đoạn D — Tạo chương trình hỗ trợ

Officer vào **Chương trình hỗ trợ → Add Support Program**.

| Trường | Dữ liệu |
|---|---|
| Mã chương trình | `DEMO-FULL-HH-2026` |
| Tên chương trình | `DEMO Hỗ trợ hộ ảnh hưởng thiên tai 2026` |
| Mô tả | `Chương trình giả lập để demo toàn bộ luồng nghiệp vụ` |
| Đối tượng nhận hỗ trợ | Hộ gia đình |
| Nhóm hộ tương thích dữ liệu cũ | Ảnh hưởng thiên tai (`disaster`) |
| Phiên bản chính sách | `PV-_____` đã kích hoạt |
| Ngày chốt xét hưởng | Ngày demo, ví dụ `2026-12-03` |
| Ngày bắt đầu | `2026-01-01` |
| Ngày kết thúc | `2026-12-31` |
| Hình thức hỗ trợ | Hỗ trợ tiền |
| Mức hỗ trợ | `2000000` |
| Ngân sách dự kiến | `10000000` |
| Đang triển khai | Chọn |
| Đã lưu trữ | Không chọn |

Kết quả mong đợi: đầu trang thể hiện bước **Cấu hình** và nút **Chạy rà soát hàng loạt**.

---

## 8. Giai đoạn E — Lần rà soát thứ nhất

### 8.1. Chạy rà soát

Officer mở chương trình `DEMO-FULL-HH-2026` và bấm **Chạy rà soát hàng loạt**.

Hệ thống tạo một `Eligibility Run`. Ghi lại mã `ER-_____`.

### 8.2. Kiểm tra màn hình lần rà soát

Màn hình phải có:

- tiến độ năm bước;
- bốn ô: tổng đã rà soát, đủ điều kiện, cần xác minh, không đủ điều kiện;
- bộ lọc ba kết quả;
- ô tìm kiếm;
- lý do tiếng Việt trên từng dòng;
- nút **Xem lý do**;
- ô chọn chỉ xuất hiện trên dòng đủ điều kiện.

Tìm từng mã `DEMO-HH-` và đối chiếu:

| Hộ | Kết quả mong đợi | Lý do chính |
|---|---|---|
| `DEMO-HH-01` | Đủ điều kiện | Có nhóm hợp lệ, thuộc Chơn Tâm 1, chưa hỗ trợ trùng |
| `DEMO-HH-02` | Không đủ điều kiện | Reviewer đã xác minh không thuộc nhóm tại ngày chốt |
| `DEMO-HH-03` | Cần xác minh | Chưa có dữ liệu nhóm và chưa có kết luận âm |
| `DEMO-HH-04` | Không đủ điều kiện | Có nhóm nhưng Chơn Tâm 3 ngoài phạm vi |
| `DEMO-HH-05` | Cần xác minh | Có nhóm nhưng thiếu địa bàn/địa chỉ |

Mở chi tiết từng kết quả. Kiểm tra bảng:

`Điều kiện → Dữ liệu ghi nhận → Yêu cầu → Đánh giá → Giải thích`

Kết quả cũ là ảnh chụp nghiệp vụ tại ngày chốt; không sửa trực tiếp.

---

## 9. Giai đoạn F — Xử lý các dòng cần xác minh

### 9.1. Hộ 03 — xác minh nhóm từ kết quả rà soát

Officer mở kết quả của `DEMO-HH-03`:

1. Bấm **Gửi yêu cầu xác minh**.
2. Nội dung cần xác minh: **Nhóm đối tượng**.
3. Nhóm: `DEMO_DISASTER_AFFECTED`.
4. Vấn đề cần đối chiếu: `Hộ chưa có dữ liệu nhóm tại ngày chốt; đề nghị đối chiếu biên bản khảo sát DEMO.`
5. Gửi.

Reviewer nhận đúng hồ sơ trong **Hàng đợi xác minh**, rồi ghi kết luận.

| Trường | Dữ liệu |
|---|---|
| Kết luận | Xác nhận có căn cứ |
| Từ ngày | `2026-01-01` |
| Đến ngày | `2026-12-31` |
| Nội dung | `Hộ có tên trong biên bản khảo sát ảnh hưởng thiên tai DEMO.` |
| Căn cứ | `Biên bản DEMO-BB-2026, dòng số 03` |

Sau khi Reviewer lưu, mở **Xem bản gán nhóm** hoặc mở lại hộ `DEMO-HH-03` để thấy nhóm đã được hệ thống gán.

### 9.2. Hộ 05 — xác minh địa bàn

Officer mở kết quả của `DEMO-HH-05`:

1. Bấm **Gửi yêu cầu xác minh**.
2. Nội dung cần xác minh: **Địa bàn cư trú**.
3. Không chọn nhóm đối tượng.
4. Vấn đề cần đối chiếu: `Hồ sơ đang thiếu tổ dân phố và địa chỉ tại ngày chốt.`

Reviewer nhận hồ sơ từ hàng đợi rồi ghi kết luận.

| Trường | Dữ liệu |
|---|---|
| Kết luận | Xác nhận có căn cứ |
| Giá trị đã xác minh | `Chơn Tâm 2` |
| Nội dung | `Qua đối chiếu sổ cư trú DEMO, hộ thuộc Chơn Tâm 2.` |
| Căn cứ | `Sổ cư trú DEMO-SCT-02/2026` |

Officer mở `DEMO-HH-05` và cập nhật dữ liệu nguồn:

| Trường | Dữ liệu |
|---|---|
| Tổ dân phố | Chọn `Chơn Tâm 2` trong danh mục |
| Địa chỉ | `05 Đường Demo, phường Hòa Khánh` |

Kết quả mong đợi:

- hồ sơ xác minh hoàn tất vẫn liên kết với kết quả rà soát thứ nhất;
- kết quả rà soát thứ nhất vẫn là **Cần xác minh**;
- dữ liệu nguồn đã sẵn sàng cho một lần rà soát mới.

---

## 10. Giai đoạn G — Rà soát lại

Officer quay lại chương trình và bấm **Chạy rà soát hàng loạt** lần nữa. Ghi lại mã `ER-_____` mới.

Lọc các mã demo:

| Hộ | Kết quả lần 2 mong đợi |
|---|---|
| `DEMO-HH-01` | Đủ điều kiện |
| `DEMO-HH-02` | Không đủ điều kiện |
| `DEMO-HH-03` | Đủ điều kiện |
| `DEMO-HH-04` | Không đủ điều kiện |
| `DEMO-HH-05` | Đủ điều kiện |

Kiểm tra lịch sử:

- lần rà soát 1 vẫn tồn tại;
- lần rà soát 2 có dữ liệu mới;
- một đối tượng có thể có kết quả khác nhau giữa hai lần vì dữ liệu nguồn đã được bổ sung;
- không có thao tác sửa kết quả cũ.

---

## 11. Giai đoạn H — Lập và trình đợt

### 11.1. Tạo đợt trình

Trong lần rà soát thứ hai:

1. Lọc **Đủ điều kiện**.
2. Tích `DEMO-HH-01`, `DEMO-HH-03`, `DEMO-HH-05`.
3. Bấm **Lập đợt trình (3 đã chọn)**.
4. Ghi lại mã `AB-_____`.

Đợt mới phải có:

- trạng thái **Bản nháp**;
- 3 đối tượng;
- 2.000.000 đồng mỗi hộ;
- tổng đề xuất 6.000.000 đồng;
- liên kết về lần rà soát gốc.

### 11.2. Kiểm tra thay đổi có lý do

Để demo kiểm soát thay đổi, sửa dòng `DEMO-HH-05`:

| Trường | Dữ liệu |
|---|---|
| Số tiền đề xuất | `1500000` |
| Lý do thay đổi | `Điều chỉnh mức đề xuất theo biên bản DEMO của đợt trình` |

Lưu. Tổng tiền phải thành `5.500.000 ₫`.

Có thể demo nhánh loại dòng bằng cách chọn **Đã loại khỏi đợt**; hệ thống bắt nhập lý do. Sau khi minh họa, đưa lại **Được chọn**, nhập một lý do mới và lưu.

### 11.3. Trình lãnh đạo

Officer bấm **Trình lãnh đạo**.

Kết quả mong đợi:

- trạng thái **Đã trình lãnh đạo**;
- hệ thống ghi cán bộ và thời điểm trình;
- danh sách bị khóa;
- cùng một kết quả đủ điều kiện không được đưa vào một đợt đang trình/đã duyệt khác.

---

## 12. Giai đoạn I — Lãnh đạo quyết định

Đăng nhập Manager → **Đợt trình duyệt** → mở `AB-_____`.

### Nhánh chính dùng khi demo

1. Kiểm tra chương trình, lần rà soát, danh sách và tổng tiền.
2. Bấm **Phê duyệt đợt**.
3. Nhập ý kiến `Đồng ý phê duyệt danh sách và mức hỗ trợ theo kết quả rà soát, xác minh và biên bản DEMO.`
4. Xác nhận.

Kết quả mong đợi:

- đợt thành **Đã phê duyệt**;
- tự sinh một `Disbursement` trạng thái **Chờ chi** cho mỗi dòng được chọn;
- người trình không được tự phê duyệt nếu có nhiều role.

### Hai nhánh phụ nên giải thích cho giảng viên

| Quyết định | Kết quả |
|---|---|
| Yêu cầu bổ sung | Đợt thành `RETURNED`; Officer đưa về nháp, bổ sung rồi trình lại |
| Từ chối đợt | Đợt thành `REJECTED`; không tạo khoản chi |

Để giữ một vòng demo hoàn chỉnh, chọn **Phê duyệt đợt**.

---

## 13. Giai đoạn J — Xác nhận chi trả

Đăng nhập Finance → **Khoản chi**. Lọc theo `Đợt phê duyệt = AB-_____`.

Mở từng khoản **Chờ chi** và bấm **Xác nhận đã chi**:

| Trường | Dữ liệu mẫu |
|---|---|
| Ghi chú xác nhận chi | `Đã đối chiếu danh sách được duyệt và ghi nhận chi trả trong buổi DEMO.` |
| Tệp biên nhận | Có thể để trống hoặc dùng tệp giả lập |

Xác nhận khoản của hộ 01 và 03 trước, mỗi khoản `2.000.000 đ`. Giữ khoản `1.500.000 đ` của hộ 05 ở **Chờ chi** để đối chiếu báo cáo. Sau đó xác nhận khoản cuối để kết thúc vòng.

Kết quả mong đợi:

- trạng thái khoản chuyển từ **Chờ chi** sang **Đã chi**;
- hệ thống ghi người và thời điểm xác nhận;
- Officer/Manager chỉ đọc khoản chi;
- thao tác là ghi nhận nghiệp vụ, không tự chuyển tiền ngân hàng.

---

## 14. Giai đoạn K — Báo cáo tài chính

Đăng nhập Finance hoặc Manager → **Báo cáo tài chính**.

Kiểm tra:

| Nội dung | Kết quả mong đợi |
|---|---|
| Đã duyệt | Tổng hỗ trợ tiền của các đợt đã được phê duyệt |
| Đã chi | Chỉ cộng khoản Finance đã xác nhận |
| Chờ chi | Khoản đã sinh nhưng chưa xác nhận |
| Theo tháng | Khoản đã chi được nhóm theo tháng xác nhận |
| Theo chương trình | Có dòng `DEMO Hỗ trợ hộ ảnh hưởng thiên tai 2026` |

Bấm **Làm mới** sau mỗi thay đổi và đối chiếu đúng dòng của **chương trình demo**, vì các ô tổng hợp còn cộng các chương trình khác trên site.

| Thời điểm | Đã duyệt | Đã chi | Chờ chi | Số khoản đã chi |
|---|---:|---:|---:|---:|
| Vừa duyệt đợt | 5.500.000 đ | 0 đ | 5.500.000 đ | 0 |
| Đã xác nhận hộ 01 và 03 | 5.500.000 đ | 4.000.000 đ | 1.500.000 đ | 2 |
| Đã xác nhận thêm hộ 05 | 5.500.000 đ | 5.500.000 đ | 0 đ | 3 |

---

## 15. Giai đoạn L — Kiểm tra workflow hồ sơ đơn lẻ cũ

Đây là luồng tương thích dữ liệu cũ, tách khỏi `Eligibility Run → Approval Batch → Disbursement`. Trạng thái `Paid` của luồng cũ không được cộng vào báo cáo tài chính mới.

### 15.1. Tạo chương trình đơn lẻ

Officer tạo chương trình:

| Trường | Dữ liệu |
|---|---|
| Mã chương trình | `DEMO-LEGACY-POOR-2026` |
| Tên chương trình | `DEMO Hồ sơ đơn lẻ hộ nghèo 2026` |
| Đối tượng | Hộ gia đình |
| Nhóm hộ | Hộ nghèo (`poor`) |
| Ngày bắt đầu / kết thúc | `2026-01-01` / `2026-12-31` |
| Ngày chốt | Ngày demo, ví dụ `2026-12-03` |
| Hình thức | Hỗ trợ tiền |
| Mức hỗ trợ | `1000000` |
| Đang triển khai | Chọn |

Để trống **Phiên bản chính sách**. Dùng kỳ **Hộ nghèo** đã ghi ở mục 4.3 và kiểm tra ngày hồ sơ nằm trong hiệu lực của kỳ.

### 15.2. Tạo hồ sơ hỗ trợ

Officer vào **Hồ sơ hỗ trợ đơn lẻ → Add Support Application**:

| Trường | Dữ liệu |
|---|---|
| Mã hồ sơ | Để trống |
| Đối tượng | Hộ gia đình |
| Hộ | `DEMO-HH-06` |
| Chương trình | `DEMO-LEGACY-POOR-2026` |
| Ngày hồ sơ | Ngày demo, ví dụ `2026-12-03` |
| Số tiền đề nghị | `1000000` |
| Lý do đề nghị | `Đề nghị hỗ trợ hộ nghèo theo dữ liệu DEMO` |

Lưu rồi thực hiện workflow:

| Vai trò | Trạng thái trước | Thao tác và dữ liệu | Trạng thái sau |
|---|---|---|---|
| Officer | Nháp | `Submit` | Đã tiếp nhận |
| Reviewer | Đã tiếp nhận | `Start Review` | Đang xác minh |
| Reviewer | Đang xác minh | Nhập kết quả: `Đã đối chiếu kỳ phân loại DEMO-2026`; `Complete Verification` | Chờ lãnh đạo duyệt |
| Manager | Chờ lãnh đạo duyệt | Số tiền `1000000`; ý kiến `Đồng ý theo hồ sơ DEMO`; `Approve` | Đã phê duyệt |
| Finance | Đã phê duyệt | Ghi chú `Đã ghi nhận chi trả hồ sơ đơn lẻ DEMO`; `Mark as Paid` | Đã xác nhận chi |

Reviewer mở **Hồ sơ hỗ trợ đơn lẻ** hoặc tìm hồ sơ từ **Công việc của tôi**. Nếu hồ sơ chưa hiện, Officer mở lại `DEMO-HH-06` và kiểm tra **Người xác minh hồ sơ đơn lẻ**. Luồng này dùng phân công đã lưu trên hộ.

---

## 16. Checklist phân quyền

Đăng xuất và đăng nhập từng tài khoản. Không chỉ đổi role trên cùng một user.

### Officer

- [ ] Thấy Hộ gia đình, Công dân, Chương trình, Rà soát, Kết quả, Hồ sơ xác minh, Đợt trình.
- [ ] Tạo/sửa hộ và công dân.
- [ ] Kiểm tra phân loại và gửi yêu cầu. Sau khi Reviewer xác nhận, ghi được kỳ chính thức với ngày hiệu lực.
- [ ] Gửi xác minh nhóm và xem bản gán tự động trên đúng hộ/công dân.
- [ ] Menu hàng đợi Reviewer và thao tác nhận hồ sơ dành cho tài khoản Người xác minh.
- [ ] Không có nút ghi kết luận Reviewer.
- [ ] Không có nút phê duyệt đợt của Manager.
- [ ] Không có nút xác nhận đã chi của Finance.

### Reviewer

- [ ] Thấy mã hồ sơ chờ nhận trong hàng đợi; sau khi nhận mới mở được chi tiết hồ sơ đó.
- [ ] Xem được phiếu phân loại với dữ liệu gửi ban đầu và hồ sơ gốc liên quan.
- [ ] Không tạo/sửa dữ liệu hộ, công dân hoặc nhóm.
- [ ] Có nút **Ghi kết luận xác minh** trên hồ sơ được giao.
- [ ] Không mở được hồ sơ xác minh được giao cho Reviewer khác bằng URL trực tiếp.
- [ ] Không xem được toàn bộ `Eligibility Run` của chương trình.

### Manager

- [ ] Xem chính sách, phiên bản, kết quả, hồ sơ xác minh và đợt trình.
- [ ] Kích hoạt phiên bản chính sách.
- [ ] Có ba quyết định trên đợt đã trình.
- [ ] Không sửa danh sách của đợt đã trình.
- [ ] Không ghi kết luận thay Reviewer.

### Finance

- [ ] Thấy Khoản chi và Báo cáo tài chính.
- [ ] Có nút **Xác nhận đã chi** trên khoản `PENDING`.
- [ ] Không thấy chức năng tạo hộ/công dân, chính sách, rà soát hoặc phê duyệt.

---

## 17. Kiểm tra các trường hợp bị chặn

| Thao tác thử | Kết quả đúng |
|---|---|
| Tạo công dân trước khi có hộ | Bị yêu cầu chọn hộ |
| Tạo hai chủ hộ trong cùng hộ | Bị chặn |
| Tạo hai kỳ phân loại chồng nhau | Bị chặn |
| Gửi lại cùng nhóm, đối tượng và ngày khi yêu cầu trước còn mở | Bị chặn |
| Hai Reviewer cùng bấm nhận một hồ sơ | Chỉ một người nhận thành công |
| Reviewer chọn ngày hiệu lực nhóm không bao phủ ngày dữ liệu | Bị chặn |
| Reviewer kết luận Chưa đủ căn cứ hoặc Xác nhận không thuộc | Lưu kết luận; số bản gán mới bằng 0 |
| Gửi phiếu phân loại khi thu nhập hộ bằng 0 và chưa xác nhận | Yêu cầu cập nhật hoặc xác nhận thu nhập trên hồ sơ hộ |
| Reviewer kết luận hồ sơ người khác | Bị từ chối quyền |
| Kích hoạt phiên bản không có quy tắc | Bị chặn |
| Officer kích hoạt phiên bản chính sách | Bị từ chối quyền |
| Chọn dòng Cần xác minh để lập đợt | Không có ô chọn / máy chủ từ chối |
| Trình đợt có dòng tiền bằng 0 | Bị chặn |
| Loại dòng nhưng không nhập lý do | Bị chặn |
| Người trình tự phê duyệt | Bị chặn |
| Xác nhận lại khoản đã chi | Bị chặn |
| Xóa lịch sử phân loại, gán nhóm, kết quả hoặc đợt trình | Bị chặn |

---

## 18. Kịch bản thuyết trình ngắn 12–15 phút

| Thời lượng | Nội dung trình bày |
|---|---|
| 1 phút | Đăng nhập Officer, giới thiệu trang công việc và menu theo vai trò |
| 2 phút | Mở hộ 06, hồ sơ xác minh phân loại và kỳ chính thức; mở hộ 01 để xem nhóm tự gán |
| 2 phút | Mở chính sách, phiên bản và ba quy tắc; giải thích `EQ`, `IN`, `NOT_EXISTS` |
| 3 phút | Mở lần rà soát 1, lọc ba kết quả, mở chi tiết lý do |
| 2 phút | Mở hồ sơ xác minh hộ 03/05 và so sánh với lần rà soát 2 |
| 2 phút | Mở đợt trình bằng Manager và phê duyệt |
| 2 phút | Mở khoản chi bằng Finance, xác nhận một khoản và làm mới báo cáo |
| 1 phút | Đăng nhập lại Officer/Reviewer để chứng minh menu và nút khác nhau |

Thông điệp nên nhấn mạnh:

1. Quy tắc xét hưởng được cấu hình và có phiên bản, không viết cứng theo từng hồ sơ.
2. Mỗi lần rà soát lưu ảnh chụp dữ liệu và lý do; kết quả cũ không bị sửa.
3. Reviewer ghi kết luận và căn cứ độc lập; Officer không tự xác minh nhóm.
4. Người trình, người duyệt và người xác nhận chi là các vai trò khác nhau.
5. Báo cáo chỉ coi khoản được Finance xác nhận là đã chi.

---

## 19. Phiếu ghi kết quả cho thành viên nhóm

| STT | Chức năng | Người test | Kết quả | Mã hồ sơ / ảnh minh chứng | Ghi chú lỗi |
|---:|---|---|---|---|---|
| 1 | Tạo hộ và công dân | | ☐ Đạt ☐ Không đạt | | |
| 2 | Kỳ phân loại hộ | | ☐ Đạt ☐ Không đạt | | |
| 3 | Gửi yêu cầu xác minh | | ☐ Đạt ☐ Không đạt | | |
| 4 | Reviewer ghi kết luận | | ☐ Đạt ☐ Không đạt | | |
| 5 | Tự gán nhóm và tra lịch sử theo mã TGA | | ☐ Đạt ☐ Không đạt | | |
| 6 | Tạo/kích hoạt chính sách | | ☐ Đạt ☐ Không đạt | | |
| 7 | Rà soát lần 1 | | ☐ Đạt ☐ Không đạt | | |
| 8 | Xử lý cần xác minh | | ☐ Đạt ☐ Không đạt | | |
| 9 | Rà soát lần 2 | | ☐ Đạt ☐ Không đạt | | |
| 10 | Lập và trình đợt | | ☐ Đạt ☐ Không đạt | | |
| 11 | Lãnh đạo quyết định | | ☐ Đạt ☐ Không đạt | | |
| 12 | Finance xác nhận chi | | ☐ Đạt ☐ Không đạt | | |
| 13 | Báo cáo tài chính | | ☐ Đạt ☐ Không đạt | | |
| 14 | Workflow đơn lẻ cũ | | ☐ Đạt ☐ Không đạt | | |
| 15 | Phân quyền bốn tài khoản | | ☐ Đạt ☐ Không đạt | | |

---

## 20. Xử lý lỗi thường gặp khi demo

| Hiện tượng | Cách xử lý |
|---|---|
| Không thấy giao diện/schema mới | Chạy `bench --site development.localhost migrate`, `clear-cache`, đăng nhập lại và `Ctrl + Shift + R` |
| `docker: command not found` | Bạn đang ở trong container; chạy trực tiếp lệnh `bench ...` |
| `ERR_CONNECTION_REFUSED` | Kiểm tra Docker/Dev Container và tiến trình `bench start` |
| Reviewer không thấy yêu cầu mới trong danh sách hồ sơ đã nhận | Mở **Hàng đợi xác minh**, bấm **Làm mới** và tìm theo mã `VC-…`. Nếu người khác đã nhận, yêu cầu rời hàng đợi |
| Reviewer không thấy hồ sơ đơn lẻ | Kiểm tra **Người xác minh hồ sơ đơn lẻ** trên hộ và trạng thái hồ sơ đã tiếp nhận |
| Không gửi được yêu cầu xác minh nhóm | Kiểm tra nhóm đang áp dụng đúng loại hộ/công dân và xem có yêu cầu trùng đang chờ hay không |
| Chưa có bản gán nhóm | Kiểm tra kết luận là **Xác nhận có căn cứ**, khoảng hiệu lực bao phủ ngày dữ liệu và hồ sơ đã lưu thành công |
| Chưa thấy kỳ phân loại mới | Officer mở hồ sơ xác minh đã hoàn tất, bấm **Ghi nhận kỳ phân loại**, điền ngày hiệu lực và lưu |
| Không kích hoạt được phiên bản | Chưa có quy tắc, chính sách đang tắt, chồng khoảng hiệu lực hoặc tài khoản không phải Manager |
| Kết quả demo nhiều hơn 5 hộ | Đây là đúng: hệ thống rà soát toàn bộ hộ chưa lưu trữ; dùng ô tìm `DEMO-HH-` |
| Không lập được đợt | Chưa chọn dòng đủ điều kiện hoặc kết quả đã nằm trong đợt đang trình/đã duyệt |
| Báo cáo chưa đổi | Bấm **Làm mới**; chỉ khoản `PAID` mới tính là đã chi |

---

## 21. Điều kiện hoàn thành một vòng demo

Một vòng được xem là hoàn tất khi:

- [ ] Có dữ liệu hộ và công dân giả lập đầy đủ.
- [ ] Có hồ sơ xác minh với kết luận và căn cứ.
- [ ] Phiếu phân loại hộ 06 dẫn đến kỳ chính thức có hiệu lực vào ngày hồ sơ đơn lẻ.
- [ ] Bản gán nhóm mới dẫn chiếu kết luận xác minh.
- [ ] Chính sách có phiên bản `ACTIVE` và đủ ba quy tắc.
- [ ] Có hai lần rà soát để chứng minh lịch sử và thay đổi sau xác minh.
- [ ] Lần rà soát thứ hai có ít nhất một dòng đủ điều kiện để lập đợt.
- [ ] Đợt được Manager phê duyệt.
- [ ] Khoản chi được Finance xác nhận.
- [ ] Báo cáo thể hiện đúng đã duyệt, đã chi và chờ chi.
- [ ] Hộ 06 đi hết workflow đơn lẻ đến trạng thái Đã xác nhận chi.
- [ ] Bốn tài khoản chỉ thấy và thực hiện đúng chức năng của mình.

Không đưa database, thư mục `sites`, backup, tài khoản thật, mật khẩu hoặc giấy tờ người dân lên Git.
