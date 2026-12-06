"""JSON schema Declare cho đầu ra của Reflector (task 6.2, spec dòng 88, 176).

Spec bất biến 3 (dòng 88): "Đầu ra của Reflector luôn đúng lược đồ. Giải
mã có ràng buộc loại lỗi cú pháp; đúng cú pháp chưa có nghĩa là đúng luật,
đó là việc của Governor và của phép đo." Spec dòng 176: "JSON schema của
Reflector chỉ cho các mẫu trong từ vựng, nên mô hình không thể sinh luật
thời hạn."

Từ vựng (ADR 0004, Q1a — đã chốt): schema chỉ cho tầng 1 (`response`,
`precedence`). Tầng 2 (`succession`, `init`, `end`, `not_response`,
`not_precedence`) chỉ ghi nguồn để diễn giải, không phát sinh fact — nên
schema KHÔNG cho mô hình sinh chúng (chặn ở schema, không phải ở cổng vào
kho: luật tầng 2 không bao giờ rời khỏi mô hình). Muốn nâng tầng thì sửa
ADR trước, rồi mới sửa schema này (có test bắt).

Luật thời hạn bị chặn theo cấu trúc, không phải bằng danh sách cấm:
mọi object đều `additionalProperties: false` (không có chỗ cho trường
`deadline`/`within`/`duration`/`time_limit` hay bất kỳ trường thời gian
nào), và `condition` là object có cấu trúc với phép so sánh chỉ `=`/`!=`
trên thuộc tính phân loại — không có phép so sánh thời gian, không có
trường đơn vị/khoảng thời gian. Điều kiện dạng chuỗi tự do sẽ cho mô hình
nhét "within 8 weeks" vào, nên điều kiện KHÔNG phải chuỗi tự do.

Cách dùng: Reflector (6.4) truyền `DECLARE_OUTPUT_SCHEMA` cho adapter
(`LanguageModel.complete(..., json_schema=...)`) — adapter gửi
`response_format` cho server (giải mã có ràng buộc) VÀ kiểm lại ở phía
host bằng `jsonschema` — rồi gọi `parse_reflector_output` để lấy danh
sách `DeclareRule` có kiểu. Khóa đệm (spec dòng 189) băm schema này, nên
đổi schema là đổi khóa đệm.

Không có `maxItems` cho `rules` trong hằng `DECLARE_OUTPUT_SCHEMA`: trần
số insight mỗi lô là tham số cấu hình của Reflector (bất biến 4, task
6.4), không phải hằng của schema — hard-code nó ở đây là hard-code số
chính sách. Builder `trace_output_schema` nhận `max_rules` từ bên gọi
(Reflector truyền `max_insights_per_batch` của cấu hình) và đặt
`maxItems` vào bản sao — llama-server chuyển thành GBNF nên mô hình
không thể liệt kê quá trần (lỗi 11.2 P1 01/12/2026: trần mềm trong
prompt bị bỏ qua, liệt kê tới đầy context làm JSON bị cắt cụt).
Builder còn nhận `template` (S5b, 02/12/2026): ép enum của trường
`template` về đúng một mẫu tầng 1 cho lượt gọi riêng response của
Reflector — không truyền thì schema mặc định không đổi từng byte.

Mỗi luật phải kèm `source`: trích dẫn nguyên văn (một câu hoặc một phần
câu) trong đoạn mà luật đó lấy từ đó, là lần thử 2 chống liệt kê từ vựng
(9.1, 2026-11-09). Schema bắt buộc trường này (`minLength: 1`) nên mô
hình thiếu trích dẫn thì cả lô sai lược đồ; đường tài liệu còn lọc cơ
học sau parse, bỏ luật có trích dẫn không khớp đoạn (xem Reflector).
Đường trace bỏ `source` khỏi schema (`trace_output_schema`, sửa tràn
context 05/12/2026): ở đường trace trường này không được dùng khi tính
evidence (evidence tính từ trajectory) nhưng mỗi luật kèm một trích dẫn
dài làm đầu ra phình tới cắt cụt ở trần context (chuỗi 04/12/2026 dừng
ở m1); đường tài liệu giữ nguyên yêu cầu `source` từng byte.

Đường tài liệu có schema riêng (`document_output_schema`, lần thử 5,
9.1, 2026-11-09): `activation`/`target` là enum 13 khái niệm Wabo
(`term` của bảng gắn, không phải tên hoạt động log) — llama-server
chuyển schema thành GBNF và ép giải mã, nên mô hình không thể sinh từ
ngoài bảng (`omgevingsvergunning`, `2.15`, `bevoegd gezag`) ở hai vị
trí này. Đường trace giữ nguyên `DECLARE_OUTPUT_SCHEMA` (mã log tự do).
Chế độ một luật (lần thử 6, 9.1) truyền `max_rules=1` cho
`document_output_schema`: mảng `rules` bị giới hạn bằng `maxItems` nên
mô hình không thể sinh luật thứ hai — `max_rules` là tham số của bên
gọi, không phải hằng chính sách hard-code (trần insight mỗi lô vẫn là
tham số cấu hình của Reflector, xem trên).
"""

