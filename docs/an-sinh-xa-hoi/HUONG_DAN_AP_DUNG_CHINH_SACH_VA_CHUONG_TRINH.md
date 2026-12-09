# Từ tạo chính sách đến chi trả hỗ trợ an sinh

Tài liệu hướng dẫn thực hiện trọn một vòng trên ứng dụng An sinh xã hội phường. Có thể chọn một trong hai kịch bản hoặc chạy cả hai trên site thử nghiệm.

| Kịch bản | Điều kiện | Đối tượng sẽ được trình trong bài demo | Mức hỗ trợ mẫu |
| --- | --- | --- | ---: |
| A · Hỗ trợ trẻ em thuộc hộ nghèo | Công dân thuộc nhóm Trẻ em, dưới 16 tuổi và thuộc hộ nghèo tại ngày chốt | Lê Minh An | 300.000 đồng |
| B · Hỗ trợ hộ nghèo hoặc cận nghèo | Hộ có phân loại Hộ nghèo hoặc Hộ cận nghèo tại ngày chốt | Hộ của Trần Thị Lan | 500.000 đồng |

Tên, số tiền và căn cứ trong bài là dữ liệu giả lập để thử chức năng. Các ví dụ dùng ngày chốt **09/12/2026** và định dạng ngày **ngày/tháng/năm**. Khi đổi ngày chốt, kiểm tra lại thời gian chương trình, hiệu lực phiên bản, kỳ phân loại hộ, hiệu lực nhóm và tuổi của công dân.

## 1. Luồng tổng thể và tài khoản thực hiện

**Chính sách → Phiên bản nháp → Quy tắc xét duyệt → Phiên bản có hiệu lực → Chương trình hỗ trợ → Rà soát → Xác minh và rà soát lại nếu cần → Đợt trình duyệt → Khoản chi → Báo cáo tài chính**

| Vai trò trên ứng dụng | Việc thực hiện trong luồng |
| --- | --- |
| Cán bộ an sinh | Chuẩn bị hồ sơ, tạo chính sách, phiên bản nháp, quy tắc và chương trình. Chạy rà soát, gửi xác minh, ghi nhận kỳ phân loại khi có căn cứ và trình danh sách đủ điều kiện. |
| Người xác minh | Nhận hồ sơ trong hàng đợi, đối chiếu thông tin và lưu kết luận kèm căn cứ. Hệ thống tự gán nhóm khi kết luận xác nhận nhóm hợp lệ. |
| Lãnh đạo phường | Chuyển phiên bản chính sách sang **Đang hiệu lực**. Sau đó, xem và quyết định từng đợt trình. |
| Cán bộ tài chính | Đối chiếu khoản đã duyệt, xác nhận khoản đã chi và kiểm tra báo cáo. |

Chính sách xác định phạm vi áp dụng. Phiên bản và quy tắc xác định điều kiện theo thời gian. Chương trình liên kết phiên bản đã có hiệu lực với ngày chốt và mức hỗ trợ cụ thể. Kết quả **Đủ điều kiện** cho phép Cán bộ an sinh chọn đối tượng để trình Lãnh đạo.

## 2. Cán bộ an sinh tạo chính sách, phiên bản và quy tắc

### 2.1. Tạo chính sách

Mở **Thiết lập chính sách → Chính sách** và tạo bản ghi. Nếu muốn xem quan hệ giữa các bản ghi, mở **Chính sách và quy tắc** và mở rộng chính sách cần xem.

| Trường | A · Công dân | B · Hộ gia đình |
| --- | --- | --- |
| Mã chính sách | `DEMO-CS-CN-2026` | `DEMO-CS-HH-2026` |
| Tên chính sách | DEMO Hỗ trợ trẻ em thuộc hộ nghèo | DEMO Hỗ trợ hộ nghèo hoặc cận nghèo |
| Loại đối tượng | Công dân | Hộ gia đình |
| Nội dung chính sách | Hỗ trợ một lần cho người thuộc nhóm Trẻ em, dưới 16 tuổi và thuộc hộ nghèo tại ngày chốt. | Hỗ trợ một lần cho hộ thuộc diện hộ nghèo hoặc hộ cận nghèo tại ngày chốt. |
| Đang áp dụng | Tích | Tích |

