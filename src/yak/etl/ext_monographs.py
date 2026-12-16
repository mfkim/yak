from __future__ import annotations

import argparse
import datetime
import re
import threading
import time
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from typing import Any

import httpx
from sqlalchemy import text

from yak.bronze import BronzeWriter
from yak.config import get_settings
from yak.db import UpsertStats, get_engine, upsert_records
from yak.http import create_http_client
from yak.ops import etl_run
from yak.utils import clean_str, parse_date

RXNORM_BASE = "https://rxnav.nlm.nih.gov/REST"
OPENFDA_LABEL_URL = "https://api.fda.gov/drug/label.json"

SPLIT_RE = re.compile(r"[|/;·]+")
SPACE_RE = re.compile(r"\s+")
PAREN_RE = re.compile(r"\([^)]*\)")
CONC_SLASH_RE = re.compile(r"\d\s*/\s*[a-zA-Z]")

SALT_SUFFIXES = (
    "dihydrochloride",
    "hydrochloride",
    "monohydrochloride",
    "trihydrate",
    "dihydrate",
    "monohydrate",
    "hemihydrate",
    "sesquihydrate",
    "hydrate",
    "anhydrous",
    "besylate",
    "besilate",
    "camsylate",
    "camsilate",
    "maleate",
    "fumarate",
    "hemifumarate",
    "tartrate",
    "bitartrate",
    "succinate",
    "mesylate",
    "mesilate",
    "tosylate",
    "citrate",
    "sulfate",
    "sulphate",
    "phosphate",
    "acetate",
    "diacetate",
    "benzoate",
    "bromide",
    "hydrobromide",
    "chloride",
    "nitrate",
    "oxalate",
    "lactate",
    "gluconate",
    "propionate",
    "valerate",
    "butyrate",
    "furoate",
    "dipropionate",
    "acetonide",
    "pivalate",
    "stearate",
    "palmitate",
    "tromethamine",
    "meglumine",
    "olamine",
    "orotate",
    "disodium",
    "monosodium",
    "sodium",
    "potassium",
    "calcium",
    "magnesium",
    "zinc",
    "aluminum",
    "aluminium",
    "micronized",
    "microencapsulated",
    "enteric coated",
    "film coated",
    "sugar coated",
    "coated",
    "sustained release",
    "extended release",
    "controlled release",
    "delayed release",
    "solid dispersion",
    "spray-dried",
    "freeze-dried",
    "lyophilized",
    "concentrate",
    "microgranules",
    "granules",
    "granule",
    "granular",
    "pellets",
    "pellet",
    "powder",
    "trituration",
    "triturate",
    "dried",
    "purified",
    "precipitated",
    "crystalline",
)

_NON_ACTIVE_ONLY_WORDS = frozenset(
    {
        "anhydrous",
        "monobasic",
        "dibasic",
        "tribasic",
        "basic",
        "acid",
        "heavy",
        "light",
        "dried",
        "dry",
        "purified",
        "precipitated",
        "crystalline",
        "dl",
        "d",
        "l",
    }
)

SALT_RE = re.compile(
    r"(?:\b(?:"
    + "|".join(re.escape(s) for s in sorted(SALT_SUFFIXES, key=len, reverse=True))
    + r")\b\s*)+$",
    re.IGNORECASE,
)

CLINICAL_FIELDS: tuple[tuple[str, int], ...] = (
    ("mechanism_of_action", 5),
    ("pharmacokinetics", 5),
    ("clinical_pharmacology", 5),
    ("use_in_specific_populations", 5),
    ("drug_interactions", 4),
    ("adverse_reactions", 4),
    ("contraindications", 4),
    ("warnings_and_cautions", 4),
    ("indications_and_usage", 3),
    ("dosage_and_administration", 3),
    ("overdosage", 4),
    ("description", 3),
    ("pregnancy", 3),
    ("pharmacodynamics", 2),
    ("pediatric_use", 2),
    ("geriatric_use", 2),
    ("boxed_warning", 2),
    ("nonclinical_toxicology", 1),
    ("clinical_studies", 2),
    ("recent_major_changes", 1),
)