from __future__ import annotations

import copy
import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import jsonschema

from praxon_core.learning.dutch_mapping import (
    DutchMappingTable,
    default_dutch_mapping,
)
from praxon_core.learning.payload import canonical_key_for

__all__ = [
    "CONDITION_OPERATORS",
    "DECLARE_OUTPUT_SCHEMA",
    "DECLARE_RULE_SCHEMA",
    "TIER_1_TEMPLATES",
    "Condition",
    "DeclareRule",
    "GroundedCombo",
    "ReflectorOutputError",
    "document_output_schema",
    "document_rule_schema",
    "grounded_combo_output_schema",
    "parse_reflector_output",
    "trace_output_schema",
    "validate_reflector_output",
]

#: Mẫu Declare tầng 1 (ADR 0004, Q1a): chỉ hai mẫu này được Reflector sinh.
#: Tầng 2 bị chặn ở schema (xem docstring module).
TIER_1_TEMPLATES: tuple[str, ...] = ("response", "precedence")

#: Phép so sánh cho điều kiện trên thuộc tính phân loại (spec dòng 144,
#: 176): chỉ bằng/khác — không có phép so sánh thời gian.
CONDITION_OPERATORS: tuple[str, ...] = ("=", "!=")

#: JSON Schema cho một luật Declare. Viết thẳng (không `$ref`) để bộ
#: chuyển schema → GBNF của llama-server hiểu được chắc chắn.
DECLARE_RULE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "template": {"type": "string", "enum": list(TIER_1_TEMPLATES)},
        "activation": {"type": "string", "minLength": 1},
        "target": {"type": "string", "minLength": 1},
        "source": {"type": "string", "minLength": 1},
        "condition": {
            "type": "object",
            "properties": {
                "attribute": {"type": "string", "minLength": 1},
                "operator": {"type": "string", "enum": list(CONDITION_OPERATORS)},
                "value": {"type": "string", "minLength": 1},
            },
            "required": ["attribute", "operator", "value"],
            "additionalProperties": False,
        },
    },
    "required": ["template", "activation", "target", "source"],
    "additionalProperties": False,
}

#: JSON Schema cho toàn bộ đầu ra của Reflector: một object chứa danh sách
#: luật. Gốc phải là object vì `response_format` kiểu JSON schema của OpenAI
#: đòi vậy. Không đổi dict này tại chỗ — khóa đệm (spec dòng 189) băm nó.
DECLARE_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"rules": {"type": "array", "items": DECLARE_RULE_SCHEMA}},
    "required": ["rules"],
    "additionalProperties": False,
}


