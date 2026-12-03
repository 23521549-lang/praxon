# Spec kỹ thuật — giai đoạn Tin cậy (BẢN NHÁP)

> **Trạng thái: BẢN NHÁP — chưa qua cổng spec.** Soạn 02/12/2026 theo lộ trình sửa cùng ngày (Thuận duyệt bản song song: thêm giai đoạn Tin cậy sau giai đoạn 1, chạy song song chặng hạ tầng 2a). Bản FINAL hoàn tất sau khi cổng 1 chốt (số liệu 11.2 m1–m5 + lần chạy full 13.1 + verdict 13.3 FINAL) rồi chạy cổng spec §8. Mục chưa có đầu vào ghi `CHƯA CÓ — chờ <nguồn>`, không bịa số (tiền lệ 13.2).
>
> - Thời gian: 7/12/2026–3/1/2027 (4 tuần). Cổng ra: cổng Tin cậy 3/1/2027 (§7). Cầu dao 50%: 19/12/2026 (§6.3).
> - Song song: chặng hạ tầng 2a (proxy/log/adapter) — module rời nhau, tối đa 2 làn code; lượt đo GPU xếp hàng tuần tự trên một tài khoản Kaggle.
> - Cơ sở viết: `feat/integration` ở `275712e` (02/12/2026); bộ luật tầng tin cậy duyệt 10/11/2026; số đo 12.2 (bảy điều kiện BPIC 2015, commit `583274e`); manifest 11.2 P1 tenant m1 (02/12/2026, kiểm trực tiếp từ file).

## 0. Bảng phụ thuộc — mục CHƯA CÓ trong bản nháp

| Mục trong spec | Trạng thái ở bản nháp | Chờ nguồn |
|---|---|---|
| §2 Phân tích lỗi theo lớp (FP theo mẫu luật, FN, ô nhiễm chéo tenant, tỉ lệ đề xuất trùng, độ chính xác duyệt của Governor) | CHƯA CÓ (mới có m1 sơ bộ) | 11.2 m2–m5 xong + 11.4 phân tích |
| §2 Verdict cổng 1 + điều kiện sản xuất được chọn | CHƯA CÓ | 13.3 FINAL |
| §2 Số bảy điều kiện trên bộ chuẩn bán tổng hợp | CHƯA CÓ | Lần chạy full 13.1 |
| §4 Thứ tự ưu tiên đòn bẩy theo đóng góp lỗi đo được | CHƯA CÓ (khung đòn bẩy đã viết; thứ tự chờ phân tích lỗi) | §2 |
| §5 Ngưỡng đăng ký trước cho từng đòn bẩy | Khung đã viết; con số đăng ký trong plan Tin cậy sau khi §2 có số | Plan Tin cậy |

## 1. Mục tiêu và ranh giới

Giai đoạn Tin cậy leo **tầng độ tin cậy** của lõi học giai đoạn 1 từ mức đo được ở cổng 1 lên **L90** (đích cổng), đặt nền cho L95 (cổng 3) và L98 (cổng 4). Bộ luật tầng (duyệt 10/11/2026, Thuận chọn L90 làm cửa thương mại):

- **L100** — 0 lỗi, chỉ cho đảm bảo an toàn kiểm được bằng máy; một vi phạm là chặn phát hành. Giai đoạn này không được phá L100 ở bất kỳ vòng sửa nào (mọi cổng máy của repo xanh mới trình).
- **L98** — tỉ lệ lỗi ≤2% (luật áp lên trace thật của khách).
- **L95** — tỉ lệ lỗi ≤5% (chuẩn: precision/recall trên gold + F1 DOCUMENT ≥0,95).
- **L90** — tỉ lệ lỗi ≤10% kèm review người (cửa thương mại).
- Một tầng chỉ tính là đạt khi **cận trên khoảng tin cậy 95% của tỉ lệ lỗi nằm dưới trần** của tầng. Điều kiện phát hành = L100 đủ + L90 + review người + giám sát; F1 ≥0,98 là mục tiêu stretch.

