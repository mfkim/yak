from __future__ import annotations

import argparse
import datetime
import math
import random
import re
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
from sqlalchemy import text

from yak.bronze import BronzeWriter
from yak.config import get_settings
from yak.db import UpsertStats, get_engine, soft_delete_missing, upsert_records
from yak.http import (
    ApiRequestError,
    _is_transient_api_error,
    _parse_datagokr_json,
    request_with_retry,
)
from yak.ops import WapViolationError, etl_run
from yak.utils import clean_str, parse_date, parse_int, sha256_key

URL_SAFETY_LETTERS = (
    "https://apis.data.go.kr/1471000/DrugSafeLetterService02/getDrugSafeLetterList02"
)
URL_BUNDLES = (
    "https://apis.data.go.kr/1471000/DrbBundleInfoService02/getDrbBundleList02"
)
URL_PATENTS = (
    "https://apis.data.go.kr/1471000/MdcinPatentInfoService2/getMdcinPatentInfoList2"
)
URL_DOMESTIC_PATENTS = (
    "https://apis.data.go.kr/1471000/DrugDmstPtntStusService/getDrugDmstPtntStusService"
)
URL_REVALUATIONS = (
    "https://apis.data.go.kr/1471000/MdcinRevalService03/getMdcinRevalList03"
)
URL_SUPPLY_SHORTAGES = (
    "https://apis.data.go.kr/1471000/MdcinSuplyLackService03/getMdcinSuplyLackList01"
)
URL_ADMIN_DISPOSITIONS = (
    "https://apis.data.go.kr/1471000/MdcinExaathrService04/getMdcinExaathrList04"
)

_EMPTY_TOKENS = frozenset({"-", "없음", "해당없음", "해당사항없음", "0"})
_PATENT_TRAILING_ZEROS_RE = re.compile(r"-0{3,4}$")
_PATENT_NON_ALNUM_RE = re.compile(r"[^0-9A-Za-z]")
_DOSAGE_TAIL_RE = re.compile(
    r"(?:서방|장용|필름코팅|연질|경질)?(?:정|캡슐|캅셀|주사액|주사제|주|시럽|점안액|크림|연고|겔|액|산|과립)[0-9.].*$"
)
_KOR_SALT_SUFFIX_RE = re.compile(
    r"(?:칼슘삼수화물|나트륨삼수화물|염산염수화물|이염산염|염산염|황산염|인산염|베실산염|말레산염|"
    r"타르타르산염|숙신산염|푸마르산염|메실산염|토실산염|시트르산염|아세트산염|브롬화수소산염|"
    r"삼수화물|이수화물|일수화물|반수화물|수화물|무수물|칼슘|나트륨|칼륨|마그네슘)$"
)
_GENERIC_INGR_STOPWORDS = frozenset(
    {
        "정제수",
        "염화나트륨",
        "포도당",
        "주사용수",
        "멸균정제수",
        "아스코르브산",
        "토코페롤",
        "산화아연",
        "탄산칼슘",
        "산화마그네슘",
        "건조엑스",
        "연조엑스",
        "추출물",
        "혼합물",
        "유산균",
    }
)
_HANGUL_RE = re.compile(r"[가-힣]")


def _clean_meaningful(val: Any, max_len: int | None = None) -> str | None:
    s = clean_str(val)
    if not s or s in _EMPTY_TOKENS:
        return None
    return s[:max_len] if max_len else s


def normalize_patent_no(raw_no: str | None) -> str | None:
    s = _clean_meaningful(raw_no, 60)
    if not s:
        return None
    trimmed = _PATENT_TRAILING_ZEROS_RE.sub("", s.strip())
    alnum = _PATENT_NON_ALNUM_RE.sub("", trimmed).upper()
    return alnum[:40] if len(alnum) >= 5 else None


def _fetch_datagokr_page(
    client: httpx.Client,
    url: str,
    *,
    service_key: str,
    page_no: int,
    num_of_rows: int = 100,
    max_api_retries: int = 5,
) -> tuple[int, list[dict[str, Any]]]:
    params = {
        "serviceKey": service_key,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
        "type": "json",
    }
    for attempt in range(max_api_retries + 1):
        resp = request_with_retry(client, url, params=params)
        code, msg, total_count, items = _parse_datagokr_json(resp)
        if code in {"00", "0", ""}:
            return total_count, items
        if attempt < max_api_retries and _is_transient_api_error(code, msg):
            time.sleep(min(1.5 * (attempt + 1), 10.0) + random.uniform(0.1, 0.4))
            continue
        raise ApiRequestError(
            f"API 응답 오류 [{code}] {msg} (page={page_no}, url={url})"
        )
    raise ApiRequestError(f"API 재시도 초과 (page={page_no}, url={url})")


