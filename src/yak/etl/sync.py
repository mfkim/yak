from __future__ import annotations

import datetime
import time
from collections.abc import Callable

from yak.etl.ext_monographs import rebuild_drug_monograph_links, run_monograph_etl
from yak.etl.hira_odcloud import (
    sync_hira_atc,
    sync_hira_disease,
    sync_hira_std_codes,
    sync_hira_supply_targets,
)
from yak.etl.hira_xml import sync_hira_dgamt, sync_hira_ingr
from yak.etl.link_drug_diseases import sync_drug_disease_links
from yak.etl.mfds_dur import DUR_TARGETS, sync_dur_ingr_rules, sync_dur_target
from yak.etl.mfds_ext import (
    sync_admin_disposition_links,
    sync_admin_dispositions,
    sync_bundles,
    sync_domestic_patents,
    sync_patents,
    sync_revaluations,
    sync_safety_letter_links,
    sync_safety_letters,
    sync_supply_shortages,
)
from yak.etl.mfds_permit import (
    find_missing_main_ingr_items,
    sync_drugs_daily,
    sync_drugs_full,
    sync_drugs_list_diff,
    sync_main_ingrs_for_items,
    sync_main_ingrs_full,
    sync_prmsn_list,
)
from yak.etl.mfds_recalls import sync_recalls
from yak.etl.mfds_supp import sync_bioeq, sync_comp, sync_guides, sync_idents
from yak.etl.parse_mfds_text import sync_parsed_mfds_text
from yak.ops import pipeline_lock


