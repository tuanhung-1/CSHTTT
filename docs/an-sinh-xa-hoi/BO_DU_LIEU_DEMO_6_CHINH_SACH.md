# Bộ dữ liệu mẫu cho 6 chính sách an sinh

Dùng trên site thử nghiệm `development.localhost` sau khi dọn dữ liệu nghiệp vụ. Bộ mẫu có **10 hộ, mỗi hộ đúng 3 người**, tổng cộng **30 công dân**, **6 chính sách**, **6 phiên bản**, **6 quy tắc** và **6 chương trình**. Mã nguồn dùng để đối chiếu form là commit `1aa6546` trên nhánh `thang`.

**Ngày chốt chung 10/12/2026.** Nhập ngày theo định dạng **ngày/tháng/năm** trên giao diện. Họ tên, địa chỉ, mã định danh, số điện thoại và căn cứ trong bài đều là dữ liệu giả lập. Mức tiền và khoảng hiệu lực trong các bảng là giá trị để chạy thử. Phạm vi tổ dân phố là phạm vi thử nghiệm để dễ đọc kết quả. Khi vận hành thực tế, đối chiếu hồ sơ, văn bản gốc và quyết định của kỳ áp dụng.

| Cách đọc bảng | Thao tác |
| --- | --- |
| **Để trống** | Bỏ trống ô theo chủ ý, gồm trường tùy chọn không áp dụng hoặc không cần cho kịch bản |
| **Hệ thống điền** | Đọc hoặc đối chiếu giá trị sau khi lưu. Với trường mã sinh tự động, ghi lại mã thực tế khi mở bản ghi |
| **Ẩn** | Trường chỉ xuất hiện với loại đối tượng hoặc lựa chọn khác |
| `H01`–`H10` và `C01`–`C30` | Mã hộ trên form là `H01`–`H10`. `C01`–`C30` là ký hiệu tra cứu trong file. Với chủ hộ, dùng mã công dân thực tế do hệ thống sinh |

## 1. Chuẩn bị và thứ tự nhập

| Bước | Vai trò | Làm gì |
| --- | --- | --- |
| 1 | Cán bộ an sinh | Tạo 10 hộ theo mục 2. Form tạo sẵn 10 công dân chủ hộ |
| 2 | Cán bộ an sinh | Thêm 20 người còn lại theo mục 3. Kiểm tra mỗi hộ có đúng 3 người |
| 3 | Cán bộ an sinh | Tạo 5 nhóm mẫu và nhập 9 kỳ phân loại ban đầu theo mục 4. Giữ H06 chưa có kỳ để kiểm tra luồng xác minh |
| 4 | Cán bộ an sinh | Tạo chính sách, phiên bản nháp và quy tắc theo mục 5 |
| 5 | Lãnh đạo phường | Đổi từng phiên bản sang **Đang hiệu lực** rồi lưu |
| 6 | Cán bộ an sinh | Tạo 6 chương trình và chạy lần rà soát đầu theo mục 6 |
| 7 | Cán bộ an sinh và Người xác minh | Dùng kết quả lần đầu để gửi 19 yêu cầu xác minh nhóm và 1 yêu cầu phân loại theo mục 7 |
| 8 | Cán bộ an sinh | Ghi kỳ phân loại H06 và chạy lại 6 chương trình. So kết quả với mục 8 |
| 9 | Cán bộ an sinh, Lãnh đạo phường và Cán bộ tài chính | Lập đợt, duyệt, xác nhận chi trả và kiểm tra báo cáo theo mục 9 |
| 10 | Lãnh đạo phường hoặc quản trị viên | Nạp 6 file Word vào RAG và kiểm tra theo mục 10 |

Dùng bốn tài khoản vai trò hiện có. Cán bộ an sinh gửi yêu cầu, Người xác minh dùng tài khoản riêng để nhận và kết luận. Nguồn Word nằm trong [thư mục 20 tài liệu](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh). Bài này dùng sáu tệp được chỉ rõ ở mục 5.

## 2. Hộ gia đình · 10 bản ghi

Mở **Hộ gia đình → Thêm hộ gia đình**. Khi chọn **Tổ dân phố**, tìm theo tên trong danh mục có sẵn. Địa chỉ trong bảng là địa chỉ giả lập, có thể nhập đúng nguyên văn.

| Mã hộ gia đình | Họ tên chủ hộ | Ngày sinh chủ hộ | Giới tính chủ hộ | Số định danh / CCCD chủ hộ | Số điện thoại chủ hộ | Tổ dân phố | Địa chỉ | Thu nhập bình quân đầu người/tháng (đồng) | Xác nhận hộ không có thu nhập | Đã lưu trữ |
| --- | --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| `H01` | Nguyễn Văn Phúc | 19/08/1985 | Nam | `900000000001` | `02000000001` | Chơn Tâm 1 | 01 Đường Hoa Giấy, phường Hòa Khánh | `1200000` | Ẩn | Bỏ tích |
| `H02` | Trần Thị Hạnh | 10/09/1984 | Nữ | `900000000004` | `02000000004` | Chơn Tâm 1 | 02 Đường Hoa Giấy, phường Hòa Khánh | `1900000` | Ẩn | Bỏ tích |
| `H03` | Lê Quốc Dũng | 06/02/1981 | Nam | `900000000007` | `02000000007` | Chơn Tâm 2 | 03 Đường Hoa Giấy, phường Hòa Khánh | `3200000` | Ẩn | Bỏ tích |
| `H04` | Hoàng Văn Nam | 17/07/1989 | Nam | `900000000010` | `02000000010` | Chơn Tâm 2 | 04 Đường Hoa Giấy, phường Hòa Khánh | `1100000` | Ẩn | Bỏ tích |
| `H05` | Phạm Thị Hòa | 04/02/1987 | Nữ | `900000000013` | `02000000013` | Đà Sơn 1 | 05 Đường Trúc Xanh, phường Hòa Khánh | `1300000` | Ẩn | Bỏ tích |
| `H06` | Võ Văn Tùng | 15/10/1986 | Nam | `900000000016` | `02000000016` | Đà Sơn 1 | 06 Đường Trúc Xanh, phường Hòa Khánh | `1500000` | Ẩn | Bỏ tích |
| `H07` | Bùi Minh Quân | 20/10/1982 | Nam | `900000000019` | `02000000019` | Đà Sơn 2 | 07 Đường Trúc Xanh, phường Hòa Khánh | `1950000` | Ẩn | Bỏ tích |
| `H08` | Đặng Văn Long | 12/04/1984 | Nam | `900000000022` | `02000000022` | Hòa Mỹ 1 | 08 Đường Mộc Lan, phường Hòa Khánh | `3700000` | Ẩn | Bỏ tích |
| `H09` | Hồ Thị Liên | 10/11/1985 | Nữ | `900000000025` | `02000000025` | Hòa Mỹ 1 | 09 Đường Mộc Lan, phường Hòa Khánh | `3200000` | Ẩn | Bỏ tích |
| `H10` | Dương Văn Đức | 10/12/1951 | Nam | `900000000028` | `02000000028` | Hòa Mỹ 2 | 10 Đường Mộc Lan, phường Hòa Khánh | `0` | Tích | Bỏ tích |

| Trường còn lại trên hồ sơ hộ | Giá trị nhập thử |
| --- | --- |
| Công dân làm chủ hộ | Để trống lúc tạo hộ. Sau khi lưu, hệ thống tự tạo và liên kết công dân ở dòng **Chủ hộ** tương ứng trong bảng mục 3 |
| Số thành viên | Hệ thống tính. Sau khi lưu hộ là **1**, sau khi thêm hai người là **3** |
| Tổ dân phố dạng chữ của dữ liệu cũ | Hệ thống điền từ danh mục tổ dân phố |
| Phân loại cũ | Trường lịch sử. Nhập diện hộ tại **Lịch sử phân loại hộ** ở mục 4 |

Nhập thu nhập dưới dạng số nguyên không dấu phân cách. Với `H10` nhập `0` và chọn **Xác nhận hộ không có thu nhập**. Sau khi lưu từng hộ, kiểm tra được liên kết chủ hộ rồi mới thêm các thành viên còn lại.

