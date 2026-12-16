from __future__ import annotations

import argparse
import time

from sqlalchemy import text

from yak.db import get_engine
from yak.etl.sync import (
    run_core_pipeline,
    run_daily,
    run_external_pipeline,
    run_full_domestic,
    run_monthly,
    run_weekly,
)

MFDS_TABLES: tuple[str, ...] = (
    "mfds_drug_prmsn_list",
    "mfds_drugs",
    "mfds_drug_main_ingrs",
    "mfds_drug_idents",
    "mfds_drug_guides",
    "mfds_drug_bioeq",
    "mfds_drug_comp",
    "mfds_dur_age",
    "mfds_dur_pregnancy",
    "mfds_dur_elderly",
    "mfds_dur_dosage",
    "mfds_dur_duration",
    "mfds_dur_efficacy_dup",
    "mfds_dur_split",
    "mfds_dur_ingr_combo",
    "mfds_drug_recalls",
    "mfds_safety_letters",
    "mfds_drug_bundles",
    "mfds_drug_patents",
    "mfds_drug_domestic_patents",
    "mfds_drug_revaluations",
)

HIRA_KPIS_TABLES: tuple[str, ...] = (
    "hira_dgamt",
    "hira_ingr_master",
    "hira_atc_master",
    "hira_disease_master",
    "hira_std_code_master",
)

EXT_TABLES: tuple[str, ...] = (
    "ext_ingr_global_map",
    "ext_ingr_monographs",
)

CORE_TABLES: tuple[str, ...] = (
    "drug_sections",
    "drug_ingredients",
    "drug_materials",
    "drug_disease_links",
    "drug_monograph_links",
    "drug_safety_letter_links",
    "ingr_monograph_summaries",
)

OPS_TABLES: tuple[str, ...] = (
    "etl_run_logs",
    "etl_watermarks",
)

# Step 1 (독립 선행 3종) -> Step 2 (의존 후행 2종) 순서 보장
GOLD_MATVIEWS: tuple[str, ...] = (
    "mv_drug_master",
    "mv_drug_dur_combo",
    "mv_drug_code_packages",
    "mv_dur_ingr_drugs",
    "mv_drug_flags",
)


def print_status() -> None:
    engine = get_engine()
    print("\n================================================================")
    print("yak PostgreSQL 18 데이터 현황 (ops / src / core / gold)")
    print("================================================================")
    with engine.connect() as conn:
        sections: list[tuple[str, str, tuple[str, ...]]] = [
            (f"src — MFDS ({len(MFDS_TABLES)}종)", "src", MFDS_TABLES),
            (f"src — HIRA / KPIS ({len(HIRA_KPIS_TABLES)}종)", "src", HIRA_KPIS_TABLES),
            (f"src — External ({len(EXT_TABLES)}종)", "src", EXT_TABLES),
            (f"core — Derived ({len(CORE_TABLES)}종)", "core", CORE_TABLES),
            (f"ops — Audit & Watermark ({len(OPS_TABLES)}종)", "ops", OPS_TABLES),
            (
                f"gold — Materialized Views ({len(GOLD_MATVIEWS)}종)",
                "gold",
                GOLD_MATVIEWS,
            ),
        ]
        for idx, (title, schema, tables) in enumerate(sections):
            prefix = "" if idx == 0 else "\n"
            print(f"{prefix}[{title}]")
            for tbl in tables:
                if schema == "src":
                    row = conn.execute(
                        text(
                            f"SELECT COUNT(*) FILTER (WHERE NOT is_deleted), "
                            f"       COUNT(*) FILTER (WHERE is_deleted) "
                            f"FROM src.{tbl}"
                        )
                    ).one()
                    active, deleted = int(row[0]), int(row[1])
                    del_suffix = f" (deleted: {deleted:,})" if deleted else ""
                    print(f"  - {schema}.{tbl:<25s}: {active:>10,} 건{del_suffix}")
                else:
                    cnt = conn.execute(
                        text(f"SELECT COUNT(*) FROM {schema}.{tbl}")
                    ).scalar_one()
                    print(f"  - {schema}.{tbl:<25s}: {cnt:>10,} 건")
    print("================================================================\n")


