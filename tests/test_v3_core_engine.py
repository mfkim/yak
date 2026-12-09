from __future__ import annotations

import datetime
import json
import time
from pathlib import Path

import pytest
from sqlalchemy import text

from yak.bronze import BronzeWriter, iter_bronze
from yak.db import get_engine, soft_delete_missing, upsert_records
from yak.ops import WapViolationError, etl_run, get_last_watermark
from yak.utils import clean_mfds_xml, parse_bool_yn, parse_date, sha256_key


@pytest.fixture(autouse=True)
def cleanup_test_rows():
    yield
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_V3_%'")
        )
        conn.execute(
            text("DELETE FROM src.hira_ingr_master WHERE ingr_code LIKE '__TEST%'")
        )
        conn.execute(
            text("DELETE FROM core.drug_sections WHERE item_seq LIKE '__TEST_V3_%'")
        )
        conn.execute(
            text("DELETE FROM ops.etl_watermarks WHERE source_name LIKE '__test_v3_%'")
        )
        conn.execute(
            text("DELETE FROM ops.etl_run_logs WHERE source_name LIKE '__test_v3_%'")
        )


def test_utils_parsers_and_keys() -> None:
    assert parse_date("20261209") == datetime.date(2026, 12, 9)
    assert parse_date("2026-12-09 00:00:00") == datetime.date(2026, 12, 9)
    assert parse_date("99991231") == datetime.date(9999, 12, 31)
    assert parse_date("20261399") is None
    assert parse_bool_yn("Y") is True
    assert parse_bool_yn("N") is False
    assert parse_bool_yn("") is None
    assert len(sha256_key("a", "b")) == 32
    xml = '<DOC><SECTION title="효능효과"><PARAGRAPH><![CDATA[두통 및 발열 완화]]></PARAGRAPH></SECTION></DOC>'
    assert clean_mfds_xml(xml) == "효능효과\n두통 및 발열 완화"


def test_bronze_writer_atomic_sample_and_manifest(tmp_path: Path) -> None:
    with BronzeWriter(
        "mfds_drugs",
        mode="full",
        run_date="20261209",
        sample_limit=2,
        base_dir=tmp_path,
    ) as bw:
        bw.api_total_count = 3
        bw.write_many([{"id": 1}, {"id": 2}, {"id": 3}])

    assert bw.file_path.exists()
    assert list(iter_bronze(bw.file_path)) == [{"id": 1}, {"id": 2}, {"id": 3}]
    samples = json.loads(bw.sample_path.read_text(encoding="utf-8"))
    assert len(samples) == 2
    manifest = json.loads(bw.manifest_path.read_text(encoding="utf-8"))
    assert manifest["sources"]["mfds_drugs"]["record_count"] == 3
    assert manifest["sources"]["mfds_drugs"]["api_total_count"] == 3

    # 실패 시 임시파일 자동 제거 확인
    with (
        pytest.raises(RuntimeError),
        BronzeWriter(
            "broken_src", mode="delta", run_date="20261209", base_dir=tmp_path
        ) as bw2,
    ):
        bw2.write({"id": 1})
        raise RuntimeError("boom")
    assert not (tmp_path / "delta" / "20261209" / "broken_src.jsonl.gz").exists()
    assert not (tmp_path / "delta" / "20261209" / ".broken_src.jsonl.gz.tmp").exists()


