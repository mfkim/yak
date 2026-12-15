from __future__ import annotations

import argparse
import csv
import datetime
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from yak.config import get_settings
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.ops import etl_run
from yak.utils import clean_str, parse_bool_yn, parse_date, parse_int

_REQUIRED_HEADERS = (
    "표준코드",
    "표준코드명칭",
    "적용개시일자",
    "적용종료일자",
    "양도개시일자",
    "양도종료일자",
    "포장내제품총수량",
    "상한가",
    "급여/비급여구분",
    "안전상비의약품여부",
    "일반/전문구분",
    "퇴장방지/저가/방사선여부",
    "품목기준코드",
    "식약처취소일자",
    "일련번호제외여부코드",
    "일련번호제외사유코드",
    "의약품판독장비구분코드",
)

_FALLBACK_END_DATE = datetime.date(9999, 12, 31)


def _detect_csv_encoding(csv_path: Path) -> str:
    sample = csv_path.read_bytes()[:65536]
    for enc in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            sample.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    raise ValueError(f"CSV 파일 인코딩을 판별할 수 없습니다: {csv_path}")


def read_header_columns(title_csv: Path) -> list[str]:
    for enc in ("cp949", "utf-8-sig", "euc-kr"):
        try:
            with title_csv.open("r", encoding=enc) as f:
                cols = [c.strip() for c in f.readline().strip().split(",")]
                missing = [h for h in _REQUIRED_HEADERS if h not in cols]
                if missing:
                    raise KeyError(f"KPIS 헤더에 필수 컬럼이 누락되었습니다: {missing}")
                return cols
        except UnicodeDecodeError:
            continue
    raise ValueError(f"헤더 파일 인코딩을 판별할 수 없습니다: {title_csv}")


def _non_negative_int(val: Any) -> int | None:
    n = parse_int(val)
    return n if n is not None and n >= 0 else None


def _count_csv_data_rows(data_csv: Path) -> int:
    with data_csv.open("rb") as f:
        lines = sum(1 for _ in f)
    return max(lines - 1, 0)


def iter_kpis_csv_records(
    data_csv: Path,
    title_csv: Path,
) -> Iterator[dict[str, Any]]:
    """KPIS 표준코드 CSV(UTF-8/CP949 자동 감지)를 스트리밍 정제하여 레코드 반환."""
    columns = read_header_columns(title_csv)
    idx = {name: i for i, name in enumerate(columns)}
    data_enc = _detect_csv_encoding(data_csv)
    date_cache: dict[str, datetime.date | None] = {}
    seen_pks: set[tuple[str, datetime.date]] = set()

    def _cached_date(raw_val: str | None) -> datetime.date | None:
        if not raw_val:
            return None
        if raw_val not in date_cache:
            date_cache[raw_val] = parse_date(raw_val)
        return date_cache[raw_val]

    with data_csv.open("r", encoding=data_enc, newline="") as f:
        reader = csv.reader(f)
        next(reader, None)

        for row in reader:
            if not row:
                continue

            def _get(col: str, _row: list[str] = row) -> str | None:
                pos = idx[col]
                return clean_str(_row[pos]) if pos < len(_row) else None

            kd_barcode = _get("표준코드")
            if not kd_barcode or len(kd_barcode) < 12:
                continue

            apply_start = _cached_date(_get("적용개시일자"))
            item_seq = _get("품목기준코드")
            if apply_start is None or not item_seq:
                continue

            pk = (kd_barcode[:13], apply_start)
            if pk in seen_pks:
                continue
            seen_pks.add(pk)

            apply_end = _cached_date(_get("적용종료일자")) or _FALLBACK_END_DATE
            std_name = _get("표준코드명칭") or "(미기재)"

            yield {
                "kd_barcode": pk[0],
                "apply_start_date": apply_start,
                "apply_end_date": apply_end,
                "edi_code": kd_barcode[3:12],
                "item_seq": item_seq[:20],
                "std_name": std_name,
                "transfer_start_date": _cached_date(_get("양도개시일자")),
                "transfer_end_date": _cached_date(_get("양도종료일자")),
                "pack_total_qty": _non_negative_int(_get("포장내제품총수량")),
                "max_price": _non_negative_int(_get("상한가")),
                "pay_type_code": _get("급여/비급여구분"),
                "is_safety_otc": parse_bool_yn(_get("안전상비의약품여부")),
                "etc_otc_code": _get("일반/전문구분"),
                "is_special_drug": parse_bool_yn(_get("퇴장방지/저가/방사선여부")),
                "mfds_cancel_date": _cached_date(_get("식약처취소일자")),
                "serial_excl_code": _get("일련번호제외여부코드"),
                "serial_excl_reason_code": _get("일련번호제외사유코드"),
                "reader_type_code": _get("의약품판독장비구분코드"),
            }


def sync_kpis_standard_codes(
    *,
    data_csv: Path | None = None,
    title_csv: Path | None = None,
    run_mode: str = "full",
    run_date: str | None = None,
    flush_size: int = 10000,
    enable_soft_delete: bool = True,
) -> UpsertStats:
    raw_dir = get_settings().raw_dir
    data_path = data_csv or (raw_dir / "StdCdList.csv")
    title_path = title_csv or (raw_dir / "StdCdListTitle.csv")
    if not data_path.exists():
        raise FileNotFoundError(f"KPIS 데이터 CSV를 찾을 수 없습니다: {data_path}")
    if not title_path.exists():
        raise FileNotFoundError(f"KPIS 헤더 CSV를 찾을 수 없습니다: {title_path}")

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["kd_barcode", "apply_start_date"]

    total_rows = _count_csv_data_rows(data_path)
    with etl_run(
        "kpis_standard_codes", schema_name="src", run_mode=run_mode, watermark_to=today
    ) as ctx:
        ctx.api_total_count = total_rows
        ctx.bronze_path = f"raw/{data_path.name}"
        ctx.assert_wap_safe(total_rows)
        print(
            f"[kpis_standard_codes] 적재 시작 (파일={data_path.name}, 예상={total_rows:,}행)"
        )

        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        processed = 0
        for rec in iter_kpis_csv_records(data_path, title_path):
            active_keys.add((rec["kd_barcode"], rec["apply_start_date"]))
            buffer.append(rec)
            if len(buffer) >= flush_size:
                ctx.stats.add(
                    upsert_records(
                        "src",
                        "kpis_standard_codes",
                        buffer,
                        pk_columns,
                        chunk_size=1500,
                    )
                )
                processed += len(buffer)
                buffer.clear()
                if processed % 50000 == 0:
                    elapsed = time.perf_counter() - started
                    print(
                        f"  [kpis_standard_codes] {processed:,} / {total_rows:,} 행 처리 ({elapsed:.1f}s)"
                    )

        if buffer:
            ctx.stats.add(
                upsert_records(
                    "src", "kpis_standard_codes", buffer, pk_columns, chunk_size=1500
                )
            )
            buffer.clear()

        ctx.assert_wap_safe(len(active_keys))
        if enable_soft_delete and active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", "kpis_standard_codes", pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[kpis_standard_codes] 완료 ({elapsed:.1f}s) | "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(description="KPIS 의약품 표준코드 CSV 적재 ETL")
    parser.add_argument("--data-csv", type=Path, default=None)
    parser.add_argument("--title-csv", type=Path, default=None)
    parser.add_argument("--mode", choices=["full", "monthly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()
    sync_kpis_standard_codes(
        data_csv=args.data_csv,
        title_csv=args.title_csv,
        run_mode=args.mode,
        run_date=args.run_date,
    )


if __name__ == "__main__":
    main()
