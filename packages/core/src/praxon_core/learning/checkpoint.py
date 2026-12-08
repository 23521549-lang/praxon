"""Điểm kiểm tra của vòng học (task 10.3, spec dòng 215).

Mỗi N case, vòng học ghi một điểm kiểm tra gồm đủ bốn thành phần spec yêu
cầu — fact, candidate đang chờ, con trỏ case, bộ nhớ đệm phản hồi — rồi đẩy
sang store (local trên máy hoặc object storage S3-compatible như Backblaze
B2). Khởi động lại thì đọc checkpoint mới nhất, chạy tiếp từ con trỏ.

Checkpoint là một model Pydantic có `version` (hiện là 1): reader từ chối
version lạ bằng lỗi rõ, không đoán format cũ (rủi ro R3 trong đề xuất).
Khóa checkpoint mã vòng + số case đã xong (`{prefix}/{cases_done:06d}.json`
cho vòng 0, `{prefix}/r{round_index:02d}-{cases_done:06d}.json` cho vòng
sau) nên checkpoint mới nhất là khóa lớn nhất theo (vòng, case) — không cần
đọc nội dung để so sánh.

Module này thuần: chỉ định dạng + đọc/ghi qua `CheckpointStore` (Protocol),
không biết store là local hay S3, không chạm DB, không gọi mô hình.
"""

from __future__ import annotations

import json
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from praxon_core.learning.candidate import GovernorResult
from praxon_core.learning.curator import FactRead, Insight
from praxon_core.learning.generator import Trajectory
from praxon_core.repositories.events import EventRow
from praxon_core.repositories.facts import FactClose, FactRow

CHECKPOINT_VERSION = 1
"""Version format checkpoint hiện tại; reader chỉ đọc đúng version này."""


