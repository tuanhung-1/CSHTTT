# An sinh xã hội phường

## 1. Hệ thống làm gì?

Ứng dụng hỗ trợ phường đi từ **quản lý hồ sơ dân cư** đến **xét điều kiện, xác minh, phê duyệt và theo dõi chi trả**. Cán bộ có thể tra lại đối tượng được xét theo chính sách nào, căn cứ nào đang có hiệu lực, ai đã quyết định và khoản hỗ trợ đã được xác nhận chi hay còn đang chờ.

Tài liệu mô tả app `social_welfare` trên nhánh `thang` sau bốn đợt nâng cấp. App có DocType nghiệp vụ, bảng con và bốn Desk Page gồm Công việc của tôi, Hàng đợi xác minh, Phân nhóm đối tượng và Báo cáo tài chính. Quyền lấy từ mã nguồn và cấu hình đi cùng app. Dữ liệu, tài khoản và tùy chọn đăng nhập thuộc site của từng máy.

| Luồng | Dùng khi nào | Đầu ra |
|---|---|---|
| **Rà soát và hỗ trợ hàng loạt** | Phường triển khai một chương trình cho nhiều hộ hoặc nhiều công dân | Lần rà soát có căn cứ → đợt trình có quyết định → khoản chi → báo cáo tài chính |
| **Hồ sơ hỗ trợ đơn lẻ** | Cần xử lý một hồ sơ cụ thể theo workflow đã có | Hồ sơ đi qua Người xác minh, Lãnh đạo và Tài chính, kết thúc ở trạng thái `Paid` nếu đã xác nhận chi |
| **Xác minh và cập nhật dữ liệu** | Cần kiểm tra nhóm chính sách, phân loại hộ, địa bàn hoặc dữ liệu khác | Hồ sơ xác minh giữ kết luận và căn cứ. Xác nhận nhóm sinh bản gán tự động. Kết luận phân loại dùng để ghi kỳ chính thức |

**Đủ điều kiện** là kết quả của lần rà soát. **Đã phê duyệt** là quyết định của lãnh đạo cho cả đợt. **Đã xác nhận chi** là trạng thái của từng khoản sau khi tài chính ghi nhận việc chi đã thực hiện.

```mermaid
flowchart LR
    A["Officer tiếp nhận hộ và công dân"] --> B["Chuẩn bị phân loại và nhóm đối tượng"]
    P["Officer soạn chính sách và quy tắc"] --> Q["Manager kích hoạt phiên bản"]
    Q --> C["Officer cấu hình chương trình"]
    B --> D["Officer chạy rà soát"]
    C --> D
    D --> E{"Kết quả từng đối tượng"}
    E -->|"Cần xác minh"| F["Reviewer nhận hồ sơ và ghi kết luận"]
    F --> G["Hệ thống gán nhóm hoặc Officer cập nhật nguồn theo nội dung"]
    G --> D
    E -->|"Đủ điều kiện"| H["Officer lập và trình đợt"]
    E -->|"Không đủ điều kiện"| I["Xem căn cứ và giữ lịch sử"]
    H --> J{"Manager quyết định"}
    J -->|"Yêu cầu bổ sung"| H
    J -->|"Từ chối"| K["Kết thúc đợt"]
    J -->|"Phê duyệt"| L["Hệ thống sinh khoản chờ chi"]
    L --> M["Finance xác nhận từng khoản"]
    M --> N["Báo cáo tài chính"]
```

## 2. Danh mục chức năng

