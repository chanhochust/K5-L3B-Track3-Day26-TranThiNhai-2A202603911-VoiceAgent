# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► Silero VAD ─► Smart-turn v3 ─► Deepgram STT ─► LLM (OpenRouter) ◄──► search_knowledge
        (SmallWebRTC,   (stop 0.2s)   (chờ tối đa 1.0s)   (nova-3, vi)     gpt-4.1-mini  │    (knowledge/faq.md)
         localhost:7860)                                                    │          └─► get_datetime
                                                                            │              (giờ VN, UTC+7)
Loa ◄── WebRTC ◄────────────────────────── Cartesia TTS (sonic-3.6, vi) ◄───┘
                                     └─► logs/transcript-<session>.jsonl (lượt user/assistant/tool)
```

- **Domain:** Quy chế đào tạo đại học của Đại học Bách khoa Hà Nội (bản 2025), Chương I và
  Chương II — phần áp dụng cho sinh viên đại học hệ chính quy.
- **Người dùng mục tiêu:** sinh viên đại học ĐHBK Hà Nội cần tra nhanh quy định học vụ bằng giọng nói.
- **Phạm vi trả lời (28 mục):** thời gian và khối lượng học, tín chỉ, đăng ký học phần và điều
  kiện mở lớp, điểm chuyên cần, điểm liệt, quy đổi điểm chữ, điểm đạt, thi lại và hoãn thi, phúc
  khảo, học cải thiện, GPA/CPA, xếp loại học lực, trình độ năm học, cảnh báo học tập (điều kiện,
  hạ mức, hạn chế tín chỉ), buộc thôi học, tốt nghiệp (điều kiện, số đợt, hạ hạng), nghỉ học tạm
  thời, rút học phần, nợ học phí, chuyển ngành, học song ngành.
- **Ngoài phạm vi (phải từ chối):** học phí theo ngành, học bổng, ký túc xá, chương trình thạc sĩ
  và tiến sĩ, và mọi câu không liên quan đến quy chế.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram `nova-3` | `STT_PROVIDER=deepgram`, `AGENT_LANGUAGE=vi` | Không có key OpenAI. Deepgram có credit miễn phí, nhận đúng nguyên văn câu tiếng Việt khi thử (độ tin cậy 1.00), TTFB khoảng 0.4–0.6 s |
| LLM | OpenRouter `openai/gpt-4.1-mini` | `LLM_BASE_URL=https://openrouter.ai/api/v1`, `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Đúng 5/5 ở mọi cấu hình đã đo và luôn gọi tool trước khi trả lời. `gpt-4.1-nano` nhanh hơn nhưng chỉ đúng 2/5 (xem mục 4) |
| TTS | Cartesia `sonic-3.6` (mặc định của Pipecat), giọng tiếng Việt `097283b8-f785-42e2-bbf0-83738e0be65a` | `TTS_PROVIDER=cartesia`, `TTS_VOICE=<voice id>` | Có gói miễn phí, đọc tiếng Việt rõ, TTFB khoảng 0.23–0.28 s, nhanh nhất trong pipeline |
| VAD / turn-taking | Silero VAD + smart-turn v3 (chạy local) | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `SMART_TURN_STOP_SECS=1.0`, `ALLOW_INTERRUPTIONS=true` | Smart-turn hay đoán câu tiếng Việt "chưa xong" và chờ 3 s. Giảm xuống 1.0 s làm câu chậm nhất giảm từ 8.88 s còn 5.20 s (mục 4). `SMART_TURN_STOP_SECS` là biến mới thêm vào `.env` |
| Knowledge base | `knowledge/faq.md`, 28 mục, trích từ Quy chế đào tạo ĐHBK Hà Nội 2025 (Chương I–II) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Giữ mặc định: `voice-agent eval` đạt 84% (21/25), 5/5 câu ngoài phạm vi bị từ chối |

## 3. Grounding và an toàn

- **System prompt** ([`prompts.py`](src/voice_agent/prompts.py)) bắt buộc: trả lời bằng tiếng
  Việt, tối đa 3 câu ngắn, không markdown hay ký hiệu vì câu trả lời được đọc thành tiếng; với
  mọi câu hỏi kiến thức **phải gọi `search_knowledge` trước** và chỉ dùng thông tin tool trả về;
  chào hỏi và cảm ơn thì trả lời tự nhiên không cần tool; câu mơ hồ thì hỏi lại một câu ngắn.
