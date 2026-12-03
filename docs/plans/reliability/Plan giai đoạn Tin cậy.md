# Plan giai đoạn Tin cậy — leo tầng độ tin cậy

02/12/2026 · **trạng thái: bản nháp — chờ cổng spec Tin cậy qua rồi mới code (quy tắc 1)**

Chia từ `docs/specs/reliability/Spec kỹ thuật — giai đoạn Tin cậy.md` (bản nháp 02/12/2026) và lộ trình sửa 02/12/2026. Thứ tự đòn bẩy trong plan này là **tạm thời**: chốt lại theo đóng góp lỗi đo được ở plan con R1 (phân tích 11.4) trước khi code bất kỳ đòn bẩy nào — đòn bẩy không có đóng góp lỗi đo được thì bỏ khỏi plan.

**Khẩu phần:** 7/12/2026–3/1/2027, bốn tuần. **Cổng ra:** cổng Tin cậy 3/1/2027.
**Kiểm cầu dao 50%:** 19/12/2026 — sau lượt khẳng định đầu tiên, violation CI trên (điều kiện sản xuất) chưa dưới 0,25 thì cầu dao nhảy (spec §6.3).
**Song song:** chặng hạ tầng 2a (module rời nhau). Lượt đo GPU xếp hàng chung một tài khoản Kaggle.

## Cổng Tin cậy phải đạt gì

Lấy nguyên từ spec §7:

1. L90: cận trên CI 95% của `violation_rate` ≤ 0,10 trên phần đo BPIC 2015, điều kiện sản xuất, đủ 5 tenant, sau chuỗi vòng có nâng cấp (spec §3).
2. Cận trên CI của `negative_transfer` ≤ 0,10 cùng lượt đo.
3. Recall không thấp hơn recall cổng 1 cùng điều kiện quá 0,02 tuyệt đối.
4. L100 nguyên vẹn: toàn bộ cổng máy xanh trên kết quả ghép.
5. Chạy lại lượt khẳng định từ manifest cho verdict trùng.

## Năm plan con

| # | Plan con | Tuần | Cổng ra của plan con | Cắt được không |
| --- | --- | --- | --- | --- |
| R1 | Phân tích lỗi và đăng ký giao thức | 1 | Bảng đóng góp lỗi theo lớp cho 5 tenant + thứ tự đòn bẩy chốt bằng số; giao thức chuỗi vòng (số vòng, ngưỡng promote, điều kiện xét tầng) đăng ký trước | Không bao giờ |
| R2 | Đòn bẩy cơ chế rẻ: trần cứng tài liệu, khử trùng chéo chunk | 1–2 | Hai sửa đổi qua cổng máy; sàng lọc m1 + bán tổng hợp có verdict giữ/bỏ từng sửa | Bỏ khử trùng nếu đóng góp lỗi đo được bằng 0 |
| R3 | Hiệu chỉnh Governor và cổng chống negative transfer | 2–3 | Ngưỡng khóa vào cấu hình có `config_hash`; cổng validation chặn promote đo được bằng test; sàng lọc có verdict | Không bao giờ |
| R4 | Điều kiện sản xuất và ngân sách batch | 3 | Điều kiện sản xuất chốt bằng số (hoặc xác nhận của 13.3 FINAL); biến thể batch có verdict giữ/bỏ | Bỏ biến thể batch |
| R5 | Đo khẳng định và verdict cổng | 4 | Manifest lượt khẳng định đủ 5 tenant; verdict tầng theo spec §7; chạy lại ra trùng | Không bao giờ |

Thứ tự cắt khi cầu dao nhảy (spec §6.2): lấy mẫu lặp Reflector (không nằm trong plan này, chỉ mở nếu R2–R4 không đủ) → biến thể batch R4 → đích phụ F1 đường tài liệu. Không bao giờ cắt: giao thức đo, điều kiện phụ recall/negative transfer, cổng máy.

---

## Plan con R1 — Phân tích lỗi và đăng ký giao thức

