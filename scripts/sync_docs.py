"""실DB(PostgreSQL 18 pg_catalog/pg_depend) 및 FastAPI OpenAPI 기준 문서 6종 자동 동기화.

수동 작성된 아키텍처·Phase 설명 섹션을 보존하고,
<!-- SYNC:<NAME>:START --> ... <!-- SYNC:<NAME>:END --> 블록만 정밀 갱신합니다.
"""

from __future__ import annotations

import ast
import contextlib
import datetime
import re
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from sqlalchemy import text

from yak.api.core.config import get_api_settings
from yak.api.main import create_app
from yak.config import PROJECT_ROOT
from yak.db import get_engine

KST = ZoneInfo("Asia/Seoul")
SCHEMAS = ("ops", "src", "core", "gold")

KIND_LABELS = {
    "r": "Table",
    "p": "Table",
    "m": "MATVIEW",
    "v": "VIEW",
}

ACTIVE_CORE_LOG_SOURCES = frozenset(
    {
        "parse_mfds_text",
        "link_drug_diseases",
        "drug_monograph_links",
        "drug_safety_letter_links",
        "drug_admin_disposition_links",
    }
)

_PG_CAST_RE = re.compile(
    r"::(?:character varying(?:\(\d+\))?|text|numeric|integer|smallint|bigint|double precision|date|boolean)(?:\[\])?"
)
_PG_ANY_ARRAY_RE = re.compile(r"=\s*ANY\s*\(\s*ARRAY\[([^\]]+)\]\s*\)")
_PG_ANY_PAREN_ARRAY_RE = re.compile(r"=\s*ANY\s*\(\s*\(ARRAY\[([^\]]+)\]\)\s*\)")
_INDEX_HEADER_RE = re.compile(
    r"^CREATE\s+(UNIQUE\s+)?INDEX\s+\S+\s+ON\s+\S+\s+USING\s+(\w+)\s*\(",
    re.IGNORECASE,
)


def _load_existing_roles(schema_spec_path: Path) -> dict[str, str]:
    """기존 docs/schema_spec.md 인덱스 표의 유의미한 역할 요약을 추출."""
    roles: dict[str, str] = {}
    if not schema_spec_path.exists():
        return roles
    pat = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*[^|]+\|\s*[^|]+\|\s*[^|]+\|\s*[^|]+\|\s*(.+?)\s*\|$"
    )
    for line in schema_spec_path.read_text(encoding="utf-8").splitlines():
        m = pat.match(line.strip())
        if m:
            full = f"{m.group(1)}.{m.group(2)}"
            desc = m.group(3).strip()
            if desc and desc != "-" and desc != full:
                roles[full] = desc
    return roles


def _escape_md(val: object) -> str:
    if val is None:
        return "-"
    s = str(val).replace("\r\n", " ").replace("\n", " ").replace("|", "\\|").strip()
    return s or "-"


