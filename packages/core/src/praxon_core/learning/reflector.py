"""Reflector theo lô: trajectory/tài liệu thành Insight (task 6.4).

Spec (dòng 76): Reflector nhận lô trajectory hoặc tài liệu quy trình của
tenant, cùng fact hiện hành của tenant và của `global`, trả Insight (ràng
buộc Declare đề xuất, kèm case làm bằng chứng); giải mã có ràng buộc theo
JSON schema Declare (6.2). Đường trace: một lần gọi mô hình mỗi lô, cộng
thêm một lần gọi riêng mẫu `response` khi lần gọi chính không sinh luật
`response` nào (S5b, 02/12/2026 — lượt chạy 11.2 sinh 6.820 insight toàn
`precedence`, `response` = 0; lần gọi riêng dùng schema ép enum
`["response"]` nên mô hình không thể trả `precedence` ở tầng giải mã).

BĐ3 (dòng 88): đầu ra luôn đúng lược đồ — adapter 6.1 kiểm lại ở phía host,
Reflector parse lại bằng `parse_reflector_output` (6.2); sai thì cả lô thất
bại, không dùng luật nửa vời.

BĐ4 (dòng 89): Reflector chạy theo lô, có trần đầu ra. Kích thước lô
(`reflector_batch_size`) và số insight tối đa mỗi lô
(`reflector_max_insights_per_batch`) là tham số cấu hình (xem `Settings`) —
không hard-code số chính sách ở đây.

Lỗi (spec dòng 219): gọi mô hình hỏng thì adapter 6.1 thử lại có giãn cách
(theo `model_max_retries`/`model_retry_base_delay_seconds`); hết lượt thì
adapter báo `ModelCallError`. Reflector KHÔNG thử lại cùng một lần gọi
(tránh hai vòng thử lại nhân nhau) mà đổi lỗi thành `ReflectorBatchError`
— bên gọi bắt một loại lỗi duy nhất để đánh dấu cả lô thất bại rồi dừng,
không nuốt lỗi, không trả kết quả rỗng im lặng. Ngoại lệ duy nhất (sửa
tràn context 05/12/2026): một lô đường trace thất bại vì tràn/parse thì
Reflector chia đôi lô và gọi lại trên từng nửa với prompt nhỏ hơn (đệ quy
tới lô 5) — đây không phải thử lại cùng lần gọi mà là giảm kích thước
prompt, lưới an toàn khi prompt một lô vẫn tràn context dù đã nén facts;
lô 5 vẫn hỏng thì `ReflectorBatchError` như cũ.

Quyết định thiết kế (ghi rõ để review):
- Trần cắt theo thứ tự mô hình trả về (luật đầu giữ lại): mô hình liệt kê
  luật tin nhất trước là giả thuyết hợp lý nhất khi không có số đo; sắp
  xếp lại theo khóa canonical sẽ mất thứ tự đó. Trần áp dụng từng lượt
  gọi (schema `maxItems` từng lượt): lượt response riêng có trần riêng,
  insight hai lượt gộp theo thứ tự lượt chính trước, lượt response sau —
  không cắt gộp, nếu không lượt chính đủ trần sẽ đẩy hết luật response
  ra khỏi kết quả (S5b, 02/12/2026).
- Prompt trace mang định nghĩa hai mẫu + hai ví dụ mẫu (S5a,
  02/12/2026): prompt cũ chỉ nêu tên hai mẫu, mô hình Qwen3-8B với
  `/no_think` mặc định gắn mọi mẫu thứ tự thành `precedence` (lượt chạy
  11.2: `response` = 0 ở cả 5 tenant). Đường tài liệu v6 có ví dụ cả hai
  mẫu và sinh được `response` — prompt trace nay theo cùng cách.
- Case trong lô là bằng chứng mô hình đã thấy (ghi trong prompt); kiểm
  đúng/sai từng luật là việc của Governor và phép đo (BĐ3), không phải
  của Reflector — nên Reflector không tính support từng luật.
- `evidence_episode_ids` gắn id episode thật cho Insight từ trace: mỗi luật
  mang id của các episode thể hiện mẫu của nó (tính từ `activities` +
  `episode_ids` của trajectory — `response(A, B)` lấy episode của A rồi B
  sau A; `precedence(A, B)` lấy episode của A trước B); luật nào không có
  trajectory nào thể hiện mẫu thì evidence rỗng (mô hình có thể đã đề xuất
  luật không có bằng chứng — Governor và phép đo sẽ loại). Đường tài liệu
  vẫn để rỗng vì tài liệu không có episode làm bằng chứng.
- `reflect` nhận lô rỗng (hoặc tài liệu rỗng) thì trả kết quả rỗng, không
  gọi mô hình — không có dữ liệu thì không có insight.
- `reflect_document_once` (lần thử 6 chống liệt kê, 9.1): một lần gọi mô
  hình cho một đoạn tài liệu, chỉ hỏi đúng 1 luật (schema `maxItems = 1`
  + prompt một luật + danh sách loại trừ các luật đã tìm được). Trả thêm
  danh sách loại trừ đã cập nhật để bên gọi lặp: luật bị lọc trích dẫn
  bỏ vẫn vào danh sách loại trừ (mô hình đã sinh ra nó, lần sau không
  lặp lại). Lọc vòng tự thân (activation == target sau khi khớp khái
  niệm) do `wabo_rules` làm — Reflector không biết mã canonical (tránh
  import vòng), và hai khái niệm khác nhau luôn khớp về hai mã khác nhau
  (bảng gắn: 13 khái niệm -> 13 mã canonical distinct, đã kiểm thật
  2026-11-09, có test giữ).
- `seed` gắn lúc dựng Reflector (chữ ký `ReflectorFn` của coordinator
  không có tham số seed); người gọi truyền seed của vòng học để xác định.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from praxon_core.adapters.language_model import LanguageModel, ModelCallError
from praxon_core.learning.coordinator import ReflectorResult
from praxon_core.learning.curator import FactRead, Insight, InsightSource
from praxon_core.learning.declare_schema import (
    DeclareRule,
    GroundedCombo,
    ReflectorOutputError,
    document_output_schema,
    grounded_combo_output_schema,
    parse_reflector_output,
    trace_output_schema,
)
from praxon_core.learning.generator import Trajectory
from praxon_core.settings import Settings

__all__ = [
    "GroundedCallResult",
    "Reflector",
    "ReflectorBatchError",
    "reflector_from_settings",
]

#: Cỡ lô nhỏ nhất còn được chia đôi khi một lô trace thất bại vì tràn
#: (sửa tràn context 05/12/2026): lô ≤ 5 mà vẫn hỏng thì lỗi không còn
#: do kích thước prompt (prompt lô 5 nhỏ hơn lô 20 khoảng 4 lần phần
#: trace) nên ném `ReflectorBatchError` như cũ thay vì chia tiếp.
_MIN_SPLIT_BATCH_SIZE = 5


class ReflectorBatchError(RuntimeError):
    """Một lô Reflector thất bại (gọi mô hình hỏng sau khi thử lại, hoặc đầu ra sai lược đồ).

    Bên gọi bắt lỗi này để đánh dấu cả lô thất bại rồi dừng — không nuốt lỗi,
    không dùng luật nửa vời (spec dòng 219, task 6.4). Nguyên nhân gốc nằm
    trong `__cause__` (`ModelCallError` hoặc `ReflectorOutputError`).
    """


@dataclass(frozen=True)
class GroundedCallResult:
    """Kết quả một lần gọi grounded (A2-full, 9.1): luật giữ + tập cho phép còn lại.

    `result` là kết quả chuẩn của Reflector (0/1 insight, token, số luật
    bị lọc trích dẫn); `kept_rules` là luật giữ sau lọc trích dẫn + cổng
    căn cứ, kèm trích dẫn nguồn (để bên gọi ghi JSONL và kiểm C8);
    `remaining` là combo cho phép còn lại (đã xóa mọi combo của cặp vừa
    trả — một cặp chỉ giữ tối đa một lần); `grounding_dropped` đếm luật
    bị cổng căn cứ loại; `empty` là mô hình trả rỗng (không luật nào).
    """

    result: ReflectorResult
    kept_rules: tuple[DeclareRule, ...]
    remaining: tuple[GroundedCombo, ...]
    grounding_dropped: int
    empty: bool


class Reflector:
    """Reflector: trajectory/tài liệu thành Insight, theo lô, có trần đầu ra.

    Đường trace: một lần gọi mô hình mỗi lô, cộng một lần gọi riêng mẫu
    `response` khi lần gọi chính không sinh luật `response` nào (S5b).
    `reflect` khớp chữ ký `ReflectorFn` của coordinator nên truyền trực
    tiếp làm `reflect=` cho `run_learning_round`; `reflect_document` là
    đường vào thứ hai (tài liệu quy trình, vd luật Wabo — task 9.1 dùng
    sau).
    """

    def __init__(
        self,
        model: LanguageModel,
        *,
        batch_size: int = 10,
        max_insights_per_batch: int = 20,
        seed: int | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> None:
        """Giữ model và tham số lô; không gọi mạng lúc dựng."""
        if batch_size < 1:
            raise ValueError(f"batch_size phải >= 1, nhận {batch_size}")
        if max_insights_per_batch < 1:
            raise ValueError(f"max_insights_per_batch phải >= 1, nhận {max_insights_per_batch}")
        if max_tokens is not None and max_tokens < 1:
            raise ValueError(f"max_tokens phải >= 1 khi được đặt, nhận {max_tokens}")
        self._model = model
        self._batch_size = batch_size
        self._max_insights_per_batch = max_insights_per_batch
        self._seed = seed
        self._temperature = temperature
        self._max_tokens = max_tokens

    def reflect(
        self,
        trajectories: Sequence[Trajectory],
        facts: Sequence[FactRead],
        *,
        response_pass: bool = True,
    ) -> ReflectorResult:
        """Một lô trajectory thành Insight — khớp `ReflectorFn` của coordinator.

        Chia trajectory thành lô theo `batch_size`, mỗi lô một lần gọi mô
        hình chính; Insight từ trace có `scope="tenant"`. Mỗi Insight mang
        `evidence_episode_ids` là id episode thể hiện mẫu của luật nó mang
        (tính từ trajectory của lô — xem `_evidence_for_rule`); luật nào
        không có trajectory nào thể hiện mẫu thì evidence rỗng. Lô rỗng thì
        trả kết quả rỗng, không gọi mô hình. Một lô nào thất bại thì cả lần
        gọi này thất bại (`ReflectorBatchError`) — không trả insight nửa vời.

        Chia đôi lô khi tràn (sửa tràn context 05/12/2026): một lô thất
        bại (gọi mô hình hỏng hoặc đầu ra không parse được — dấu hiệu
        prompt + đầu ra vượt context) thì chia đôi lô và chạy lại từng
        nửa với prompt nhỏ hơn, đệ quy tới lô 5 (`_MIN_SPLIT_BATCH_SIZE`);
        trần luật chia tỉ lệ theo cỡ lô con (tổng trần hai nửa = trần lô
        gốc) để mật độ insight không đổi. Lô 5 vẫn hỏng thì
        `ReflectorBatchError` như cũ. Token của lần gọi hỏng không đếm
        được (adapter không trả usage khi lỗi) nên tổng token có thể
        thiếu phần của các lần gọi hỏng trước khi chia — dự trữ ngân
        sách của coordinator tính theo số lần gọi dự kiến nên vẫn chặn
        được trước khi gọi.

        Lượt gọi riêng `response` (S5b, 02/12/2026): lần gọi chính của một
        lô không sinh luật `response` nào thì gọi thêm một lần cho chính
        lô đó với prompt chỉ hỏi `response` + schema ép enum `["response"]`
        (`trace_output_schema(template="response")`); insight hai lượt gộp
        theo thứ tự lượt chính trước, lượt response sau, token cộng dồn cả
        hai lượt. Lần gọi chính đã có `response` thì không gọi lượt hai —
        không tốn token thừa. Trần `max_insights_per_batch` áp dụng từng
        lượt (schema `maxItems` từng lượt), không cắt gộp. Lượt hai thất
        bại thì cả lô thất bại như mọi lần gọi hỏng (và kích hoạt chia
        đôi như trên). `response_pass=False`
        tắt lượt hai (chuỗi nhiều vòng chỉ chạy lượt response ở vòng đầu —
        giao thức nhanh 03/12/2026); mặc định True giữ nguyên hành vi S5b.
        """
        ordered = tuple(trajectories)
        if not ordered:
            return ReflectorResult(insights=(), tokens_in=0, tokens_out=0)
        insights: list[Insight] = []
        tokens_in = 0
        tokens_out = 0
        for start in range(0, len(ordered), self._batch_size):
            batch = ordered[start : start + self._batch_size]
            batch_insights, batch_in, batch_out = self._reflect_batch(
                batch,
                facts,
                cap=self._max_insights_per_batch,
                response_pass=response_pass,
            )
            insights.extend(batch_insights)
            tokens_in += batch_in
            tokens_out += batch_out
        return ReflectorResult(
            insights=tuple(insights), tokens_in=tokens_in, tokens_out=tokens_out
        )

    def _reflect_batch(
        self,
        batch: Sequence[Trajectory],
        facts: Sequence[FactRead],
        *,
        cap: int,
        response_pass: bool,
    ) -> tuple[list[Insight], int, int]:
        """Một lô trace: gọi chính (+ lượt response khi cần), chia đôi khi hỏng.

        Thất bại (`ReflectorBatchError` từ `_call_model`) mà lô còn lớn
        hơn `_MIN_SPLIT_BATCH_SIZE` thì chia đôi tại điểm giữa và chạy
        đệ quy từng nửa — prompt mỗi nửa nhỏ hơn nên hết tràn; trần luật
        chia tỉ lệ (nửa đầu nhận phần tỉ lệ theo cỡ, nửa sau nhận phần
        còn lại, tối thiểu 1) để tổng trần hai nửa bằng trần lô gốc.
        Lô đã ở cỡ tối thiểu mà vẫn hỏng thì ném lại lỗi gốc — không
        nuốt lỗi, không trả insight nửa vời.
        """
        try:
            return self._reflect_batch_once(batch, facts, cap=cap, response_pass=response_pass)
        except ReflectorBatchError:
            if len(batch) <= _MIN_SPLIT_BATCH_SIZE:
                raise
            middle = len(batch) // 2
            first, second = batch[:middle], batch[middle:]
            first_cap = max(1, cap * len(first) // len(batch))
            second_cap = max(1, cap - first_cap)
            first_insights, first_in, first_out = self._reflect_batch(
                first, facts, cap=first_cap, response_pass=response_pass
            )
            second_insights, second_in, second_out = self._reflect_batch(
                second, facts, cap=second_cap, response_pass=response_pass
            )
            return (
                [*first_insights, *second_insights],
                first_in + second_in,
                first_out + second_out,
            )

    def _reflect_batch_once(
        self,
        batch: Sequence[Trajectory],
        facts: Sequence[FactRead],
        *,
        cap: int,
        response_pass: bool,
    ) -> tuple[list[Insight], int, int]:
        """Một lần chạy một lô trace: gọi chính, rồi lượt response nếu thiếu."""
        insights: list[Insight] = []
        rules, tokens_in, tokens_out = self._call_model(
            _trace_batch_prompt(batch, facts, max_rules=cap),
            json_schema=trace_output_schema(max_rules=cap),
        )
        insights.extend(
            _rules_to_insights(
                rules,
                source=InsightSource.TRACE,
                scope="tenant",
                trajectories=batch,
                cap=cap,
            )
        )
        if not response_pass or any(rule.template == "response" for rule in rules):
            return insights, tokens_in, tokens_out
        response_rules, response_in, response_out = self._call_model(
            _trace_response_prompt(batch, facts, max_rules=cap),
            json_schema=trace_output_schema(max_rules=cap, template="response"),
        )
        insights.extend(
            _rules_to_insights(
                response_rules,
                source=InsightSource.TRACE,
                scope="tenant",
                trajectories=batch,
                cap=cap,
            )
        )
        return insights, tokens_in + response_in, tokens_out + response_out

    def reflect_document(
        self,
        document_text: str,
        facts: Sequence[FactRead],
        *,
        scope: str = "global",
    ) -> ReflectorResult:
        """Tài liệu quy trình thành Insight (đường vào thứ hai, spec dòng 76).

        Một lần gọi mô hình cho cả tài liệu; Insight từ tài liệu có
        `scope="global"` mặc định (luật Wabo vào `global`, task 9.1) và
        không có episode làm bằng chứng. Tài liệu rỗng thì trả kết quả
        rỗng, không gọi mô hình. Luật có trích dẫn nguồn không khớp đoạn
        thì bị bỏ trước khi thành Insight (lọc source-quote, 9.1) và
        được đếm vào `source_quote_dropped`. Đường này dùng schema riêng
        `document_output_schema()` (lần thử 5, 9.1): `activation`/`target`
        chỉ 13 khái niệm Wabo — adapter gửi schema đó cho server để ép
        giải mã và kiểm lại ở phía host.
        """
        if not document_text.strip():
            return ReflectorResult(insights=(), tokens_in=0, tokens_out=0)
        rules, tokens_in, tokens_out = self._call_model(
            _document_prompt(document_text, facts),
            json_schema=document_output_schema(),
        )
        kept, dropped = _filter_rules_by_source_quote(rules, document_text)
        insights = _rules_to_insights(
            kept,
            source=InsightSource.DOCUMENT,
            scope=scope,
            cap=self._max_insights_per_batch,
        )
        return ReflectorResult(
            insights=insights,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            source_quote_dropped=dropped,
        )

    def reflect_document_once(
        self,
        document_text: str,
        facts: Sequence[FactRead],
        excluded: Sequence[str] = (),
        *,
        scope: str = "global",
    ) -> tuple[ReflectorResult, tuple[str, ...]]:
        """Một lần gọi mô hình cho tài liệu, chế độ một luật (lần thử 6, 9.1).

        Hỏi đúng 1 luật: schema riêng có `maxItems = 1` trên mảng `rules`
        (llama-server ép giải mã bằng GBNF) + prompt một luật + danh
        sách loại trừ `excluded` (các luật đã tìm được trong đoạn này,
        dạng `template(activation, target)`). Trả (kết quả, danh sách
        loại trừ đã cập nhật): danh sách mới = cũ + khóa luật mô hình
        vừa trả (nếu có và chưa có) — kể cả luật bị lọc trích dẫn bỏ, để
        lần gọi sau không lặp lại nó. Kết quả chứa 0 hoặc 1 insight (sau
        lọc trích dẫn nguồn). Tài liệu rỗng thì trả kết quả rỗng, danh
        sách loại trừ không đổi, không gọi mô hình. Bên gọi lặp tối đa N
        lần, dừng khi danh sách loại trừ không dài thêm (mô hình trả
        rỗng hoặc lặp luật đã có) — xem `wabo_rules._extract_chunk_one_rule`.
        """
        if not document_text.strip():
            return ReflectorResult(insights=(), tokens_in=0, tokens_out=0), tuple(excluded)
        rules, tokens_in, tokens_out = self._call_model(
            _document_prompt(document_text, facts, excluded=excluded, one_rule=True),
            json_schema=document_output_schema(max_rules=1),
        )
        updated = tuple(excluded)
        if rules:
            key = _one_rule_key(rules[0])
            if key not in updated:
                updated = (*updated, key)
        kept, dropped = _filter_rules_by_source_quote(rules, document_text)
        insights = _rules_to_insights(
            kept,
            source=InsightSource.DOCUMENT,
            scope=scope,
            cap=self._max_insights_per_batch,
        )
        return (
            ReflectorResult(
                insights=insights,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                source_quote_dropped=dropped,
            ),
            updated,
        )

    def reflect_document_grounded(
        self,
        document_text: str,
        facts: Sequence[FactRead],
        allowed_combos: Sequence[GroundedCombo],
        *,
        scope: str = "global",
    ) -> GroundedCallResult:
        """Một lần gọi mô hình cho tài liệu, chế độ có căn cứ (A2-full, 9.1).

        `allowed_combos` là các tổ hợp (cặp, câu nguồn) có căn cứ của đoạn
        — schema enum chỉ cho mô hình chọn đúng một combo trong danh sách
        (không tự đặt trích dẫn). Trả tối đa một luật: parse bằng
        `parse_reflector_output` với schema enum (luật ngoài enum thì
        `ReflectorBatchError` — grammar có lỗi thực thi, lộ ngay, không
        im lặng bỏ); luật qua lọc trích dẫn nguồn rồi cổng căn cứ R1
        (cả hai khái niệm phải có trong chính trích dẫn) mới thành
        insight. Cặp vừa trả bị xóa khỏi tập cho phép — kể cả khi luật
        bị lọc bỏ (mô hình đã sinh ra nó, lần sau không lặp lại).
        Tài liệu rỗng hoặc tập cho phép cạn thì trả rỗng, không gọi mô
        hình (enum rỗng bị server từ chối 400 — het_cap, không phải lỗi).
        """
        allowed = tuple(allowed_combos)
        empty_result = ReflectorResult(insights=(), tokens_in=0, tokens_out=0)
        if not document_text.strip() or not allowed:
            return GroundedCallResult(
                result=empty_result,
                kept_rules=(),
                remaining=allowed,
                grounding_dropped=0,
                empty=False,
            )
        schema = grounded_combo_output_schema(allowed)
        rules, tokens_in, tokens_out = self._call_model(
            _grounded_document_prompt(document_text, facts),
            json_schema=schema,
        )
        if not rules:
            return GroundedCallResult(
                result=ReflectorResult(insights=(), tokens_in=tokens_in, tokens_out=tokens_out),
                kept_rules=(),
                remaining=allowed,
                grounding_dropped=0,
                empty=True,
            )
        rule = rules[0]
        combo: GroundedCombo = ((rule.template, rule.activation, rule.target), rule.source)
        remaining = tuple(c for c in allowed if c[0] != combo[0])
        if combo not in allowed:
            raise ReflectorBatchError(
                f"luật grounded ngoài tập cho phép (lỗi grammar): {combo[0]}"
            )
        kept, dropped = _filter_rules_by_source_quote([rule], document_text)
        grounding_dropped = 0
        kept_rules: tuple[DeclareRule, ...] = ()
        if kept:
            if _term_in_text(rule.activation, rule.source) and _term_in_text(
                rule.target, rule.source
            ):
                kept_rules = (rule,)
            else:
                grounding_dropped = 1
        insights = _rules_to_insights(
            kept_rules,
            source=InsightSource.DOCUMENT,
            scope=scope,
            cap=self._max_insights_per_batch,
        )
        return GroundedCallResult(
            result=ReflectorResult(
                insights=insights,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                source_quote_dropped=dropped,
            ),
            kept_rules=kept_rules,
            remaining=remaining,
            grounding_dropped=grounding_dropped,
            empty=False,
        )

    def _call_model(
        self, prompt: str, *, json_schema: dict[str, Any] | None = None
    ) -> tuple[list[DeclareRule], int, int]:
        """Một lần gọi mô hình cho một lô: thất bại thì cả lô thất bại.

        Adapter 6.1 đã thử lại lỗi tạm thời có giãn cách; hết lượt (hoặc
        phản hồi sai hợp đồng) thì nó báo `ModelCallError` — đổi thành
        `ReflectorBatchError` để bên gọi bắt một loại duy nhất. Đầu ra
        parse sai lược đồ cũng vậy (phòng thủ thêm, vì adapter đã kiểm
        ở phía host). `json_schema` không truyền thì dùng schema đường
        trace (`trace_output_schema()` — không trường `source` từ sửa
        tràn context 05/12/2026); đường tài liệu truyền schema riêng.
        """
        schema = json_schema if json_schema is not None else trace_output_schema()
        try:
            result = self._model.complete(
                prompt,
                json_schema=schema,
                temperature=self._temperature,
                seed=self._seed,
                max_tokens=self._max_tokens,
            )
        except ModelCallError as exc:
            raise ReflectorBatchError(
                f"lô Reflector thất bại: gọi mô hình hỏng: {exc}"
            ) from exc
        try:
            rules = parse_reflector_output(result.text, schema=schema)
        except ReflectorOutputError as exc:
            raise ReflectorBatchError(
                f"lô Reflector thất bại: đầu ra không khớp lược đồ: {exc}"
            ) from exc
        return (
            rules,
            result.prompt_tokens or 0,
            result.completion_tokens or 0,
        )


def reflector_from_settings(settings: Settings, model: LanguageModel) -> Reflector:
    """Dựng Reflector từ Settings (trần lô theo cấu hình, BĐ4).

    `seed` để `None` ở đây — người gọi muốn xác định thì dựng trực tiếp
    với seed của vòng học (chữ ký `ReflectorFn` không có tham số seed).
    """
    return Reflector(
        model,
        batch_size=settings.reflector_batch_size,
        max_insights_per_batch=settings.reflector_max_insights_per_batch,
    )


def _facts_block(facts: Sequence[FactRead]) -> str:
    """Fact hiện hành dạng nén theo nhóm (để mô hình khỏi đề xuất lại).

    Dạng nén (sửa tràn context 05/12/2026): fact không điều kiện gom
    theo (template, activation) thành một dòng `- A -> B, C, D` mỗi
    nhóm; fact có condition giữ khóa canonical đầy đủ ở mục riêng
    `có điều kiện:` — điều kiện là đối số thứ ba của khóa nên gom theo
    activation sẽ mất nó. Không mất thông tin: giải nén từng dòng nhóm
    cho lại đúng tập khóa `template(activation, target)` gốc (kể cả
    khóa trùng giữa các scope — target trùng vẫn liệt kê đủ số lần);
    test giữ bất biến này. Dạng một-khóa-mỗi-dòng cũ chiếm 71-79%
    prompt Reflector và lặp nguyên vẹn mọi lần gọi — prompt tệ nhất lô
    20 vượt cả context 40.960 ở m2/m5 (chuỗi 04/12/2026 dừng ở m1);
    dạng nén đưa khối facts m1 từ 45.749 xuống 17.262 ký tự (đo bằng
    code thật, `simulate_fix3_2026-12-04.py`).
    """
    groups: dict[tuple[str, str], list[str]] = {}
    conditioned: list[str] = []
    for fact in facts:
        if fact.condition is None:
            groups.setdefault((fact.template, fact.activation), []).append(fact.target)
        else:
            conditioned.append(fact.canonical_key)
    lines: list[str] = []
    for template in sorted({tpl for tpl, _ in groups}):
        lines.append(f"{template}:")
        for tpl, activation in sorted(key for key in groups if key[0] == template):
            targets = ", ".join(sorted(groups[(tpl, activation)]))
            lines.append(f"- {activation} -> {targets}")
    if conditioned:
        lines.append("có điều kiện:")
        lines.extend(f"- {key}" for key in sorted(conditioned))
    if not lines:
        return "Chưa có fact nào."
    return "\n".join(lines)


def _attributes_text(attributes: dict[str, Any]) -> str:
    """Thuộc tính case dạng ` [k=v, ...]` (rỗng thì chuỗi rỗng)."""
    if not attributes:
        return ""
    parts = [f"{key}={value}" for key, value in sorted(attributes.items())]
    return " [" + ", ".join(parts) + "]"


#: Định nghĩa hai mẫu Declare tầng 1 cho prompt trace (S5a, 02/12/2026):
#: prompt cũ chỉ nêu tên hai mẫu, mô hình mặc định gắn mọi mẫu thứ tự
#: thành `precedence` (lượt chạy 11.2: `response` = 0 ở cả 5 tenant).
#: Định nghĩa viết theo ngữ nghĩa kiểm chứng của `_evidence_for_rule` /
#: miner: `response` ràng buộc chiều A→B, `precedence` ràng buộc chiều
#: B←A — hai mẫu khác nhau ở hoạt động nào bị ràng buộc, không phải ở
#: thứ tự quan sát được trong một trace đơn lẻ.
TRACE_TEMPLATE_DEFINITIONS = (
    "Định nghĩa hai mẫu:\n"
    "- response(A, B): mỗi lần A xuất hiện trong một case thì B xuất hiện "
    "sau đó trong cùng case.\n"
    "- precedence(A, B): B chỉ xuất hiện khi A đã xuất hiện trước đó "
    "trong case."
)

#: Ví dụ mẫu response cho prompt trace: cùng luật response đầu tiên của
#: `DOCUMENT_FEW_SHOT_EXAMPLES` (từ vựng BPIC/Wabo) nhưng bỏ trường
#: `source` — schema trace không còn trường này (sửa tràn context
#: 05/12/2026); ví dụ còn `source` sẽ dạy mô hình sinh trường ngoài
#: schema. Đường tài liệu sinh được response với luật này.
TRACE_RESPONSE_EXAMPLE = (
    '{"template": "response", "activation": "ontwerpbesluit", "target": "ter inzage"}'
)

#: Ví dụ mẫu precedence cho prompt trace: cùng luật precedence thứ hai
#: của `DOCUMENT_FEW_SHOT_EXAMPLES`, bỏ trường `source` như trên.
TRACE_PRECEDENCE_EXAMPLE = (
    '{"template": "precedence", "activation": "ter inzage", "target": "beroep"}'
)

#: Khối ví dụ mẫu của prompt trace chính: câu mở đầu nói rõ ví dụ chỉ để
#: tham khảo cách trích, không dùng lại (cùng cách mở đầu của
#: `DOCUMENT_FEW_SHOT_EXAMPLES`).
TRACE_FEW_SHOT_EXAMPLES = (
    "Ví dụ mẫu (chỉ để tham khảo cách trích, không dùng lại các luật này):\n"
    + TRACE_RESPONSE_EXAMPLE
    + "\n"
    + TRACE_PRECEDENCE_EXAMPLE
)


def _trace_block_lines(batch: Sequence[Trajectory], facts: Sequence[FactRead]) -> list[str]:
    """Khối trace + fact hiện hành dùng chung cho hai prompt đường trace."""
    lines = ["Trace (case_id: hoạt động theo thứ tự):"]
    for trajectory in batch:
        lines.append(
            f"- {trajectory.case_id}{_attributes_text(trajectory.attributes)}: "
            + " -> ".join(trajectory.activities)
        )
    lines.append("")
    lines.append("Fact hiện hành (đừng đề xuất lại):")
    lines.append(_facts_block(facts))
    lines.append("/no_think")
    return lines


def _trace_batch_prompt(
    batch: Sequence[Trajectory], facts: Sequence[FactRead], *, max_rules: int
) -> str:
    """Prompt cho một lô trajectory: định nghĩa + ví dụ + trace + fact hiện hành.

    `max_rules` là trần số luật mỗi lô (tham số cấu hình của Reflector,
    bất biến 4): dòng trần trong prompt và `maxItems` của schema cùng
    sinh từ một giá trị này — prompt là chỉ dẫn mềm, schema là chặn
    cứng ở tầng giải mã (lỗi 11.2 P1 01/12/2026: chỉ dẫn mềm bị bỏ
    qua, liệt kê tới đầy context làm JSON bị cắt cụt).

    Khối định nghĩa hai mẫu + hai ví dụ mẫu (S5a, 02/12/2026) đứng
    trước khối trace, cùng vị trí khối ví dụ của prompt tài liệu v6:
    prompt cũ chỉ nêu tên hai mẫu nên mô hình gắn mọi mẫu thứ tự
    thành `precedence` (lượt chạy 11.2: `response` = 0 ở cả 5
    tenant). `/no_think` giữ ở cuối prompt như trước.
    """
    lines = [
        "Đề xuất luật thứ tự Declare (response/precedence) từ các trace sau.",
        "Chỉ đề xuất luật có bằng chứng trong trace; trả JSON theo lược đồ.",
        f"Tối đa {max_rules} luật.",
        TRACE_TEMPLATE_DEFINITIONS,
        TRACE_FEW_SHOT_EXAMPLES,
        "",
    ]
    lines.extend(_trace_block_lines(batch, facts))
    return "\n".join(lines)


def _trace_response_prompt(
    batch: Sequence[Trajectory], facts: Sequence[FactRead], *, max_rules: int
) -> str:
    """Prompt lượt gọi riêng `response` cho một lô trajectory (S5b).

    Chỉ hỏi luật `response`: định nghĩa riêng mẫu response + ví dụ
    response duy nhất; schema đi kèm ép enum `["response"]`
    (`trace_output_schema(template="response")`) nên mô hình không
    thể trả `precedence` ở tầng giải mã — prompt là chỉ dẫn mềm,
    schema là chặn cứng, cùng nguyên tắc trần cứng FIX 4. Khối trace
    + fact hiện hành dùng chung với prompt chính (`_trace_block_lines`),
    `/no_think` ở cuối như prompt chính.
    """
    lines = [
        "Đề xuất luật thứ tự Declare mẫu response từ các trace sau.",
        "Chỉ đề xuất luật response có bằng chứng trong trace; trả JSON theo lược đồ.",
        f"Tối đa {max_rules} luật.",
        "Định nghĩa: response(A, B): mỗi lần A xuất hiện trong một case "
        "thì B xuất hiện sau đó trong cùng case.",
        "Ví dụ mẫu (chỉ để tham khảo cách trích, không dùng lại luật này):",
        TRACE_RESPONSE_EXAMPLE,
        "",
    ]
    lines.extend(_trace_block_lines(batch, facts))
    return "\n".join(lines)


#: Phiên bản prompt tài liệu (ghi chú luật + ví dụ mẫu v6, xem
#: `DOCUMENT_RULES_NOTE` và `DOCUMENT_FEW_SHOT_EXAMPLES`).
DOCUMENT_PROMPT_VERSION = "v6"

#: Ghi chú luật cho prompt tài liệu v6 (lần thử 4 chống liệt kê, 9.1):
#: chỉ giữ cap 15 luật + câu trích dẫn nguồn từ khối v4; khối từ vựng
#: 13 khái niệm đã bỏ vì mô hình liệt kê nó thay vì đọc văn bản (lần 1-3
#: đều thất bại khi khối còn trong prompt; lần trích v1 không khối thì
#: không liệt kê). Không còn danh sách khái niệm để liệt kê; ví dụ mẫu
#: dưới đây là hướng dẫn từ vựng duy nhất.
DOCUMENT_RULES_NOTE = (
    "Tối đa 15 luật. Mỗi luật phải kèm trường source là một trích dẫn "
    "nguyên văn (một câu hoặc một phần câu) trong đoạn mà luật đó lấy từ "
    "đó, không bịa trích dẫn."
)


#: Ghi chú luật cho prompt tài liệu chế độ một luật (lần thử 6 chống liệt
#: kê, 9.1): chỉ trả đúng 1 luật (không trả danh sách nhiều luật); câu
#: trích dẫn nguồn giữ nguyên như v6. Dùng thay `DOCUMENT_RULES_NOTE`
#: ("Tối đa 15 luật") khi hỏi một luật một lần gọi.
DOCUMENT_ONE_RULE_NOTE = (
    "Chỉ trả đúng 1 luật (không trả danh sách nhiều luật). Mỗi luật phải "
    "kèm trường source là một trích dẫn nguyên văn (một câu hoặc một phần "
    "câu) trong đoạn mà luật đó lấy từ đó, không bịa trích dẫn."
)

#: Câu mở đầu khối loại trừ cho prompt một luật: các luật đã tìm được
#: trong đoạn này, mô hình không lặp lại chúng ở lần gọi sau.
DOCUMENT_EXCLUSION_INTRO = "Các luật sau đã tìm được, không lặp lại chúng:"


#: Ví dụ mẫu few-shot cho prompt tài liệu v6 (lần thử 4 chống liệt kê, 9.1):
#: 4 luật thật trích từ 3 đoạn khác nhau (30, 31, 45; không nằm trong tập
#: thí nghiệm 0/7/12), phủ 6 khái niệm: ontwerpbesluit, ter inzage, beroep,
#: voorlopige voorziening, beschikking, bekendmaking. Mỗi ví dụ gồm
#: template/activation/target/source đầy đủ; trích dẫn nguyên văn trong
#: đoạn nguồn (đã kiểm bằng bộ lọc thật + `resolve_activity`). Câu mở đầu
#: nói rõ ví dụ chỉ để tham khảo cách trích, không dùng lại.
DOCUMENT_FEW_SHOT_EXAMPLES = (
    "Ví dụ mẫu (trích đúng từ một đoạn khác, chỉ để tham khảo cách trích, "
    "không dùng lại các luật này):\n"
    '{"template": "response", "activation": "ontwerpbesluit", "target": '
    '"ter inzage", "source": "In gevallen waarin een ander bestuursorgaan '
    "dan burgemeester en wethouders bevoegd gezag is, ligt het "
    "ontwerpbesluit, met de daarop betrekking hebbende stukken die "
    "redelijkerwijs nodig zijn voor een beoordeling van het ontwerpbesluit, "
    "tevens ter inzage in de gemeente waar het betrokken project in "
    'hoofdzaak zal worden of wordt uitgevoerd."}\n'
    '{"template": "precedence", "activation": "ter inzage", "target": '
    '"beroep", "source": "De termijn voor indiening van een beroepschrift '
    "tegen het besluit houdende de aanwijzing vangt aan met ingang van de "
    'dag na die waarop dit besluit ter inzage is gelegd."}\n'
    '{"template": "precedence", "activation": "voorlopige voorziening", '
    '"target": "beschikking", "source": "Indien in gevallen als bedoeld in '
    "het tweede lid, gedurende de daar bedoelde termijn bij de bevoegde "
    "rechter een verzoek om voorlopige voorziening is gedaan, treedt de "
    'beschikking niet in werking voordat op dat verzoek is beslist."}\n'
    '{"template": "response", "activation": "beschikking", "target": '
    '"bekendmaking", "source": "Indien toepassing is gegeven aan het eerste '
    "tot en met derde lid, wordt de beschikking op de aanvraag "
    "tegelijkertijd en op dezelfde wijze met het besluit, houdende de "
    'aanwijzing, bekendgemaakt."}'
)


def _one_rule_key(rule: DeclareRule) -> str:
    """Khóa một luật trong danh sách loại trừ: `template(activation, target)`."""
    return (
        f"{rule.template.strip().lower()}"
        f"({rule.activation.strip().lower()}, {rule.target.strip().lower()})"
    )


def _document_prompt(
    document_text: str,
    facts: Sequence[FactRead],
    *,
    excluded: Sequence[str] = (),
    one_rule: bool = False,
) -> str:
    """Prompt cho tài liệu quy trình: chỉ trích luật thứ tự.

    `one_rule` thì chỉ hỏi đúng 1 luật (ghi chú một luật thay ghi chú v6
    "Tối đa 15 luật"); `excluded` là các luật đã tìm được trong đoạn này
    (dạng `template(activation, target)`) — mô hình không lặp lại chúng
    (lần thử 6 chống liệt kê, 9.1). Mặc định (không truyền gì) thì prompt
    đúng v6 nguyên văn.
    """
    lines = [
        "Trích luật thứ tự Declare (response/precedence) từ tài liệu sau.",
        "Chỉ trích luật thứ tự (không trích luật thời hạn); trả JSON theo lược đồ.",
        DOCUMENT_ONE_RULE_NOTE if one_rule else DOCUMENT_RULES_NOTE,
        DOCUMENT_FEW_SHOT_EXAMPLES,
    ]
    if excluded:
        lines.append(DOCUMENT_EXCLUSION_INTRO)
        lines.extend(f"- {key}" for key in excluded)
    lines.extend(
        [
            "",
            "Tài liệu:",
            document_text,
            "",
            "Fact hiện hành (đừng đề xuất lại):",
            _facts_block(facts),
        ]
    )
    return "\n".join(lines)


def _grounded_document_prompt(
    document_text: str,
    facts: Sequence[FactRead],
) -> str:
    """Prompt một luật có căn cứ: như `_document_prompt` một luật, không loại trừ.

    Loại trừ KHÔNG nằm trong prompt — chỉ sống trong grammar (enum combo),
    đây là điểm cô lập cơ chế của S4. Ví dụ mẫu giữ nguyên v6
    (`DOCUMENT_FEW_SHOT_EXAMPLES`, đã ở dạng tách trường) vì enum schema
    phát object {template, activation, target, source} trực tiếp (H3) —
    không cần định dạng lại ví dụ sang dạng "pair" như thí nghiệm.
    Định dạng object do schema enum ép (GBNF), không cần dòng mô tả
    format riêng trong prompt.
    """
    return _document_prompt(document_text, facts, one_rule=True)


def _term_in_text(term: str, text: str) -> bool:
    """Khái niệm xuất hiện word-boundary trong text (lưới an toàn cổng R1).

    Cùng định nghĩa với `wabo_rules.is_grounded` (cả hai khái niệm phải
    có trong trích dẫn) — nhưng Reflector không import `wabo_rules`
    (import vòng: `wabo_rules` import Reflector), nên matcher sống ở
    đây và test bắt hai bên phải đồng ý trên cùng bộ ca.
    """
    return re.search(r"\b" + re.escape(term) + r"\b", text, re.IGNORECASE) is not None


def _normalize_source_quote(text: str) -> str:
    """Chuẩn hóa trích dẫn nguồn: chữ thường + gộp mọi khoảng trắng."""
    return " ".join(text.lower().split())


def _filter_rules_by_source_quote(
    rules: Sequence[DeclareRule], document_text: str
) -> tuple[list[DeclareRule], int]:
    """Bỏ luật có trích dẫn nguồn không khớp đoạn tài liệu.

    Trích dẫn rỗng hoặc (sau chuẩn hóa) không xuất hiện trong đoạn thì
    luật bị bỏ: mô hình liệt kê từ vựng sẽ gắn trích dẫn bừa hoặc rỗng.
    Chuẩn hóa cả hai phía nên trích dẫn lệch ngắt dòng/khoảng trắng vẫn
    khớp. Trả (luật giữ lại, số luật bị bỏ).
    """
    normalized_text = _normalize_source_quote(document_text)
    kept: list[DeclareRule] = []
    dropped = 0
    for rule in rules:
        quote = _normalize_source_quote(rule.source)
        if quote and quote in normalized_text:
            kept.append(rule)
        else:
            dropped += 1
    return kept, dropped


def _evidence_for_rule(rule: DeclareRule, trajectories: Sequence[Trajectory]) -> list[str]:
    """Id episode thể hiện mẫu của một luật, theo thứ tự trajectory trong lô.

    Chỉ episode nào thực sự thể hiện mẫu mới được gắn (tiêu chí (a) của đề
    xuất): `response(A, B)` lấy episode của A đầu tiên rồi B đầu tiên sau
    A đó; `precedence(A, B)` lấy episode của A đầu tiên trước B đầu tiên.
    Mỗi trajectory đóng góp tối đa 2 id (một cặp A/B); trajectory nào
    không thể hiện mẫu thì không đóng góp. Mẫu lạ (ngoài tầng 1) thì không
    có evidence — schema 6.2 chỉ cho `response`/`precedence` nên trường
    hợp này không xảy ra ở đường chính, chỉ phòng thủ.

    `activities` và `episode_ids` của một trajectory phải cùng độ dài
    (`replay` giữ khớp từng vị trí); lệch thì ValueError ngay — bằng
    chứng sai hình dạng phải lộ ra, không im lặng gắn thiếu.
    """
    evidence: list[str] = []
    for trajectory in trajectories:
        activities = trajectory.activities
        episode_ids = trajectory.episode_ids
        if len(activities) != len(episode_ids):
            raise ValueError(
                f"trajectory {trajectory.case_id}: activities ({len(activities)}) "
                f"không khớp episode_ids ({len(episode_ids)})"
            )
        pair: tuple[int, int] | None = None
        if rule.template == "response":
            try:
                first_a = activities.index(rule.activation)
            except ValueError:
                continue
            for j in range(first_a + 1, len(activities)):
                if activities[j] == rule.target:
                    pair = (first_a, j)
                    break
        elif rule.template == "precedence":
            try:
                first_b = activities.index(rule.target)
            except ValueError:
                continue
            for i in range(first_b):
                if activities[i] == rule.activation:
                    pair = (i, first_b)
                    break
        if pair is None:
            continue
        for index in pair:
            episode_id = str(episode_ids[index])
            if episode_id not in evidence:
                evidence.append(episode_id)
    return evidence


def _rules_to_insights(
    rules: Sequence[DeclareRule],
    *,
    source: InsightSource,
    scope: str,
    trajectories: Sequence[Trajectory] = (),
    cap: int,
) -> tuple[Insight, ...]:
    """Luật thành Insight, cắt ở trần — giữ thứ tự mô hình trả về.

    Mỗi Insight mang `evidence_episode_ids` riêng: id episode thể hiện
    mẫu của chính luật đó (tính từ `trajectories` — xem
    `_evidence_for_rule`). Đường tài liệu không truyền trajectory nên
    evidence rỗng (tài liệu không có episode làm bằng chứng).
    """
    kept = rules[:cap]
    return tuple(
        Insight(
            template=rule.template,
            activation=rule.activation,
            target=rule.target,
            condition=rule.condition_string,
            evidence_episode_ids=_evidence_for_rule(rule, trajectories),
            source=source,
            scope=scope,
        )
        for rule in kept
    )