def document_rule_schema(mapping: DutchMappingTable) -> dict[str, Any]:
    """Trả schema một luật cho đường tài liệu: chỉ 13 khái niệm Wabo.

    Giống `DECLARE_RULE_SCHEMA` nhưng `activation`/`target` là enum các
    `term` của bảng gắn (lần thử 5 chống liệt kê, 9.1, 2026-11-09) —
    llama-server chuyển schema thành GBNF và ép giải mã nên mô hình
    không thể sinh từ ngoài bảng ở hai vị trí này. Enum là `term`
    (khái niệm Wabo), KHÔNG phải `dutch_name` của hoạt động log: mô hình
    viết khái niệm, `resolve_activity` gắn khái niệm đó sang mã canonical.
    """
    schema = copy.deepcopy(DECLARE_RULE_SCHEMA)
    terms = [entry.term for entry in mapping.concept]
    schema["properties"]["activation"] = {"type": "string", "enum": terms}
    schema["properties"]["target"] = {"type": "string", "enum": terms}
    return schema


def document_output_schema(
    mapping: DutchMappingTable | None = None,
    *,
    max_rules: int | None = None,
) -> dict[str, Any]:
    """Trả schema đầu ra cho đường tài liệu: luật theo `document_rule_schema`.

    `mapping` không truyền thì dùng bảng gắn mặc định (tệp TOML cạnh
    `dutch_mapping.py`). Mỗi lần gọi dựng dict mới — khóa đệm băm nội
    dung nên dict mới với cùng nội dung cho cùng khóa. `max_rules`
    giới hạn số luật trong mảng `rules` bằng `maxItems` (chế độ một
    luật của lần thử 6 chống liệt kê, 9.1: `max_rules=1` — llama-server
    chuyển thành GBNF nên mô hình không thể sinh luật thứ hai; không
    truyền thì không giới hạn, như trước).
    """
    if max_rules is not None and max_rules < 1:
        raise ValueError(f"max_rules phải >= 1 khi được đặt, nhận {max_rules}")
    table = mapping if mapping is not None else default_dutch_mapping()
    rules_schema: dict[str, Any] = {
        "type": "array",
        "items": document_rule_schema(table),
    }
    if max_rules is not None:
        rules_schema["maxItems"] = max_rules
    return {
        "type": "object",
        "properties": {"rules": rules_schema},
        "required": ["rules"],
        "additionalProperties": False,
    }


def trace_output_schema(
    *, max_rules: int | None = None, template: str | None = None
) -> dict[str, Any]:
    """Trả schema đầu ra cho đường trace: luật không có trường `source`.

    Khác `DECLARE_OUTPUT_SCHEMA` ở một điểm: trường `source` bị gỡ khỏi
    `properties` và `required` của luật (sửa tràn context 05/12/2026).
    Ở đường trace `source` không được dùng khi tính evidence (evidence
    tính từ trajectory — xem Reflector) nhưng mỗi luật kèm một trích
    dẫn dài làm đầu ra phình: chuỗi 04/12/2026 dừng ở m1 vì prompt
    38.337 token chiếm 93,6% context 40.960, đầu ra bị cắt cụt giữa
    JSON. Đường tài liệu giữ nguyên `source` bắt buộc (lọc trích dẫn
    là cơ chế chống liệt kê của 9.1) — `document_output_schema` và hằng
    `DECLARE_OUTPUT_SCHEMA` không đổi từng byte; khóa đệm băm nội dung
    nên schema trace mới cho khóa đệm mới, đúng thiết kế.

    `max_rules` giới hạn số luật trong mảng `rules` bằng `maxItems` —
    llama-server chuyển thành GBNF nên mô hình không thể liệt kê quá
    trần (lỗi 11.2 P1 01/12/2026: trần mềm trong prompt bị bỏ qua ở một
    lô, liệt kê tới đầy context làm JSON bị cắt cụt, cả lô thất bại).
    `max_rules` là tham số của bên gọi — Reflector truyền
    `max_insights_per_batch` từ cấu hình (bất biến 4), không phải hằng
    chính sách hard-code; không truyền thì không giới hạn. Mỗi lần gọi
    dựng dict mới (bản sao sâu) — hằng `DECLARE_OUTPUT_SCHEMA` không bị
    đổi tại chỗ.

    `template` (S5b, 02/12/2026): ép trường `template` của mọi luật về
    đúng một mẫu tầng 1 (enum một phần tử) — lượt gọi riêng response
    của Reflector dùng schema này để mô hình không thể trả precedence
    ở tầng giải mã (lượt chạy 11.2: 6.820 insight toàn precedence,
    response = 0). Mẫu ngoài tầng 1 thì báo lỗi ngay tại đây (lỗi lập
    trình của bên gọi, lộ ngay thay vì gửi schema vô nghĩa cho server).
    """
    if max_rules is not None and max_rules < 1:
        raise ValueError(f"max_rules phải >= 1 khi được đặt, nhận {max_rules}")
    if template is not None and template not in TIER_1_TEMPLATES:
        raise ValueError(
            f"template phải thuộc tầng 1 {TIER_1_TEMPLATES} khi được đặt, nhận {template!r}"
        )
    schema = copy.deepcopy(DECLARE_OUTPUT_SCHEMA)
    rule_schema = schema["properties"]["rules"]["items"]
    del rule_schema["properties"]["source"]
    rule_schema["required"].remove("source")
    if max_rules is not None:
        schema["properties"]["rules"]["maxItems"] = max_rules
    if template is not None:
        rule_schema["properties"]["template"]["enum"] = [template]
    return schema


