# Sampling Jitter Analyzer

Ứng dụng desktop Qt của Nhóm 06, Trường Đại học Bách khoa, minh họa ảnh hưởng của sai lệch thời điểm lấy mẫu lên tín hiệu sin và âm thanh.

## Khởi động trên Windows

Dự án được kiểm tra với CPython 3.14 x64. Nếu đã có môi trường dự án, dùng trực tiếp interpreter trong đó. Với bản sao mới, tạo môi trường riêng bằng đường dẫn CPython đã cài.

```powershell
& 'C:\path\to\python.exe' -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirement.txt
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
```

## Sử dụng

- **Khám phá jitter** hiển thị đường sin liên tục, mẫu danh định, mẫu thực, độ dịch thời gian và sai số biên độ. Kéo thanh trượt để giữ cùng dãy Gaussian khi đổi σ. Chọn một mẫu hoặc dùng Bước để xem mà không chạy animation.
- **Phân tích sin** có chế độ lấy mẫu, dạng sóng trên lưới danh định, sai số, phổ, quét SNR và phân bố. Xuất CSV chứa timestamp và giá trị mẫu theo SI. Xuất PNG của biểu đồ đang mở.
- **Âm thanh** mở WAV hoặc tạo sin, đa âm và chirp. Kéo vùng chọn ở biểu đồ tổng quan để đổi khung chi tiết. Thanh phát dùng một vị trí mẫu chung cho A, B và sai số cô lập. Đổi chế độ áp dụng từ block kế tiếp. Âm thanh nghe được có thể trễ thêm do buffer hệ điều hành và thiết bị.
- Chế độ sai số cô lập hỗ trợ +0/+20/+40 dB. Mức phát mặc định 55%. Mức giảm đỉnh để tránh clipping được hiển thị, dùng chung cho A/B và tính riêng cho sai số. Xuất WAV float32 ghi mảng mô phỏng tại Fs gốc.
- Phổ biên độ dùng Hann và hiệu chỉnh coherent gain, với hệ số một phía cho các bin nội bộ. PSD và STFT dùng mật độ công suất một phía. Biểu đồ log có sàn hiển thị −160 dB. Hai STFT dùng cùng trục và giới hạn màu.

## Giao diện và hiệu năng

Giao diện dùng graphite trung tính, đồ thị màu giấy be và font Be Vietnam Pro / IBM Plex Mono đi kèm. Phân tích sin có con trỏ mẫu đồng bộ và tooltip Δt. Kết quả phân tích được giữ theo lần mô phỏng; đổi tab không làm lại cùng một phép tính. Phổ chỉ giảm số điểm cho vùng vẽ, giữ dữ liệu FFT gốc.

## Mô hình và giới hạn

Jitter là nhiễu Gaussian trên **thời gian**. Mô phỏng giữ chỉ số mẫu khi thời điểm thực bị đảo. Mức σₜ trên 10% chu kỳ lấy mẫu được cảnh báo. Với WAV, nội suy tuyến tính và Lanczos chuẩn hóa 32 tap dùng mở rộng hằng ở hai đầu. Nguồn thử giải tích được đánh giá trực tiếp tại thời điểm thực. Ở σ = 0, WAV được sao chép chính xác. Giao diện nhận WAV tối đa 50 MB, 8 kênh, 3 triệu frame và 6 triệu giá trị kênh để giới hạn bộ nhớ. Xấp xỉ SNR được đánh dấu không hợp lệ từ 0,3 rad RMS hoặc nếu độ phủ pha thấp.

Cấu trúc dự án đi từ `ui/` qua `application/` đến DSP trong `src/`. I/O và phát âm nằm trong `services/`. Phân tích dài chạy trong Qt thread pool, có hủy giữa các khối và bỏ kết quả từ cấu hình cũ. Đầu ra chỉ được ghi khi người dùng chọn xuất. Các WAV lịch sử được giữ nguyên.

Xem các đặc tả trong [docs](docs/).