def _run_mfds_parallel_full(
    *,
    source_name: str,
    url: str,
    pk_columns: Sequence[str],
    transform: Callable[[dict[str, Any]], dict[str, Any] | None],
    run_mode: str = "full",
    run_date: str | None = None,
    workers: int = 6,
    flush_size: int = 3000,
    min_transform_ratio: float = 0.5,
) -> UpsertStats:
    """Keep-Alive 병렬 페이지 수집 + 단일 스레드 Bronze 아카이빙 및 Hash-Diff UPSERT."""
    key = get_settings().data_go_kr_api_key
    if not key:
        raise ApiRequestError("DATA_GO_KR_API_KEY 환경변수가 비어 있습니다.")

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    num_of_rows = 100

    limits = httpx.Limits(
        max_connections=workers + 4, max_keepalive_connections=workers + 2
    )
    with (
        etl_run(
            source_name,
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        httpx.Client(
            timeout=httpx.Timeout(45.0),
            limits=limits,
            follow_redirects=True,
            headers={"User-Agent": "yak-etl/1.0"},
        ) as client,
        BronzeWriter(source_name, mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_total, first_items = _fetch_datagokr_page(
            client, url, service_key=key, page_no=1, num_of_rows=num_of_rows
        )
        ctx.api_total_count = api_total
        bw.api_total_count = api_total
        ctx.assert_wap_safe(api_total)

        total_pages = math.ceil(api_total / num_of_rows) if api_total > 0 else 0
        print(
            f"[{source_name}] 병렬 수집 시작 "
            f"(api_total={api_total:,}, pages={total_pages:,}, workers={workers})"
        )

        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()

        def _consume(raw_items: list[dict[str, Any]]) -> None:
            for raw in raw_items:
                bw.write(raw)
                rec = transform(raw)
                if rec is None:
                    continue
                k_tup = tuple(rec[c] for c in pk_columns)
                if k_tup in active_keys:
                    continue
                active_keys.add(k_tup)
                buffer.append(rec)
            if len(buffer) >= flush_size:
                ctx.stats.add(
                    upsert_records(
                        "src", source_name, buffer, pk_columns, chunk_size=1500
                    )
                )
                buffer.clear()

        _consume(first_items)

        if total_pages > 1 and first_items:
            window = workers * 4
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for batch_start in range(2, total_pages + 1, window):
                    batch_pages = list(
                        range(batch_start, min(batch_start + window, total_pages + 1))
                    )
                    futures = [
                        (
                            p_no,
                            pool.submit(
                                _fetch_datagokr_page,
                                client,
                                url,
                                service_key=key,
                                page_no=p_no,
                                num_of_rows=num_of_rows,
                            ),
                        )
                        for p_no in batch_pages
                    ]
                    for p_no, fut in futures:
                        _, page_items = fut.result()
                        _consume(page_items)
                        if p_no % 200 == 0 or p_no == total_pages:
                            print(
                                f"  [{source_name}] page={p_no:,}/{total_pages:,} | "
                                f"raw={bw.record_count:,}/{api_total:,} ({time.perf_counter() - started:.1f}s)"
                            )

        if buffer:
            ctx.stats.add(
                upsert_records("src", source_name, buffer, pk_columns, chunk_size=1500)
            )
            buffer.clear()

        if api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] {source_name}: API totalCount={api_total:,} vs 실수집={bw.record_count:,}"
            )

        if (
            min_transform_ratio > 0
            and bw.record_count > 0
            and ctx.stats.fetched < max(1, int(bw.record_count * min_transform_ratio))
        ):
            raise WapViolationError(
                f"[변환 급감 차단] {source_name}: 원본 {bw.record_count:,}건 vs 유효 {ctx.stats.fetched:,}건"
            )

        if active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", source_name, pk_columns, active_keys
            )

        print(
            f"[{source_name}] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"raw={bw.record_count:,}, valid={len(active_keys):,}, "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def transform_safety_letter(raw: dict[str, Any]) -> dict[str, Any] | None:
    letter_no = clean_str(raw.get("SAFT_LETT_NO"))
    title = clean_str(raw.get("TITLE"))
    if not letter_no or not title:
        return None
    return {
        "letter_no": letter_no[:30],
        "title": title,
        "notice_no": _clean_meaningful(raw.get("PBANC_NO"), 60),
        "div_code": _clean_meaningful(raw.get("PBANC_DIVS_CD"), 20),
        "div_name": _clean_meaningful(raw.get("PBANC_DIVS_NM"), 50),
        "notice_date": parse_date(raw.get("PBANC_YMD")),
        "open_start_date": parse_date(raw.get("RLS_BGNG_YMD")),
        "summary": _clean_meaningful(raw.get("SUMRY_CONT")),
        "content": _clean_meaningful(raw.get("PBANC_CONT")),
        "action_detail": _clean_meaningful(raw.get("ACTN_MTTR_CONT")),
        "dept_name": _clean_meaningful(raw.get("CHRG_DEP"), 100),
        "attach_file_url": _clean_meaningful(raw.get("ATTACH_FILE_URL")),
    }


def transform_bundle(raw: dict[str, Any]) -> dict[str, Any] | None:
    trust_seq = _clean_meaningful(raw.get("trustIndutyCode"), 20)
    cnsgn_seq = _clean_meaningful(raw.get("cnsgnItemSeq"), 20)
    if not trust_seq or not cnsgn_seq:
        return None
    return {
        "bundle_key": sha256_key(trust_seq, cnsgn_seq),
        "trust_item_seq": trust_seq,
        "trust_item_name": clean_str(raw.get("trustItemName")),
        "trust_main_ingr": clean_str(raw.get("trustMainingr")),
        "trust_qnt_list": clean_str(raw.get("trustQntList")),
        "trust_entp_name": clean_str(raw.get("trustEntpName")),
        "trust_manuf": clean_str(raw.get("trustManuf")),
        "trust_permit_date": parse_date(raw.get("trustItemPermitDate")),
        "trust_ingr_code": _clean_meaningful(raw.get("trustHiraMainingrCode"), 20),
        "trust_edi_code": _clean_meaningful(raw.get("trustHiraPrductCode"), 20),
        "trust_atc_code": _clean_meaningful(raw.get("trustAtcCode")),
        "trust_cancel_status": _clean_meaningful(raw.get("trustCancelName"), 30),
        "cnsgn_item_seq": cnsgn_seq,
        "cnsgn_item_name": clean_str(raw.get("cnsgnItemName")),
        "cnsgn_entp_name": clean_str(raw.get("cnsgnEntpName")),
        "cnsgn_manuf": clean_str(raw.get("cnsgnManuf")),
        "cnsgn_permit_date": parse_date(raw.get("cnsgnItemPermitDate")),
        "cnsgn_edi_code": _clean_meaningful(raw.get("cnsgnHiraPrductCode"), 20),
        "cnsgn_cancel_status": _clean_meaningful(raw.get("cnsgnCancelName"), 30),
    }


def transform_patent_info(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = _clean_meaningful(raw.get("ITEM_SEQ"), 20)
    if not item_seq:
        return None
    patent_no = _clean_meaningful(raw.get("DOMESTIC_PATENT_NO"), 60)
    inv_title = _clean_meaningful(raw.get("DOMESTIC_INVN_NM"))
    patent_end = parse_date(raw.get("DOMESTIC_END_DATE"))
    pms_end = parse_date(raw.get("PMS_END_DATE"))
    if not patent_no and not inv_title and patent_end is None:
        return None

    patent_no_norm = normalize_patent_no(patent_no)
    page_cat = _clean_meaningful(raw.get("PAGE_GB_NM"), 40)
    patent_type = _clean_meaningful(raw.get("PATENT_GB_CODE"), 40)
    patentee = _clean_meaningful(raw.get("PATENTEE"))
    patent_status = _clean_meaningful(raw.get("DOMESTIC_PATENT_STATUS"), 40)

    pkey = sha256_key(
        item_seq,
        patent_no_norm or patent_no,
        patent_type,
        page_cat,
        inv_title,
        patent_end,
    )
    return {
        "patent_key": pkey,
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "patent_no": patent_no,
        "patent_no_norm": patent_no_norm,
        "page_category": page_cat,
        "patent_type": patent_type,
        "invention_title": inv_title,
        "patentee": patentee,
        "patent_status": patent_status,
        "patent_end_date": patent_end,
        "pms_end_date": pms_end,
    }


def transform_domestic_patent(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = _clean_meaningful(raw.get("PTNT_PRDLST_CRTR_CD"), 20)
    patent_no = _clean_meaningful(raw.get("PTNT_NO"), 60)
    if not item_seq or not patent_no:
        return None
    patent_no_norm = normalize_patent_no(patent_no)
    reg_date = parse_date(raw.get("PTNT_REG_DT"))
    patentee = _clean_meaningful(raw.get("PTHD_NM"))
    dkey = sha256_key(item_seq, patent_no_norm or patent_no, reg_date, patentee)
    return {
        "dom_patent_key": dkey,
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("PRDLST_NM")),
        "ingr_kor_name": _clean_meaningful(raw.get("DRUG_CPNT_KOR_NM")),
        "ingr_eng_name": _clean_meaningful(raw.get("DRUG_CPNT_ENG_NM")),
        "entp_name": clean_str(raw.get("BSSH_NM")),
        "patentee": patentee,
        "patent_no": patent_no,
        "patent_no_norm": patent_no_norm,
        "patent_reg_date": reg_date,
    }


class _RevalItemResolver:
    """허가목록 기반 재평가 품목기준코드(item_seq) 결정적 1:1 매핑기."""

    def __init__(self) -> None:
        self.by_entp_permit_date: dict[tuple[str, str, datetime.date], str | None] = {}
        self.by_biz_name: dict[tuple[str, str], str | None] = {}
        self.by_entp_name: dict[tuple[str, str], str | None] = {}
        self.by_name_date: dict[tuple[str, datetime.date], str | None] = {}

        with get_engine().connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT item_seq, item_name, entp_no, permit_no, biz_reg_no, permit_date "
                    "FROM src.mfds_drug_prmsn_list WHERE NOT is_deleted"
                )
            ).all()

        def _put_unique(store: dict[Any, str | None], key: Any, seq: str) -> None:
            if key in store and store[key] != seq:
                store[key] = None
            else:
                store[key] = seq

        for seq, iname, eno, pno, biz, pdate in rows:
            s_seq = str(seq)
            s_name = (iname or "").strip()
            if eno and pno and pdate:
                _put_unique(
                    self.by_entp_permit_date, (str(eno), str(pno), pdate), s_seq
                )
            if biz and s_name:
                _put_unique(self.by_biz_name, (str(biz), s_name), s_seq)
            if eno and s_name:
                _put_unique(self.by_entp_name, (str(eno), s_name), s_seq)
            if s_name and pdate:
                _put_unique(self.by_name_date, (s_name, pdate), s_seq)

    def resolve(
        self,
        *,
        entp_no: str | None,
        item_no: str | None,
        biz_reg_no: str | None,
        item_name: str | None,
        permit_date: datetime.date | None,
    ) -> str | None:
        if entp_no and item_no and permit_date:
            hit = self.by_entp_permit_date.get((entp_no, item_no, permit_date))
            if hit:
                return hit
        if biz_reg_no and item_name:
            hit = self.by_biz_name.get((biz_reg_no, item_name))
            if hit:
                return hit
        if entp_no and item_name:
            hit = self.by_entp_name.get((entp_no, item_name))
            if hit:
                return hit
        if item_name and permit_date:
            hit = self.by_name_date.get((item_name, permit_date))
            if hit:
                return hit
        return None