def _build_domestic_steps(
    run_date: str, run_mode: str = "full"
) -> list[tuple[str, Callable[[], object]]]:
    steps: list[tuple[str, Callable[[], object]]] = [
        (
            "mfds_drug_prmsn_list",
            lambda: sync_prmsn_list(run_mode=run_mode, run_date=run_date),
        ),
        ("mfds_drugs", lambda: sync_drugs_full(run_mode=run_mode, run_date=run_date)),
        (
            "mfds_drug_main_ingrs",
            lambda: sync_main_ingrs_full(run_mode=run_mode, run_date=run_date),
        ),
        ("mfds_drug_idents", lambda: sync_idents(run_mode=run_mode, run_date=run_date)),
        ("mfds_drug_guides", lambda: sync_guides(run_mode=run_mode, run_date=run_date)),
        ("mfds_drug_bioeq", lambda: sync_bioeq(run_mode=run_mode, run_date=run_date)),
        ("mfds_drug_comp", lambda: sync_comp(run_mode=run_mode, run_date=run_date)),
    ]
    for dur_key, (tbl_name, _, _, _) in DUR_TARGETS.items():
        steps.append(
            (
                tbl_name,
                lambda k=dur_key: sync_dur_target(
                    k, run_mode=run_mode, run_date=run_date
                ),
            )
        )
    steps.extend(
        [
            (
                "mfds_dur_ingr_rules",
                lambda: sync_dur_ingr_rules(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_drug_recalls",
                lambda: sync_recalls(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_supply_shortages",
                lambda: sync_supply_shortages(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_admin_dispositions",
                lambda: sync_admin_dispositions(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_safety_letters",
                lambda: sync_safety_letters(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_drug_bundles",
                lambda: sync_bundles(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_drug_domestic_patents",
                lambda: sync_domestic_patents(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_drug_patents",
                lambda: sync_patents(run_mode=run_mode, run_date=run_date),
            ),
            (
                "mfds_drug_revaluations",
                lambda: sync_revaluations(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_dgamt",
                lambda: sync_hira_dgamt(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_ingr_master",
                lambda: sync_hira_ingr(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_atc_master",
                lambda: sync_hira_atc(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_disease_master",
                lambda: sync_hira_disease(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_std_code_master",
                lambda: sync_hira_std_codes(run_mode=run_mode, run_date=run_date),
            ),
            (
                "hira_supply_report_targets",
                lambda: sync_hira_supply_targets(run_mode=run_mode, run_date=run_date),
            ),
        ]
    )
    return steps


def run_full_domestic(
    *,
    run_date: str | None = None,
    skip: set[str] | None = None,
    only: set[str] | None = None,
    include_core: bool = True,
    refresh_gold: bool = True,
) -> None:
    """국내 원천 30종 일괄 수집 -> core 파생 5단계 -> gold 마트 무중단 갱신."""
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    skip_set = skip or set()
    only_set = only or set()
    started = time.perf_counter()

    with pipeline_lock():
        steps = _build_domestic_steps(today, run_mode="full")
        print(f"=== [yak sync full-domestic] 기준일={today} (총 {len(steps)}개 원천) ===")
        for idx, (name, fn) in enumerate(steps, start=1):
            if only_set and name not in only_set:
                continue
            if name in skip_set:
                print(f"  [{idx:02d}/{len(steps)}] {name} — 건너뜀 (--skip)")
                continue
            print(f"\n--- [{idx:02d}/{len(steps)}] {name} ---")
            fn()

        if include_core:
            print(
                "\n--- [core] parse_mfds_text, link_drug_diseases, monograph/safety/admin links ---"
            )
            sync_parsed_mfds_text(run_mode="full", run_date=today)
            sync_drug_disease_links(run_mode="full", run_date=today)
            rebuild_drug_monograph_links(run_mode="full", run_date=today)
            sync_safety_letter_links(run_mode="full", run_date=today)
            sync_admin_disposition_links(run_mode="full", run_date=today)

        if refresh_gold:
            print("\n--- [gold] Materialized Views 무중단 갱신 ---")
            refresh_matviews(concurrent=True)

        print(
            f"\n=== [full-domestic 완료] 총 소요: {time.perf_counter() - started:.1f}s ==="
        )


def run_daily(*, run_date: str | None = None, lookback_days: int = 2) -> None:
    """일간 증분: 변경/신규 허가(허가일 7일 보장) + 단건 주성분 + 회수·공급부족·안전성서한 + 부분 파싱 + 마트 갱신."""
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    print(f"=== [yak sync daily] 기준일={today} (lookback={lookback_days}일) ===")

    with pipeline_lock():
        _stats, touched_seqs = sync_drugs_daily(
            run_date=today, lookback_days=lookback_days
        )
        if touched_seqs:
            sync_main_ingrs_for_items(touched_seqs, run_date=today, run_mode="daily")
        sync_recalls(run_mode="daily", run_date=today)
        sync_supply_shortages(run_mode="daily", run_date=today)
        sync_safety_letters(run_mode="daily", run_date=today)
        sync_safety_letter_links(run_mode="daily", run_date=today)

        if touched_seqs:
            seq_list = sorted(touched_seqs)
            sync_parsed_mfds_text(item_seqs=seq_list, run_mode="daily", run_date=today)
            sync_drug_disease_links(
                item_seqs=seq_list, run_mode="daily", run_date=today
            )
            rebuild_drug_monograph_links(
                item_seqs=seq_list, run_mode="daily", run_date=today
            )

        refresh_matviews(concurrent=True)
        print(
            f"=== [daily 완료] 변경 품목={len(touched_seqs):,}, 총 소요={time.perf_counter() - started:.1f}s ==="
        )


def run_weekly(*, run_date: str | None = None) -> None:
    """주간 정합성 대조: 허가목록 List-Diff + 부가 4종 + DUR 9종 + 회수·공급부족·행정처분·서한·묶음·특허·재평가 + 마트."""
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    print(f"=== [yak sync weekly] 기준일={today} ===")

    with pipeline_lock():
        sync_prmsn_list(run_mode="weekly", run_date=today)
        _diff_stats, diff_seqs = sync_drugs_list_diff(run_date=today, run_mode="weekly")

        missing_ingr_seqs = find_missing_main_ingr_items(
            lookback_days=30, run_date=today
        )
        ingr_targets = sorted(diff_seqs | set(missing_ingr_seqs))
        if ingr_targets:
            sync_main_ingrs_for_items(ingr_targets, run_date=today, run_mode="weekly")

        sync_idents(run_mode="weekly", run_date=today)
        sync_guides(run_mode="weekly", run_date=today)
        sync_bioeq(run_mode="weekly", run_date=today)
        sync_comp(run_mode="weekly", run_date=today)
        for dur_key in DUR_TARGETS:
            sync_dur_target(dur_key, run_mode="weekly", run_date=today)
        sync_dur_ingr_rules(run_mode="weekly", run_date=today)
        sync_recalls(run_mode="weekly", run_date=today)
        sync_supply_shortages(run_mode="weekly", run_date=today)
        sync_admin_dispositions(run_mode="weekly", run_date=today)
        sync_safety_letters(run_mode="weekly", run_date=today)
        sync_bundles(run_mode="weekly", run_date=today)
        sync_domestic_patents(run_mode="weekly", run_date=today)
        sync_patents(run_mode="weekly", run_date=today)
        sync_revaluations(run_mode="weekly", run_date=today)
        sync_safety_letter_links(run_mode="weekly", run_date=today)
        sync_admin_disposition_links(run_mode="weekly", run_date=today)

        if diff_seqs:
            seq_list = sorted(diff_seqs)
            sync_parsed_mfds_text(item_seqs=seq_list, run_mode="weekly", run_date=today)
            sync_drug_disease_links(
                item_seqs=seq_list, run_mode="weekly", run_date=today
            )
            rebuild_drug_monograph_links(
                item_seqs=seq_list, run_mode="weekly", run_date=today
            )

        refresh_matviews(concurrent=True)
        print(
            f"=== [weekly 완료] list-diff={len(diff_seqs):,}, "
            f"ingr_backfill={len(missing_ingr_seqs):,}, "
            f"총 소요={time.perf_counter() - started:.1f}s ==="
        )


def run_monthly(
    *, run_date: str | None = None, hira_apply_date: str | None = None
) -> None:
    """월간 갱신: 심평원 6종(약가·성분약효·ATC·상병·표준코드·공급중단 보고대상) + 전체 상병 재매핑 + 마트."""
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    print(
        f"=== [yak sync monthly] 기준일={today}, hira_date={hira_apply_date or 'FULL'} ==="
    )

    with pipeline_lock():
        sync_hira_dgamt(apply_date=hira_apply_date, run_mode="monthly", run_date=today)
        sync_hira_ingr(run_mode="monthly", run_date=today)
        sync_hira_atc(run_mode="monthly", run_date=today)
        sync_hira_disease(run_mode="monthly", run_date=today)

        sync_hira_std_codes(run_mode="monthly", run_date=today)
        sync_hira_supply_targets(run_mode="monthly", run_date=today)

        sync_drug_disease_links(run_mode="monthly", run_date=today)
        refresh_matviews(concurrent=True)
        print(f"=== [monthly 완료] 총 소요={time.perf_counter() - started:.1f}s ===")


def run_core_pipeline(
    *, run_date: str | None = None, refresh_gold: bool = True
) -> None:
    """core 파생 5단계 전체 재구축(허가파싱·상병·안전성서한·행정처분·모노그래프 링크) + gold 마트 갱신."""
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    with pipeline_lock():
        sync_parsed_mfds_text(run_mode="full", run_date=today)
        sync_drug_disease_links(run_mode="full", run_date=today)
        sync_safety_letter_links(run_mode="full", run_date=today)
        sync_admin_disposition_links(run_mode="full", run_date=today)
        rebuild_drug_monograph_links(run_mode="full", run_date=today)
        if refresh_gold:
            refresh_matviews(concurrent=True)


def run_external_pipeline(
    *,
    run_date: str | None = None,
    limit: int | None = None,
    workers: int = 4,
    retry_errors: bool = False,
    refresh_days: int | None = None,
    refresh_gold: bool = True,
) -> None:
    from yak.cli import refresh_matviews

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    with pipeline_lock():
        run_monograph_etl(
            run_date=today,
            run_mode="external",
            limit=limit,
            workers=workers,
            retry_errors=retry_errors,
            refresh_days=refresh_days,
        )
        rebuild_drug_monograph_links(run_mode="full", run_date=today)
        if refresh_gold:
            refresh_matviews(concurrent=True)
