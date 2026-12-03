# Spec kỹ thuật — giai đoạn 2a (BẢN NHÁP)

> **Trạng thái: BẢN NHÁP — chưa qua cổng spec.** Đang làm FINAL trước tuần nghỉ theo lệnh Thuận 10/11/2026 (không chờ tuần nghỉ): các mục không bị chặn đã lấp ngày 10/11/2026 (xem §0); **đọc lại pháp lý chốt lần cuối đã xong 30/11/2026 — cả 4 văn kiện UNCHANGED so với 08/11/2026 (AppWorld README License ở commit `42b5bcf`, Anthropic Commercial Terms + Usage Policy, OpenAI Services Agreement §3.3(e) + Usage Policies); §4.3/§7.2/§7.3 đã lấp ngày 02/12/2026.** Bản FINAL hoàn tất sau khi 13.3 FINAL có verdict cổng 1 (§2) rồi chạy cổng spec §9. **Lộ trình sửa 02/12/2026 (Thuận duyệt bản song song): thêm giai đoạn Tin cậy sau giai đoạn 1; 2a chia hai chặng — hạ tầng 7/12/2026–3/1/2027 chạy song song giai đoạn Tin cậy, agent + baseline 4/1–31/1/2027; cổng 2 ngày 31/1/2027 kèm điều kiện tầng L90 (§1, §9).**
>
> - Task: 13.4, plan con 13. Cổng ra lúc FINAL: spec qua cổng spec của giai đoạn 2a (plan file dòng 309).
> - Cơ sở viết: `feat/integration` ở `711f595` (ngày viết: 8/11/2026). Trích dẫn code đã kiểm lại ngày 10/11/2026 với HEAD lúc đó `019d7dc` (diff `583274e..019d7dc` chỉ có 3 file tài liệu 12.3, không đổi code): `tool_gateway.py` và `V1__tables.sql` giống hệt `711f595`; `run_all.py` có refactor nhỏ nhưng bảng mã thoát không đổi; trích dẫn mã thoát đã sửa cho đúng file (xem §5.3, R7).
> - Nguồn đã đọc thật: roadmap (`docs/roadmap/Lộ trình — Enterprise Agentic.md`, dòng 50, 73, 77–83, 171, 181); spec lõi (`docs/specs/phase-1-core/Spec kỹ thuật — gói core.md`, dòng 21, 52, 95–98, 140, 255–275); plan giai đoạn 1 (dòng 309); báo cáo 13.2 (`docs/reports/ket-qua-giai-doan-1.md`); AppWorld `LICENSE` (SHA `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`, đọc qua GitHub connector ngày 8/11/2026) và hàm sinh `README_BEFORE_SHARING.md` (`src/appworld/common/crypto.py`, `pack_bundle`, SHA `5954e97f3c0686b09ae8f14f979917e81f332327`, đọc qua GitHub connector ngày 8/11/2026).
> - Quy tắc: mục chưa có đầu vào ghi `CHƯA CÓ — chờ <task>`, không bịa số hay kết luận (tiền lệ 13.2). Mọi giả định về kết quả giai đoạn 1 viết tường minh dạng "Giả định A<n>" (§10).

## 0. Bảng phụ thuộc — mục CHƯA CÓ trong bản nháp

| Mục trong spec 2a | Trạng thái ở bản nháp | Chờ task |
|---|---|---|
| §2 Động cơ / kết quả giai đoạn 1 (baseline, F1, bốn chỉ số theo tenant × điều kiện) | ĐÃ LẤP MỘT PHẦN 10/11/2026 (số đo 12.2 BPIC 2015 có; F1 6.5 + số bộ chuẩn bán tổng hợp + verdict cổng 1 còn CHƯA CÓ) | 13.3 FINAL (verdict cổng 1) + lần chạy full 13.1 (số bộ chuẩn bán tổng hợp) + đo lại 6.5 (F1 trích luật) |
| §6 Engine phục vụ mô hình 8B trên Kaggle (vLLM hay llama-server) | ĐÃ LẤP 10/11/2026: vLLM + GGUF, 42,4 tok/s (verdict 11.1) | — (đã có) |
| §5.3 Tái lập: `config_hash` / `data_hash` / `code_commit` khóa của lần đo | ĐÃ LẤP 10/11/2026: khóa 12.1 + data_hash + chạy lại 12.3 (reproducible) | — (đã có) |
| §2 Luật tri thức từ giai đoạn 1 (luật Wabo, trạng thái sau cổng Beta) | ĐÃ LẤP MỘT PHẦN 10/11/2026 (file 22 luật + verdict đo 9.1 giao thức v1; đo lại giao thức v2 7/31/33 đang chạy, kết quả chờ) | — (đã có một phần; kết quả v2 chờ) |
| §4.3 + §7.3 Điều khoản Claude Agent SDK + OpenAI Agents SDK | ĐÃ LẤP 02/12/2026 từ lần đọc lại chốt 30/11/2026: cả 4 văn kiện UNCHANGED so với 08/11/2026; kết luận 13.4 giữ nguyên (§4.3) | — (đã có) |
| §7.2 Mục License trong README chính của AppWorld | ĐÃ LẤP 02/12/2026: README HEAD vẫn `42b5bcf` như 08/11, mục License nguyên văn; câu "Training language models and serving their outputs do not constitute redistribution." đúng nguyên văn (§7.2) | — (đã có) |
| §9 Bảng cổng spec 2a (câu hỏi + kết quả từng vòng) | Viết ngay (theo tiền lệ 14 câu giai đoạn 1); kết quả các vòng để trống tới khi chạy cổng spec §9 (ở FINAL) | — (không phụ thuộc kết quả giai đoạn 1) |

## 1. Ranh giới 2a / 2b

Giai đoạn 2 chia hai nửa để cổng tool có trước khi có bất cứ thứ gì dựa vào nó (roadmap). **Lộ trình sửa 02/12/2026 (Thuận duyệt): thêm giai đoạn Tin cậy (7/12/2026–3/1/2027, cổng 3/1/2027 — leo tầng độ tin cậy tới L90 trên dữ liệu giai đoạn 1, spec riêng `docs/specs/reliability/`) chạy song song chặng hạ tầng của 2a; hai làn chạm module rời nhau (Tin cậy: Reflector/Governor/Curator; hạ tầng 2a: proxy/log/adapter), tối đa 2 làn code, lượt đo GPU xếp hàng tuần tự.** Ranh giới, theo bảng giai đoạn của roadmap (dòng 50), sửa lộ trình 02/12/2026 và spec lõi (dòng 21):

| Nửa | Nội dung | Cổng |
|---|---|---|
| **2a chặng hạ tầng (7/12/2026–3/1/2027, song song giai đoạn Tin cậy)** | Proxy MCP có quyền chặn; tạm dừng, dừng hẳn, trần ngân sách; adapter OpenAI; log mỗi tool call; phát lại bằng dòng lệnh | Cổng Tin cậy 3/1/2027 (của giai đoạn Tin cậy); chặng này không có cổng riêng |
| **2a chặng agent (4/1–31/1/2027)** | Agent thực thi trên AppWorld; baseline agent chưa học; vòng học trên trace AppWorld | Cổng 2 — 31/1/2027 (§9), gồm điều kiện tầng: luật agent học trên AppWorld giữ L90 |
| **2b — Học từ thực thi và giao diện tối thiểu (8/2–21/3/2027)** | Adapter Claude; giao diện tối thiểu; duyệt/chặn thành helpful/harmful; phát lại trong giao diện; playbook, procedural, skill | Cổng 3 — 21/3/2027, đích L95 (ngoài phạm vi tài liệu này) |

**Thuộc 2a, không thuộc 2b:**