## 3. Công dân · 30 bản ghi sau khi nhập

**10 dòng Chủ hộ dùng để đối chiếu hồ sơ hệ thống đã tạo.** Tại mỗi hộ, chỉ bấm **Thêm công dân** cho hai dòng còn lại. Các mã `900…` và `020000…` là chuỗi nhập thử theo định dạng của form. Giữ chữ số `0` ở đầu số điện thoại. Dòng `C30` dùng **Khác** để bạn kiểm tra ô **Quan hệ cụ thể với chủ hộ**.

| Ký hiệu | Mã công dân trên form | Họ và tên | Ngày sinh | Tuổi tại ngày chốt | Giới tính | Số định danh / CCCD | Số điện thoại | Hộ gia đình | Quan hệ với chủ hộ | Quan hệ cụ thể | Đã lưu trữ |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| `C01` | Hệ thống điền | Nguyễn Văn Phúc | 19/08/1985 | 41 | Nam | `900000000001` | `02000000001` | `H01` | Chủ hộ | Để trống | Bỏ tích |
| `C02` | `CD-02` | Trần Thị Mai | 22/05/1988 | 38 | Nữ | `900000000002` | `02000000002` | `H01` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C03` | `CD-03` | Nguyễn Văn Cường | 03/04/1948 | 78 | Nam | `900000000003` | `02000000003` | `H01` | Cha hoặc mẹ | Để trống | Bỏ tích |
| `C04` | Hệ thống điền | Trần Thị Hạnh | 10/09/1984 | 42 | Nữ | `900000000004` | `02000000004` | `H02` | Chủ hộ | Để trống | Bỏ tích |
| `C05` | `CD-05` | Phan Thị Sen | 12/03/1954 | 72 | Nữ | `900000000005` | `02000000005` | `H02` | Cha hoặc mẹ | Để trống | Bỏ tích |
| `C06` | `CD-06` | Trần Gia Bảo | 27/09/2012 | 14 | Nam | `900000000006` | `02000000006` | `H02` | Con | Để trống | Bỏ tích |
| `C07` | Hệ thống điền | Lê Quốc Dũng | 06/02/1981 | 45 | Nam | `900000000007` | `02000000007` | `H03` | Chủ hộ | Để trống | Bỏ tích |
| `C08` | `CD-08` | Hồ Thị Hương | 06/11/1985 | 41 | Nữ | `900000000008` | `02000000008` | `H03` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C09` | `CD-09` | Lê Thị Lành | 02/10/1953 | 73 | Nữ | `900000000009` | `02000000009` | `H03` | Cha hoặc mẹ | Để trống | Bỏ tích |
| `C10` | Hệ thống điền | Hoàng Văn Nam | 17/07/1989 | 37 | Nam | `900000000010` | `02000000010` | `H04` | Chủ hộ | Để trống | Bỏ tích |
| `C11` | `CD-11` | Ngô Thị Thu | 29/09/1990 | 36 | Nữ | `900000000011` | `02000000011` | `H04` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C12` | `CD-12` | Hoàng Minh Châu | 24/11/2014 | 12 | Nữ | `900000000012` | `02000000012` | `H04` | Con | Để trống | Bỏ tích |
| `C13` | Hệ thống điền | Phạm Thị Hòa | 04/02/1987 | 39 | Nữ | `900000000013` | `02000000013` | `H05` | Chủ hộ | Để trống | Bỏ tích |
| `C14` | `CD-14` | Vũ Văn Khải | 11/06/1985 | 41 | Nam | `900000000014` | `02000000014` | `H05` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C15` | `CD-15` | Vũ Phương Linh | 07/05/2012 | 14 | Nữ | `900000000015` | `02000000015` | `H05` | Con | Để trống | Bỏ tích |
| `C16` | Hệ thống điền | Võ Văn Tùng | 15/10/1986 | 40 | Nam | `900000000016` | `02000000016` | `H06` | Chủ hộ | Để trống | Bỏ tích |
| `C17` | `CD-17` | Đỗ Thị Ngân | 10/07/1989 | 37 | Nữ | `900000000017` | `02000000017` | `H06` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C18` | `CD-18` | Võ Thùy An | 03/01/2010 | 16 | Nữ | `900000000018` | `02000000018` | `H06` | Con | Để trống | Bỏ tích |
| `C19` | Hệ thống điền | Bùi Minh Quân | 20/10/1982 | 44 | Nam | `900000000019` | `02000000019` | `H07` | Chủ hộ | Để trống | Bỏ tích |
| `C20` | `CD-20` | Cao Thị Vân | 25/08/1986 | 40 | Nữ | `900000000020` | `02000000020` | `H07` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C21` | `CD-21` | Bùi Gia Huy | 20/11/2011 | 15 | Nam | `900000000021` | `02000000021` | `H07` | Con | Để trống | Bỏ tích |
| `C22` | Hệ thống điền | Đặng Văn Long | 12/04/1984 | 42 | Nam | `900000000022` | `02000000022` | `H08` | Chủ hộ | Để trống | Bỏ tích |
| `C23` | `CD-23` | Nguyễn Thị Yến | 30/06/1988 | 38 | Nữ | `900000000023` | `02000000023` | `H08` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C24` | `CD-24` | Đặng Đức Khang | 18/09/2012 | 14 | Nam | `900000000024` | `02000000024` | `H08` | Con | Để trống | Bỏ tích |
| `C25` | Hệ thống điền | Hồ Thị Liên | 10/11/1985 | 41 | Nữ | `900000000025` | `02000000025` | `H09` | Chủ hộ | Để trống | Bỏ tích |
| `C26` | `CD-26` | Phan Văn Hải | 05/12/1983 | 43 | Nam | `900000000026` | `02000000026` | `H09` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C27` | `CD-27` | Phan Bảo Ngọc | 07/11/2013 | 13 | Nữ | `900000000027` | `02000000027` | `H09` | Con | Để trống | Bỏ tích |
| `C28` | Hệ thống điền | Dương Văn Đức | 10/12/1951 | 75 | Nam | `900000000028` | `02000000028` | `H10` | Chủ hộ | Để trống | Bỏ tích |
| `C29` | `CD-29` | Lưu Thị Lan | 11/12/1956 | 69 | Nữ | `900000000029` | `02000000029` | `H10` | Vợ hoặc chồng | Để trống | Bỏ tích |
| `C30` | `CD-30` | Dương Anh Thư | 10/03/2011 | 15 | Nữ | `900000000030` | `02000000030` | `H10` | Khác | Cháu nội | Bỏ tích |

**Kiểm tra sau khi nhập** mỗi hộ có đúng một người quan hệ **Chủ hộ** và hai thành viên. Tổng danh sách là 30 công dân chưa lưu trữ. Tuổi trong bảng phục vụ đối chiếu kết quả, được hệ thống tính từ ngày sinh.

## 4. Danh mục nhóm và kỳ phân loại hộ

### 4.1. Tạo nhóm đối tượng mẫu

Vào **Danh mục nhóm đối tượng** hoặc **Nhóm đối tượng** tùy vai trò và thanh điều hướng. Tạo đủ năm bản ghi trước khi thêm quy tắc hay gửi xác minh. Giữ các nhóm danh mục hiện có.

| Mã nhóm | Tên nhóm đối tượng | Áp dụng cho | Đang áp dụng | Mô tả |
| --- | --- | --- | --- | --- |
| `CN01-KT` | CN01 · Khuyết tật nặng hoặc đặc biệt nặng | Công dân | Tích | Chỉ xác nhận sau khi đối chiếu mức độ khuyết tật trong minh chứng mẫu. Ghi mức độ và nhóm tuổi trong kết luận để tính mức đề xuất. |
| `CN03-HT` | CN03 · Đủ căn cứ hưu trí xã hội | Công dân | Tích | Đối chiếu quốc tịch, đề nghị hưởng, chế độ đang hưởng và điều kiện diện hộ của người 70–74 tuổi tại ngày chốt. |
| `CN07-HT` | CN07 · Có xác nhận đang học | Công dân | Tích | Xác nhận đang học chương trình thuộc phạm vi thử nghiệm, cơ sở giáo dục, người chăm sóc và thời gian học thực tế. Diện hộ nghèo xét riêng trong quy tắc. |
| `HG04-SN` | HG04 · Nhà hư hỏng nặng cần sửa | Hộ gia đình | Tích | Đối chiếu diện hộ hoặc căn cứ hoàn cảnh khó khăn, nguyên nhân, mức độ hư hỏng và kết luận nhà không ở được. |
| `HG05-DD` | HG05 · Thuộc quyết định di dời khẩn cấp | Hộ gia đình | Tích | Đối chiếu quyết định di dời, ngày hiệu lực và địa chỉ có tên trong phạm vi quyết định. |

