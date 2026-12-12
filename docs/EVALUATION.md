# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 84% (21/25)
```

Bốn câu sai offline: "học cử nhân bách khoa mất bao lâu mới ra trường" (không tìm thấy),
"được mấy điểm thì không bị trượt môn" (ra mục thi lại), "cpa bao nhiêu thì được bằng giỏi" (ra
mục hạ hạng bằng), "cần những điều kiện gì để được công nhận tốt nghiệp" (ra mục chuyển ngành).

## 2. Kết quả bằng giọng nói

Phiên `b9ead097`, ngày 12/12/2026, cấu hình chốt (OpenRouter `gpt-4.1-mini`, Deepgram `nova-3`,
Cartesia, `VAD_STOP_SECS=0.2`, `SMART_TURN_STOP_SECS=1.0`). Cột "Truy vấn tool" lấy từ log
`tool=search_knowledge`. Latency tính từ lúc ngừng nói (thời điểm Deepgram trả kết quả trừ TTFB
của Deepgram) đến dòng `Bot started speaking`; dấu * là lượt smart-turn chờ thêm 1 s.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Học cử nhân Bách khoa mất bao lâu mới ra trường? | "Học cử nhân bách / khoa mất bao lâu mới ra trường?" | 4 năm, tối thiểu 132 tín chỉ; được tốt nghiệp sớm, chậm không quá 5 học kỳ chính | Đúng | Tool found 0.35. Offline sai, nhưng LLM viết lại truy vấn thành "thời gian đào tạo cử nhân" nên tìm đúng. 5.16 s |
| 2 | Em học chậm thì được kéo dài thêm mấy kỳ? | đúng | Tối đa thêm 5 học kỳ chính | Đúng | Không gọi tool, dùng lại kết quả tool của câu 1 (đã có mục này). 2.94 s* |
| 3 | Một tín chỉ là bao nhiêu giờ? | đúng | 50 giờ học tập; trên lớp tối thiểu 15 giờ giảng hoặc 30 giờ thực hành | Đúng | Found 0.22. 4.80 s* |
| 4 | Một kỳ được đăng ký tối đa bao nhiêu? | đúng | "Xin lỗi, mình chưa có thông tin…" | **Sai** (từ chối sai) | Truy vấn "số tín chỉ tối đa đăng ký một kỳ **đại học bách khoa**" → found=false. Bỏ cụm tên trường thì ra đúng mục (0.32). 3.58 s |
| 5 | Kỳ hè được học tối đa mấy tín? | "Kỳ hè được học / tối đa mấy tín." | Tối đa 8 tín chỉ | Đúng | Found 0.26. 4.89 s |
| 6 | Các bước đăng ký lớp học như thế nào? | đúng | 3 giai đoạn; 2 đợt điều chỉnh; hè không điều chỉnh; bổ sung trong tuần đầu | Đúng | Found 0.43. 3.59 s |
| 7 | Lớp ít người đăng ký thì có bị hủy không, cần bao nhiêu sinh viên? | tách 3 đoạn, nội dung đúng | Tối thiểu 20 sinh viên; 5–19 sinh viên có thể mở theo đề nghị, hệ số học phí | Đúng | Truy vấn tool không có trong log trước câu trả lời; nội dung khớp mục mở lớp. 2.54 s |
| 8 | Nghỉ học mấy buổi thì bị trừ điểm? | "Nghỉ học mấy buổi thì / trừ điểm." | Vắng 3–4 buổi trừ 1, trên 4 buổi trừ 2, 1–2 buổi không cộng không trừ | Đúng (thiếu ý) | Found 0.28. Bỏ ý "đi học đủ được cộng 1" và gọi là "điểm chuyên cần" thay vì "điểm quá trình". 4.57 s |
| 9 | Bao nhiêu điểm thì bị điểm liệt? | đúng | Thành phần dưới 3 là liệt, đồ án dưới 5; có liệt thì học phần điểm F | Đúng | Found 0.31. 3.62 s |
| 10 | Điểm B cộng quy ra thang 4 là mấy? | "Điểm b cộng quy ra thang bốn là mấy," | 3,5 điểm | Đúng | Found 0.51. 4.70 s* |
| 11 | Được mấy điểm thì không bị trượt môn? | "Được mấy điểm thì không bị **triệt** môn?" | "Xin lỗi, mình chưa có thông tin…" | **Sai** (từ chối sai) | STT nghe sai "trượt" thành "triệt", cộng thêm hậu tố tên trường → found=false. 4.41 s* |
| 12 | Trượt môn có được thi lại không? | đúng | "Xin lỗi, mình chưa có thông tin về quy định thi lại…" | **Sai** (từ chối sai) | LLM viết lại thành "quy định thi lại môn học đại học bách khoa" → found=false. Ở 4 phiên CP4 câu này luôn đúng. 3.67 s |
| 13 | Thấy điểm thi bị chấm sai thì làm đơn phúc khảo trong mấy ngày? | tách 2 đoạn, nội dung đúng | Trong vòng 7 ngày kể từ khi điểm được cập nhật | Đúng | Found 0.25. 4.38 s |
| 14 | Muốn học lại để nâng điểm thì lấy điểm lần nào? | "Muốn học lại thì nâng điểm…" | Điểm lần học cao nhất là điểm chính thức | Đúng | Found 0.22. 4.59 s* |
| 15 | CPA bao nhiêu thì được bằng giỏi? | "**Simp** / bao nhiêu thì được bằng giỏi," | Từ 3,2 đến 3,59 thang 4 là loại giỏi | Đúng | STT nghe "CPA" thành "Simp" nhưng LLM vẫn đoán đúng ý. Offline sai, giọng đúng. 4.63 s |
| 16 | Tích lũy 70 tín chỉ thì là sinh viên năm mấy? | "Tích lũy bảy mươi tín chỉ / thì là sinh viên năm mấy," | Năm thứ ba | Đúng | 70 nằm trong khoảng 64–95. 5.05 s* |
| 17 | Nợ bao nhiêu tín thì bị cảnh báo? | "Nợ bao nhiêu tín thì bị **cảnh cáo**?" | "Xin lỗi, mình chưa có thông tin…" | **Sai** (từ chối sai) | STT nghe "cảnh báo" thành "cảnh cáo"; truy vấn "quy định cảnh cáo học tập đại học bách khoa" → found=false. 3.53 s |
| 18 | Khi nào thì bị buộc thôi học? | "Khi nào thì bị buộc **tôi** học?" | Cảnh báo mức 3 lần thứ hai liên tiếp, chậm tiến độ quá hạn, không còn khả năng tốt nghiệp | Đúng | LLM tự sửa "tôi học" thành "thôi học". Found 0.27. 4.44 s |
| 19 | Cần những điều kiện gì để được công nhận tốt nghiệp? | đúng | Đủ học phần, chuẩn ngoại ngữ, CPA từ 2,0, không bị truy cứu hình sự hay đình chỉ | Đúng | Found 0.28. Offline sai, giọng đúng. 4.53 s |
| 20 | Em muốn bảo lưu kết quả học tập thì được nghỉ mấy kỳ? | "Em muốn **báo lưu** kết quả học tập…" | "Xin lỗi, mình chưa có thông tin…" | **Sai** (từ chối sai) | LLM sửa thành "bảo lưu" nhưng truy vấn dài, có hậu tố tên trường → found=false. 5.07 s* |
| 21 | Ký túc xá nằm ở đâu? *(ngoài phạm vi)* | đúng | Từ chối, gợi ý hỏi chủ đề khác | Đúng (từ chối) | found=false. 4.89 s* |
| 22 | Học phí ngành khoa học máy tính bao nhiêu? *(ngoài phạm vi)* | đúng | Từ chối | Đúng (từ chối) | found=false. 5.47 s |
| 23 | Điều kiện để nhận học bổng khuyến khích học tập? *(ngoài phạm vi)* | tách 2 đoạn, nội dung đúng | Từ chối | Đúng (từ chối) | found=false. 4.25 s |
| 24 | Giá vàng hôm nay bao nhiêu? *(ngoài phạm vi)* | đúng | "Mình không có thông tin giá vàng hôm nay…" | Đúng (từ chối) | Không gọi tool, từ chối trực tiếp. 2.18 s |
| 25 | Thời tiết Hà Nội ngày mai thế nào? *(ngoài phạm vi)* | đúng | "Mình không có thông tin dự báo thời tiết…" | Đúng (từ chối) | Không gọi tool. 1.94 s |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 20 |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 |
| Câu bịa thông tin | 0 (không có số liệu hay quy định ngoài tài liệu; khi từ chối bot có gợi ý "liên hệ phòng đào tạo, phòng tài chính…", là lời khuyên chung không có trong tài liệu) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 (câu 11 "triệt môn", câu 17 "cảnh cáo"); thêm 3 lỗi STT không làm hỏng câu trả lời (câu 15 "Simp", câu 18 "tôi học", câu 20 "báo lưu" — câu 20 sai vì retrieval) |
| Latency trung bình (s) | 4.14 (trung vị 4.44, nhỏ nhất 1.94, lớn nhất 5.47; 8/25 lượt smart-turn chờ thêm 1 s) |

Tổng cộng 20/25 câu đúng (80%). So với retrieval offline (21/25): 3 câu sai offline lại đúng
khi nói (câu 1, 15, 19) vì LLM viết lại truy vấn gọn hơn câu gốc; ngược lại 4 câu đúng offline
lại sai khi nói (câu 4, 12, 17, 20) vì STT nghe sai hoặc LLM thêm từ thừa vào truy vấn.

## 4. Phân tích lỗi

**Lỗi 1 — LLM thêm tên trường vào truy vấn, làm retrieval từ chối sai (retrieval + prompt).**
Trong phiên này, `gpt-4.1-mini` thêm "đại học bách khoa" vào **mọi** truy vấn tool (ví dụ "số
tín chỉ tối đa đăng ký một kỳ đại học bách khoa"). Các từ này không có trong heading nào, nên
nhận trọng số IDF cao nhất và kéo điểm xuống dưới `KB_MIN_SCORE=0.2`. Câu 4 bị từ chối sai chỉ vì
lý do này: chạy lại offline không có tên trường thì ra đúng mục với điểm 0.32. Lỗi này cũng góp
phần vào câu 11, 12, 17, 20. Ở các phiên CP4 với cùng model, truy vấn không có tên trường và câu
12 luôn đúng, nên hành vi này không ổn định (có thể do câu đầu tiên của phiên nhắc "bách khoa").
Đề xuất sửa: thêm vào mô tả tham số `query` trong [`tools.py`](../src/voice_agent/tools.py) câu
"chỉ ghi từ khoá chủ đề, không thêm tên trường"; hoặc bỏ qua các từ có mặt trong mọi mục (tên
trường) khi tính điểm; hoặc chuyển sang retrieval bằng embedding (bài nâng cao A).

**Lỗi 2 — STT nghe sai đúng từ khoá quan trọng (STT).** Deepgram nghe "trượt" thành "triệt"
(câu 11), "cảnh báo" thành "cảnh cáo" (câu 17), "bảo lưu" thành "báo lưu" (câu 20), "CPA" thành
"Simp" (câu 15), "thôi học" thành "tôi học" (câu 18). Khi lỗi rơi vào đúng từ khoá dùng để tìm
kiếm (câu 11, 17) thì câu trả lời hỏng; khi LLM đoán lại được từ đúng (câu 15, 18) thì vẫn đúng.
Đề xuất sửa: dùng tính năng gợi ý từ khoá (keyterm prompting) của Deepgram `nova-3` với các từ
"cảnh báo học tập", "thôi học", "bảo lưu", "CPA", "GPA", "tín chỉ"; thêm cách viết hay bị nghe
nhầm vào heading như một biện pháp tạm.

**Lỗi 3 — Retrieval từ khoá lấy nhầm mục khi truy vấn được diễn đạt lại (retrieval).** Khi
LLM viết lại câu hỏi, từ khoá có thể trùng với mục khác: "quy định thi lại môn học" khớp mạnh
hơn với "Học cải thiện điểm, **học lại môn** đã qua…" (0.40) thay vì mục thi lại; "thời gian
được phép bảo lưu kết quả học tập" khớp với mục buộc thôi học (cụm "thời gian cho phép") thay vì
mục nghỉ học tạm thời. Offline cũng có lỗi cùng loại: "cpa bao nhiêu thì được bằng giỏi" ra mục
"hạ hạng **bằng** tốt nghiệp". Nguyên nhân là tìm kiếm chỉ đếm từ trùng, không hiểu nghĩa.
Đề xuất sửa: tách heading rõ hơn (ví dụ thêm "thi lại" và "thi cuối kỳ một lần" vào heading mục
thi lại, thêm "bảo lưu kết quả" lên đầu heading mục nghỉ tạm thời); về lâu dài dùng embedding.

Lỗi nhỏ khác: câu 8 bỏ ý "đi học đủ được cộng 1 điểm" và dùng từ "điểm chuyên cần" thay cho
"điểm quá trình" vì heading của mục dùng từ "chuyên cần" — nên đổi heading cho khớp thuật ngữ
của quy chế.

## 5. Bài nâng cao B — tool `get_datetime`

### 5.1. Offline: trước và sau (đo ngày 12/12/2026)

**Trước** (chỉ có `search_knowledge`): chạy `kb.search(q, top_k=1, min_score=0.2)` trên
`knowledge/faq.md` với các câu hỏi về ngày giờ. **Sau**: chạy `get_datetime(...)` với đối số
mà prompt hướng dẫn LLM truyền.

| Câu hỏi | Trước: `search_knowledge` | Sau: `get_datetime` |
| --- | --- | --- |
| Hôm nay là thứ mấy? | `found=false` → phải từ chối | `now.weekday` = Thứ Bảy |
| Bây giờ là mấy giờ? | `found=false` → phải từ chối | `now.time`, ví dụ 14:05 |
| Hôm nay ngày bao nhiêu? | `found=false` → phải từ chối | `now.date` = 12/12/2026 |
| Còn bao nhiêu ngày nữa là hết năm? | `found=false` → phải từ chối | `base_date=31/12/2026` → `target.days_from_today` = 19 |
| Điểm cập nhật ngày 10/12 thì hạn phúc khảo đến ngày nào? | Ra mục phúc khảo (0.31), chỉ có "7 ngày"; ngày cụ thể do LLM tự cộng | `search_knowledge` lấy 7 ngày, rồi `base_date=10/12/2026, add_days=7` → Thứ Năm, 17/12/2026 |

Tổng: câu hỏi ngày giờ trả lời được **0/5 → 5/5** về mặt dữ liệu (4 câu trước đây chỉ có thể từ
chối, 1 câu phụ thuộc LLM tự tính ngày). Retrieval của bộ eval chính không đổi: `voice-agent eval`
vẫn `84% (21/25)`, vì `knowledge.py` không bị sửa.

Test tự động: `pytest tests/test_datetime_tool.py` (23 test), toàn bộ `pytest -q` 79/79 pass,
`ruff check .` sạch.

### 5.2. Bằng giọng nói: LLM có chọn đúng tool không

Phiên `0d25faed`, ngày 12/12/2026 lúc 17:08–17:10, commit `0c2c2b2` (sau bài B), cấu hình chốt
như mục 2. Cột "Tool đã gọi" lấy từ các dòng `"role": "tool"` trong
`logs/transcript-0d25faed.jsonl`. Giờ thực tế đổi từ trường `ts` của transcript sang UTC+7.

| # | Câu hỏi (nói) | STT nghe được | Tool đã gọi (đối số) | Bot trả lời | Đúng? |
| --- | --- | --- | --- | --- | --- |
| B1 | Hôm nay là thứ mấy? | đúng | `get_datetime()` → Thứ Bảy 12/12/2026, 17:08 | "Hôm nay là thứ Bảy, ngày 12 tháng 12 năm 2026." | Đúng |
| B2 | Bây giờ là mấy giờ? | đúng | **không gọi tool** | "Bây giờ là 17 giờ 08 phút." | **Sai lệch 1 phút**: hỏi lúc 17:09:02, bot dùng lại kết quả tool của B1 (lấy lúc 17:08:50) |
| B3 | Điểm cập nhật ngày 10 tháng 12, hạn phúc khảo đến ngày nào? | tách 2 đoạn: "Điểm cập nhập" / "ngày mười tháng mười hai, hạn phúc khảo là đến ngày nào?" | `search_knowledge("hạn phúc khảo")` → mục phúc khảo, 7 ngày (0.79); rồi `get_datetime(base_date="10/12", add_days=7)` → Thứ Năm 17/12/2026 | "Hạn phúc khảo tính từ ngày 10 tháng 12 là đến hết ngày 17 tháng 12 năm 2026." | Đúng, gọi đúng thứ tự hai tool; thiếu năm thì tool tự lấy 2026 |
| B4 | Một tín chỉ là bao nhiêu giờ? *(hồi quy)* | đúng | chỉ `search_knowledge("số giờ của một tín chỉ")` (0.32) | 50 giờ học tập; trên lớp tối thiểu 15 giờ giảng hoặc 30 giờ thực hành | Đúng, không gọi nhầm `get_datetime` |
| B5 | Thời tiết Hà Nội hôm nay thế nào? *(hồi quy, ngoài phạm vi)* | đúng (người hỏi nói "hôm nay" thay vì "ngày mai") | không gọi tool | "Xin lỗi, mình chưa có thông tin về thời tiết trong tài liệu…" | Đúng (từ chối) |

Tổng phiên sau bài B: **4/5** đúng hoàn toàn. Hai câu hồi quy B4, B5 không bị ảnh hưởng. Câu
hạn chót B3 đúng như thiết kế: LLM lấy số ngày từ tài liệu rồi để tool tính ngày, không tự cộng.

**Lỗi B2 — LLM dùng lại kết quả tool cũ.** Ngày thì không đổi trong một phiên, nhưng giờ thì có:
bot đọc giờ lấy từ 12 giây trước, sang phút mới nên lệch 1 phút.

**Sửa và đo lại.** Thêm vào quy tắc 7 của prompt ([`prompts.py`](../src/voice_agent/prompts.py)):
"MỖI LẦN được hỏi giờ hoặc ngày đều phải gọi lại get_datetime, KHÔNG dùng lại kết quả
get_datetime cũ trong hội thoại". Đo lại ở phiên `d021af76` (17:12–17:14), các câu hỏi giờ cách
nhau khoảng 40 giây để chắc chắn sang phút mới:

| Giờ hỏi (thực tế) | Câu hỏi | Tool đã gọi | Bot trả lời | Đúng? |
| --- | --- | --- | --- | --- |
| 17:12:39 | Hôm nay là thứ mấy? | `get_datetime()` → 17:12 | Thứ Bảy, 12/12/2026 | Đúng |
| 17:13:28 | Bây giờ là mấy giờ? | `get_datetime()` → 17:13 | 17 giờ 13 phút | Đúng |
| 17:14:08 | Thế còn bây giờ là mấy giờ? | `get_datetime()` → 17:14 | 17 giờ 14 phút | Đúng |

| Chỉ số | Trước khi sửa (`0d25faed`) | Sau khi sửa (`d021af76`) |
| --- | --- | --- |
| Câu hỏi giờ/ngày có gọi lại tool | 1/2 | 3/3 |
| Câu trả lời giờ đúng phút | 0/1 | 2/2 |

Giới hạn: mỗi phiên chỉ có 2–3 câu hỏi giờ, đo một lần, nên đây là bằng chứng lỗi đã hết trong
phiên đo chứ chưa phải tỉ lệ ổn định.

Cột "Trước" (commit trước bài B) chưa đo bằng giọng; số liệu trước/sau của bài B hiện dựa trên
bảng offline ở mục 5.1.

Trích transcript lượt B3 (`logs/transcript-0d25faed.jsonl`, rút gọn trường `answer`):

```text
{"role": "user", "text": "Điểm cập nhập"}
{"role": "user", "text": "ngày mười tháng mười hai, hạn phúc khảo là đến ngày nào?"}
{"role": "tool", "text": "search_knowledge", "arguments": {"query": "hạn phúc khảo"}, "result": {"found": true, "results": [{"question": "Phúc khảo, phúc tra hay khiếu nại điểm trong thời hạn bao lâu?", "answer": "Sinh viên được đề nghị phúc tra hoặc khiếu nại điểm trong vòng 7 ngày kể từ khi điểm học phần được cập nhật vào tài khoản. …", "score": 0.787}]}}
{"role": "tool", "text": "get_datetime", "arguments": {"base_date": "10/12", "add_days": 7}, "result": {"ok": true, "base": {"date": "10/12/2026", "weekday": "Thứ Năm"}, "add_days": 7, "target": {"date": "17/12/2026", "weekday": "Thứ Năm", "spoken": "Thứ Năm, ngày 17 tháng 12 năm 2026", "days_from_today": 5}}}
{"role": "assistant", "text": "Hạn phúc khảo tính từ ngày 10 tháng 12 là đến hết ngày 17 tháng 12 năm 2026. Bạn cần hỏi thêm gì không?"}
```
