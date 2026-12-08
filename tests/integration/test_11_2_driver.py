"""Test tích hợp driver bảy điều kiện (plan con 11, task 11.2).

Khẳng định cổng ra DB của task: đường ghi DB qua Postgres thật với model
giả (insert run + event + fact, một giao dịch mỗi vai); bản đồ ghi đúng
sau insert_run; vòng chạm trần ghi `budget_exceeded` + chẩn đoán, không
cho qua lặng lẽ; script báo cáo pass/fail đúng trên dữ liệu giả.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from tools.kaggle.driver_11_2 import (
    SYNTHETIC_ORIGIN,
    SYNTHETIC_SOURCE,
    TenantRoundData,
    _episode_rows_for_synthetic,
    append_manifest_entry,
    compute_ceiling,
    load_manifest,
    make_role_connect,
    max_reflector_calls,
    run_model_round,
    write_round_to_db,
)
from tools.kaggle.report_11_2 import (
    cross_check_runs,
    format_report,
    recompute_metrics,
)

from praxon_core.adapters.language_model import CompletionResult, LanguageModel
from praxon_core.adapters.local_store import LocalCheckpointStore
from praxon_core.declare.miner import discover
from praxon_core.eval.experiments import TenantData
from praxon_core.eval.ground_truth import (
    GROUND_TRUTH_CONFIDENCE,
    GROUND_TRUTH_SUPPORT,
    ground_truth_from_generator,
)
from praxon_core.eval.report import SYNTHETIC_SEED, split_generated_traces
from praxon_core.learning.applier import apply_candidate
from praxon_core.learning.coordinator import (
    RoundOutcome,
    compute_config_hash,
    merge_data_hash,
)
from praxon_core.learning.curator import Insight, InsightSource, curate, to_candidate
from praxon_core.learning.governor import decide
from praxon_core.learning.measures import Measures
from praxon_core.learning.reflector import Reflector
from praxon_core.learning.rules import default_rule_table
from praxon_core.repositories.runs import RunRow
from praxon_core.settings import Settings
from praxon_core.synthetic.generator import (
    BASE_ORDER,
    GeneratorParams,
    generate,
)
from praxon_core.synthetic.generator import (
    compute_data_hash as compute_generator_data_hash,
)

from .conftest import ADMIN_DSN, PROMOTER_PASSWORD, TENANT_PASSWORD, as_role, one

SEED = SYNTHETIC_SEED
CODE_COMMIT = "c" * 40
RULES = (
    ("response", "step_01", "step_02"),
    ("response", "step_02", "step_03"),
    ("response", "step_03", "step_04"),
    ("response", "step_04", "step_05"),
    ("response", "step_05", "step_06"),
    ("response", "step_06", "step_07"),
    ("response", "step_07", "step_08"),
    ("precedence", "step_01", "step_02"),
)
"""Luật kề nhau theo thứ tự gốc — đều thuộc đáp án của tenant acme."""


class _FakeModel:
    """Model giả: mỗi lần gọi trả một luật kề nhau (xoay vòng), kèm usage cố định."""

    def __init__(self, *, prompt_tokens: int = 2, completion_tokens: int = 4) -> None:
        self._index = 0
        self._prompt_tokens = prompt_tokens
        self._completion_tokens = completion_tokens

    def complete(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> CompletionResult:
        template, activation, target = RULES[self._index % len(RULES)]
        self._index += 1
        return CompletionResult(
            text=json.dumps(
                {
                    "rules": [
                        {
                            "template": template,
                            "activation": activation,
                            "target": target,
                        }
                    ]
                }
            ),
            prompt_tokens=self._prompt_tokens,
            completion_tokens=self._completion_tokens,
        )


class _SameRuleModel:
    """Model giả luôn trả cùng một luật đã qua ngưỡng duyệt (step_01->step_02).

    Mọi lô đều sinh insight cùng canonical_key: trước gói 6S S3 vòng học
    tạo nhiều fact_rows trùng khóa; từ S3 coordinator khử trùng chéo
    chunk nên chỉ còn một candidate (đường đóng trùng khóa khi ghi DB
    được kiểm riêng bằng outcome dựng trực tiếp).
    """

    def complete(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> CompletionResult:
        return CompletionResult(
            text=json.dumps(
                {
                    "rules": [
                        {
                            "template": "response",
                            "activation": "step_01",
                            "target": "step_02",
                        }
                    ]
                }
            ),
            prompt_tokens=2,
            completion_tokens=4,
        )


class _CountingModel:
    """Model giả đếm số lần gọi (kiểm chứng chạy tiếp không gọi lại mô hình)."""

    def __init__(self) -> None:
        self.calls = 0
        self._inner = _SameRuleModel()

    def complete(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> CompletionResult:
        self.calls += 1
        return self._inner.complete(
            prompt,
            json_schema=json_schema,
            temperature=temperature,
            seed=seed,
            max_tokens=max_tokens,
        )


def _acme_round_data(*, n_cases: int = 60) -> TenantRoundData:
    """TenantRoundData cho `acme` (vai DB đã provision): thứ tự gốc, seed 42."""
    params = GeneratorParams(seed=SEED, n_cases=n_cases, order=BASE_ORDER)
    log = generate(tenant_id="acme", params=params)
    train, measure = split_generated_traces(log.traces)
    tenant_data = TenantData(
        tenant_id="acme",
        train_traces=train,
        measure_traces=measure,
        ground_truth=ground_truth_from_generator(log),
        own_rules=discover(
            train,
            support=GROUND_TRUTH_SUPPORT,
            confidence=GROUND_TRUTH_CONFIDENCE,
        ),
    )
    return TenantRoundData(
        tenant_id="acme",
        source=SYNTHETIC_SOURCE,
        tenant_data=tenant_data,
        episode_rows=tuple(_episode_rows_for_synthetic("acme", train)),
        valid_start=SYNTHETIC_ORIGIN,
        data_hash=merge_data_hash(
            generator_hash=compute_generator_data_hash(tenant_id="acme", params=params)
        ),
        origin_date=SYNTHETIC_ORIGIN,
    )


def _settings(
    *,
    checkpoint_every_n_cases: int = 100,
    token_budget_reserve_per_call: int = 2048,
) -> Settings:
    return Settings.model_validate(
        {
            "database_url": ADMIN_DSN,
            "checkpoint_every_n_cases": checkpoint_every_n_cases,
            "token_budget_reserve_per_call": token_budget_reserve_per_call,
        }
    )


def _run_round(
    *,
    tenant: TenantRoundData,
    settings: Settings,
    ceiling: int,
    tmp_path: Path,
    model: LanguageModel | None = None,
    carried_wall_time: float = 0.0,
) -> dict[str, Any]:
    store = LocalCheckpointStore(tmp_path / "ckp")
    reflector = Reflector(
        model if model is not None else _FakeModel(),
        batch_size=settings.reflector_batch_size,
        seed=SEED,
    )
    connect = make_role_connect(
        base_dsn=ADMIN_DSN,
        tenant_password=TENANT_PASSWORD,
        promoter_password=PROMOTER_PASSWORD,
    )
    return run_model_round(
        tenant=tenant,
        condition="Gộp chung",
        facts=(),
        settings=settings,
        reflector=reflector,
        seed=SEED,
        code_commit=CODE_COMMIT,
        config_hash=compute_config_hash(settings),
        ceiling=ceiling,
        store=store,
        connect=connect,
        n_draws=50,
        carried_wall_time=carried_wall_time,
    )


def _read_run(run_id: str) -> tuple[Any, ...]:
    with as_role("acme__reader") as conn:
        return one(
            conn,
            "SELECT tenant_id, seed, model_id, model_revision, code_commit, "
            "config_hash, data_hash, tokens_in, tokens_out, wall_time, status "
            "FROM run WHERE id = %s",
            (run_id,),
        )


def test_vong_hoc_ghi_run_event_fact_qua_dung_vai(tmp_path: Path, pg: None) -> None:
    tenant = _acme_round_data()
    settings = _settings()
    ceiling = compute_ceiling(
        n_trajectories=len(tenant.tenant_data.train_traces),
        batch_size=settings.reflector_batch_size,
        max_cost_per_call=2048,
    )
    entry = _run_round(tenant=tenant, settings=settings, ceiling=ceiling, tmp_path=tmp_path)
    assert entry["status"] == "succeeded"
    run_id = entry["run_id"]
    assert isinstance(run_id, str) and run_id
    row = _read_run(run_id)
    assert row[0] == "acme"
    assert row[1] == SEED
    assert row[-1] == "succeeded"
    assert entry["tokens_in"] + entry["tokens_out"] > 0
    assert entry["tokens_in"] + entry["tokens_out"] <= ceiling
    candidate_map = entry["candidate_map"]
    assert candidate_map, "vòng thành công phải có ít nhất một candidate"
    with as_role("acme__reader") as conn:
        events = conn.execute(
            "SELECT actor, action FROM event WHERE run_id = %s", (run_id,)
        ).fetchall()
    actors = {actor for actor, _ in events}
    assert {"generator", "reflector", "curator", "governor"} <= actors
    with as_role("acme__reader") as conn:
        facts = conn.execute(
            "SELECT canonical_key, candidate_id FROM fact "
            "WHERE tenant_id = 'acme' AND status = 'trial'"
        ).fetchall()
    # Chỉ tính fact của vòng này (candidate_id nằm trong candidate_map);
    # fact seed của conftest ('seed-fact-acme') không thuộc vòng này.
    # Governor chỉ duyệt luật qua ngưỡng wilson >= 0,7: step_01->step_02
    # (0,858) và step_03->step_04 (0,741) được duyệt; step_02->step_03
    # (0,186) và step_04->step_05 (0,168) bị từ chối nên không có fact.
    # psycopg trả candidate_id dạng UUID, candidate_map giữ dạng chuỗi.
    round_facts = [
        (key, candidate_id)
        for key, candidate_id in facts
        if candidate_id is not None and str(candidate_id) in set(candidate_map.values())
    ]
    written = {key for key, _ in round_facts}
    assert written == {"response(step_01, step_02)", "response(step_03, step_04)"}
    db_candidate_ids = {str(candidate_id) for _, candidate_id in round_facts}
    assert db_candidate_ids == set(candidate_map.values())
    manifest = tmp_path / "11.2-manifest.json"
    append_manifest_entry(manifest, entry)
    loaded = load_manifest(manifest)
    assert len(loaded["entries"]) == 1
    assert loaded["entries"][0]["run_id"] == run_id
    assert loaded["entries"][0]["status"] == "succeeded"
    assert not cross_check_runs(entries=loaded["entries"], database_url=ADMIN_DSN)
    round_data = {f"{SYNTHETIC_SOURCE}:acme": tenant}
    assert not recompute_metrics(entries=loaded["entries"], round_data=round_data)
    report = format_report(loaded["entries"])
    assert "acme — Gộp chung" in report
    assert "Đã dùng / trần token mỗi vòng" in report


def test_vong_cham_tran_ghi_budget_exceeded_khong_cho_qua(tmp_path: Path, pg: None) -> None:
    tenant = _acme_round_data()
    settings = _settings(checkpoint_every_n_cases=2, token_budget_reserve_per_call=10)
    entry = _run_round(tenant=tenant, settings=settings, ceiling=20, tmp_path=tmp_path)
    assert entry["status"] == "budget_exceeded"
    run_id = entry["run_id"]
    assert isinstance(run_id, str) and run_id
    assert _read_run(run_id)[-1] == "budget_exceeded"
    assert "trần" in entry["note"]
    assert entry["token_budget_total"] == 20
    manifest = tmp_path / "11.2-manifest.json"
    append_manifest_entry(manifest, entry)
    loaded = load_manifest(manifest)
    assert not cross_check_runs(entries=loaded["entries"], database_url=ADMIN_DSN)


def test_bao_cao_that_bai_khi_ban_do_bi_gia_mao(tmp_path: Path, pg: None) -> None:
    tenant = _acme_round_data()
    settings = _settings()
    ceiling = compute_ceiling(
        n_trajectories=len(tenant.tenant_data.train_traces),
        batch_size=settings.reflector_batch_size,
        max_cost_per_call=2048,
    )
    entry = _run_round(tenant=tenant, settings=settings, ceiling=ceiling, tmp_path=tmp_path)
    manifest = tmp_path / "11.2-manifest.json"
    append_manifest_entry(manifest, entry)
    loaded = load_manifest(manifest)
    tampered = json.loads(json.dumps(loaded["entries"]))
    tampered[0]["tokens_in"] = tampered[0]["tokens_in"] + 1
    assert cross_check_runs(entries=tampered, database_url=ADMIN_DSN)
    tampered_metrics = json.loads(json.dumps(loaded["entries"]))
    stored_precision = tampered_metrics[0]["metrics"]["precision"]["value"]
    # Đổi sang giá trị khác hẳn giá trị thật. Vòng này input rỗng nên
    # precision thật là 0.0 (không có fact active) — sửa thành 0.0 như
    # cũ thì không đổi gì nên recompute không phát hiện được.
    tampered_metrics[0]["metrics"]["precision"]["value"] = (
        0.5 if stored_precision == 0.0 else 0.0
    )
    round_data = {f"{SYNTHETIC_SOURCE}:acme": tenant}
    assert recompute_metrics(entries=tampered_metrics, round_data=round_data)


def test_fact_trung_khoa_trong_cung_vong_dong_bang_thoi_diem_ghi(
    tmp_path: Path, pg: None
) -> None:
    """Fact trùng khóa khi ghi DB: đóng cũ bằng thời điểm ghi, không lỗi range.

    Tái hiện sự cố m1 BPIC 01/12/2026: `retired_at` lấy lúc bắt đầu vòng
    học đóng fact vừa insert trong cùng giao dịch ghi (cận dưới
    `known_during` là lúc ghi) nên Postgres ném "range lower bound must
    be less than or equal to range upper bound", giao dịch fact rollback
    và driver thoát trước khi ghi manifest.

    Từ gói 6S S3 (02/12/2026), coordinator khử trùng insight chéo chunk
    nên vòng học không còn tự sinh fact_rows trùng khóa nữa — phần 1
    kiểm đúng hành vi mới đó (một candidate, một fact). Đường đóng
    trùng khóa của driver vẫn phải đúng cho outcome còn fact trùng khóa
    (vd checkpoint viết trước S3): phần 2 dựng outcome trùng khóa trực
    tiếp và ghi qua `write_round_to_db`, giữ nguyên hồi quy FIX 5.
    """
    tenant = _acme_round_data()
    settings = _settings(checkpoint_every_n_cases=20)
    ceiling = compute_ceiling(
        n_trajectories=len(tenant.tenant_data.train_traces),
        batch_size=settings.reflector_batch_size,
        max_cost_per_call=2048,
    )
    entry = _run_round(
        tenant=tenant,
        settings=settings,
        ceiling=ceiling,
        tmp_path=tmp_path,
        model=_SameRuleModel(),
    )
    assert entry["status"] == "succeeded"
    candidate_ids = set(entry["candidate_map"].values())
    assert len(candidate_ids) == 1, "S3: insight trùng chéo chunk chỉ còn một candidate"
    with as_role("acme__reader") as conn:
        rows = conn.execute(
            "SELECT status, candidate_id FROM fact WHERE tenant_id = 'acme' "
            "AND canonical_key = 'response(step_01, step_02)'"
        ).fetchall()
    round_rows = [row for row in rows if row[1] is not None and str(row[1]) in candidate_ids]
    assert [row[0] for row in round_rows] == ["trial"]

    # Phần 2: outcome còn hai fact_rows trùng khóa (như checkpoint trước
    # S3) ghi qua driver — đóng cũ bằng now() của giao dịch ghi.
    connect = make_role_connect(
        base_dsn=ADMIN_DSN,
        tenant_password=TENANT_PASSWORD,
        promoter_password=PROMOTER_PASSWORD,
    )
    result = write_round_to_db(
        outcome=_duplicate_key_outcome(),
        run_row=RunRow(
            tenant_id="acme",
            seed=SEED,
            model_id="model-gia",
            model_revision="rev-gia",
            code_commit=CODE_COMMIT,
            config_hash=compute_config_hash(settings),
            data_hash=tenant.data_hash,
            status="succeeded",
        ),
        tenant_id="acme",
        connect=connect,
    )
    assert result["collisions_closed"] >= 1
    duplicate_candidate_ids = set(result["candidate_map"].values())
    assert len(duplicate_candidate_ids) == 2
    with as_role("acme__reader") as conn:
        rows = conn.execute(
            "SELECT status, candidate_id, isempty(known_during), "
            "lower(known_during), upper(known_during) "
            "FROM fact WHERE tenant_id = 'acme' "
            "AND canonical_key = 'response(step_01, step_02)'"
        ).fetchall()
    duplicate_rows = [
        row for row in rows if row[1] is not None and str(row[1]) in duplicate_candidate_ids
    ]
    active = [row for row in duplicate_rows if row[0] == "trial"]
    retired = [row for row in duplicate_rows if row[0] == "retired"]
    assert len(active) == 1, "đúng một fact trùng khóa còn hiệu lực (mới nhất thắng)"
    assert retired, "fact trùng khóa cũ phải bị đóng trong cùng giao dịch ghi"
    active_lower = active[0][3]
    for _status, _candidate_id, is_empty, lower, upper in retired:
        # Fact bị thay thế trong cùng lần ghi nguyên tử có khoảng rỗng;
        # fact từ giao dịch trước đóng đúng lúc fact mới bắt đầu tin.
        # Cả hai đều không chồng lấn fact còn hiệu lực (BĐ5).
        assert is_empty or (upper is not None and upper <= active_lower)
        assert lower is None or lower <= active_lower


def _duplicate_key_outcome() -> RoundOutcome:
    """Outcome có hai fact_rows trùng khóa, như vòng học trước gói 6S S3."""
    insight = Insight(
        template="response",
        activation="step_01",
        target="step_02",
        condition=None,
        evidence_episode_ids=["22222222-2222-2222-2222-222222222222"],
        source=InsightSource.TRACE,
        scope="tenant",
    )
    candidate = to_candidate(curate(insight, [])[0], valid_start=SYNTHETIC_ORIGIN)
    measures = Measures(
        has_direct_conflict=False,
        schema_valid=True,
        from_trace=True,
        wilson_lower=0.99,
        beta_prob=0.5,
        is_scope_promotion=False,
        from_global=False,
        has_condition=False,
        matching_cases=0,
        fact_status=None,
        is_new=True,
        human_early_activate=False,
        has_rubric_clause=False,
    )
    decisions = []
    fact_rows = []
    for logical_id in ("candidate-0", "candidate-1"):
        result = decide(candidate, default_rule_table(), measures)
        decisions.append(result)
        approved = result.candidate.model_copy(update={"status": "approved"})
        fact_rows.append(apply_candidate(approved, candidate_id=logical_id, tenant_id="acme"))
    return RoundOutcome(
        trajectories=(),
        insights=(insight, insight),
        decisions=tuple(decisions),
        candidate_ids=("candidate-0", "candidate-1"),
        fact_rows=tuple(fact_rows),
        fact_closes=(),
        events=(),
        run_row=RunRow(
            tenant_id="acme",
            seed=SEED,
            model_id="model-gia",
            model_revision="rev-gia",
            code_commit=CODE_COMMIT,
            config_hash="c" * 64,
            data_hash="d" * 64,
            status="succeeded",
        ),
    )


def test_ghi_fact_tai_lieu_khong_candidate(tmp_path: Path, pg: None) -> None:
    """Fact tài liệu qua cổng nâng cấp (candidate_id=None) ghi được vào DB.

    Tái hiện lỗi chuỗi 05/12/2026: fact đầu vào trial qua cổng nâng cấp
    vào fact_rows với candidate_id=None; write_round_to_db tra
    candidate_map cho khóa rỗng và ném ValueError, driver chết ở cuối m1.
    Fact seed candidate_id NULL là đường hợp lệ (insert_fact, V4 cho qua).
    """
    tenant = _acme_round_data()
    settings = _settings(checkpoint_every_n_cases=20)
    connect = make_role_connect(
        base_dsn=ADMIN_DSN,
        tenant_password=TENANT_PASSWORD,
        promoter_password=PROMOTER_PASSWORD,
    )
    base = _duplicate_key_outcome()
    document_fact = replace(
        base.fact_rows[0],
        candidate_id=None,
        status="active",
        canonical_key="precedence(step_03, step_04)",
        activation="step_03",
        target="step_04",
    )
    outcome = replace(base, fact_rows=(document_fact,))
    result = write_round_to_db(
        outcome=outcome,
        run_row=RunRow(
            tenant_id="acme",
            seed=SEED,
            model_id="model-gia",
            model_revision="rev-gia",
            code_commit=CODE_COMMIT,
            config_hash=compute_config_hash(settings),
            data_hash=tenant.data_hash,
            status="succeeded",
        ),
        tenant_id="acme",
        connect=connect,
    )
    assert result["facts_written"] >= 1
    with as_role("acme__reader") as conn:
        rows = conn.execute(
            "SELECT status FROM fact WHERE tenant_id = 'acme' "
            "AND canonical_key = 'precedence(step_03, step_04)' "
            "AND candidate_id IS NULL"
        ).fetchall()
    assert [row[0] for row in rows] == ["active"]


def test_chay_tiep_tu_checkpoint_hoan_thanh_khong_goi_mo_hinh(tmp_path: Path, pg: None) -> None:
    """Vòng đã xong mọi case trong checkpoint: chạy tiếp phát lại 0 lô.

    Khôi phục sự cố m1 01/12/2026: vòng học xong 719/719 case và ghi
    checkpoint cuối nhưng driver chết khi ghi fact. Chạy tiếp từ
    checkpoint phải cho outcome trùng tuyệt đối (token, chỉ số) mà
    không gọi mô hình lần nào, cộng wall_time của lượt trước, và ghi
    rõ việc chạy tiếp trong note.
    """
    tenant = _acme_round_data()
    settings = _settings(checkpoint_every_n_cases=20)
    ceiling = compute_ceiling(
        n_trajectories=len(tenant.tenant_data.train_traces),
        batch_size=settings.reflector_batch_size,
        max_cost_per_call=2048,
    )
    first = _run_round(
        tenant=tenant,
        settings=settings,
        ceiling=ceiling,
        tmp_path=tmp_path,
        model=_SameRuleModel(),
    )
    assert first["status"] == "succeeded"
    counting = _CountingModel()
    second = _run_round(
        tenant=tenant,
        settings=settings,
        ceiling=ceiling,
        tmp_path=tmp_path,
        model=counting,
        carried_wall_time=100.0,
    )
    assert counting.calls == 0
    assert second["status"] == "succeeded"
    assert second["run_id"] != first["run_id"]
    assert second["tokens_in"] == first["tokens_in"]
    assert second["tokens_out"] == first["tokens_out"]
    assert second["metrics"] == first["metrics"]
    assert second["candidate_map"].keys() == first["candidate_map"].keys()
    assert second["wall_time"] >= 100.0
    assert "chạy tiếp từ checkpoint" in second["note"]
    assert "100.0s" in second["note"]
    with as_role("acme__reader") as conn:
        active = conn.execute(
            "SELECT count(*) FROM fact WHERE tenant_id = 'acme' "
            "AND canonical_key = 'response(step_01, step_02)' AND status = 'trial'"
        ).fetchone()
    assert active is not None and active[0] == 1


def test_chay_tiep_dang_do_sau_cham_tran_khong_trung_id_candidate(
    tmp_path: Path, pg: None
) -> None:
    """Chạy tiếp từ checkpoint dở dang: id candidate logic nối tiếp, không trùng.

    Bộ đếm candidate-{n} phải bắt đầu từ số candidate đã quyết trong
    checkpoint; đếm lại từ 0 sẽ sinh id trùng và candidate_map khi ghi
    DB trỏ fact vào sai hàng candidate.
    """
    tenant = _acme_round_data()
    settings = _settings(
        checkpoint_every_n_cases=20,
        token_budget_reserve_per_call=10,
    )
    partial = _run_round(
        tenant=tenant,
        settings=settings,
        ceiling=25,
        tmp_path=tmp_path,
        model=_SameRuleModel(),
    )
    assert partial["status"] == "budget_exceeded"
    counting = _CountingModel()
    resumed = _run_round(
        tenant=tenant,
        settings=settings,
        ceiling=100_000,
        tmp_path=tmp_path,
        model=counting,
    )
    assert resumed["status"] == "succeeded"
    assert counting.calls > 0
    candidate_ids = list(resumed["candidate_map"])
    assert len(candidate_ids) == len(set(candidate_ids))
    # Mô hình giả trả luật response ngay lượt chính nên lượt response
    # riêng (S5b) không chạy: số lần gọi thật = số lô, bằng một nửa
    # chặn trên của max_reflector_calls.
    expected_calls = (
        max_reflector_calls(
            n_trajectories=len(tenant.tenant_data.train_traces),
            batch_size=settings.reflector_batch_size,
        )
        // 2
    )
    assert resumed["tokens_in"] + resumed["tokens_out"] == expected_calls * 6