- Proxy MCP thật trên giao diện `ToolGateway` (§3). Spec lõi viết "giai đoạn 2" chung cho cả phòng điều khiển; bản này vẽ ranh giới: proxy MCP là 2a, còn tầng playbook, tầng procedural, thư viện skill, induction gating là 2b (spec lõi dòng 140 giao luật playbook/procedural cho "giai đoạn 2" — roadmap giao chúng cho 2b; xem §10, Giả định A6).
- Adapter OpenAI (§4). Adapter Claude là 2b (roadmap dòng 50).
- Log mỗi tool call vào bảng `event` chỉ thêm + phát lại bằng dòng lệnh (§5). Phát lại trong giao diện là 2b.
- Agent thực thi trên AppWorld (§6). Tín hiệu helpful/harmful từ duyệt/chặn nuôi tầng playbook là 2b — 2a chỉ ghi lại quyết định, chưa dùng chúng để học.

**Không bao giờ cắt (roadmap, thứ tự cắt toàn dự án):** baseline và tái lập, cách ly tenant, cổng tool, log chỉ thêm, rà pháp lý trước khi bán. Thứ tự cắt của riêng 2a — xem §8.3.

## 2. Động cơ / kết quả giai đoạn 1

**Kết quả đo 12.2 (đã lấp ngày 10/11/2026):** lần đo BPIC 2015 một lần, bảy điều kiện, năm tenant (m1–m5): 35/35 cặp succeeded, exit 0, 80,4 giây, `published: true`. Trung bình 5 tenant (tính lại từ `docs/plans/phase-1-core/ket-qua-do-bpic2015.json`, commit `583274e`; F1 tính từ precision/recall từng cặp rồi lấy trung bình; khoảng tin cậy từng cặp nằm trong file JSON): Tài liệu cộng dữ liệu F1 **0,2570** (P 0,4065, R 0,1891), vi phạm **0,3288** (thấp nhất — thắng đồng thuận ở cả 5 tenant); Đồng thuận F1 0,2569, vi phạm 0,3333; Phủ quyết F1 0,2518, vi phạm 0,3465; Chỉ Declare = Cách ly F1 0,2496, vi phạm 0,4381; Bỏ phiếu F1 0,2474, vi phạm 0,4356; Gộp chung tệ nhất F1 **0,2257**, vi phạm 0,4333. Chênh lệch F1 đầu bảng nằm trong nhiễu (0,2570 so với 0,2569); kết luận vững: gộp chung rõ ràng tệ, đồng thuận rõ ràng hơn cách ly, luật tài liệu luôn giảm vi phạm. Hiệu năng tuyệt đối thấp (F1 ~0,26, recall ~0,19) — nút thắt là chất lượng phát hiện luật (xem luật Wabo dưới đây). Nguồn: báo cáo 13.2 (`docs/reports/ket-qua-giai-doan-1.md`) và file JSON lần đo (commit `583274e`). Không chép tay số từ bất cứ nguồn nào khác.

**CHƯA CÓ — F1 trích luật từ văn bản (6.5):** chờ chạy lại lệnh đo `python -m tools.measure_f1_text_to_ltl` (báo cáo 13.2 ghi rõ không chép số từ báo cáo review — lần đo 6.5 đã xong nhưng đầu ra lệnh chưa lưu thành file).

**CHƯA CÓ — số bảy điều kiện trên bộ chuẩn bán tổng hợp:** chờ lần chạy full 13.1 (chưa chạy lần nào).

**CHƯA CÓ — verdict cổng 1 (13.3 FINAL, sáu điều kiện).**

**Luật tri thức từ giai đoạn 1 (đã lấp ngày 10/11/2026):** file luật Wabo `docs/plans/phase-1-core/luat-tai-lieu-wabo.txt` — 22 luật, commit `8d680b8` (trích 115 luật lúc 2026-11-08T15:46:00Z, qua cổng Beta còn 22; tham số cổng ghi trong file: support 0,0, confidence 0,7, promote 0,95, prior 0,5). Dấu hiệu liệt kê còn nguyên trong file: 12/22 luật mở đầu bằng cùng một khái niệm (`01_HOOFD_015`) — cổng Beta vẫn cho qua. Verdict đo 9.1 (chiến dịch sửa lỗi liệt kê, giao thức 3 đoạn 7/12/33, 7 tiêu chí đăng ký trước): **không kỹ thuật nào đạt 7/7** — S1 4/7, S2 4/7, S3 2/7, S4 4/7, S5 4/7, S6 không train được, loop-back vòng 1 4/7, vòng 2 4/7 (vòng 2: lái grammar khôi phục recall — giữ 12/0/15, trích đúng câu 27/27, 100% luật giữ có căn cứ — nhưng điểm vẫn 4/7 vì đoạn 12 trần 0 cặp có căn cứ; ngân sách loop-back hết 2/2 vòng). Chẩn đoán: 7 tiêu chí như đã viết không phát hiện được lỗi liệt kê; lái grammar chuyển công việc trích sang phép tính trước; mù hướng còn nguyên. **Đo lại giao thức v2 (đang chạy, kết quả chưa có):** Thuận duyệt 10/11/2026 16:26 — giao thức v2 = đoạn 7/31/33 (đoạn 31 theo quy tắc "đoạn giàu căn cứ nhất", thay đoạn 12 trần 0); verdict v1 trên đây vẫn giữ nguyên cho giao thức cũ, chỉ cập nhật khi v2 có kết quả. Hướng tiếp theo: Thuận duyệt phương án T cho cổng train S6 lúc 10/11/2026 16:23 (cổng train = cổng 1–7 + phủ quyết Beta; đang chạy filter đếm số, nếu ≥15 luật sống thì train + eval, dưới 15 thì S6 đóng). Luật Wabo là đầu vào cho agent 2a ở chỗ: agent thực thi trên AppWorld không dùng luật Wabo làm ground truth (AppWorld chấm bằng unit test kiểm thay đổi DB, §6), nhưng luật là bằng chứng rằng pipeline học luật từ văn bản đã chạy hết — mục này ghi trạng thái của luật sau cổng Beta để 2a biết xuất phát điểm nào của tri thức đã học, không phải để agent dùng luật làm đáp án. (Nguồn: `BIEN-BAN-loopback-r1.md`, `BIEN-BAN-loopback-r2.md` — cả hai đã kiểm độc lập 0 lệch; đề xuất cổng train S6.)

## 3. Kiến trúc proxy MCP có quyền chặn trên giao diện `ToolGateway`

### 3.1 Giao diện `ToolGateway` — nền móng đã có từ giai đoạn 1

Spec lõi (dòng 95–98) đặt nền móng: "Giao diện `ToolGateway` trong core. Mọi tool call sau này phải đi qua một cổng duy nhất, trả về một trong bốn quyết định: cho, chặn, hỏi người, để luật quyết — cùng bốn giá trị hook `PreToolUse` của Claude Code dùng. Lát cắt chỉ khai báo giao diện và test hợp đồng với một cổng giả; proxy MCP thật làm ở giai đoạn 2a."

Trích dẫn code tại `feat/integration` ở `019d7dc` — kiểm lại 10/11/2026, giống hệt `711f595` (`packages/core/src/praxon_core/gateway/tool_gateway.py`):