### 4.2. Lịch sử phân loại hộ ban đầu

Cán bộ an sinh mở **Lịch sử phân loại hộ** rồi thêm các dòng dưới đây bằng căn cứ giả lập đã có. Mỗi dòng là một kỳ. Hộ `H06` tạo kỳ **sau** khi Người xác minh kết luận ở mục 7.3.

| Hộ gia đình | Phân loại | Kỳ phân loại | Hiệu lực từ | Hiệu lực đến | Căn cứ phân loại | Ghi chú |
| --- | --- | --- | --- | --- | --- | --- |
| `H01` | Hộ nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H01` · Quyết định phân loại giả lập của hộ H01 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H02` | Hộ cận nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H02` · Quyết định phân loại giả lập của hộ H02 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H03` | Không thuộc hộ nghèo hoặc cận nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H03` · Quyết định phân loại giả lập của hộ H03 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H04` | Hộ nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H04` · Quyết định phân loại giả lập của hộ H04 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H05` | Hộ nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H05` · Quyết định phân loại giả lập của hộ H05 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H07` | Hộ cận nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H07` · Quyết định phân loại giả lập của hộ H07 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H08` | Không thuộc hộ nghèo hoặc cận nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H08` · Quyết định phân loại giả lập của hộ H08 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H09` | Không thuộc hộ nghèo hoặc cận nghèo | 2026 | 01/01/2026 | 31/12/2026 | `PL-H09` · Quyết định phân loại giả lập của hộ H09 | Kỳ phân loại mẫu dùng cho ngày chốt 10/12/2026. |
| `H10` | Hộ nghèo | 2026 đến hết tháng 11 | 01/01/2026 | 30/11/2026 | `PL-H10` · Quyết định phân loại giả lập của hộ H10 | Kỳ đã hết hiệu lực tại ngày chốt, để kiểm tra trường hợp thiếu kỳ hiện hành. |

| Trường còn lại | Giá trị |
| --- | --- |
| Tệp minh chứng | Có thể đính kèm `PL-Hxx.txt` theo nội dung Phụ lục A, tải ở chế độ riêng tư. Để trống nếu dùng căn cứ dạng văn bản trong bài |
| Hồ sơ xác minh phân loại và Bộ chuẩn đã đối chiếu | Ẩn với các kỳ nhập từ quyết định mẫu. Hệ thống điền khi tạo kỳ H06 từ hồ sơ xác minh |
| Dữ liệu cũ cần rà soát, Đã hủy hiệu lực, Lý do hủy hiệu lực, Người hủy hiệu lực, Thời điểm hủy hiệu lực | Hệ thống quản lý. Kỳ H10 hết theo ngày hiệu lực đã nhập |

## 5. Chính sách, phiên bản và quy tắc

### 5.1. Tạo 6 chính sách

Cán bộ an sinh mở **Thiết lập chính sách → Chính sách**. Tên chính sách bên dưới lấy từ các file Word đã chọn. Trường **Nội dung chính sách** lấy cột cuối.

| Mã chính sách | Tên chính sách | Loại đối tượng | Đang áp dụng | Nội dung chính sách |
| --- | --- | --- | --- | --- |
| `CN01` | Trợ cấp xã hội hằng tháng cho người khuyết tật | Công dân | Tích | Đối chiếu giấy xác nhận mức độ nặng hoặc đặc biệt nặng. Mức tiền từng người lấy theo mức độ và nhóm tuổi ghi trong kết luận. |
| `CN03` | Trợ cấp hưu trí xã hội cho người cao tuổi | Công dân | Tích | Xét tuổi từ 70 và nhóm đã đối chiếu. Trường hợp 70–74 tuổi cần có căn cứ hộ nghèo hoặc cận nghèo. Trường hợp từ 75 tuổi xét theo nhánh tương ứng. |
| `CN07` | Hỗ trợ chi phí học tập cho trẻ em và học sinh thuộc hộ nghèo | Công dân | Tích | Đối chiếu đang học và kỳ hộ nghèo tại ngày chốt. Mô phỏng một tháng học đã xác minh, dùng hộ đang liên kết sau khi đã đối chiếu với hộ của cha, mẹ hoặc ông bà theo tình huống. |
| `HG04` | Hỗ trợ sửa chữa nhà hư hỏng nặng do thiên tai hoặc hỏa hoạn | Hộ gia đình | Tích | Đối chiếu nguyên nhân, diện hộ hoặc hoàn cảnh khó khăn, mức hư hỏng nặng và tình trạng không ở được. |
| `HG05` | Hỗ trợ chi phí di dời nhà ở khẩn cấp | Hộ gia đình | Tích | Đối chiếu quyết định di dời và phạm vi địa chỉ của danh sách kèm theo tại ngày chốt. |
| `HG01` | Hỗ trợ tiền điện cho hộ nghèo | Hộ gia đình | Tích | Xét diện hộ nghèo tại ngày chốt. Mức chi theo quý 180.000 đồng/hộ là số tiền nhập thử trong bài kiểm thử. |

### 5.2. Tạo 6 phiên bản

Mở **Phiên bản chính sách** và lưu từng bản trước khi thêm quy tắc. **Trạng thái** mặc định **Bản nháp**, Cán bộ an sinh chỉ xem. Với mỗi bản, ghi lại mã `PV-…` vào bảng theo dõi cuối file.

| Chính sách | Số phiên bản | Hiệu lực từ | Hiệu lực đến | Căn cứ pháp lý | Văn bản chính sách |
| --- | --- | --- | --- | --- | --- |
| `CN01` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu NĐ 335/2026/NĐ-CP, khoản 6 Điều 5 và Điều 6. Luật 51/2010/QH12, Điều 44. | [CN01-Tro-cap-nguoi-khuyet-tat.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/CN01-Tro-cap-nguoi-khuyet-tat.docx) |
| `CN03` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu NĐ 176/2025/NĐ-CP, Điều 2–4 theo VBHN 15/2026/VBHN-NĐ-BYT. NĐ 335/2026/NĐ-CP, Điều 31–32. | [CN03-Tro-cap-huu-tri-xa-hoi.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/CN03-Tro-cap-huu-tri-xa-hoi.docx) |
| `CN07` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu NĐ 238/2025/NĐ-CP, khoản 3 Điều 17, Điều 18–20 và Phụ lục II. NQ 30/2026/NQ-CP. | [CN07-Ho-tro-chi-phi-hoc-tap.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/CN07-Ho-tro-chi-phi-hoc-tap.docx) |
| `HG04` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu NĐ 335/2026/NĐ-CP, điểm c khoản 4 Điều 12 và Điều 13. | [HG04-Ho-tro-sua-nha-hu-hong-nang.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/HG04-Ho-tro-sua-nha-hu-hong-nang.docx) |
| `HG05` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu NĐ 335/2026/NĐ-CP, điểm b khoản 4 Điều 12 và Điều 13. | [HG05-Ho-tro-di-doi-khan-cap.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/HG05-Ho-tro-di-doi-khan-cap.docx) |
| `HG01` | `1` | 01/12/2026 | 31/12/2026 | Tham chiếu tài liệu mẫu TT 190/2014/TT-BTC, Điều 1–5 và Mẫu số 01a. QĐ 14/2025/QĐ-TTg về biểu giá bán lẻ điện. | [HG01-Ho-tro-tien-dien-ho-ngheo.docx](/D:/Dowload/Bo-tai-lieu-chinh-sach-An-sinh-Hoa-Khanh/HG01-Ho-tro-tien-dien-ho-ngheo.docx) |

