# Luồng rà soát hỗ trợ hàng loạt

Ứng dụng chạy trên ERPNext/Frappe và MariaDB. Các DocType và quy tắc trong mã nguồn được tạo khi chạy `bench --site <site> migrate`. Mỗi máy dùng dữ liệu riêng; không chép thư mục `sites` hoặc cơ sở dữ liệu vào Git.

## Chuẩn bị dữ liệu

1. Tạo **Household** và **Citizen**. Gắn công dân vào hộ. Với chủ hộ, chọn quan hệ `Head` để tên chủ hộ được đồng bộ.
2. Với chương trình hộ nghèo/cận nghèo, dùng **Kiểm tra phân loại hộ** để xem gợi ý và gửi Reviewer nhận xác minh. Sau khi có kết luận xác nhận, Officer ghi nhận kỳ chính thức bao phủ ngày chốt. Xem [bước phân loại trong kịch bản đầy đủ](HUONG_DAN_DEMO_VA_TEST_TOAN_BO.md).
3. Chọn **Gửi xác minh nhóm** từ hồ sơ hộ hoặc công dân và chọn nhóm đúng loại. Reviewer vào **Hàng đợi xác minh**, nhận hồ sơ, ghi kết luận, căn cứ và khoảng hiệu lực. Hệ thống tự gán nhóm khi kết luận xác nhận có căn cứ. Mở bản gán từ hồ sơ xác minh hoặc tra theo mã `TGA` trong **Phân nhóm đối tượng**.
4. Tạo **Policy**, rồi **Policy Version** ở `DRAFT`. Tạo các **Policy Rule** trỏ vào phiên bản đó. Quy tắc có loại `CLASSIFICATION`, `TARGET_GROUP`, `RESIDENCY` hoặc `DUPLICATE`; kết quả có thể là đạt, không đạt hoặc cần xác minh khi thiếu dữ liệu. Lãnh đạo chuyển phiên bản sang `ACTIVE` sau khi kiểm tra căn cứ và khoảng hiệu lực. Phiên bản đã kích hoạt không được sửa nội dung/quy tắc.

## Chạy một vòng

1. Cán bộ tạo **Support Program**. Chọn **Đối tượng nhận hỗ trợ** `Household` hoặc `Citizen`. Với `Citizen`, chọn **Nhóm đối tượng chính sách**; với `Household`, có thể chọn nhóm hộ nghèo/cận nghèo. Chọn phiên bản chính sách `ACTIVE`, ngày chốt, hình thức hỗ trợ và mức hỗ trợ.
2. Trên chương trình, bấm **Chạy rà soát hàng loạt**. Hệ thống tạo **Eligibility Run** riêng cho lần chạy, xét tất cả hộ/công dân chưa lưu trữ, lưu đầu vào, từng điều kiện và lý do trong **Eligibility Result**. Kết quả `NEED_VERIFICATION` không được tự đưa vào đợt trình.
3. Với dòng **Cần xác minh**, Officer mở **Kết quả rà soát** và bấm **Gửi yêu cầu xác minh**. Reviewer nhận từ hàng đợi chung. Sau kết luận, Officer kiểm tra bản gán tự động, cập nhật địa bàn hoặc ghi nhận kỳ phân loại tùy nội dung. Rà soát lại để lấy kết quả mới. Lần trước giữ nguyên dữ liệu đã chụp. Kết luận xác nhận không thuộc nhóm có thể đổi điều kiện nhóm thành **Không đạt** ở lần tiếp theo nếu khớp đối tượng, nhóm và ngày chốt.
4. Mở lần rà soát, xem danh sách, chọn các dòng **Đủ điều kiện** rồi bấm **Lập đợt trình**. Trong **Approval Batch**, cán bộ có thể bỏ dòng hoặc điều chỉnh mức hỗ trợ kèm lý do; với hiện vật phải nhập tên và số lượng. Bấm **Trình lãnh đạo**.
5. Lãnh đạo mở đợt **Đã trình lãnh đạo**, đọc danh sách và lý do, rồi duyệt, từ chối hoặc trả lại kèm ý kiến. Người trình không tự duyệt đợt của mình. Khi duyệt, hệ thống tạo các **Disbursement** ở trạng thái **Chờ chi**.
6. Tài chính mở **Disbursement**, xác nhận khoản đã chi kèm ghi chú/chứng từ. **Báo cáo tài chính an sinh** thể hiện đã duyệt, đã chi, chờ chi và biểu đồ chi tiền theo tháng. Hỗ trợ hiện vật được đếm theo số khoản, không cộng vào số tiền.

**Lưu ý:** `Support Application` là luồng hồ sơ đơn lẻ cũ, vẫn có để dùng dữ liệu trước đây. Trạng thái `Paid` của hồ sơ cũ không được coi là chi tiền thực tế trong báo cáo mới khi chưa có **Disbursement**. Hệ thống hiện ghi nhận việc xác nhận chi, chưa kết nối ngân hàng hoặc đối soát tự động. Cán bộ phải xác minh hồ sơ và căn cứ trước khi phê duyệt.