**Thuộc giai đoạn Tin cậy:** phân tích lỗi của vòng học (Reflector → Curator → Governor → Applier/Promoter) trên dữ liệu giai đoạn 1; các đòn bẩy §4; đo lại toàn bộ sau mỗi vòng sửa theo giao thức §5; verdict tầng tại cổng.

**Không thuộc:** proxy/log/adapter (2a), playbook/procedural (2b), đa tenant/SSO/audit (Platform), thay mô hình (ranh giới cứng 9/11/2026: giữ Qwen3-8B, không API trả phí, không mô hình lớn hơn), kiểm chứng tổng quát bằng BPIC 2019 (Thuận quyết 10/11/2026 chưa cần; chỉ mở lại nếu Thuận quyết khác).

## 2. Xuất phát điểm — số liệu cổng 1

**Đã có (đã chạy thử / đã kiểm nguồn):**

- Đo 12.2, bảy điều kiện × 5 tenant BPIC 2015 (35/35 succeeded): điều kiện tốt nhất "Tài liệu cộng dữ liệu" F1 0,2570, vi phạm 0,3288; "Gộp chung" tệ nhất F1 0,2257, vi phạm 0,4333. Kết luận vững: gộp chung rõ ràng tệ; đồng thuận hơn cách ly; luật tài liệu luôn giảm vi phạm. Hiệu năng tuyệt đối thấp (recall ~0,19) — nút thắt là chất lượng phát hiện luật.
- 11.2 P1, điều kiện Gộp chung, tenant m1 (02/12/2026, manifest kiểm trực tiếp): precision 0,4309 [0,3957–0,4634], recall 0,1694 [0,1540–0,1875], violation_rate 0,4255 [0,3902–0,4621], negative_transfer 0,4255 [0,3875–0,4634]; 894 fact đo, 156 khóa mới so với 738 fact đầu vào gộp chung. Cận trên CI của violation 46,2% — dưới L90 rất xa ở điều kiện tệ nhất.
- **Phát hiện cơ chế đo (02/12/2026, đã chạy thử):** chỉ số m1 trùng tuyệt đối chỉ số tính riêng trên 738 fact đầu vào (cả bốn chỉ số trùng tới 4 chữ số thập phân; đối chiếu độc lập tại máy local). Cơ chế: fact vòng học ghi ra mang trạng thái `trial` (mặc định của payload), `compute_metrics` chỉ tính fact `active`, và một vòng học duy nhất không có bước nâng trial→active — nên fact học thêm vô hình với chỉ số; chỉ fact đầu vào bị đóng (RETIRE/CONTRADICT) mới làm chỉ số đổi. Hệ quả: verdict tầng không đo được bằng một vòng học; giao thức §5 phải chạy nhiều vòng có nâng cấp (trial tích lũy bằng chứng qua các vòng, nâng active khi hậu nghiệm Beta qua ngưỡng promote đăng ký trước) rồi mới đo. Cổng ra của task 11.2 (bản ghi run đầy đủ) không bị ảnh hưởng; phân tích 11.4 đo chất lượng fact trial + mô phỏng nâng cấp từ checkpoint sẵn có, không cần GPU thêm.

**CHƯA CÓ — chờ 11.2 m2–m5 + 11.4:** phân tích lỗi theo lớp cho cả 5 tenant: (a) FP theo mẫu luật Declare; (b) FN theo mẫu; (c) tỉ lệ fact sai do ô nhiễm chéo tenant (điều kiện gộp/đồng thuận) so với fact sai do vòng học tự sinh; (d) tỉ lệ đề xuất trùng khóa qua các chunk (m1: 1.244 hàng fact từ vòng học chỉ thành 156 khóa mới — dấu hiệu trùng lặp lớn, cần đo chính xác); (e) độ chính xác của quyết định AUTO_APPROVE của Governor (tỉ lệ fact được duyệt mà đúng trên phần đo).

**CHƯA CÓ — chờ 13.3 FINAL:** verdict cổng 1 và điều kiện sản xuất (điều kiện dùng để xét tầng tại cổng Tin cậy). Spec này không tự chọn điều kiện; verdict tầng tại cổng tính trên điều kiện sản xuất do 13.3 FINAL xác nhận, đồng thời báo cáo đủ bảy điều kiện để không giấu điều kiện yếu.