| Chức năng | Màn hình hoặc DocType | Mục đích và thao tác |
|---|---|---|
| Đăng nhập và quản lý phiên | `/login`, `/login#forgot`, `/update-password` | Vào hệ thống bằng tài khoản được cấp, khôi phục mật khẩu, đặt lại mật khẩu và đăng xuất. Liên kết đăng nhập email xuất hiện khi site bật tính năng, gửi thư dùng cấu hình email của site. |
| Điều hướng và công việc theo vai trò | **Công việc của tôi** ở `/desk/an-sinh-xa-hoi`, sidebar Social Welfare | Hiện số liệu công việc, hồ sơ cần xử lý và thao tác nhanh theo quyền. Bấm thẻ để mở danh sách đã lọc, bấm một dòng để mở hồ sơ, dùng **Làm mới** để tải lại số liệu. |
| Quản lý hộ | **Hộ gia đình** · `Household` | Tạo mã hộ, lưu chủ hộ, nơi cư trú, thu nhập bình quân bắt buộc, trạng thái lưu trữ và người xác minh cho luồng đơn lẻ. Xem thành viên, kỳ phân loại và lịch sử nhóm. |
| Danh mục tổ dân phố | `Residential Group` | Chọn tổ có mã và tên chuẩn. Bộ danh mục Hòa Khánh phục vụ nhập liệu và lọc hộ. |
| Quản lý công dân | **Công dân** · `Citizen` | Lưu họ tên, định danh, ngày sinh, giới tính, điện thoại, hộ và quan hệ với chủ hộ. Liên kết chủ hộ, cập nhật số thành viên, kiểm tra trùng và lưu trữ. |
| Lịch sử phân loại hộ | `Household Classification` | Xem gợi ý theo thu nhập và chỉ số thiếu hụt, gửi xác minh rồi ghi kỳ chính thức kèm bộ chuẩn, hiệu lực và căn cứ. Tra dữ liệu cũ và hủy hiệu lực có lý do. |
| Danh mục nhóm đối tượng | `Target Group` | Quản lý mã, tên, mô tả, loại hộ/công dân và cờ đang áp dụng của các nhóm dùng trong chính sách và chương trình. |
| Gán nhóm đối tượng | **Phân nhóm đối tượng** · `Target Group Assignment` | Ghi nhận một hộ hoặc công dân thuộc nhóm nào, trong thời gian nào, dựa trên hồ sơ xác minh nào. Xem lịch sử và hủy hiệu lực nếu cần. |
| Thiết lập chính sách | `Policy` | Quản lý chính sách theo tên, mã, nội dung, trạng thái áp dụng và loại đối tượng hộ, công dân hoặc cả hai. |
| Quản lý phiên bản | `Policy Version` | Ghi phiên bản, thời gian áp dụng, căn cứ pháp lý và tệp văn bản. Lãnh đạo kích hoạt hoặc kết thúc hiệu lực. |
| Cấu hình điều kiện | **Quy tắc xét duyệt** · `Policy Rule` | Đặt điều kiện, phép kiểm tra, giá trị yêu cầu, cách xử lý khi thiếu dữ liệu, thứ tự, mức bắt buộc và lời giải thích. |
| Lập chương trình | `Support Program` | Xác định đối tượng, thời gian triển khai, ngày chốt, phiên bản chính sách, hỗ trợ tiền hoặc hiện vật, mức hỗ trợ và ngân sách dự kiến. Theo dõi lần rà soát và đợt liên quan. |
| Rà soát hàng loạt | `Eligibility Run` | Chạy bộ điều kiện trên nhóm đối tượng của chương trình, lưu mỗi lần chạy, thống kê kết quả và cho lọc, tìm, chọn hồ sơ đủ điều kiện. |
| Xem kết quả và căn cứ | `Eligibility Result`, bảng con `Eligibility Rule Detail` | Xem kết quả từng đối tượng, lý do, giá trị ghi nhận lúc xét, giá trị yêu cầu, kết quả từng điều kiện và xác minh liên quan. |
| Xác minh dữ liệu | `Verification Case`, `/desk/hang-doi-xac-minh` | Officer gửi yêu cầu vào hàng đợi. Reviewer nhận hồ sơ, đối chiếu và lưu kết luận, căn cứ và minh chứng. |
| Lập, trình và quyết định đợt | `Approval Batch`, bảng con `Approval Batch Item` | Chọn kết quả đủ điều kiện, chỉnh đề xuất ở bản nháp, trình lãnh đạo, duyệt, trả bổ sung hoặc từ chối theo cả đợt. |
| Ghi nhận chi trả | `Disbursement` | Tự tạo khoản chờ chi khi đợt được duyệt. Tài chính đối chiếu, ghi chú, có thể đính kèm biên nhận rồi xác nhận đã chi từng khoản. |
| Theo dõi kinh phí | **Báo cáo tài chính** · `/desk/bao-cao-tai-chinh` | Xem tổng tiền đã duyệt, đã chi, chờ chi, số khoản, bảng theo chương trình và biểu đồ chi thực tế theo tháng. |
| Xử lý từng hồ sơ | `Support Application` | Tạo đề nghị cho một hộ hoặc một công dân, chuyển xác minh, trình duyệt và xác nhận chi theo workflow đơn lẻ. |
| Vận hành và cấu hình hệ thống | **User**, **Role**, DocType, cấu hình site, backup và migrate | Cấp tài khoản, cài vai trò, đồng bộ định nghĩa nghiệp vụ, quản lý bản sao dữ liệu và tra cứu kỹ thuật trong Frappe. |

Danh sách và form dùng bộ lọc, sắp xếp, cấu hình cột, phân trang, trường liên kết, tệp đính kèm và lịch sử thay đổi của Frappe ở những màn và vai trò được cấp quyền. App tùy biến bố cục, nhãn tiếng Việt, sidebar và các nút theo từng bước nghiệp vụ. Khi đăng xuất từ form còn thay đổi chưa lưu, hệ thống hỏi người dùng trước khi rời phiên.

## 3. Dữ liệu đầu vào và việc chuẩn bị

### 3.1. Tiếp nhận hộ và công dân

1. **Officer tạo hộ trước.** Nhập họ tên chủ hộ và thu nhập bình quân đầu người/tháng. Chọn tổ dân phố từ danh mục và điền địa chỉ nếu có. Mã hộ có thể để hệ thống sinh dạng `HH-<năm>-<số>`. Hộ có thể lưu khi chưa có công dân. Nếu thu nhập bằng 0, chọn xác nhận hộ không có thu nhập.
2. **Lưu hộ → Thêm công dân vào hộ.** Chọn hộ đã lưu, nhập họ tên và bổ sung số định danh, ngày sinh, giới tính, điện thoại, quan hệ với chủ hộ. Mã công dân có thể để hệ thống sinh dạng `CT-<số>`. Các quan hệ trong form gồm chủ hộ, vợ/chồng, con, cha/mẹ và khác.
3. **Liên kết chủ hộ.** Nếu người vừa tạo có quan hệ `Head` và hộ chưa có liên kết chủ hộ, hệ thống gắn công dân đó vào hộ và đồng bộ tên chủ hộ. Form hộ chỉ cho chọn công dân thuộc đúng hộ. Một hộ có tối đa một công dân mang quan hệ chủ hộ. Hệ thống đếm thành viên theo liên kết hộ và cập nhật số lượng khi công dân chuyển hộ.
4. **Đối chiếu dữ liệu.** Căn cước có 12 chữ số khi nhập. App chuẩn hóa số điện thoại, chặn ngày sinh tương lai và định danh trùng, cảnh báo trùng họ tên kèm ngày sinh hoặc trùng điện thoại. Công dân đang được liên kết làm chủ hộ cần xử lý liên kết đó trước khi chuyển hộ hoặc đổi quan hệ.
5. **Phân công và lưu trữ.** Trường **Người xác minh hồ sơ đơn lẻ** trên hộ đã lưu phục vụ riêng `Support Application`. Reviewer tự nhận yêu cầu xác minh nhóm, phân loại hoặc dữ liệu từ hàng đợi. Công dân đang có yêu cầu chưa hoàn tất bị chặn chuyển hộ. Cờ **Đã lưu trữ** đưa bản ghi ra khỏi phạm vi rà soát.

### 3.2. Ghi phân loại hộ theo kỳ