EXCLUDED_PRODUCT_KEYWORDS = ("HOMEOPATHIC", "ALLERGENIC", "VETERINARY", "ANIMAL")
COMBO_GENERIC_MARKERS = (
    ",",
    ";",
    " AND ",
    " WITH ",
    "MULTIVITAMIN",
    "POLYVITAMIN",
    "MULTIPLE VITAMIN",
)


class RateLimiter:
    """스레드 안전한 최소 호출 간격 제어기."""

    def __init__(self, calls_per_second: float) -> None:
        self._interval = 1.0 / calls_per_second if calls_per_second > 0 else 0.0
        self._lock = threading.Lock()
        self._next_time = 0.0

    def wait(self) -> None:
        if self._interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            sleep_for = self._next_time - now
            if sleep_for > 0:
                self._next_time += self._interval
            else:
                self._next_time = now + self._interval
        if sleep_for > 0:
            time.sleep(sleep_for)


def split_ingr_tokens(raw_value: Any) -> list[tuple[str, str]]:
    """영문 주성분 문자열을 (정규화 토큰, 원문 샘플) 목록으로 분해."""
    s = clean_str(raw_value)
    if not s:
        return []
    # 농도 표기(예: 5mg/mL)의 슬래시는 보호
    protected = CONC_SLASH_RE.sub(lambda m: m.group(0).replace("/", "__SLASH__"), s)
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for part in SPLIT_RE.split(protected):
        sample = part.replace("__SLASH__", "/").strip()
        if not sample:
            continue
        cleaned = PAREN_RE.sub(" ", sample)
        cleaned = SPACE_RE.sub(" ", cleaned).strip().lower()
        if len(cleaned) < 2 or cleaned.isdigit() or cleaned in seen:
            continue
        seen.add(cleaned)
        results.append((cleaned[:255], sample))
    return results


def strip_salt(norm_name: str) -> str:
    """염·수화물·제형 수식어를 제거해 모체 성분명 추출 (무기염 과절단 방어 포함)."""
    base = SALT_RE.sub("", norm_name).strip(" ,;-")
    base = SPACE_RE.sub(" ", base).strip()
    if len(base) < 2:
        return norm_name
    tokens = [t.strip("-,.") for t in base.lower().split() if t.strip("-,.")]
    if not tokens or all(t in _NON_ACTIVE_ONLY_WORDS for t in tokens):
        return norm_name
    return base


def dedupe_section_list(raw_list: Any, *, max_chars: int = 40000) -> str | None:
    if raw_list is None:
        return None
    if isinstance(raw_list, str):
        items = [raw_list]
    elif isinstance(raw_list, list):
        items = [str(x) for x in raw_list if x is not None]
    else:
        return None

    unique: list[str] = []
    seen: set[str] = set()
    for item in items:
        s = item.strip()
        if not s or s in seen:
            continue
        seen.add(s)
        unique.append(s)

    if not unique:
        return None
    joined = "\n\n".join(unique)
    if len(joined) > max_chars:
        return joined[: max_chars - 3].rstrip() + "..."
    return joined


def _assert_allowed_external_url(url: str) -> None:
    lowered = url.lower()
    if "/proprietary" in lowered or "/rxclass" in lowered:
        raise ValueError(f"상업적 라이선스 정책상 금지된 NIH 엔드포인트입니다: {url}")


def _request_json(
    client: httpx.Client,
    url: str,
    params: dict[str, Any] | None = None,
    *,
    limiter: RateLimiter | None = None,
    max_retries: int = 3,
) -> tuple[int, dict[str, Any] | None]:
    _assert_allowed_external_url(url)
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        if limiter is not None:
            limiter.wait()
        try:
            resp = client.get(url, params=params)
            if resp.status_code in {400, 404}:
                return resp.status_code, None
            if resp.status_code in {429, 500, 502, 503, 504}:
                if attempt < max_retries:
                    time.sleep(min(2**attempt, 8))
                    continue
                raise RuntimeError(f"일시 외부 API 오류 HTTP {resp.status_code}: {url}")
            resp.raise_for_status()
            return resp.status_code, resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(min(2**attempt, 8))
                continue
            raise RuntimeError(f"외부 API 요청 실패 ({url}): {exc}") from exc
    raise RuntimeError(f"외부 API 재시도 초과 ({url}): {last_exc}")