Bấm **Lưu**. Nếu mã mẫu đã có trên site, dùng một mã mới cho bài demo và ghi lại mã đã dùng.

### 2.2. Tạo phiên bản ở trạng thái Bản nháp

Mở **Thiết lập chính sách → Phiên bản chính sách** và thêm phiên bản cho mỗi chính sách cần demo.

| Trường | A · Công dân | B · Hộ gia đình |
| --- | --- | --- |
| Chính sách | `DEMO-CS-CN-2026` | `DEMO-CS-HH-2026` |
| Số phiên bản | `1` | `1` |
| Hiệu lực từ | 01/12/2026 | 01/12/2026 |
| Hiệu lực đến | 31/12/2026 | 31/12/2026 |
| Căn cứ pháp lý | `DEMO-CN-01 · Căn cứ giả lập để kiểm thử` | `DEMO-HH-01 · Căn cứ giả lập để kiểm thử` |
| Văn bản chính sách | Có thể để trống khi demo | Có thể để trống khi demo |
| Trạng thái | Bản nháp | Bản nháp |

Bấm **Lưu** và ghi lại mã phiên bản do hệ thống cấp, dạng `PV-…`. Cán bộ an sinh thấy trạng thái **Bản nháp** ở chế độ chỉ đọc khi tạo phiên bản.

### 2.3. Thêm quy tắc xét duyệt

Mở **Thiết lập chính sách → Quy tắc xét duyệt**, tạo một quy tắc cho mỗi phiên bản nháp.

| Trường | A · Công dân | B · Hộ gia đình |
| --- | --- | --- |
| Hỗ trợ cho | Công dân | Hộ gia đình |
| Phiên bản chính sách | Mã `PV-…` của chính sách Công dân | Mã `PV-…` của chính sách Hộ gia đình |
| Tên điều kiện | Dưới 16 tuổi và thuộc hộ nghèo | Hộ nghèo hoặc hộ cận nghèo |
| Mã điều kiện | Để trống để hệ thống tự cấp | Để trống để hệ thống tự cấp |
| Nhóm cư dân / Nhóm hộ gia đình | Để trống. Ở bước tạo chương trình A sẽ chọn nhóm **Trẻ em**. | Để trống |
| Cách so sánh tuổi / Tuổi | **Đến tuổi trở xuống** / **15** | Trường tuổi ẩn với Hộ gia đình |
| Diện hộ được xét | **Hộ nghèo** | **Hộ nghèo hoặc hộ cận nghèo** |
| Tổ dân phố | Để trống để xét mọi tổ | Để trống để xét mọi tổ |
| Khi thiếu dữ liệu | **Cần xác minh** | **Cần xác minh** |
| Thứ tự kiểm tra | `10` | `10` |
| Bắt buộc | Tích | Tích |
| Giải thích | Đối chiếu tuổi và diện hộ tại ngày chốt. | Đối chiếu kỳ phân loại của hộ tại ngày chốt. |

Bấm **Lưu**. Mốc **15 tuổi trở xuống** tương ứng **dưới 16 tuổi** vì hệ thống tính tuổi tròn tại ngày chốt. Với chương trình A, điều kiện nhóm **Trẻ em**, điều kiện tuổi và điều kiện hộ nghèo đều phải đạt.

## 3. Lãnh đạo phường kích hoạt phiên bản chính sách

1. Đăng nhập tài khoản **Lãnh đạo phường**.
2. Mở **Phiên bản chính sách**, tìm đúng mã `PV-…` rồi kiểm tra căn cứ, khoảng hiệu lực và các quy tắc đã lưu.
3. Đổi **Trạng thái** thành **Đang hiệu lực** rồi bấm **Lưu**.
4. Kiểm tra **Người phê duyệt** và **Thời điểm phê duyệt**.

Để kích hoạt, chính sách phải đang áp dụng, phiên bản có ít nhất một quy tắc và khoảng hiệu lực không chồng lấn với phiên bản đang hiệu lực của cùng chính sách. Khi cần đổi điều kiện sau khi kích hoạt, tạo phiên bản mới để giữ lịch sử của phiên bản đã dùng.