class Checkpoint(BaseModel):
    """Một điểm kiểm tra của vòng học: đủ bốn thành phần spec dòng 215.

    - Fact: `fact_rows` (fact mới đã duyệt) + `fact_closes` (fact cũ đã đóng).
    - Candidate đang chờ: `decisions` (quyết định Governor cho từng
      candidate) + `candidate_ids` song song theo thứ tự — đây là các
      candidate đã quyết nhưng người gọi chưa ghi xuống DB; khởi động lại
      không quyết lại chúng.
    - Con trỏ case: `cases_done` là các `case_id` đã xử lý xong, theo đúng
      thứ tự xuất hiện của case; chạy tiếp thì bỏ qua đúng các case này.
    - Bộ nhớ đệm: `cache_entries` là dict khóa → phản hồi của `ResponseCache`.

    `seed` + `model_id` + `model_revision` + `config_hash` + `data_hash`
    là khóa chống chạy tiếp sai vòng (rủi ro R4): resume chỉ chạy khi mọi
    giá trị này khớp với vòng mới; khác một giá trị là từ chối.

    Trần token (task 10.4, Phụ lục A.3): `token_budget_total` +
    `token_budget_reserve_per_call` là trần/dự trữ của vòng đã ghi
    checkpoint; `config_hash_no_budget` là hash cấu hình đã loại hai
    trường trần — cổng resume so hash này thay vì hash toàn phần để cho
    phép chạy tiếp khi chỉ khác trần. Mặc định `0`/`0`/`""` = checkpoint
    viết trước 10.4 (chưa có trần / chưa có hash-trừ-trần).

    Chuỗi nhiều vòng (gói 6S S1, 02/12/2026): `round_index` là vòng hiện
    tại của chuỗi (0 = vòng đầu; `cases_done` là tiến độ trong vòng đó,
    không phải toàn chuỗi). `promoted_keys` là khóa `(scope,
    canonical_key)` đã nâng trial → active tích lũy tới vòng trước;
    `duplicates_dropped` là số insight trùng đã bỏ tích lũy toàn chuỗi;
    `seen_insight_keys` là khóa insight đã thấy trong vòng hiện tại (để
    khử trùng chéo chunk chạy tiếp đúng sau resume); `round_facts` là
    tập fact đầu vòng hiện tại (fact đầu vào + fact học được từ các vòng
    trước) và `learned_keys` là khóa trong tập đó đến từ fact học được —
    resume giữa vòng sau dùng đúng hai trường này thay vì suy lại từ
    `fact_rows` (hàng của vòng hiện tại lẫn với hàng vòng trước). Cả
    sáu trường có mặc định nên checkpoint viết trước gói 6S (thiếu
    trường) vẫn đọc được như vòng 0 chưa nâng/bỏ gì.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = CHECKPOINT_VERSION
    tenant_id: str
    seed: int
    model_id: str
    model_revision: str
    config_hash: str
    data_hash: str
    cases_done: tuple[str, ...] = ()
    trajectories: tuple[Trajectory, ...] = ()
    insights: tuple[Insight, ...] = ()
    decisions: tuple[GovernorResult, ...] = ()
    candidate_ids: tuple[str, ...] = ()
    fact_rows: tuple[FactRow, ...] = ()
    fact_closes: tuple[FactClose, ...] = ()
    events: tuple[EventRow, ...] = ()
    cache_entries: dict[str, str] = {}
    tokens_in: int = 0
    tokens_out: int = 0
    token_budget_total: int = 0
    token_budget_reserve_per_call: int = 0
    config_hash_no_budget: str = ""
    round_index: int = Field(default=0, ge=0)
    promoted_keys: tuple[tuple[str, str], ...] = ()
    duplicates_dropped: int = Field(default=0, ge=0)
    seen_insight_keys: tuple[tuple[str, str], ...] = ()
    round_facts: tuple[FactRead, ...] = ()
    learned_keys: tuple[tuple[str, str], ...] = ()


class CheckpointStore(Protocol):
    """Nơi ghi checkpoint: một kho khóa → bytes.

    Hai backend: filesystem (`adapters.local_store`) và object storage
    S3-compatible (`adapters.s3_store`). `put` phải ghi đủ bytes đã đưa
    (không ghi dở); `get` trả `None` khi khóa chưa có; `list_keys` trả mọi
    khóa bắt đầu bằng `prefix`, sắp xếp tăng dần.
    """

    def put(self, key: str, data: bytes) -> None:
        """Ghi `data` vào `key` (ghi đè nếu khóa đã có)."""

    def get(self, key: str) -> bytes | None:
        """Đọc bytes tại `key`; khóa chưa có thì `None`."""

    def list_keys(self, prefix: str) -> list[str]:
        """Mọi khóa bắt đầu bằng `prefix`, sắp xếp tăng dần."""


def checkpoint_prefix(*, tenant_id: str, seed: int, config_hash: str, data_hash: str) -> str:
    """Tiền tố khóa cho mọi checkpoint của một vòng học.

    Gồm tenant + seed + 12 ký tự đầu của `config_hash` và `data_hash`:
    hai vòng khác cấu hình/dữ liệu không bao giờ chung tiền tố, nên resume
    không bao giờ đọc nhầm checkpoint của vòng khác.
    """
    return f"checkpoints/{tenant_id}/{seed}-{config_hash[:12]}-{data_hash[:12]}"


def checkpoint_key(prefix: str, cases_done: int, round_index: int = 0) -> str:
    """Khóa của checkpoint: mã vòng hiện tại + số case đã xong trong vòng.

    Vòng 0 giữ dạng cũ `{prefix}/{cases_done:06d}.json` (checkpoint viết
    trước gói 6S vẫn đúng khóa); vòng sau dùng
    `{prefix}/r{round_index:02d}-{cases_done:06d}.json`. Mã vòng vào khóa
    để checkpoint vòng sau với ít case hơn không bị checkpoint vòng
    trước nhiều case hơn che mất khi chọn checkpoint mới nhất.
    """
    if round_index:
        return f"{prefix}/r{round_index:02d}-{cases_done:06d}.json"
    return f"{prefix}/{cases_done:06d}.json"


def write_checkpoint(store: CheckpointStore, checkpoint: Checkpoint, prefix: str) -> str:
    """Ghi checkpoint vào store, trả khóa đã ghi."""
    key = checkpoint_key(prefix, len(checkpoint.cases_done), checkpoint.round_index)
    store.put(key, checkpoint.model_dump_json().encode("utf-8"))
    return key


def read_checkpoint(store: CheckpointStore, key: str) -> Checkpoint:
    """Đọc checkpoint theo khóa.

    Khóa chưa có, JSON hỏng, không phải object, hay version khác
    `CHECKPOINT_VERSION` thì `ValueError` với lý do rõ — không đoán, không
    lặng lẽ trả checkpoint rỗng.
    """
    raw = store.get(key)
    if raw is None:
        raise ValueError(f"không có checkpoint tại khóa {key!r}")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"checkpoint tại khóa {key!r} không phải JSON hợp lệ") from exc
    if not isinstance(document, dict):
        raise ValueError(f"checkpoint tại khóa {key!r} phải là một object JSON")
    version = document.get("version")
    if version != CHECKPOINT_VERSION:
        raise ValueError(
            f"checkpoint tại khóa {key!r} có version {version!r}, "
            f"chỉ đọc được version {CHECKPOINT_VERSION} (không đoán format cũ)"
        )
    return Checkpoint.model_validate(document)


def _round_and_cases_of_key(key: str) -> tuple[int, int] | None:
    """(vòng, số case đã xong) mã trong khóa checkpoint; khóa lạ thì `None`.

    Dạng cũ `{cases:06d}.json` là vòng 0; dạng mới
    `r{round:02d}-{cases:06d}.json` mã cả vòng. So sánh theo cặp này
    cho thứ tự tiến độ chuỗi: vòng sau luôn mới hơn vòng trước bất kể
    số case trong vòng.
    """
    name = key.rsplit("/", 1)[-1]
    if not name.endswith(".json"):
        return None
    stem = name[:-5]
    if stem.isdigit():
        return 0, int(stem)
    if stem.startswith("r") and "-" in stem:
        round_part, _, cases_part = stem[1:].partition("-")
        if round_part.isdigit() and cases_part.isdigit():
            return int(round_part), int(cases_part)
    return None


def read_latest_checkpoint(store: CheckpointStore, prefix: str) -> Checkpoint | None:
    """Checkpoint mới nhất dưới `prefix`: (vòng, case đã xong) lớn nhất.

    Không có checkpoint nào dưới tiền tố thì `None`. Khóa không đúng dạng
    checkpoint (vd file lạ trong cùng thư mục) bị bỏ qua, không làm hỏng
    lần đọc.
    """
    candidates: list[tuple[tuple[int, int], str]] = []
    for key in store.list_keys(prefix):
        if not key.startswith(prefix + "/"):
            continue
        position = _round_and_cases_of_key(key)
        if position is not None:
            candidates.append((position, key))
    if not candidates:
        return None
    return read_checkpoint(store, max(candidates)[1])