def resolve_rxnorm(
    client: httpx.Client,
    norm_name: str,
    base_clean: str,
    *,
    limiter: RateLimiter,
) -> dict[str, Any]:
    """NIH RxNorm에서 공식 Ingredient(IN) RxCUI · USAN 성분명 · 동의어 탐색."""
    queries: list[tuple[str, str]] = [(norm_name, "RXNORM_EXACT")]
    if base_clean and base_clean != norm_name:
        queries.append((base_clean, "SALT_STRIPPED"))

    found_rxcui: str | None = None
    match_method: str | None = None
    for q_name, method in queries:
        status, data = _request_json(
            client,
            f"{RXNORM_BASE}/rxcui.json",
            {"name": q_name, "search": "1"},
            limiter=limiter,
        )
        ids = ((data or {}).get("idGroup") or {}).get("rxnormId") or []
        if status == 200 and ids:
            found_rxcui = str(ids[0])
            match_method = method
            break

    if not found_rxcui:
        return {
            "rxcui": None,
            "rx_ingr_name": None,
            "match_method": None,
            "synonyms": [],
        }

    # IN(Ingredient) 개념으로 승격 시도
    in_rxcui = found_rxcui
    rx_ingr_name: str | None = None
    status, rel_data = _request_json(
        client,
        f"{RXNORM_BASE}/rxcui/{found_rxcui}/related.json",
        {"tty": "IN+MIN+PIN"},
        limiter=limiter,
    )
    if status == 200 and rel_data:
        groups = (rel_data.get("relatedGroup") or {}).get("conceptGroup") or []
        for tty_pref in ("IN", "PIN", "MIN"):
            for grp in groups:
                if grp.get("tty") == tty_pref and grp.get("conceptProperties"):
                    prop = grp["conceptProperties"][0]
                    in_rxcui = str(prop.get("rxcui") or found_rxcui)
                    rx_ingr_name = clean_str(prop.get("name"))
                    if tty_pref == "IN":
                        match_method = "RXNORM_IN"
                    break
            if rx_ingr_name:
                break

    if not rx_ingr_name:
        st_p, p_data = _request_json(
            client,
            f"{RXNORM_BASE}/rxcui/{in_rxcui}/properties.json",
            limiter=limiter,
        )
        if st_p == 200 and p_data:
            rx_ingr_name = clean_str((p_data.get("properties") or {}).get("name"))

    synonyms: list[str] = []
    st_s, s_data = _request_json(
        client,
        f"{RXNORM_BASE}/rxcui/{in_rxcui}/allProperties.json",
        {"prop": "names"},
        limiter=limiter,
    )
    if st_s == 200 and s_data:
        props = ((s_data.get("propConceptGroup") or {}).get("propConcept")) or []
        seen_syn: set[str] = set()
        for prop in props:
            val = clean_str(prop.get("propValue"))
            if val and val.lower() not in seen_syn and len(val) <= 120:
                seen_syn.add(val.lower())
                synonyms.append(val)
                if len(synonyms) >= 40:
                    break

    return {
        "rxcui": in_rxcui,
        "rx_ingr_name": rx_ingr_name,
        "match_method": match_method,
        "synonyms": synonyms,
    }


def _is_valid_single_label(result: dict[str, Any], allowed_bases: set[str]) -> bool:
    openfda = result.get("openfda") or {}
    product_types = " ".join(
        str(x).upper() for x in (openfda.get("product_type") or [])
    )
    if any(kw in product_types for kw in EXCLUDED_PRODUCT_KEYWORDS):
        return False

    generic_names = [str(x).upper() for x in (openfda.get("generic_name") or [])]
    if any(any(marker in g for marker in COMBO_GENERIC_MARKERS) for g in generic_names):
        return False

    substances = [
        strip_salt(SPACE_RE.sub(" ", str(s)).strip().lower())
        for s in (openfda.get("substance_name") or [])
        if str(s).strip()
    ]
    unique_subs = set(substances)
    if len(unique_subs) > 1:
        return False
    if unique_subs and allowed_bases:
        sub = next(iter(unique_subs))
        if not any(sub == b or b in sub or sub in b for b in allowed_bases):
            return False
    return True