## 4. Cán bộ an sinh chuẩn bị hồ sơ nhận hỗ trợ

Có thể dùng hồ sơ thử nghiệm đã có với dữ liệu tương đương. Nếu tạo mới, vào **Hộ gia đình**, lưu hộ trước khi thêm **Công dân** và chọn hộ tương ứng. Điền các trường bắt buộc trên form, dùng tên và minh chứng giả lập trên site thử nghiệm, giữ ô **Đã lưu trữ** bỏ tích với các hồ sơ dùng để rà soát.

### 4.1. Hộ gia đình và kỳ phân loại

| Mã hộ mẫu | Chủ hộ | Ngày sinh / Giới tính | Tổ dân phố / Địa chỉ mẫu | Thu nhập bình quân đầu người/tháng | Kỳ phân loại dùng trong ví dụ |
| --- | --- | --- | --- | ---: | --- |
| `DEMO-CS-HH-01` | Nguyễn Văn Bình | 15/03/1984 · Nam | Chơn Tâm 1 · 01 Đường Demo | 1.500.000 đồng | Hộ nghèo |
| `DEMO-CS-HH-02` | Trần Thị Lan | 20/07/1987 · Nữ | Chơn Tâm 1 · 02 Đường Demo | 1.800.000 đồng | Hộ cận nghèo |
| `DEMO-CS-HH-03` | Phạm Văn Sơn | 10/01/1980 · Nam | Chơn Tâm 1 · 03 Đường Demo | 4.000.000 đồng | Không thuộc hộ nghèo hoặc cận nghèo |
| `DEMO-CS-HH-04` | Võ Thị Mai | 22/05/1989 · Nữ | Chơn Tâm 1 · 04 Đường Demo | 1.700.000 đồng | Chưa ghi nhận kỳ phân loại |

Tại **Lịch sử phân loại hộ**, kiểm tra hộ 01–03 đã có kỳ phân loại còn hiệu lực tại **09/12/2026**. Với hồ sơ mẫu mới và có quyết định giả lập, thêm kỳ phân loại với **Kỳ phân loại** `2026`, **Hiệu lực từ** 01/01/2026, **Hiệu lực đến** 31/12/2026, **Phân loại** theo bảng và **Căn cứ phân loại** tương ứng, ví dụ `DEMO-QD-PL-01 · Quyết định phân loại giả lập cho hộ 01`. Xem lại lịch sử sau khi lưu. Thu nhập trên form là dữ liệu đầu vào của hồ sơ. Rà soát đối chiếu **kỳ phân loại đã ghi nhận**, kể cả khi hồ sơ đã có thu nhập hoặc có nhãn phân loại cũ.

Nếu cần xác minh trước khi ghi kỳ, mở hộ → **Kiểm tra phân loại hộ** → điền thông tin đối chiếu và bấm **Gửi xác minh phân loại**. Sau khi Người xác minh **Xác nhận có căn cứ** và chọn phân loại đã xác minh, Cán bộ an sinh mở hồ sơ đã kết luận → **Ghi nhận kỳ phân loại** → điền ngày hiệu lực theo căn cứ → **Lưu**. Để hộ 04 chưa có kỳ phân loại cho bài minh họa kết quả **Cần xác minh**.

### 4.2. Công dân cho kịch bản A

| Họ và tên mẫu | Ngày sinh | Giới tính | Hộ liên kết | Nhóm Trẻ em ban đầu | Kết quả mong đợi lần đầu |
| --- | --- | --- | --- | --- | --- |
| Lê Minh An | 15/06/2011 | Nam | `DEMO-CS-HH-01` | Chưa có bản gán hiệu lực, chưa có kết luận xác minh | **Cần xác minh** · 15 tuổi, hộ nghèo, cần xác minh nhóm |
| Nguyễn Minh Khôi | 10/10/2010 | Nam | `DEMO-CS-HH-01` | Có thể để trống | **Không đủ điều kiện** · Đã đủ 16 tuổi |
| Trần Ngọc Vy | 20/08/2013 | Nữ | `DEMO-CS-HH-02` | Có thể để trống | **Không đủ điều kiện** · Hộ cận nghèo, trong khi quy tắc yêu cầu hộ nghèo |