**CHƯA CÓ — chờ lần chạy full 13.1:** số bảy điều kiện trên bộ chuẩn bán tổng hợp (nền so sánh rẻ cho vòng sửa §5).

## 3. Định nghĩa "tỉ lệ lỗi" cho verdict tầng

Tầng đo trên vòng học luật từ trace (đường TRACE), phần đo (measure split) không bao giờ dùng để chỉnh tham số:

- **Đơn vị đo là chuỗi vòng có nâng cấp, không phải một vòng:** fact học ra ở trạng thái `trial`; qua các vòng tiếp theo fact trial tích lũy bằng chứng (số đếm ủng hộ/phản đối trên trace học) và được nâng `active` khi hậu nghiệm Beta qua ngưỡng promote đăng ký trước trong plan. Chỉ số tính trên tập fact `active` sau vòng cuối của chuỗi. Số vòng của chuỗi (đề xuất: 3) và ngưỡng promote đăng ký trong plan Tin cậy trước khi đo, giữ nguyên qua mọi lượt khẳng định. Một vòng đơn độc không dùng để xét tầng (phát hiện §2: fact trial vô hình với chỉ số).

- **Tỉ lệ lỗi chính:** `violation_rate` trên phần đo — tỉ lệ fact đang tin mà vi phạm trên trace đo. L90 đạt khi cận trên CI 95% (bootstrap, cùng cách tính của driver 11.2) ≤ 0,10.
- **Điều kiện phụ bắt buộc:** `negative_transfer` cận trên CI ≤ 0,10 (học không được làm tệ hơn nền đầu vào quá trần); precision và recall báo cáo kèm, recall không được thấp hơn recall cổng 1 của cùng điều kiện quá 0,02 tuyệt đối (chặn đường "đạt tầng bằng cách không học gì").
- **L100:** toàn bộ cổng máy repo xanh (lint, mypy strict, import contracts, test, coverage ≥85%) trên kết quả ghép của giai đoạn; không bất biến nào bị phá (cách ly tenant, log chỉ thêm, cổng duyệt từng tầng memory).
- Đường DOCUMENT (trích luật từ văn bản) đo riêng bằng F1 6.5; tầng L95 về sau yêu cầu F1 DOCUMENT ≥0,95 — giai đoạn này chỉ sửa trần mềm của đường tài liệu (§4.2) và đo lại F1, không đặt đích tầng cho đường tài liệu tại cổng Tin cậy.

## 4. Đòn bẩy cải tiến

Mỗi đòn bẩy: cơ chế, bằng chứng cần trước khi áp, cổng ra bằng máy. Thứ tự ưu tiên chốt trong plan Tin cậy theo đóng góp lỗi đo ở §2 — đòn bẩy không có đóng góp lỗi đo được thì không làm.

### 4.1 Hiệu chỉnh ngưỡng Governor

Cơ chế: Governor duyệt candidate theo hậu nghiệm Beta/Wilson trên số đếm ủng hộ/phản đối; ngưỡng hiện tại chưa hiệu chỉnh theo phân bố lỗi thật của BPIC. Hiệu chỉnh: quét ngưỡng trên phần validation tách từ train (không chạm phần đo), chọn ngưỡng tối ưu precision tại trần violation đăng ký trước, khóa ngưỡng vào cấu hình có `config_hash`. Cổng ra: đo lại toàn bộ §5 — violation CI trên giảm, recall không phá điều kiện phụ §3.

### 4.2 Trần cứng cho đường tài liệu

Cơ chế: `reflect_document` còn trần mềm trong prompt (cùng mẫu lỗi đã sửa ở đường trace bằng FIX 4 — `maxItems` trong schema sinh từ cùng tham số với prompt). Áp cùng mẫu: `document_output_schema(max_rules)`, prompt sinh từ tham số, vượt trần = vi phạm lược đồ. Cổng ra: test tái hiện lô vượt trần đỏ trước/xanh sau; F1 6.5 đo lại không thoái cấp.