def score_fda_label(result: dict[str, Any]) -> tuple[int, str, int]:
    openfda = result.get("openfda") or {}
    product_types = " ".join(
        str(x).upper() for x in (openfda.get("product_type") or [])
    )
    is_rx = 1 if "PRESCRIPTION" in product_types else 0

    score = 0
    for field, weight in CLINICAL_FIELDS:
        if result.get(field):
            score += weight
    eff = str(result.get("effective_time") or "")
    return (is_rx, eff, score)


def _build_or_clause(field: str, names: Sequence[str]) -> str:
    clauses = []
    for name in names:
        escaped = name.replace('"', "").strip()
        if escaped:
            clauses.append(f'{field}:"{escaped}"')
    return "(" + " OR ".join(clauses) + ")" if clauses else ""


def fetch_best_openfda_label(
    client: httpx.Client,
    *,
    rxcui: str | None,
    candidate_names: Sequence[str],
    allowed_bases: set[str],
    limiter: RateLimiter,
    api_key: str | None = None,
) -> dict[str, Any] | None:
    searches: list[str] = []
    if rxcui:
        searches.append(f'openfda.rxcui:"{rxcui}"')
    uniq_names = list(dict.fromkeys(n for n in candidate_names if n))
    if uniq_names:
        sub_clause = _build_or_clause(
            "openfda.substance_name.exact", [n.upper() for n in uniq_names]
        )
        gen_clause = _build_or_clause("openfda.generic_name", uniq_names)
        if sub_clause:
            searches.append(sub_clause)
        if gen_clause:
            searches.append(gen_clause)

    for search_expr in searches:
        params: dict[str, Any] = {"search": search_expr, "limit": 20}
        if api_key:
            params["api_key"] = api_key
        status, data = _request_json(client, OPENFDA_LABEL_URL, params, limiter=limiter)
        if status != 200 or not data:
            continue
        results = data.get("results") or []
        valid = [
            r
            for r in results
            if isinstance(r, dict) and _is_valid_single_label(r, allowed_bases)
        ]
        if valid:
            valid.sort(key=score_fda_label, reverse=True)
            return valid[0]
    return None


def build_monograph_record(
    label: dict[str, Any],
    *,
    rxcui: str | None,
    rx_ingr_name: str | None,
    rx_synonyms: Sequence[str],
    fallback_name: str,
) -> dict[str, Any]:
    openfda = label.get("openfda") or {}
    unii_list = openfda.get("unii") or []
    unii = clean_str(unii_list[0]) if unii_list else None
    fda_rxcuis = openfda.get("rxcui") or []
    resolved_rxcui = rxcui or (clean_str(fda_rxcuis[0]) if fda_rxcuis else None)

    sub_list = openfda.get("substance_name") or []
    canonical_name = (
        rx_ingr_name or (clean_str(sub_list[0]) if sub_list else None) or fallback_name
    )
    monograph_key = (unii or canonical_name.lower())[:255]

    syn_pool = list(rx_synonyms) + [str(x) for x in (openfda.get("generic_name") or [])]
    synonyms = list(dict.fromkeys(s.strip() for s in syn_pool if s and s.strip()))[:50]

    _, _, section_score = score_fda_label(label)
    record: dict[str, Any] = {
        "monograph_key": monograph_key,
        "unii": unii[:20] if unii else None,
        "rxcui": resolved_rxcui[:20] if resolved_rxcui else None,
        "canonical_name": canonical_name,
        "synonyms": synonyms or None,
        "pharm_class_epc": openfda.get("pharm_class_epc") or None,
        "pharm_class_moa": openfda.get("pharm_class_moa") or None,
        "pharm_class_cs": openfda.get("pharm_class_cs") or None,
        "fda_set_id": clean_str(label.get("set_id")),
        "fda_spl_id": clean_str(label.get("id")),
        "fda_effective_date": parse_date(label.get("effective_time")),
        "fda_product_type": clean_str((openfda.get("product_type") or [None])[0]),
        "fda_brand_name": clean_str((openfda.get("brand_name") or [None])[0]),
        "fda_generic_name": clean_str((openfda.get("generic_name") or [None])[0]),
        "fda_route": openfda.get("route") or None,
        "is_single_ingredient_label": True,
        "section_score": max(0, min(section_score, 32767)),
    }
    for field, _weight in CLINICAL_FIELDS:
        record[field] = dedupe_section_list(label.get(field))
    return record


