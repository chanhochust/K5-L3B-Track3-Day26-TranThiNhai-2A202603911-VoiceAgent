# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Trần Thị Nhài — 2A202603911 (làm cá nhân)
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Quy chế đào tạo đại học của Đại học Bách khoa Hà Nội (bản 2025, Chương I–II,
  phần dành cho sinh viên đại học hệ chính quy)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1K-etqIHeP-ri4RGrKNfQ2JURicgK7UJb/view?usp=drive_link

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus 5.5) | Kiểm tra key có hợp lệ hay không |
| Claude Code | Soạn `knowledge/faq.md` (28 mục) từ file quy chế đào tạo do tôi cung cấp, và chỉnh heading để tìm kiếm đúng mục |
| Claude Code | Soạn bản nháp `eval/questions.json` (25 câu) để tôi rà soát; chạy `voice-agent eval` |
| Claude Code | Viết code và test cho biến `SMART_TURN_STOP_SECS` (`config.py`, `services.py`, `bot.py`, `tests/`) |
| Claude Code | Đọc log Pipecat và transcript để tính latency, TTFB, số câu đúng; viết `ARCHITECTURE.md` và `docs/EVALUATION.md` từ các số đo đó |

Số liệu latency, transcript và kết quả đánh giá là **đo thật**: tôi tự hỏi bằng giọng nói qua
`localhost:7860/client` ở từng cấu hình; AI chỉ đọc log và transcript do các phiên đó sinh ra
để tổng hợp, không tạo ra số liệu. Video demo do tôi tự quay.