def refresh_matviews(*, concurrent: bool = True) -> None:
    engine = get_engine()
    mode_label = "CONCURRENTLY (무중단)" if concurrent else "BLOCKING"
    print(f"[gold 마트 갱신 시작 - {mode_label}]")
    total_start = time.perf_counter()

    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for mv in GOLD_MATVIEWS:
            step_start = time.perf_counter()
            is_populated = conn.execute(
                text(
                    "SELECT ispopulated FROM pg_matviews "
                    "WHERE schemaname = 'gold' AND matviewname = :mv"
                ),
                {"mv": mv},
            ).scalar_one_or_none()

            use_concurrent = concurrent and bool(is_populated)
            sql = (
                f"REFRESH MATERIALIZED VIEW CONCURRENTLY gold.{mv}"
                if use_concurrent
                else f"REFRESH MATERIALIZED VIEW gold.{mv}"
            )
            conn.execute(text(sql))
            conn.execute(text(f"ANALYZE gold.{mv}"))
            elapsed = time.perf_counter() - step_start
            tag = "CONCURRENTLY" if use_concurrent else "FULL"
            print(f"  - gold.{mv:<22s} [{tag:<12s}] 완료 ({elapsed:.2f}s)")

    print(f"[gold 마트 갱신 완료] 총 소요: {time.perf_counter() - total_start:.2f}s")
    _bump_api_cache_version()