- `ToolDecision` (StrEnum) có đúng bốn giá trị: `ALLOW = "allow"`, `DENY = "deny"`, `ASK_USER = "ask"`, `DEFER_TO_POLICY = "defer"`.
- `ToolCall` (frozen dataclass): `tool: str`, `arguments: Mapping[str, object]`, `actor: str | None`, `run_id: str | None`, `tenant_id: str | None`. Cổng giả trong test hợp đồng không cần ba trường ngữ cảnh; cổng thật ở 2a điền đầy đủ để ghi bảng `event` (§5).
- `ToolGateway` (Protocol): một phương thức `decide(call: ToolCall) -> ToolDecision`. Bên gọi đưa một `ToolCall` vào và nhận về đúng một `ToolDecision`; quyết định đó là thứ bên gọi phải tuân theo — không có đường vòng qua cổng.
- Hợp đồng import-linter `client-tool-chi-trong-gateway-va-adapters`: import client MCP hay SDK agent chỉ được phép trong `gateway` và `adapters` (docstring của `tool_gateway.py`). Core không import client nào.

**Bất biến (giữ từ giai đoạn 1, kiểm bằng cổng 2):** mọi tool call đi qua đúng một cổng này. Agent cố gọi tool không qua cổng thì thất bại — có test (tiêu chí cổng 2, roadmap dòng 89–91).

### 3.2 Proxy MCP — API của AppWorld bọc thành tool MCP nằm sau proxy

Roadmap (dòng 84–88): "`ToolGateway` thành proxy MCP. API của AppWorld bọc thành tool MCP nằm sau proxy. Mỗi call nhận một trong bốn quyết định: cho, chặn, hỏi người, để luật quyết — cùng bốn giá trị mà hook `PreToolUse` của Claude Code dùng, nên adapter sau này khớp thẳng."

- Mỗi API của AppWorld (§6: 457 API) bọc thành một tool MCP; tool MCP không gọi thẳng API — lời gọi đi qua proxy, proxy hỏi `ToolGateway.decide()` rồi mới cho qua hoặc chặn.
- Proxy là thành phần duy nhất biết cả hai phía: phía trước là agent (qua adapter, §4), phía sau là API AppWorld. Proxy không chứa luật nghiệp vụ của AppWorld; nó chỉ thực thi quyết định của cổng.
- Một tool call chỉ được thực thi khi quyết định là `ALLOW` (hoặc `ASK_USER` đã được người duyệt, §3.3). Quyết định `DENY` và `DEFER_TO_POLICY` (khi luật quyết là chặn) không bao giờ tới được API.

### 3.3 Ngữ nghĩa bốn quyết định

| Quyết định | Ý nghĩa | Hành vi của proxy | Ghi log |
|---|---|---|---|
| `ALLOW` (cho) | Cổng cho phép | Thực thi tool call, trả kết quả về cho agent | Một dòng `event`: quyết định, ai quyết, lý do (§5) |
| `DENY` (chặn) | Cổng từ chối | Không thực thi; trả về cho agent một từ chối (không phải kết quả tool) | Một dòng `event` kèm lý do chặn |
| `ASK_USER` (hỏi người) | Cần người duyệt trước khi thực thi | Dừng lần chạy, trả về trạng thái chạy tiếp được sau khi duyệt (cơ chế dừng chờ duyệt có sẵn của OpenAI Agents SDK, §4); quyết định duyệt/chặn của người dùng thành một Candidate đi qua Governor với `decided_by` và `rubric_clause` (nền móng thứ ba, spec lõi dòng 95–98) | Hai dòng `event`: dòng hỏi (quyết định `ASK_USER`) và dòng quyết định của người |
| `DEFER_TO_POLICY` (để luật quyết) | Cổng nhường quyết định cho một luật | Luật đánh giá lời gọi (tên tool, băm đối số, actor, tenant) và trả về cho/chặn; luật không phải là mô hình — nó là phép tính trên số đếm và điều kiện đã khai báo, cùng họ với cổng Beta và Wilson của giai đoạn 1 | Một dòng `event` ghi luật nào đã quyết và kết quả |

**Câu hỏi cho review FINAL (chưa quyết trong bản nháp):** luật ở `DEFER_TO_POLICY` lấy từ đâu trong 2a — luật viết tay cho từng tool AppWorld, hay luật học từ log duyệt/chặn của 2a rồi mới có ở 2b? Bản nháp không tự chọn; review FINAL quyết trước khi viết plan 2a.

### 3.4 Tạm dừng / dừng hẳn / trần ngân sách

Roadmap (dòng 88): "Nút tạm dừng, dừng hẳn, trần ngân sách là lệnh đi qua cùng cổng, có trong log."

- Ba nút là lệnh, không phải cờ lẻ: mỗi nút là một lời gọi đi qua cùng cổng `ToolGateway` và được ghi vào bảng `event` như mọi hành động khác (actor là người ra lệnh, action là `pause` / `stop` / `set_budget_ceiling`).
- **Tạm dừng:** dừng lần chạy ở biên tool call gần nhất; trạng thái chạy tiếp được (cùng cơ chế dừng chờ duyệt của §3.3); chạy tiếp không gọi lại các tool call đã xong.
- **Dừng hẳn:** kết thúc lần chạy; checkpoint tại biên đã hoàn thành gần nhất (tiền lệ 10.3: checkpoint mỗi N case, resume từ checkpoint); lần chạy ghi trạng thái dừng hẳn, không ghi là thất bại.
- **Trần ngân sách:** cơ chế chốt theo tiền lệ 10.4 (giai đoạn 1): trần là một cài đặt; khi chạm trần, checkpoint tại biên đã hoàn thành, ghi sự kiện, dừng lần chạy; chỉ chạy tiếp được bằng cách nâng trần (hoặc tắt trần) — không tự động chạy tiếp. Giá trị số của trần do plan 2a đặt, không phải spec này; spec chỉ quy định cơ chế chốt và đường chạy tiếp.

## 4. Adapter OpenAI — runtime tương thích OpenAI

### 4.1 Adapter A

Roadmap (dòng 86): "Adapter A: runtime tương thích OpenAI. OpenAI Agents SDK đã có sẵn cơ chế dừng chờ duyệt: tool đánh dấu cần duyệt thì lần chạy dừng, trả về trạng thái chạy tiếp được sau khi duyệt."

- Adapter OpenAI là thành phần duy nhất trong 2a biết OpenAI Agents SDK. Nó dịch giữa hai phía: phía agent (lời gọi mô hình qua endpoint tương thích OpenAI, §6) và phía proxy MCP (§3.2). Adapter không chứa luật chặn — mọi quyết định chặn đều do `ToolGateway` trả về; adapter chỉ thực thi cơ chế dừng/chạy tiếp.
- Khi một tool call nhận quyết định `ASK_USER`, adapter dùng đúng cơ chế dừng chờ duyệt của SDK: lần chạy dừng, trả về trạng thái chạy tiếp được sau khi duyệt; khi người duyệt xong, lần chạy tiếp tục từ đúng điểm dừng (không gọi lại các tool call đã xong).
- Model phục vụ qua endpoint tương thích OpenAI (§6) — adapter không gọi thẳng model vendor nào khác.

### 4.2 Core chỉ biết `ToolGateway`

Roadmap (rủi ro, dòng 181): "Điều khoản SDK cấm nhúng vào sản phẩm thương mại | Chưa biết | Đọc trước 2a; core chỉ biết `ToolGateway`, nên bỏ một adapter không ảnh hưởng phần còn lại."

- Core không import OpenAI Agents SDK, không import client MCP, không biết tên adapter nào. Hợp đồng import-linter `client-tool-chi-trong-gateway-va-adapters` (§3.1) chặn import client ngoài `gateway` và `adapters` — kiểm bằng máy, không bằng kỷ luật.
- Hệ quả thiết kế: bỏ adapter OpenAI (vì điều khoản, vì giá, vì SDK đổi phiên bản) thì proxy + core + log vẫn chạy; adapter thay thế chỉ cần nói được giao thức của proxy. Câu hỏi 17 của cổng spec (§9) kiểm hệ quả này.

