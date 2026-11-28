# Checkpoint phát triển

## Đã hoàn thành

- Ứng dụng Qt desktop có Tổng quan, Khám phá jitter, Phân tích sin và Phân tích âm thanh. Giữ logo HCMUT và thông tin Nhóm 06.
- Mô phỏng sin và audio dùng seed lặp lại được. Có nội suy WAV, FFT, PSD, STFT, quét SNR, phát A/B và sai số cô lập, xuất CSV/PNG/WAV.
- Prototype C đã duyệt là chuẩn thiết kế. Khung graphite trung tính, biểu đồ be #F5F2E7, Be Vietnam Pro và IBM Plex Mono, con trỏ đồng bộ và tooltip Δt. Tham khảo Unslop của Damir Sokolovsky và Animate UI cho chuyển động Qt native.
- Phân tích nặng chạy qua Qt worker. Cache theo kết quả và kênh gộp yêu cầu trùng và bỏ kết quả cũ. FFT giảm số điểm vẽ theo vùng nhìn, giữ dữ liệu gốc. Phép đo Qt offscreen với dữ liệu mặc định cho thấy lần mở FFT giảm từ 1.528 xuống 37 ms, quét SNR sin từ 131 xuống 75 ms. Khởi tạo cửa sổ tăng từ 236 lên 307 ms.

## Tinh chỉnh giao diện và âm thanh

- Tổng quan và Khám phá jitter dùng bố cục cuộn Qt, minh họa tĩnh cục bộ và các liên kết sang trang phân tích. Cấu hình Sin và Âm thanh dùng nền #AEA699. Chỉ tab Dạng sóng của Sin có thêm dải sai số.
- Hồ sơ Windows của lượt vào Âm thanh rồi quay lại cho thấy thời gian vẽ đường giảm từ 2,38 s xuống 0,15 s sau khi vẽ từng đoạn min/max độc lập. Dạng sóng và sai số chỉ gửi điểm trong vùng nhìn sang Qt. Thiết bị phát chỉ được mở khi bấm Phát.
- Hồ sơ WAV dài trước sửa ghi nhận 2,80 s cho Lanczos trong 2,92 s tổng DSP. Đọc và chuyển đổi WAV mất khoảng 10 ms, tạo trục và jitter khoảng 27 ms, SNR khoảng 35 ms và RMS riêng khoảng 16 ms. Lanczos giữ cửa sổ 32 tap và dùng chung giá trị sin theo pha phân số. Quét SNR giữ cùng dãy Gaussian cho mọi σ. PSD và STFT tiếp tục dùng worker và cache theo kết quả.

### Đo trên Windows

Trung vị ba lượt với Qt native ở 125%, Python 3.14, cửa sổ 1280 × 900 đơn vị Qt, 48 kHz cho nguồn mặc định và tệp dài, σ = 10 µs, seed 42, Lanczos cho WAV. Tệp dài là PCM16 mono 30 giây, 1.440.000 frame. Phổ và quét mở lần đầu trên tệp dài. Thời gian đã gồm xử lý sự kiện và vẽ.

| Thao tác | Trước (ms) | Sau (ms) |
| --- | ---: | ---: |
| Điều hướng Sin → Âm thanh và vòng sự kiện đầu | 85,9 | 67,9 |
| Kết quả và đồ thị mặc định từ lần vào đầu | 2.792,1 | 175,7 |
| Vòng Âm thanh → Sin → Âm thanh sau khi có kết quả | 1.153,2 | 71,1 |
| Mô phỏng WAV mẫu | 2.343,3 | 951,8 |
| Mô phỏng WAV 30 s | 7.017,3 | 4.780,0 |
| PSD | 343,6 | 333,4 |
| STFT | 138,7 | 143,9 |
| Quét SNR | 34.602,6 | 24.243,7 |

Phép đo đầu-cuối dao động qua các lượt. PSD và STFT có chênh lệch nhỏ. Với WAV 30 s, trục thời gian, jitter, mẫu gốc, SNR và RMS trùng với bản trước. Chênh lệch tuyệt đối lớn nhất của mẫu nội suy và sai số là 3,89 × 10⁻¹⁶.

## Xác minh và giới hạn

- Bộ kiểm thử đầy đủ có 87 kiểm thử đạt. SciPy phát một cảnh báo sẵn có về chunk phụ trong WAV mẫu.
- Cửa sổ Qt native đã chụp ở 125% của Windows và hệ số hiệu dụng 100% bằng cấu hình Qt. Ảnh chụp ở thư mục cục bộ `outputs/`.
- So với mẫu duyệt, tranh laptop và các tranh mô tả dùng nét phẳng, còn mẫu duyệt có chiều sâu, bóng và nền chuyển sắc. Bố cục cuộn, thứ tự nội dung và các điểm điều hướng được giữ.
- Đợt này kiểm tra transport, A/B, gain và xuất bằng pytest. Chưa nghe A/B hoặc kiểm tra thiết bị phát thực trong đợt này.

## Tiếp tục trên feature/ui-dsp-redesign

Dùng môi trường dự án hiện có. Với máy mới, xem README để tạo .venv và cài requirement.txt.

```powershell
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe -X utf8 -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B docs\design-preview\refined_c.py
```

Mẫu C trong docs/design-preview chạy độc lập với giao diện ứng dụng chính và dùng font đi kèm trong assets/fonts. Tệp preview.py là phần nền được mẫu C import.