1. Officer mở hộ đã lưu, bấm **Kiểm tra phân loại hộ**, chọn bộ chuẩn và kỳ, nhập các chỉ số thiếu hụt rồi bấm **Xem gợi ý phân loại**. Gửi phiếu sau khi đối chiếu thu nhập và dữ liệu.
2. Reviewer nhận hồ sơ và ghi kết luận. Với kết luận **Xác nhận có căn cứ**, Officer mở lại hồ sơ và bấm **Ghi nhận kỳ phân loại**, kiểm tra căn cứ rồi nhập ngày bắt đầu và ngày kết thúc. Mục **Lịch sử phân loại hộ** cũng cho ghi kỳ từ quyết định phân loại đã có.
3. Hệ thống kiểm tra thứ tự ngày và chặn khoảng hiệu lực chồng lấn với kỳ còn hợp lệ của cùng hộ. Kỳ hiệu lực được xét theo ngày, tính cả ngày đầu và ngày cuối. Form hộ hiển thị phân loại hiện tại theo ngày hôm nay và các kỳ đã lưu. Chương trình dùng phân loại tại ngày chốt. Hồ sơ đơn lẻ dùng ngày hồ sơ.
4. Khi cần sửa dữ liệu lịch sử, Manager mở bản ghi, chọn **Hủy hiệu lực**, nhập lý do và lưu. Hệ thống giữ bản cũ cùng người, thời điểm và lý do hủy. Officer tạo kỳ mới nếu cần. Dữ liệu phân loại chuyển đổi từ trường cũ chưa có khoảng hiệu lực được đánh dấu để rà soát và không được dùng làm căn cứ còn hiệu lực.

### 3.3. Quản lý danh mục và gán nhóm có căn cứ

- **Danh mục nhóm** lưu tên, mã và loại hộ hoặc công dân. Ví dụ nhóm công dân gồm Người có công (`MERITORIOUS_PERSON`) và Người khuyết tật (`DISABILITY`); nhóm hộ gồm Hộ bị ảnh hưởng bởi thiên tai (`HOUSEHOLD_DISASTER`). Officer tạo và sửa danh mục. Manager có quyền sửa danh mục đã có.
- **Bản gán nhóm** xác định hộ hoặc công dân cụ thể, hiệu lực và căn cứ. Tuổi, giới tính hoặc việc đang sống chung hộ không tự tạo bản gán nhóm.
- Officer mở hồ sơ dân cư, chọn **Gửi xác minh nhóm**, chọn nhóm đúng loại và nhập nội dung đối chiếu. Reviewer nhận hồ sơ từ hàng đợi, ghi kết luận và khoảng hiệu lực. Khi xác nhận có căn cứ, hệ thống tự gán nhóm và liên kết bản gán với hồ sơ xác minh.
- Hệ thống kiểm tra đúng một đối tượng, đúng nhóm, đúng hồ sơ xác minh loại nhóm đã hoàn tất và xác nhận. Khoảng gán phải nằm trong khoảng đã xác minh. Cùng nhóm, cùng đối tượng và trùng khoảng hiệu lực đang hoạt động sẽ bị chặn. Người dùng có thể theo dõi nhiều nhóm khác nhau nếu từng nhóm có căn cứ phù hợp.
- Bản đã lưu được giữ làm lịch sử. Manager có thể **Hủy hiệu lực** từ `ACTIVE` sang `VOID` kèm lý do. Lần rà soát chỉ lấy bản gán `ACTIVE` phủ ngày chốt. Khi ngừng dùng nhóm trong danh mục, cần kiểm tra riêng các bản gán đã có bởi rà soát dựa vào trạng thái và hiệu lực của từng bản gán.

## 4. Chính sách và chương trình hỗ trợ

### 4.1. Soạn và duyệt chính sách

| Bước | Ai làm | Kết quả cần có |
|---|---|---|
| Tạo **Chính sách** | Officer | Mã, tên, loại đối tượng `Household`, `Citizen` hoặc `Both`, nội dung và cờ đang áp dụng |
| Tạo **Phiên bản chính sách** | Officer | Số phiên bản duy nhất trong chính sách, ngày bắt đầu, ngày kết thúc nếu có, căn cứ pháp lý, tệp văn bản nếu có, trạng thái `DRAFT` |
| Thêm **Quy tắc xét duyệt** | Officer | Mỗi quy tắc có mã riêng trong phiên bản, tên, điều kiện, phép kiểm tra, cách xử lý thiếu dữ liệu, thứ tự, cờ bắt buộc và lời giải thích nếu có |
| Kích hoạt phiên bản | Manager | Kiểm tra ít nhất một quy tắc, chính sách đang áp dụng, khoảng hiệu lực hợp lệ và không chồng với phiên bản `ACTIVE` khác của cùng chính sách. Lưu `ACTIVE` để hệ thống ghi người và thời điểm phê duyệt |
| Kết thúc phiên bản | Manager | Chuyển `ACTIVE` sang `EXPIRED`. Khi cần sửa nội dung đã kích hoạt hoặc dùng lại chính sách đã hết hiệu lực, Officer tạo phiên bản mới |

Quy tắc được tạo và chỉnh khi phiên bản ở `DRAFT`. Phiên bản đã kích hoạt được khóa các nội dung chính như căn cứ, văn bản và khoảng hiệu lực. Kích hoạt phiên bản là duyệt bộ điều kiện, còn quyết định cho đối tượng hưởng hỗ trợ được thực hiện ở đợt trình hoặc hồ sơ đơn lẻ.

### 4.2. Các loại điều kiện và phép kiểm tra

| Loại điều kiện | Dữ liệu hệ thống đối chiếu |
|---|---|
| `CLASSIFICATION` · Phân loại | Kỳ phân loại có hiệu lực của hộ ở ngày chốt. Với công dân, lấy phân loại của hộ đang liên kết. |
| `TARGET_GROUP` · Nhóm đối tượng | Các bản gán nhóm còn hiệu lực của đúng đối tượng ở ngày chốt. Nhóm của hộ và nhóm của công dân là hai tập bản ghi riêng. |
| `RESIDENCY` · Địa bàn | Tổ dân phố của hộ. Khi tổ chưa có dữ liệu, dùng địa chỉ. Công dân dùng dữ liệu địa bàn từ hộ đã liên kết. |
| `DUPLICATE` · Trùng hỗ trợ | Có hay chưa có khoản chi `PENDING` hoặc `PAID` của cùng đối tượng và cùng chương trình. Có thể dùng `NOT_EXISTS` để yêu cầu chưa có khoản như vậy. |