def test_src_upsert_diff_soft_delete_and_restore() -> None:
    tbl = "__test_v3_diff_table"
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS src.{tbl}"))
        conn.execute(
            text(
                f"CREATE TABLE src.{tbl} "
                "(LIKE src.mfds_drugs INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING INDEXES)"
            )
        )
        conn.execute(
            text(
                f"CREATE TRIGGER trg_{tbl}_updated_at "
                f"BEFORE UPDATE ON src.{tbl} "
                "FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*) "
                "EXECUTE FUNCTION ops.set_updated_at()"
            )
        )

    rec1 = {
        "item_seq": "__TEST_V3_001",
        "item_name": "테스트약 500mg",
        "cancel_status": "정상",
        "is_rare_drug": False,
        "permit_date": datetime.date(2026, 12, 9),
    }
    rec2 = {
        "item_seq": "__TEST_V3_002",
        "item_name": "테스트약 1000mg",
        "cancel_status": "정상",
        "is_rare_drug": True,
        "permit_date": datetime.date(2026, 12, 8),
    }

    try:
        # 1) 최초 INSERT (배치 내 중복 PK 포함)
        s1 = upsert_records("src", tbl, [rec1, rec1, rec2], ["item_seq"])
        assert (s1.inserted, s1.updated, s1.unchanged) == (2, 0, 0)

        with engine.connect() as conn:
            t1 = conn.execute(
                text(
                    f"SELECT updated_at FROM src.{tbl} WHERE item_seq = '__TEST_V3_001'"
                )
            ).scalar_one()

        # 2) 무변경 재적재 -> unchanged=2, updated_at 불변
        time.sleep(0.05)
        s2 = upsert_records("src", tbl, [rec1, rec2], ["item_seq"])
        assert (s2.inserted, s2.updated, s2.unchanged) == (0, 0, 2)
        with engine.connect() as conn:
            t2 = conn.execute(
                text(
                    f"SELECT updated_at FROM src.{tbl} WHERE item_seq = '__TEST_V3_001'"
                )
            ).scalar_one()
        assert t1 == t2

        # 3) 1건 값 변경 -> updated=1, unchanged=1, updated_at 트리거 갱신
        rec1_mod = {**rec1, "item_name": "테스트약 500mg(개정)"}
        s3 = upsert_records("src", tbl, [rec1_mod, rec2], ["item_seq"])
        assert (s3.inserted, s3.updated, s3.unchanged) == (0, 1, 1)
        with engine.connect() as conn:
            t3 = conn.execute(
                text(
                    f"SELECT updated_at FROM src.{tbl} WHERE item_seq = '__TEST_V3_001'"
                )
            ).scalar_one()
        assert t3 > t2

        # 4) Soft Delete (__TEST_V3_002 누락)
        deleted = soft_delete_missing("src", tbl, ["item_seq"], [("__TEST_V3_001",)])
        assert deleted == 1
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    f"SELECT is_deleted, deleted_at FROM src.{tbl} "
                    "WHERE item_seq = '__TEST_V3_002'"
                )
            ).one()
        assert row[0] is True and row[1] is not None

        # 5) 동일 row_hash로 재등장 시 자동 복원
        s4 = upsert_records("src", tbl, [rec2], ["item_seq"])
        assert (s4.inserted, s4.updated, s4.unchanged) == (0, 1, 0)
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    f"SELECT is_deleted, deleted_at FROM src.{tbl} "
                    "WHERE item_seq = '__TEST_V3_002'"
                )
            ).one()
        assert row[0] is False and row[1] is None
    finally:
        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS src.{tbl}"))


def test_generated_columns_table_upsert_and_trigger() -> None:
    row = {
        "ingr_code": "__TESTATB",
        "ingr_name": "acetaminophen",
        "quantity_text": "500",
        "unit_name": "mg",
        "meft_div_no": "114",
        "div_name": "해열진통소염제",
    }
    pk = ["ingr_code", "ingr_name", "quantity_text", "unit_name"]
    s1 = upsert_records("src", "hira_ingr_master", [row], pk)
    assert s1.inserted == 1

    s2 = upsert_records(
        "src", "hira_ingr_master", [{**row, "div_name": "해열·진통·소염제"}], pk
    )
    assert s2.updated == 1

    with get_engine().connect() as conn:
        base_code = conn.execute(
            text(
                "SELECT ingr_base_code FROM src.hira_ingr_master WHERE ingr_code = '__TESTATB'"
            )
        ).scalar_one()
    assert base_code == "__TE"


def test_core_table_upsert() -> None:
    sec = {
        "item_seq": "__TEST_V3_001",
        "doc_type": "NB",
        "section_seq": 1,
        "section_code": "RENAL",
        "section_group": "DETAIL",
        "section_title": "신장애 환자",
        "content": "중증 신장애 환자 주의",
        "has_renal_info": True,
        "has_hepatic_info": False,
        "renal_snippet": "중증 신장애 환자 주의",
        "hepatic_snippet": None,
    }
    s1 = upsert_records(
        "core", "drug_sections", [sec], ["item_seq", "doc_type", "section_seq"]
    )
    s2 = upsert_records(
        "core", "drug_sections", [sec], ["item_seq", "doc_type", "section_seq"]
    )
    assert (s1.inserted, s2.unchanged) == (1, 1)


def test_ops_etl_run_and_wap_guard() -> None:
    src = "__test_v3_drugs"
    with etl_run(src, run_mode="full", watermark_to="20261209") as ctx:
        ctx.api_total_count = 1000
        ctx.stats.fetched = 1000
        ctx.stats.inserted = 1000

    wm = get_last_watermark(src)
    assert wm is not None
    assert wm["last_api_total"] == 1000
    assert wm["last_watermark"] == "20261209"

    # 직전 1000건 대비 500건(50% 급감) -> WAP ROLLED_BACK
    with pytest.raises(WapViolationError), etl_run(src, run_mode="full") as ctx2:
        ctx2.assert_wap_safe(500)

    with get_engine().connect() as conn:
        status = conn.execute(
            text(
                "SELECT status FROM ops.etl_run_logs WHERE source_name = :s ORDER BY run_id DESC LIMIT 1"
            ),
            {"s": src},
        ).scalar_one()
    assert status == "ROLLED_BACK"
