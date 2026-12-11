# Bộ câu hỏi trọng tâm cho chatbot ERP

## I. Câu hỏi tra cứu dữ liệu ERP

Tầng xử lý: **Là câu hỏi dữ liệu ERP? → Tra dữ liệu**.

Bộ câu hỏi dùng để định hướng chức năng và kiểm thử khả năng hiểu câu hỏi về thông tin
đang lưu, trạng thái xử lý, số lượng và kết quả nghiệp vụ. Danh sách này không xác nhận
mọi cách diễn đạt đều đã được kiểm chứng hoạt động.

Thay phần `<…>` bằng mã hoặc tên thực tế. Kết quả phải giới hạn trong quyền truy cập của
người đang đăng nhập; ngày hiệu lực và bộ lọc phải được áp dụng đúng yêu cầu.

### 1. Hộ gia đình

- Hộ `<mã hộ>` có bao nhiêu thành viên?
- Ai là chủ hộ `<mã hộ>`?
- Hộ này thuộc tổ dân phố nào?
- Liệt kê các hộ có thu nhập dưới 1 triệu đồng.
- Có bao nhiêu hộ ở tổ dân phố số 3?

DocType: `Household`, `Residential Group`.

### 2. Công dân

- Công dân `<mã công dân>` thuộc hộ nào?
- Liệt kê thành viên của hộ `<mã hộ>`.
- Có bao nhiêu công dân trong hệ thống?
- Liệt kê công dân nữ từ 60 tuổi.

DocType: `Citizen`, `Household`.

### 3. Phân loại hộ

- Hộ `<mã hộ>` hiện thuộc diện nào?
- Có bao nhiêu hộ nghèo và cận nghèo?
- Liệt kê các hộ nghèo còn hiệu lực.
- Lịch sử phân loại của hộ này thế nào?
- Ngày 01/12/2026, hộ này được phân loại gì?

DocType: `Household Classification`, `Household`.

Phân loại hiện tại phải dựa trên bản ghi còn hiệu lực; không dùng nhãn cũ chưa rõ kỳ
hoặc bản ghi đã hủy để kết luận.

### 4. Nhóm đối tượng

- Công dân `<mã công dân>` thuộc nhóm đối tượng nào?
- Hộ `<mã hộ>` đang được gán nhóm nào?
- Nhóm đối tượng đó có hiệu lực đến ngày nào?
- Có những nhóm đối tượng nào trong hệ thống?

DocType: `Target Group`, `Target Group Assignment`, `Citizen`, `Household`.

### 5. Chương trình hỗ trợ

- Có những chương trình nào đang mở?
- Chương trình `<mã chương trình>` hỗ trợ cá nhân hay hộ gia đình?
- Mức hỗ trợ được cấu hình là bao nhiêu?
- Chương trình bắt đầu và kết thúc khi nào?

DocType: `Support Program`.

### 6. Hồ sơ hỗ trợ

- Hồ sơ `<mã hồ sơ>` đang ở bước nào?
- Hộ `<mã hộ>` đã có những hồ sơ hỗ trợ nào?
- Có bao nhiêu hồ sơ đang chờ phê duyệt?
- Liệt kê hồ sơ bị trả lại.
- Số tiền đề nghị và số tiền được duyệt của hồ sơ này là bao nhiêu?

DocType: `Support Application`, `Support Program`, `Household`, `Citizen`.

### 7. Rà soát điều kiện

- Đợt `<mã đợt rà soát>` đã hoàn tất chưa?
- Đợt này có bao nhiêu đối tượng đủ điều kiện?
- Liệt kê kết quả cần xác minh của đợt này.
- Vì sao kết quả `<mã kết quả>` không đủ điều kiện?
- Điều kiện nào chưa có đủ dữ kiện để đánh giá?

DocType: `Eligibility Run`, `Eligibility Result`.

Chi tiết điều kiện lấy từ `Eligibility Rule Detail` thông qua kết quả rà soát đã được
kiểm tra quyền đọc.

### 8. Xác minh

- Có những hồ sơ xác minh nào được giao cho tôi?
- Hồ sơ `<mã xác minh>` đang giao cho ai?
- Hồ sơ này đã có kết luận chưa?
- Kết luận và căn cứ được ghi nhận là gì?
- Lịch sử xử lý của hộ `<mã hộ>` thế nào?

DocType: `Verification Case`, `Verification History`.

### 9. Phê duyệt

- Đợt `<mã đợt phê duyệt>` đang ở trạng thái nào?
- Đợt này có bao nhiêu đối tượng được đề xuất?
- Liệt kê danh sách đối tượng trong đợt này.
- Tổng kinh phí đề xuất là bao nhiêu?
- Ai đã quyết định phê duyệt đợt này?

DocType: `Approval Batch`.

Danh sách đối tượng lấy từ `Approval Batch Item` thông qua đợt phê duyệt đã được kiểm
tra quyền đọc. Cần phân biệt số đối tượng đề xuất và số đối tượng thực sự được duyệt.

### 10. Chi trả

- Hộ `<mã hộ>` có khoản chi trả nào đã hoàn tất?
- Khoản `<mã chi trả>` đang ở trạng thái nào?
- Khoản này được chi trả khi nào và bao nhiêu tiền?
- Liệt kê các khoản đang chờ chi trả.
- Tổng tiền đã chi trả tháng này là bao nhiêu?

DocType: `Disbursement`, `Approval Batch`, `Household`, `Citizen`.