| Phép kiểm tra | Ý nghĩa trong hệ thống |
|---|---|
| `EQ` | Bằng giá trị yêu cầu. Ví dụ phân loại bằng `Poor Household`. Với dữ liệu nhiều giá trị, kiểm tra có chứa đúng giá trị yêu cầu. |
| `IN` | Có ít nhất một giá trị trùng với danh sách yêu cầu. Nhập các giá trị cách nhau bằng dấu phẩy. |
| `EXISTS` | Có dữ liệu. Dữ liệu thiếu được xử lý theo thiết lập của quy tắc. |
| `NOT_EXISTS` | Không có dữ liệu hoặc bản ghi cần kiểm tra. Dữ liệu trống cho kết quả đạt. |

Cả `EQ` và `IN` cần giá trị yêu cầu. Quy tắc thiếu dữ liệu chọn `NEED_VERIFICATION` để trả về `UNKNOWN`, hoặc `FAIL` để coi là không đạt. Mỗi điều kiện cho kết quả `PASS`, `FAIL` hoặc `UNKNOWN`. Quy tắc chạy theo thứ tự **Ưu tiên** tăng dần và hệ thống lưu cả chi tiết của quy tắc tham khảo. Chỉ quy tắc bắt buộc và điều kiện đối tượng của chương trình quyết định kết quả cuối. Nội dung **Giải thích** là lời diễn giải cho người đọc. Hệ thống vẫn lưu trạng thái và giá trị dữ liệu riêng.

### 4.3. Tạo chương trình

1. Officer tạo **Chương trình hỗ trợ**, nhập mã, tên, mô tả, ngày bắt đầu và kết thúc. Chọn hình thức `CASH` (tiền) hoặc `IN_KIND` (hiện vật), mức hỗ trợ và ngân sách dự kiến nếu có. Các giá trị tiền và ngân sách phải từ 0 trở lên. Ngân sách dự kiến là thông tin lập kế hoạch của chương trình.
2. Chọn **Hộ gia đình** hoặc **Công dân**. Chương trình công dân cần nhóm chính sách đang áp dụng. Chương trình hộ có thể dùng lựa chọn phân loại nghèo/cận nghèo hoặc nhóm tương thích dữ liệu cũ như thiên tai, chính sách và khác. Với thiên tai, việc đặt tên hoặc chọn nhãn chưa tạo dữ kiện đủ điều kiện. Cần cấu hình quy tắc và ghi nhận dữ liệu có căn cứ để hệ thống xét.
3. Chọn phiên bản chính sách có loại đối tượng phù hợp và nhập ngày chốt. Nếu để trống ngày chốt, lần chạy dùng ngày của hệ thống. Ngày chốt phải nằm trong cả thời gian triển khai và hiệu lực của phiên bản. Phiên bản dùng để rà soát phải `ACTIVE`, có người và thời điểm phê duyệt, và có quy tắc.
4. Bật **Đang triển khai**, giữ chương trình ngoài trạng thái lưu trữ và lưu. Form hiển thị tiến độ, lần rà soát gần nhất và liên kết tới đợt trình nếu có. Khi đã phát sinh lần rà soát, các trường đối tượng, nhóm, phiên bản, ngày chốt, thời gian triển khai, hình thức và mức hỗ trợ bị khóa. Cần tạo chương trình mới nếu muốn đổi các nội dung này.

## 5. Luồng chính từ rà soát đến chi trả

### 5.1. Chạy và đọc kết quả rà soát

1. Officer vào **Chương trình hỗ trợ → Chạy rà soát hàng loạt**. Mỗi lần bấm thành công tạo một **Lần rà soát** riêng. Bản ghi đi qua `QUEUED → RUNNING → COMPLETED` trong lần xử lý và lưu người chạy, thời điểm và bản sao quy tắc.
2. Chương trình hộ xét các bản ghi **Household chưa lưu trữ**. Chương trình công dân xét các bản ghi **Citizen chưa lưu trữ**. Ví dụ có 15 công dân chưa lưu trữ và chương trình chọn loại Công dân, cả 15 được đối chiếu. Nhóm đã gán dùng để phân kết quả trong quá trình xét. Cờ lưu trữ của công dân được kiểm tra trên bản ghi công dân.
3. Hệ thống kiểm tra điều kiện chương trình trước khi tổng hợp các quy tắc. Chương trình hộ nghèo/cận nghèo đối chiếu phân loại tại ngày chốt. Chương trình công dân đối chiếu nhóm được chọn với bản gán còn hiệu lực. Trường hợp công dân chưa có nhóm bắt buộc của chương trình có thể ra **Không đủ điều kiện** ngay do điều kiện đối tượng.
4. Mở **Lần rà soát** để xem tổng số và bốn bộ lọc **Tất cả**, **Đủ điều kiện**, **Cần xác minh**, **Không đủ điều kiện**. Có thể tìm theo mã hoặc lý do, rồi bấm **Xem căn cứ**. Mỗi đối tượng có một kết quả trong lần đó. Kết quả gồm ảnh chụp dữ liệu lúc xét, thời điểm, lý do tóm tắt và bảng chi tiết điều kiện. Giá trị và kết luận của lần cũ được giữ khi rà soát lại.

| Kết quả | Cách hệ thống quyết định | Việc cần làm tiếp |
|---|---|---|
| **Đủ điều kiện** · `ELIGIBLE` | Các điều kiện bắt buộc đều đạt | Officer đối chiếu căn cứ và chọn vào đợt nếu phù hợp |
| **Cần xác minh** · `NEED_VERIFICATION` | Có điều kiện bắt buộc `UNKNOWN` và không có điều kiện bắt buộc `FAIL` | Xác định dữ liệu thiếu, gửi yêu cầu, cập nhật từ kết luận và chạy lần mới |
| **Không đủ điều kiện** · `NOT_ELIGIBLE` | Có ít nhất một điều kiện bắt buộc `FAIL`, kể cả khi điều kiện khác còn thiếu dữ liệu | Xem căn cứ. Nếu dữ liệu nguồn có sai sót, xử lý theo nghiệp vụ rồi rà soát lại |