def _parse_csv_set(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {s.strip() for s in raw.split(",") if s.strip()}


def _bump_api_cache_version() -> int | None:
    """gold 마트 갱신 후 Redis 캐시 세대 버전을 O(1) 증가 (Redis 미기동 시 Fail-Open)."""
    try:
        from yak.api.core.cache import CacheClient
        from yak.api.core.config import get_api_settings

        cache = CacheClient.from_settings(get_api_settings())
        try:
            ver = cache.bump_version()
            if ver is not None:
                print(f"[cache] Redis 캐시 버전 무효화 완료 -> v{ver}")
            return ver
        finally:
            cache.close()
    except Exception as exc:  # noqa: BLE001
        print(f"[cache] Redis 캐시 무효화 건너뜀 (fail-open): {exc}")
        return None


def _cmd_init_db(args: argparse.Namespace) -> None:
    from yak.bootstrap import init_database

    print("[yak PostgreSQL 18 스키마 부트스트랩 시작]")
    init_database(
        include_gold=not args.skip_gold,
        setup_api_role=not args.skip_api_role,
    )
    print("[yak 스키마 부트스트랩 완료]")


def _cmd_refresh(args: argparse.Namespace) -> None:
    refresh_matviews(concurrent=not args.blocking)
    if not args.quiet:
        print_status()


def _cmd_sync(args: argparse.Namespace) -> None:
    if args.sync_cmd == "full-domestic":
        run_full_domestic(
            run_date=args.run_date,
            skip=_parse_csv_set(args.skip),
            only=_parse_csv_set(args.only),
            include_core=not args.no_core,
            refresh_gold=not args.no_refresh,
        )
    elif args.sync_cmd == "daily":
        run_daily(run_date=args.run_date, lookback_days=args.lookback)
    elif args.sync_cmd == "weekly":
        run_weekly(run_date=args.run_date)
    elif args.sync_cmd == "monthly":
        run_monthly(run_date=args.run_date, hira_apply_date=args.hira_date)
    elif args.sync_cmd == "core":
        run_core_pipeline(run_date=args.run_date, refresh_gold=not args.no_refresh)
    elif args.sync_cmd == "external":
        run_external_pipeline(
            run_date=args.run_date,
            limit=args.limit,
            workers=args.workers,
            retry_errors=args.retry_errors,
            refresh_days=args.refresh_days,
            refresh_gold=not args.no_refresh,
        )
    elif args.sync_cmd == "summaries":
        from yak.etl.summarize_monographs import sync_monograph_summaries

        sync_monograph_summaries(
            run_date=args.run_date,
            limit=args.limit,
            workers=args.workers,
            rpm=args.rpm,
            model=args.model,
            force=args.force,
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yak", description="yak 의약품 데이터 파이프라인 CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="4-Schema 전체 테이블·마트 적재 현황 확인")
    p_status.set_defaults(func=lambda _args: print_status())

    p_init = sub.add_parser(
        "init-db", help="초기 4-Schema DDL(00~07) 순서대로 일괄 반영"
    )
    p_init.add_argument(
        "--skip-gold", action="store_true", help="gold 뷰/마트(06) 생성 생략"
    )
    p_init.add_argument(
        "--skip-api-role", action="store_true", help="yak_api 계정 설정(07) 생략"
    )
    p_init.set_defaults(func=_cmd_init_db)

    p_refresh = sub.add_parser("refresh", help="gold Materialized View 무중단 갱신")
    p_refresh.add_argument("--blocking", action="store_true", help="일반 REFRESH 실행")
    p_refresh.add_argument(
        "--quiet", action="store_true", help="갱신 후 현황 출력 생략"
    )
    p_refresh.set_defaults(func=_cmd_refresh)

    p_sync = sub.add_parser("sync", help="일간/주간/월간/초기 전량 ETL 오케스트레이션")
    sync_sub = p_sync.add_subparsers(dest="sync_cmd", required=True)

    p_dom = sync_sub.add_parser(
        "full-domestic", help="국내 원천 26종 + core + gold 일괄 적재"
    )
    p_dom.add_argument("--run-date", default=None, help="기준 배치일 YYYYMMDD")
    p_dom.add_argument("--skip", default=None, help="건너뛸 소스명 (쉼표 구분)")
    p_dom.add_argument("--only", default=None, help="실행할 소스명만 지정 (쉼표 구분)")
    p_dom.add_argument(
        "--no-core", action="store_true", help="core 파싱/상병 매핑 생략"
    )
    p_dom.add_argument("--no-refresh", action="store_true", help="gold 마트 갱신 생략")
    p_dom.set_defaults(func=_cmd_sync)

    p_daily = sync_sub.add_parser(
        "daily", help="일간 증분 (변경/신규 허가 + 단건 주성분 + 회수 + 마트)"
    )
    p_daily.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_daily.add_argument("--lookback", type=int, default=2, help="변경일 Lookback 일수")
    p_daily.set_defaults(func=_cmd_sync)

    p_weekly = sync_sub.add_parser(
        "weekly", help="주간 정합성 대조 (허가목록 + 부가 4종 + DUR 8종 + 회수)"
    )
    p_weekly.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_weekly.set_defaults(func=_cmd_sync)

    p_monthly = sync_sub.add_parser(
        "monthly", help="월간 심평원 5종(약가·성분·ATC·상병·표준코드) 무인 갱신"
    )
    p_monthly.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_monthly.add_argument(
        "--hira-date", default=None, help="심평원 약가 증분 적용시작일 YYYYMMDD"
    )
    p_monthly.set_defaults(func=_cmd_sync)

    p_core = sync_sub.add_parser(
        "core", help="core 파생 6종 전체 재구축 + gold 마트 갱신"
    )
    p_core.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_core.add_argument("--no-refresh", action="store_true")
    p_core.set_defaults(func=_cmd_sync)

    p_ext = sync_sub.add_parser(
        "external", help="해외 NIH RxNorm(비독점) + FDA OpenFDA 모노그래프 수집"
    )
    p_ext.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_ext.add_argument("--limit", type=int, default=None, help="수집 토큰 상한")
    p_ext.add_argument("--workers", type=int, default=4, help="병렬 워커 수")
    p_ext.add_argument(
        "--retry-errors", action="store_true", help="ERROR 상태 토큰 재시도"
    )
    p_ext.add_argument(
        "--refresh-days",
        type=int,
        default=None,
        help="기존 MATCHED 모노그래프 재검증 주기(일)",
    )
    p_ext.add_argument("--no-refresh", action="store_true")
    p_ext.set_defaults(func=_cmd_sync)

    p_sum = sync_sub.add_parser(
        "summaries",
        help="FDA 모노그래프 Gemini 국문 핵심 임상 요약 생성 (core.ingr_monograph_summaries)",
    )
    p_sum.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    p_sum.add_argument(
        "--limit", type=int, default=None, help="생성 건수 상한 (스모크/분할용)"
    )
    p_sum.add_argument("--workers", type=int, default=4, help="병렬 워커 수 (기본: 4)")
    p_sum.add_argument(
        "--rpm", type=float, default=60.0, help="분당 최대 요청 수 RPM (기본: 60)"
    )
    p_sum.add_argument(
        "--model", default=None, help="Gemini 모델명 (기본: GEMINI_MODEL)"
    )
    p_sum.add_argument("--force", action="store_true", help="기존 요약도 강제 재생성")
    p_sum.set_defaults(func=_cmd_sync)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
