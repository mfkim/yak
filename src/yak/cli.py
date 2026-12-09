from __future__ import annotations

import argparse
import time

from sqlalchemy import text

from yak.db import get_engine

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
)

HIRA_KPIS_TABLES: tuple[str, ...] = (
    "hira_dgamt",
    "hira_ingr_master",
    "hira_atc_master",
    "hira_disease_master",
    "kpis_standard_codes",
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
    "ingr_monograph_summaries",
)

OPS_TABLES: tuple[str, ...] = (
    "etl_run_logs",
    "etl_watermarks",
)

GOLD_MATVIEWS: tuple[str, ...] = (
    "mv_drug_master",
    "mv_drug_dur_combo",
    "mv_dur_ingr_drugs",
    "mv_drug_flags",
)


def print_status() -> None:
    engine = get_engine()
    print("\n================================================================")
    print("yak v3 PostgreSQL 18 데이터 현황 (ops / src / core / gold)")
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yak", description="yak v3 의약품 데이터 파이프라인 CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="4-Schema 전체 테이블·마트 적재 현황 확인")
    p_status.set_defaults(func=lambda _args: print_status())

    p_refresh = sub.add_parser("refresh", help="gold Materialized View 무중단 갱신")
    p_refresh.add_argument("--blocking", action="store_true", help="일반 REFRESH 실행")
    p_refresh.add_argument(
        "--quiet", action="store_true", help="갱신 후 현황 출력 생략"
    )
    p_refresh.set_defaults(func=_cmd_refresh)
    return parser


def _cmd_refresh(args: argparse.Namespace) -> None:
    refresh_matviews(concurrent=not args.blocking)
    if not args.quiet:
        print_status()


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
