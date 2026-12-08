"""Governor: hàm thuần đánh giá candidate theo bảng luật.

Duyệt luật từ trên xuống, luật đầu tiên khớp thì thắng. Không luật nào khớp
thì cần người duyệt. Trả Decision kèm bản sao candidate đã ghi `rule_id` và
`metrics_at_decision`, để chạy lại ra đúng quyết định cũ.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from praxon_core.declare.index import Trace
from praxon_core.declare.miner import Rule
from praxon_core.learning.beta import Prior, posterior_prob_ge, prior_prob_ge
from praxon_core.learning.calibration import FLAT_PRIOR_CONFIDENCE, count_rule_evidence
from praxon_core.learning.candidate import (
    Candidate,
    Decision,
    DecisionVerdict,
    GovernorResult,
)
from praxon_core.learning.measures import MeasureName, Measures, measures_to_dict
from praxon_core.learning.rules import (
    AllCondition,
    AnyCondition,
    Comparison,
    ComparisonOp,
    Condition,
    NotCondition,
    RuleTable,
)

if TYPE_CHECKING:
    from praxon_core.learning.generator import Trajectory

_MeasureValue = bool | float | int | str | None
_ConditionValue = bool | float | int | str | list[bool | float | int | str]


def _measure_value(measures: Measures, name: MeasureName) -> _MeasureValue:
    """Đọc một đại lượng theo tên (tên khớp đúng tên trường của Measures)."""
    return cast(_MeasureValue, getattr(measures, name.value))


def _compare_numbers(actual: float | int, op: ComparisonOp, expected: float | int) -> bool:
    """So sánh thứ tự khi cả hai vế đều là số."""
    if op is ComparisonOp.LT:
        return actual < expected
    if op is ComparisonOp.LE:
        return actual <= expected
    if op is ComparisonOp.GT:
        return actual > expected
    return actual >= expected


def _compare_strings(actual: str, op: ComparisonOp, expected: str) -> bool:
    """So sánh thứ tự khi cả hai vế đều là str."""
    if op is ComparisonOp.LT:
        return actual < expected
    if op is ComparisonOp.LE:
        return actual <= expected
    if op is ComparisonOp.GT:
        return actual > expected
    return actual >= expected


def _compare(actual: _MeasureValue, op: ComparisonOp, expected: _ConditionValue) -> bool:
    """So sánh một đại lượng với giá trị trong điều kiện."""
    if op is ComparisonOp.EQ:
        return actual == expected
    if op is ComparisonOp.NE:
        return actual != expected
    if op is ComparisonOp.IN:
        return isinstance(expected, list) and actual in expected
    if op is ComparisonOp.NOT_IN:
        return isinstance(expected, list) and actual not in expected
    if (
        actual is None
        or expected is None
        or isinstance(actual, bool)
        or isinstance(expected, (bool, list))
    ):
        raise ValueError(f"phép {op.value} không dùng cho giá trị {actual!r}")
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return _compare_numbers(actual, op, expected)
    if isinstance(actual, str) and isinstance(expected, str):
        return _compare_strings(actual, op, expected)
    raise ValueError(f"không so sánh được {actual!r} với {expected!r}")


def evaluate_condition(condition: Condition, measures: Measures) -> bool:
    """Đánh giá một điều kiện trên số đo; cây dữ liệu, không dùng eval."""
    if isinstance(condition, Comparison):
        value = _measure_value(measures, condition.measure)
        return _compare(value, condition.op, condition.value)
    if isinstance(condition, AllCondition):
        return all(evaluate_condition(child, measures) for child in condition.children)
    if isinstance(condition, AnyCondition):
        return any(evaluate_condition(child, measures) for child in condition.children)
    if isinstance(condition, NotCondition):
        return not evaluate_condition(condition.child, measures)
    raise ValueError(f"điều kiện lạ: {condition!r}")  # pragma: no cover


def decide(candidate: Candidate, table: RuleTable, measures: Measures) -> GovernorResult:
    """Đánh giá candidate theo bảng luật, luật đầu khớp thì thắng.

    Ghi `rule_id` và `metrics_at_decision` vào bản sao candidate rồi trả cùng
    Decision. Không luật nào khớp thì cần người duyệt (rule_id None).
    """
    metrics = measures_to_dict(measures)
    for rule in table.rules:
        if evaluate_condition(rule.condition, measures):
            decision = Decision(
                verdict=rule.verdict,
                target_status=rule.target_status,
                rule_id=rule.id,
                reason=f"Luật {rule.id} khớp: {rule.applies_to}",
            )
            updated = candidate.model_copy(
                update={"rule_id": rule.id, "metrics_at_decision": metrics}
            )
            return GovernorResult(decision=decision, candidate=updated)
    decision = Decision(
        verdict=DecisionVerdict.NEEDS_HUMAN,
        target_status=None,
        rule_id=None,
        reason="Không luật nào khớp",
    )
    updated = candidate.model_copy(update={"rule_id": None, "metrics_at_decision": metrics})
    return GovernorResult(decision=decision, candidate=updated)


@dataclass(frozen=True)
class TrialFact:
    """Một fact đang trial đem xét nâng cấp: danh tính + ràng buộc Declare.

    `scope` + `canonical_key` là khóa phân biệt fact (cùng khóa ở hai
    phạm vi là hai fact khác nhau). `activation`/`target` có thể None ở
    hàng fact thiếu dữ liệu — cổng nâng cấp không nâng fact như vậy.
    `condition` là điều kiện thuộc tính dạng chuỗi (`attr = value` /
    `attr != value`) hoặc None.
    """

    scope: str
    canonical_key: str
    template: str
    activation: str | None
    target: str | None
    condition: str | None = None


@dataclass(frozen=True)
class PromotionMeasure:
    """Số đo cổng nâng cấp của một khóa fact trial.

    `tail_*` là bằng chứng trên đuôi thời gian của phần học (validation
    theo thời gian); `successes`/`trials` là bằng chứng trên toàn phần
    học; `posterior_probability` là P(X ≥ confidence_threshold) của hậu
    nghiệm Beta trên bằng chứng toàn phần. `promoted` là verdict của
    cổng cho khóa này.
    """

    scope: str
    canonical_key: str
    tail_successes: int
    tail_trials: int
    tail_confidence: float
    successes: int
    trials: int
    posterior_probability: float
    promoted: bool
    validation_successes: int = 0
    validation_trials: int = 0
    validation_confidence: float = 0.0


@dataclass(frozen=True)
class PromotionResult:
    """Kết quả cổng nâng cấp: khóa được nâng + số đo từng khóa đã xét.

    `promoted_keys` là các khóa `(scope, canonical_key)` qua cổng, theo
    thứ tự khóa xuất hiện lần đầu trong đầu vào; `measures` có một mục
    cho mỗi khóa phân biệt đã xét (kể cả khóa không qua cổng) để bên gọi
    ghi event/test truy vết được vì sao từng khóa lên hay không lên.
    """

    promoted_keys: tuple[tuple[str, str], ...]
    measures: tuple[PromotionMeasure, ...]


_PROMOTABLE_TEMPLATES: frozenset[str] = frozenset({"response", "precedence"})
"""Mẫu Declare cổng nâng cấp xét: hai mẫu tầng 1.

