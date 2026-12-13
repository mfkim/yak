from __future__ import annotations

import json
from pathlib import Path

import pytest

from yak.bronze import BronzeWriter, iter_bronze


def test_bronze_writer_preserves_multiple_runs_same_day(tmp_path: Path) -> None:
    with BronzeWriter(
        "nedrug_item_enrichment",
        mode="delta",
        run_date="20261213",
        base_dir=tmp_path,
    ) as bw1:
        bw1.api_total_count = 2
        bw1.write_many([{"item_seq": "1"}, {"item_seq": "2"}])

    with BronzeWriter(
        "nedrug_item_enrichment",
        mode="delta",
        run_date="20261213",
        base_dir=tmp_path,
    ) as bw2:
        bw2.api_total_count = 1
        bw2.write({"item_seq": "3"})

    assert bw1.file_path.name == "nedrug_item_enrichment.jsonl.gz"
    assert bw2.file_path.name == "nedrug_item_enrichment_r02.jsonl.gz"
    assert bw1.file_path.exists()
    assert bw2.file_path.exists()
    assert list(iter_bronze(bw1.file_path)) == [{"item_seq": "1"}, {"item_seq": "2"}]
    assert list(iter_bronze(bw2.file_path)) == [{"item_seq": "3"}]

    manifest = json.loads(bw2.manifest_path.read_text(encoding="utf-8"))
    src_info = manifest["sources"]["nedrug_item_enrichment"]
    assert src_info["file"] == "nedrug_item_enrichment_r02.jsonl.gz"
    assert src_info["record_count"] == 1
    assert src_info["run_count"] == 2
    assert src_info["total_record_count"] == 3
    assert [r["file"] for r in src_info["runs"]] == [
        "nedrug_item_enrichment.jsonl.gz",
        "nedrug_item_enrichment_r02.jsonl.gz",
    ]


def test_bronze_writer_run_id_isolation_and_error_safety(tmp_path: Path) -> None:
    with BronzeWriter(
        "nedrug_item_enrichment",
        mode="delta",
        run_date="20261213",
        run_id=252,
        base_dir=tmp_path,
    ) as bw1:
        bw1.write({"item_seq": "100"})

    with pytest.raises(RuntimeError, match="boom"), BronzeWriter(
        "nedrug_item_enrichment",
        mode="delta",
        run_date="20261213",
        run_id=253,
        base_dir=tmp_path,
    ) as bw_fail:
        bw_fail.write({"item_seq": "200"})
        raise RuntimeError("boom")

    assert bw1.file_path.name == "nedrug_item_enrichment_run252.jsonl.gz"
    assert bw1.relative_path == "delta/20261213/nedrug_item_enrichment_run252.jsonl.gz"
    assert bw1.file_path.exists()
    assert not bw_fail.file_path.exists()
    assert not bw_fail.tmp_path.exists()