### 5.2. Gửi yêu cầu, ghi kết luận và rà soát lại

1. **Officer gửi yêu cầu** từ hồ sơ hộ/công dân, phiếu kiểm tra phân loại hoặc kết quả **Cần xác minh**. Yêu cầu nhóm gửi trực tiếp dùng ngày gửi. Yêu cầu từ kết quả dùng ngày chốt của lần rà soát gốc. Phiếu phân loại mở từ hộ có trường ngày dữ liệu.
2. Ghi nội dung cần đối chiếu và chọn nhóm đang áp dụng nếu yêu cầu xác minh nhóm. Phiếu phân loại lưu thêm bộ chuẩn, kỳ, thu nhập và các chỉ số. Hồ sơ vào hàng đợi ở trạng thái `AWAITING_REVIEW`; hệ thống chặn yêu cầu đang mở bị trùng.
3. **Reviewer nhận hồ sơ** từ **Hàng đợi xác minh** và hồ sơ chuyển sang `IN_REVIEW`. Sau khi đối chiếu, chọn **Ghi kết luận xác minh** rồi nhập nội dung và căn cứ. Ba kết luận là **Xác nhận có căn cứ** (`CONFIRMED`), **Xác nhận không thuộc/không đúng** (`NOT_CONFIRMED`) và **Chưa đủ căn cứ** (`INSUFFICIENT`). Có thể đính kèm tệp riêng tư do mình tải.
4. Khi xác nhận nhóm, nhập khoảng hiệu lực bao phủ ngày dữ liệu. Khi xác nhận địa bàn hoặc phân loại, nhập giá trị đã đối chiếu. Hồ sơ chuyển `COMPLETED` khi lưu thành công. Luồng nghiệp vụ thông thường yêu cầu Reviewer đã nhận mới được kết luận và tách người kết luận khỏi người gửi.
5. **Áp dụng kết luận.** Hệ thống tự gán nhóm khi kết luận xác nhận thuộc nhóm, hoặc dẫn tới bản gán hiện có nếu đã bao phủ toàn bộ khoảng xác minh. Officer cập nhật địa bàn trong hồ sơ hộ hoặc mở **Ghi nhận kỳ phân loại** để ghi kỳ chính thức. Kết luận khác chỉ bổ sung lịch sử xác minh.
6. **Chạy rà soát mới** để tính kết quả từ dữ liệu đã hoàn thiện. Đối với quy tắc nhóm `EQ` hoặc `IN`, nếu chưa có nhóm và tất cả nhóm được yêu cầu đã có kết luận mới nhất là **Không thuộc** ở đúng ngày chốt, lần mới ghi `FAIL` cho quy tắc đó. Kết quả cũ vẫn dùng để truy vết.

### 5.3. Lập và trình đợt

1. Tại lần **Hoàn tất**, Officer tích các dòng **Đủ điều kiện** rồi bấm **Lập đợt trình**. Đợt `DRAFT` lưu chương trình và lần rà soát gốc. Mức đề xuất tiền ban đầu lấy từ chương trình. Với hiện vật, điền tên và số lượng của từng dòng được chọn trước khi trình.
2. Đối chiếu danh sách và kinh phí. Có thể điều chỉnh số tiền hoặc đổi trạng thái dòng giữa `SELECTED` và `REMOVED`. Để bỏ một dòng đã lưu, chọn `REMOVED` và ghi lý do. Khi đổi số tiền hoặc khôi phục dòng đã lưu, ghi lý do mới. Hệ thống lưu người và thời điểm thay đổi cho các thao tác này. Các dòng vẫn giữ liên kết đúng đối tượng và kết quả gốc.
3. Lưu, bấm **Trình lãnh đạo**. Cần có ít nhất một dòng được chọn. Tiền đề xuất của dòng chọn phải lớn hơn 0 với hỗ trợ tiền. Hiện vật phải có tên và số lượng dương. Hệ thống chặn trùng kết quả trong cùng đợt hoặc đưa lại kết quả đã được chọn trong đợt đang trình/đã duyệt của cùng lần rà soát. Sau khi trình, trạng thái là `SUBMITTED`; danh sách và số tiền đề xuất được khóa để lãnh đạo xét.

### 5.4. Quyết định cả đợt

Manager vào **Công việc của tôi → Đợt trình chờ quyết định**, đối chiếu đối tượng, kinh phí, kết quả gốc và thông tin xác minh. Mỗi quyết định cần ý kiến và lưu người, thời điểm quyết định. Tài khoản nghiệp vụ mang nhiều vai trò vẫn bị chặn quyết định đợt do chính tài khoản đó trình.

| Nút | Trạng thái | Hệ quả |
|---|---|---|
| **Phê duyệt đợt** | `APPROVED` | Sinh một khoản `PENDING` cho mỗi dòng `SELECTED`, với số tiền hoặc thông tin hiện vật đã đề xuất |
| **Yêu cầu bổ sung** | `RETURNED` | Officer đọc ý kiến → **Đưa về bản nháp** → chỉnh, lưu và trình lại |
| **Từ chối đợt** | `REJECTED` | Lưu quyết định và giữ lịch sử. Quy trình đợt hiện tại chỉ mở lại đợt đã trả bổ sung |

### 5.5. Xác nhận chi và xem báo cáo