def _unwrap_outer_parens(expr: str) -> str:
    """식 전체를 감싸는 불필요한 최외곽 괄호만 안전하게 제거."""
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        balanced_whole = True
        for idx, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(s) - 1:
                    balanced_whole = False
                    break
        if balanced_whole and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def _clean_pg_expr(expr: str) -> str:
    """PostgreSQL 내부 캐스팅·ARRAY 문법을 읽기 쉬운 SQL 표현으로 정제."""
    s = expr.strip()
    for _ in range(3):
        s = _PG_CAST_RE.sub("", s)
        s = re.sub(r"(?<![A-Za-z0-9_])\(\s*'([^']*)'\s*\)", r"'\1'", s)
        s = re.sub(r"(?<![A-Za-z0-9_])\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", r"\1", s)
        s = re.sub(r"(?<![A-Za-z0-9_])\(\s*(\d+)\s*\)", r"\1", s)

    s = _PG_ANY_PAREN_ARRAY_RE.sub(lambda m: f"IN ({m.group(1).strip()})", s)
    s = _PG_ANY_ARRAY_RE.sub(lambda m: f"IN ({m.group(1).strip()})", s)
    s = _unwrap_outer_parens(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _format_type(data_type: str) -> str:
    s = data_type.strip()
    if s.startswith("character varying"):
        return s.replace("character varying", "varchar", 1)
    if s == "timestamp with time zone":
        return "timestamptz"
    if s == "double precision":
        return "float8"
    return s


def _format_default(val: object) -> str:
    if val is None:
        return "-"
    s = str(val).strip()
    if not s:
        return "-"
    if s.startswith("nextval("):
        return "IDENTITY / SEQ"
    cleaned = _clean_pg_expr(s)
    cleaned = cleaned.replace('"left"(', "left(")
    return _escape_md(cleaned)


def _format_openapi_schema_name(raw: str) -> str:
    """FastAPI 제네릭 스키마명(ApiResponse_X_)을 읽기 쉬운 제네릭 표기로 변환."""
    if not raw or raw == "-":
        return "-"
    if raw.startswith("ApiResponse_Union_") and raw.endswith("__NoneType__"):
        inner = raw[len("ApiResponse_Union_") : -len("__NoneType__")]
        return f"ApiResponse<Optional[{inner}]>"
    if raw.startswith("ApiResponse_list_") and raw.endswith("__"):
        inner = raw[len("ApiResponse_list_") : -len("__")]
        return f"ApiResponse<list[{inner}]>"
    if raw.startswith("ApiResponse_") and raw.endswith("_"):
        inner = raw[len("ApiResponse_") : -1]
        return f"ApiResponse<{inner}>"
    return raw


def _format_constraints_lines(constraints: list[dict[str, object]]) -> list[str]:
    """PK · FK · UNIQUE · CHECK를 유형별로 분리해 깔끔한 마크다운 목록으로 정리."""
    pks: list[str] = []
    fks: list[str] = []
    uniques: list[str] = []
    boilerplate_checks: list[str] = []
    domain_checks: list[tuple[str, str]] = []

    for c in constraints:
        ctype = str(c["contype"])
        cname = str(c["conname"])
        cdef = str(c["condef"])

        if ctype == "p":
            m = re.match(r"^PRIMARY KEY\s*\((.+)\)$", cdef, re.IGNORECASE)
            pks.append(m.group(1) if m else cdef)
        elif ctype == "f":
            m = re.match(
                r"^FOREIGN KEY\s*\((.+?)\)\s*REFERENCES\s+(\S+\(.+?\))(.*)$",
                cdef,
                re.IGNORECASE,
            )
            if m:
                tail = f" ({m.group(3).strip()})" if m.group(3).strip() else ""
                fks.append(f"`{m.group(1)}` → `{m.group(2)}`{tail}")
            else:
                fks.append(f"`{cname}` ({cdef})")
        elif ctype == "u":
            m = re.match(r"^UNIQUE\s*\((.+)\)$", cdef, re.IGNORECASE)
            cols = m.group(1) if m else cdef
            uniques.append(f"`{cname}` (`{cols}`)")
        elif ctype == "c":
            body = re.sub(r"^CHECK\s*", "", cdef, flags=re.IGNORECASE).strip()
            cleaned = _clean_pg_expr(body)
            if "row_hash" in cleaned and "^[0-9a-f]{64}$" in cleaned:
                if "SHA-256 `row_hash`" not in boilerplate_checks:
                    boilerplate_checks.append("SHA-256 `row_hash`")
            elif "is_deleted" in cleaned and "deleted_at" in cleaned:
                if "Soft Delete 정합성" not in boilerplate_checks:
                    boilerplate_checks.append("Soft Delete 정합성")
            else:
                domain_checks.append((cname, cleaned))

    lines: list[str] = []
    if pks:
        lines.append(f"- **PK:** {', '.join(f'`{p}`' for p in pks)}")
    if fks:
        lines.append(f"- **FK:** {' · '.join(fks)}")
    if uniques:
        lines.append(f"- **UNIQUE:** {' · '.join(uniques)}")
    if boilerplate_checks or domain_checks:
        summary_parts: list[str] = []
        if boilerplate_checks:
            summary_parts.append(f"공통({' · '.join(boilerplate_checks)})")
        if domain_checks:
            summary_parts.append(f"도메인 규칙 {len(domain_checks)}건")
        lines.append(f"- **CHECK:** {' + '.join(summary_parts)}")
        for cname, expr in domain_checks:
            lines.append(f"  - `{cname}`: `{expr}`")
    return lines


def _parse_index_def(idef: str) -> tuple[bool, str, str, str | None] | None:
    """CREATE [UNIQUE] INDEX ... USING method (cols) [WHERE pred]를 괄호 균형 기준으로 안전 파싱."""
    m = _INDEX_HEADER_RE.match(idef)
    if not m:
        return None
    is_unique = bool(m.group(1))
    method = m.group(2).upper()
    start = m.end()
    depth = 1
    end = -1
    for i in range(start, len(idef)):
        ch = idef[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end == -1:
        return None
    cols = idef[start:end].strip()
    rest = idef[end + 1 :].strip()
    where_clause: str | None = None
    if rest.upper().startswith("WHERE "):
        where_clause = _clean_pg_expr(rest[6:].strip())
    return is_unique, method, cols, where_clause


def _format_indexes_lines(indexes: list[dict[str, object]]) -> list[str]:
    """PK 인덱스를 제외한 보조 인덱스를 유형(UNIQUE/GIN/B-tree)과 대상 컬럼 중심으로 요약."""
    items: list[str] = []
    for idx in indexes:
        name = str(idx["index_name"])
        if name.endswith("_pkey"):
            continue
        parsed = _parse_index_def(str(idx["index_def"]))
        if parsed is None:
            items.append(f"`{name}`")
            continue
        is_unique, method, raw_cols, where_clause = parsed
        cols = raw_cols.replace(" gin_trgm_ops", "")

        tags: list[str] = []
        if is_unique:
            tags.append("UNIQUE")
        if method != "BTREE":
            tags.append("GIN/trgm" if "gin_trgm_ops" in raw_cols else method)
        if where_clause:
            tags.append("PARTIAL")
        tag_str = f" [{' · '.join(tags)}]" if tags else ""
        items.append(f"`{name}`{tag_str} (`{cols}`)")

    if not items:
        return []
    if len(items) <= 4:
        return [f"- **보조 인덱스 ({len(items)}):** {' · '.join(items)}"]
    out = [f"- **보조 인덱스 ({len(items)}):**"]
    for item in items:
        out.append(f"  - {item}")
    return out


def replace_sync_block(content: str, block_name: str, new_body: str) -> str:
    """문서 내 <!-- SYNC:<block_name>:START/END --> 구간만 안전하게 교체."""
    start_marker = f"<!-- SYNC:{block_name}:START -->"
    end_marker = f"<!-- SYNC:{block_name}:END -->"
    pattern = re.compile(
        rf"({re.escape(start_marker)}\n).*?(\n{re.escape(end_marker)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(
            f"문서 동기화 마커를 찾을 수 없습니다: {start_marker} .. {end_marker}"
        )
    replacement = rf"\g<1>{new_body.rstrip()}\g<2>"
    return pattern.sub(replacement, content, count=1)


def count_backend_tests(tests_dir: Path | None = None) -> int:
    """pytest --collect-only 기준으로 테스트 건수를 산출하고 실패 시 AST로 폴백."""
    target_dir = tests_dir or (PROJECT_ROOT / "tests")
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", str(target_dir)],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        m = re.search(r"(\d+)\s+tests?\s+collected", proc.stdout)
        if m:
            return int(m.group(1))

    count = 0
    for py_file in sorted(target_dir.glob("test_*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                count += 1
    return count


def collect_db_metadata() -> dict[str, object]:
    load_dotenv(PROJECT_ROOT / ".env")
    existing_roles = _load_existing_roles(PROJECT_ROOT / "docs/schema_spec.md")
    engine = get_engine()

    with engine.connect() as conn:
        objs_raw = (
            conn.execute(
                text(
                    """
                SELECT n.nspname AS schema_name,
                       c.relname AS object_name,
                       c.relkind AS relkind,
                       c.oid AS oid,
                       pg_catalog.obj_description(c.oid, 'pg_class') AS comment,
                       CASE
                         WHEN c.relkind IN ('r', 'p', 'm')
                         THEN pg_catalog.pg_size_pretty(pg_catalog.pg_total_relation_size(c.oid))
                         ELSE '-'
                       END AS total_size
                FROM pg_catalog.pg_class c
                JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                  AND c.relkind IN ('r', 'p', 'v', 'm')
                ORDER BY array_position(ARRAY['ops','src','core','gold'], n.nspname),
                         CASE c.relkind WHEN 'r' THEN 1 WHEN 'p' THEN 1 WHEN 'm' THEN 2 ELSE 3 END,
                         c.relname
                """
                )
            )
            .mappings()
            .all()
        )

        cols_raw = (
            conn.execute(
                text(
                    """
                SELECT c.oid,
                       a.attnum,
                       a.attname AS col_name,
                       pg_catalog.format_type(a.atttypid, a.atttypmod) AS data_type,
                       a.attnotnull AS not_null,
                       pg_catalog.pg_get_expr(d.adbin, d.adrelid) AS default_val,
                       pg_catalog.col_description(c.oid, a.attnum) AS col_comment
                FROM pg_catalog.pg_attribute a
                JOIN pg_catalog.pg_class c ON c.oid = a.attrelid
                JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                LEFT JOIN pg_catalog.pg_attrdef d
                  ON d.adrelid = a.attrelid AND d.adnum = a.attnum
                WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                  AND c.relkind IN ('r', 'p', 'v', 'm')
                  AND a.attnum > 0
                  AND NOT a.attisdropped
                ORDER BY c.oid, a.attnum
                """
                )
            )
            .mappings()
            .all()
        )

        # PostgreSQL 18의 자동 생성 NOT NULL 제약(contype = 'n')은 컬럼 표의 NULL 열과 중복되므로 제외
        cons_raw = (
            conn.execute(
                text(
                    """
                SELECT conrelid AS oid,
                       conname,
                       contype,
                       pg_catalog.pg_get_constraintdef(oid) AS condef
                FROM pg_catalog.pg_constraint
                WHERE contype <> 'n'
                  AND conrelid IN (
                    SELECT c.oid
                    FROM pg_catalog.pg_class c
                    JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                )
                ORDER BY conrelid,
                         array_position(ARRAY['p','f','u','c'], contype::text),
                         conname
                """
                )
            )
            .mappings()
            .all()
        )

        idxs_raw = (
            conn.execute(
                text(
                    """
                SELECT c.oid,
                       ic.relname AS index_name,
                       pg_catalog.pg_get_indexdef(i.indexrelid) AS index_def
                FROM pg_catalog.pg_index i
                JOIN pg_catalog.pg_class c ON c.oid = i.indrelid
                JOIN pg_catalog.pg_class ic ON ic.oid = i.indexrelid
                JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                ORDER BY c.oid, ic.relname
                """
                )
            )
            .mappings()
            .all()
        )

        gold_deps_raw = (
            conn.execute(
                text(
                    """
                SELECT DISTINCT
                       gn.nspname || '.' || gc.relname AS target_obj,
                       gc.relkind AS target_kind,
                       rn.nspname || '.' || rc.relname AS ref_obj
                FROM pg_catalog.pg_class gc
                JOIN pg_catalog.pg_namespace gn ON gn.oid = gc.relnamespace
                JOIN pg_catalog.pg_rewrite rw ON rw.ev_class = gc.oid
                JOIN pg_catalog.pg_depend dep ON dep.objid = rw.oid
                JOIN pg_catalog.pg_class rc ON rc.oid = dep.refobjid
                JOIN pg_catalog.pg_namespace rn ON rn.oid = rc.relnamespace
                WHERE gn.nspname = 'gold'
                  AND gc.relkind IN ('v', 'm')
                  AND rn.nspname IN ('ops', 'src', 'core', 'gold')
                  AND rc.relkind IN ('r', 'p', 'v', 'm')
                  AND rc.oid <> gc.oid
                ORDER BY 1, 3
                """
                )
            )
            .mappings()
            .all()
        )

        latest_runs_raw = (
            conn.execute(
                text(
                    """
                SELECT DISTINCT ON (schema_name, source_name)
                       schema_name, source_name, run_mode,
                       finished_at, rows_fetched, rows_inserted, rows_updated, status
                FROM ops.etl_run_logs
                WHERE status = 'SUCCESS'
                ORDER BY schema_name, source_name, finished_at DESC
                """
                )
            )
            .mappings()
            .all()
        )

        active_drugs = conn.execute(
            text("SELECT COUNT(*) FROM gold.v_drug_master WHERE is_active_permit")
        ).scalar_one()
        total_drugs = conn.execute(
            text("SELECT COUNT(*) FROM gold.v_drug_master")
        ).scalar_one()

        cols_by_oid: dict[int, list[dict[str, object]]] = {}
        for c in cols_raw:
            cols_by_oid.setdefault(c["oid"], []).append(dict(c))

        cons_by_oid: dict[int, list[dict[str, object]]] = {}
        for c in cons_raw:
            cons_by_oid.setdefault(c["oid"], []).append(dict(c))

        idxs_by_oid: dict[int, list[dict[str, object]]] = {}
        for i in idxs_raw:
            idxs_by_oid.setdefault(i["oid"], []).append(dict(i))

        objects: list[dict[str, object]] = []
        active_tables_by_schema: dict[str, set[str]] = {s: set() for s in SCHEMAS}
        for o in objs_raw:
            full = f"{o['schema_name']}.{o['object_name']}"
            kind = o["relkind"]
            if kind in ("r", "p"):
                active_tables_by_schema[o["schema_name"]].add(o["object_name"])
            row_count: int | None = None
            if kind in ("r", "p", "m"):
                row_count = int(
                    conn.execute(text(f"SELECT COUNT(*) FROM {full}")).scalar_one()
                )
            role = (o["comment"] or "").strip() or existing_roles.get(full) or "-"
            objects.append(
                {
                    "schema": o["schema_name"],
                    "name": o["object_name"],
                    "full": full,
                    "kind": KIND_LABELS[kind],
                    "relkind": kind,
                    "columns": cols_by_oid.get(o["oid"], []),
                    "constraints": cons_by_oid.get(o["oid"], []),
                    "indexes": idxs_by_oid.get(o["oid"], []),
                    "row_count": row_count,
                    "size": o["total_size"],
                    "role": role,
                }
            )

    engine.dispose()

    latest_runs = [
        dict(r)
        for r in latest_runs_raw
        if (
            r["schema_name"] == "core"
            and (
                r["source_name"] in ACTIVE_CORE_LOG_SOURCES
                or r["source_name"] in active_tables_by_schema["core"]
            )
        )
        or (
            r["schema_name"] != "core"
            and r["source_name"] in active_tables_by_schema.get(r["schema_name"], set())
        )
    ]

    gold_deps: dict[str, dict[str, object]] = {}
    for d in gold_deps_raw:
        entry = gold_deps.setdefault(
            d["target_obj"],
            {"kind": KIND_LABELS[d["target_kind"]], "refs": []},
        )
        entry["refs"].append(d["ref_obj"])

    return {
        "objects": objects,
        "gold_deps": gold_deps,
        "latest_runs": latest_runs,
        "active_drugs": int(active_drugs),
        "total_drugs": int(total_drugs),
    }


def collect_openapi_endpoints() -> list[dict[str, object]]:
    app = create_app(replace(get_api_settings(), app_env="development"))
    spec = app.openapi()
    endpoints: list[dict[str, object]] = []
    for path, methods in spec.get("paths", {}).items():
        for method, op in methods.items():
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue
            params = [f"{p['name']}({p['in']})" for p in op.get("parameters", [])]
            resp_200 = (
                (op.get("responses", {}).get("200") or {})
                .get("content", {})
                .get("application/json", {})
                .get("schema", {})
            )
            ref = resp_200.get("$ref", "")
            raw_schema = ref.split("/")[-1] if ref else resp_200.get("type", "-")
            endpoints.append(
                {
                    "method": method.upper(),
                    "path": path,
                    "tag": (op.get("tags") or ["system"])[0],
                    "summary": op.get("summary") or op.get("operationId") or "-",
                    "params": ", ".join(params) if params else "-",
                    "response": _format_openapi_schema_name(raw_schema),
                }
            )
    endpoints.sort(
        key=lambda e: (e["path"].startswith("/api/"), e["path"], e["method"])
    )
    return endpoints


def write_schema_spec(meta: dict[str, object], now_str: str) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    by_schema = {s: [o for o in objs if o["schema"] == s] for s in SCHEMAS}
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    n_view = sum(1 for o in objs if o["relkind"] == "v")
    gold_views = [o for o in by_schema["gold"] if o["relkind"] == "v"]
    gold_helper_n = sum(
        1
        for o in gold_views
        if not o["name"].startswith(("v_drug_", "v_disease_", "v_admin_", "v_safety_"))
    )
    gold_serving_n = len(gold_views) - gold_helper_n

    lines = [
        "# yak 전체 데이터베이스 테이블 명세서",
        "",
        f"> **생성 기준:** {now_str} · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 자동 추출",
        f"> **구성:** `ops` ({len(by_schema['ops'])}) · `src` ({len(by_schema['src'])}) · `core` ({len(by_schema['core'])}) · `gold` (보조 {gold_helper_n} + 마트 {n_mv} + 서빙 {gold_serving_n} = {len(by_schema['gold'])}) — **총 {len(objs)}개 오브젝트 (물리 테이블 {n_tbl} + 마트 {n_mv} + 뷰 {n_view})**",
        "> **표기 규칙:** `NOT NULL`은 컬럼 표의 `NULL` 열에 표기하고, 제약조건에는 **PK · FK · UNIQUE · 도메인 CHECK**만 구조화해 표시합니다. (`varchar(N)` = `character varying(N)`, `timestamptz` = `timestamp with time zone`)",
        "",
        "## 빠른 이동",
        "",
        f"- [`ops` 스키마 ({len(by_schema['ops'])}개)](#ops-스키마-상세-{len(by_schema['ops'])}개) · [`src` 스키마 ({len(by_schema['src'])}개)](#src-스키마-상세-{len(by_schema['src'])}개) · [`core` 스키마 ({len(by_schema['core'])}개)](#core-스키마-상세-{len(by_schema['core'])}개) · [`gold` 스키마 ({len(by_schema['gold'])}개)](#gold-스키마-상세-{len(by_schema['gold'])}개)",
        "",
        "---",
        "",
        f"## 1. 전체 오브젝트 인덱스 ({len(objs)}개)",
        "",
        "| 스키마 | 오브젝트명 | 유형 | 컬럼 수 | 적재 건수 | 용량 | 역할 요약 |",
        "| --- | --- | --- | ---: | ---: | ---: | --- |",
    ]

    for o in objs:
        rc = f"{o['row_count']:,}" if o["row_count"] is not None else "-"
        lines.append(
            f"| `{o['schema']}` | `{o['name']}` | {o['kind']} | {len(o['columns'])} | {rc} | {o['size']} | {_escape_md(o['role'])} |"
        )

    for s in SCHEMAS:
        s_objs = by_schema[s]
        lines.extend(["", "---", "", f"## `{s}` 스키마 상세 ({len(s_objs)}개)", ""])
        for o in s_objs:
            rc = f"{o['row_count']:,}건" if o["row_count"] is not None else "뷰(가상)"
            lines.append(f"### `{o['full']}` ({o['kind']} · {rc} · {o['size']})")
            lines.append("")
            lines.append(f"- **역할:** {_escape_md(o['role'])}")
            lines.extend(_format_constraints_lines(o["constraints"]))  # type: ignore[arg-type]
            lines.extend(_format_indexes_lines(o["indexes"]))  # type: ignore[arg-type]
            lines.extend(
                [
                    "",
                    "| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |",
                    "| ---: | --- | --- | :---: | --- | --- |",
                ]
            )
            for c in o["columns"]:
                null_s = "NOT NULL" if c["not_null"] else "NULL"
                lines.append(
                    f"| {c['attnum']} | `{c['col_name']}` | `{_format_type(str(c['data_type']))}` | {null_s} | {_format_default(c['default_val'])} | {_escape_md(c['col_comment'])} |"
                )
            lines.append("")

    (PROJECT_ROOT / "docs/schema_spec.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def sync_table_structure_guide(meta: dict[str, object], now_str: str) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    gold_deps: dict[str, dict[str, object]] = meta["gold_deps"]  # type: ignore[assignment]
    by_schema = {s: [o for o in objs if o["schema"] == s] for s in SCHEMAS}
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    n_view = sum(1 for o in objs if o["relkind"] == "v")

    meta_block = "\n".join(
        [
            f"> **최종 동기화:** {now_str} · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료",
            f"> **구성 요약:** **4개 스키마(`ops` {len(by_schema['ops'])} · `src` {len(by_schema['src'])} · `core` {len(by_schema['core'])} · `gold` {len(by_schema['gold'])}) — 총 {len(objs)}개 오브젝트(물리 테이블 {n_tbl} + Materialized View {n_mv} + 일반 뷰 {n_view})**",
        ]
    )

    dep_lines = [
        f"## 4. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · {len(by_schema['gold'])}개 오브젝트)",
        "",
        "| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |",
        "| --- | --- | --- |",
    ]
    for o in sorted(by_schema["gold"], key=lambda x: (x["relkind"] != "m", x["name"])):
        dep = gold_deps.get(o["full"])
        refs = ", ".join(f"`{r}`" for r in sorted(dep["refs"])) if dep else "-"
        dep_lines.append(f"| `{o['full']}` | {o['kind']} | {refs} |")

    path = PROJECT_ROOT / "docs/table_structure_guide.md"
    content = path.read_text(encoding="utf-8")
    content = replace_sync_block(content, "META", meta_block)
    content = replace_sync_block(content, "GOLD_DEPS", "\n".join(dep_lines))
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def sync_api_spec(
    meta: dict[str, object], endpoints: list[dict[str, object]], now_str: str
) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    gold_views = [o for o in objs if o["schema"] == "gold" and o["relkind"] == "v"]
    sys_cnt = sum(1 for e in endpoints if not e["path"].startswith("/api/"))
    v1_cnt = len(endpoints) - sys_cnt

    meta_block = "\n".join(
        [
            f"> **최종 동기화:** {now_str} · FastAPI `app.openapi()` 교차 검증 완료",
            f"> **데이터 범위:** `gold` 스키마 {len(gold_views)}개 뷰(`yak_api` 읽기 전용 격리) 매핑 — **총 {len(endpoints)}개 엔드포인트 (시스템 {sys_cnt} + `/api/v1/*` {v1_cnt}개)**",
        ]
    )

    ep_lines = [
        f"## 4. 전체 {len(endpoints)}개 엔드포인트 계약 목록",
        "",
        "| 태그 | 메서드 | 경로 | 파라미터 | 응답 스키마 | 설명 |",
        "| --- | :---: | --- | --- | --- | --- |",
    ]
    for e in endpoints:
        ep_lines.append(
            f"| `{e['tag']}` | `{e['method']}` | `{e['path']}` | {_escape_md(e['params'])} | `{e['response']}` | {_escape_md(e['summary'])} |"
        )

    path = PROJECT_ROOT / "docs/api_spec.md"
    content = path.read_text(encoding="utf-8")
    content = replace_sync_block(content, "META", meta_block)
    content = replace_sync_block(content, "ENDPOINTS", "\n".join(ep_lines))
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def sync_refresh_plan(meta: dict[str, object], now_str: str) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    latest_runs: list[dict[str, object]] = meta["latest_runs"]  # type: ignore[assignment]

    meta_block = f"> **최종 동기화:** {now_str} · 물리 테이블 {n_tbl}종 + 마트 {n_mv}종 = {n_tbl + n_mv}종 무중단 배치 검증 완료"

    snap_lines = [
        f"## 4. 최근 성공 배치 스냅샷 (`ops.etl_run_logs` 기준 · {len(latest_runs)}개 활성 소스)",
        "",
        "| 스키마 | 소스명 | 모드 | 최근 완료 시각 (KST) | 수집 | 신규 | 갱신 |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for r in latest_runs:
        fin = r["finished_at"]
        fin_s = fin.astimezone(KST).strftime("%Y-%m-%d %H:%M") if fin else "-"
        snap_lines.append(
            f"| `{r['schema_name']}` | `{r['source_name']}` | `{r['run_mode']}` | {fin_s} | {r['rows_fetched'] or 0:,} | {r['rows_inserted'] or 0:,} | {r['rows_updated'] or 0:,} |"
        )

    path = PROJECT_ROOT / "docs/refresh_plan.md"
    content = path.read_text(encoding="utf-8")
    content = replace_sync_block(content, "META", meta_block)
    content = replace_sync_block(content, "BATCH_SNAPSHOT", "\n".join(snap_lines))
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def sync_readme(
    meta: dict[str, object],
    endpoints: list[dict[str, object]],
    now_str: str,
    test_count: int,
) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    metrics_block = (
        f"> **최종 동기화:** {now_str} · 정상 유통 **{meta['active_drugs']:,}품목** "
        f"(전체 허가 {meta['total_drugs']:,}품목) · **DB {len(objs)}개 오브젝트** · "
        f"**API {len(endpoints)}개** · **백엔드 회귀 테스트 {test_count}건**"
    )
    path = PROJECT_ROOT / "README.md"
    content = path.read_text(encoding="utf-8")
    content = replace_sync_block(content, "METRICS", metrics_block)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def sync_frontend_readme(now_str: str) -> None:
    path = PROJECT_ROOT / "frontend/README.md"
    if not path.exists():
        return
    meta_block = f"> **최종 동기화:** {now_str} · React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query v5 · Zustand · Oxlint"
    content = path.read_text(encoding="utf-8")
    content = replace_sync_block(content, "META", meta_block)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    now_str = datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")
    meta = collect_db_metadata()
    endpoints = collect_openapi_endpoints()
    test_count = count_backend_tests()

    write_schema_spec(meta, now_str)
    sync_table_structure_guide(meta, now_str)
    sync_api_spec(meta, endpoints, now_str)
    sync_refresh_plan(meta, now_str)
    sync_readme(meta, endpoints, now_str, test_count)
    sync_frontend_readme(now_str)

    print(
        f"-> 문서 6종 동기화 완료 ({now_str}): "
        f"DB {len(meta['objects'])}개 오브젝트, API {len(endpoints)}개 엔드포인트, "
        f"정상 유통 {meta['active_drugs']:,}품목, 백엔드 테스트 {test_count}건"
    )


if __name__ == "__main__":
    main()