**Tuần:** 1 · **Trạng thái: chưa làm**
**Mục tiêu:** biết lỗi nằm ở đâu bằng số, trước khi sửa bất cứ thứ gì; đăng ký giao thức đo của cả giai đoạn.
**Cổng ra:** bảng đóng góp lỗi (FP/FN theo mẫu Declare, FP do đầu vào so với do vòng học, độ chính xác khóa mới, độ chính xác duyệt Governor, tỉ lệ đề xuất trùng) cho 5 tenant từ manifest 11.2 + checkpoint; mô phỏng nâng cấp trial→active từ checkpoint cho đường cong violation theo ngưỡng promote; văn bản đăng ký giao thức (số vòng chuỗi = 3, ngưỡng promote, điều kiện xét tầng, tiêu chí giữ/bỏ từng đòn bẩy) khóa bằng commit.
**Bất biến chạm tới:** phần đo không dùng để chỉnh tham số (mô phỏng chỉ đọc train/validation + checkpoint).
**Phụ thuộc:** 11.4 (phân tích cổng 1) và 13.3 FINAL (điều kiện sản xuất ứng viên).
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| R1.1 | Chạy phân tích lỗi theo lớp trên manifest 11.2 đủ 5 tenant (script phân tích: FP/FN theo mẫu, khóa mới đúng/sai, FP đầu vào so với FP vòng học, FP theo scope) | Bảng số cho 5 tenant in ra từ một lệnh; chạy lại ra đúng bảng | chưa làm | chưa review |
| R1.2 | Mô phỏng nâng cấp: từ checkpoint từng tenant, áp luật promote (hậu nghiệm Beta trên bằng chứng train qua ngưỡng ứng viên) lên fact trial, tính bốn chỉ số theo từng ngưỡng ứng viên | Đường cong violation/recall theo ngưỡng in ra; ngưỡng chọn được bằng tiêu chí đăng ký trước (violation CI trên thấp nhất với recall không phá spec §3) | chưa làm | chưa review |
| R1.3 | Đo độ chính xác duyệt của Governor: tỉ lệ candidate AUTO_APPROVE mà khóa thuộc đáp án tham chiếu, theo tenant và theo mẫu luật | Bảng số từ checkpoint decisions + đáp án; chạy lại ra đúng | chưa làm | chưa review |
| R1.4 | Đăng ký giao thức: số vòng chuỗi, ngưỡng promote, điều kiện xét tầng, tiêu chí giữ/bỏ R2–R4, lịch đo theo ngân sách GPU; chốt thứ tự đòn bẩy theo đóng góp lỗi R1.1–R1.3 | Văn bản đăng ký khóa bằng commit trước mọi lượt đo của R2 | chưa làm | chưa review |

## Plan con R2 — Đòn bẩy cơ chế rẻ

**Tuần:** 1–2 · **Trạng thái: chưa làm**
**Mục tiêu:** đóng hai lỗ cơ chế đã biết mà không cần hiệu chỉnh: trần mềm đường tài liệu và đề xuất trùng chéo chunk.
**Cổng ra:** hai sửa đổi qua đủ cổng máy; sàng lọc (bán tổng hợp + m1, chuỗi vòng theo giao thức R1.4) cho verdict giữ/bỏ từng sửa theo tiêu chí đăng ký.
**Bất biến chạm tới:** hợp đồng trần schema (vượt trần = vi phạm lược đồ, tiền lệ FIX 4); candidate vẫn qua Governor từng cái (khử trùng gộp bằng chứng, không bỏ cổng duyệt).
**Phụ thuộc:** R1.4 (tiêu chí giữ/bỏ).
**Thứ tự cắt:** bỏ R2.2 nếu R1.1 đo đóng góp trùng lặp bằng 0.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| R2.1 | Trần cứng đường tài liệu: `document_output_schema(max_rules)` gắn `maxItems`, prompt sinh dòng trần từ cùng tham số; vượt trần = vi phạm lược đồ | Test tái hiện lô vượt trần đỏ trước/xanh sau; F1 6.5 đo lại không thấp hơn trước sửa ngoài CI | chưa làm | chưa review |
| R2.2 | Khử trùng chéo chunk trong Curator: gộp đề xuất trùng (scope, canonical_key) trong toàn vòng thành một candidate với số đếm bằng chứng cộng dồn | Test: cùng luật đề xuất ở 3 chunk cho đúng 1 candidate với bằng chứng cộng dồn; số candidate trên m1 giảm đo được; cổng máy xanh | chưa làm | chưa review |
| R2.3 | Sàng lọc R2.1 + R2.2 (từng sửa riêng và ghép): chuỗi vòng trên bán tổng hợp + m1 | Manifest sàng lọc; verdict giữ/bỏ theo tiêu chí R1.4 ghi vào plan | chưa làm | chưa review |

## Plan con R3 — Hiệu chỉnh Governor và cổng chống negative transfer

