# Plan giai đoạn 2a — cổng tool và điều khiển

02/12/2026 · **trạng thái: bản nháp — chờ cổng spec 2a qua rồi mới code (quy tắc 1)**

Chia từ `docs/specs/phase-2a/Spec kỹ thuật — giai đoạn 2a.md` (bản nháp, cập nhật 02/12/2026 theo lộ trình song song) và lộ trình sửa 02/12/2026. Task của chặng agent (plan con 5–7) là **tạm thời**: chốt lại sau khi spec §2 có verdict cổng 1 và giai đoạn Tin cậy ra cổng 3/1/2027 (giả định A7 của spec).

**Khẩu phần:** 7/12/2026–31/1/2027, tám tuần hai chặng. **Cổng ra:** cổng 2 ngày 31/1/2027.
**Kiểm cầu dao 50%:** 3/1/2027 — hết chặng hạ tầng: chưa chặn được một tool call giữa chừng thì cầu dao nhảy (spec R1).
**Song song:** giai đoạn Tin cậy trong chặng hạ tầng (module rời nhau: 2a chạm proxy/log/adapter, Tin cậy chạm Reflector/Governor/Curator). Lượt đo GPU xếp hàng chung.

## Cổng 2 phải đạt gì

Lấy nguyên từ spec §9:

1. Agent cố gọi tool không qua cổng thì thất bại (có test).
2. Chặn được một call giữa chừng.
3. Dừng hẳn và trần ngân sách hoạt động.
4. Phát lại từ log ra đúng phiên.
5. Tỉ lệ thành công của agent chưa học trên AppWorld được ghi lại làm baseline.
6. Luật agent học trên trace AppWorld giữ tầng L90 (cận trên CI 95% của tỉ lệ lỗi ≤10% trên phần task giữ riêng, chấm bằng unit test AppWorld).

## Bảy plan con

| # | Plan con | Chặng | Cổng ra của plan con | Cắt được không |
| --- | --- | --- | --- | --- |
| 1 | Proxy MCP có quyền chặn trên `ToolGateway` | Hạ tầng | Bốn quyết định chạy thật qua proxy; test gọi thẳng API bị chặn | Không bao giờ |
| 2 | Tạm dừng, dừng hẳn, trần ngân sách | Hạ tầng | Ba cơ chế có test hành vi; dừng hẳn cắt được call đang bay | Không bao giờ |
| 3 | Log tool call và phát lại bằng dòng lệnh | Hạ tầng | Mỗi tool call một hàng `event` chỉ thêm; phát lại ra đúng phiên | Không bao giờ |
| 4 | Adapter OpenAI | Hạ tầng | `ASK_USER` dừng/chạy tiếp đúng điểm; bỏ adapter core vẫn chạy (test) | Thu về chạy trên sự kiện ghi sẵn |
| 5 | Môi trường AppWorld và baseline | Agent | Baseline agent chưa học có số kèm CI trên phần task đo | Giảm số task đo baseline |
| 6 | Vòng học trên trace AppWorld và đo tầng | Agent | Luật học giữ L90 trên phần task giữ riêng (điều kiện 6 cổng 2) | Không bao giờ |
| 7 | Báo cáo cổng 2 và ghép | Agent | Cổng 2 đủ sáu điều kiện; cổng máy xanh trên kết quả ghép | Không bao giờ |

Thứ tự cắt khi cầu dao nhảy (spec §8.3): adapter OpenAI thu về sự kiện ghi sẵn → giảm số task đo baseline plan con 5. Không bao giờ cắt: cổng tool, log chỉ thêm, rà pháp lý (đã xong 30/11/2026).

---

## Plan con 1 — Proxy MCP có quyền chặn trên `ToolGateway`

**Chặng:** hạ tầng · **Trạng thái: chưa làm**
**Mục tiêu:** mọi tool call của agent đi qua proxy MCP, proxy hỏi `ToolGateway` và thực thi bốn quyết định (cho qua, chặn, hỏi người, hoãn theo chính sách).
**Cổng ra:** agent thử gọi API AppWorld thẳng (không qua proxy) thì thất bại trong test; bốn quyết định đều có test hành vi qua proxy thật.
**Bất biến chạm tới:** core chỉ biết `ToolGateway`; client MCP/SDK chỉ ở platform (hợp đồng import-linter `client-tool-chi-trong-gateway-va-adapters`); không đường gọi tool nào vòng qua cổng.
**Phụ thuộc:** giao diện `ToolGateway` giai đoạn 1 (đã có).
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 1.1 | Proxy MCP: bọc một API mẫu thành tool MCP sau proxy; proxy chuyển `ToolCall` qua `ToolGateway.decide()` và thực thi quyết định | Test: `ALLOW` gọi được, `BLOCK` bị từ chối kèm lý do, `ASK_USER` dừng chờ duyệt, `DEFER_TO_POLICY` tính trên số đếm khai báo | chưa làm | chưa review |
| 1.2 | Test âm đường vòng: agent gọi thẳng API (không qua proxy) bị chặn ở tầng mạng/quyền của môi trường chạy | Test âm đỏ khi bỏ proxy khỏi đường gọi, xanh khi proxy là đường duy nhất | chưa làm | chưa review |
| 1.3 | Bọc toàn bộ API AppWorld thành tool MCP sau proxy (457 API); đối số chỉ ghi băm vào log (quy tắc `.bundle`, spec §7.1) | Đếm tool đăng ký = 457; test: không đối số plaintext nào xuất hiện trong log | chưa làm | chưa review |