Nếu nhập đủ cả trường đính kèm, tải đúng file ở cột **Văn bản chính sách** bằng tài khoản Cán bộ an sinh. **Người phê duyệt** và **Thời điểm phê duyệt** do hệ thống ghi khi Lãnh đạo đổi trạng thái sang **Đang hiệu lực**. Tệp ở phiên bản chính sách và tài liệu lập chỉ mục trong RAG là hai thao tác riêng.

### 5.3. Tạo 6 quy tắc trong phiên bản đang nháp

Nhập mỗi hàng thành một quy tắc. Trong **Phiên bản chính sách**, chọn đúng `PV-…` vừa tạo theo mã chính sách. Dùng **Tên điều kiện** và **Mã điều kiện** dưới đây để tìm lại khi đối chiếu kết quả.

| Hỗ trợ cho | Phiên bản của chính sách | Mã điều kiện | Tên điều kiện | Nhóm cư dân hoặc Nhóm hộ gia đình | Cách so sánh tuổi | Tuổi | Đến tuổi | Diện hộ được xét | Tổ dân phố | Khi thiếu dữ liệu | Thứ tự kiểm tra | Bắt buộc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| Công dân | `CN01` | `QT-CN01-01` | Giới hạn địa bàn thử nghiệm diện khuyết tật | Để trống | Để trống | Ẩn | Ẩn | Để trống | Chơn Tâm 1, Chơn Tâm 2 | Cần xác minh | 10 | Tích |
| Công dân | `CN03` | `QT-CN03-01` | Tuổi từ 70 trở lên | Để trống | Từ tuổi trở lên | 70 | Ẩn | Để trống | Để trống | Cần xác minh | 10 | Tích |
| Công dân | `CN07` | `QT-CN07-01` | Thuộc hộ nghèo trong địa bàn thử nghiệm học tập | Để trống | Để trống | Ẩn | Ẩn | Hộ nghèo | Chơn Tâm 2, Đà Sơn 1 | Cần xác minh | 10 | Tích |
| Hộ gia đình | `HG04` | `QT-HG04-01` | Có xác nhận nhà hư hỏng nặng | HG04 · Nhà hư hỏng nặng cần sửa | Ẩn | Ẩn | Ẩn | Để trống | Chơn Tâm 2, Đà Sơn 1, Đà Sơn 2 | Cần xác minh | 10 | Tích |
| Hộ gia đình | `HG05` | `QT-HG05-01` | Có xác nhận thuộc quyết định di dời | HG05 · Thuộc quyết định di dời khẩn cấp | Ẩn | Ẩn | Ẩn | Để trống | Đà Sơn 1, Hòa Mỹ 1, Hòa Mỹ 2 | Cần xác minh | 10 | Tích |
| Hộ gia đình | `HG01` | `QT-HG01-01` | Hộ nghèo tại ngày chốt | Để trống | Ẩn | Ẩn | Ẩn | Hộ nghèo | Để trống | Cần xác minh | 10 | Tích |

| Mã điều kiện | Giải thích |
| --- | --- |
| `QT-CN01-01` | Xét trong hai tổ được chọn. Mức độ khuyết tật được đối chiếu ở nhóm bắt buộc chọn trên chương trình. |
| `QT-CN03-01` | Tính tuổi tròn tại ngày chốt. Nhóm của chương trình lưu căn cứ cho từng nhánh tuổi và chế độ đang hưởng. |
| `QT-CN07-01` | Đối chiếu kỳ hộ nghèo của hộ liên kết và phạm vi thử nghiệm. Việc đang học được xác minh theo nhóm của chương trình. |
| `QT-HG04-01` | Nhóm đã xác minh bao gồm mức hư hỏng, khả năng ở, diện hộ hoặc hoàn cảnh khó khăn và nguyên nhân. |
| `QT-HG05-01` | Nhóm đã xác minh dựa trên quyết định di dời và phạm vi địa chỉ. |
| `QT-HG01-01` | Dùng kỳ phân loại Hộ nghèo còn hiệu lực tại ngày chốt. |

Với **CN01, CN03, CN07**, nhóm bắt buộc được chọn trên **Chương trình hỗ trợ**. Với **HG04, HG05**, chọn nhóm trong **Quy tắc xét duyệt**. **HG01** xét bằng diện hộ. Lưu đủ sáu quy tắc rồi đăng nhập Lãnh đạo, mở từng phiên bản, đổi trạng thái **Đang hiệu lực** và **Lưu**.

### 5.4. Cách sáu quy tắc phản ánh tài liệu

| Mã | Hệ thống kiểm tra trực tiếp | Người xác minh đối chiếu và ghi vào căn cứ |
| --- | --- | --- |
| CN01 | Nhóm CN01 còn hiệu lực và phạm vi của đợt thử nghiệm | Giấy xác nhận mức độ nặng hoặc đặc biệt nặng, nhóm tuổi để chọn tiền đề xuất |
| CN03 | Tuổi tròn từ 70 trở lên và nhóm CN03 còn hiệu lực | Quốc tịch, đề nghị, tình trạng lương hưu hoặc trợ cấp BHXH hằng tháng, kể cả nhánh mức đang hưởng thấp hơn mức trợ cấp theo tài liệu. Với 70–74 tuổi, kiểm tra hộ nghèo hoặc cận nghèo. Với từ 75 tuổi, áp dụng nhánh tuổi tương ứng |
| CN07 | Nhóm CN07 còn hiệu lực, hộ liên kết là hộ nghèo tại ngày chốt và phạm vi của đợt thử nghiệm | Cơ sở giáo dục, học thực tế, cha/mẹ hoặc ông/bà làm căn cứ và sự khớp với hộ liên kết |
| HG04 | Nhóm HG04 còn hiệu lực và phạm vi của đợt thử nghiệm | Nguyên nhân, hộ nghèo/cận nghèo hoặc hoàn cảnh khó khăn, hư hỏng nặng và tình trạng không ở được |
| HG05 | Nhóm HG05 còn hiệu lực và phạm vi của đợt thử nghiệm | Quyết định di dời khẩn cấp, thời điểm hiệu lực và phạm vi địa chỉ |
| HG01 | Kỳ hộ nghèo còn hiệu lực | Quyết định hoặc danh sách công nhận hộ nghèo của kỳ. Giá và cách tính tiền điện được đối chiếu ngoài quy tắc |

CN03 dùng một chương trình với nhóm có căn cứ cho cả hai nhánh tuổi. Để ô **Diện hộ được xét** trống trong quy tắc chung, vì bộ lọc đó sẽ áp dụng cho mọi công dân của chương trình. Cách này cũng giúp HG04 giữ được trường hợp có hoàn cảnh khó khăn đã được xác minh. Với HG05, hồ sơ H08 dùng để quan sát trường hợp ngoài diện nghèo nhưng thuộc quyết định di dời.

## 6. Chương trình hỗ trợ và rà soát lần 1

Cán bộ an sinh mở **Chương trình hỗ trợ**. Tạo sáu bản ghi, dùng đúng phiên bản đã có hiệu lực của từng chính sách.

| Mã chương trình | Tên chương trình | Đối tượng nhận hỗ trợ | Nhóm đối tượng chính sách | Nhóm hộ tương thích dữ liệu cũ | Phiên bản của chính sách | Hình thức hỗ trợ | Mức hỗ trợ nhập form (đồng) | Ngân sách dự kiến (đồng) |
| --- | --- | --- | --- | --- | --- | --- | ---: | ---: |
| `CT-CN01` | Tháng 12/2026 · Khuyết tật đã đối chiếu | Công dân | CN01 · Khuyết tật nặng hoặc đặc biệt nặng | Ẩn | `CN01` | Hỗ trợ tiền | `810000` | `2160000` |
| `CT-CN03` | Tháng 12/2026 · Hưu trí xã hội | Công dân | CN03 · Đủ căn cứ hưu trí xã hội | Ẩn | `CN03` | Hỗ trợ tiền | `540000` | `1080000` |
| `CT-CN07` | Tháng 12/2026 · Hỗ trợ chi phí học tập | Công dân | CN07 · Có xác nhận đang học | Ẩn | `CN07` | Hỗ trợ tiền | `150000` | `300000` |
| `CT-HG04` | Đợt tháng 12/2026 · Sửa nhà hư hỏng nặng | Hộ gia đình | Ẩn | Để trống | `HG04` | Hỗ trợ tiền | `20000000` | `40000000` |
| `CT-HG05` | Đợt tháng 12/2026 · Di dời nhà ở khẩn cấp | Hộ gia đình | Ẩn | Để trống | `HG05` | Hỗ trợ tiền | `30000000` | `60000000` |
| `CT-HG01` | Quý IV/2026 · Hỗ trợ tiền điện hộ nghèo | Hộ gia đình | Ẩn | Để trống | `HG01` | Hỗ trợ tiền | `180000` | `720000` |