def make_revaluation_transformer(
    resolver: _RevalItemResolver | None = None,
) -> Callable[[dict[str, Any]], dict[str, Any] | None]:
    def _transform(raw: dict[str, Any]) -> dict[str, Any] | None:
        item_name = clean_str(raw.get("ITEM_NAME"))
        reeval_type = _clean_meaningful(raw.get("SUBMIT_DOC_CODE_NM"), 100)
        if not item_name and not reeval_type:
            return None

        entp_no = _clean_meaningful(raw.get("ENTP_NO"), 30)
        biz_reg_no = _clean_meaningful(raw.get("BIZRNO"), 20)
        item_no = _clean_meaningful(raw.get("ITEM_NO"), 50)
        permit_date = parse_date(raw.get("ITEM_PERMIT_DATE"))
        result_date = parse_date(raw.get("RESULT_DATE"))
        year_int = parse_int(raw.get("REEVALT_YEAR"))
        reeval_year = (
            year_int if (year_int is not None and 1950 <= year_int <= 2100) else None
        )

        resolved_seq = (
            resolver.resolve(
                entp_no=entp_no,
                item_no=item_no,
                biz_reg_no=biz_reg_no,
                item_name=item_name,
                permit_date=permit_date,
            )
            if resolver is not None
            else None
        )
        rkey = sha256_key(
            entp_no,
            biz_reg_no,
            item_no,
            item_name,
            raw.get("ITEM_PERMIT_DATE"),
            reeval_type,
            raw.get("REEVALT_YEAR"),
            raw.get("RESULT_DATE"),
        )
        return {
            "reval_key": rkey,
            "item_seq": resolved_seq,
            "item_name": item_name,
            "entp_name": clean_str(raw.get("ENTP_NAME")),
            "entp_no": entp_no,
            "biz_reg_no": biz_reg_no,
            "item_no": item_no,
            "class_name": _clean_meaningful(raw.get("CLASS_NO_NM")),
            "permit_date": permit_date,
            "reeval_type": reeval_type,
            "reeval_year": reeval_year,
            "result_date": result_date,
        }

    return _transform