Không tìm thấy khoản chi trong phạm vi được xem không đủ để khẳng định người đó chưa
nhận tiền. Tổng đã chi phải áp dụng đúng trạng thái và khoảng thời gian.

### 11. Chính sách cấu hình trong ERP

- Chính sách `<mã chính sách>` có bao nhiêu phiên bản?
- Liệt kê các phiên bản của chính sách này.
- Phiên bản `<mã phiên bản>` có hiệu lực từ ngày nào đến ngày nào?
- Chương trình `<mã chương trình>` áp dụng phiên bản chính sách nào?
- Phiên bản này có những quy tắc được cấu hình nào?

DocType: `Policy`, `Policy Version`, `Policy Rule`, `Support Program`.

Câu hỏi về cấu hình đang lưu trong ERP thuộc tầng này. Câu hỏi về nội dung văn bản pháp
lý, thủ tục và điều kiện trong tài liệu cần được định tuyến sang RAG khi phù hợp.

### 12. Câu hỏi tiếp nối theo phiên

| Ngữ cảnh trước | Câu hỏi tiếp |
| --- | --- |
| Đếm được nhiều bản ghi | Liệt kê giúp tôi. |
| Vừa tra một hộ | Hộ này có những thành viên nào? |
| Vừa tra một công dân | Người này thuộc nhóm nào? |
| Vừa đếm phiên bản chính sách | Kể tên các phiên bản đó. |
| Vừa tra chi tiết chính sách CN07 trong ERP | Nó áp dụng cho đối tượng nào? |
| Vừa tra một hồ sơ xác minh | Ai đang phụ trách? |

Ví dụ chuỗi hội thoại:

1. **Người dùng:** DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?
2. **Chatbot:** Trả số phiên bản thực tế trong phạm vi được xem.
3. **Người dùng:** Liệt kê giúp tôi.
4. **Chatbot:** Liệt kê đúng các phiên bản của chính sách vừa hỏi, giữ nguyên bộ lọc.

Yêu cầu kiểm thử:

- Giữ ngữ cảnh theo phiên đăng nhập và cuộc chat; tải lại trang trong cùng tab vẫn tiếp tục được.
- Lời chào và cảm ơn không làm mất truy vấn ERP đang trao đổi.
- Câu hỏi ERP độc lập thay truy vấn trước; chuyển sang hỏi tài liệu RAG xóa ngữ cảnh ERP.
- Không tự chọn một bản ghi khi kết quả trước có nhiều bản ghi.
- Mỗi lượt truy vấn lại dữ liệu và kiểm tra quyền hiện tại, không dùng câu trả lời cũ làm dữ liệu.
- Với câu hỏi tiếp nối về CN07, đọc trường `policy_type` của chính sách vừa tra; không yêu cầu mã công dân hoặc hộ để đối chiếu.
- Đăng xuất kết thúc ngữ cảnh của phiên đó.

### 13. Thứ tự ưu tiên kiểm thử

1. Tra thông tin hộ và công dân.
2. Tra phân loại hộ còn hiệu lực.
3. Tra trạng thái hồ sơ hỗ trợ.
4. Giải thích kết quả rà soát theo dữ kiện đã ghi nhận.
5. Tra người được giao và tiến độ xác minh.
6. Tra tình trạng và tổng tiền chi trả.
7. Kiểm tra chuỗi đếm → liệt kê trong cùng cuộc chat.

## II. Câu hỏi đối chiếu hồ sơ với chính sách

Tầng xử lý: **Có hồ sơ và chính sách cần kiểm tra? → Đối chiếu**.

Mục tiêu là xác định dữ kiện hồ sơ khớp điều kiện nào, chưa khớp điều kiện nào và thiếu
thông tin gì, dựa trên cấu hình ERP hoặc tài liệu đã nạp. Việc câu hỏi chứa hai mã chưa
đủ để khẳng định người dùng muốn đối chiếu; cần phân biệt với yêu cầu đếm, liệt kê hoặc
tra trạng thái.

Thay `<…>` bằng mã thực tế. Các câu dưới đây là bộ câu hỏi sử dụng và kiểm thử; kết quả
cụ thể phụ thuộc quyền truy cập, dữ liệu và cấu hình chính sách đang có.

### 1. Đối chiếu hộ gia đình hoặc công dân với chính sách ERP

#### 1.1. Đối chiếu hộ gia đình

- Đối chiếu hộ `<mã hộ>` với chính sách `<mã chính sách>`.
- Hộ `<mã hộ>` có đủ điều kiện theo chính sách `<mã chính sách>` không?
- Kiểm tra hộ `<mã hộ>` đáp ứng những điều kiện nào của chính sách `<mã chính sách>`.

#### 1.2. Đối chiếu công dân

- Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách>`.
- Công dân `<mã công dân>` có được hưởng chính sách `<mã chính sách>` không?
- Hồ sơ của công dân `<mã công dân>` có phù hợp chính sách `<mã chính sách>` không?
- Công dân `<mã công dân>` có đủ điều kiện theo phiên bản `<mã phiên bản>` không?
- Công dân `<mã công dân>` có đủ điều kiện tham gia chương trình `<mã chương trình>` không?
- Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách>` tại ngày 10/12/2026.
- Công dân `<mã công dân>` có đủ điều kiện theo tài liệu CN01 không?

Hệ thống nhận hồ sơ `Citizen` theo mã công dân, ví dụ `CT-000001`. Quy tắc áp dụng
phải dành cho công dân; chính sách có loại `Both` vẫn phải có quy tắc `Citizen` phù hợp.