| Trường còn lại | Giá trị áp dụng cho cả sáu chương trình |
| --- | --- |
| Mô tả | Dùng **Nội dung chính sách** cùng mã ở mục 5.1 |
| Ngày bắt đầu | **01/12/2026** |
| Ngày kết thúc | **31/12/2026** |
| Ngày chốt xét hưởng | **10/12/2026** |
| Đang triển khai | Tích |
| Đã lưu trữ | Bỏ tích |
| Trạng thái rà soát | Hệ thống điền. Sau khi lưu là **Chưa rà soát** |

**Chạy rà soát hàng loạt** cho từng chương trình, lưu mã `ER-…`. Khi xuất hiện cảnh báo, mở **Xem hồ sơ cần xác minh** rồi bấm **Tiếp tục rà soát** để có kết quả lần 1. Bảng đếm mong đợi có ở mục 8.

Ngày chốt là mốc cố định của bài. Dùng **Gửi yêu cầu xác minh** từ kết quả lần 1 để hồ sơ xác minh nhận đúng ngày `10/12/2026`, kể cả khi bạn thao tác vào ngày khác. Nếu cần đổi ngày chốt để dựng một bộ mẫu khác, cập nhật đồng bộ tuổi, kỳ phân loại, hiệu lực nhóm, phiên bản và thời hạn chương trình trước lần chạy đầu.

## 7. Nhập dữ liệu xác minh

### 7.1. Cán bộ an sinh gửi yêu cầu xác minh nhóm

Tại **Lần rà soát** của đúng chương trình → **Cần xác minh** → tìm mã hộ hoặc mã công dân → **Xem căn cứ → Gửi yêu cầu xác minh**. Mỗi dòng trong bảng là một yêu cầu.

| Trường trong hộp thoại | Giá trị |
| --- | --- |
| Nội dung cần xác minh | **Nhóm đối tượng** |
| Nhóm đối tượng | Nhóm mẫu cùng mã chương trình. Tra tên và mã nhóm ở mục 4.1 |
| Vấn đề cần đối chiếu | Dùng cột **Yêu cầu của Cán bộ** ở bảng dưới |
| Ngày dữ liệu, Loại đối tượng, hộ hoặc công dân, Kết quả rà soát gốc, Cán bộ yêu cầu, Thời điểm yêu cầu | Hệ thống lấy từ kết quả và phiên đăng nhập |
| Nút gửi | **Gửi vào hàng đợi**. Ghi mã thực tế `VC-…` cạnh mã minh chứng |

| Chương trình | Hồ sơ mẫu | Mã minh chứng giả lập | Yêu cầu của Cán bộ |
| --- | --- | --- | --- |
| `CN01` | `C01` | `KT-01` | Đối chiếu giấy xác nhận mức độ khuyết tật của C01. |
| `CN01` | `C07` | `KT-07` | Đối chiếu mức độ khuyết tật trên kết quả đánh giá của C07. |
| `CN01` | `C12` | `KT-12` | Kiểm tra giấy xác nhận mức độ khuyết tật và tuổi của C12. |
| `CN01` | `C06` | `KT-06` | Kiểm tra hồ sơ mức độ khuyết tật của C06. |
| `CN03` | `C03` | `HT-03` | Kiểm tra quốc tịch, đề nghị hưởng, tuổi và dữ liệu lương hưu/BHXH của C03. |
| `CN03` | `C05` | `HT-05` | Kiểm tra tuổi, chế độ đang hưởng, đề nghị và kỳ phân loại hộ của C05. |
| `CN03` | `C09` | `HT-09` | Đối chiếu điều kiện diện hộ của C09 thuộc nhánh tuổi 70–74. |
| `CN03` | `C28` | `HT-28` | Kiểm tra người tròn 75 tuổi tại ngày chốt và chế độ đang hưởng. |
| `CN07` | `C12` | `HTAP-12` | Xác minh C12 có học thực tế trong tháng 12/2026 hay không. |
| `CN07` | `C15` | `HTAP-15` | Đối chiếu tình trạng học, cơ sở giáo dục và người chăm sóc của C15. |
| `CN07` | `C18` | `HTAP-18` | Đối chiếu tình trạng học của C18. Đề nghị xử lý riêng kỳ phân loại H06. |
| `HG04` | `H04` | `SN-04` | Kiểm tra mức thiệt hại, khả năng ở và diện hộ sau sự kiện giả lập ngày 03/12. |
| `HG04` | `H07` | `SN-07` | Đối chiếu hiện trạng nhà sau sự kiện giả lập và phân loại hộ. |
| `HG04` | `H05` | `SN-05` | Xác minh nhà H05 có hư hỏng đến mức không ở được hay không. |
| `HG04` | `H06` | `SN-06` | Đối chiếu ảnh hiện trạng nhà H06 và đề nghị có biên bản đánh giá mức độ. |
| `HG05` | `H06` | `DD-06` | Kiểm tra hồ sơ và phạm vi quyết định di dời đối với H06. |
| `HG05` | `H08` | `DD-08` | Kiểm tra địa chỉ H08 trong quyết định di dời khẩn cấp do nguy cơ ngập. |
| `HG05` | `H09` | `DD-09` | Đối chiếu địa chỉ H09 với danh sách phạm vi di dời. |
| `HG05` | `H10` | `DD-10` | Kiểm tra tin báo về nguy cơ phải di dời tại H10. |

**Nếu muốn thử nút Gửi xác minh nhóm trên form Hộ gia đình hoặc Công dân** thì hộp thoại có thêm **Hiệu lực từ**, **Hiệu lực đến**, **Tệp minh chứng** và ô **Lý do và nội dung cần đối chiếu**. Nội dung dùng cùng bảng trên, ngày hiệu lực đề xuất phải bao gồm ngày gửi. Nếu ngày gửi là **10/12/2026**, dùng **01/12/2026–31/12/2026**, riêng hai quyết định HG05 xác nhận từ **08/12/2026**. Tệp minh chứng nếu dùng là `<mã>-YC.txt` tải riêng tư. Đối tượng, mã hồ sơ và trạng thái do hệ thống hiển thị. Để kết quả phủ định được dùng cho ngày chốt cố định, thực hiện yêu cầu từ **Kết quả rà soát** như luồng chính ở trên. Chọn một đường gửi cho mỗi dòng.

### 7.2. Người xác minh nhận và kết luận

Mở **Hàng đợi xác minh**, tìm theo mã `VC-…`, bấm **Nhận xác minh → Ghi kết luận xác minh**. Trong form, **Nhóm được xác minh từ ngày / đến ngày** dùng khoảng trong bảng khi kết luận dương tính. Với hai kết luận còn lại, bỏ trống khoảng ngày trong hộp thoại. **Tệp minh chứng riêng tư** có thể dùng `<mã>-KL.txt` theo Phụ lục A hoặc để trống. Bấm **Lưu kết luận**.

