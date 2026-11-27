# Thiết kế giao diện

Prototype C tinh chỉnh là chuẩn thị giác. Ứng dụng desktop ưu tiên tiếng Việt và dùng dữ liệu mô phỏng để giải thích quan hệ giữa thời điểm lấy mẫu và sai số.

## Màu và chữ

| Vai trò | Giá trị |
| --- | --- |
| Khung graphite | #262626 |
| Điều khiển | #303030 |
| Đường phân cách | #494949 |
| Chữ chính / phụ | #F2EFE8 / #BDBBB5 |
| Nền biểu đồ | #F5F2E7 |
| Trục / lưới | #504B42 / #8E8575 |
| Lý tưởng / jittered | #225570 / #87520C |
| Sai số / lý thuyết | #9B3E31 / #456249 |

Be Vietnam Pro dùng cho tiếng Việt, IBM Plex Mono cho trục và chỉ số kỹ thuật. Font tải từ tài sản cục bộ kèm giấy phép OFL. Dùng khoảng cách 8 px trong nhóm, 12–16 px giữa nhóm và khoảng 24–32 px ở lề chính. Nút chính trắng ngà, điều hướng tối giản, đường phân cách thay thế khung thẻ. Chú giải biểu đồ dùng chữ tối trên nền giấy, màu đi cùng ký hiệu mẫu hoặc kiểu nét. Hai đồ thị thời gian–tần số cùng thang màu khi so sánh A/B.

## Bố cục

- **Tổng quan** đặt ví dụ lấy mẫu trên phần lớn cửa sổ và giữ logo HCMUT cùng thông tin Nhóm 06.
- **Khám phá jitter** dành vùng cao nhất cho quá trình lấy mẫu. Hai đồ thị phụ trình bày Δt và sai số. Có chạy chậm, từng bước và đặt lại.
- **Phân tích sin** dùng bố cục C, dạng sóng trên dải sai số và kết quả trên cấu hình bên phải. Con trỏ cho thấy cùng mẫu trên cả hai đồ thị thời gian, với tooltip Δt trên biểu đồ chính.
- **Âm thanh** ưu tiên timeline và đồ thị phân tích, với nguồn cấu hình bên trái và A/B, seek, sai số, gain ở dưới.

## Chuyển động và hiệu năng

`ui/motion.py` chứa nút, ripple, gạch chỉ báo tab, dropdown, công tắc và hiệu ứng opacity. Dùng chuyển động ngắn khi có tương tác. Giá trị đo xuất hiện ngay. Các hiệu ứng số liệu chỉ đổi opacity. Điều hướng làm nổi tiêu đề trong thời gian ngắn. Dữ liệu đồ thị không chờ chuyển động. Chuyển động lấy mẫu là thao tác minh họa do người dùng điều khiển. Tham khảo Animate UI và Unslop của Damir Sokolovsky (CC BY 4.0).

Phân tích chạy trên Qt worker. Cache theo kết quả mô phỏng giữ một bản cho mỗi khóa phân tích và kênh, tối đa 64 MiB mỗi workspace. Công việc một khóa đang chạy được dùng lại khi đổi tab. Khi có kết quả mô phỏng mới, hủy thế hệ cũ và xóa cache. FFT giữ dữ liệu phân tích đầy đủ và lấy cực trị trên các bin theo vùng nhìn để giới hạn số điểm vẽ, phục hồi điểm gốc khi zoom đủ sát. Dữ liệu dùng cho tính toán và xuất tệp giữ độ chính xác gốc.