def sync_safety_letters(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_safety_letters",
        url=URL_SAFETY_LETTERS,
        pk_columns=["letter_no"],
        transform=transform_safety_letter,
        run_mode=run_mode,
        run_date=run_date,
        workers=4,
    )


def sync_bundles(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_drug_bundles",
        url=URL_BUNDLES,
        pk_columns=["bundle_key"],
        transform=transform_bundle,
        run_mode=run_mode,
        run_date=run_date,
        workers=6,
    )


def sync_patents(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_drug_patents",
        url=URL_PATENTS,
        pk_columns=["patent_key"],
        transform=transform_patent_info,
        run_mode=run_mode,
        run_date=run_date,
        workers=8,
        flush_size=4000,
        min_transform_ratio=0.0,
    )


def sync_domestic_patents(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_drug_domestic_patents",
        url=URL_DOMESTIC_PATENTS,
        pk_columns=["dom_patent_key"],
        transform=transform_domestic_patent,
        run_mode=run_mode,
        run_date=run_date,
        workers=6,
    )


def sync_revaluations(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    resolver = _RevalItemResolver()
    return _run_mfds_parallel_full(
        source_name="mfds_drug_revaluations",
        url=URL_REVALUATIONS,
        pk_columns=["reval_key"],
        transform=make_revaluation_transformer(resolver),
        run_mode=run_mode,
        run_date=run_date,
        workers=8,
        flush_size=4000,
    )


def _has_korean_term_boundary(haystack: str, pos: int, term_len: int) -> bool:
    if pos > 0 and _HANGUL_RE.match(haystack[pos - 1]):
        return False
    end = pos + term_len
    if end < len(haystack) and _HANGUL_RE.match(haystack[end]):
        # 조사·제형 접미어('은/는/이/가/을/를/의/에/과/와/ 등/정/캡슐/제제/함유')만 허용
        tail = haystack[end : end + 2]
        if not tail.startswith(
            (
                "은",
                "는",
                "이",
                "가",
                "을",
                "를",
                "의",
                "에",
                "과",
                "와",
                "도",
                "정",
                "주",
                "제",
                "함",
            )
        ):
            return False
    return True


def sync_safety_letter_links(
    *,
    item_seqs: Sequence[str] | None = None,
    run_mode: str = "full",
    run_date: str | None = None,
) -> UpsertStats:
    """식약처 안전성 서한(322건) 본문에서 주성분·핵심 제품명을 정밀 탐색해 품목에 매핑."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    engine = get_engine()

    with etl_run(
        "drug_safety_letter_links",
        schema_name="core",
        run_mode=run_mode,
        watermark_to=today,
    ) as ctx:
        with engine.connect() as conn:
            letters = [
                (
                    str(r["letter_no"]),
                    " ".join(
                        str(x) for x in (r["title"], r["summary"], r["content"]) if x
                    ),
                )
                for r in conn.execute(
                    text(
                        "SELECT letter_no, title, summary, content "
                        "FROM src.mfds_safety_letters WHERE NOT is_deleted"
                    )
                )
                .mappings()
                .all()
            ]

            seq_filter = "AND d.item_seq = ANY(:seqs)" if item_seqs is not None else ""
            params: dict[str, Any] = (
                {"seqs": sorted(set(item_seqs))} if item_seqs is not None else {}
            )
            drugs = conn.execute(
                text(
                    f"SELECT d.item_seq, d.item_name FROM src.mfds_drugs d "
                    f"WHERE NOT d.is_deleted {seq_filter}"
                ),
                params,
            ).all()
            ingrs = conn.execute(
                text(
                    "SELECT ci.item_seq, ci.ingr_name FROM core.drug_ingredients ci "
                    "JOIN src.mfds_drugs d ON d.item_seq = ci.item_seq AND NOT d.is_deleted "
                    f"WHERE ci.role = 'MAIN' {seq_filter}"
                ),
                params,
            ).all()

        # 고유 키워드 -> [(item_seq, match_type)] 역색인 구축 후 322개 서한 텍스트만 스캔 (초고속)
        term_to_items: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for seq, item_name in drugs:
            base_prod = (str(item_name or "").split("(")[0].split("[")[0]).strip()
            stem_prod = _DOSAGE_TAIL_RE.sub("", base_prod).strip()
            for cand in {base_prod, stem_prod}:
                if len(cand) >= 4 and cand not in _GENERIC_INGR_STOPWORDS:
                    term_to_items[cand].append((str(seq), "ITEM_NAME"))

        for seq, ingr_name in ingrs:
            raw_ingr = (str(ingr_name or "").split("(")[0]).strip()
            base_ingr = _KOR_SALT_SUFFIX_RE.sub("", raw_ingr).strip()
            for cand in {raw_ingr, base_ingr}:
                if len(cand) >= 3 and cand not in _GENERIC_INGR_STOPWORDS:
                    term_to_items[cand].append((str(seq), "INGREDIENT"))

        matched_pairs: dict[tuple[str, str], tuple[str, str]] = {}
        for term, item_entries in term_to_items.items():
            t_len = len(term)
            for letter_no, full_txt in letters:
                pos = full_txt.find(term)
                while pos != -1:
                    if _has_korean_term_boundary(full_txt, pos, t_len):
                        for seq, mtype in item_entries:
                            key = (seq, letter_no)
                            prev = matched_pairs.get(key)
                            if prev is None or (
                                prev[1] == "INGREDIENT" and mtype == "ITEM_NAME"
                            ):
                                matched_pairs[key] = (term, mtype)
                        break
                    pos = full_txt.find(term, pos + 1)

        links = [
            {
                "item_seq": seq,
                "letter_no": lno,
                "matched_term": term,
                "match_type": mtype,
            }
            for (seq, lno), (term, mtype) in matched_pairs.items()
        ]
        ctx.api_total_count = len(links)

        with engine.begin() as conn:
            if links:
                ctx.stats.add(
                    upsert_records(
                        "core",
                        "drug_safety_letter_links",
                        links,
                        ["item_seq", "letter_no"],
                        chunk_size=1500,
                        conn=conn,
                    )
                )

            conn.execute(text("DROP TABLE IF EXISTS pg_temp._yak_sletter_keep"))
            conn.execute(
                text(
                    "CREATE TEMP TABLE _yak_sletter_keep ON COMMIT DROP AS "
                    "SELECT item_seq, letter_no FROM core.drug_safety_letter_links WHERE FALSE"
                )
            )
            if links:
                ins_sql = text(
                    "INSERT INTO pg_temp._yak_sletter_keep (item_seq, letter_no) VALUES (:i, :l)"
                )
                for s in range(0, len(links), 5000):
                    conn.execute(
                        ins_sql,
                        [
                            {"i": r["item_seq"], "l": r["letter_no"]}
                            for r in links[s : s + 5000]
                        ],
                    )
            if item_seqs is not None:
                res = conn.execute(
                    text(
                        "DELETE FROM core.drug_safety_letter_links t "
                        "WHERE t.item_seq = ANY(:seqs) "
                        "  AND NOT EXISTS ("
                        "      SELECT 1 FROM pg_temp._yak_sletter_keep k "
                        "      WHERE t.item_seq = k.item_seq AND t.letter_no = k.letter_no"
                        "  )"
                    ),
                    {"seqs": sorted(set(item_seqs))},
                )
            else:
                res = conn.execute(
                    text(
                        "DELETE FROM core.drug_safety_letter_links t "
                        "WHERE NOT EXISTS ("
                        "    SELECT 1 FROM pg_temp._yak_sletter_keep k "
                        "    WHERE t.item_seq = k.item_seq AND t.letter_no = k.letter_no"
                        ")"
                    )
                )
            ctx.stats.deleted = int(res.rowcount or 0)

        print(
            f"[drug_safety_letter_links] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"links={len(links):,}, ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def transform_supply_shortage(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = _clean_meaningful(raw.get("ITEM_SEQ"), 20)
    item_name = clean_str(raw.get("ITEM_NAME"))
    entp_name = clean_str(raw.get("ENTP_NAME"))
    if not item_seq and not item_name:
        return None
    biz_reg_no = _clean_meaningful(raw.get("BIZRNO"), 20)
    std_codes_raw = _clean_meaningful(raw.get("EDI_CODE"))
    report_date_raw = _clean_meaningful(raw.get("REPORT_DATE"), 30)
    report_date = parse_date(report_date_raw)
    skey = sha256_key(
        item_seq,
        item_name,
        entp_name,
        biz_reg_no,
        report_date_raw,
        std_codes_raw,
    )
    return {
        "shortage_key": skey,
        "item_seq": item_seq,
        "item_name": item_name,
        "entp_name": entp_name,
        "biz_reg_no": biz_reg_no,
        "std_codes_raw": std_codes_raw,
        "report_date": report_date,
        "report_date_raw": report_date_raw,
    }


def transform_admin_disposition(raw: dict[str, Any]) -> dict[str, Any] | None:
    adm_seq = _clean_meaningful(raw.get("ADM_DISPS_SEQ"), 30)
    entp_name = clean_str(raw.get("ENTP_NAME"))
    disp_detail = _clean_meaningful(raw.get("ADM_DISPS_NAME"))
    if not entp_name and not disp_detail and not adm_seq:
        return None
    if not adm_seq:
        adm_seq = sha256_key(
            entp_name,
            raw.get("ITEM_SEQ"),
            raw.get("LAST_SETTLE_DATE"),
            disp_detail,
        )[:30]
    return {
        "adm_disps_seq": adm_seq,
        "entp_name": entp_name,
        "entp_addr": _clean_meaningful(raw.get("ADDR")),
        "entp_no": _clean_meaningful(raw.get("ENTP_NO"), 30),
        "biz_reg_no": _clean_meaningful(raw.get("BIZRNO"), 20),
        "item_name_raw": _clean_meaningful(raw.get("ITEM_NAME")),
        "item_seq_raw": _clean_meaningful(raw.get("ITEM_SEQ")),
        "violated_law": _clean_meaningful(raw.get("BEF_APPLY_LAW")),
        "disposition_detail": disp_detail,
        "settle_date": parse_date(raw.get("LAST_SETTLE_DATE")),
        "open_end_date": parse_date(raw.get("RLS_END_DATE")),
    }


def sync_supply_shortages(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_supply_shortages",
        url=URL_SUPPLY_SHORTAGES,
        pk_columns=["shortage_key"],
        transform=transform_supply_shortage,
        run_mode=run_mode,
        run_date=run_date,
        workers=4,
    )


def sync_admin_dispositions(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return _run_mfds_parallel_full(
        source_name="mfds_admin_dispositions",
        url=URL_ADMIN_DISPOSITIONS,
        pk_columns=["adm_disps_seq"],
        transform=transform_admin_disposition,
        run_mode=run_mode,
        run_date=run_date,
        workers=4,
    )


def sync_admin_disposition_links(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
) -> UpsertStats:
    """행정처분의 쉼표 구분 ITEM_SEQ를 분해하여 src.mfds_drugs 허가 의약품만 정밀 연결."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    engine = get_engine()

    with etl_run(
        "drug_admin_disposition_links",
        schema_name="core",
        run_mode=run_mode,
        watermark_to=today,
    ) as ctx:
        with engine.connect() as conn:
            disps = (
                conn.execute(
                    text(
                        "SELECT adm_disps_seq, item_seq_raw, item_name_raw, entp_no, biz_reg_no "
                        "FROM src.mfds_admin_dispositions WHERE NOT is_deleted"
                    )
                )
                .mappings()
                .all()
            )
            drugs = conn.execute(
                text(
                    "SELECT item_seq, item_name, entp_no, biz_reg_no "
                    "FROM src.mfds_drugs WHERE NOT is_deleted"
                )
            ).all()

        valid_seqs: set[str] = set()
        by_biz_item: dict[tuple[str, str], str | None] = {}
        by_entp_item: dict[tuple[str, str], str | None] = {}
        for seq, iname, eno, biz in drugs:
            s_seq = str(seq).strip()
            valid_seqs.add(s_seq)
            nm = (str(iname or "")).strip()
            if biz and nm:
                k = (str(biz).strip(), nm)
                by_biz_item[k] = (
                    None if (k in by_biz_item and by_biz_item[k] != s_seq) else s_seq
                )
            if eno and nm:
                k2 = (str(eno).strip(), nm)
                by_entp_item[k2] = (
                    None
                    if (k2 in by_entp_item and by_entp_item[k2] != s_seq)
                    else s_seq
                )

        matched: dict[tuple[str, str], str] = {}
        for row in disps:
            adm_seq = str(row["adm_disps_seq"])
            raw_seqs = str(row["item_seq_raw"] or "")
            hit_any = False
            for tok in re.split(r"[,;/\s]+", raw_seqs):
                t = tok.strip()
                if t and t in valid_seqs:
                    matched[(t, adm_seq)] = "ITEM_SEQ"
                    hit_any = True
            if not hit_any and row["item_name_raw"]:
                biz = str(row["biz_reg_no"] or "").strip()
                eno = str(row["entp_no"] or "").strip()
                for nm_tok in str(row["item_name_raw"]).split(","):
                    nm = nm_tok.strip()
                    if not nm:
                        continue
                    resolved = (by_biz_item.get((biz, nm)) if biz else None) or (
                        by_entp_item.get((eno, nm)) if eno else None
                    )
                    if resolved:
                        matched.setdefault((resolved, adm_seq), "ENTP_ITEM_NAME")

        links = [
            {"item_seq": seq, "adm_disps_seq": adm, "match_type": mtype}
            for (seq, adm), mtype in sorted(matched.items())
        ]
        ctx.api_total_count = len(links)

        with engine.begin() as conn:
            if links:
                ctx.stats.add(
                    upsert_records(
                        "core",
                        "drug_admin_disposition_links",
                        links,
                        ["item_seq", "adm_disps_seq"],
                        chunk_size=1500,
                        conn=conn,
                    )
                )
            conn.execute(text("DROP TABLE IF EXISTS pg_temp._yak_admdisp_keep"))
            conn.execute(
                text(
                    "CREATE TEMP TABLE _yak_admdisp_keep ON COMMIT DROP AS "
                    "SELECT item_seq, adm_disps_seq FROM core.drug_admin_disposition_links WHERE FALSE"
                )
            )
            if links:
                ins_sql = text(
                    "INSERT INTO pg_temp._yak_admdisp_keep (item_seq, adm_disps_seq) VALUES (:i, :a)"
                )
                for s in range(0, len(links), 5000):
                    conn.execute(
                        ins_sql,
                        [
                            {"i": r["item_seq"], "a": r["adm_disps_seq"]}
                            for r in links[s : s + 5000]
                        ],
                    )
            res = conn.execute(
                text(
                    "DELETE FROM core.drug_admin_disposition_links t "
                    "WHERE NOT EXISTS ("
                    "    SELECT 1 FROM pg_temp._yak_admdisp_keep k "
                    "    WHERE t.item_seq = k.item_seq AND t.adm_disps_seq = k.adm_disps_seq"
                    ")"
                )
            )
            ctx.stats.deleted = int(res.rowcount or 0)

        print(
            f"[drug_admin_disposition_links] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"links={len(links):,}, ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 확장 공공 API 5종(안전성서한·묶음·특허·국내특허·재평가) 병렬 ETL"
    )
    parser.add_argument(
        "--target",
        choices=[
            "safety_letters",
            "bundles",
            "patents",
            "domestic_patents",
            "revaluations",
            "supply_shortages",
            "admin_dispositions",
            "all",
        ],
        default="all",
    )
    parser.add_argument("--mode", choices=["full", "daily", "weekly"], default="full")
    parser.add_argument("--run-date", default=None)
    args = parser.parse_args()

    if args.target in {"safety_letters", "all"}:
        sync_safety_letters(run_mode=args.mode, run_date=args.run_date)
        sync_safety_letter_links(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"bundles", "all"}:
        sync_bundles(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"domestic_patents", "all"}:
        sync_domestic_patents(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"patents", "all"}:
        sync_patents(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"revaluations", "all"}:
        sync_revaluations(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"supply_shortages", "all"}:
        sync_supply_shortages(run_mode=args.mode, run_date=args.run_date)
    if args.target in {"admin_dispositions", "all"}:
        sync_admin_dispositions(run_mode=args.mode, run_date=args.run_date)
        sync_admin_disposition_links(run_mode=args.mode, run_date=args.run_date)


if __name__ == "__main__":
    main()