| Mã minh chứng | Đối tượng | Kết luận chọn trên form | Nhóm được xác minh từ ngày | Nhóm được xác minh đến ngày | Nội dung kết luận | Căn cứ xác minh |
| --- | --- | --- | --- | --- | --- | --- |
| `KT-01` | `C01` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C01 là người trưởng thành, hồ sơ xác nhận khuyết tật nặng, còn hiệu lực tại ngày chốt. | Giấy xác nhận giả lập KT-01, đối chiếu ngày sinh và hộ H01. |
| `KT-07` | `C07` | Xác nhận không thuộc / không đúng | Để trống | Để trống | Kết quả xác định khuyết tật nhẹ. Không thuộc nhóm nặng hoặc đặc biệt nặng. | Biên bản đánh giá giả lập KT-07, ghi mức độ nhẹ. |
| `KT-12` | `C12` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C12 đủ 12 tuổi tại ngày chốt, hồ sơ xác nhận khuyết tật đặc biệt nặng. | Giấy xác nhận giả lập KT-12 và hồ sơ ngày sinh 24/11/2014. |
| `KT-06` | `C06` | Chưa đủ căn cứ | Để trống | Để trống | Hồ sơ có đề nghị hỗ trợ, còn thiếu giấy xác nhận mức độ. | Phiếu tiếp nhận giả lập KT-06 và danh sách giấy tờ còn thiếu. |
| `HT-03` | `C03` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C03 là công dân Việt Nam, 78 tuổi, có đề nghị và theo dữ liệu mẫu không hưởng lương hưu hoặc trợ cấp BHXH hằng tháng. | Tờ khai và bản đối chiếu chế độ giả lập HT-03. |
| `HT-05` | `C05` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C05 72 tuổi, thuộc hộ H02 cận nghèo tại ngày chốt, là công dân Việt Nam, có đề nghị và không hưởng lương hưu hoặc trợ cấp BHXH hằng tháng trong dữ liệu mẫu. | Tờ khai và bản tra cứu giả lập HT-05, kỳ phân loại H02 theo PL-H02. |
| `HT-09` | `C09` | Xác nhận không thuộc / không đúng | Để trống | Để trống | C09 73 tuổi. Kỳ phân loại còn hiệu lực của H03 ghi ngoài diện hộ nghèo và cận nghèo. | Bản đối chiếu giả lập HT-09 và kỳ phân loại PL-H03. |
| `HT-28` | `C28` | Chưa đủ căn cứ | Để trống | Để trống | C28 đủ 75 tuổi, có đề nghị. Chưa có bản đối chiếu lương hưu hoặc trợ cấp BHXH. | Tờ khai giả lập HT-28, mục đối chiếu chế độ để trống. |
| `HTAP-12` | `C12` | Xác nhận không thuộc / không đúng | Để trống | Để trống | Cơ sở giáo dục xác nhận C12 tạm nghỉ cả tháng 12, không có thời gian học thực tế trong kỳ mẫu. | Xác nhận giả lập HTAP-12 của Trường THCS Hoa Giấy. |
| `HTAP-15` | `C15` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C15 đang học lớp 9 tại Trường THCS Trúc Xanh trong tháng 12. Cha mẹ và C15 cùng thuộc H05, hồ sơ có đề nghị. | Xác nhận học thực tế và đơn giả lập HTAP-15. |
| `HTAP-18` | `C18` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | C18 đang học lớp 11 tại Trường THPT Trúc Xanh trong tháng 12. Cha mẹ và C18 cùng thuộc H06, hồ sơ có đề nghị. | Xác nhận học thực tế và đơn giả lập HTAP-18. Diện hộ dùng hồ sơ phân loại riêng. |
| `SN-04` | `H04` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | H04 thuộc diện nghèo. Nhà hư hỏng nặng sau sự kiện giả lập, biên bản ghi không ở được và cần sửa. | Biên bản giả lập SN-04 ngày 05/12/2026 và kỳ phân loại PL-H04. |
| `SN-07` | `H07` | Xác nhận có căn cứ | 01/12/2026 | 31/12/2026 | H07 thuộc diện cận nghèo. Nhà hư hỏng nặng và không ở được. Hồ sơ có phương án sửa chữa. | Biên bản giả lập SN-07 ngày 06/12/2026 và kỳ phân loại PL-H07. |
| `SN-05` | `H05` | Xác nhận không thuộc / không đúng | Để trống | Để trống | Nhà chỉ hỏng một phần mái và vẫn ở được. Không thuộc nhóm sửa nhà hư hỏng nặng của chương trình. | Biên bản kiểm tra nhà giả lập SN-05 ngày 05/12/2026. |
| `SN-06` | `H06` | Chưa đủ căn cứ | Để trống | Để trống | Chưa có kết luận nhà không ở được. Tệp ảnh mô phỏng chưa đủ căn cứ xác nhận nhóm. | Phiếu tiếp nhận giả lập SN-06, thiếu biên bản đánh giá. |
| `DD-06` | `H06` | Xác nhận có căn cứ | 08/12/2026 | 31/12/2026 | H06 có tên và đúng địa chỉ trong danh sách di dời khẩn cấp do nguy cơ sạt lở, hiệu lực từ 08/12/2026. | Quyết định và phụ lục giả lập DD-06. |
| `DD-08` | `H08` | Xác nhận có căn cứ | 08/12/2026 | 31/12/2026 | H08 ngoài diện nghèo/cận nghèo nhưng có địa chỉ trong danh sách phải di dời. Quyết định hiệu lực từ 08/12/2026. | Quyết định và phụ lục giả lập DD-08. |
| `DD-09` | `H09` | Xác nhận không thuộc / không đúng | Để trống | Để trống | H09 không có trong phụ lục địa chỉ thuộc quyết định di dời tại ngày chốt. | Biên bản đối chiếu phạm vi giả lập DD-09. |
| `DD-10` | `H10` | Chưa đủ căn cứ | Để trống | Để trống | Chưa có quyết định di dời hoặc phụ lục xác định địa chỉ của H10. | Phiếu thông tin giả lập DD-10. |

Ngày nhận, Người nhận xác minh, Người kết luận, Thời điểm kết luận và trạng thái do hệ thống ghi. Khi chọn **Xác nhận có căn cứ**, mở lại hộ/công dân để kiểm tra **Nhóm đối tượng chính sách** có bản gán. Mã `TGA-…`, đối tượng, nhóm, hồ sơ xác minh, hiệu lực, tệp minh chứng, trạng thái và lý do hủy nếu có nằm trên bản gán. Hệ thống tạo bản gán từ kết luận, bạn kiểm tra bản ghi này tại hồ sơ đối tượng.

Với **Xác nhận không thuộc / không đúng**, lần rà soát tiếp theo cùng ngày chốt dùng kết luận để ghi **Không đủ điều kiện** nếu nhóm đó là điều kiện bắt buộc. Với **Chưa đủ căn cứ**, không có bản gán mới và đối tượng còn **Cần xác minh** nếu các điều kiện khác không thất bại.

### 7.3. Xác minh kỳ phân loại H06

Trong lần rà soát đầu của **HG01**, mở dòng `H06` **Cần xác minh** → **Xem căn cứ → Gửi yêu cầu xác minh**. Chọn **Phân loại hộ** và điền nội dung bên dưới. Chỉ gửi một yêu cầu phân loại cho H06. Kỳ đã ghi dùng được cho cả kết quả HG01 của H06 và điều kiện hộ nghèo của C18 trong CN07.

| Ô nhập trong giao diện | Giá trị |
| --- | --- |
| Nội dung cần xác minh | Phân loại hộ |
| Vấn đề cần đối chiếu / Nội dung cần đối chiếu | `Đối chiếu diện hộ của H06 tại 10/12/2026. Thu nhập lưu 1.500.000 đồng/người/tháng, cần xác minh đủ chỉ số và kỳ phân loại dùng cho HG01 và CN07.` |
| Bộ chuẩn | **Chuẩn quốc gia 2022–2025 (đô thị)**, dùng cấu hình có sẵn của app cho phiếu mẫu năm 2026 |
| Kỳ phân loại | `2026` |
| Ngày dữ liệu | Hệ thống điền **10/12/2026** từ kết quả. Nếu mở phiếu trực tiếp từ hộ, nhập ngày này |
| Tệp minh chứng | `PL-H06-YC.txt` nếu dùng, tải riêng tư. Có thể để trống và dùng nội dung yêu cầu đã nhập |
| Thu nhập | Đọc từ hồ sơ hộ, **1.500.000 đồng**. Khi nhập phiếu, kiểm tra giá trị trong phần xem gợi ý |