def seed_global_map() -> UpsertStats:
    """국내 정상 품목 영문 주성분 토큰을 추출해 src.ext_ingr_global_map 시드 (기존 매칭 보존)."""
    engine = get_engine()
    with engine.connect() as conn:
        drug_rows = conn.execute(
            text(
                "SELECT COALESCE(NULLIF(BTRIM(m.main_ingr_eng), ''), pl.main_ingr_eng) AS ingr_eng "
                "FROM src.mfds_drugs m "
                "LEFT JOIN src.mfds_drug_prmsn_list pl "
                "  ON pl.item_seq = m.item_seq AND NOT pl.is_deleted "
                "WHERE NOT m.is_deleted"
            )
        ).all()
        existing_rows = {
            row["raw_ingr_norm"]: dict(row)
            for row in conn.execute(
                text(
                    "SELECT raw_ingr_norm, base_name_clean, rxcui, rx_ingr_name, unii, "
                    "       monograph_key, match_method, status, error_message "
                    "FROM src.ext_ingr_global_map"
                )
            )
            .mappings()
            .all()
        }

    counts: Counter[str] = Counter()
    samples: dict[str, str] = {}
    for (ingr_eng,) in drug_rows:
        for norm, sample in split_ingr_tokens(ingr_eng):
            counts[norm] += 1
            samples.setdefault(norm, sample)

    records: list[dict[str, Any]] = []
    for norm, cnt in counts.most_common():
        prev = existing_rows.get(norm)
        if prev:
            recomputed = strip_salt(norm)
            improved_not_found = prev["status"] == "NOT_FOUND" and recomputed != (
                prev["base_name_clean"] or ""
            )
            records.append(
                {
                    "raw_ingr_norm": norm,
                    "raw_ingr_sample": samples[norm],
                    "drug_count": cnt,
                    "base_name_clean": (
                        recomputed
                        if improved_not_found or not prev["base_name_clean"]
                        else prev["base_name_clean"]
                    ),
                    "rxcui": None if improved_not_found else prev["rxcui"],
                    "rx_ingr_name": None
                    if improved_not_found
                    else prev["rx_ingr_name"],
                    "unii": None if improved_not_found else prev["unii"],
                    "monograph_key": None
                    if improved_not_found
                    else prev["monograph_key"],
                    "match_method": None
                    if improved_not_found
                    else prev["match_method"],
                    "status": "PENDING" if improved_not_found else prev["status"],
                    "error_message": None
                    if improved_not_found
                    else prev["error_message"],
                }
            )
        else:
            records.append(
                {
                    "raw_ingr_norm": norm,
                    "raw_ingr_sample": samples[norm],
                    "drug_count": cnt,
                    "base_name_clean": strip_salt(norm),
                    "rxcui": None,
                    "rx_ingr_name": None,
                    "unii": None,
                    "monograph_key": None,
                    "match_method": None,
                    "status": "PENDING",
                    "error_message": None,
                }
            )

    stats = upsert_records(
        "src", "ext_ingr_global_map", records, ["raw_ingr_norm"], chunk_size=1000
    )
    print(
        f"[ext_ingr_global_map 시드] 총 {len(records):,} 토큰 | "
        f"신규={stats.inserted:,}, 갱신={stats.updated:,}, 무변경={stats.unchanged:,}"
    )
    return stats


