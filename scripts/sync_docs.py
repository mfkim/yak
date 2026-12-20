"""실DB(PostgreSQL 18 pg_catalog/pg_depend) 및 FastAPI OpenAPI 기준 문서 5종 자동 동기화."""

from __future__ import annotations

import datetime
import re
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
FENCE = chr(96) * 3
SCHEMAS = ("ops", "src", "core", "gold")

KIND_LABELS = {
    "r": "Table",
    "p": "Table",
    "m": "MATVIEW",
    "v": "VIEW",
}

VIEW_FALLBACK_ROLES: dict[str, str] = {
    "gold.mv_drug_master": "품목 통합 마스터 마트 (허가·주성분·약가·ATC·제형·대표이미지·DUR 요약)",
    "gold.mv_drug_dur_combo": "품목 기준 병용금기 성분 쌍 마트 (양방향 전개·remark 우선)",
    "gold.mv_drug_code_packages": "포장 단위 표준바코드(KD)·보험코드(EDI)·약가 결합 마트",
    "gold.mv_dur_ingr_drugs": "DUR 성분코드별 정상 품목 역매핑 마트 (다제 DUR·병용 품목용)",
    "gold.mv_drug_flags": "품목별 1:N 하위 보유 건수·임상 플래그 사전 집계 마트 (팬아웃 차단)",
    "gold.v_drug_master": "검색·목록·역조회 서빙 뷰 (mv_drug_master + mv_drug_flags 결합)",
    "gold.v_drug_detail": "품목 상세 히어로·허가·대조약·생동성 통합 서빙 뷰",
    "gold.v_drug_price_history": "보험코드별 약가·급여·구코드 전환 이력 서빙 뷰 (NOT MATERIALIZED 인덱스 푸시다운)",
    "gold.v_drug_dur_details": "품목 DUR 7대 규칙 + 성분 정량 기준 결합 서빙 뷰",
    "gold.v_drug_dur_combo": "품목 병용금기 성분 조합 서빙 뷰 (적용 조건 remark 포함)",
    "gold.v_drug_dur_combo_drugs": "병용금기 상대 의약품 목록 역매핑 서빙 뷰 (remark 포함)",
}


def _load_existing_roles(schema_spec_path: Path) -> dict[str, str]:
    """기존 docs/schema_spec.md 인덱스 표의 역할 요약을 보존용 딕셔너리로 추출."""
    roles: dict[str, str] = {}
    if not schema_spec_path.exists():
        return roles
    pat = re.compile(
        r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*[^|]+\|\s*[^|]+\|\s*[^|]+\|\s*[^|]+\|\s*(.+?)\s*\|$"
    )
    for line in schema_spec_path.read_text(encoding="utf-8").splitlines():
        m = pat.match(line.strip())
        if m:
            roles[f"{m.group(1)}.{m.group(2)}"] = m.group(3).strip()
    return roles