Mẫu phủ định (`not_response`/`not_precedence`) không được nâng: tầng đo
(`eval.metrics`) chỉ kiểm vi phạm cho hai mẫu tầng 1, fact phủ định lên
`active` sẽ làm phép đo vỡ — chúng ở lại `trial` cho tới khi tầng đo
hỗ trợ mẫu phủ định.
"""


def _condition_matches(condition: str | None, attributes: dict[str, object]) -> bool:
    """Điều kiện thuộc tính có khớp thuộc tính case không.

    Không điều kiện thì luôn khớp. Điều kiện dạng `attr = value` /
    `attr != value` (dạng `Condition.render` sinh ra): thuộc tính vắng
    mặt hoặc điều kiện không parse được thì không khớp (thận trọng:
    không có bằng chứng thuộc tính thì không đếm case đó).
    """
    if condition is None:
        return True
    for operator in ("!=", "="):
        marker = f" {operator} "
        if marker in condition:
            attribute, _, value = condition.partition(marker)
            actual = attributes.get(attribute.strip())
            if actual is None:
                return False
            matched = str(actual) == value.strip()
            return matched if operator == "=" else not matched
    return False


def _promotion_evidence(fact: TrialFact, trajectories: Sequence[Trajectory]) -> tuple[int, int]:
    """(thành công, lần thử) của một fact trial trên các trajectory đã cho.

    Đếm bằng `count_rule_evidence` (đúng quy ước đếm của miner). Fact có
    điều kiện thuộc tính thì chỉ đếm case khớp điều kiện. Mẫu ngoài tầng
    1 hoặc thiếu hai hoạt động thì không có bằng chứng (0, 0).
    """
    if fact.template not in _PROMOTABLE_TEMPLATES:
        return 0, 0
    if fact.activation is None or fact.target is None:
        return 0, 0
    traces = [
        Trace(events=trajectory.activities)
        for trajectory in trajectories
        if _condition_matches(fact.condition, trajectory.attributes)
    ]
    rule = Rule(
        template=fact.template,
        first=fact.activation,
        second=fact.target,
        support=0.0,
        confidence=0.0,
    )
    evidence = count_rule_evidence(rule, traces)
    return evidence.successes, evidence.trials


def evaluate_promotions(
    trial_facts: Sequence[TrialFact],
    trajectories: Sequence[Trajectory],
    table: RuleTable,
    validation_trajectories: Sequence[Trajectory] = (),
) -> PromotionResult:
    """Cổng nâng cấp trial → active (gói 6S S1+S2, 02/12/2026; R2 08/12/2026).

    Hàm thuần: nhận fact trial + trajectory phần học theo thứ tự case,
    trả khóa được nâng kèm số đo từng khóa. Fact trùng `(scope,
    canonical_key)` thì giữ dòng cuối (như `measured_fact_set` của
    driver). Đuôi thời gian là `promote_tail_fraction` cuối của dãy
    trajectory. Một khóa được nâng khi đồng thời:

    - bằng chứng đuôi có ít nhất `promote_tail_min_trials` lần thử và
      tỉ lệ thành công ở đuôi ≥ `promote_tail_min_confidence`
      (validation theo thời gian — luật mạnh ở đầu phần học nhưng yếu
      ở đuôi thì không lên);
    - hậu nghiệm Beta trên bằng chứng toàn phần học đạt
      P(X ≥ confidence_threshold) ≥ `promote_probability`, với tiên
      nghiệm trung tính (độ tin 0,5, độ mạnh mặc định của chính sách —
      cùng cách `build_measures_for` của driver đếm `beta_prob`);
    - nếu `validation_trajectories` không rỗng: bằng chứng trên cửa sổ
      validation (phần dữ liệu rời khỏi phần học và phần đo — R2
      Đường A: phần hiệu chỉnh khi đo trên test) có ít nhất
      `promote_validation_min_trials` lần thử và tỉ lệ thành công ≥
      `promote_validation_min_confidence`. Validation rỗng thì điều
      kiện này bỏ qua — hành vi cổng cũ nguyên vẹn.
    """
    policy = table.policy
    distinct: dict[tuple[str, str], TrialFact] = {}
    for fact in trial_facts:
        distinct[(fact.scope, fact.canonical_key)] = fact
    tail_start = int(len(trajectories) * (1.0 - policy.promote_tail_fraction))
    tail = trajectories[tail_start:]
    measures: list[PromotionMeasure] = []
    promoted_keys: list[tuple[str, str]] = []
    for (scope, canonical_key), fact in distinct.items():
        tail_successes, tail_trials = _promotion_evidence(fact, tail)
        successes, trials = _promotion_evidence(fact, trajectories)
        tail_confidence = tail_successes / tail_trials if tail_trials else 0.0
        prior = Prior(
            canonical_key=canonical_key,
            confidence=FLAT_PRIOR_CONFIDENCE,
            strength=None,
        )
        if trials:
            posterior = posterior_prob_ge(
                prior,
                successes,
                trials,
                policy.confidence_threshold,
                strength_default=policy.prior_strength_default,
            )
        else:
            posterior = prior_prob_ge(
                prior,
                policy.confidence_threshold,
                strength_default=policy.prior_strength_default,
            )
        promoted = (
            tail_trials >= policy.promote_tail_min_trials
            and tail_confidence >= policy.promote_tail_min_confidence
            and posterior >= policy.promote_probability
        )
        if validation_trajectories:
            validation_successes, validation_trials = _promotion_evidence(
                fact, validation_trajectories
            )
            validation_confidence = (
                validation_successes / validation_trials if validation_trials else 0.0
            )
            promoted = (
                promoted
                and validation_trials >= policy.promote_validation_min_trials
                and validation_confidence >= policy.promote_validation_min_confidence
            )
        else:
            validation_successes, validation_trials, validation_confidence = 0, 0, 0.0
        measures.append(
            PromotionMeasure(
                scope=scope,
                canonical_key=canonical_key,
                tail_successes=tail_successes,
                tail_trials=tail_trials,
                tail_confidence=tail_confidence,
                successes=successes,
                trials=trials,
                posterior_probability=posterior,
                promoted=promoted,
                validation_successes=validation_successes,
                validation_trials=validation_trials,
                validation_confidence=validation_confidence,
            )
        )
        if promoted:
            promoted_keys.append((scope, canonical_key))
    return PromotionResult(
        promoted_keys=tuple(promoted_keys),
        measures=tuple(measures),
    )