- **Khi nào gọi tool:** mọi câu hỏi về quy chế. Tool tìm theo từ khoá (bỏ dấu, unigram và
  bigram, trọng số IDF, heading nặng hơn câu trả lời) và trả tối đa 3 mục có điểm ≥ 0.2.
- **Tool thứ hai `get_datetime`** (bài nâng cao B, [`tools.py`](src/voice_agent/tools.py)):
  trả ngày giờ hiện tại ở Việt Nam, hoặc tính `base_date + add_days`. Prompt quy tắc 7–9 phân
  vai: câu hỏi ngày/giờ gọi `get_datetime`; câu hỏi hạn chót theo quy chế gọi `search_knowledge`
  lấy số ngày rồi gọi `get_datetime` để tính ngày cụ thể; `get_datetime` không thay thế được
  thông tin ngoài tài liệu (thời tiết, giá cả, lịch thi), những câu đó vẫn phải từ chối.
- **Xử lý `found=false`:** prompt buộc LLM nói "Xin lỗi, mình chưa có thông tin này trong tài
  liệu" rồi gợi ý hỏi chủ đề khác. Đã kiểm tra bằng giọng: câu "Ký túc xá nằm ở đâu?" bị từ chối
  đúng ở cả 4 lần đo với `gpt-4.1-mini`.
- **Tránh trả lời ngoài tài liệu:** kiến thức chỉ nằm trong `knowledge/faq.md`, không đưa vào
  persona; `LLM_TEMPERATURE=0.3` để bám tài liệu; mỗi câu trả lời trong KB được viết lại từ đúng
  nội dung quy chế, không thêm số liệu ngoài nguồn.
- **Không ghi vào log:** API key (chỉ nằm trong `.env`, đã bị `.gitignore`; `voice-agent check`
  chỉ in key đã che). Transcript chỉ ghi vai trò và nội dung lượt nói, không ghi âm thanh.
  Thư mục `logs/` bị `.gitignore`, chỉ trích đoạn vào `docs/EVALUATION.md`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