### 4.3 Điều khoản SDK

**ĐÃ LẤP 02/12/2026 — đọc lại chốt lần cuối 30/11/2026: cả 4 văn kiện UNCHANGED so với 08/11/2026** (đối chiếu: `policy-reread-13-4-final-2026-11-30.md`; bản ghi gốc `~/workspace/praxon-13.4-legal-research.md` đọc 08/11/2026). Anthropic Usage Policy bản mới hiệu lực 12/11/2026 và OpenAI Usage Policies bản mới hiệu lực 20/11/2026 đều đã live, nội dung điều khoản liên quan giống hệt nguyên văn bản 08/11.

Trả lời câu hỏi của mục này — điều khoản có cấm nhúng adapter vào sản phẩm thương mại không: **không có điều khoản nào trong 4 văn kiện cấm nhúng adapter.** Anthropic Commercial Terms §B: khách sở hữu Outputs, Anthropic không huấn luyện trên Customer Content; §D.4 cấm dùng Services để xây sản phẩm cạnh tranh/huấn luyện mô hình cạnh tranh — adapter Claude (2b) chạy bằng khóa của khách trên Services của khách nên không chạm §D.4 theo cách đọc 08/11, kết luận giữ nguyên 30/11. Anthropic Usage Policy cấm dùng đầu ra để huấn luyện mô hình (model scraping/distillation) khi chưa được phép — Praxon không huấn luyện mô hình trên đầu ra của mô hình khách; vòng học học luật từ trace của khách, không train trọng số mô hình. OpenAI Services Agreement §3.3(e) + Usage Policies: không đổi, kết luận 08/11 giữ nguyên. Đường lui §4.2 vẫn giữ (bỏ adapter không ảnh hưởng core) phòng điều khoản đổi sau này; quyết định giữ adapter nào là của plan 2a.

## 5. Log mỗi tool call vào bảng `event` chỉ thêm + phát lại bằng dòng lệnh

### 5.1 Bảng `event` — nền móng đã có từ giai đoạn 1

Spec lõi (dòng 95–98) đặt nền móng: "Bảng `event` chỉ thêm. Mỗi hành động có ai làm, làm gì, quyết định gì, ai quyết, vì sao, thuộc run nào. Ở lát cắt này bảng ghi lần gọi vai và quyết định của Governor; từ giai đoạn 2 ghi thêm từng tool call."

Trích dẫn code tại `feat/integration` ở `019d7dc` — kiểm lại 10/11/2026, giống hệt `711f595` (`packages/core/src/praxon_core/repositories/migrations/V1__tables.sql`, bảng `event`, chú thích "Cắt ngang: nhật ký quyết định và tool call. Chỉ thêm (BĐ1)"):

| Cột | Ý nghĩa |
|---|---|
| `event_id` | Khóa chính (uuid, mặc định `gen_random_uuid()`) |
| `run_id` | Thuộc run nào (tham chiếu bảng `run`) |
| `tenant_id` | Của tenant nào (NOT NULL) |
| `actor` | Ai làm (NOT NULL) |
| `action` | Làm gì (NOT NULL) |
| `target` | Đối tượng tác động |
| `decision` | Quyết định gì |
| `decided_by` | Ai quyết |
| `reason` | Vì sao |
| `payload_hash` | Băm tải trọng (NOT NULL) |
| `occurred_at` | Thời điểm (mặc định `now()`) |

Bảng chỉ thêm: không có lệnh cập nhật hay xóa dòng `event` trong code; bất biến BĐ1 của giai đoạn 1. Lệnh tạm dừng / dừng hẳn / trần ngân sách (§3.4) cũng ghi vào đây như mọi hành động khác.

### 5.2 Mỗi tool call ghi gì

Roadmap (dòng 89): "Log mỗi tool call: ai gọi, tham số đã băm, quyết định, ai quyết, lý do."

- Một tool call = một dòng `event`: `actor` là agent (hoặc người, với quyết định duyệt), `action` là tên tool, `target` là tên tool hoặc tài nguyên tác động, `decision` là một trong bốn giá trị của `ToolDecision`, `decided_by` là cổng / luật / người, `reason` là lý do, `payload_hash` là băm của đối số (đối số không ghi dạng plaintext vào log — xem §7.2 về quy tắc không tái phân phối dữ liệu task ở dạng plaintext).
- Quyết định `ASK_USER` ghi hai dòng: dòng hỏi và dòng quyết định của người (§3.3).

### 5.3 Phát lại bằng dòng lệnh

Roadmap (dòng 89): "Phát lại một phiên từ log bằng dòng lệnh." Tiêu chí cổng 2: "phát lại từ log ra đúng phiên".

- Lệnh phát lại nhận một `run_id`, đọc các dòng `event` của run đó theo `occurred_at`, và tái hiện phiên. Ngữ nghĩa phát lại mặc định của spec này là **phát lại quyết định**: chạy lại agent từ cùng đầu vào và cùng seed, đối chiếu từng quyết định của cổng với quyết định đã ghi trong log; phiên phát lại "đúng" khi mọi quyết định trùng khớp. Ngữ nghĩa này không cần thêm cột vào bảng `event` và khớp với việc log chỉ ghi băm đối số (§5.2).
- **Câu hỏi cho review FINAL (chưa quyết trong bản nháp):** có cần ngữ nghĩa phát lại thứ hai — **phát lại lời gọi** (gọi lại đúng các tool call đã ghi, không chạy lại agent) — không? Ngữ nghĩa này cần đối số đầy đủ, mà log hiện chỉ có băm; muốn có nó phải thêm cột lưu đối số vào `event` (migration mới) và cân nhắc đối số có thể chứa dữ liệu nhạy cảm. Bản nháp không tự chọn; review FINAL quyết trước khi viết plan 2a.
- **Tái lập của lần đo (đã lấp ngày 10/11/2026):** khóa thật 12.1 — `configs/phan-do.lock.toml`, lock commit `8a34d67` (khóa 8/11/2026): `config_hash 13e98fec4a6088cf30b63c1efea594460193be605efaf957eb5d548d4a225f20`, `data_hash 6564b2e2ef6cbc7e18606ac74940931d59c5adb517572d9f943578fbfcf58783`, seed 0, model Qwen3-8B-GGUF @ `7c41481f`. Lần đo 12.2 (`code_commit 7cc8fcb`, 10/11 14:45, 80,4 giây, 35/35 cặp, `published: true`) và lần chạy lại 12.3 (`code_commit 583274e`, 10/11 16:00, 78,3 giây): so sánh JSON-đối-JSON **35/35 cặp trùng chính xác** (4 chỉ số + 8 cận khoảng tin cậy), verdict **`reproducible` — TÁI LẬP ĐƯỢC** (file so sánh `docs/plans/phase-1-core/so-sanh-12.2-12.3.md`, commit `019d7dc`; gap duy nhất `code_commit` đã đăng ký trước là chỉ khác tài liệu — diff `7cc8fcb..583274e` đúng 2 file, 0 thay đổi code). Phát lại 2a tái lập được phiên khi và chỉ khi ba giá trị khóa của lần đo giai đoạn 1 đã có; nay cả ba đã có. Cơ chế tái lập của giai đoạn 1 (lệnh một lần `python -m tools.run_phase1`, mã thoát 0/1/2/3/4 — bảng mã trong `packages/core/src/praxon_core/eval/run_all.py`, `tools/run_phase1.py` chỉ chuyển mã thoát của container eval về; cả hai kiểm lại tại `019d7dc` ngày 10/11/2026 — xem R7) là tiền lệ cho lệnh phát lại 2a: một lệnh, mã thoát nói rõ kết quả.

## 6. Agent thực thi trên AppWorld