### 4.3 Khử trùng chéo chunk trong Curator

Cơ chế: Curator hiện khử trùng candidate với fact đầu vào, không khử trùng chéo giữa các chunk — cùng một luật được đề xuất lặp qua nhiều chunk, mỗi lần qua Governor riêng, fact trùng khóa ghi đè nhau (m1: 1.244 hàng → 156 khóa mới). Khử trùng theo (scope, canonical_key) trong toàn vòng học trước Governor: gộp số đếm ủng hộ của các đề xuất trùng thành một candidate. Cổng ra: số candidate giảm đo được; precision không giảm; đo lại §5.

### 4.4 Cổng chống negative transfer theo tenant

Cơ chế: trước khi Promoter đưa fact lên phạm vi global, kiểm fact trên phần validation của tenant đích (tách từ train của tenant đó): fact làm tăng violation trên validation quá ngưỡng đăng ký trước thì không promote, ghi lý do vào event. Cổng ra: negative_transfer CI trên giảm về ≤0,10; không fact global nào qua mà chưa qua cổng validation (test bằng máy).

### 4.5 Chọn điều kiện theo bằng chứng (gộp/đồng thuận/cách ly)

Cơ chế: 12.2 đã chứng minh gộp chung tệ nhất, đồng thuận hơn cách ly. Nếu 13.3 FINAL chưa chốt điều kiện sản xuất, giai đoạn này đo lại ba điều kiện ứng viên trên cùng giao thức §5 và đề xuất điều kiện sản xuất bằng số liệu (quyết định của Thuận ở cổng). Không đổi điều kiện giữa chừng để "đạt tầng" — điều kiện xét tầng đăng ký trước khi đo vòng cuối.

### 4.6 Ngân sách batch và lấy mẫu lặp của Reflector

Cơ chế: batch 10 trajectory/lần gọi hiện tại; hai biến thể đo được: (a) batch lớn hơn (ít lần gọi, nhiều ngữ cảnh mỗi lần) trong trần token đã đăng ký; (b) lấy mẫu lặp k lần cùng batch + bỏ phiếu theo khóa luật (tốn token gấp k — chỉ xét nếu (a) và các đòn bẩy rẻ hơn không đủ). Mỗi biến thể đăng ký trước: chi phí token dự kiến, tiêu chí giữ/bỏ (violation CI trên giảm ít nhất 0,03 tuyệt đối mà recall không phá §3). Cổng ra: đo §5; biến thể không đạt tiêu chí thì bỏ, ghi verdict.

## 5. Giao thức đo lại

1. **Đăng ký trước mỗi vòng:** đòn bẩy, thay đổi cụ thể, ngưỡng/tiêu chí giữ-bỏ, điều kiện đo, seed — viết vào plan Tin cậy trước khi chạy; đổi tiêu chí sau khi thấy số = đổi giao thức, trình Thuận quyết.
2. **Sàng lọc rẻ trước, khẳng định đắt sau:** vòng sửa sàng lọc trên bộ bán tổng hợp + một tenant BPIC (m1) bằng driver 11.2 (checkpoint/resume có sẵn); chỉ biến thể qua sàng lọc mới đo khẳng định đủ 5 tenant × điều kiện sản xuất. Một lượt khẳng định BPIC đầy đủ là chuỗi 3 vòng × 5 tenant ≈ 18 giờ GPU (một vòng 5 tenant ≈ 6 giờ); quota 30 giờ/tuần cho tối đa 1 lượt khẳng định đầy đủ/tuần cộng sàng lọc — plan xếp lịch đo theo ngân sách này, lượt đo của làn 2a xếp hàng chung. Mô phỏng nâng cấp từ checkpoint sẵn có (không GPU) dùng để sàng lọc ngưỡng promote trước khi đốt lượt khẳng định.
3. **Cùng khóa tái lập:** mọi lượt đo ghi `code_commit`, `config_hash`, `data_hash`, seed 42, manifest JSON; verdict tầng chỉ từ manifest của lượt khẳng định.
4. **Không chỉnh trên phần đo:** mọi hiệu chỉnh (ngưỡng, prompt, batch) chỉ dùng train/validation; phần đo chỉ đọc ở lượt khẳng định.
5. **Không thoái cấp:** vòng sửa làm bất kỳ chỉ số §3 nào tệ hơn ngoài khoảng CI thì vòng đó bị loại, quay lại cấu hình trước (checkpoint + manifest cho phép quay lại nguyên trạng).