## Plan con 2 — Tạm dừng, dừng hẳn, trần ngân sách

**Chặng:** hạ tầng · **Trạng thái: chưa làm**
**Mục tiêu:** người vận hành dừng được agent ở ba mức: tạm dừng (chạy tiếp được), dừng hẳn (cắt call đang bay), trần ngân sách token/chi phí tự cắt.
**Cổng ra:** ba cơ chế có test hành vi trên proxy thật; dừng hẳn giữa một call dài thì call bị cắt và phiên ghi trạng thái dừng vào `event`.
**Bất biến chạm tới:** mọi lần dừng ghi `event` (ai dừng, vì sao); trần ngân sách là dữ liệu cấu hình, không hard-code.
**Phụ thuộc:** plan con 1.
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 2.1 | Tạm dừng/chạy tiếp: tín hiệu dừng mềm qua proxy; call đang bay xong thì phiên đứng yên ở điểm dừng, chạy tiếp từ đúng điểm | Test: tạm dừng giữa phiên, không tool call mới nào qua cổng sau điểm dừng; chạy tiếp ra đúng thứ tự call còn lại | chưa làm | chưa review |
| 2.2 | Dừng hẳn: cắt call đang bay, đóng phiên, ghi `event` trạng thái dừng | Test: call dài bị cắt trong giới hạn thời gian đăng ký; hàng `event` dừng có mặt | chưa làm | chưa review |
| 2.3 | Trần ngân sách: đếm token theo phiên qua proxy; chạm trần thì tự dừng mềm + ghi lý do | Test: phiên chạm trần bị dừng trước call vượt trần; số đếm token khớp log | chưa làm | chưa review |

## Plan con 3 — Log tool call và phát lại bằng dòng lệnh

**Chặng:** hạ tầng · **Trạng thái: chưa làm**
**Mục tiêu:** mỗi tool call để lại một hàng `event` chỉ thêm đủ để phát lại phiên bằng dòng lệnh.
**Cổng ra:** phát lại một phiên mẫu từ log ra đúng chuỗi quyết định và kết quả; log không sửa/xóa được dưới vai ứng dụng (kiểm bằng test tấn công).
**Bất biến chạm tới:** bảng `event` chỉ thêm (BĐ1); log chỉ ghi băm đối số (spec §5.2, §7.1).
**Phụ thuộc:** plan con 1–2.
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 3.1 | Ghi `event` cho mỗi tool call: run, tenant, actor, action, target, decision, decided_by, reason, `payload_hash` | Test: phiên N call cho đúng N hàng `event` tool-call; thiếu một trường bắt buộc thì ghi thất bại | chưa làm | chưa review |
| 3.2 | Phát lại bằng dòng lệnh: đọc `event` của một run, dựng lại chuỗi quyết định; so khớp với phiên gốc | Test: phát lại phiên mẫu ra chuỗi quyết định trùng tuyệt đối; lệch một hàng thì lệnh báo lệch | chưa làm | chưa review |
| 3.3 | Test âm chỉ-thêm: vai ứng dụng thử UPDATE/DELETE hàng `event` tool-call | Cả hai bị từ chối ở tầng quyền/RLS | chưa làm | chưa review |

## Plan con 4 — Adapter OpenAI

**Chặng:** hạ tầng · **Trạng thái: chưa làm**
**Mục tiêu:** runtime tương thích OpenAI chạy agent qua proxy; `ASK_USER` dùng cơ chế dừng/chạy tiếp của OpenAI Agents SDK.
**Cổng ra:** phiên mẫu qua adapter dừng đúng điểm `ASK_USER` và chạy tiếp không gọi lại call đã xong; bỏ adapter thì proxy + core + log vẫn chạy (test cổng spec câu 17).
**Bất biến chạm tới:** adapter không chứa luật chặn; core không import SDK (hợp đồng import-linter).
**Phụ thuộc:** plan con 1–3; điều khoản SDK đã lấp (spec §4.3, đọc lại 30/11/2026).
**Thứ tự cắt:** thu về chạy trên sự kiện ghi sẵn.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 4.1 | Adapter dịch giữa endpoint tương thích OpenAI và proxy MCP; mô hình phục vụ qua endpoint (engine chốt ở plan con 5) | Test hợp đồng: cùng một phiên mẫu chạy qua adapter cho cùng chuỗi quyết định như chạy thẳng qua proxy | chưa làm | chưa review |
| 4.2 | `ASK_USER`: dừng lần chạy, trả trạng thái chạy tiếp; duyệt xong chạy tiếp từ đúng điểm | Test: sau duyệt, không call nào trước điểm dừng bị gọi lại; quyết định duyệt ghi `event` | chưa làm | chưa review |
| 4.3 | Test bỏ adapter: gỡ adapter khỏi cấu hình, proxy + core + log chạy phiên mẫu bằng client MCP trần | Test xanh khi adapter vắng mặt; import-linter không báo vi phạm | chưa làm | chưa review |

