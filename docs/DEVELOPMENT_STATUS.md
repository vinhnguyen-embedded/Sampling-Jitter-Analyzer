# Checkpoint phát triển

## Đã hoàn thành

- Ứng dụng Qt desktop có Tổng quan, Khám phá jitter, Phân tích sin và Phân tích âm thanh. Giữ logo HCMUT và thông tin Nhóm 06.
- Mô phỏng sin và audio dùng seed lặp lại được. Có nội suy WAV, FFT, PSD, STFT, quét SNR, phát A/B và sai số cô lập, xuất CSV/PNG/WAV.
- Prototype C đã duyệt là chuẩn thiết kế. Khung graphite trung tính, biểu đồ be #F5F2E7, Be Vietnam Pro và IBM Plex Mono, con trỏ đồng bộ và tooltip Δt. Tham khảo Unslop của Damir Sokolovsky và Animate UI cho chuyển động Qt native.
- Phân tích nặng chạy qua Qt worker. Cache theo kết quả và kênh gộp yêu cầu trùng và bỏ kết quả cũ. FFT giảm số điểm vẽ theo vùng nhìn, giữ dữ liệu gốc. Phép đo Qt offscreen với dữ liệu mặc định cho thấy lần mở FFT giảm từ 1.528 xuống 37 ms, quét SNR sin từ 131 xuống 75 ms. Khởi tạo cửa sổ tăng từ 236 lên 307 ms.

## Xác minh và giới hạn

- Checkpoint kiểm tra trên CPython 3.14 x64. Kết quả mới nhất là 86 kiểm thử đạt, một cảnh báo SciPy khi bỏ qua chunk phụ trong WAV mẫu.
- Đợt kiểm tra UI gần nhất đã mở bốn màn hình Qt native tại Windows scale 125% và xác nhận PortAudio 48 kHz giữ vị trí qua lần chuyển A/B. Chưa đánh giá khác biệt bằng nghe trực tiếp, chưa kiểm tra scale 100% hoặc benchmark WAV sát giới hạn.
- Phiên tới nên nghe thử A/B và sai số với WAV stereo thực, kiểm tra giao diện ở 100% và đo thời gian phản hồi với WAV dài.

## Tiếp tục trên feature/ui-dsp-redesign

Dùng môi trường dự án hiện có. Với máy mới, xem README để tạo .venv và cài requirement.txt.

```powershell
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe -X utf8 -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B docs\design-preview\refined_c.py
```

Mẫu C trong docs/design-preview chạy độc lập với giao diện ứng dụng chính và dùng font đi kèm trong assets/fonts. Tệp preview.py là phần nền được mẫu C import.