## 6. Rủi ro và cầu dao

### 6.1 Bảng rủi ro

| # | Rủi ro | Mức | Cách giữ | Dấu hiệu theo dõi | Hạn kiểm |
|---|---|---|---|---|---|
| R1 | 4 tuần không đủ leo từ violation ~0,43 (gộp chung) xuống ≤0,10 | Cao | Đích xét trên điều kiện sản xuất (12.2: điều kiện tốt nhất violation 0,3288 — vẫn cần giảm 3 lần); cầu dao 50% §6.3; thứ tự cắt §6.2 | Sau vòng khẳng định đầu tiên, violation CI trên chưa xuống dưới 0,25 | Cầu dao 19/12/2026 |
| R2 | Đạt tầng bằng cách học ít đi (recall sụp) | Trung bình | Điều kiện phụ recall §3 (không thấp hơn cổng 1 quá 0,02) | Recall giảm trong khi violation giảm | Mỗi lượt khẳng định |
| R3 | Chỉnh tham số lén trên phần đo qua nhiều vòng sàng lọc | Trung bình | §5.4: sàng lọc chỉ trên train/validation + m1; khẳng định trên đủ 5 tenant; đăng ký trước §5.1 | Biến thể thắng ở m1 nhưng thua ở tenant khác | Mỗi lượt khẳng định |
| R4 | Hết quota GPU vì hai làn đo chung | Nhẹ | Ngân sách đo §5.2; sàng lọc rẻ; checkpoint/resume của driver | Quota tuần còn dưới 6 giờ trước lượt khẳng định | Hàng tuần |
| R5 | Đòn bẩy phá L100 (bất biến/cổng máy) | Nhẹ | Mọi vòng qua đủ cổng máy trước khi đo; không thoái cấp §5.5 | Cổng máy đỏ sau một vòng sửa | Mỗi vòng |
| R6 | Điều kiện sản xuất chưa chốt khi tới vòng cuối | Nhẹ | §4.5: đo ba ứng viên, Thuận chốt ở cổng; điều kiện xét tầng đăng ký trước vòng cuối | 13.3 FINAL không nêu điều kiện | Trước vòng khẳng định cuối |

### 6.2 Thứ tự cắt của giai đoạn

Cắt theo thứ tự: (1) đòn bẩy 4.6(b) lấy mẫu lặp; (2) đòn bẩy 4.6(a) batch lớn; (3) đích phụ F1 đường tài liệu (giữ sửa trần cứng 4.2, bỏ đo F1 mở rộng). Không bao giờ cắt: giao thức đo §5, điều kiện phụ §3, cổng máy L100, phân tích lỗi §2.

### 6.3 Cầu dao 50% — 19/12/2026

Giữa giai đoạn: nếu sau lượt khẳng định đầu tiên violation CI trên (điều kiện sản xuất) chưa xuống dưới 0,25, cầu dao nhảy — dừng vòng sửa, báo cáo trung thực đóng góp từng đòn bẩy đã đo, đề xuất cắt phạm vi theo §6.2 hoặc đổi đích cổng (quyết định của Thuận), không tự nới tầng.

## 7. Cổng Tin cậy — 3/1/2027

Đạt khi đồng thời:

1. **L90:** cận trên CI 95% của `violation_rate` ≤ 0,10 trên phần đo BPIC 2015, điều kiện sản xuất, đủ 5 tenant (verdict từ manifest lượt khẳng định).
2. **Không negative transfer quá trần:** cận trên CI của `negative_transfer` ≤ 0,10 cùng lượt đo.
3. **Recall giữ:** recall không thấp hơn recall cổng 1 cùng điều kiện quá 0,02 tuyệt đối.
4. **L100 nguyên vẹn:** toàn bộ cổng máy xanh trên kết quả ghép; không bất biến nào phá.
5. **Tái lập:** chạy lại lượt khẳng định từ manifest (cùng khóa) cho verdict trùng.