#### 1.3. Các điều kiện trọng tâm khi đối chiếu công dân

| Nhóm điều kiện | Câu hỏi mẫu | Dữ kiện/căn cứ cần dùng |
| --- | --- | --- |
| Tuổi | Công dân `<mã công dân>` có đủ điều kiện theo chính sách `<mã chính sách có điều kiện tuổi>` không? | Ngày sinh của công dân, tuổi tròn tại ngày xét và quy tắc tuổi |
| Ngày xét tuổi | Đối chiếu công dân `<mã công dân>` với phiên bản `<mã phiên bản>` tại ngày 09/12/2026. | Không dùng tuổi hiện tại để thay tuổi tại ngày được hỏi |
| Nhóm đối tượng cá nhân | Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách có điều kiện nhóm>`. | Bản gán nhóm cho chính công dân còn hiệu lực tại ngày xét |
| Nhóm của chương trình | Công dân `<mã công dân>` có phù hợp chương trình `<mã chương trình>` không? | Nhóm đối tượng được gắn ở cấp chương trình và các quy tắc của phiên bản |
| Phân loại hộ liên kết | Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách có điều kiện phân loại hộ>`. | Hộ liên kết với công dân và kỳ phân loại hộ còn hiệu lực |
| Nơi lưu trú | Công dân `<mã công dân>` có đủ điều kiện theo chính sách `<mã chính sách giới hạn địa bàn>` không? | Mã tổ dân phố của hộ liên kết và địa bàn được cấu hình trong quy tắc |
| Thiếu thông tin | Sau khi đối chiếu công dân: Thiếu thông tin gì? | Ngày sinh, nhóm, hộ liên kết, phân loại hoặc nơi lưu trú chưa đủ căn cứ |
| Điều kiện chưa khớp | Sau khi đối chiếu công dân: Liệt kê điều kiện chưa đạt. | Dữ kiện thực tế, yêu cầu và mã quy tắc của từng điều kiện chưa khớp |

Các mô tả như `<mã chính sách có điều kiện tuổi>` yêu cầu chọn chính sách thực sự có
điều kiện đó trong cấu hình; không tự thêm điều kiện chỉ vì câu hỏi có nhắc đến.

Lưu ý khi kiểm thử công dân:

- Tính tuổi tròn từ ngày sinh tại đúng ngày đối chiếu, đặc biệt trước và đúng ngày sinh nhật.
- Nhóm đối tượng của công dân phải lấy từ bản gán cho công dân đó, không tự thay bằng nhóm của hộ.
- Khi quy tắc xét phân loại hoặc nơi lưu trú của hộ, đọc đúng hộ được liên kết với công dân.
- Thiếu hộ liên kết chỉ làm thiếu căn cứ cho các điều kiện cần dữ liệu hộ; vẫn có thể kiểm tra điều kiện tuổi hoặc nhóm cá nhân nếu đủ dữ kiện.
- Không có quyền đọc hộ liên kết thì báo thiếu căn cứ, không suy đoán công dân không đạt.
- Không áp quy tắc dành riêng cho hộ gia đình vào công dân hoặc dùng tuổi chủ hộ thay tuổi công dân.
- Không đưa CCCD hoặc số điện thoại vào dữ liệu gửi cho Gemini để thực hiện đối chiếu này.

Dữ liệu chính: `Household`, `Citizen`, `Policy`, `Policy Version`, `Policy Rule`,
`Household Classification`, `Target Group Assignment`, `Verification Case`.

### 2. Đối chiếu từ hồ sơ nghiệp vụ liên kết

- Đối chiếu hồ sơ hỗ trợ `<mã hồ sơ hỗ trợ>` với chính sách `<mã chính sách>`.
- Hồ sơ đề nghị `<mã hồ sơ hỗ trợ>` có phù hợp phiên bản `<mã phiên bản>` không?
- Đối chiếu kết quả rà soát `<mã kết quả>` với phiên bản `<mã phiên bản>`.
- Đối chiếu hồ sơ xác minh `<mã xác minh>` với chính sách `<mã chính sách>`.
- Đối chiếu hồ sơ hỗ trợ `<mã hồ sơ hỗ trợ của công dân>` với phiên bản `<mã phiên bản>`.
- Đối chiếu kết quả rà soát `<mã kết quả của công dân>` với chính sách `<mã chính sách>`.

Chatbot phải xác định công dân hoặc hộ liên kết với hồ sơ và kiểm tra quyền đọc đối
tượng đó trước khi dùng dữ kiện. Không tự chọn công dân hoặc hộ khi liên kết chưa rõ.

### 3. Đối chiếu theo phiên bản và ngày hiệu lực