1. **Finance** vào **Khoản chi** hoặc dùng lối tắt **Xem khoản chờ chi**. Mở từng khoản `PENDING`, đối chiếu với đợt đã duyệt, người nhận, số tiền hoặc hiện vật và chứng từ.
2. Sau khi thực hiện chi bên ngoài hệ thống, bấm **Xác nhận đã chi**, nhập ghi chú bắt buộc và đính kèm biên nhận nếu có. Khoản chuyển `PAID`. Hệ thống lưu người, thời điểm và ghi chú xác nhận. Khoản đã xác nhận được giữ làm lịch sử. Xác nhận một khoản chỉ đổi trạng thái khoản đó.
3. **Finance và Manager** vào **Báo cáo tài chính** và chọn **Làm mới** để lấy số liệu. Báo cáo lấy các khoản gắn với đợt `APPROVED` và nhóm theo chương trình. Biểu đồ tháng lấy chi tiền đã xác nhận theo tháng của ngày chi. Hiện vật được tính trong số khoản và giữ thông tin số lượng ngay trên khoản chi, không quy đổi vào tổng tiền.

| Chỉ số | Cách đọc |
|---|---|
| **Đã duyệt** | Tổng số tiền của khoản hỗ trợ tiền phát sinh từ các đợt đã duyệt |
| **Đã chi** | Phần tiền có khoản `PAID` |
| **Chờ chi** | Phần tiền có khoản `PENDING` |
| **Số khoản** | Đếm theo bản ghi khoản chi và trạng thái, gồm hỗ trợ tiền lẫn hiện vật |

App ghi nhận thực hiện chi, người xác nhận và căn cứ kèm theo. Việc chuyển tiền, xuất kho, lập chứng từ kế toán và đối soát ngân hàng thực hiện theo quy trình của đơn vị. Báo cáo này không cộng hồ sơ đơn lẻ `Paid` nếu chưa có bản ghi `Disbursement` thuộc luồng báo cáo.

## 6. Luồng hồ sơ hỗ trợ đơn lẻ

Mục đích của `Support Application` là xử lý từng đề nghị theo workflow Frappe. Officer lập hồ sơ từ hộ/công dân và chương trình đã có. Loại người nhận phải khớp chương trình. Hồ sơ cá nhân phải chọn công dân thuộc đúng hộ. Mỗi đối tượng chỉ có một hồ sơ cho cùng chương trình. Hệ thống kiểm tra số tiền không âm và phân loại hoặc nhóm phù hợp tại **ngày hồ sơ** theo cấu hình đối tượng của chương trình.

| Trạng thái hiện tại | Vai trò | Thao tác | Sang trạng thái |
|---|---|---|---|
| `Draft` · Nháp | Officer | Tạo hồ sơ, nhập ngày, đối tượng, chương trình, số tiền đề nghị và lý do. Lưu rồi chọn **Submit** | `Submitted` |
| `Submitted` · Đã gửi | Reviewer được giao hộ | **Start Review** để tiếp nhận xác minh | `Reviewing` |
| `Reviewing` · Đang xác minh | Reviewer được giao hộ | Lưu **Kết quả xác minh**, chọn **Complete Verification** | `Pending Approval` |
| `Pending Approval` · Chờ duyệt | Manager | Lưu ý kiến và số tiền phê duyệt phù hợp, chọn **Approve** | `Approved` |
| `Pending Approval` · Chờ duyệt | Manager | Lưu ý kiến rồi chọn **Return for Supplement** | `Returned` |
| `Pending Approval` · Chờ duyệt | Manager | Lưu ý kiến rồi chọn **Reject** | `Rejected` |
| `Returned` hoặc `Rejected` | Officer | Xem ý kiến, dùng **Reset to Draft**, hoàn thiện và gửi lại nếu có căn cứ | `Draft` |
| `Approved` · Đã duyệt | Finance | Lưu **Ghi chú xác nhận chi trả** rồi chọn **Mark as Paid** | `Paid` |

Frappe áp quyền chỉnh theo trạng thái. Officer điền thông tin đề nghị, Reviewer ghi nội dung xác minh, Manager ghi ý kiến và số tiền duyệt, Finance ghi chú chi. Người đã trình hồ sơ không được tự ra quyết định. Hệ thống ghi người trình, người và thời điểm quyết định, người và thời điểm xác nhận chi. Kết quả xác minh ở đây nằm trong chính hồ sơ đơn lẻ. Luồng hàng loạt dùng DocType **Hồ sơ xác minh** và tạo **Khoản chi** sau khi duyệt đợt.

## 7. Luồng làm việc theo từng vai trò

### 7.1. Cán bộ an sinh · Social Welfare Officer

- **Bắt đầu ngày làm việc:** vào **Công việc của tôi** để xem số hộ, công dân, chương trình, đợt nháp/trả bổ sung và yêu cầu đang chờ xác minh. Dùng lối tắt tiếp nhận hộ, thêm công dân hoặc mở lần rà soát.
- **Chuẩn bị dữ liệu:** tạo/sửa hồ sơ dân cư, soạn danh mục nhóm, gửi xác minh, ghi nhận kỳ phân loại hoặc cập nhật địa bàn theo kết luận. Chọn người xác minh trên hộ cho luồng đơn lẻ.
- **Chuẩn bị chương trình:** tạo chính sách, phiên bản nháp và quy tắc, sau đó phối hợp Manager kích hoạt phiên bản. Tạo chương trình, rà soát, đọc căn cứ và theo dõi nhánh cần xác minh.
- **Bàn giao lãnh đạo:** lập đợt từ dòng đủ điều kiện, hoàn thiện và trình. Nếu được yêu cầu bổ sung, đưa đợt về bản nháp rồi sửa và gửi lại. Trong luồng đơn lẻ, tạo hồ sơ và gửi sang Reviewer.

### 7.2. Người xác minh · Social Welfare Reviewer

- **Bắt đầu:** mở **Công việc của tôi → Mở hàng đợi xác minh** để nhận yêu cầu mới, hoặc **Xem hồ sơ đã nhận** để tiếp tục.
- **Hồ sơ xác minh:** đối chiếu hồ sơ gốc, kỳ phân loại, lịch sử nhóm và kết quả rà soát liên quan. Ghi kết luận, nội dung, căn cứ, khoảng hiệu lực hoặc giá trị và minh chứng nếu cần. Khi xác nhận nhóm, hệ thống gán nhóm trong cùng thao tác lưu.
- **Luồng đơn lẻ:** mở hồ sơ thuộc hộ được phân công, tiếp nhận, ghi **Kết quả xác minh** và chuyển **Chờ duyệt**.