def _fetch_token_worker(
    row: dict[str, Any],
    *,
    rx_limiter: RateLimiter,
    fda_limiter: RateLimiter,
    openfda_api_key: str | None,
) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]:
    norm = str(row["raw_ingr_norm"])
    base_clean = str(row.get("base_name_clean") or strip_salt(norm))
    map_rec = {
        "raw_ingr_norm": norm,
        "raw_ingr_sample": row["raw_ingr_sample"],
        "drug_count": int(row["drug_count"]),
        "base_name_clean": base_clean,
        "rxcui": None,
        "rx_ingr_name": None,
        "unii": None,
        "monograph_key": None,
        "match_method": None,
        "status": "NOT_FOUND",
        "error_message": None,
    }

    try:
        with create_http_client(timeout=20.0) as client:
            rx = resolve_rxnorm(client, norm, base_clean, limiter=rx_limiter)
            map_rec["rxcui"] = rx["rxcui"]
            map_rec["rx_ingr_name"] = rx["rx_ingr_name"]
            map_rec["match_method"] = rx["match_method"]

            candidate_names = [n for n in (rx["rx_ingr_name"], base_clean, norm) if n]
            allowed_bases = {strip_salt(n.lower()) for n in candidate_names if n}

            label = fetch_best_openfda_label(
                client,
                rxcui=rx["rxcui"],
                candidate_names=candidate_names,
                allowed_bases=allowed_bases,
                limiter=fda_limiter,
                api_key=openfda_api_key,
            )

            if label is None:
                map_rec["status"] = "NO_FDA_LABEL" if rx["rxcui"] else "NOT_FOUND"
                return map_rec, None, None

            mono = build_monograph_record(
                label,
                rxcui=rx["rxcui"],
                rx_ingr_name=rx["rx_ingr_name"],
                rx_synonyms=rx["synonyms"],
                fallback_name=base_clean or norm,
            )
            map_rec["unii"] = mono["unii"]
            map_rec["rxcui"] = mono["rxcui"]
            map_rec["monograph_key"] = mono["monograph_key"]
            map_rec["match_method"] = map_rec["match_method"] or "DIRECT"
            map_rec["status"] = "MATCHED"
            return map_rec, mono, label
    except (httpx.HTTPError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        map_rec["status"] = "ERROR"
        map_rec["error_message"] = f"{type(exc).__name__}: {exc}"[:500]
        return map_rec, None, None


def run_monograph_etl(
    *,
    run_date: str | None = None,
    run_mode: str = "full",
    limit: int | None = None,
    workers: int = 4,
    retry_errors: bool = False,
    refresh_days: int | None = None,
) -> UpsertStats:
    """RxNorm(비독점) + OpenFDA 병렬 수집 -> Bronze 원본 저장 -> src 2종 체크포인트 적재."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    settings = get_settings()
    seed_global_map()

    statuses = ["PENDING", "ERROR"] if retry_errors else ["PENDING"]
    with get_engine().connect() as conn:
        params: dict[str, Any] = {"statuses": statuses}
        where_cond = "status = ANY(:statuses)"
        if refresh_days is not None and refresh_days > 0:
            params["stale_cutoff"] = datetime.datetime.now(
                datetime.UTC
            ) - datetime.timedelta(days=refresh_days)
            where_cond = (
                f"({where_cond} OR (status = 'MATCHED' AND updated_at < :stale_cutoff))"
            )
        sql = (
            "SELECT raw_ingr_norm, raw_ingr_sample, drug_count, base_name_clean "
            "FROM src.ext_ingr_global_map "
            f"WHERE NOT is_deleted AND {where_cond} "
            "ORDER BY (status = 'PENDING') DESC, drug_count DESC, updated_at ASC, raw_ingr_norm"
        )
        if limit is not None:
            sql += " LIMIT :lim"
            params["lim"] = limit
        targets = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]

    started = time.perf_counter()
    rx_limiter = RateLimiter(10.0)
    fda_limiter = RateLimiter(3.5 if settings.openfda_api_key else 0.6)

    with (
        etl_run(
            "ext_ingr_monographs",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        BronzeWriter("ext_ingr_global_map", mode="full", run_date=today) as bw_map,
        BronzeWriter("ext_ingr_monographs", mode="full", run_date=today) as bw_mono,
    ):
        ctx.api_total_count = len(targets)
        ctx.bronze_path = bw_mono.relative_path
        bw_map.api_total_count = len(targets)
        print(
            f"[ext_ingr_monographs] 수집 시작 (대상 토큰={len(targets):,}, "
            f"workers={workers}, fda_key={'YES' if settings.openfda_api_key else 'NO'})"
        )

        map_buf: list[dict[str, Any]] = []
        mono_buf: list[dict[str, Any]] = []
        done_cnt = 0
        matched_cnt = 0

        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending: set[
                Future[
                    tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]
                ]
            ] = set()
            it = iter(targets)

            def _submit_next() -> bool:
                try:
                    row = next(it)
                except StopIteration:
                    return False
                pending.add(
                    pool.submit(
                        _fetch_token_worker,
                        row,
                        rx_limiter=rx_limiter,
                        fda_limiter=fda_limiter,
                        openfda_api_key=settings.openfda_api_key,
                    )
                )
                return True

            for _ in range(workers * 2):
                if not _submit_next():
                    break

            while pending:
                completed, pending = wait(pending, return_when=FIRST_COMPLETED)
                for fut in completed:
                    map_rec, mono_rec, raw_label = fut.result()
                    done_cnt += 1
                    bw_map.write(map_rec)
                    map_buf.append(map_rec)
                    if mono_rec is not None:
                        matched_cnt += 1
                        mono_buf.append(mono_rec)
                        if raw_label is not None:
                            bw_mono.write(
                                {
                                    "monograph_key": mono_rec["monograph_key"],
                                    "label": raw_label,
                                }
                            )
                    _submit_next()

                if len(map_buf) >= 25:
                    upsert_records(
                        "src", "ext_ingr_global_map", map_buf, ["raw_ingr_norm"]
                    )
                    map_buf.clear()
                    if mono_buf:
                        ctx.stats.add(
                            upsert_records(
                                "src",
                                "ext_ingr_monographs",
                                mono_buf,
                                ["monograph_key"],
                            )
                        )
                        mono_buf.clear()
                    print(
                        f"  [ext_ingr_monographs] {done_cnt:,}/{len(targets):,} 처리 "
                        f"(matched={matched_cnt:,}, elapsed={time.perf_counter() - started:.1f}s)"
                    )

        if map_buf:
            upsert_records("src", "ext_ingr_global_map", map_buf, ["raw_ingr_norm"])
        if mono_buf:
            ctx.stats.add(
                upsert_records(
                    "src", "ext_ingr_monographs", mono_buf, ["monograph_key"]
                )
            )
        if refresh_days is not None and targets:
            with get_engine().begin() as conn:
                conn.execute(
                    text(
                        "UPDATE src.ext_ingr_global_map SET updated_at = NOW() "
                        "WHERE raw_ingr_norm = ANY(:norms)"
                    ),
                    {"norms": [str(t["raw_ingr_norm"]) for t in targets]},
                )
        bw_mono.api_total_count = matched_cnt

        print(
            f"[ext_ingr_monographs] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"처리={done_cnt:,}, 매칭={matched_cnt:,}, ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}"
        )
        return ctx.stats


def rebuild_drug_monograph_links(
    *,
    item_seqs: Sequence[str] | None = None,
    run_mode: str = "full",
    run_date: str | None = None,
) -> UpsertStats:
    """국내 품목(item_seq) ↔ src.ext_ingr_monographs N:M 브릿지(core.drug_monograph_links) 구축."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    engine = get_engine()

    with etl_run(
        "drug_monograph_links",
        schema_name="core",
        run_mode=run_mode,
        watermark_to=today,
    ) as ctx:
        with engine.connect() as conn:
            token_to_mono = {
                r[0]: r[1]
                for r in conn.execute(
                    text(
                        "SELECT g.raw_ingr_norm, g.monograph_key "
                        "FROM src.ext_ingr_global_map g "
                        "JOIN src.ext_ingr_monographs m "
                        "  ON m.monograph_key = g.monograph_key AND NOT m.is_deleted "
                        "WHERE NOT g.is_deleted AND g.status = 'MATCHED'"
                    )
                ).all()
            }

            if item_seqs is not None:
                target_seqs = sorted(set(item_seqs))
                drug_rows = conn.execute(
                    text(
                        "SELECT m.item_seq, "
                        "       COALESCE(NULLIF(BTRIM(m.main_ingr_eng), ''), pl.main_ingr_eng) AS ingr_eng "
                        "FROM src.mfds_drugs m "
                        "LEFT JOIN src.mfds_drug_prmsn_list pl "
                        "  ON pl.item_seq = m.item_seq AND NOT pl.is_deleted "
                        "WHERE NOT m.is_deleted AND m.item_seq = ANY(:seqs)"
                    ),
                    {"seqs": target_seqs},
                ).all()
            else:
                target_seqs = None
                drug_rows = conn.execute(
                    text(
                        "SELECT m.item_seq, "
                        "       COALESCE(NULLIF(BTRIM(m.main_ingr_eng), ''), pl.main_ingr_eng) AS ingr_eng "
                        "FROM src.mfds_drugs m "
                        "LEFT JOIN src.mfds_drug_prmsn_list pl "
                        "  ON pl.item_seq = m.item_seq AND NOT pl.is_deleted "
                        "WHERE NOT m.is_deleted"
                    )
                ).all()

        links: list[dict[str, Any]] = []
        for item_seq, ingr_eng in drug_rows:
            seen_keys: set[str] = set()
            order = 0
            for norm, _sample in split_ingr_tokens(ingr_eng):
                mkey = token_to_mono.get(norm)
                if not mkey or mkey in seen_keys:
                    continue
                seen_keys.add(mkey)
                order += 1
                links.append(
                    {
                        "item_seq": str(item_seq),
                        "monograph_key": mkey,
                        "raw_ingr_norm": norm,
                        "display_order": order,
                    }
                )

        ctx.api_total_count = len(links)
        with engine.begin() as conn:
            if links:
                ctx.stats.add(
                    upsert_records(
                        "core",
                        "drug_monograph_links",
                        links,
                        ["item_seq", "monograph_key"],
                        chunk_size=1500,
                        conn=conn,
                    )
                )

            conn.execute(text("DROP TABLE IF EXISTS pg_temp._yak_mono_keep"))
            conn.execute(
                text(
                    "CREATE TEMP TABLE _yak_mono_keep ON COMMIT DROP AS "
                    "SELECT item_seq, monograph_key FROM core.drug_monograph_links WHERE FALSE"
                )
            )
            if links:
                ins_sql = text(
                    "INSERT INTO pg_temp._yak_mono_keep (item_seq, monograph_key) VALUES (:i, :m)"
                )
                for start in range(0, len(links), 5000):
                    chunk = [
                        {"i": r["item_seq"], "m": r["monograph_key"]}
                        for r in links[start : start + 5000]
                    ]
                    conn.execute(ins_sql, chunk)

            if target_seqs is not None:
                res = conn.execute(
                    text(
                        "DELETE FROM core.drug_monograph_links t "
                        "WHERE t.item_seq = ANY(:seqs) "
                        "  AND NOT EXISTS ("
                        "      SELECT 1 FROM pg_temp._yak_mono_keep k "
                        "      WHERE t.item_seq = k.item_seq AND t.monograph_key = k.monograph_key"
                        "  )"
                    ),
                    {"seqs": target_seqs},
                )
            else:
                res = conn.execute(
                    text(
                        "DELETE FROM core.drug_monograph_links t "
                        "WHERE NOT EXISTS ("
                        "    SELECT 1 FROM pg_temp._yak_mono_keep k "
                        "    WHERE t.item_seq = k.item_seq AND t.monograph_key = k.monograph_key"
                        ")"
                    )
                )
            ctx.stats.deleted = int(res.rowcount or 0)

        print(
            f"[drug_monograph_links] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"links={len(links):,}, ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="해외 NIH RxNorm + OpenFDA 모노그래프 ETL"
    )
    parser.add_argument(
        "--mode", choices=["full", "weekly", "links-only"], default="full"
    )
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    parser.add_argument(
        "--limit", type=int, default=None, help="수집 토큰 상한 (테스트/분할 실행용)"
    )
    parser.add_argument("--workers", type=int, default=4, help="병렬 워커 수")
    parser.add_argument(
        "--retry-errors", action="store_true", help="이전 ERROR 토큰 재시도"
    )
    parser.add_argument(
        "--refresh-days",
        type=int,
        default=None,
        help="기존 MATCHED 성분 재검증 주기(일)",
    )
    args = parser.parse_args()

    if args.mode != "links-only":
        run_monograph_etl(
            run_date=args.run_date,
            run_mode=args.mode,
            limit=args.limit,
            workers=args.workers,
            retry_errors=args.retry_errors,
            refresh_days=args.refresh_days,
        )
    rebuild_drug_monograph_links(
        run_mode="full" if args.mode == "links-only" else args.mode,
        run_date=args.run_date,
    )


if __name__ == "__main__":
    main()