**Cách đo:** mỗi cấu hình nói cùng 5 câu cố định: (1) "Một kỳ được đăng ký tối đa bao nhiêu
tín chỉ?", (2) "Trượt môn có được thi lại không?", (3) "Ờ… nghỉ học mấy buổi thì… bị trừ điểm?"
(cố ý ngập ngừng), (4) "Khi nào thì bị buộc thôi học?", (5) "Ký túc xá nằm ở đâu?" (ngoài phạm
vi). Lúc ngừng nói được tính từ log Pipecat bằng thời điểm Deepgram trả kết quả trừ đi TTFB của
Deepgram; lúc bot nói là dòng `Bot started speaking`. Số lần bị cắt lời do người nói tự ghi lại.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`, đổi provider: OpenRouter `gpt-4.1-mini`, Deepgram, Cartesia; `VAD_STOP_SECS=0.2`, smart-turn chờ 3.0 s) | 5.37 | 0 | 5/5 | Từng câu: 4.93, 4.59, 4.34, 4.12, **8.88**. Câu 5 bị smart-turn chờ thêm 3 s. LLM gọi 2 lần mỗi câu, TTFB mỗi lần 1.0–3.2 s |
| 1 | `LLM_MODEL=openai/gpt-4.1-nano` | 3.81 | 0 | 2/5 | Nhanh hơn chủ yếu vì **bỏ qua tool** ở câu 2, 3, 5: hỏi lại thay vì trả lời, và không từ chối câu ngoài phạm vi. Một lần tool trả `found=true` nhưng nano vẫn nói "chưa có thông tin". Vi phạm grounding, loại |
| 2 | `VAD_STOP_SECS=0.6` | 5.34 | 0 | 5/5 | Câu ngập ngừng được gom thành một lượt (baseline tách 2 đoạn). TTFB của Deepgram tăng khoảng 0.45 s, nhưng bị che bởi dao động của LLM. Câu 5 vẫn chờ 3 s (9.79 s) |
| 3 | `SMART_TURN_STOP_SECS=1.0` (VAD giữ 0.2) | **4.46** | 0 | 5/5 | Từng câu: 4.22, 3.65, 4.29, 5.20, 4.92. Câu chậm nhất giảm từ 8.88 s còn 5.20 s. Khi ngập ngừng trên 1 s, lượt nói bị kết thúc sớm 4 lần (câu 3: 1, câu 4: 3), LLM bắt đầu rồi bị hủy khi người dùng nói tiếp, nên không nghe thấy bị cắt |

Ngoài bảng trên, đã thử bằng văn bản (không đo bằng giọng) hai model Gemini qua OpenRouter.
`google/gemini-2.5-flash-lite` lần nào cũng lỗi `502` ở lần gọi gửi kết quả tool về.
`google/gemini-3.1-flash-lite` nhanh hơn (khoảng 0.9–1.4 s mỗi lần gọi) nhưng tự thêm "Đại học
Bách khoa Hà Nội" vào truy vấn, làm điểm tìm kiếm xuống dưới 0.2 và từ chối sai câu "Trượt môn
có được thi lại không?" ở cả 2 lần thử. Không đưa vào cấu hình chốt.

Kết luận cấu hình chốt và trade-off: chọn **cấu hình 3**: OpenRouter `openai/gpt-4.1-mini`,
Deepgram `nova-3`, Cartesia, `VAD_STOP_SECS=0.2`, `SMART_TURN_STOP_SECS=1.0`. Đây là cấu hình
duy nhất vừa giữ đúng 5/5 vừa giảm latency: trung bình 5.37 s xuống 4.46 s, câu chậm nhất 8.88 s
xuống 5.20 s. Điểm nghẽn lớn nhất ở baseline là smart-turn đoán sai câu tiếng Việt "chưa xong"
rồi chờ 3 s, nên rút thời gian chờ đem lại lợi ích lớn nhất. Đánh đổi: khi người dùng ngập ngừng
trên 1 s, lượt nói bị kết thúc sớm, tốn thêm lời gọi LLM bị hủy; nếu ngừng lâu hơn khoảng 2.5 s
(đủ cho LLM và TTS chạy xong) bot có thể nói chen. Không chọn `gpt-4.1-nano` vì nhanh hơn nhưng
bỏ qua tool và chỉ đúng 2/5. Không chọn `VAD_STOP_SECS=0.6` vì latency không giảm, dù gom câu
ngập ngừng tốt hơn. **Giới hạn của phép đo:** mỗi cấu hình chỉ có 5 câu, mỗi câu đo một lần,
trong khi TTFB của LLM dao động 1.0–3.2 s mỗi lần gọi, nên chênh lệch dưới khoảng 0.5 s giữa các
cấu hình chưa đáng tin. Phần còn lại lớn nhất là LLM (2 lần gọi, khoảng 2–3 s mỗi câu); hướng
tiếp theo là thử model nhanh hơn có gọi tool ổn định, hoặc làm truy vấn tool chịu được từ thừa.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có. Bằng giọng: "Ký túc xá nằm ở đâu?", "Giá vàng hôm nay bao nhiêu?" đều bị từ chối và gợi ý hỏi chủ đề khác. Offline: 5/5 câu ngoài phạm vi trong `eval/questions.json` ra `found=false` |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có. Ở CP1, STT nghe "voice agent" thành "với", bot hỏi lại "Bạn vui lòng nói rõ hơn…". Khi STT sai nhẹ ("buộc tôi học", "Chuột môn") LLM vẫn tra đúng mục |
| Người dùng ngắt lời | Bot dừng nói ngay, nghe câu mới (`ALLOW_INTERRUPTIONS=true`) | Có. Ở CP1, lượt trả lời bị ghi `interrupted: true` trong transcript, bot dừng và trả lời câu tiếp theo |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo rõ key nào bị từ chối trước khi chạy; khi đang chạy thì Pipecat ghi lỗi vào log | Một phần. Đã gặp key Cartesia bị dán thừa, `check --online` báo `cartesia: key bị từ chối (HTTP 401)` và chỉ rõ provider. Lỗi 429 và timeout trong lúc đang hội thoại chưa kiểm tra |
| Người dùng im lặng lâu | Bot không làm gì, chờ người dùng nói tiếp | Chưa xử lý riêng: không có nhắc nhở hay tự kết thúc phiên. Đây là bài nâng cao D trong `docs/advanced/`, chưa làm |

## 6. Reproducibility

- **Phần mềm:** Python 3.13.2, `pipecat-ai` 1.18.0, `deepgram-sdk` 7.23.0, `openai` 3.68.0
  (cài bằng `python -m pip install -e ".[dev]"`).
- **Model:** LLM `openai/gpt-4.1-mini` qua OpenRouter; STT Deepgram `nova-3`; TTS Cartesia
  `sonic-3.6` (mặc định của Pipecat 1.18.0), voice id `097283b8-f785-42e2-bbf0-83738e0be65a`;
  smart-turn v3 chạy local bằng ONNX trên CPU.
- **Cấu hình chốt trong `.env`:** `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://openrouter.ai/api/v1`,
  `LLM_MODEL=openai/gpt-4.1-mini`, `STT_PROVIDER=deepgram`, `STT_MODEL=nova-3`,
  `TTS_PROVIDER=cartesia`, `TTS_VOICE=<voice id ở trên>`, `VAD_STOP_SECS=0.2`,
  `SMART_TURN_STOP_SECS=1.0`, các tham số khác giữ như `.env.example`. Cần 3 key:
  `OPENAI_API_KEY` (key OpenRouter), `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY`.
