from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import text

from yak.config import PROJECT_ROOT
from yak.db import get_engine
from yak.etl import sync as sync_mod
from yak.ops import PipelineLockError, _advisory_lock_key, pipeline_lock


def _load_sync_docs_module():
    script_path = PROJECT_ROOT / "scripts/sync_docs.py"
    spec = importlib.util.spec_from_file_location("yak_sync_docs", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pipeline_lock_reentrant_and_blocks_external_session() -> None:
    lock_name = "yak:test:advisory_lock"
    key = _advisory_lock_key(lock_name)

    # 동일 프로세스 내 중첩 호출(예: run_daily -> refresh_matviews)은 재진입 허용
    with (
        pipeline_lock(lock_name),
        pipeline_lock(lock_name),
        get_engine().connect().execution_options(isolation_level="AUTOCOMMIT") as other_conn,
    ):
        # 별도 PostgreSQL 세션에서는 동일 락 획득 불가
        other_got = bool(
            other_conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": key}
            ).scalar_one()
        )
        assert other_got is False

    # 외부 세션이 선점 중이면 pipeline_lock()이 즉시 PipelineLockError 발생
    with get_engine().connect().execution_options(
        isolation_level="AUTOCOMMIT"
    ) as holder:
        assert bool(
            holder.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": key}
            ).scalar_one()
        )
        try:
            with pytest.raises(PipelineLockError), pipeline_lock(lock_name):
                pass
        finally:
            holder.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})


def test_run_core_pipeline_includes_admin_disposition_links(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[str] = []

    monkeypatch.setattr(
        sync_mod,
        "sync_parsed_mfds_text",
        lambda **_kw: called.append("parse_mfds_text"),
    )
    monkeypatch.setattr(
        sync_mod,
        "sync_drug_disease_links",
        lambda **_kw: called.append("link_drug_diseases"),
    )
    monkeypatch.setattr(
        sync_mod,
        "sync_safety_letter_links",
        lambda **_kw: called.append("drug_safety_letter_links"),
    )
    monkeypatch.setattr(
        sync_mod,
        "sync_admin_disposition_links",
        lambda **_kw: called.append("drug_admin_disposition_links"),
    )
    monkeypatch.setattr(
        sync_mod,
        "rebuild_drug_monograph_links",
        lambda **_kw: called.append("drug_monograph_links"),
    )

    sync_mod.run_core_pipeline(run_date="20261221", refresh_gold=False)

    assert called == [
        "parse_mfds_text",
        "link_drug_diseases",
        "drug_safety_letter_links",
        "drug_admin_disposition_links",
        "drug_monograph_links",
    ]


def test_sync_docs_marker_replacement_preserves_phase_prose() -> None:
    mod = _load_sync_docs_module()
    sample = (
        "# Title\n\n"
        "<!-- SYNC:META:START -->\n"
        "> old meta\n"
        "<!-- SYNC:META:END -->\n\n"
        "## Phase 1 & Phase 2 Custom Prose\n"
        "- must remain untouched\n"
    )
    updated = mod.replace_sync_block(sample, "META", "> new meta")
    assert "> new meta" in updated
    assert "> old meta" not in updated
    assert "## Phase 1 & Phase 2 Custom Prose\n- must remain untouched" in updated

    # 실제 문서 5종(README, api_spec, table_structure_guide, refresh_plan, frontend/README)에 마커 존재 확인
    expected_markers: dict[Path, tuple[str, ...]] = {
        PROJECT_ROOT / "README.md": ("METRICS",),
        PROJECT_ROOT / "docs/api_spec.md": ("META", "ENDPOINTS"),
        PROJECT_ROOT / "docs/table_structure_guide.md": ("META", "GOLD_DEPS"),
        PROJECT_ROOT / "docs/refresh_plan.md": ("META", "BATCH_SNAPSHOT"),
        PROJECT_ROOT / "frontend/README.md": ("META",),
    }
    for doc_path, names in expected_markers.items():
        body = doc_path.read_text(encoding="utf-8")
        for name in names:
            assert f"<!-- SYNC:{name}:START -->" in body
            assert f"<!-- SYNC:{name}:END -->" in body


def test_gold_mv_drug_master_has_promoted_columns_and_phase2_indexes() -> None:
    with get_engine().connect() as conn:
        cols = {
            row[0]
            for row in conn.execute(
                text(
                    """
                    SELECT a.attname
                    FROM pg_attribute a
                    JOIN pg_class c ON c.oid = a.attrelid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'gold'
                      AND c.relname = 'mv_drug_master'
                      AND a.attnum > 0
                      AND NOT a.attisdropped
                    """
                )
            ).all()
        }
        assert {
            "entp_no",
            "biz_reg_no",
            "data_protect_start_date",
            "data_protect_end_date",
        }.issubset(cols)

        idxs = {
            row[0]
            for row in conn.execute(
                text(
                    """
                    SELECT indexname
                    FROM pg_indexes
                    WHERE schemaname = 'gold'
                      AND tablename = 'mv_drug_master'
                    """
                )
            ).all()
        }
        assert {
            "idx_gold_mv_drug_master_cancel_date",
            "idx_gold_mv_drug_master_change_date",
            "idx_gold_mv_drug_master_price_apply",
            "idx_gold_mv_drug_master_entp_btrim",
            "idx_gold_mv_drug_master_data_protect",
        }.issubset(idxs)