**Tuần:** 2–3 · **Trạng thái: chưa làm**
**Mục tiêu:** ngưỡng duyệt khớp phân bố lỗi thật; fact global không qua được nếu làm tệ tenant đích.
**Cổng ra:** ngưỡng Governor khóa trong cấu hình (`config_hash` đổi có chủ ý, ghi lý do); cổng validation có test chặn; sàng lọc có verdict.
**Bất biến chạm tới:** Governor vẫn là phép tính trên số đếm/điều kiện khai báo (không phán đoán mô hình); phần đo không chạm vào hiệu chỉnh.
**Phụ thuộc:** R1.2 (đường cong ngưỡng), R1.4.
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| R3.1 | Quét ngưỡng Governor trên validation tách từ train (5 tenant): chọn ngưỡng theo tiêu chí R1.4; khóa ngưỡng + tiên nghiệm vào cấu hình | Bảng quét in ra; cấu hình khóa có `config_hash` mới; chạy lại quét ra đúng ngưỡng | chưa làm | chưa review |
| R3.2 | Cổng chống negative transfer: Promoter kiểm fact global trên validation của tenant đích; tăng violation quá ngưỡng đăng ký thì không promote, ghi event lý do | Test: fact global làm tăng violation validation bị chặn và có event; fact không tăng qua được; cổng máy xanh | chưa làm | chưa review |
| R3.3 | Sàng lọc R3.1 + R3.2 ghép trên R2 đã giữ | Manifest sàng lọc; verdict theo R1.4; negative_transfer CI trên giảm đo được so với trước R3 | chưa làm | chưa review |

## Plan con R4 — Điều kiện sản xuất và ngân sách batch

**Tuần:** 3 · **Trạng thái: chưa làm**
**Mục tiêu:** chốt điều kiện xét tầng bằng số; thử biến thể batch nếu còn ngân sách đo.
**Cổng ra:** điều kiện sản xuất có văn bản chốt (số đo ba ứng viên hoặc xác nhận 13.3 FINAL); biến thể batch giữ/bỏ có verdict.
**Bất biến chạm tới:** điều kiện xét tầng đăng ký trước vòng khẳng định cuối, không đổi sau khi thấy số khẳng định.
**Phụ thuộc:** R1.4, 13.3 FINAL.
**Thứ tự cắt:** bỏ R4.2 trước.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| R4.1 | Đo ba điều kiện ứng viên (Tài liệu cộng dữ liệu, Đồng thuận, Cách ly) bằng chuỗi vòng trên m1 + một tenant nữa; đề xuất điều kiện sản xuất | Bảng bốn chỉ số kèm CI cho từng ứng viên; văn bản chốt điều kiện khóa bằng commit | chưa làm | chưa review |
| R4.2 | Biến thể batch Reflector (batch 20 so với 10) trong trần token đăng ký: sàng lọc m1 | Manifest sàng lọc; giữ chỉ khi violation CI trên giảm ≥0,03 tuyệt đối và recall không phá spec §3 | chưa làm | chưa review |

## Plan con R5 — Đo khẳng định và verdict cổng

**Tuần:** 4 · **Trạng thái: chưa làm**
**Mục tiêu:** một lượt đo khẳng định sạch cho verdict cổng Tin cậy.
**Cổng ra:** manifest khẳng định đủ 5 tenant × điều kiện sản xuất, chuỗi vòng theo giao thức; verdict tầng theo spec §7; chạy lại từ khóa manifest ra verdict trùng; báo cáo cổng trung thực (đạt/hụt từng điều kiện).
**Bất biến chạm tới:** cấu hình khóa trước lượt khẳng định (`config_hash`); không chỉnh gì giữa lượt khẳng định và lượt chạy lại.
**Phụ thuộc:** R2–R4 verdict đã ghi; cầu dao 19/12 đã qua hoặc đã xử lý.
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| R5.1 | Khóa cấu hình khẳng định (ngưỡng, điều kiện, số vòng, ngưỡng promote, seed 42); chạy chuỗi vòng khẳng định trên Kaggle đủ 5 tenant | Manifest 5 mục succeeded, 0 `budget_exceeded` ngoài dự kiến; checkpoint B2 đủ từng vòng | chưa làm | chưa review |
| R5.2 | Verdict tầng: tính năm điều kiện spec §7 từ manifest; chạy lại lượt khẳng định từ khóa đã khóa | Verdict chạy lại trùng verdict đầu; báo cáo cổng ghi rõ từng điều kiện đạt/hụt kèm số | chưa làm | chưa review |
| R5.3 | Ghép kết quả giai đoạn vào `feat/integration`: cổng máy toàn bộ trên kết quả ghép; báo cáo review cấp 2 | 13/13 cổng xanh trên merge; coverage ≥85% | chưa làm | chưa review |
