# Thiết kế giao diện

Mẫu Tổng quan đã duyệt là chuẩn cho hai trang đọc. Phân tích sin và Âm thanh tiếp tục dùng bố cục Prototype C. Giao diện ưu tiên tiếng Việt.

## Màu và chữ

| Vai trò | Giá trị |
| --- | --- |
| Khung graphite | #262626 |
| Điều khiển | #303030 |
| Đường phân cách | #494949 |
| Chữ chính / phụ | #F2EFE8 / #BDBBB5 |
| Nền cấu hình Sin / Âm thanh | #AEA699 |
| Nền bài viết / nền khối nhấn | #FAF1E7 / #F4E6D6 |
| Chữ bài viết / nhấn | #10353D / #D58B2A |
| Nền biểu đồ | #F5F2E7 |
| Trục / lưới | #504B42 / #8E8575 |
| Lý tưởng / jittered | #225570 / #87520C |
| Sai số / lý thuyết | #9B3E31 / #456249 |

Be Vietnam Pro dùng cho tiếng Việt, IBM Plex Mono cho trục và chỉ số kỹ thuật. Font tải từ tài sản cục bộ kèm giấy phép OFL. Tiêu đề giới thiệu 28 px, tiêu đề trang 26 px, đề mục bài viết 20 px, tiêu đề hàng chức năng 16 px, nội dung 13 px và chú thích 12 px. Dùng khoảng cách 8 px trong nhóm, 12–16 px giữa nhóm và khoảng 24–32 px ở lề chính. Nút chính trắng ngà, điều hướng tối giản, đường phân cách thay thế khung thẻ. Chú giải biểu đồ dùng chữ tối trên nền giấy, màu đi cùng ký hiệu mẫu hoặc kiểu nét. Hai đồ thị thời gian–tần số cùng thang màu khi so sánh A/B.

## Bố cục

- **Tổng quan** là trang cuộn nền kem theo mẫu đã duyệt. Thứ tự là giới thiệu với laptop, minh họa jitter, mục tiêu, ba hàng điều hướng và nút Khám phá jitter. Logo HCMUT và liên kết thông tin Nhóm 06 nằm ở chân trang.
- **Khám phá jitter** là bài viết cuộn về lấy mẫu, Δt, sai số biên độ, độ dốc, tần số và SNR. Các hình tĩnh trong `assets/education/` dùng cùng đường sin cho mẫu danh định và mẫu thực. Chú thích ghi rõ mức dịch thời gian được phóng đại. Hai nút cuối bài dẫn tới các trang phân tích.
- **Phân tích sin** dùng bố cục C, kết quả trên cấu hình bên phải. Chỉ tab Dạng sóng có thêm dải sai số. Con trỏ và khoảng zoom trên hai đồ thị trong tab này được đồng bộ, với tooltip Δt trên biểu đồ chính.
- **Âm thanh** ưu tiên timeline và đồ thị phân tích, với nguồn cấu hình bên trái và A/B, seek, sai số, gain ở dưới.

## Chuyển động và hiệu năng

`ui/motion.py` chứa nút, ripple, gạch chỉ báo tab, dropdown, công tắc và hiệu ứng opacity. Dùng chuyển động ngắn khi có tương tác. Giá trị đo xuất hiện ngay. Các hiệu ứng số liệu chỉ đổi opacity. Điều hướng làm nổi tiêu đề trong thời gian ngắn. Dữ liệu đồ thị không chờ chuyển động. Tham khảo Animate UI và Unslop của Damir Sokolovsky (CC BY 4.0).

Phân tích chạy trên Qt worker. Cache theo kết quả mô phỏng giữ một bản cho mỗi khóa phân tích và kênh, tối đa 64 MiB mỗi workspace. Công việc một khóa đang chạy được dùng lại khi đổi tab. Khi có kết quả mô phỏng mới, hủy thế hệ cũ và xóa cache. FFT giữ dữ liệu phân tích đầy đủ và lấy cực trị trên các bin theo vùng nhìn để giới hạn số điểm vẽ, phục hồi điểm gốc khi zoom đủ sát. Dữ liệu dùng cho tính toán và xuất tệp giữ độ chính xác gốc.

Âm thanh dựng đường dạng sóng hoặc sai số khi tab tương ứng được mở, lấy cực trị theo vùng nhìn và dùng lại mẫu gốc khi zoom sát. Tổng quan vẽ từng cặp min/max thành một nét thẳng để giảm chi phí tô trên Windows. Bộ đếm transport chạy khi phát.