### 7.3. Lãnh đạo phường · Social Welfare Manager

- **Bắt đầu:** xem đợt chờ duyệt, phiên bản chính sách nháp, tình hình hồ sơ xác minh và hồ sơ đơn lẻ chờ quyết định.
- **Quản lý căn cứ:** mở phiên bản và quy tắc, đối chiếu văn bản, chuyển phiên bản sang `ACTIVE` hoặc `EXPIRED`. Có thể cập nhật chính sách và danh mục nhóm đã có. Khi bản phân loại hoặc gán nhóm sai căn cứ, mở hồ sơ tương ứng để **Hủy hiệu lực** có lý do.
- **Ra quyết định:** xem kết quả gốc, danh sách và kinh phí, quyết định cả đợt bằng **Phê duyệt đợt**, **Yêu cầu bổ sung** hoặc **Từ chối đợt**. Với hồ sơ đơn lẻ, lưu ý kiến và quyết định trên hồ sơ.
- **Theo dõi:** mở **Báo cáo tài chính** để xem kinh phí duyệt, tiến độ chi và thống kê theo chương trình hoặc thời gian.

### 7.4. Cán bộ tài chính · Social Welfare Finance

- **Bắt đầu:** mở **Công việc của tôi → Khoản chờ xác nhận chi** hoặc **Hồ sơ đơn lẻ chờ chi**.
- **Luồng đợt:** đối chiếu từng khoản phát sinh từ đợt đã duyệt. Khi đã thực hiện chi, lưu ghi chú, biên nhận nếu có và xác nhận khoản.
- **Luồng đơn lẻ:** mở hồ sơ đã duyệt, lưu ghi chú và chuyển `Paid`. Kiểm tra đúng loại hồ sơ trước khi đối chiếu số liệu báo cáo.
- **Theo dõi:** xem tổng đã duyệt, đã chi, chờ chi, số khoản và biểu đồ tháng. Quyết định duyệt thuộc Manager.

### 7.5. Quản trị hệ thống · Administrator

- **Chuẩn bị site:** dùng Frappe Bench và Docker để vận hành Frappe/ERPNext và MariaDB, kiểm tra app đã cài, sao lưu site và nạp phiên bản mã nguồn.
- **Cấp tài khoản nội bộ:** mở **User** của Frappe, tạo/bật tài khoản **System User** và gán vai trò phù hợp. Reviewer nhận hồ sơ xác minh từ hàng đợi. Officer thiết lập phân công trên hộ nếu sử dụng luồng đơn lẻ.
- **Bảo trì cấu hình:** chạy migrate để đồng bộ DocType, bố cục, bốn vai trò, ma trận quyền và fixture workflow. Kiểm tra quyền từng vai bằng tài khoản riêng. Dashboard Administrator có thể xem các nhóm công việc của cả bốn vai trò. Các API nghiệp vụ có ngoại lệ cho tài khoản Administrator ở những kiểm tra vai trò được định nghĩa trong mã nguồn. Quy tắc dữ liệu, hiệu lực và trạng thái vẫn áp dụng theo từng thao tác.

`Administrator` là tài khoản quản trị của Frappe. Bốn vai trò Social Welfare là vai trò nghiệp vụ do app định nghĩa. Quyền **System Manager** của Frappe phục vụ quản trị nền tảng. Điều kiện mở app An sinh kiểm tra tài khoản Administrator hoặc ít nhất một vai trò nghiệp vụ An sinh được cấp.

## 8. Ma trận quyền theo DocType

| DocType | Officer | Reviewer | Manager | Finance |
|---|---|---|---|---|
| `Household` | Tạo, sửa, xem | Xem theo hồ sơ đã nhận hoặc phân công hộ | Xem | Xem |
| `Citizen` | Tạo, sửa, xem | Xem theo hồ sơ đã nhận hoặc phân công hộ | Xem | — |
| `Household Classification` | Xem, ghi nhận kỳ mới | Xem theo hồ sơ đã nhận hoặc phân công hộ | Xem, hủy hiệu lực có lý do | — |
| `Residential Group` | Đọc danh mục | Đọc danh mục | Quản lý danh mục | Đọc danh mục |
| `Target Group` | Tạo, sửa, xem | Đọc danh mục | Xem, sửa | Đọc danh mục |
| `Target Group Assignment` | Xem bản gán tự động | Xem theo hồ sơ đã nhận hoặc phân công hộ | Xem, hủy hiệu lực có lý do | — |
| `Policy` | Tạo, sửa, xem | Đọc | Xem, sửa | Đọc |
| `Policy Version` | Tạo và soạn bản nháp, xem | Đọc | Xem, kích hoạt/kết thúc hiệu lực | Đọc |
| `Policy Rule` | Tạo và sửa quy tắc của phiên bản nháp, xem | Đọc | Xem | Đọc |
| `Support Program` | Tạo, sửa trong giới hạn trạng thái, xem và chạy rà soát | Đọc | Xem | Đọc |
| `Eligibility Run` | Xem, tạo qua nút rà soát của chương trình | — | Xem | Đọc |
| `Eligibility Result` | Xem, gửi yêu cầu từ dòng cần xác minh | Xem kết quả gốc của hồ sơ đã nhận hoặc theo phân công hộ | Xem | Đọc |
| `Verification Case` | Xem, gửi yêu cầu qua thao tác nghiệp vụ | Xem hàng đợi chung, nhận hồ sơ và kết luận hồ sơ mình đã nhận | Xem | — |
| `Approval Batch` | Lập, sửa nháp, trình và mở lại khi được trả | Đọc theo DocType | Xem, quyết định khi đã trình | Xem |
| `Disbursement` | Xem | Đọc theo DocType | Xem | Xem, xác nhận khoản đang chờ |
| `Support Application` | Tạo, sửa và gửi đúng trạng thái | Xem theo hộ được giao, xác minh theo trạng thái | Xem và quyết định theo trạng thái | Xem và xác nhận theo trạng thái |
| **Công việc của tôi** | Theo công việc Officer | Hàng đợi chung, hồ sơ đã nhận và hồ sơ đơn lẻ được phân công | Theo việc chờ quyết định | Theo việc chờ chi |
| **Báo cáo tài chính** | — | — | Xem | Xem |