#: Một combo có căn cứ cho A2-full (port từ thí nghiệm loop-back v2, 9.1):
#: ((template, activation, target), câu nguồn) — cặp đã tách sẵn thành
#: ba trường, câu nguồn là đúng một câu của đoạn chứa cả hai khái niệm
#: (word-boundary, không phân biệt hoa/thường). Dạng tách sẵn để
#: `parse_reflector_output` dùng lại được trực tiếp: enum schema phát
#: object {template, activation, target, source}, không cần parse lại
#: chuỗi "pair" (quyết định H3 của đề xuất port A2-full).
GroundedCombo = tuple[tuple[str, str, str], str]


def grounded_combo_output_schema(
    combos: Sequence[GroundedCombo],
) -> dict[str, Any]:
    """Trả schema đầu ra A2-full: `rules.items` là enum các object có căn cứ.

    Mỗi combo cho phép thành một object {template, activation, target,
    source} trong enum — mô hình bắt buộc chọn đúng một combo trong danh
    sách, không tự đặt trích dẫn (port từ `dynamic_grammar_schema_combos`
    của thí nghiệm loop-back v2, 9.1). `maxItems = 1`: tối đa một luật
    mỗi lần gọi. Enum rỗng thì báo lỗi ngay tại đây — server từ chối
    schema enum rỗng (400) nên bên gọi phải dừng trước khi gọi (het_cap),
    không truyền enum rỗng vào đây.
    """
    if not combos:
        raise ValueError("grounded_combo_output_schema cần ít nhất một combo")
    return {
        "type": "object",
        "properties": {
            "rules": {
                "type": "array",
                "maxItems": 1,
                "items": {
                    "enum": [
                        {
                            "template": template,
                            "activation": activation,
                            "target": target,
                            "source": source,
                        }
                        for (template, activation, target), source in combos
                    ]
                },
            },
        },
        "required": ["rules"],
        "additionalProperties": False,
    }


class ReflectorOutputError(ValueError):
    """Đầu ra của Reflector không parse được JSON hoặc không khớp schema.

    Bên gọi (Reflector, 6.4) bắt lỗi này để đánh dấu cả lô thất bại, không
    dùng luật nửa vời.
    """