Chọn **Quan hệ với chủ hộ** là **Con** cho các công dân mẫu. Có thể để trống **Số định danh / CCCD** và số điện thoại khi nhập dữ liệu giả lập. Ghi lại mã công dân do hệ thống cấp để tìm đúng kết quả. Nhóm **Trẻ em** phải là nhóm đang áp dụng và dùng cho **Công dân** trong danh mục nhóm đối tượng.

## 5. Cán bộ an sinh tạo chương trình và chạy rà soát

Mở **Chương trình và rà soát → Chương trình hỗ trợ**, thêm chương trình và bấm **Lưu**.

| Trường | A · Công dân | B · Hộ gia đình |
| --- | --- | --- |
| Mã chương trình | `DEMO-CT-CN-2026` | `DEMO-CT-HH-2026` |
| Tên chương trình | DEMO Hỗ trợ trẻ em thuộc hộ nghèo tháng 12/2026 | DEMO Hỗ trợ hộ nghèo, cận nghèo tháng 12/2026 |
| Đối tượng nhận hỗ trợ | Công dân | Hộ gia đình |
| Nhóm đối tượng chính sách | Trẻ em | Trường này ẩn |
| Nhóm hộ (tương thích dữ liệu cũ) | Trường này ẩn | Để trống để áp dụng diện hộ đã chọn trong quy tắc |
| Phiên bản chính sách | Mã `PV-…` của chính sách Công dân | Mã `PV-…` của chính sách Hộ gia đình |
| Ngày bắt đầu / Ngày kết thúc | 01/12/2026 · 31/12/2026 | 01/12/2026 · 31/12/2026 |
| Ngày chốt xét hưởng | 09/12/2026 | 09/12/2026 |
| Hình thức hỗ trợ | Hỗ trợ tiền | Hỗ trợ tiền |
| Mức hỗ trợ | `300000` | `500000` |
| Ngân sách dự kiến | Có thể để trống khi demo | Có thể để trống khi demo |
| Đang triển khai / Đã lưu trữ | Tích / Bỏ tích | Tích / Bỏ tích |

1. Mở chương trình đã lưu. Bấm **Chạy rà soát hàng loạt**. Nếu có cảnh báo, mở **Xem hồ sơ cần xác minh** để đọc rồi bấm **Tiếp tục rà soát** khi muốn lấy kết quả hiện tại.
2. Ghi lại mã `ER-…`. Ứng dụng rà soát toàn bộ hồ sơ chưa lưu trữ thuộc loại đối tượng của chương trình trên site. Tìm bằng mã công dân hoặc mã hộ mẫu khi danh sách có thêm dữ liệu khác.
3. Để mở lại, vào **Kết quả rà soát**, bấm vào lần rà soát để xổ danh sách, rồi bấm **Mở lần rà soát** khi cần thao tác. Cũng có thể mở **Lần rà soát** theo mã `ER-…` hoặc bấm **Xem kết quả** từ chương trình để mở lần gần nhất.
4. Trong lần rà soát, lọc theo trạng thái rồi chọn **Xem căn cứ** ở từng dòng để đối chiếu yêu cầu, dữ liệu được dùng và lý do kết quả.

| Trạng thái | Khi nào xuất hiện | Việc tiếp theo |
| --- | --- | --- |
| Đủ điều kiện | Đạt tất cả điều kiện bắt buộc | Chọn khi lập đợt trình |
| Cần xác minh | Chưa thấy điều kiện bắt buộc nào không đạt nhưng có dữ liệu cần làm rõ, ví dụ thiếu kỳ phân loại hoặc thiếu nhóm còn hiệu lực và chưa có kết luận phù hợp | Gửi yêu cầu xác minh, ghi nhận dữ liệu và chạy lại |
| Không đủ điều kiện | Có ít nhất một điều kiện bắt buộc không đạt, chẳng hạn đã đủ 16 tuổi, hộ khác diện yêu cầu hoặc đã có kết luận xác minh không thuộc nhóm bắt buộc tại ngày chốt | Xem căn cứ để giải thích kết quả |