Bảng mô tả thao tác hữu hiệu. Ví dụ quyền ghi kết luận được thực thi bằng nút nghiệp vụ qua máy chủ trên `Verification Case` dù form gốc chỉ đọc. Tương tự, việc duyệt đợt, hủy hiệu lực và xác nhận khoản chi có điều kiện riêng ngoài quyền đọc DocType.

Sidebar chỉ hiện các lối tắt thường dùng của vai trò. Quyền đọc dữ liệu từ liên kết được kiểm tra riêng. Một số ví dụ là Finance có thể đọc **Hộ gia đình** và Reviewer có thể mở **Kết quả rà soát** thuộc hộ được giao từ hồ sơ liên quan. Reviewer có quyền đọc cơ bản với đợt trình và khoản chi theo ma trận DocType. Hai màn đó không nằm trong sidebar Reviewer. Tài khoản có nhiều vai trò nhận các lối tắt tương ứng và vẫn chịu các kiểm tra tách người trình với người quyết định, tách người yêu cầu với người kết luận trong luồng nghiệp vụ.

## 9. Tra cứu, lưu lịch sử và vận hành

| Nội dung | Cách hệ thống xử lý |
|---|---|
| Truy vết căn cứ | Từ khoản chi mở đợt và kết quả gốc. Từ kết quả mở lần rà soát, đọc bản sao dữ liệu và quy tắc, rồi mở yêu cầu xác minh liên quan. Từ hộ xem lịch sử phân loại, từ hộ hoặc công dân xem lịch sử gán nhóm. |
| Bảo toàn hồ sơ | Hộ, công dân và chương trình dùng cờ lưu trữ. Bản phân loại và gán nhóm sai hiệu lực được hủy có lý do. Lần rà soát, kết quả, hồ sơ xác minh, đợt và khoản chi được giữ lịch sử qua kiểm tra phía máy chủ. |
| Các trạng thái dự phòng | Schema có `FAILED` cho lần rà soát/chương trình và `FAILED`, `CANCELLED` cho khoản chi. Luồng dùng trên giao diện hiện tại có nút chạy rà soát và xác nhận `PENDING → PAID`. Chưa có thao tác nghiệp vụ riêng để hủy hoặc đánh dấu lỗi khoản chi. |
| Dữ liệu cũ | Migration giữ lịch sử phân loại cũ chưa rõ kỳ. Chương trình và hồ sơ cũ thiếu loại đối tượng được gán mặc định là hộ, chương trình thiếu hình thức hỗ trợ được mặc định là tiền. Luồng đơn lẻ vẫn sử dụng được. |
| Code-first | JSON DocType, fixture vai trò/workflow, quy tắc máy chủ và giao diện đi theo Git. Khi pull phiên bản mới, migrate site để nạp lại cấu hình. Tài khoản, mật khẩu, dữ liệu công dân, kết quả và tệp tải lên nằm ở site của từng máy. |
| Phạm vi ứng dụng | Dùng **Frappe/ERPNext + MariaDB**. App tự phát triển nghiệp vụ an sinh. Đăng nhập, phiên, User/Role, danh sách/form, ORM, tệp, Desk Page và workflow đơn lẻ dùng nền tảng Frappe. Nhánh hiện tại tập trung vào tác nghiệp nội bộ và báo cáo an sinh. Cổng công dân, chatbot/RAG, chuyển tiền tự động và hạch toán ERPNext không thuộc chức năng app đang triển khai. |

### Bàn giao giữa các vai trò

| Nếu đang ở bước | Cần chuyển gì cho người tiếp theo |
|---|---|
| Officer → Reviewer | Đúng hộ/công dân, câu hỏi, ngày dữ liệu và thông tin cần đối chiếu trong hàng đợi |
| Reviewer → Officer | Kết luận đã lưu, căn cứ, giá trị hoặc khoảng hiệu lực đã xác minh. Officer dùng chúng để cập nhật dữ liệu nguồn |
| Officer → Manager | Phiên bản nháp và bộ quy tắc cần kích hoạt, hoặc đợt đã trình có danh sách được chọn, căn cứ và đề xuất đúng loại hỗ trợ |
| Manager → Officer | Ý kiến rõ việc cần bổ sung hoặc lý do từ chối. Với đợt trả bổ sung, Officer có thể mở lại bản nháp |
| Manager → Finance | Quyết định đã phê duyệt và các khoản chờ chi được sinh ra, hoặc hồ sơ đơn lẻ đã duyệt |
| Finance → Manager | Số liệu đã chi, còn chờ, và thông tin xác nhận để đối chiếu theo chương trình |

### Tài liệu và mã nguồn đối chiếu

- [Hướng dẫn demo và kiểm thử toàn bộ](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md)
- [Hướng dẫn code-first](CODE_FIRST.md)
- [Định nghĩa DocType và bảng con](../../development/frappe-bench/apps/social_welfare/social_welfare/social_welfare/doctype)
- [Ma trận truy cập theo vai trò](../../development/frappe-bench/apps/social_welfare/social_welfare/permissions.py), [API tổng quan và lịch sử](../../development/frappe-bench/apps/social_welfare/social_welfare/api.py)
- [Rà soát và quy tắc](../../development/frappe-bench/apps/social_welfare/social_welfare/eligibility.py), [Xác minh](../../development/frappe-bench/apps/social_welfare/social_welfare/verification.py), [Đợt trình, khoản chi và báo cáo](../../development/frappe-bench/apps/social_welfare/social_welfare/bulk.py)
- [Workflow hồ sơ đơn lẻ](../../development/frappe-bench/apps/social_welfare/social_welfare/fixtures/zz_support_application_workflow.json)