| Chỉ số | Chọn |
| --- | --- |
| Việc làm | Thiếu |
| Người phụ thuộc | Không thiếu |
| Dinh dưỡng | Không thiếu |
| Bảo hiểm y tế | Thiếu |
| Trình độ giáo dục của người lớn | Không thiếu |
| Tình trạng đi học của trẻ em | Không thiếu |
| Chất lượng nhà ở | Thiếu |
| Diện tích nhà ở bình quân | Thiếu |
| Nguồn nước sinh hoạt | Không thiếu |
| Nhà tiêu hợp vệ sinh | Không thiếu |
| Sử dụng dịch vụ viễn thông | Không thiếu |
| Phương tiện tiếp cận thông tin | Không thiếu |

Bấm **Xem gợi ý phân loại**, kiểm tra **thiếu 4/12 chỉ số** và gợi ý **Hộ nghèo**, rồi bấm **Gửi xác minh phân loại**. Đây là gợi ý của bộ chuẩn trong app với dữ liệu mẫu.

| Người thực hiện | Trường | Giá trị |
| --- | --- | --- |
| Người xác minh | Kết luận | Xác nhận có căn cứ |
| Người xác minh | Phân loại đã xác minh | Hộ nghèo |
| Người xác minh | Nội dung kết luận | `H06 có thu nhập 1.500.000 đồng/người/tháng và thiếu 4/12 chỉ số theo phiếu mẫu. Xác nhận diện Hộ nghèo cho kỳ 2026 theo quyết định giả lập.` |
| Người xác minh | Căn cứ xác minh | `Biên bản đối chiếu giả lập PL-H06. Đã kiểm tra phiếu, ngày dữ liệu 10/12/2026 và quyết định mẫu.` |
| Người xác minh | Tệp minh chứng riêng tư | `PL-H06-KL.txt` nếu dùng hoặc để trống |
| Cán bộ an sinh | Hộ gia đình, Hồ sơ xác minh, Phân loại, Kỳ phân loại, Bộ chuẩn đã đối chiếu, Căn cứ | Sau khi lưu kết luận, mở `VC-…` → **Ghi nhận kỳ phân loại**. Hệ thống điền H06, mã `VC-…`, **Hộ nghèo**, **2026**, bộ chuẩn và căn cứ |
| Cán bộ an sinh | Hiệu lực từ | 01/01/2026 theo kỳ đã ghi trong quyết định giả lập |
| Cán bộ an sinh | Hiệu lực đến | 31/12/2026 |
| Cán bộ an sinh | Tệp minh chứng | Có thể tải `PL-H06.txt` theo Phụ lục A |
| Cán bộ an sinh | Ghi chú | `Kỳ phân loại mẫu đã đối chiếu. Dùng cho chương trình HG01 của H06 và CN07 của C18.` |

Bấm **Lưu** kỳ phân loại, ghi mã `HC-…` và kiểm tra trong **Lịch sử phân loại hộ**. Phần bản sao đánh giá và lịch sử thao tác được hệ thống ghi từ phiếu đã gửi và kết luận.

## 8. Rà soát lại và đối chiếu kết quả

Sau khi lưu các kết luận và kỳ phân loại H06, mở lại từng chương trình, bấm **Chạy rà soát hàng loạt** và lưu mã `ER-…` mới. Mỗi lần rà soát chỉ xét loại đối tượng đã chọn, gồm 30 công dân hoặc 10 hộ chưa lưu trữ. Mở **Kết quả rà soát** để mở rộng từng lần. Khi cần thao tác, bấm **Mở lần rà soát**.

Trong bảng dưới, ba số theo thứ tự **Đủ điều kiện / Không đủ điều kiện / Cần xác minh**. Con số áp dụng khi site chỉ có dữ liệu của bài, và tất cả yêu cầu trong mục 7 đã được xử lý đúng.

| Chương trình | Lần 1 | Lần 2 | Đủ điều kiện ở lần 2 | Dòng nên mở để giải thích |
| --- | --- | --- | --- | --- |
| CN01 | **0 / 18 / 12** | **2 / 19 / 9** | C01, C12 | C07 có kết luận khuyết tật nhẹ. C06 thiếu giấy xác nhận mức độ |
| CN03 | **0 / 26 / 4** | **2 / 27 / 1** | C03, C05 | C09 có phân loại hộ ngoài diện cho nhánh tuổi. C28 đủ 75 tuổi, thiếu đối chiếu chế độ. C29 chưa đủ 70 tuổi |
| CN07 | **0 / 21 / 9** | **2 / 22 / 6** | C15, C18 | C12 không học trong kỳ mẫu. C18 đạt sau khi nhóm đang học và kỳ hộ nghèo H06 cùng có hiệu lực |
| HG04 | **0 / 5 / 5** | **2 / 6 / 2** | H04, H07 | H05 nhà còn ở được. H06 thiếu biên bản đủ căn cứ. H03 còn thiếu dữ liệu về nhóm |
| HG05 | **0 / 5 / 5** | **2 / 6 / 2** | H06, H08 | H08 ngoài diện nghèo nhưng thuộc quyết định. H09 ngoài danh sách. H10 thiếu quyết định hoặc phụ lục |
| HG01 | **3 / 5 / 2** | **4 / 5 / 1** | H01, H04, H05, H06 | H06 được ghi kỳ mới. H10 có kỳ cũ đã hết hiệu lực |

Kết quả lần đầu vẫn mở được để đối chiếu. Những người và hộ chưa gửi xác minh nhóm có thể còn **Cần xác minh** nếu thuộc phạm vi chương trình và chưa có điều kiện bắt buộc nào thất bại. Chọn đối tượng trong cột **Đủ điều kiện** để lập đợt thử nghiệm.

## 9. Lập đợt, phê duyệt và xác nhận chi

### 9.1. Cán bộ an sinh lập sáu đợt từ kết quả lần 2

Mỗi chương trình lập một đợt. Tích đủ đối tượng trong bảng mục 8 → **Lập đợt trình**. Đối chiếu **Chương trình hỗ trợ**, **Lần rà soát** và **Danh sách đối tượng** đã điền. Mã `AB-…`, trạng thái **Bản nháp**, số đối tượng và tổng kinh phí do hệ thống tổng hợp.

| Chương trình | Đối tượng | Số tiền đề xuất nhập theo dòng (đồng) | Ghi chú |
| --- | --- | ---: | --- |
| `CN01` | `C01` | `810000` | Giấy xác nhận mức độ nặng, người trưởng thành. |
| `CN01` | `C12` | `1350000` | Khuyết tật đặc biệt nặng, đối tượng trẻ em. |
| `CN03` | `C03` | `540000` | Nhánh từ 75 tuổi, đối chiếu đủ dữ liệu mẫu. |
| `CN03` | `C05` | `540000` | Nhánh 70–74 tuổi và thuộc hộ cận nghèo. |
| `CN07` | `C15` | `150000` | Một tháng học thực tế trong kịch bản. |
| `CN07` | `C18` | `150000` | Một tháng học thực tế, kỳ hộ nghèo H06 đã ghi nhận. |
| `HG04` | `H04` | `20000000` | Biên bản đề xuất sửa nhà H04. |
| `HG04` | `H07` | `20000000` | Biên bản đề xuất sửa nhà H07. |
| `HG05` | `H06` | `30000000` | Phạm vi quyết định di dời H06. |
| `HG05` | `H08` | `30000000` | Phạm vi quyết định di dời H08. |
| `HG01` | `H01` | `180000` | Mức giả lập chi một quý. |
| `HG01` | `H04` | `180000` | Mức giả lập chi một quý. |
| `HG01` | `H05` | `180000` | Mức giả lập chi một quý. |
| `HG01` | `H06` | `180000` | Mức giả lập chi một quý. |