Roadmap (dòng 79–83): "Môi trường là AppWorld: 9 ứng dụng thường ngày, 457 API, 750 task, chấm bằng unit test kiểm thay đổi trong cơ sở dữ liệu — nên thành công đo bằng máy, không nhờ mô hình chấm."

- **Môi trường:** AppWorld — 9 ứng dụng thường ngày, 457 API, 750 task. Agent gọi API qua tool MCP sau proxy (§3.2); mọi tool call đi qua cổng.
- **Cách chấm:** unit test kiểm thay đổi trong cơ sở dữ liệu. Thành công đo bằng máy, không nhờ mô hình chấm — cùng nguyên tắc với giai đoạn 1 (ground truth không qua mô hình, spec lõi cổng câu 5).
- **Mô hình:** agent chạy với mô hình mở 8B trên Kaggle qua endpoint tương thích OpenAI — 0 đồng (roadmap dòng 85). "Generator thôi phát lại trace, bắt đầu gọi mô hình thật."
- **Engine phục vụ mô hình 8B trên Kaggle: vLLM + GGUF (verdict 11.1, đã lấp ngày 10/11/2026).** Verdict PASS 8/11/2026 (phương án B Thuận chọn, runtime 09:14–09:55): vLLM phục vụ Qwen3-8B-GGUF Q4_K_M trên Kaggle T4 x2, **42,4 tok/s** (26 prompt / 64 completion token, 1,5 giây); notebook `11-1-smoke-vllm-gguf` (https://www.kaggle.com/code/thunhunhngc/11-1-smoke-vllm-gguf, private, phiên đã dừng). Lỗi `-lcuda` gốc: `libcuda.so` có ở `/usr/local/nvidia/lib64/` nhưng không nằm trong đường tìm link-time; fix thành công (2c): symlink `libcuda.so.1` + `LIBRARY_PATH` + `--max-num-seqs 16 --gpu-memory-utilization 0.85`; kiểm: healthy sau 180 giây, 0 dòng `-lcuda`/OOM/Traceback, VRAM [13665, 13665]/15360 MiB. Lệnh: `vllm serve …/Qwen3-8B-Q4_K_M.gguf --tokenizer Qwen/Qwen3-8B --tensor-parallel-size 2 --host 127.0.0.1 --port 8000 --max-model-len 2048 --max-num-seqs 16 --gpu-memory-utilization 0.85`. Không đổi sang AWQ hay llama-server (chúng vẫn là phương án dự phòng theo thứ tự thử (1)→(2)→(3)).
- **Bằng chứng mới từ 11.2 P1 (01–02/12/2026, đã chạy thử):** trên prompt batch dài (~29k token), vLLM prefill ~150 tok/s (T=215,43s cho một batch chuẩn) trong khi llama-server đạt T=85,83s (nhanh hơn 2,51 lần) — Thuận duyệt chạy m1–m5 trên llama-server. Prompt AppWorld là prompt ngắn kiểu tool-call, hồ sơ hiệu năng khác hẳn batch dài: **engine cho 2a không chốt từ bằng chứng batch dài; plan 2a đăng ký phép đo engine trên prompt AppWorld thật (vLLM so llama-server, cùng model Q4_K_M, đo độ trễ từng lời gọi + thông lượng) trước khi chốt engine cho chặng agent.** Verdict 11.1 vẫn đứng cho hồ sơ prompt ngắn 26 token; phép đo 2a kiểm lại trên hồ sơ thật của 2a.
- **Tỉ lệ thành công của agent chưa học trên AppWorld (baseline): CHƯA CÓ — đo trong 2a, là một tiêu chí cổng 2** ("tỉ lệ thành công của agent chưa học trên AppWorld được ghi lại làm baseline", roadmap dòng 89–91). Baseline này chưa có số vì agent chưa chạy lần nào; không ước lượng trước.
- **Một lệnh chạy bảy điều kiện của giai đoạn 1** (`python -m tools.run_phase1`, task 13.1) là tiền lệ cho lệnh chạy 2a, nhưng lệnh chạy 2a là việc của plan 2a, không phải của spec này.

## 7. Giấy phép AppWorld và quy tắc không tái phân phối plaintext

### 7.1 Hai khẳng định đã kiểm nguồn (ngày 8/11/2026)

**Khẳng định 1 — LICENSE là Apache License 2.0.** File `LICENSE` tại nhánh `main` của repo `StonyBrookNLP/appworld`, đọc trực tiếp qua GitHub connector ngày 8/11/2026. Toàn văn là Apache License, Version 2.0, January 2004. SHA của file: `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`.

**Khẳng định 2 — điều khoản `.bundle` (phần protected).** File `README_BEFORE_SHARING.md` không tồn tại dưới dạng file tĩnh trong repo công khai (nó là artifact riêng tư, sinh ra lúc phát hành — xem `.private.gitignore` của repo). Nội dung của nó được sinh bởi hàm `pack_bundle` trong `src/appworld/common/crypto.py` (đọc trực tiếp qua GitHub connector ngày 8/11/2026, SHA file `5954e97f3c0686b09ae8f14f979917e81f332327`), trích đúng chỗ:

> `# License`
>
> `The contents of this folder are part of the protected portion of AppWorld, released as an encrypted .bundle file under the Apache 2.0 license with the additional requirement that any public redistribution of it (or of its derivatives) must also be done in an encrypted format.`
>
> `Visit https://github.com/stonybrooknlp/appworld for more information.`

Dịch nghĩa giữ nguyên điều kiện: phần protected (code/dữ liệu task/app/API trong file `.bundle` mã hóa) phát hành dưới Apache 2.0 kèm yêu cầu thêm — mọi lần tái phân phối công khai phần đó (hoặc phái sinh của nó) cũng phải ở dạng mã hóa.

**Quy tắc cứng rút ra cho 2a (ghi ngay từ bản nháp):** không tái phân phối công khai dữ liệu task, API, hay đáp án AppWorld ở dạng plaintext — không đăng code/dữ liệu trích từ `.bundle` lên mạng, không đưa vào tài liệu công khai, không để lọt vào log plaintext. Log tool call (§5.2) chỉ ghi băm đối số, không ghi đối số dạng plaintext — quy tắc này khớp với điều khoản `.bundle`.

**Lưu ý kiểm chứng (8/11/2026, ghi lại để đối chiếu khi đọc lại):** câu "huấn luyện mô hình và phục vụ đầu ra không tính là tái phân phối" KHÔNG có trong nội dung `README_BEFORE_SHARING.md` được sinh bởi `pack_bundle` (trích đúng chỗ ở trên). Câu đó thuộc mục License trong README chính của AppWorld — mục này đã đọc 8/11/2026 (xem §7.2) và phải đọc lại sau các mốc hiệu lực (Anthropic 12/11/2026, OpenAI 20/11/2026).

### 7.2 Mục License trong README chính của AppWorld

**ĐÃ LẤP 02/12/2026 — đọc lại chốt 30/11/2026:** README chính của AppWorld (nhánh `main`) ở commit HEAD `42b5bcf3cd334fee33f0c37c02070a9f5807add5` — giống hệt commit đọc 08/11/2026; mục License (dòng 2529–2548) nguyên văn không đổi một chữ. Trả lời hai câu: (a) câu "Training language models and serving their outputs do not constitute redistribution." **đúng nguyên văn**, ở cuối bullet Protected portion; lưu ý README dùng "should" cho yêu cầu tái phân phối mã hóa, văn bản `.bundle` sinh ra dùng "must" — bản FINAL trích cả hai (§7.1). (b) Không có điều kiện nào khác ngoài hai khẳng định §7.1; mục Release Disclaimer (dòng 640–652) nguyên văn, yêu cầu không đăng code/dữ liệu trích từ `.bundle` dạng plaintext — quy tắc cứng §7.1 đã bao. (Đối chiếu: `policy-reread-13-4-final-2026-11-30.md` §1.)

### 7.3 Điều khoản SDK

**ĐÃ LẤP 02/12/2026** — xem §4.3 (đọc lại chốt 30/11/2026: 4 văn kiện UNCHANGED, không điều khoản nào cấm nhúng adapter).

## 8. Rủi ro của 2a + thứ tự cắt

### 8.1 Bảng rủi ro

| # | Rủi ro | Mức | Cách giữ | Dấu hiệu theo dõi | Hạn kiểm |
|---|---|---|---|---|---|
| R1 | Giai đoạn 2 phình to: 2a gánh cả proxy MCP, adapter OpenAI, AppWorld, log/phát lại trong 8 tuần (2 chặng) | Trung bình | Đã tách 2a và 2b, mỗi nửa có cổng và cầu dao 50% riêng (roadmap); 2a chia chặng hạ tầng (song song giai đoạn Tin cậy) và chặng agent; bản nháp vẽ ranh giới §1 để không lấn sang 2b | Giữa chặng hạ tầng chưa chặn được một tool call | Cổng 2 — 31/1/2027 |
| R2 | Điều khoản SDK cấm nhúng vào sản phẩm thương mại | Chưa biết | Đọc lại sau khi bản mới có hiệu lực (Anthropic 12/11/2026, OpenAI 20/11/2026) (§4.3); core chỉ biết `ToolGateway`, bỏ một adapter không ảnh hưởng phần còn lại (§4.2) | Điều khoản có hạn chế | Trước duyệt FINAL (sau 20/11/2026) |
| R3 | Giấy phép AppWorld: mục License trong README chính đã đọc 8/11/2026 (commit `42b5bcf`) nhưng phải đọc lại trước duyệt FINAL; câu "huấn luyện/phục vụ không tính là tái phân phối" đã kiểm nguyên văn nhưng văn bản có thể đổi | Nhẹ | Chỉ khẳng định hai điều đã kiểm nguồn (§7.1); quy tắc không tái phân phối plaintext ghi cứng từ bản nháp; mục README đọc lại trước duyệt FINAL, kiểm lại commit HEAD so với `42b5bcf` (§7.2) | Mục README có điều kiện khác với §7.1 | Trước duyệt FINAL (sau 20/11/2026) |
| R4 | Lẫn phạm vi 2a/2b: spec lõi viết "giai đoạn 2" chung (playbook/procedural/skill) | Nhẹ | Ranh giới rõ ở §1; đoạn nào cần nội dung 2b để viết tiếp thì đánh dấu là câu hỏi cho review FINAL, không tự lấn sang | Một mục nháp cần nội dung 2b mới viết được | Review FINAL (sau 20/11/2026) |
| R5 | "Cổng spec của giai đoạn 2a" chưa được định nghĩa trong repo | Nhẹ | §9 định nghĩa cổng theo tiền lệ giai đoạn 1 (bảng câu hỏi review trong chính tài liệu, chạy theo vòng); bảng cổng có mặt trong bản nháp từ ngày đầu | Lúc duyệt, chủ dự án hỏi "cổng đo bằng gì?" | Lúc duyệt đề xuất 13.4 |
| R6 | Nháp sớm neo quyết định vào giả định về kết quả giai đoạn 1 (vd. mặc định engine là vLLM) | Nhẹ | Mọi giả định viết tường minh ở §10 dạng "Giả định A<n>", không trình bày giả định như sự thật; mục engine để CHƯA CÓ tới verdict 11.1 | **ĐÃ XẢY RA — verdict 11.1 về 8/11/2026 (vLLM + GGUF, 42,4 tok/s); §6 đã lấp, giả định A1 đã giải quyết (xem §10)** | Đã đóng 10/11/2026 |
| R7 | Nháp trích code đang đổi (giao diện `ToolGateway`, bảng `event`, lệnh 13.1) rồi code đổi làm trích dẫn sai | Nhẹ | Mọi trích dẫn ghi kèm commit `711f595`; **đã kiểm lại ngày 10/11/2026 với HEAD `019d7dc`: `tool_gateway.py` và `V1__tables.sql` giống hệt `711f595`; `run_all.py` có refactor nhỏ nhưng bảng mã thoát không đổi; trích dẫn mã thoát đã sửa cho đúng file (`run_all.py`, xem §5.3)** | Một commit đổi file được trích dẫn | Đã kiểm 10/11/2026; kiểm lại lần nữa ở FINAL nếu HEAD đổi |
| R8 | Chạy adapter Claude tốn tiền, ngân sách 0 đồng | Trung bình | Không thuộc 2a (adapter Claude là 2b); 2a tự chạy bằng mô hình mở trên Kaggle (§6); adapter Claude test bằng sự kiện ghi sẵn, chạy thật bằng khóa của khách (roadmap) | Demo cần hai hãng mà không có khóa | Cổng 2 — 31/1/2027 |
| R9 | Hết hạn mức GPU giữa giai đoạn | Nhẹ | Backend CPU cho phát triển, bộ đệm phản hồi, checkpoint (tiền lệ 10.3/10.4); quota Kaggle 30 giờ/tuần | Hết hạn mức trước khi xong một điều kiện | Trong 2a |
| R10 | Phát lại cần đối số đầy đủ nhưng log chỉ ghi băm (§5.3) | Nhẹ | Ngữ nghĩa phát lại mặc định là phát lại quyết định (không cần thêm cột); ngữ nghĩa phát lại lời gọi là câu hỏi cho review FINAL | Review FINAL chọn ngữ nghĩa phát lại lời gọi | Trước duyệt FINAL |

### 8.2 Cầu dao 50%

Mỗi nửa giai đoạn 2 có cầu dao 50% riêng (roadmap): giữa 2a, nếu chưa chặn được một tool call thì cầu dao nhảy — dừng lại, chia lại plan 2a, không cố chạy tiếp. Dấu hiệu nhảy cầu dao là R1 (giữa 2a chưa chặn được một tool call).

### 8.3 Thứ tự cắt của 2a

Thứ tự cắt toàn dự án (roadmap): (1) giai đoạn nghiên cứu sang danh sách để sau; (2) SSO và xuất audit đầy đủ sang sau phát hành; (3) tầng procedural và skill sang sau phát hành; (4) adapter Claude chỉ còn chạy trên sự kiện ghi sẵn. Không bao giờ cắt: baseline và tái lập, cách ly tenant, cổng tool, log chỉ thêm, rà pháp lý trước khi bán.

Áp cho 2a: cắt theo đúng thứ tự trên, trong đó mục (3) và (4) vốn đã thuộc 2b nên không nằm trong phạm vi cắt của 2a; mục (1) và (2) cắt trước khi động vào bất cứ thứ gì của 2a. **Trong nội bộ 2a, không cắt:** cổng tool (§3), log chỉ thêm (§5), rà pháp lý (§7). Thứ tự cắt chi tiết trong nội bộ 2a (vd. giảm số task AppWorld đo baseline trước hay giảm phạm vi phát lại trước) là câu hỏi cho plan 2a, không phải spec này — plan 2a viết sau khi cổng spec 2a qua.

## 9. Cổng spec 2a — bảng câu hỏi review (theo tiền lệ giai đoạn 1)

Tiền lệ: cổng duyệt spec giai đoạn 1 (spec lõi dòng 255–275) là một bảng review trong tài liệu, do người chạy theo vòng — không phải một tool máy. Lần chạy thứ năm, ngày 3/10/2026, qua với 14 câu, tất cả Đạt, chạy 5 vòng; 17 rủi ro R1–R17 đều ở mức nhẹ, mỗi cái có dấu hiệu theo dõi và hạn kiểm. Cổng spec 2a theo đúng mẫu đó: bảng câu hỏi dưới đây, chạy theo vòng tới khi không còn rủi ro trung bình/nặng và mọi câu Đạt.

14 câu của giai đoạn 1 chuyển thể sang 2a, cộng 4 câu riêng 2a (câu 15–18). **Kết quả các vòng để trống tới khi chạy cổng spec §9 (ở FINAL)** — bản nháp không tự chấm Đạt.

| # | Câu hỏi | Kết quả |
|---|---|---|
| 1 | Có gì của platform lọt vào core? (Adapter và client MCP/SDK chỉ ở platform; core chỉ biết `ToolGateway`.) | — |
| 2 | Có đường ghi quyết định nào vòng qua Candidate hay bảng `event`? | — |
| 3 | Có agent/adapter nào gọi thẳng API AppWorld mà không qua proxy? | — |
| 4 | Mọi luật ở `DEFER_TO_POLICY` đều là phép tính trên số đếm/điều kiện khai báo, không phải phán đoán của mô hình? | — |
| 5 | Chấm AppWorld có đi qua mô hình? (Phải là unit test kiểm thay đổi DB.) | — |
| 6 | Có nguồn ngẫu nhiên ngoài seed? (Seed của lần chạy agent có vào bản ghi không?) | — |
| 7 | Mục phi chức năng nào CI không kiểm được? | — |
| 8 | Rủi ro nào chưa có hạn kiểm? | — |
| 9 | Mỗi tiêu chí cổng 2 có cách đo bằng máy, không nhờ mô hình chấm? | — |
| 10 | Phụ thuộc nào mang giấy phép không dùng được? (AppWorld + điều khoản SDK.) | — |
| 11 | **Mỗi dữ kiện về AppWorld (9 ứng dụng, 457 API, 750 task, cách chấm) đã được kiểm trên nguồn gốc, hay chỉ dựa vào mô tả và trí nhớ?** | — |
| 12 | Còn rủi ro nào ở mức trung bình hoặc nặng? | — |
| 13 | Có tham số nào của agent (prompt, luật) chỉnh trên chính task AppWorld dùng để đo baseline? | — |
| 14 | Có đường nào gọi tool hoặc ghi quyết định của người dùng mà vòng qua ToolGateway, Candidate hay bảng event? | — |
| 15 | Có tool AppWorld nào không bọc thành tool MCP nằm sau proxy không? | — |
| 16 | Có đường nào tái phân phối phần protected của AppWorld ở dạng plaintext không? (Dữ liệu task/API không rời khỏi máy ở dạng plaintext; log chỉ ghi băm đối số.) | — |
| 17 | Adapter nào bỏ đi cũng không ảnh hưởng core không? (Bỏ adapter OpenAI, proxy + core + log vẫn chạy?) | — |
| 18 | Phát lại từ log có ra đúng phiên không? (Tiêu chí cổng 2.) | — |

**Tiêu chí cổng 2 — 31/1/2027 (lộ trình sửa 02/12/2026):** Agent cố gọi tool không qua cổng thì thất bại (có test); chặn được một call giữa chừng; dừng hẳn và trần ngân sách hoạt động; phát lại từ log ra đúng phiên; tỉ lệ thành công của agent chưa học trên AppWorld được ghi lại làm baseline; **luật agent học trên trace AppWorld giữ tầng L90 (cận trên CI 95% của tỉ lệ lỗi ≤10% trên phần task giữ riêng, đo bằng unit test của AppWorld — bộ luật tầng tin cậy duyệt 10/11/2026; cách đo đăng ký trong plan 2a trước khi đo).**

## 10. Giả định về kết quả giai đoạn 1 (viết tường minh, không trình bày như sự thật)

- **Giả định A1 — ĐÃ GIẢI QUYẾT 10/11/2026:** Engine là vLLM + GGUF (verdict 11.1 PASS 8/11/2026, 42,4 tok/s; §6 đã lấp). Không còn là giả định.
- **Giả định A2:** Kết quả giai đoạn 1 tồn tại và cổng 1 qua (bảy điều kiện chạy hết, bốn chỉ số có số, chạy lại ra đúng kết quả). (Nguồn: task 12.2 + 13.3 FINAL; cập nhật 10/11/2026: các tiền đề đo đã xong — 12.2 đo xong 35/35, 12.3 tái lập được; chỉ còn verdict cổng 1 (13.3 FINAL) chưa có. Nếu tới lúc FINAL mà một mục CHƯA CÓ vẫn mở, bản FINAL lùi sang đầu giai đoạn 2a (trước 7/12), không cắt cổng — đề xuất 13.4, Phụ lục B.)
- **Giả định A3 — ĐÃ GIẢI QUYẾT 10/11/2026:** Khóa thật 12.1 tồn tại (lock commit `8a34d67`, `config_hash 13e98fec…`); chạy lại 12.3 xong, verdict `reproducible` (commit `019d7dc`); §5.3 đã lấp. Không còn là giả định.
- **Giả định A4 — ĐÃ GIẢI QUYẾT MỘT PHẦN 10/11/2026:** Luật Wabo có trạng thái sau cổng Beta (file 22 luật, commit `8d680b8`; verdict đo 9.1 giao thức v1: không kỹ thuật nào đạt 7/7); §2 đã lấp phần v1. Còn mở: kết quả đo lại giao thức v2 (7/31/33) đang chạy.
- **Giả định A5 — ĐÃ GIẢI QUYẾT 02/12/2026:** Điều khoản SDK cho phép nhúng adapter (đọc lại chốt 30/11/2026: 4 văn kiện UNCHANGED, không điều khoản nào cấm nhúng — §4.3). Đường lui §4.2 giữ nguyên phòng điều khoản đổi. Không còn là giả định.
- **Giả định A6:** Ranh giới 2a/2b như §1 (nguồn: roadmap dòng 50; spec lõi dòng 140 viết "giai đoạn 2" chung — nếu review FINAL đổi ranh giới, §1 + §3–§6 viết lại).
- **Giả định A7 (02/12/2026):** Giai đoạn Tin cậy ra cổng 3/1/2027 ở tầng L90 trên dữ liệu giai đoạn 1 (spec `docs/specs/reliability/`), nên chặng agent 2a bắt đầu từ lõi đã đạt L90 và điều kiện cổng 2 "giữ L90 trên AppWorld" là điều kiện giữ tầng, không phải leo tầng. Nếu cổng Tin cậy hụt L90, cầu dao của giai đoạn Tin cậy cắt phạm vi làn đó và điều kiện cổng 2 xét lại ở review cổng 2 — không tự nới tầng trong spec này.

## Phụ lục A — Bảng phụ thuộc (bản chính; §0 tóm tắt bảng này)

| Mục trong spec 2a | Trạng thái ở bản nháp | Chờ task |
|---|---|---|
| §2 Động cơ / kết quả giai đoạn 1 (baseline, F1, bốn chỉ số theo tenant × điều kiện) | ĐÃ LẤP MỘT PHẦN 10/11/2026 (số đo 12.2 BPIC 2015 có; F1 6.5 + số bộ chuẩn bán tổng hợp + verdict cổng 1 còn CHƯA CÓ) | 13.3 FINAL (verdict cổng 1) + lần chạy full 13.1 (số bộ chuẩn bán tổng hợp) + đo lại 6.5 (F1 trích luật) |
| §6 Engine phục vụ mô hình 8B trên Kaggle (vLLM hay llama-server) | ĐÃ LẤP 10/11/2026: vLLM + GGUF, 42,4 tok/s (verdict 11.1) | — (đã có) |
| §5.3 Tái lập: `config_hash` / `data_hash` / `code_commit` khóa của lần đo | ĐÃ LẤP 10/11/2026: khóa 12.1 + data_hash + chạy lại 12.3 (reproducible) | — (đã có) |
| §2 Luật tri thức từ giai đoạn 1 (luật Wabo, trạng thái sau cổng Beta) | ĐÃ LẤP MỘT PHẦN 10/11/2026 (file 22 luật + verdict đo 9.1 giao thức v1; đo lại giao thức v2 7/31/33 đang chạy, kết quả chờ) | — (đã có một phần; kết quả v2 chờ) |
| §4.3 + §7.3 Điều khoản Claude Agent SDK + OpenAI Agents SDK | ĐÃ LẤP 02/12/2026 từ lần đọc lại chốt 30/11/2026: cả 4 văn kiện UNCHANGED so với 08/11/2026; kết luận 13.4 giữ nguyên (§4.3) | — (đã có) |
| §7.2 Mục License trong README chính của AppWorld | ĐÃ LẤP 02/12/2026: README HEAD vẫn `42b5bcf` như 08/11, mục License nguyên văn; câu "Training language models and serving their outputs do not constitute redistribution." đúng nguyên văn (§7.2) | — (đã có) |
| §9 Bảng cổng spec 2a (câu hỏi + kết quả từng vòng) | Viết ngay (theo tiền lệ 14 câu giai đoạn 1); kết quả các vòng để trống tới khi chạy cổng spec §9 (ở FINAL) | — (không phụ thuộc kết quả giai đoạn 1) |

## Phụ lục B — Nguồn đã kiểm (bằng chứng của bản nháp)

| # | Khẳng định | Mức | Bằng chứng |
|---|---|---|---|
| 1 | Nội dung 2a/2b, mốc 2a (7/12/2026–17/1/2027), cổng 2, AppWorld (9 ứng dụng, 457 API, 750 task, chấm unit test DB), rủi ro phình to + điều khoản SDK, thứ tự cắt | Đã kiểm nguồn | Roadmap dòng 50, 73, 77–83, 171, 181, đọc 8/11/2026. Mốc đã sửa 02/12/2026 (Thuận duyệt bản song song): 2a hai chặng, cổng 2 ngày 31/1/2027 — xem §1 |
| 12 | Đọc lại pháp lý chốt 30/11/2026: 4 văn kiện UNCHANGED (AppWorld README `42b5bcf`, Anthropic Commercial Terms + Usage Policy, OpenAI §3.3(e) + Usage Policies); không điều khoản nào cấm nhúng adapter | Đã kiểm nguồn | `policy-reread-13-4-final-2026-11-30.md`, crawl 2026-11-30 12:57 UTC; đối chiếu `praxon-13.4-legal-research.md` (08/11/2026) |
| 13 | llama-server nhanh hơn vLLM 2,51 lần trên batch dài 11.2 P1 (T=85,83s so 215,43s); Thuận duyệt chạy m1–m5 trên llama-server | Đã chạy thử | Đo 11.2 P1 01/12/2026 trên Kaggle T4 x2, cùng model Qwen3-8B Q4_K_M; §6 |
| 2 | Ba nền móng (ToolGateway 4 quyết định, bảng event chỉ thêm, Candidate); luật playbook/procedural + induction gating; cổng spec 14 câu, 5 vòng, ngày 3/10/2026 | Đã kiểm nguồn | Spec lõi dòng 21, 52, 95–98, 140, 255–275, đọc 8/11/2026 |
| 3 | Task 13.4: "Spec giai đoạn 2a cho tuần nghỉ 30/11 – 6/12", cổng ra "Spec qua cổng spec của giai đoạn 2a", trạng thái "chưa làm" | Đã kiểm nguồn | Plan file dòng 309, đọc 8/11/2026 |
| 4 | Tiền lệ CHƯA CÓ: mục chưa có đầu vào ghi `CHƯA CÓ`, không bịa số | Đã kiểm nguồn | Báo cáo 13.2 dòng 3, đọc 8/11/2026 |
| 5 | `ToolGateway`: `ToolDecision` 4 giá trị, `ToolCall` 5 trường, `decide()`; hợp đồng import-linter `client-tool-chi-trong-gateway-va-adapters` | Đã kiểm nguồn | `packages/core/src/praxon_core/gateway/tool_gateway.py` tại `019d7dc`, kiểm lại 10/11/2026 (giống hệt `711f595`) |
| 6 | Bảng `event`: 11 cột, chỉ thêm (BĐ1); `payload_hash` NOT NULL | Đã kiểm nguồn | `packages/core/src/praxon_core/repositories/migrations/V1__tables.sql` tại `019d7dc`, kiểm lại 10/11/2026 (giống hệt `711f595`) |
| 7 | Một lệnh chạy bảy điều kiện: `python -m tools.run_phase1`, mã thoát 0/1/2/3/4 (0 OK, 1 hạ tầng/dữ liệu/mô hình, 2 cấu hình, 3 chạm trần token, 4 lệch khi so sánh) | Đã kiểm nguồn | Bảng mã trong `packages/core/src/praxon_core/eval/run_all.py`; `tools/run_phase1.py` chỉ chuyển mã thoát của container eval về — cả hai tại `019d7dc`, kiểm lại 10/11/2026 (`run_all.py` có refactor nhỏ từ `711f595`, bảng mã không đổi) |
| 8 | AppWorld LICENSE là Apache 2.0 | Đã kiểm nguồn | `StonyBrookNLP/appworld` `LICENSE` tại `main`, SHA `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`, đọc qua GitHub connector 8/11/2026 |
| 9 | Điều khoản `.bundle`: phần protected dưới Apache 2.0 + yêu cầu tái phân phối công khai cũng phải mã hóa | Đã kiểm nguồn | `StonyBrookNLP/appworld` `src/appworld/common/crypto.py`, hàm `pack_bundle` (sinh `README_BEFORE_SHARING.md`), SHA file `5954e97f3c0686b09ae8f14f979917e81f332327`, đọc qua GitHub connector 8/11/2026. Lưu ý: file `README_BEFORE_SHARING.md` không tồn tại dạng tĩnh trong repo công khai (artifact riêng tư, sinh lúc phát hành) — nội dung trích ở §7.1 là nội dung hàm sinh ra |
| 10 | Verdict 11.1, đo 12.2, chạy lại 12.3, khóa thật 12.1, đo 9.1 ĐÃ CÓ kết quả (xem §2/§5.3/§6); chỉ còn 13.3 FINAL chưa có | Đã kiểm nguồn | Plan 65/68 "xong" (10/11/2026, `feat/integration` ở `019d7dc`); 11.1 PASS 8/11, 12.2 đo xong 10/11, 12.3 reproducible 10/11, 9.1 chiến dịch đóng 10/11; còn "chưa làm": 11.4, 13.3, 13.4 |
| 11 | FINAL không chờ tuần nghỉ nữa (lệnh Thuận 10/11/2026): FINAL hoàn tất sau khi đọc lại 4 văn bản pháp lý (Anthropic hiệu lực 12/11/2026, OpenAI hiệu lực 20/11/2026) + chạy cổng spec §9 | Giả thuyết | Chưa đo: thời gian đọc lại + chạy cổng spec chưa ước lượng. Cách kiểm: sau 20/11, đối chiếu danh sách mục CHƯA CÓ còn mở (chỉ còn pháp lý + verdict 13.3 FINAL + số bộ chuẩn bán tổng hợp + F1 6.5) với thời gian còn lại; nếu không đủ, bản FINAL lùi sang đầu giai đoạn 2a (trước 7/12) chứ không cắt cổng |
