"""Chốt chặn S6a của gói 6S: nâng cấp trial → active làm chỉ số đổi được.

Năm test (a)-(e) của nhiệm vụ mảnh A (02/12/2026):
(a) vòng học có nâng cấp làm `compute_metrics` khác đường cơ sở
    chỉ-fact-đầu-vào (fact trial vô hình, fact active thì không);
(b) luật mạnh ở đầu phần học nhưng yếu ở đuôi thì không được nâng;
(c) hai chunk đề xuất cùng insight → một candidate, duplicates_dropped=1;
(d) hai vòng: vòng 2 nhận facts chứa fact đã nâng ở vòng 1;
(e) resume giữa vòng 2 từ checkpoint round_index=1 chạy tiếp đúng,
    không quyết lại candidate vòng 1.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import pytest

from praxon_core.adapters.local_store import LocalCheckpointStore
from praxon_core.declare.index import Trace
from praxon_core.eval.metrics import Fact, FactScope, compute_metrics
from praxon_core.learning.candidate import FactStatus
from praxon_core.learning.checkpoint import (
    Checkpoint,
    CheckpointStore,
    checkpoint_prefix,
    read_latest_checkpoint,
)
from praxon_core.learning.coordinator import (
    BudgetExceededError,
    LearningRound,
    ReflectorResult,
    RoundOutcome,
    run_learning_round,
    run_learning_rounds,
)
from praxon_core.learning.curator import FactRead, Insight, InsightSource
from praxon_core.learning.generator import EpisodeRow, Trajectory
from praxon_core.learning.measures import Measures
from praxon_core.learning.rules import default_rule_table

VALID_START = datetime(2030, 1, 1, tzinfo=UTC)
RETIRED_AT = datetime(2030, 2, 1, tzinfo=UTC)
EPISODE_ID = "22222222-2222-2222-2222-222222222222"
CONFIG_HASH = "c" * 64
DATA_HASH = "d" * 64
BASE_TIME = datetime(2026, 11, 6, tzinfo=UTC)


def _episodes(cases: Sequence[tuple[str, ...]]) -> tuple[EpisodeRow, ...]:
    rows: list[EpisodeRow] = []
    minute = 0
    for index, activities in enumerate(cases):
        for activity in activities:
            occurred = BASE_TIME + timedelta(minutes=minute)
            minute += 1
            rows.append(
                EpisodeRow(
                    id=UUID(EPISODE_ID),
                    tenant_id="acme",
                    case_id=f"c{index}",
                    payload={"activity": activity, "case_attributes": {}},
                    occurred_at=occurred,
                    ingested_at=BASE_TIME,
                )
            )
    return tuple(rows)


def _round(
    cases: Sequence[tuple[str, ...]],
    *,
    facts: tuple[FactRead, ...] = (),
    checkpoint_every_n_cases: int = 0,
    checkpoint_store: CheckpointStore | None = None,
    resume_from: Checkpoint | None = None,
    token_budget_total: int = 0,
    token_budget_reserve_per_call: int = 2048,
    reflector_batch_size: int = 10,
    validation_trajectories: tuple[Trajectory, ...] = (),
) -> LearningRound:
    return LearningRound(
        tenant_id="acme",
        episode_rows=_episodes(cases),
        facts=facts,
        rule_table=default_rule_table(),
        seed=42,
        model_id="Qwen/Qwen3-8B-GGUF",
        model_revision="7c41481f57cb95916b40956ab2f0b139b296d974",
        code_commit="d8f9e2a0000000000000000000000000000000000",
        config_hash=CONFIG_HASH,
        data_hash=DATA_HASH,
        valid_start=VALID_START,
        retired_at=RETIRED_AT,
        wall_time=1.5,
        checkpoint_every_n_cases=checkpoint_every_n_cases,
        checkpoint_store=checkpoint_store,
        resume_from=resume_from,
        token_budget_total=token_budget_total,
        token_budget_reserve_per_call=token_budget_reserve_per_call,
        reflector_batch_size=reflector_batch_size,
        validation_trajectories=validation_trajectories,
    )


def _measures(**overrides: object) -> Measures:
    data: dict[str, Any] = {
        "has_direct_conflict": False,
        "schema_valid": True,
        "from_trace": True,
        "wilson_lower": 0.99,
        "beta_prob": 0.5,
        "is_scope_promotion": False,
        "from_global": False,
        "has_condition": False,
        "matching_cases": 0,
        "fact_status": None,
        "is_new": True,
        "human_early_activate": False,
        "has_rubric_clause": False,
    }
    data.update(overrides)
    return Measures(**data)


def _response_insight() -> Insight:
    return Insight(
        template="response",
        activation="A",
        target="B",
        condition=None,
        evidence_episode_ids=[EPISODE_ID],
        source=InsightSource.TRACE,
        scope="tenant",
    )


def _candidate_ids() -> Callable[[], str]:
    counter = itertools.count()
    return lambda: f"candidate-{next(counter)}"


def _strong_cases(count: int = 50) -> list[tuple[str, ...]]:
    return [("A", "B")] * count


def _eval_facts(outcome: RoundOutcome) -> list[Fact]:
    return [
        Fact(
            canonical_key=row.canonical_key,
            template=row.template,
            activation=row.activation or "",
            target=row.target or "",
            status=FactStatus(row.status),
            scope=FactScope(row.scope),
            tenant_id=row.tenant_id,
        )
        for row in outcome.fact_rows
    ]


def test_a_nang_cap_lam_chi_so_doi_khac_duong_co_so():
    calls: list[int] = []

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        calls.append(len(trajectories))
        return ReflectorResult(insights=(_response_insight(),))

    outcome = run_learning_rounds(
        _round(_strong_cases()),
        rounds=1,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert outcome.promoted_keys == (("tenant", "response(A, B)"),)
    assert [row.status for row in outcome.fact_rows] == ["active"]
    assert any(event.action == "promote_trial_facts" for event in outcome.events)

    reference = {"response(A, B)"}
    traces = [Trace(events=("A", "B"))] * 10
    baseline = compute_metrics([], reference, traces, "acme")
    learned = compute_metrics(_eval_facts(outcome), reference, traces, "acme")
    assert baseline.recall == 0.0
    assert learned.recall == 1.0
    assert learned.precision == 1.0
    assert learned != baseline

    # Đường cũ một vòng không nâng cấp: fact trial vẫn vô hình với chỉ số.
    old = run_learning_round(
        _round(_strong_cases()),
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert old.promoted_keys == ()
    assert [row.status for row in old.fact_rows] == ["trial"]
    assert compute_metrics(_eval_facts(old), reference, traces, "acme") == baseline


def test_h_validation_yeu_chan_nang_cap_trong_chuoi():
    # R2 Đường A: cùng dữ liệu học mạnh, cửa sổ validation yếu (luật
    # response(A,B) chỉ đúng 4/10) thì chuỗi không nâng fact nào;
    # validation mạnh thì nâng như test (a).
    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=(_response_insight(),))

    def _validation(good: int, bad: int) -> tuple[Trajectory, ...]:
        rows = [
            Trajectory(
                case_id=f"v{i}",
                tenant_id="acme",
                activities=("A", "B"),
                attributes={},
                episode_ids=(),
            )
            for i in range(good)
        ]
        rows += [
            Trajectory(
                case_id=f"v{good + i}",
                tenant_id="acme",
                activities=("A", "C"),
                attributes={},
                episode_ids=(),
            )
            for i in range(bad)
        ]
        return tuple(rows)

    weak = run_learning_rounds(
        _round(_strong_cases(), validation_trajectories=_validation(4, 6)),
        rounds=1,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert weak.promoted_keys == ()
    assert all(row.status == "trial" for row in weak.fact_rows)

    strong = run_learning_rounds(
        _round(_strong_cases(), validation_trajectories=_validation(10, 0)),
        rounds=1,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert strong.promoted_keys == (("tenant", "response(A, B)"),)


def test_f_fact_dau_vao_trial_duoc_nang_qua_cong():
    # Luật tài liệu vào vòng ở trạng thái trial (điều kiện Tài liệu):
    # cổng nâng cấp phải xét cả fact đầu vào, không chỉ fact học được —
    # không thì luật tài liệu vô hình với phép đo chỉ tính fact active.
    document_fact = FactRead(
        id="global:response(A, B)",
        scope="global",
        canonical_key="response(A, B)",
        template="response",
        activation="A",
        target="B",
        status=FactStatus.TRIAL,
    )

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=())

    outcome = run_learning_rounds(
        _round(_strong_cases(), facts=(document_fact,)),
        rounds=1,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert outcome.promoted_keys == (("global", "response(A, B)"),)
    assert len(outcome.fact_rows) == 1
    row = outcome.fact_rows[0]
    assert row.status == "active"
    assert row.tenant_id == "global"
    assert row.candidate_id is None
    reference = {"response(A, B)"}
    traces = [Trace(events=("A", "B"))] * 10
    assert compute_metrics(_eval_facts(outcome), reference, traces, "acme").recall == 1.0


def test_b_manh_o_dau_yeu_o_duoi_khong_duoc_nang():
    cases = [("A", "B")] * 45 + [("A", "C")] * 5

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=(_response_insight(),))

    outcome = run_learning_rounds(
        _round(cases),
        rounds=1,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    # Đuôi 20% (10 case cuối): 5 đúng / 10 lần thử < 0,9 nên cổng chặn,
    # dù hậu nghiệm toàn phần (45/50) vẫn cao.
    assert outcome.promoted_keys == ()
    assert [row.status for row in outcome.fact_rows] == ["trial"]


def test_c_hai_chunk_cung_insight_chi_mot_candidate():
    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=(_response_insight(),))

    outcome = run_learning_round(
        _round(_strong_cases(), checkpoint_every_n_cases=25, checkpoint_store=_store()),
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert outcome.duplicates_dropped == 1
    assert len(outcome.decisions) == 1
    # insights giữ mọi đề xuất của Reflector (2 lô, mỗi lô 1 insight); chỉ
    # candidate bị khử trùng.
    assert len(outcome.insights) == 2
    assert len(outcome.fact_rows) == 1


def _store() -> CheckpointStore:
    class MemoryStore:
        def __init__(self) -> None:
            self.objects: dict[str, bytes] = {}

        def put(self, key: str, data: bytes) -> None:
            self.objects[key] = data

        def get(self, key: str) -> bytes | None:
            return self.objects.get(key)

        def list_keys(self, prefix: str) -> list[str]:
            return sorted(k for k in self.objects if k.startswith(prefix))

    store: CheckpointStore = MemoryStore()
    return store


def test_c_insight_trung_fact_dau_vao_van_qua_curator():
    input_fact = FactRead(
        id="acme:response(A, B)",
        scope="tenant",
        canonical_key="response(A, B)",
        template="response",
        activation="A",
        target="B",
        condition=None,
        status=FactStatus.ACTIVE,
    )

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=(_response_insight(),))

    outcome = run_learning_round(
        _round(_strong_cases(), facts=(input_fact,)),
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(
            fact_status=FactStatus.ACTIVE, is_new=False
        ),
        candidate_id_for=_candidate_ids(),
    )
    # Trùng fact đầu vào không phải trùng insight: vẫn sinh candidate
    # CONFIRM, không tính vào duplicates_dropped.
    assert outcome.duplicates_dropped == 0
    assert len(outcome.decisions) == 1


def test_d_vong_2_nhan_facts_chua_fact_da_nang():
    seen_facts: list[tuple[FactRead, ...]] = []

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        seen_facts.append(tuple(facts))
        return ReflectorResult(insights=(_response_insight(),))

    outcome = run_learning_rounds(
        _round(_strong_cases()),
        rounds=2,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert len(seen_facts) == 2
    assert seen_facts[0] == ()
    round2_facts = {(f.scope, f.canonical_key): f.status for f in seen_facts[1]}
    assert round2_facts == {("tenant", "response(A, B)"): FactStatus.ACTIVE}
    assert outcome.promoted_keys == (("tenant", "response(A, B)"),)
    # Vòng 2 đề xuất lại luật cũ → CONFIRM qua Curator (không bị khử
    # trùng vì tập đã thấy đặt lại đầu vòng).
    assert outcome.duplicates_dropped == 0
    assert len(outcome.decisions) == 2


def test_e_resume_giua_vong_2_khong_quyet_lai_vong_1(tmp_path):
    store = LocalCheckpointStore(tmp_path / "ckp")
    prefix = checkpoint_prefix(
        tenant_id="acme", seed=42, config_hash=CONFIG_HASH, data_hash=DATA_HASH
    )
    shared_ids = _candidate_ids()
    calls = {"n": 0}

    def flaky_reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        calls["n"] += 1
        if calls["n"] == 4:  # vòng 2, chunk 2
            raise RuntimeError("đứt giữa vòng 2")
        return ReflectorResult(insights=(_response_insight(),))

    with pytest.raises(RuntimeError, match="đứt giữa vòng 2"):
        run_learning_rounds(
            _round(
                _strong_cases(),
                checkpoint_every_n_cases=25,
                checkpoint_store=store,
            ),
            rounds=2,
            reflect=flaky_reflect,
            measures_for=lambda candidate, delta: _measures(),
            candidate_id_for=shared_ids,
        )
    latest = read_latest_checkpoint(store, prefix)
    assert latest is not None
    assert latest.round_index == 1
    assert latest.cases_done == tuple(f"c{i}" for i in range(25))
    assert latest.promoted_keys == (("tenant", "response(A, B)"),)

    resume_calls = {"n": 0}

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        resume_calls["n"] += 1
        return ReflectorResult(insights=(_response_insight(),))

    resumed = run_learning_rounds(
        _round(
            _strong_cases(),
            checkpoint_every_n_cases=25,
            checkpoint_store=store,
            resume_from=latest,
        ),
        rounds=2,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=shared_ids,
    )
    # Chỉ chunk còn lại của vòng 2 chạy lại; candidate vòng 1 không
    # quyết lại (id không trùng, tổng số quyết định khớp lượt liền mạch).
    assert resume_calls["n"] == 1
    reference = run_learning_rounds(
        _round(_strong_cases(), checkpoint_every_n_cases=25, checkpoint_store=_store()),
        rounds=2,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
    )
    assert resumed.candidate_ids == reference.candidate_ids
    assert len(resumed.decisions) == len(reference.decisions)
    assert resumed.promoted_keys == reference.promoted_keys
    assert [row.status for row in resumed.fact_rows] == [
        row.status for row in reference.fact_rows
    ]
    assert resumed.duplicates_dropped == reference.duplicates_dropped


def test_resume_checkpoint_vong_sau_bi_mot_vong_tu_choi(tmp_path):
    store = LocalCheckpointStore(tmp_path / "ckp")
    prefix = checkpoint_prefix(
        tenant_id="acme", seed=42, config_hash=CONFIG_HASH, data_hash=DATA_HASH
    )
    calls = {"n": 0}

    def flaky_reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        calls["n"] += 1
        if calls["n"] == 4:  # vòng 2, chunk 2: checkpoint vòng 2 đã có
            raise RuntimeError("đứt")
        return ReflectorResult(insights=(_response_insight(),))

    with pytest.raises(RuntimeError, match="đứt"):
        run_learning_rounds(
            _round(
                _strong_cases(),
                checkpoint_every_n_cases=25,
                checkpoint_store=store,
            ),
            rounds=2,
            reflect=flaky_reflect,
            measures_for=lambda candidate, delta: _measures(),
            candidate_id_for=_candidate_ids(),
        )
    latest = read_latest_checkpoint(store, prefix)
    assert latest is not None and latest.round_index == 1
    with pytest.raises(ValueError, match="round_index"):
        run_learning_round(
            _round(_strong_cases(), resume_from=latest),
            reflect=flaky_reflect,
            measures_for=lambda candidate, delta: _measures(),
            candidate_id_for=_candidate_ids(),
        )


def test_tran_token_ap_cho_toan_chuoi(tmp_path):
    store = LocalCheckpointStore(tmp_path / "ckp")
    prefix = checkpoint_prefix(
        tenant_id="acme", seed=42, config_hash=CONFIG_HASH, data_hash=DATA_HASH
    )

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=(_response_insight(),), tokens_in=100)

    with pytest.raises(BudgetExceededError) as caught:
        run_learning_rounds(
            _round(
                _strong_cases(),
                checkpoint_every_n_cases=25,
                checkpoint_store=store,
                token_budget_total=350,
                token_budget_reserve_per_call=100,
                reflector_batch_size=25,
            ),
            rounds=2,
            reflect=reflect,
            measures_for=lambda candidate, delta: _measures(),
            candidate_id_for=_candidate_ids(),
        )
    # Vòng 1 dùng 200 token và đã nâng cấp; vòng 2 chạm trần ngay chunk
    # đầu — partial outcome giữ kết quả nâng cấp của vòng 1.
    assert caught.value.outcome.promoted_keys == (("tenant", "response(A, B)"),)
    assert caught.value.outcome.run_row.status == "budget_exceeded"
    latest = read_latest_checkpoint(store, prefix)
    assert latest is not None
    assert latest.round_index == 1
    assert latest.cases_done == ()


def test_rounds_khong_hop_le_bi_tu_choi():
    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        return ReflectorResult(insights=())

    with pytest.raises(ValueError, match="rounds"):
        run_learning_rounds(
            _round(_strong_cases()),
            rounds=0,
            reflect=reflect,
            measures_for=lambda candidate, delta: _measures(),
            candidate_id_for=_candidate_ids(),
        )


def test_g_reflect_later_rounds_dung_tu_vong_2():
    """reflect_later_rounds thay reflect từ vòng 2; vòng 1 vẫn reflect gốc."""
    calls: list[str] = []

    def reflect(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        calls.append("reflect")
        return ReflectorResult(insights=(_response_insight(),))

    def reflect_later(
        trajectories: Sequence[Trajectory], facts: Sequence[FactRead]
    ) -> ReflectorResult:
        calls.append("later")
        return ReflectorResult(insights=(_response_insight(),))

    run_learning_rounds(
        _round(_strong_cases()),
        rounds=3,
        reflect=reflect,
        measures_for=lambda candidate, delta: _measures(),
        candidate_id_for=_candidate_ids(),
        reflect_later_rounds=reflect_later,
    )
    assert calls == ["reflect", "later", "later"]
