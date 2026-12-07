from __future__ import annotations

import argparse
import subprocess
import sys
import time

from sqlalchemy import text

from yak.db import get_engine

CORE_TABLES: tuple[str, ...] = (
    "mfds_drugs",
    "kpis_standard_codes",
    "hira_dgamt",
    "hira_ingr_master",
    "mfds_drug_idents",
    "mfds_drug_guides",
    "mfds_drug_bioeq",
    "mfds_dur_rules",
    "hira_atc_master",
    "mfds_dur_ingr_combo",
    "hira_disease_master",
    "mfds_drug_recalls",
)

PARSED_TABLES: tuple[str, ...] = (
    "mfds_drug_sections",
    "mfds_drug_ingredients",
    "mfds_drug_materials",
    "drug_disease_links",
)

EXT_TABLES: tuple[str, ...] = (
    "ext_ingr_global_map",
    "ext_ingr_monographs",
    "drug_monograph_links",
)

MATVIEWS: tuple[str, ...] = (
    "mv_drug_master",
    "mv_drug_dur_combo",
    "mv_dur_ingr_drugs",
    "mv_drug_flags",
)


def print_status() -> None:
    engine = get_engine()
    print("\n========================================================")
    print("PostgreSQL 데이터 현황")
    print("========================================================")
    with engine.connect() as conn:
        print(f"[Core Tables - {len(CORE_TABLES)}종]")
        for tbl in CORE_TABLES:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one()
            print(f"  - {tbl:<24s}: {cnt:>10,} 건")

        print(f"\n[Parsed Tables - {len(PARSED_TABLES)}종]")
        for tbl in PARSED_TABLES:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one()
            print(f"  - {tbl:<24s}: {cnt:>10,} 건")

        print(f"\n[External Monograph Tables - {len(EXT_TABLES)}종]")
        for tbl in EXT_TABLES:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one()
            print(f"  - {tbl:<24s}: {cnt:>10,} 건")

        print(f"\n[Materialized Views - {len(MATVIEWS)}종]")
        for mv in MATVIEWS:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {mv}")).scalar_one()
            print(f"  - {mv:<24s}: {cnt:>10,} 건")
    print("========================================================\n")


def refresh_matviews() -> None:
    engine = get_engine()
    print("[마트 갱신 시작]")
    total_start = time.perf_counter()

    with engine.begin() as conn:
        for mv in MATVIEWS:
            step_start = time.perf_counter()
            conn.execute(text(f"REFRESH MATERIALIZED VIEW {mv}"))
            conn.execute(text(f"ANALYZE {mv}"))
            elapsed = time.perf_counter() - step_start
            print(f"  - {mv:<24s} 갱신 및 ANALYZE 완료 ({elapsed:.2f}s)")

    elapsed_total = time.perf_counter() - total_start
    print(f"[마트 갱신 완료] 총 소요 시간: {elapsed_total:.2f}s")


def cmd_serve(args: argparse.Namespace) -> None:
    import uvicorn

    uvicorn.run(
        "yak.api.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=1 if args.reload else args.workers,
    )


def cmd_refresh(args: argparse.Namespace) -> None:
    if args.date:
        print(f"[증분 수집] 심평원 약가 적용시작일={args.date}")
        subprocess.run(
            [sys.executable, "-m", "yak.etl.hira_dgamt_api", "--date", args.date],
            check=True,
        )
    refresh_matviews()
    if not args.quiet:
        print_status()


def cmd_status(_args: argparse.Namespace) -> None:
    print_status()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yak",
        description="yak v2 의약품 데이터 파이프라인 통합 CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve_parser = subparsers.add_parser("serve", help="FastAPI 개발/운영 서버 실행")
    serve_parser.add_argument("--host", default="localhost", help="바인딩 호스트")
    serve_parser.add_argument(
        "--port", type=int, default=8000, help="포트 번호 (기본값: 8000)"
    )
    serve_parser.add_argument(
        "--reload", action="store_true", help="코드 변경 감지 자동 재시작 (개발용)"
    )
    serve_parser.add_argument(
        "--workers", type=int, default=1, help="워커 프로세스 수 (--reload 미사용 시)"
    )
    serve_parser.set_defaults(func=cmd_serve)

    refresh_parser = subparsers.add_parser(
        "refresh",
        help="Materialized View 갱신 (선택적으로 심평원 약가 증분 수집 선행)",
    )
    refresh_parser.add_argument(
        "--date",
        default=None,
        help="심평원 약가 증분 수집 적용시작일자 (예: 20261201)",
    )
    refresh_parser.add_argument(
        "--quiet",
        action="store_true",
        help="갱신 후 전체 테이블 건수 요약 출력 생략",
    )
    refresh_parser.set_defaults(func=cmd_refresh)

    status_parser = subparsers.add_parser(
        "status",
        help="핵심·파싱 테이블 및 마트 적재 건수 확인",
    )
    status_parser.set_defaults(func=cmd_status)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