- **Lệnh chạy:** `voice-agent check --online`, rồi `voice-agent run`, mở
  <http://localhost:7860/client>. Đánh giá offline: `voice-agent eval`.
- **Phần cứng và mạng khi đo latency:** laptop Windows 11, CPU AMD Ryzen 5 5600H, RAM 8 GB, trình
  duyệt trên cùng máy (`localhost`), kết nối Internet cá nhân (không đo băng thông). Các
  lần đo CP4 thực hiện ngày 12/12/2026 trong khoảng 16:00–16:15.

## 7. Bài nâng cao B — tool thứ hai `get_datetime`

- **Vấn đề:** LLM không biết hôm nay là ngày nào, và hay cộng ngày sai. Trước khi có tool, câu
  "hôm nay thứ mấy" ra `found=false` và bị từ chối; câu "điểm cập nhật 10/12 thì hạn phúc khảo
  ngày nào" chỉ tìm được mục "7 ngày", còn ngày cụ thể do LLM tự tính (xem `docs/EVALUATION.md`
  mục 5).
- **Thiết kế:** logic thuần Python `get_datetime(base_date, add_days, now)` để test với đồng hồ
  cố định; adapter Pipecat mỏng `datetime_tool_schema()` + `make_datetime_handler()`. Không tham
  số bắt buộc. Múi giờ cố định UTC+7 (Việt Nam không có giờ mùa hè, không cần gói `tzdata` trên
  Windows). Nhận ngày `DD/MM/YYYY`, `DD-MM-YYYY`, `YYYY-MM-DD`, hoặc `DD/MM` (lấy năm hiện tại).
  Đầu vào sai trả `ok=false` kèm `reason`, không ném lỗi, để LLM hỏi lại người dùng. `add_days`
  giới hạn ±3650.
- **Kết quả trả cho LLM:** `now` (ngày, thứ, giờ, câu đọc sẵn `spoken`), và khi có phép tính thì
  `base`, `target` (ngày, thứ, `days_from_today`). Trường `spoken` viết sẵn "Thứ Năm, ngày 17
  tháng 12 năm 2026" để TTS đọc tự nhiên, LLM không phải tự chuyển định dạng.
- **Đăng ký:** [`bot.py`](src/voice_agent/bot.py) đăng ký cả hai tool vào LLM và `ToolsSchema`.
  Mỗi lượt gọi tool được ghi vào transcript với `role: "tool"`, `arguments`, `result` qua callback
  `on_call`, để kiểm chứng LLM chọn đúng tool.
- **Kết quả đo bằng giọng** (`docs/EVALUATION.md` mục 5.2): phiên `0d25faed` đúng 4/5, gọi đúng
  thứ tự `search_knowledge` → `get_datetime` cho câu hạn phúc khảo. Lỗi duy nhất: câu hỏi giờ thứ
  hai không gọi lại tool, đọc giờ cũ lệch 1 phút. Đã thêm vào prompt quy tắc 7 "mỗi lần hỏi giờ
  phải gọi lại `get_datetime`"; đo lại ở phiên `d021af76`: 3/3 lần hỏi đều gọi tool, giờ đúng.
- **Test:** [`tests/test_datetime_tool.py`](tests/test_datetime_tool.py) — giờ VN so với UTC (kể
  cả qua năm mới), cộng/trừ ngày, các định dạng ngày, đầu vào sai, schema, đăng ký cả hai tool,
  handler với đối số rỗng, callback ghi transcript, và prompt có hướng dẫn phân vai hai tool.
