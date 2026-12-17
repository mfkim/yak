from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from psycopg import pq

from yak.config import PROJECT_ROOT
from yak.db import get_engine

BASE_DDL_FILES: tuple[str, ...] = (
    "sql/00_init_schemas.sql",
    "sql/01_ops.sql",
    "sql/02_src_mfds.sql",
    "sql/03_src_hira_kpis.sql",
    "sql/03b_src_hira_std_codes.sql",
    "sql/04_src_external.sql",
    "sql/04b_src_mfds_ext.sql",
    "sql/04c_src_supply_dur_admin.sql",
    "sql/05_core_derived.sql",
)
GOLD_DDL_FILE = "sql/06_gold_serving.sql"
API_ROLE_DDL_FILE = "sql/07_api_role.sql"

_DOLLAR_TAG_RE = re.compile(r"^\$([A-Za-z_][A-Za-z0-9_]*)?\$")
_GEXEC_RE = re.compile(r"^\\gexec(?=\s|$)")


@dataclass(frozen=True)
class SqlStatement:
    sql: str
    is_gexec: bool = False


def _quote_pg_literal(val: str) -> str:
    return "'" + val.replace("'", "''") + "'"


def split_sql_statements(
    raw_sql: str,
    *,
    variables: dict[str, str] | None = None,
) -> list[SqlStatement]:
    """PostgreSQL DDL(달러 인용구 $do$/$c$, 주석, psql \\gexec 포함)을 실행 단위 문장으로 분리."""
    text = raw_sql
    if variables:
        for var_name, var_val in variables.items():
            text = text.replace(f":'{var_name}'", _quote_pg_literal(var_val))

    stmts: list[SqlStatement] = []
    buf: list[str] = []
    i = 0
    n = len(text)
    in_single = False
    in_double = False
    dollar_tag: str | None = None

    def _flush(*, is_gexec: bool) -> None:
        chunk = "".join(buf).strip()
        buf.clear()
        if chunk:
            stmts.append(SqlStatement(sql=chunk, is_gexec=is_gexec))

    while i < n:
        ch = text[i]

        if dollar_tag is not None:
            if text.startswith(dollar_tag, i):
                buf.append(dollar_tag)
                i += len(dollar_tag)
                dollar_tag = None
                continue
            buf.append(ch)
            i += 1
            continue

        if in_single:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_single = False
            i += 1
            continue

        if in_double:
            buf.append(ch)
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                in_double = False
            i += 1
            continue

        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            nl = text.find("\n", i + 2)
            if nl == -1:
                break
            i = nl + 1
            buf.append("\n")
            continue

        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end_idx = text.find("*/", i + 2)
            i = n if end_idx == -1 else end_idx + 2
            continue

        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue

        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue

        if ch == "$":
            m_tag = _DOLLAR_TAG_RE.match(text[i:])
            if m_tag:
                dollar_tag = m_tag.group(0)
                buf.append(dollar_tag)
                i += len(dollar_tag)
                continue

        if ch == "\\":
            m_gx = _GEXEC_RE.match(text[i:])
            if m_gx:
                _flush(is_gexec=True)
                i += len(m_gx.group(0))
                continue

        if ch == ";":
            _flush(is_gexec=False)
            i += 1
            continue

        buf.append(ch)
        i += 1

    _flush(is_gexec=False)
    return stmts


def execute_sql_file(
    pg_conn: Any,
    sql_path: Path,
    *,
    variables: dict[str, str] | None = None,
) -> int:
    """단일 SQL 파일을 autocommit 세션 위에서 문장 단위로 안전하게 실행."""
    statements = split_sql_statements(
        sql_path.read_text(encoding="utf-8"), variables=variables
    )
    executed = 0
    try:
        for item in statements:
            if item.is_gexec:
                rows = pg_conn.execute(item.sql).fetchall()
                for row in rows:
                    dyn_sql = str(row[0] or "").strip()
                    if dyn_sql:
                        pg_conn.execute(dyn_sql)
                        executed += 1
            else:
                pg_conn.execute(item.sql)
                executed += 1
    except Exception:
        if pg_conn.info.transaction_status != pq.TransactionStatus.IDLE:
            pg_conn.execute("ROLLBACK")
        raise
    return executed


def init_database(
    *,
    include_gold: bool = True,
    setup_api_role: bool = True,
    sql_root: Path = PROJECT_ROOT,
) -> list[tuple[str, int, float]]:
    """4-Schema 전체 DDL(00~07)을 정해진 순서로 실행하여 DB를 초기화/검증."""
    targets = list(BASE_DDL_FILES)
    if include_gold:
        targets.append(GOLD_DDL_FILE)

    api_pw = os.environ.get("API_DB_PASSWORD", "").strip()
    if setup_api_role:
        if api_pw:
            targets.append(API_ROLE_DDL_FILE)
        else:
            print(
                "  [안내] API_DB_PASSWORD 미설정으로 07_api_role.sql 단계를 건너뜁니다."
            )

    results: list[tuple[str, int, float]] = []
    engine = get_engine()
    raw_conn = engine.raw_connection()
    pg = raw_conn.driver_connection
    try:
        pg.autocommit = True
        for rel_path in targets:
            t0 = time.perf_counter()
            full_path = sql_root / rel_path
            vars_map = {"api_pw": api_pw} if rel_path == API_ROLE_DDL_FILE else None
            cnt = execute_sql_file(pg, full_path, variables=vars_map)
            elapsed = time.perf_counter() - t0
            print(f"  - {rel_path:<32s}: {cnt:>3d} statements ({elapsed:.2f}s)")
            results.append((rel_path, cnt, elapsed))
    finally:
        try:
            if not pg.closed:
                if pg.info.transaction_status != pq.TransactionStatus.IDLE:
                    pg.execute("ROLLBACK")
                pg.autocommit = False
        finally:
            raw_conn.close()
            engine.dispose()
    return results