## Plan con 5 — Môi trường AppWorld và baseline

**Chặng:** agent · **Trạng thái: chưa làm — task tạm thời, chốt sau spec §2 FINAL**
**Mục tiêu:** agent chạy thật trên AppWorld qua cổng; baseline agent chưa học có số.
**Cổng ra:** baseline tỉ lệ thành công trên phần task đo kèm CI, chấm bằng unit test AppWorld; engine phục vụ chốt bằng phép đo trên prompt AppWorld thật.
**Bất biến chạm tới:** chấm bằng unit test kiểm thay đổi DB, không qua mô hình; không tái phân phối plaintext phần protected; phần task giữ riêng không dùng để chỉnh prompt/tham số.
**Phụ thuộc:** plan con 1–4; cổng Tin cậy 3/1/2027 (giả định A7).
**Thứ tự cắt:** giảm số task đo baseline (giữ phần giữ riêng nguyên).

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 5.1 | Đo engine trên prompt AppWorld thật: vLLM so llama-server (cùng Qwen3-8B Q4_K_M), độ trễ từng lời gọi + thông lượng trên Kaggle T4 x2 | Bảng đo hai engine; engine chọn theo tiêu chí đăng ký trước (độ trễ p50 thấp hơn, không OOM) | chưa làm | chưa review |
| 5.2 | Chia task AppWorld: phần học / phần đo / phần giữ riêng, khóa bằng `data_hash`; agent chưa học chạy phần đo | Baseline tỉ lệ thành công kèm CI in ra từ một lệnh; chạy lại ra đúng baseline | chưa làm | chưa review |
| 5.3 | Một lệnh chạy phiên AppWorld qua cổng (tiền lệ `tools.run_phase1`): mã thoát phân biệt hạ tầng/cấu hình/trần ngân sách | Lệnh chạy hết một phiên mẫu; mã thoát đúng bảng đăng ký | chưa làm | chưa review |

## Plan con 6 — Vòng học trên trace AppWorld và đo tầng

**Chặng:** agent · **Trạng thái: chưa làm — task tạm thời, chốt sau cổng Tin cậy**
**Mục tiêu:** vòng học giai đoạn 1 (Reflector→Governor→Applier) học từ trace AppWorld; luật học giữ L90 trên phần giữ riêng.
**Cổng ra:** cận trên CI 95% của tỉ lệ lỗi ≤10% trên phần giữ riêng sau chuỗi vòng có nâng cấp (giao thức giai đoạn Tin cậy); tỉ lệ thành công task không thấp hơn baseline plan con 5.
**Bất biến chạm tới:** luật học qua Candidate + cổng duyệt như giai đoạn 1; quyết định duyệt/chặn của người ghi `event` nhưng chưa nuôi playbook (2b).
**Phụ thuộc:** plan con 5; giao thức chuỗi vòng của giai đoạn Tin cậy (R1.4).
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 6.1 | Nối trace AppWorld vào vòng học: episode từ phiên agent thành đầu vào Reflector; luật học áp qua proxy ở vòng sau | Test tích hợp: một vòng học trên trace mẫu sinh candidate và quyết định Governor ghi `event` | chưa làm | chưa review |
| 6.2 | Chạy chuỗi vòng học trên phần học; đo tầng trên phần giữ riêng bằng unit test AppWorld | Manifest lượt đo; verdict L90 theo tiêu chí đăng ký trước | chưa làm | chưa review |
| 6.3 | Đo tỉ lệ thành công task sau học so với baseline 5.2 | Bảng so sánh kèm CI; không thấp hơn baseline ngoài CI | chưa làm | chưa review |

## Plan con 7 — Báo cáo cổng 2 và ghép

**Chặng:** agent · **Trạng thái: chưa làm**
**Mục tiêu:** verdict cổng 2 trung thực và kết quả ghép sạch.
**Cổng ra:** sáu điều kiện cổng 2 có bằng chứng từng điều kiện; cổng máy xanh trên kết quả ghép `feat/integration`.
**Bất biến chạm tới:** không merge `main`; ghép vào `feat/integration` sau cổng máy trên kết quả ghép.
**Phụ thuộc:** plan con 1–6.
**Thứ tự cắt:** không cắt.

| # | Task | Cổng ra kiểm bằng máy | Trạng thái | Review |
| --- | --- | --- | --- | --- |
| 7.1 | Báo cáo cổng 2: sáu điều kiện, số đo nguyên văn từ manifest/log, điều kiện hụt ghi rõ hụt ở đâu | Báo cáo đối chiếu được từng số về manifest/commit | chưa làm | chưa review |
| 7.2 | Ghép 2a vào `feat/integration`: cổng máy toàn bộ trên kết quả ghép; review cấp 2 | 13/13 cổng xanh; coverage ≥85% | chưa làm | chưa review |