| Cột khác trong bảng đối tượng | Giá trị |
| --- | --- |
| Loại đối tượng, Hộ gia đình hoặc Công dân, Kết quả rà soát | Hệ thống điền theo dòng đã chọn. Loại liên kết còn lại trống |
| Hiện vật đề xuất và Số lượng | Để trống hoặc giữ 0 ở trường số theo form. Cả sáu chương trình dùng **Hỗ trợ tiền** |
| Chọn/loại | **Được chọn** |
| Lý do thay đổi | Để trống nếu giữ số tiền hệ thống điền. Khi sửa C12 từ `810000` thành `1350000`, nhập `Điều chỉnh theo kết luận KT-12, nhóm trẻ em khuyết tật đặc biệt nặng trong kịch bản.` |
| Người sửa gần nhất, Thời điểm sửa | Hệ thống ghi khi sửa |

**Lưu → Trình lãnh đạo**. Hệ thống ghi Cán bộ trình, Thời điểm trình và trạng thái **Đã trình lãnh đạo**. Để thử chống trùng, mở một lần rà soát mới của chương trình đã trình và kiểm tra dòng đã trình hiện mã `AB-…` liên quan. Giữ sáu đợt chính cho kết quả kiểm tra cuối.

### 9.2. Lãnh đạo và tài chính

| Màn hình | Trường hoặc thao tác | Giá trị |
| --- | --- | --- |
| Đợt trình duyệt | Ý kiến quyết định | `Đồng ý chi theo đợt <mã AB> của chương trình <mã chương trình> sau đối chiếu danh sách và số tiền đề xuất.` |
| Đợt trình duyệt | Quyết định | **Phê duyệt đợt → Xác nhận**. Hệ thống ghi Người quyết định, Thời điểm quyết định và trạng thái **Đã phê duyệt** |
| Khoản chi | Loại đối tượng, Hộ gia đình hoặc Công dân, Đợt phê duyệt, Kết quả rà soát, Loại hỗ trợ, Số tiền, Hiện vật, Số lượng | Khoản chi được tạo từ dòng đã duyệt. Đối chiếu với bảng số tiền ở trên. Hiện vật để trống và số lượng trống hoặc 0 |
| Khoản chi | Ghi chú xác nhận chi | `Đã chi khoản <mã chương trình> cho <ký hiệu đối tượng>, số tiền <số tiền> đồng. Đã đối chiếu biên nhận mẫu BN-<mã chính sách>-<ký hiệu đối tượng>.` |
| Khoản chi | Tệp biên nhận | Có thể tải `BN-<mã chính sách>-<ký hiệu đối tượng>.txt` theo Phụ lục A, hoặc để trống |
| Khoản chi | Xác nhận | **Xác nhận đã chi → Xác nhận**. Trạng thái đổi từ **Chờ chi** sang **Đã chi**. Hệ thống ghi Người xác nhận và Thời điểm chi trả |

Kiểm tra **Báo cáo tài chính** sau khi xử lý đủ 14 dòng. Cả sáu chương trình có tổng đã duyệt **104.260.000 đồng**. Nếu đã xác nhận tất cả khoản, **Đã chi** bằng **104.260.000 đồng** và **Chờ chi** bằng **0 đồng**. Đây là chi trả mô phỏng, dùng để kiểm tra quy trình ghi nhận và báo cáo.

## 10. Nạp 6 tài liệu vào RAG

Dùng Lãnh đạo phường hoặc quản trị viên. Mở **Tài liệu RAG → Nạp tài liệu** và chọn đúng file Word ở mục 5.2. Nạp mỗi file một lần.

| Danh mục | Tệp cần nạp |
| --- | --- |
| Chính sách cá nhân | CN01, CN03, CN07 |
| Chính sách hộ gia đình | HG04, HG05, HG01 |

Kiểm tra 6 tài liệu **Sẵn sàng**, mở xem thử một file Word, rồi tra theo mã chính sách. Ví dụ `Theo tài liệu CN03, cần đối chiếu thêm thông tin gì với nhóm 70 đến dưới 75 tuổi?` Hỏi riêng `Theo HG05, hồ sơ dùng căn cứ nào để xác định hộ thuộc phạm vi di dời?` và kiểm tra trích dẫn về đúng tài liệu.

## Phụ lục A · Dữ liệu cho các trường đính kèm

Bộ dữ liệu nằm trong một file Markdown. Nếu muốn điền các trường đính kèm trong toàn bộ luồng, lưu nội dung mẫu dưới dạng tệp UTF-8 với tên được chỉ định rồi tải riêng tư vào site. Với tệp của Cán bộ và Người xác minh, từng người tự tải tệp bằng tài khoản của mình.

| Tên tệp | Nội dung mẫu cần nhập |
| --- | --- |
| `PL-Hxx.txt` | Dòng đầu `MINH CHỨNG GIẢ LẬP – BỘ DỮ LIỆU MẪU`. Chép mã hộ, kỳ, diện hộ, ngày hiệu lực, căn cứ và ghi chú ở mục 4.2 hoặc 7.3. |
| `<mã>-YC.txt` | Dòng đầu `YÊU CẦU ĐỐI CHIẾU GIẢ LẬP`. Chép mã minh chứng, ký hiệu đối tượng, ngày dữ liệu 10/12/2026 và nội dung yêu cầu ở mục 7.1. |
| `<mã>-KL.txt` | Dòng đầu `KẾT LUẬN ĐỐI CHIẾU GIẢ LẬP`. Chép kết luận, nội dung, căn cứ và khoảng hiệu lực nếu có ở mục 7.2. |
| `PL-H06-YC.txt` | `PHIẾU GIẢ LẬP H06. Ngày 10/12/2026. Thu nhập 1.500.000 đồng/người/tháng. Thiếu việc làm, bảo hiểm y tế, chất lượng nhà ở và diện tích nhà ở bình quân. Tám chỉ số còn lại không thiếu.` |
| `PL-H06-KL.txt` | `BIÊN BẢN GIẢ LẬP H06. Xác nhận phiếu 10/12/2026, thiếu 4/12 chỉ số, diện Hộ nghèo kỳ 2026. Kỳ áp dụng 01/01/2026–31/12/2026.` |
| `BN-<mã chính sách>-<ký hiệu đối tượng>.txt` | Dòng đầu `BIÊN NHẬN MÔ PHỎNG`. Ghi mã chương trình, đối tượng, mã đợt phê duyệt, số tiền ở mục 9.1, ngày và người xác nhận trong phiên mẫu. |

## Phụ lục B · Kiểm tra sau khi hoàn tất

- [ ] 10 hộ, 30 công dân, mỗi hộ có đúng 3 người.
- [ ] 5 nhóm mới, 9 kỳ phân loại ban đầu và 1 kỳ H06 đi từ hồ sơ xác minh đến lịch sử phân loại.
- [ ] 19 hồ sơ xác minh nhóm đã kết luận, 10 bản gán nhóm được tự tạo, 1 hồ sơ xác minh phân loại.
- [ ] 6 chính sách, 6 phiên bản có hiệu lực, 6 quy tắc, 6 chương trình và 12 lần rà soát theo luồng chính.
- [ ] 6 đợt được phê duyệt, 14 khoản **Đã chi** và tổng chi mô phỏng 104.260.000 đồng.
- [ ] 6 tài liệu RAG sẵn sàng nếu làm mục 10.

| Chính sách | Mã phiên bản | Mã lần 1 | Mã lần 2 | Mã đợt | Mã khoản chi |
| --- | --- | --- | --- | --- | --- |
| `CN01` | PV-… | ER-… | ER-… | AB-… | DIS-… |
| `CN03` | PV-… | ER-… | ER-… | AB-… | DIS-… |
| `CN07` | PV-… | ER-… | ER-… | AB-… | DIS-… |
| `HG04` | PV-… | ER-… | ER-… | AB-… | DIS-… |
| `HG05` | PV-… | ER-… | ER-… | AB-… | DIS-… |
| `HG01` | PV-… | ER-… | ER-… | AB-… | DIS-… |

Nếu cần đối chiếu vị trí menu và nút của từng vai trò, mở [hướng dẫn luồng chính sách đến chi trả](HUONG_DAN_AP_DUNG_CHINH_SACH_VA_CHUONG_TRINH.md).