@dataclass(frozen=True)
class Condition:
    """Điều kiện trên thuộc tính phân loại (MP-Declare, spec dòng 144).

    Chỉ bằng/khác trên giá trị phân loại — không có thời gian. `render`
    ra dạng chuỗi mà `Insight`/`FactPayload` đang dùng (`condition:
    str | None`), để một luật có điều kiện ghép đúng `canonical_key`
    bằng `canonical_key_for`.
    """

    attribute: str
    operator: str
    value: str

    def render(self) -> str:
        """Dạng chuỗi của điều kiện, vd `case_type = A`."""
        return f"{self.attribute} {self.operator} {self.value}"


@dataclass(frozen=True)
class DeclareRule:
    """Một luật Declare mà Reflector đề xuất (đã đúng lược đồ).

    Đây là hình dạng đầu ra của mô hình — chưa phải `Insight`: mô hình
    không biết case làm bằng chứng hay phạm vi, hai thứ đó Reflector (6.4)
    gắn thêm khi xây Insight. `source` là trích dẫn nguyên văn trong đoạn
    mà luật lấy từ đó (một câu hoặc một phần câu) — bắt buộc ở đường tài
    liệu; đường trace không còn trường này trong schema (sửa tràn context
    05/12/2026) nên luật trace mang `source` rỗng.
    """

    template: str
    activation: str
    target: str
    source: str = ""
    condition: Condition | None = None

    @property
    def condition_string(self) -> str | None:
        """Điều kiện dạng chuỗi (`None` khi luật không có điều kiện)."""
        if self.condition is None:
            return None
        return self.condition.render()

    @property
    def canonical_key(self) -> str:
        """Khóa canonical của luật (cùng hàm `payload` dùng)."""
        return canonical_key_for(
            self.template, self.activation, self.target, self.condition_string
        )


def validate_reflector_output(obj: object, *, schema: dict[str, Any] | None = None) -> None:
    """Kiểm một object đã parse có khớp schema đầu ra của Reflector không.

    Sai thì `jsonschema.ValidationError` — bên gọi đổi thành
    `ReflectorOutputError` nếu muốn một loại lỗi duy nhất. `schema`
    không truyền thì dùng schema chung của đường trace; đường tài liệu
    truyền `document_output_schema()`.
    """
    jsonschema.validate(
        instance=obj, schema=schema if schema is not None else DECLARE_OUTPUT_SCHEMA
    )


def parse_reflector_output(
    text: str, *, schema: dict[str, Any] | None = None
) -> list[DeclareRule]:
    """Parse text phản hồi của mô hình thành danh sách luật Declare.

    Text phải là JSON khớp schema đầu ra (`DECLARE_OUTPUT_SCHEMA` mặc
    định; đường tài liệu truyền `document_output_schema()`); sai (không
    parse được JSON, sai lược đồ) thì `ReflectorOutputError` — không trả
    luật nửa vời.
    """
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReflectorOutputError(f"đầu ra Reflector không parse được JSON: {exc}") from exc
    try:
        validate_reflector_output(parsed, schema=schema)
    except jsonschema.ValidationError as exc:
        raise ReflectorOutputError(
            f"đầu ra Reflector không khớp JSON schema: {exc.message}"
        ) from exc
    rules: list[DeclareRule] = []
    for raw in parsed["rules"]:
        condition = None
        raw_condition = raw.get("condition")
        if raw_condition is not None:
            condition = Condition(
                attribute=str(raw_condition["attribute"]),
                operator=str(raw_condition["operator"]),
                value=str(raw_condition["value"]),
            )
        rules.append(
            DeclareRule(
                template=str(raw["template"]),
                activation=str(raw["activation"]),
                target=str(raw["target"]),
                # Đường trace không còn trường source trong schema (sửa
                # tràn context 05/12/2026) — thiếu thì rỗng; đường tài
                # liệu schema vẫn bắt buộc nên thiếu đã bị chặn ở trên.
                source=str(raw.get("source", "")),
                condition=condition,
            )
        )
    return rules