Nếu cổng 1 đã đo được L90 trên điều kiện sản xuất, đích cổng Tin cậy nâng lên L95 (cận trên CI ≤ 0,05) — điều kiện này đăng ký tại plan Tin cậy ngay khi verdict cổng 1 có, trước mọi vòng sửa.

## 8. Cổng spec — bảng câu hỏi review

Theo tiền lệ cổng spec giai đoạn 1 và §9 của spec 2a: chạy theo vòng tới khi mọi câu Đạt và không còn rủi ro trung bình/nặng chưa có cách giữ. Kết quả để trống tới khi chạy cổng (ở FINAL).

| # | Câu hỏi | Kết quả |
|---|---|---|
| 1 | Tỉ lệ lỗi và verdict tầng có tính hoàn toàn bằng máy từ manifest, không qua mô hình chấm? | — |
| 2 | Có đường nào chỉnh tham số trên phần đo (measure split) không? | — |
| 3 | Mọi đòn bẩy có đóng góp lỗi đo được ở §2 trước khi làm không? | — |
| 4 | Tiêu chí giữ/bỏ của từng đòn bẩy có đăng ký trước khi đo không? | — |
| 5 | Có đòn bẩy nào phá L100 (bất biến, cổng máy, cách ly tenant) không? | — |
| 6 | Recall có bị hy sinh để đạt tầng không (điều kiện phụ §3 kiểm được bằng máy)? | — |
| 7 | Điều kiện xét tầng có đăng ký trước vòng khẳng định cuối không? | — |
| 8 | Ngân sách GPU của các lượt đo có nằm trong quota 30 giờ/tuần tính cả làn 2a không? | — |
| 9 | Mô hình vẫn là Qwen3-8B, không API trả phí, không hard-code chuỗi theo ngôn ngữ? | — |
| 10 | Cầu dao 50% có dấu hiệu nhảy đo được bằng máy và hạn kiểm không? | — |
| 11 | Mỗi con số trong spec có gắn mức bằng chứng (đã chạy thử / đã kiểm nguồn / giả thuyết)? | — |
| 12 | Còn rủi ro nào ở mức trung bình hoặc nặng chưa có cách giữ và hạn kiểm? | — |

## Phụ lục — Nguồn đã kiểm

| # | Khẳng định | Mức | Bằng chứng |
|---|---|---|---|
| 1 | Bộ luật tầng L100/L98/L95/L90, luật CI, L90 là cửa thương mại, điều kiện phát hành | Đã kiểm nguồn | Quyết định Thuận 10/11/2026 (bản ghi bộ luật tầng tin cậy) |
| 2 | Số đo 12.2 bảy điều kiện BPIC 2015 | Đã chạy thử | `docs/plans/phase-1-core/ket-qua-do-bpic2015.json`, commit `583274e`; báo cáo 13.2 |
| 3 | Chỉ số m1 điều kiện Gộp chung + 156 khóa mới/738 fact đầu vào | Đã chạy thử | Manifest 11.2 P1 lượt 02/12/2026 (`275712e`), kiểm trực tiếp từ file |
| 4 | Trần mềm đường tài liệu cùng mẫu lỗi FIX 4 đường trace | Đã kiểm nguồn | `reflect_document` + `document_output_schema()` tại `275712e`; FIX 4 (merge `4caf5b2`) |
| 5 | Curator không khử trùng chéo chunk | Đã kiểm nguồn | Đường `curate` trong driver 11.2 tại `275712e`; số m1 ở mục 3 |
| 6 | Ranh giới cứng mô hình 8B / không API trả phí | Đã kiểm nguồn | Quyết định Thuận 9/11/2026 |
| 7 | Lộ trình sửa: giai đoạn Tin cậy 7/12/2026–3/1/2027 song song hạ tầng 2a, cổng 3/1/2027 | Đã kiểm nguồn | Thuận duyệt 02/12/2026 (bản song song) |