Với kịch bản B, hộ 01 và hộ 02 **Đủ điều kiện**, hộ 03 **Không đủ điều kiện**, hộ 04 **Cần xác minh**. Bài demo chọn **hộ 02** để trình và chi trả. Với kịch bản A, tiếp tục xác minh cho **Lê Minh An** ở bước 6.

## 6. Xác minh nhóm Trẻ em và rà soát lại kịch bản A

1. **Cán bộ an sinh** mở lần rà soát đầu → lọc **Cần xác minh** → tìm Lê Minh An → **Xem căn cứ** → **Gửi yêu cầu xác minh**. Chọn **Nội dung cần xác minh** là **Nhóm đối tượng**, **Nhóm đối tượng** là **Trẻ em**, ghi `Đối chiếu giấy khai sinh giả lập và xác minh nhóm Trẻ em tại ngày chốt 09/12/2026.` rồi bấm **Gửi vào hàng đợi**. Ghi mã `VC-…`.
2. **Người xác minh** mở **Xác minh dữ liệu → Hàng đợi xác minh**, tìm đúng hồ sơ `VC-…` và bấm **Nhận xác minh**, đối chiếu hồ sơ gốc rồi bấm **Ghi kết luận xác minh**.
3. Chọn **Xác nhận có căn cứ**. Điền khoảng hiệu lực nhóm **01/12/2026–31/12/2026** theo căn cứ mẫu. Nhập **Nội dung kết luận** `Đã đối chiếu, xác nhận công dân thuộc nhóm Trẻ em tại ngày chốt.` và **Căn cứ xác minh** `DEMO-GKS-AN-01 · Giấy khai sinh giả lập`. Bấm **Lưu kết luận**.
4. **Cán bộ an sinh** mở hồ sơ Lê Minh An → **Nhóm đối tượng chính sách** và kiểm tra hệ thống đã tự gán **Trẻ em**, đúng khoảng ngày. Nếu Người xác minh chọn **Chưa đủ căn cứ**, cần bổ sung căn cứ để có thể xác nhận nhóm.
5. Mở lại cùng chương trình → **Chạy rà soát hàng loạt**. Ghi mã `ER-…` mới và kiểm tra Lê Minh An chuyển sang **Đủ điều kiện** ở lần mới. Lần trước vẫn lưu kết quả **Cần xác minh** để đối chiếu.

Ngày lưu kết luận và ngày chốt có thể khác nhau. Muốn dùng kết luận cho ngày chốt cũ, minh chứng phải xác nhận nhóm và khoảng hiệu lực phải bao phủ ngày đó. Nếu chứng cứ chỉ có hiệu lực sau ngày chốt thì vẫn dùng đúng khoảng ngày theo chứng cứ.

Nếu cần xử lý **thiếu phân loại hộ**, từ kết quả chọn **Nội dung cần xác minh → Phân loại hộ**, hoàn tất phiếu kiểm tra, gửi xác minh, rồi ghi nhận kỳ phân loại theo bước 4.1. Với công dân, kỳ cần ghi nhận thuộc hộ đang liên kết trong hồ sơ công dân. Sau khi kỳ đã lưu và bao phủ ngày chốt, chạy lại cùng chương trình để lấy kết quả mới.

## 7. Cán bộ an sinh lập đợt và trình Lãnh đạo

1. Mở đúng lần rà soát cần dùng. Với A, dùng lần mới có Lê Minh An **Đủ điều kiện**. Với B, dùng lần có hộ 02 **Đủ điều kiện**.
2. Xem căn cứ và chọn ô của đối tượng mẫu. Bấm **Lập đợt trình** và ghi mã `AB-…` do hệ thống cấp.
3. Kiểm tra danh sách ở đợt **Bản nháp**. Đối chiếu đối tượng, chương trình, lần rà soát và số tiền đề xuất theo bảng mẫu. Nếu sửa danh sách hoặc số tiền, ghi lý do khi form yêu cầu và lưu.
4. Bấm **Trình lãnh đạo**. Kiểm tra trạng thái **Đã trình lãnh đạo**.

