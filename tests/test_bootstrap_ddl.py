from __future__ import annotations

from sqlalchemy import text

from yak.bootstrap import (
    API_ROLE_DDL_FILE,
    BASE_DDL_FILES,
    GOLD_DDL_FILE,
    init_database,
    split_sql_statements,
)
from yak.config import PROJECT_ROOT
from yak.db import get_engine


def test_all_sql_ddl_files_parse_cleanly_without_legacy_tables() -> None:
    all_files = (*BASE_DDL_FILES, GOLD_DDL_FILE, API_ROLE_DDL_FILE)
    forbidden_creates = (
        "create table if not exists src.kpis_standard_codes",
        "create table if not exists src.nedrug_",
        "create table if not exists src.ext_atc_classes",
        "create view gold.v_kpis_latest_codes",
    )

    for rel_path in all_files:
        path = PROJECT_ROOT / rel_path
        assert path.exists(), f"Missing DDL file: {rel_path}"
        raw = path.read_text(encoding="utf-8")
        lowered = raw.lower()
        for bad in forbidden_creates:
            assert bad not in lowered, f"Legacy DDL remained in {rel_path}: {bad}"

        vars_map = (
            {"api_pw": "dummy_pw_for_parse"} if rel_path == API_ROLE_DDL_FILE else None
        )
        stmts = split_sql_statements(raw, variables=vars_map)
        assert len(stmts) >= 1, f"No SQL statements parsed from {rel_path}"


def test_base_ddl_idempotent_execution_and_69_object_catalog_integrity() -> None:
    # 00 ~ 05 기본 DDL 8개 파일을 실DB에 비파괴 재실행하여 문법·제약·트리거·인덱스 멱등성 검증
    results = init_database(include_gold=False, setup_api_role=False)
    assert len(results) == len(BASE_DDL_FILES)

    engine = get_engine()
    with engine.connect() as conn:
        counts = {
            row[0]: int(row[1])
            for row in conn.execute(
                text(
                    """
                    SELECT n.nspname, COUNT(*)
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                      AND c.relkind IN ('r', 'm', 'v')
                    GROUP BY n.nspname
                    """
                )
            ).all()
        }
        assert counts == {"ops": 2, "src": 28, "core": 7, "gold": 33}

        unvalidated_cnt = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM pg_constraint con
                    JOIN pg_class c ON c.oid = con.conrelid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                      AND NOT con.convalidated
                    """
                )
            ).scalar_one()
        )
        assert unvalidated_cnt == 0

        invalid_idx_cnt = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM pg_index i
                    JOIN pg_class c ON c.oid = i.indrelid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                      AND NOT i.indisvalid
                    """
                )
            ).scalar_one()
        )
        assert invalid_idx_cnt == 0

        # updated_at 보유 36개 물리 테이블(ops 1 + src 28 + core 7) 트리거 전수 존재 확인
        missing_triggers = conn.execute(
            text(
                """
                SELECT n.nspname || '.' || c.relname
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                JOIN pg_attribute a
                  ON a.attrelid = c.oid AND a.attname = 'updated_at' AND NOT a.attisdropped
                WHERE n.nspname IN ('ops', 'src', 'core')
                  AND c.relkind = 'r'
                  AND NOT EXISTS (
                      SELECT 1 FROM pg_trigger t
                      WHERE t.tgrelid = c.oid
                        AND NOT t.tgisinternal
                        AND t.tgname LIKE 'trg_%_updated_at'
                  )
                """
            )
        ).all()
        assert missing_triggers == []