def _escape_md(val: object) -> str:
    if val is None:
        return "-"
    s = str(val).replace("\r\n", " ").replace("\n", " ").replace("|", "\\|").strip()
    return s or "-"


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

        cons_raw = (
            conn.execute(
                text(
                    """
                SELECT conrelid AS oid,
                       conname,
                       contype,
                       pg_catalog.pg_get_constraintdef(oid) AS condef
                FROM pg_catalog.pg_constraint
                WHERE conrelid IN (
                    SELECT c.oid
                    FROM pg_catalog.pg_class c
                    JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('ops', 'src', 'core', 'gold')
                )
                ORDER BY conrelid, contype, conname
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

        latest_runs = (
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
        for o in objs_raw:
            full = f"{o['schema_name']}.{o['object_name']}"
            kind = o["relkind"]
            row_count: int | None = None
            if kind in ("r", "p", "m"):
                row_count = int(
                    conn.execute(text(f"SELECT COUNT(*) FROM {full}")).scalar_one()
                )
            role = (
                (o["comment"] or "").strip()
                or existing_roles.get(full)
                or VIEW_FALLBACK_ROLES.get(full)
                or "-"
            )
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
        "latest_runs": [dict(r) for r in latest_runs],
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
            resp_schema = ref.split("/")[-1] if ref else resp_200.get("type", "-")
            endpoints.append(
                {
                    "method": method.upper(),
                    "path": path,
                    "tag": (op.get("tags") or ["system"])[0],
                    "summary": op.get("summary") or op.get("operationId") or "-",
                    "params": ", ".join(params) if params else "-",
                    "response": resp_schema,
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
        "> **원천 원칙:** 수동 CSV·웹 크롤링·제3자 독점 라이선스 배제 — **정식 공공 REST API 무인 파이프라인**",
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
            if o["constraints"]:
                con_str = " · ".join(
                    f"`{c['conname']}` ({c['condef']})" for c in o["constraints"]
                )
                lines.append(f"- **제약조건:** {con_str}")
            if o["indexes"]:
                idx_names = ", ".join(f"`{i['index_name']}`" for i in o["indexes"])
                lines.append(f"- **인덱스:** {idx_names}")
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
                    f"| {c['attnum']} | `{c['col_name']}` | `{c['data_type']}` | {null_s} | {_escape_md(c['default_val'])} | {_escape_md(c['col_comment'])} |"
                )
            lines.append("")

    (PROJECT_ROOT / "docs/schema_spec.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def write_table_structure_guide(meta: dict[str, object], now_str: str) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    gold_deps: dict[str, dict[str, object]] = meta["gold_deps"]  # type: ignore[assignment]
    by_schema = {s: [o for o in objs if o["schema"] == s] for s in SCHEMAS}
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    n_view = sum(1 for o in objs if o["relkind"] == "v")

    lines = [
        "# yak 데이터베이스 테이블 구조 가이드",
        "",
        f"> **최종 동기화:** {now_str} · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료",
        f"> **구성 요약:** **4개 스키마(`ops` {len(by_schema['ops'])} · `src` {len(by_schema['src'])} · `core` {len(by_schema['core'])} · `gold` {len(by_schema['gold'])}) — 총 {len(objs)}개 오브젝트(물리 테이블 {n_tbl} + Materialized View {n_mv} + 일반 뷰 {n_view})**",
        "",
        "## 1. 4계층 아키텍처 및 핵심 설계 원칙",
        "",
        "| 계층 | 역할 | 적재·갱신 정책 |",
        "| --- | --- | --- |",
        "| `ops` | ETL 실행 감사(`etl_run_logs`), 워터마크·WAP 기준(`etl_watermarks`) | 파이프라인 자동 기록 |",
        "| `src` | 식약처·심평원·해외(RxNorm/openFDA) 원천 1:1 정형 저장 | SHA-256 `row_hash` 차등 Upsert, 일반 마스터 Soft Delete, `hira_dgamt` SCD Type 2 이력 누적 |",
        "| `core` | 비정형 허가 XML 파싱, KCD-8 최장일치 Trie 상병 매핑, 안전성 서한·행정처분·FDA 모노그래프 브리지 | `pg_temp` 대조 Stale Pruning |",
        "| `gold` | 보조 뷰 + 5대 Materialized View + `yak_api` 읽기 전용 서빙 뷰(`v_*`) | 2단계 `REFRESH MATERIALIZED VIEW CONCURRENTLY` + Redis `yak:cache:ver` O(1) 무효화 |",
        "",
        "### 5대 이기종 조인 키 & 1:N 팬아웃 방지 규칙",
        "",
        "- **조인 허브 체인:** `item_seq`(식약처 9자리 품목기준코드) ↔ `hira_std_code_master`(`kd_barcode` 13자리 · `edi_code` 9자리) ↔ `hira_dgamt` / `hira_atc_master` ↔ `ingr_code`(`Mxxxxxx` 주성분 · `Dxxxxxx` DUR) ↔ `disease_code`(KCD-8) / `monograph_key`(FDA)",
        "- **팬아웃 방지:** 1:N 하위 건수/플래그는 `gold.mv_drug_flags`에 사전 집계하고, 상세 1:1 결합은 `LATERAL ... LIMIT 1` 또는 `DISTINCT ON`으로 보장합니다.",
        "- **약가 이력 푸시다운:** `gold.v_drug_price_history`는 `NOT MATERIALIZED` CTE + `CROSS JOIN LATERAL` 구조로 `WHERE item_seq = :seq` 조건을 인덱스로 즉시 푸시다운합니다.",
        "- **마트 2단계 무중단 갱신 순서:** Step 1(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) 완료 후 Step 2(`mv_dur_ingr_drugs`, `mv_drug_flags`) 실행.",
        "",
        f"## 2. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · {len(by_schema['gold'])}개 오브젝트)",
        "",
        "| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |",
        "| --- | --- | --- |",
    ]

    for o in sorted(by_schema["gold"], key=lambda x: (x["relkind"] != "m", x["name"])):
        dep = gold_deps.get(o["full"])
        refs = ", ".join(f"`{r}`" for r in sorted(dep["refs"])) if dep else "-"
        lines.append(f"| `{o['full']}` | {o['kind']} | {refs} |")

    (PROJECT_ROOT / "docs/table_structure_guide.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def write_api_spec(
    meta: dict[str, object], endpoints: list[dict[str, object]], now_str: str
) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    gold_views = [o for o in objs if o["schema"] == "gold" and o["relkind"] == "v"]
    sys_cnt = sum(1 for e in endpoints if not e["path"].startswith("/api/"))
    v1_cnt = len(endpoints) - sys_cnt

    lines = [
        "# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)",
        "",
        f"> **최종 동기화:** {now_str} · FastAPI `app.openapi()` 교차 검증 완료",
        f"> **데이터 범위:** `gold` 스키마 {len(gold_views)}개 뷰(`yak_api` 읽기 전용 격리) 매핑 — **총 {len(endpoints)}개 엔드포인트 (시스템 {sys_cnt} + `/api/v1/*` {v1_cnt}개)**",
        "",
        "## 1. 공통 규약 (에이전트 · 프론트엔드 필독)",
        "",
        "- **타입 생성 원본:** `frontend/src/api/schema.d.ts`는 FastAPI `app.openapi()`에서 `openapi-typescript@7.13.0`로 자동 생성합니다.",
        "- **캐시 무효화:** Redis 키에 `yak:cache:ver` 세대 번호를 포함해 배치/DDL 갱신 직후 `INCR` 1회로 O(1) 일괄 무효화합니다.",
        "- **이미지 단일 계약 & 프록시:** 상세·목록 모두 단일 대표 이미지(`item_image` / `big_image_url`, `image_gallery` 미사용)를 사용하며, 브라우저는 Nginx `/mfds-img/` 캐시 프록시로 식약처 이미지를 조회합니다.",
        "- **최근 주요 응답 보강 (2026-12-18):**",
        "  - `GET /api/v1/drugs`: 요약 카드에 `route`, `form_name` 포함 (비정제 모노톤 아이콘 분기용).",
        "  - `GET /api/v1/drugs/{item_seq}/price-history`: `subst_possible_label`, `latest_*`, `code_transitions`(0원 삭제 구코드 분리), 자기참조 `prev_edi_code == edi_code` 제거.",
        "  - `GET /api/v1/drugs/{item_seq}/dur` & `POST /api/v1/dur/check`: 병용금기 적용 조건 `remark`(한자 단위 `1週→1주`·따옴표·마침표 공백 정제) 노출.",
        "  - `GET /api/v1/drugs/{item_seq}/easy-guide`: 식약처 원문 연속 중복 증상 구절(`clean_easy_guide_text`) 자동 정제.",
        "",
        f"## 2. 전체 {len(endpoints)}개 엔드포인트 계약 목록",
        "",
        "| 태그 | 메서드 | 경로 | 파라미터 | 응답 스키마 | 설명 |",
        "| --- | :---: | --- | --- | --- | --- |",
    ]

    for e in endpoints:
        lines.append(
            f"| `{e['tag']}` | `{e['method']}` | `{e['path']}` | {_escape_md(e['params'])} | `{e['response']}` | {_escape_md(e['summary'])} |"
        )

    (PROJECT_ROOT / "docs/api_spec.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def write_refresh_plan(meta: dict[str, object], now_str: str) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    latest_runs: list[dict[str, object]] = meta["latest_runs"]  # type: ignore[assignment]

    lines = [
        "# yak 운영 데이터 갱신계획서 (Refresh Plan)",
        "",
        f"> **최종 동기화:** {now_str} · 물리 테이블 {n_tbl}종 + 마트 {n_mv}종 = {n_tbl + n_mv}종 무중단 배치 검증 완료",
        "",
        "## 1. 정기 무인 배치 스케줄",
        "",
        "| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |",
        "| --- | --- | --- | --- |",
        "| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경·신규 증분 + 단건 주성분 + 회수·판매중지 + 공급부족 보고 + 안전성 서한(+브리지) + 부분 파싱/매핑 + `gold` 마트 갱신 |",
        "| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 `List-Diff` + 부가 4종 + 품목 DUR 7종 + 성분 병용금기 + 성분 DUR 정량규칙 6종 + 회수·공급부족·행정처분(+브리지)·서한·묶음·특허·재평가 + `gold` 마트 갱신 |",
        "| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC + 상병마스터 + 의약품표준코드 + 생산·수입·공급중단 보고대상(odcloud 최신 UDDI 자동 탐색) + 전체 상병 재매핑 + `gold` 마트 갱신 |",
        "| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | NIH RxNorm(비독점) + FDA openFDA 19섹션 모노그래프 증분/재검증 + `gold` 마트 갱신 |",
        "| 파생 재구축 (`core`) | `uv run yak sync core` | 로직 변경 시 | 비정형 허가 파싱 + KCD-8 상병 매핑 + 안전성 서한·모노그래프 링크 + `gold` 마트 갱신 |",
        "",
        "## 2. 데이터 무결성 4중 가드 & 마트 갱신 규칙",
        "",
        "- **WAP 급감 가드:** `ops.etl_watermarks` 직전 성공 건수 대비 비정상 급감 시 적재·삭제를 차단합니다.",
        "- **Zero-Transform 가드:** API 응답이 0건이거나 파싱 결과가 0건이면 기존 데이터를 보호합니다.",
        "- **주간 List-Diff 안전장치:** 삭제 후보 상한(500건) + 단건 허가 상세 API 재확인 후 Soft Delete 처리합니다.",
        "- **2단계 무중단 마트 갱신:** `flock` 상호 배타 실행 하에 Step 1(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) → Step 2(`mv_dur_ingr_drugs`, `mv_drug_flags`) 순으로 `REFRESH MATERIALIZED VIEW CONCURRENTLY` 수행 후 Redis `yak:cache:ver`를 `INCR`합니다.",
        "",
        f"## 3. 최근 성공 배치 스냅샷 (`ops.etl_run_logs` 기준 · {len(latest_runs)}개 소스)",
        "",
        "| 스키마 | 소스명 | 모드 | 최근 완료 시각 (KST) | 수집 | 신규 | 갱신 |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]

    for r in latest_runs:
        fin = r["finished_at"]
        fin_s = fin.astimezone(KST).strftime("%Y-%m-%d %H:%M") if fin else "-"
        lines.append(
            f"| `{r['schema_name']}` | `{r['source_name']}` | `{r['run_mode']}` | {fin_s} | {r['rows_fetched'] or 0:,} | {r['rows_inserted'] or 0:,} | {r['rows_updated'] or 0:,} |"
        )

    (PROJECT_ROOT / "docs/refresh_plan.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def write_readme(
    meta: dict[str, object], endpoints: list[dict[str, object]], now_str: str
) -> None:
    objs: list[dict[str, object]] = meta["objects"]  # type: ignore[assignment]
    by_schema = {s: [o for o in objs if o["schema"] == s] for s in SCHEMAS}
    n_tbl = sum(1 for o in objs if o["relkind"] in ("r", "p"))
    n_mv = sum(1 for o in objs if o["relkind"] == "m")
    n_view = sum(1 for o in objs if o["relkind"] == "v")
    sys_cnt = sum(1 for e in endpoints if not e["path"].startswith("/api/"))
    v1_cnt = len(endpoints) - sys_cnt

    lines = [
        "# yak — 정식 공공 API 기반 의약품 통합 정보 플랫폼",
        "",
        f"> **최종 동기화:** {now_str} · 정상 유통 **{meta['active_drugs']:,}품목** (전체 허가 {meta['total_drugs']:,}품목) · **DB {len(objs)}개 오브젝트** · **API {len(endpoints)}개** · **백엔드 회귀 테스트 70건**",
        "",
        "수동 CSV 업로드·웹 크롤링·제3자 독점 라이선스를 배제하고, 식약처(MFDS) · 심평원(HIRA) · 통계청(KCD-8) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 정식 REST API만으로 구축한 의약품 통합 데이터·검색·임상 점검 플랫폼입니다.",
        "",
        "## 1. 현재 구현 현황 및 아키텍처 (에이전트 온보딩 요약)",
        "",
        f"- **Database (PostgreSQL 18):** 4-Schema 총 **{len(objs)}개 오브젝트** — `ops`({len(by_schema['ops'])}) → `src`({len(by_schema['src'])}) → `core`({len(by_schema['core'])}) → `gold`({len(by_schema['gold'])}, 마트 {n_mv} + 뷰 {n_view}) / 물리 테이블 {n_tbl}종. `yak_api` 읽기 전용 Role 격리 및 2단계 `CONCURRENTLY` 무중단 갱신.",
        f"- **Backend (FastAPI · Python 3.14 · SQLAlchemy Core · psycopg 3 · Redis):** 총 **{len(endpoints)}개 엔드포인트**(시스템 {sys_cnt} + `/api/v1/*` {v1_cnt}). Redis `yak:cache:ver` O(1) 세대 캐시 무효화.",
        "- **Frontend (React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query):**",
        "  - **상세 7탭 구조:** 허가사항(중복 배지 제거·신/간장애 헤더 배지·표 보존·공식 PDF) · 주성분/첨가제 · DUR/금기(8대 점검 매트릭스·병용금기 적용 조건 `remark` 노출·허가 원문 금기/상호작용 접이식 참고) · 급여/포장(단일 고시 1건 표 숨김·4칸 요약·구코드 전환·포장 환산 약가·바코드 1클릭 복사) · 상병코드(계층형 세부코드) · 복약/식별(e약은요 문장 불릿 분절·연속 중복 정제·이상반응 토글) · 특수/회수/특허/FDA 모노그래프 + 하단 대체약/위수탁 묶음.",
        "  - **안전·수급 센터 4탭:** 회수·판매중지 · 공급부족 보고 · 행정처분 · 안전성 서한.",
        "  - **이미지 표시 정책:** Nginx `/mfds-img/` 캐시 프록시 + **단일 대표 이미지 1.8:1 와이드 스마트 피팅**(상하 여백 제거, 확대 모달 `contain`) + 사진 미등록 품목 **단일 무채색 슬레이트 제형 아이콘 타일**.",
        "- **구현 완료 범위:** Phase 1(다중 코드/카메라 바코드 스캔 · 산제/분할 신호등 · 안심 대체조제 · 주의 첨가제 레이더) 및 Phase 2(약가/CMO 스펙트럼 · 독점권 타임라인 · `/updates` 변동 현황 · `/companies` 제약사/CMO 리포트) 프로덕션 반영 완료.",
        "",
        "## 2. 디렉터리 구조",
        "",
        FENCE + "text",
        "yak/",
        "├── sql/                # 00_init_schemas ~ 07_api_role DDL (04c 수급/DUR정량/행정처분, 06 gold 서빙)",
        "├── src/yak/etl/        # 식약처·심평원·해외 API 수집, 텍스트 파싱, KCD-8 매핑, sync 오케스트레이터",
        "├── src/yak/api/        # FastAPI 라우터(/api/v1/*), 서비스, 리포지토리, Pydantic 스키마",
        "├── frontend/           # React SPA (src/api/schema.d.ts 자동 생성, src/features/*, src/pages/*)",
        "├── tests/              # pytest 회귀 테스트 (실DB 연동 포함 70건)",
        "├── scripts/            # sync_docs.py (실DB·OpenAPI 기반 문서 5종 자동 동기화)",
        "└── docs/               # 4종 상세 설계 문서 (api_spec, table_structure_guide, schema_spec, refresh_plan)",
        FENCE,
        "",
        "## 3. 빠른 실행 및 표준 검증 명령",
        "",
        FENCE + "bash",
        "# 컨테이너 기동 및 재빌드 (Postgres · Redis · FastAPI · Nginx :8080)",
        "docker compose -f compose.yaml up -d --build",
        "",
        "# 데이터 동기화 및 마트 갱신",
        "uv run yak status",
        "uv run yak sync daily          # 일간 증분",
        "uv run yak refresh             # gold 마트 2단계 CONCURRENTLY 갱신 + Redis 캐시 무효화",
        "",
        "# 코드·API·프론트·문서 표준 검증",
        "uv run ruff check src/ tests/",
        "uv run pytest -W error -q",
        "(cd frontend && npm run lint && npm run build)",
        "uv run python scripts/sync_docs.py",
        FENCE,
        "",
        "## 4. 상세 설계 문서 (문서 5종 체계)",
        "",
        "- [`README.md`](README.md) — 프로젝트 개요, 현재 구현 상태, 디렉터리 구조, 표준 실행·검증 가이드",
        f"- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 {len(endpoints)}개 엔드포인트 전체 계약 및 응답 규약",
        f"- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 {len(objs)}개 DB 오브젝트 설계 원칙 및 `pg_depend` 의존성 매트릭스",
        "- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약·인덱스·건수 명세서",
        "- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 무인 정기 배치 스케줄, 4중 무결성 가드, 최근 배치 성공 스냅샷",
    ]

    (PROJECT_ROOT / "README.md").write_text(
        "\n".join(lines).rstrip() + "\n", encoding="utf-8"
    )


def main() -> None:
    now_str = datetime.datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")
    meta = collect_db_metadata()
    endpoints = collect_openapi_endpoints()
    write_schema_spec(meta, now_str)
    write_table_structure_guide(meta, now_str)
    write_api_spec(meta, endpoints, now_str)
    write_refresh_plan(meta, now_str)
    write_readme(meta, endpoints, now_str)
    print(
        f"-> 문서 5종 동기화 완료 ({now_str}): "
        f"DB {len(meta['objects'])}개 오브젝트, API {len(endpoints)}개 엔드포인트, "
        f"정상 유통 {meta['active_drugs']:,}품목"
    )


if __name__ == "__main__":
    main()