Một đối tượng đã có trong đợt đã trình hoặc đã phê duyệt của cùng chương trình sẽ hiện mã đợt liên quan và bị chặn trình lại qua lần rà soát khác. Khi có thêm người hoặc hộ đủ điều kiện ở lần mới, lập đợt bổ sung cho các đối tượng chưa có đợt đang chặn. Các đợt trước vẫn giữ dữ liệu đã trình.

## 8. Lãnh đạo phường duyệt và Cán bộ tài chính xác nhận chi

### 8.1. Lãnh đạo phê duyệt đợt

1. Mở **Trình và phê duyệt → Đợt trình duyệt** với tài khoản **Lãnh đạo phường**. Tìm đúng `AB-…` đang **Đã trình lãnh đạo**.
2. Đối chiếu danh sách, căn cứ rà soát và kinh phí. Bấm **Phê duyệt đợt**. Nhập **Ý kiến quyết định**, ví dụ `Đã đối chiếu danh sách demo, đồng ý chi hỗ trợ theo mức đã trình.`, rồi bấm **Xác nhận**.
3. Kiểm tra đợt sang **Đã phê duyệt**. Hệ thống tạo một **Khoản chi** trạng thái **Chờ chi** cho mỗi dòng được duyệt.

Nếu chọn **Yêu cầu bổ sung**, Cán bộ an sinh mở đợt → **Đưa về bản nháp** → bổ sung → lưu và trình lại khi hoàn tất. **Yêu cầu bổ sung** và **Từ chối đợt** đều chưa phát sinh khoản chi.

### 8.2. Cán bộ tài chính xác nhận đã chi

1. Đăng nhập **Cán bộ tài chính** → mở **Khoản chi**, tìm khoản theo đợt `AB-…`. Đối chiếu người hoặc hộ nhận, hình thức, số tiền và chứng từ.
2. Sau khi chi thực tế, bấm **Xác nhận đã chi** → nhập **Ghi chú xác nhận chi**, ví dụ `Đã chi khoản hỗ trợ demo theo biên nhận DEMO-BN-01.` → đính kèm **Tệp biên nhận** nếu có → **Xác nhận**. Khi chạy bài demo, đây là thao tác xác nhận cho khoản chi giả lập trên site thử nghiệm.
3. Kiểm tra khoản chi chuyển sang **Đã chi**, rồi mở **Báo cáo tài chính** để đối chiếu số liệu **Đã chi** và **Chờ chi** theo chương trình. Việc giao tiền hoặc hiện vật diễn ra ngoài ứng dụng. Hệ thống ghi nhận xác nhận chi trả và phục vụ đối chiếu.

## 9. Tiêu chí kết thúc bài demo

- [ ] Chính sách đang áp dụng và phiên bản được Lãnh đạo chuyển sang **Đang hiệu lực**.
- [ ] Chương trình liên kết đúng phiên bản, loại đối tượng và ngày chốt.
- [ ] Kết quả rà soát hiển thị căn cứ của từng điều kiện. Với A, mở được cả lần cũ **Cần xác minh** và lần mới **Đủ điều kiện**, đồng thời thấy nhóm **Trẻ em** được hệ thống tự gán.
- [ ] Đợt trình chứa đúng đối tượng mẫu và có trạng thái **Đã phê duyệt**.
- [ ] Khoản chi có trạng thái **Đã chi** và truy ngược được về đợt, lần rà soát, chương trình và phiên bản chính sách.
- [ ] Báo cáo tài chính phản ánh số tiền đã xác nhận của chương trình. Nếu có dữ liệu khác, đối chiếu theo khoản và theo chương trình.

| Mã cần ghi khi trình bày | A · Công dân | B · Hộ gia đình |
| --- | --- | --- |
| Phiên bản chính sách | `PV-…` | `PV-…` |
| Lần rà soát ban đầu | `ER-…` | `ER-…` |
| Hồ sơ xác minh nhóm | `VC-…` | Bỏ qua trong kịch bản chính |
| Lần rà soát sau xác minh | `ER-…` | Dùng lần ban đầu |
| Đợt trình duyệt | `AB-…` | `AB-…` |
| Khoản chi | `DIS-…` | `DIS-…` |

Để xem bài test bao quát các phân hệ và các nhánh ngoại lệ, mở [Hướng dẫn demo và test toàn bộ](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md).