- Đối chiếu hộ `<mã hộ>` với phiên bản `<mã phiên bản>`.
- Công dân `<mã công dân>` có đủ điều kiện theo phiên bản `<mã phiên bản>` tại ngày 10/12/2026 không?
- Đối chiếu hộ `<mã hộ>` với chính sách `<mã chính sách>` tại ngày 01/12/2026.
- Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách>` hôm nay.
- Hộ `<mã hộ>` có đủ điều kiện theo phiên bản `<mã phiên bản nháp>` không?
- Đối chiếu hộ `<mã hộ>` với phiên bản `<mã phiên bản ngoài hiệu lực>`.

Kỳ vọng: dùng đúng ngày xét, không tự chọn bản mới nhất hoặc bản nháp. Nếu phiên bản
chưa được phê duyệt tại ngày xét, không hoạt động, ngoài thời gian hiệu lực hoặc có
nhiều phiên bản cùng hiệu lực thì phải giải thích rõ và yêu cầu xác định lại khi cần.

### 4. Đối chiếu với chương trình hỗ trợ

- Hộ `<mã hộ>` có phù hợp chương trình `<mã chương trình>` không?
- Công dân `<mã công dân>` có đủ điều kiện tham gia chương trình `<mã chương trình>` không?
- Đối chiếu hộ `<mã hộ>` với chương trình `<mã chương trình>` tại ngày 10/12/2026.
- Đối chiếu công dân `<mã công dân>` với chương trình `<mã chương trình>` theo ngày chốt đã cấu hình.

Kỳ vọng: dùng phiên bản chính sách được gắn với chương trình; khi không chỉ định ngày,
dùng ngày chốt của chương trình nếu có. Phải xét cả điều kiện đối tượng ở cấp chương
trình và quy tắc của phiên bản, đồng thời kiểm tra thời gian triển khai.

### 5. Giải thích điều kiện đạt, chưa đạt và thiếu dữ kiện

Các câu tiếp dưới đây dùng sau một lượt đối chiếu đã xác định rõ hồ sơ và chính sách.

- Vì sao?
- Tại sao?
- Giải thích rõ hơn.
- Liệt kê điều kiện đạt.
- Liệt kê điều kiện chưa đạt.
- Liệt kê điều kiện không đạt.
- Thiếu thông tin gì?
- Thiếu dữ kiện gì?
- Liệt kê điều kiện còn thiếu.
- Đối chiếu lại.

Kỳ vọng: mỗi điều kiện có dữ kiện thực tế, yêu cầu, kết quả và mã quy tắc làm căn cứ.
Các nội dung trọng tâm để kiểm thử gồm:

| Điều kiện | Dữ kiện cần kiểm tra |
| --- | --- |
| Độ tuổi | Ngày sinh hợp lệ và tuổi tròn tại ngày xét |
| Nhóm đối tượng | Bản gán nhóm còn hiệu lực; căn cứ xác minh khi kết luận không thuộc nhóm |
| Phân loại hộ | Kỳ phân loại còn hiệu lực, không bị hủy và không phải nhãn cũ chưa rõ kỳ |
| Nơi lưu trú | Mã tổ dân phố trong hồ sơ và danh sách địa bàn được cấu hình |
| Điều kiện bắt buộc | Điều kiện nào chặn kết quả chung; điều kiện nào chỉ để tham khảo |

Thiếu dữ kiện và dữ kiện không khớp phải được phân biệt. Không có quyền đọc không có
nghĩa là không đạt; danh sách nhóm trống không chứng minh đối tượng không thuộc nhóm.

### 6. Đối chiếu theo tài liệu RAG

- Hộ `<mã hộ>` có đủ điều kiện theo tài liệu HG01 không?
- Đối chiếu hộ `<mã hộ>` với HG01.
- Công dân `<mã công dân>` có đủ điều kiện theo tài liệu CN01 không?
- Đối chiếu công dân `<mã công dân>` với CN01 tại ngày 10/12/2026.
- Sau khi được báo trùng tài liệu: Dùng "HG01-a.pdf".
- Sau khi đối chiếu tài liệu: Thiếu thông tin gì?

Kỳ vọng: trả lời từ tài liệu được chọn, có trích dẫn và đường dẫn nguồn. Nếu tài liệu
bị giới hạn số đoạn/ký tự, phải nêu rõ phạm vi đã đọc. Khi có nhiều tệp cùng mã, hỏi
người dùng chọn tên tệp cụ thể. Mã HG dùng cho hộ; mã CN dùng cho công dân.

Nhánh này cần Gemini hoạt động. Nếu API chạm hạn mức, phải báo tình trạng dịch vụ;
không biến lỗi API thành kết luận đủ hoặc không đủ điều kiện.

### 7. Câu hỏi tiếp nối theo phiên đối chiếu

| Ngữ cảnh trước | Câu hỏi tiếp | Kỳ vọng |
| --- | --- | --- |
| Vừa tra một hộ trong ERP | Hộ này có đủ điều kiện theo chính sách `<mã chính sách>` không? | Dùng đúng hộ vừa tra |
| Vừa tra một công dân trong ERP | Công dân này có đủ điều kiện theo chính sách `<mã chính sách>` không? | Dùng đúng công dân vừa tra |
| Vừa đối chiếu một công dân | Người này còn thiếu thông tin gì để đối chiếu chính sách `<mã chính sách>`? | Giữ công dân; kiểm tra các dữ kiện còn thiếu |
| Vừa đếm phiên bản của một chính sách | Công dân `<mã công dân>` có đủ điều kiện theo chính sách đó không? | Giữ chính sách và kiểm tra quy tắc dành cho công dân |
| Vừa đếm phiên bản của một chính sách | Hộ `<mã hộ>` có đủ điều kiện theo chính sách đó không? | Giữ chính sách, chọn phiên bản áp dụng hợp lệ |
| Vừa đối chiếu một hồ sơ | Vì sao? | Giải thích lại đúng hồ sơ, chính sách và ngày xét |
| Vừa đối chiếu một hồ sơ | Thiếu thông tin gì? | Chỉ ra các điều kiện còn thiếu dữ kiện |
| Vừa đối chiếu một hồ sơ | Liệt kê điều kiện chưa đạt. | Chỉ ra các điều kiện có dữ kiện không khớp |
| Vừa đối chiếu một hồ sơ | Dùng `<mã phiên bản khác>`. | Giữ hồ sơ, kiểm tra phiên bản mới được chỉ định |
| Vừa đối chiếu một hồ sơ | Còn `<mã công dân khác>` thì sao? | Đổi đối tượng, giữ chính sách và ngày xét khi phù hợp |
| Chưa có ngữ cảnh xác định | Đối chiếu hộ này với chính sách đó. | Hỏi thêm mã, không tự chọn đối tượng |

Ngữ cảnh phải tách theo người dùng, phiên đăng nhập và cuộc chat. Mỗi lượt đọc lại dữ
kiện theo quyền hiện tại; không dùng kết luận cũ làm bằng chứng cho lần đối chiếu mới.

### 8. Câu hỏi thiếu thông tin, mơ hồ hoặc không được phép

| Câu hỏi/tình huống | Kỳ vọng |
| --- | --- |
| Đối chiếu hộ `<mã hộ>`. | Hỏi thêm chính sách, phiên bản hoặc chương trình |
| Đối chiếu công dân `<mã công dân>`. | Hỏi thêm chính sách, phiên bản hoặc chương trình |
| Đối chiếu chính sách `<mã chính sách>`. | Hỏi thêm hồ sơ cần kiểm tra |
| Đối chiếu `<mã hộ thứ nhất>` và `<mã hộ thứ hai>` với `<mã chính sách>`. | Yêu cầu chọn một hồ sơ mỗi lượt |
| Đối chiếu `<mã hộ>` với hai mã chính sách khác nhau. | Yêu cầu chọn một chính sách mỗi lượt |
| Hồ sơ hoặc chính sách không tồn tại trong phạm vi được xem | Báo chưa tìm thấy trong phạm vi truy cập |
| Người dùng không có quyền đọc hồ sơ liên kết | Không đưa dữ kiện hồ sơ đó vào kết quả hoặc gửi cho Gemini |
| Quy tắc chưa khai báo loại đối tượng | Báo cấu hình chưa đủ, không tự bỏ qua quy tắc |
| Không có quy tắc phù hợp loại đối tượng | Báo chưa đủ cấu hình để kết luận |
| Chính sách dành cho công dân nhưng hồ sơ là hộ | Giải thích không khớp loại đối tượng |
| Chính sách dành riêng cho hộ nhưng hồ sơ là công dân | Giải thích không khớp loại đối tượng |
| Công dân chưa có ngày sinh hoặc ngày sinh không hợp lệ | Không tự tính hoặc đoán tuổi; báo thiếu dữ kiện hoặc xử lý theo cấu hình thiếu dữ liệu |
| Công dân chưa có hộ liên kết | Không tự chọn hộ; báo thiếu dữ kiện cho điều kiện cần thông tin hộ |
| Công dân không có bản gán nhóm phù hợp đọc được | Chưa đủ căn cứ về nhóm, không mặc định không thuộc nhóm |
| Tài liệu không có trích dẫn kiểm chứng được | Không dùng câu trả lời làm kết quả đối chiếu |

### 9. Kịch bản hội thoại trọng tâm

#### Kịch bản A — Chính sách ERP và câu hỏi giải thích

1. **Người dùng:** Đối chiếu hộ `<mã hộ>` với chính sách `<mã chính sách>`.
2. **Chatbot:** Xác định phiên bản áp dụng, ngày xét và trình bày từng điều kiện.
3. **Người dùng:** Vì sao?
4. **Chatbot:** Giải thích dữ kiện và mã quy tắc của chính hồ sơ vừa hỏi.
5. **Người dùng:** Thiếu thông tin gì?
6. **Chatbot:** Chỉ ra điều kiện chưa có đủ căn cứ; nếu không có thì nói rõ.

#### Kịch bản B — Thiếu mã chính sách

1. **Người dùng:** Đối chiếu hộ `<mã hộ>`.
2. **Chatbot:** Hỏi mã chính sách, phiên bản hoặc chương trình cần đối chiếu.
3. **Người dùng:** Dùng `<mã phiên bản>`.
4. **Chatbot:** Giữ mã hộ và kiểm tra phiên bản được chọn.

#### Kịch bản C — Tài liệu và lựa chọn nguồn

1. **Người dùng:** Hộ `<mã hộ>` có đủ điều kiện theo HG01 không?
2. **Chatbot:** Nếu có nhiều tài liệu cùng mã, yêu cầu chọn tên tệp.
3. **Người dùng:** Dùng "HG01-a.pdf".
4. **Chatbot:** Đối chiếu dữ kiện được phép đọc với tệp đã chọn và dẫn nguồn.
5. **Người dùng:** Thiếu thông tin gì?
6. **Chatbot:** Tiếp tục theo cùng hồ sơ, tài liệu và ngày xét.

#### Kịch bản D — Công dân, chính sách ERP và câu hỏi tiếp nối

1. **Người dùng:** Đối chiếu công dân `<mã công dân>` với chính sách `<mã chính sách>` tại ngày 10/12/2026.
2. **Chatbot:** Đọc hồ sơ công dân, xác định phiên bản hợp lệ và trình bày kết quả từng điều kiện áp dụng cho công dân.
3. **Người dùng:** Vì sao?
4. **Chatbot:** Giải thích tuổi, nhóm cá nhân hoặc dữ kiện hộ liên kết theo đúng điều kiện đã cấu hình.
5. **Người dùng:** Thiếu thông tin gì?
6. **Chatbot:** Chỉ ra dữ kiện còn thiếu của công dân hoặc hộ liên kết; không tự suy đoán dữ liệu.
7. **Người dùng:** Còn `<mã công dân khác>` thì sao?
8. **Chatbot:** Đổi sang công dân mới, kiểm tra lại quyền và dữ kiện; giữ chính sách, ngày xét khi phù hợp.

#### Kịch bản E — Công dân và tài liệu cá nhân CN

1. **Người dùng:** Công dân `<mã công dân>` có đủ điều kiện theo tài liệu CN01 không?
2. **Chatbot:** Đọc dữ kiện công dân được phép xem và nội dung tài liệu CN01; đối chiếu tham khảo kèm trích dẫn.
3. **Người dùng:** Thiếu thông tin gì?
4. **Chatbot:** Tiếp tục theo cùng công dân, tài liệu và ngày xét; nêu thông tin chưa đủ để đối chiếu.

### 10. Tiêu chí đánh giá kết quả đối chiếu

- Xác định đúng hồ sơ, chính sách/phiên bản/chương trình/tài liệu và ngày xét.
- Chỉ đọc trường và bản ghi người dùng được phép xem.
- Phân biệt điều kiện đạt, chưa khớp và chưa đủ dữ kiện.
- Không dùng bản nháp, phiên bản ngoài hiệu lực hoặc chưa được phê duyệt tại ngày xét.
- Không tự bỏ qua quy tắc thiếu cấu hình hoặc tự chọn giữa nhiều phiên bản.
- Giữ đúng ngữ cảnh khi hỏi tiếp; không trộn hồ sơ giữa các cuộc chat.
- Căn cứ ERP có mã quy tắc; căn cứ tài liệu có trích dẫn và đường dẫn nguồn.
- Chỉ cung cấp đối chiếu tham khảo; không tự tạo kết quả rà soát, gửi xác minh, phê duyệt hoặc chi trả.

Lưu ý dữ liệu DEMO: `PR-00011` của `DEMO-POLICY-DISASTER-2026` đã được phát hiện thiếu
loại đối tượng. Với cấu hình này, kết quả đúng là báo cần rà soát cấu hình, không mặc
định hồ sơ đạt hay không đạt chính sách.

## III. Đối chiếu cấu hình chính sách ERP với tài liệu RAG và đề xuất cách nhập

Đối tượng cần kiểm tra ở phần này là **chính sách, phiên bản và quy tắc đã cấu hình
trong ERP**. Nguồn đối chiếu là văn bản được người dùng chọn trong kho RAG. Mục tiêu
là phát hiện cấu hình chưa phản ánh đúng tài liệu và hỗ trợ người dùng chuẩn bị cấu hình.

**Trạng thái chức năng:** đây là nhóm câu hỏi và yêu cầu để phát triển tiếp. Tầng đối
chiếu hiện có xử lý hồ sơ hộ/công dân với chính sách hoặc tài liệu; chưa có luồng chuyên
biệt kiểm tra cấu hình ERP với văn bản và tạo đề xuất cấu hình theo các câu hỏi dưới đây.

Bộ kiểm thử chi tiết: [34 testcase phần III và tài liệu nguồn giả lập](TESTCASE_DOI_CHIEU_CAU_HINH_ERP_RAG.md).

Mã `111`, phiên bản `1` là ví dụ người dùng đưa ra, không khẳng định có bản ghi hoặc
tài liệu tương ứng trong hệ thống. Số phiên bản `1` phải được tìm trong `Policy Version`
của chính sách `111`; không coi đây là mã bản ghi `PV-…` và không tự chọn phiên bản khác.

### 1. Kiểm tra tổng thể chính sách và phiên bản

- Chính sách mã 111, phiên bản 1 trong ERP có phù hợp với tài liệu `<tên tài liệu RAG>` không?
- Đối chiếu toàn bộ cấu hình phiên bản 1 của chính sách 111 với tài liệu `<tên tài liệu RAG>`.
- Các quy tắc của chính sách 111 phiên bản 1 đã phản ánh đủ điều kiện trong văn bản chưa?
- Cấu hình hiện tại có điểm nào khác với nội dung tài liệu `<tên tài liệu RAG>`?
- Kiểm tra bản nháp phiên bản 1 của chính sách 111 trước khi trình phê duyệt.
- Phiên bản 1 trong ERP đang dựa trên đúng văn bản và lần sửa đổi được chọn chưa?

Kỳ vọng: xác định đúng bản ghi `Policy`, đúng `version_number`, đúng văn bản nguồn và
phạm vi được kiểm tra. Có thể kiểm tra bản nháp phục vụ chuẩn bị cấu hình; thao tác kiểm
tra không tự kích hoạt phiên bản hoặc xác nhận chính sách đã được phê duyệt.

### 2. Kiểm tra từng điều kiện đã nhập trong ERP

- Điều kiện độ tuổi đã nhập cho phiên bản 1 của chính sách 111 có đúng theo tài liệu không?
- Nhóm đối tượng đang chọn trong ERP có khớp nhóm được nêu trong văn bản không?
- Quy tắc phân loại hộ nghèo/cận nghèo trong ERP có phù hợp với tài liệu không?
- Các tổ dân phố được chọn trong quy tắc có đúng phạm vi địa bàn của văn bản không?
- Điều kiện bắt buộc và điều kiện tham khảo đã được đánh dấu đúng chưa?
- Các điều kiện trong văn bản phải thỏa mãn đồng thời hay chỉ cần một trong số đó; ERP đã cấu hình đúng ý này chưa?
- Văn bản có ngoại lệ nào mà cấu hình ERP chưa phản ánh không?
- Ngày bắt đầu và ngày kết thúc hiệu lực trong phiên bản ERP có khớp văn bản không?
- Điều kiện nào được nhập trong ERP nhưng chưa tìm thấy căn cứ ở tài liệu đã chọn?

Đối chiếu phải giữ đúng ý nghĩa phép so sánh, bao gồm dấu bằng ở ngưỡng, khoảng tuổi,
quan hệ “và/hoặc”, ngoại lệ và phạm vi đối tượng. Chưa tìm thấy căn cứ trong các đoạn
truy xuất không đủ để kết luận một điều kiện ERP là thừa hoặc trái tài liệu.

### 3. Phát hiện thiếu sót và đề xuất sửa cấu hình

- Chính sách 111 phiên bản 1 còn thiếu điều kiện nào so với tài liệu RAG?
- Liệt kê các quy tắc cần rà soát hoặc chỉnh sửa, kèm căn cứ trong văn bản.
- Đề xuất sửa từng trường trong ERP để khớp tài liệu `<tên tài liệu RAG>`.
- Lập bảng giá trị hiện tại, giá trị đề xuất và lý do thay đổi.
- Điều kiện nào trong tài liệu chưa biểu diễn được bằng các trường ERP hiện có?
- Những điểm nào cần người phụ trách xác nhận trước khi sửa cấu hình?
- Với phiên bản đã kích hoạt, nội dung cần sửa nên được ghi nhận vào phiên bản mới như thế nào?

Mỗi đề xuất cần có: DocType, mã bản ghi, trường, giá trị hiện tại, giá trị đề xuất, đoạn
trích dẫn/tên tệp/trang làm căn cứ và điểm còn chưa rõ. Với phiên bản đã kích hoạt hoặc
hết hiệu lực, cần tuân thủ cơ chế tạo phiên bản mới; không đề nghị sửa trực tiếp nội dung
đã được khóa bởi quy trình nghiệp vụ.

### 4. Đọc tài liệu và đề xuất các trường nhập vào ERP

- Dựa trên tài liệu `<tên tài liệu RAG>`, tôi cần nhập những trường nào để tạo chính sách trong ERP?
- Đề xuất nội dung cho `Policy`, `Policy Version` và các `Policy Rule` từ tài liệu này.
- Tài liệu này áp dụng cho công dân hay hộ gia đình; tôi nên chọn loại đối tượng nào?
- Hãy chuyển điều kiện trong văn bản thành các dòng quy tắc để tôi kiểm tra trước khi nhập.
- Đề xuất cách điền trường tuổi, nhóm đối tượng, diện hộ và địa bàn theo tài liệu.
- Dữ kiện nào tài liệu không nêu rõ nên chưa thể tự điền?
- Đối chiếu danh mục nhóm/tổ dân phố trong ERP với tên gọi trong tài liệu để đề xuất mã liên kết phù hợp.
- Nếu tạo chương trình hỗ trợ từ chính sách này, những trường nào có thể đề xuất từ tài liệu?

Các trường hiện có trong dự án để xem xét ánh xạ:

| DocType | Trường | Nội dung có thể đề xuất từ tài liệu |
| --- | --- | --- |
| `Policy` | `policy_name`, `description` | Tên và phạm vi chính sách |
| `Policy` | `policy_type` | `Citizen` hoặc `Household`, theo đối tượng áp dụng |
| `Policy Version` | `legal_reference`, `document_file` | Căn cứ văn bản và tệp nguồn được chọn |
| `Policy Version` | `effective_from`, `effective_to` | Thời gian hiệu lực nếu tài liệu nêu rõ |
| `Policy Rule` | `beneficiary_type` | Loại đối tượng của từng quy tắc |
| `Policy Rule` | `rule_name`, `message` | Tên điều kiện và mô tả có căn cứ |
| `Policy Rule` | `target_groups` | Mã nhóm đối tượng đã đối chiếu với danh mục ERP |
| `Policy Rule` | `age_operator`, `age_from`, `age_to` | Phép so sánh và ngưỡng/khoảng tuổi được nêu rõ |
| `Policy Rule` | `household_classification` | Diện hộ được xét trong các lựa chọn hệ thống hỗ trợ |
| `Policy Rule` | `residential_groups` | Mã tổ dân phố khớp phạm vi địa bàn của văn bản |
| `Policy Rule` | `is_required` | Điều kiện bắt buộc khi có căn cứ rõ ràng |
| `Support Program` | `beneficiary_type`, `policy_version`, `support_type`, `support_amount` | Đối tượng, phiên bản, hình thức và mức hỗ trợ nếu được nêu rõ |

`policy_code`, `version_number` và `rule_code` còn phụ thuộc quy ước quản lý của hệ
thống, không tự coi số hiệu văn bản là mã ERP. `priority` và `missing_behavior` cần được
xác định theo cách vận hành được chấp thuận khi tài liệu không quy định rõ. Không tự
điền `approved_by`, `approved_on` hoặc chuyển trạng thái `ACTIVE` từ nội dung văn bản.

Gợi ý cấu hình phải dùng đúng lựa chọn của trường và mã danh mục đang có. Nếu văn bản
áp dụng cả công dân lẫn hộ nhưng trường hiện tại chỉ cho chọn một loại, phải chỉ ra điểm
cần quyết định về cách tổ chức cấu hình, không tự nhập giá trị ngoài danh sách lựa chọn.

### 5. Phân biệt gợi ý giá trị trường với đề xuất mở rộng hệ thống

| Trường hợp | Cách trả lời cần có |
| --- | --- |
| Điều kiện biểu diễn được bằng trường hiện có | Đề xuất giá trị hợp lệ và dẫn nguồn |
| Nhóm đối tượng hoặc địa bàn chưa ánh xạ được với danh mục | Yêu cầu xác nhận mã phù hợp; không tự tạo hoặc chọn mã gần giống |
| Tài liệu thiếu ngưỡng, thời điểm hoặc đối tượng | Để mục đó chưa xác định và nêu câu hỏi cần làm rõ |
| Tài liệu có ngoại lệ hoặc quan hệ điều kiện ERP chưa hỗ trợ | Báo chưa biểu diễn đầy đủ; không rút gọn làm thay đổi ý nghĩa |
| Điều kiện cần trường/quy tắc mới | Đề xuất thiết kế riêng và giải thích giới hạn của cấu hình hiện tại |

Ví dụ: `Policy Rule` hiện chưa có trường so sánh ngưỡng thu nhập, tỷ lệ khuyết tật hoặc
số năm cư trú liên tục. Nếu tài liệu yêu cầu những tiêu chí này, cần chỉ rõ phần chưa
được hệ thống đánh giá; ghi nội dung vào `message` không làm tiêu chí đó được thực thi.

### 6. Câu hỏi tiếp nối theo phiên kiểm tra cấu hình

| Sau câu hỏi trước | Câu hỏi tiếp | Kỳ vọng |
| --- | --- | --- |
| Đã chọn chính sách 111, phiên bản 1 và tài liệu nguồn | Điều kiện nào chưa khớp? | Giữ nguyên chính sách, phiên bản và nguồn |
| Đã phát hiện khác biệt | Đề xuất cách sửa giúp tôi. | Tạo bảng đề xuất có căn cứ, không tự sửa dữ liệu |
| Đã đưa bảng đề xuất | Trường nào chưa đủ căn cứ để nhập? | Chỉ ra mục chưa rõ và thông tin cần bổ sung |
| Đã kiểm tra phiên bản 1 | Còn phiên bản 2 thì sao? | Chọn đúng phiên bản 2 của cùng chính sách, không nhầm với mã bản ghi |
| Đã chọn một tệp nguồn | So lại với tài liệu `<tên tệp khác>`. | Đổi nguồn có chủ đích và nêu rõ nguồn mới |
| Đã chuẩn bị đề xuất cho một chính sách | Đề xuất cấu hình cho công dân theo cùng tài liệu. | Xác định phần áp dụng cho công dân và những giới hạn cần làm rõ |

### 7. Mẫu kết quả mong đợi

Kết quả nên trình bày theo bảng sau, sử dụng dữ liệu thực tế khi chức năng được triển khai:

| Nội dung | Giá trị ERP hiện tại | Nội dung tài liệu | Đánh giá | Đề xuất | Căn cứ |
| --- | --- | --- | --- | --- | --- |
| `<điều kiện hoặc trường>` | `<giá trị đã đọc>` | `<nội dung đã xác minh trong nguồn>` | `<khớp/khác biệt/thiếu/chưa đủ căn cứ/chưa biểu diễn được>` | `<giá trị hoặc việc cần làm rõ>` | `<tệp, trang, đoạn nguồn>` |

Phải phân biệt: khớp với tài liệu đã đọc; khác biệt có căn cứ; thiếu điều kiện trong
ERP; chưa tìm thấy căn cứ cho điều kiện ERP; chưa đủ tài liệu để đánh giá; điều kiện
chưa biểu diễn được trong hệ thống. Không đưa kết luận “đúng toàn bộ chính sách” khi
chỉ đọc một số đoạn liên quan hoặc chưa xem phần ngoại lệ/sửa đổi.

### 8. Tiêu chí kiểm thử và phạm vi cần triển khai

- Nhận diện ý định kiểm tra hoặc gợi ý cấu hình mà không yêu cầu mã hộ/công dân.
- Tìm chính sách bằng mã, kể cả mã chỉ gồm số như `111`, và tìm đúng số phiên bản như `1`.
- Người dùng phải chọn rõ tài liệu nguồn hoặc xác nhận tài liệu được đề xuất; không mặc định hai nguồn là cùng chính sách chỉ vì tên/mã giống nhau.
- Kiểm tra hiệu lực, phạm vi, văn bản sửa đổi và tính đầy đủ của phần tài liệu đã đọc.
- Đọc các quy tắc và bảng con theo quyền; thiếu quyền đọc phải được báo rõ.
- So sánh ý nghĩa điều kiện, không chỉ đối chiếu chuỗi văn bản hoặc tên trường.
- Mọi gợi ý từ tài liệu đều có căn cứ; không tự điền các thông tin văn bản không cung cấp.
- Không coi đề xuất cấu hình là đã lưu dữ liệu, đã phê duyệt hoặc đã có cơ chế đánh giá tiêu chí mới.
- Giữ ngữ cảnh chính sách, số phiên bản và tài liệu riêng với ngữ cảnh đối chiếu hồ sơ.
