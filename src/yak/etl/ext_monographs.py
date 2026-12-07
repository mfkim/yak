from __future__ import annotations

import argparse
import json
import os
import re
import threading
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait

import httpx
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from yak.db import get_engine, upsert_dataframe

load_dotenv()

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
    "solid dispersion",
    "concentrate",
)

SALT_RE = re.compile(
    r"(?:\b(?:" + "|".join(re.escape(s) for s in SALT_SUFFIXES) + r")\b\s*)+$",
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

CORE_QUALITY_FIELDS = (
    "mechanism_of_action",
    "pharmacokinetics",
    "clinical_pharmacology",
    "use_in_specific_populations",
    "indications_and_usage",
    "dosage_and_administration",
    "adverse_reactions",
    "contraindications",
    "warnings_and_cautions",
    "drug_interactions",
    "overdosage",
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

MONOGRAPH_COLUMNS = (
    "monograph_key",
    "unii",
    "rxcui",
    "canonical_name",
    "synonyms",
    "pharm_class_epc",
    "pharm_class_moa",
    "pharm_class_cs",
    "fda_set_id",
    "fda_spl_id",
    "fda_effective_time",
    "fda_product_type",
    "fda_brand_name",
    "fda_generic_name",
    "fda_route",
    "is_single_ingredient_label",
    "section_score",
    "boxed_warning",
    "description",
    "indications_and_usage",
    "dosage_and_administration",
    "contraindications",
    "warnings_and_cautions",
    "adverse_reactions",
    "drug_interactions",
    "use_in_specific_populations",
    "pregnancy",
    "pediatric_use",
    "geriatric_use",
    "overdosage",
    "clinical_pharmacology",
    "mechanism_of_action",
    "pharmacodynamics",
    "pharmacokinetics",
    "nonclinical_toxicology",
    "clinical_studies",
    "recent_major_changes",
)

UPSERT_MONOGRAPH_SQL = text(
    f"""
    INSERT INTO ext_ingr_monographs ({", ".join(MONOGRAPH_COLUMNS)})
    VALUES ({", ".join(f":{c}" for c in MONOGRAPH_COLUMNS)})
    ON CONFLICT (monograph_key) DO UPDATE SET
        {", ".join(f"{c} = EXCLUDED.{c}" for c in MONOGRAPH_COLUMNS if c != "monograph_key")},
        loaded_at = NOW()
    """
)


class RateLimiter:
    """스레드 안전한 최소 호출 간격 제어기."""

    def __init__(self, min_interval: float) -> None:
        self._min_interval = min_interval
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def wait(self) -> None:
        if self._min_interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            sleep_for = self._next_allowed - now
            if sleep_for > 0:
                self._next_allowed += self._min_interval
            else:
                self._next_allowed = now + self._min_interval
                sleep_for = 0.0
        if sleep_for > 0:
            time.sleep(sleep_for)


def split_ingr_tokens(raw_value: object) -> list[str]:
    if not isinstance(raw_value, str) or not raw_value.strip():
        return []
    tokens: list[str] = []
    seen: set[str] = set()
    for part in SPLIT_RE.split(raw_value):
        cleaned = SPACE_RE.sub(" ", part).strip()
        if not cleaned or len(cleaned) < 2:
            continue
        norm = cleaned.lower()
        if norm not in seen:
            seen.add(norm)
            tokens.append(cleaned)
    return tokens


def strip_salt(norm_name: str) -> str:
    s = PAREN_RE.sub(" ", norm_name)
    s = SPACE_RE.sub(" ", s).strip()
    prev = None
    while prev != s:
        prev = s
        s = SALT_RE.sub("", s).strip(" ,.-")
    return s or norm_name


def dedupe_section_list(raw_list: object, max_chars: int = 40000) -> str | None:
    """OpenFDA SPL 배열에서 앞선 원소와 중복되는 하위 절 텍스트를 제거해 결합한다."""
    if not raw_list:
        return None
    if isinstance(raw_list, str):
        items = [raw_list]
    elif isinstance(raw_list, list):
        items = [str(x) for x in raw_list if isinstance(x, str) and x.strip()]
    else:
        return None
    if not items:
        return None

    kept: list[str] = []
    for item in items:
        cleaned = SPACE_RE.sub(" ", item).strip()
        if not cleaned:
            continue
        probe = cleaned[: min(120, len(cleaned))]
        if any(probe in prev for prev in kept):
            continue
        kept.append(cleaned)

    joined = "\n\n".join(kept).strip()
    if not joined:
        return None
    return joined[:max_chars]


def _request_json(
    client: httpx.Client,
    url: str,
    params: dict[str, object],
    limiter: RateLimiter | None = None,
    max_retries: int = 3,
) -> tuple[int, dict | None]:
    for attempt in range(1, max_retries + 1):
        if limiter is not None:
            limiter.wait()
        try:
            resp = client.get(url, params=params, timeout=20.0)
            if resp.status_code == 404:
                return 404, None
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2.0 * attempt)
                continue
            resp.raise_for_status()
            return resp.status_code, resp.json()
        except httpx.HTTPError, ValueError:
            if attempt < max_retries:
                time.sleep(1.0 * attempt)
            else:
                return 0, None
    return 0, None


def resolve_rxnorm(
    client: httpx.Client,
    raw_norm: str,
    base_clean: str,
    limiter: RateLimiter,
) -> tuple[str | None, str | None, list[str], list[str], str | None]:
    """NIH RxNorm으로 공식 성분명(IN/PIN), RxCUI, 조회 후보명, 동의어를 조회한다."""
    candidates = [(raw_norm, "RXNORM_EXACT")]
    if base_clean and base_clean != raw_norm:
        candidates.append((base_clean, "SALT_STRIPPED"))

    found_rxcui: str | None = None
    match_method: str | None = None

    for query, method in candidates:
        status, data = _request_json(
            client,
            f"{RXNORM_BASE}/rxcui.json",
            {"name": query, "search": 2},
            limiter=limiter,
        )
        if status == 200 and data:
            ids = data.get("idGroup", {}).get("rxnormId") or []
            if ids:
                found_rxcui = str(ids[0])
                match_method = method
                break

    if not found_rxcui:
        return None, None, [], [], None

    direct_name: str | None = None
    tty = ""
    status, prop_data = _request_json(
        client,
        f"{RXNORM_BASE}/rxcui/{found_rxcui}/properties.json",
        {},
        limiter=limiter,
    )
    if status == 200 and prop_data:
        props = prop_data.get("properties") or {}
        tty = str(props.get("tty") or "")
        if props.get("name"):
            direct_name = str(props["name"])

    in_rxcui = found_rxcui
    in_name = direct_name
    if tty != "IN":
        status, rel_data = _request_json(
            client,
            f"{RXNORM_BASE}/rxcui/{found_rxcui}/related.json",
            {"tty": "IN"},
            limiter=limiter,
        )
        if status == 200 and rel_data:
            groups = rel_data.get("relatedGroup", {}).get("conceptGroup") or []
            for grp in groups:
                cprops = grp.get("conceptProperties") or []
                if cprops:
                    in_rxcui = str(cprops[0]["rxcui"])
                    in_name = str(cprops[0]["name"])
                    match_method = "RXNORM_IN"
                    break

    check_names = [n.lower() for n in (direct_name, in_name) if n]
    if any("allergenic" in n for n in check_names) and "allergen" not in raw_norm:
        return None, None, [], [], None

    rx_query_names: list[str] = []
    for n in (direct_name, in_name):
        if n and n.lower() not in {x.lower() for x in rx_query_names}:
            rx_query_names.append(n)

    synonyms: list[str] = []
    status, syn_data = _request_json(
        client,
        f"{RXNORM_BASE}/rxcui/{in_rxcui}/allProperties.json",
        {"prop": "names"},
        limiter=limiter,
    )
    if status == 200 and syn_data:
        seen_syn = {n.lower() for n in rx_query_names}
        prop_list = syn_data.get("propConceptGroup", {}).get("propConcept") or []
        for item in prop_list:
            val = str(item.get("propValue") or "").strip()
            if val and len(val) <= 80 and val.lower() not in seen_syn:
                seen_syn.add(val.lower())
                synonyms.append(val)
                if len(synonyms) >= 20:
                    break

    preferred_name = direct_name if (tty == "PIN" and direct_name) else in_name
    return in_rxcui, preferred_name, rx_query_names, synonyms, match_method


def _is_valid_single_label(result: dict, allowed_bases: set[str]) -> bool:
    ofda = result.get("openfda") or {}
    prod_types = " ".join(str(p).upper() for p in (ofda.get("product_type") or []))
    if any(kw in prod_types for kw in EXCLUDED_PRODUCT_KEYWORDS):
        return False

    substances = [
        str(s).strip().upper() for s in (ofda.get("substance_name") or []) if s
    ]
    uniis = [str(u).strip().upper() for u in (ofda.get("unii") or []) if u]
    generics = [str(g).strip().upper() for g in (ofda.get("generic_name") or []) if g]

    if len(substances) != 1 or len(uniis) != 1:
        return False
    if "ALLERGENIC" in substances[0]:
        return False

    gen_str = generics[0] if generics else ""
    if gen_str:
        if any(m in gen_str for m in COMBO_GENERIC_MARKERS):
            return False
        if "/" in gen_str and not CONC_SLASH_RE.search(gen_str):
            return False

    sub_str = substances[0]
    sub_base = strip_salt(sub_str.lower()).upper()
    gen_base = strip_salt(gen_str.lower()).upper() if gen_str else ""

    return any(
        cand in (sub_str, sub_base, gen_str, gen_base) for cand in allowed_bases if cand
    )


def score_fda_label(result: dict) -> tuple[int, str, int]:
    ofda = result.get("openfda") or {}
    score = 50
    prod_types = [str(p).upper() for p in (ofda.get("product_type") or [])]
    if any("PRESCRIPTION" in p for p in prod_types):
        score += 30

    for field, weight in CLINICAL_FIELDS:
        if result.get(field):
            score += weight
    if not result.get("warnings_and_cautions") and result.get("warnings"):
        score += 2

    core_hits = sum(1 for f in CORE_QUALITY_FIELDS if result.get(f))
    eff_time = str(result.get("effective_time") or "00000000")
    return score, eff_time, core_hits


def _build_or_clause(field: str, names: list[str], include_title: bool = False) -> str:
    quoted: list[str] = []
    seen: set[str] = set()
    for n in names:
        clean = n.strip().replace('"', "").replace("\\", "")
        if not clean:
            continue
        variants = [clean.upper()]
        if include_title:
            variants.append(clean.title())
        for v in variants:
            if v not in seen:
                seen.add(v)
                quoted.append(f'"{v}"')
    if not quoted:
        return ""
    return f"{field}:({' OR '.join(quoted)})"


def fetch_best_openfda_label(
    client: httpx.Client,
    api_key: str,
    query_names: list[str],
    limiter: RateLimiter,
) -> tuple[dict | None, int]:
    allowed_bases: set[str] = set()
    for q in query_names:
        c = SPACE_RE.sub(" ", q).strip()
        if c:
            allowed_bases.add(c.upper())
            allowed_bases.add(strip_salt(c.lower()).upper())

    gen_exact = _build_or_clause(
        "openfda.generic_name.exact", query_names, include_title=True
    )
    sub_exact = _build_or_clause(
        "openfda.substance_name.exact", query_names, include_title=False
    )
    if not gen_exact:
        return None, 0

    tier_exprs = (
        (
            f'{gen_exact} AND openfda.product_type:"HUMAN PRESCRIPTION DRUG" '
            "AND (_exists_:clinical_pharmacology OR _exists_:mechanism_of_action "
            "OR _exists_:pharmacokinetics)"
        ),
        f'({gen_exact} OR {sub_exact}) AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"',
        f'{gen_exact} AND openfda.product_type:"HUMAN OTC DRUG"',
    )

    for expr in tier_exprs:
        params: dict[str, object] = {"search": expr, "limit": 10}
        if api_key:
            params["api_key"] = api_key

        status, data = _request_json(client, OPENFDA_LABEL_URL, params, limiter=limiter)
        if status != 200 or not data or not data.get("results"):
            continue

        best_res: dict | None = None
        best_rank: tuple[int, str] = (-1, "")

        for res in data["results"]:
            if not _is_valid_single_label(res, allowed_bases):
                continue
            sc, eff_time, core_hits = score_fda_label(res)
            if core_hits < 2 or sc < 55:
                continue
            if (sc, eff_time) > best_rank:
                best_rank = (sc, eff_time)
                best_res = res

        if best_res is not None:
            return best_res, best_rank[0]

    return None, 0


def build_monograph_record(
    label: dict,
    section_score: int,
    rxcui: str | None,
    rx_name: str | None,
    rx_synonyms: list[str],
    fallback_name: str,
) -> dict[str, object]:
    ofda = label.get("openfda") or {}
    substances = ofda.get("substance_name") or []
    unii_list = ofda.get("unii") or []
    unii = str(unii_list[0]).strip() if unii_list else None

    canonical = (
        rx_name or (str(substances[0]).title() if substances else None) or fallback_name
    )
    monograph_key = unii if unii else canonical.lower()

    syn_list: list[str] = []
    seen_syn = {canonical.lower()}
    for cand in [*rx_synonyms, *substances, *(ofda.get("generic_name") or [])]:
        val = str(cand).strip()
        if val and val.lower() not in seen_syn:
            seen_syn.add(val.lower())
            syn_list.append(val)

    def _clean_tags(key: str) -> str | None:
        vals = ofda.get(key) or []
        cleaned = [re.sub(r"\s*\[[^\]]+\]\s*$", "", str(v)).strip() for v in vals if v]
        dedup = list(dict.fromkeys(cleaned))
        return json.dumps(dedup, ensure_ascii=False) if dedup else None

    warnings_text = dedupe_section_list(
        label.get("warnings_and_cautions") or label.get("warnings")
    )

    return {
        "monograph_key": monograph_key[:255],
        "unii": unii[:20] if unii else None,
        "rxcui": rxcui[:20] if rxcui else None,
        "canonical_name": canonical,
        "synonyms": json.dumps(syn_list[:30], ensure_ascii=False) if syn_list else None,
        "pharm_class_epc": _clean_tags("pharm_class_epc"),
        "pharm_class_moa": _clean_tags("pharm_class_moa"),
        "pharm_class_cs": _clean_tags("pharm_class_cs"),
        "fda_set_id": str(label.get("set_id") or "")[:64] or None,
        "fda_spl_id": str(label.get("id") or "")[:64] or None,
        "fda_effective_time": str(label.get("effective_time") or "")[:20] or None,
        "fda_product_type": str((ofda.get("product_type") or [""])[0])[:60] or None,
        "fda_brand_name": str((ofda.get("brand_name") or [""])[0]) or None,
        "fda_generic_name": str((ofda.get("generic_name") or [""])[0]) or None,
        "fda_route": (
            json.dumps(ofda.get("route"), ensure_ascii=False)
            if ofda.get("route")
            else None
        ),
        "is_single_ingredient_label": True,
        "section_score": section_score,
        "boxed_warning": dedupe_section_list(label.get("boxed_warning")),
        "description": dedupe_section_list(label.get("description")),
        "indications_and_usage": dedupe_section_list(
            label.get("indications_and_usage")
        ),
        "dosage_and_administration": dedupe_section_list(
            label.get("dosage_and_administration")
        ),
        "contraindications": dedupe_section_list(label.get("contraindications")),
        "warnings_and_cautions": warnings_text,
        "adverse_reactions": dedupe_section_list(label.get("adverse_reactions")),
        "drug_interactions": dedupe_section_list(label.get("drug_interactions")),
        "use_in_specific_populations": dedupe_section_list(
            label.get("use_in_specific_populations")
        ),
        "pregnancy": dedupe_section_list(label.get("pregnancy")),
        "pediatric_use": dedupe_section_list(label.get("pediatric_use")),
        "geriatric_use": dedupe_section_list(label.get("geriatric_use")),
        "overdosage": dedupe_section_list(label.get("overdosage")),
        "clinical_pharmacology": dedupe_section_list(
            label.get("clinical_pharmacology")
        ),
        "mechanism_of_action": dedupe_section_list(label.get("mechanism_of_action")),
        "pharmacodynamics": dedupe_section_list(label.get("pharmacodynamics")),
        "pharmacokinetics": dedupe_section_list(label.get("pharmacokinetics")),
        "nonclinical_toxicology": dedupe_section_list(
            label.get("nonclinical_toxicology")
        ),
        "clinical_studies": dedupe_section_list(label.get("clinical_studies")),
        "recent_major_changes": dedupe_section_list(label.get("recent_major_changes")),
    }


def seed_global_map() -> int:
    engine = get_engine()
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text("""
                     SELECT main_ingr_eng
                     FROM mv_drug_master
                     WHERE cancel_name = '정상'
                       AND main_ingr_eng IS NOT NULL
                     """)
            )
            .mappings()
            .all()
        )

    counts: Counter[str] = Counter()
    samples: dict[str, str] = {}
    for row in rows:
        for tok in split_ingr_tokens(row["main_ingr_eng"]):
            norm = tok.lower()[:255]
            counts[norm] += 1
            if norm not in samples:
                samples[norm] = tok

    seed_rows = [
        {
            "raw_ingr_norm": norm,
            "raw_ingr_sample": samples[norm],
            "drug_count": cnt,
            "base_name_clean": strip_salt(norm),
        }
        for norm, cnt in counts.items()
    ]

    with engine.begin() as conn:
        for chunk_start in range(0, len(seed_rows), 1000):
            chunk = seed_rows[chunk_start : chunk_start + 1000]
            conn.execute(
                text("""
                     INSERT INTO ext_ingr_global_map
                         (raw_ingr_norm, raw_ingr_sample, drug_count, base_name_clean)
                     VALUES (:raw_ingr_norm, :raw_ingr_sample, :drug_count, :base_name_clean)
                     ON CONFLICT (raw_ingr_norm) DO UPDATE SET raw_ingr_sample = EXCLUDED.raw_ingr_sample,
                                                               drug_count      = EXCLUDED.drug_count,
                                                               base_name_clean = EXCLUDED.base_name_clean
                     """),
                chunk,
            )

    print(f"  [시딩 완료] 정상 품목 고유 영문 성분 토큰 {len(seed_rows):,}종 등록/갱신")
    return len(seed_rows)


def rebuild_drug_monograph_links() -> int:
    engine = get_engine()
    with engine.connect() as conn:
        map_rows = (
            conn.execute(
                text("""
                     SELECT raw_ingr_norm, monograph_key
                     FROM ext_ingr_global_map
                     WHERE status = 'MATCHED'
                       AND monograph_key IS NOT NULL
                     """)
            )
            .mappings()
            .all()
        )
        token_to_key = {
            str(r["raw_ingr_norm"]): str(r["monograph_key"]) for r in map_rows
        }

        drug_rows = (
            conn.execute(
                text("""
                     SELECT item_seq, main_ingr_eng
                     FROM mv_drug_master
                     WHERE main_ingr_eng IS NOT NULL
                     """)
            )
            .mappings()
            .all()
        )

    link_rows: list[dict[str, object]] = []
    linked_drugs = 0
    for row in drug_rows:
        item_seq = str(row["item_seq"])
        seen_keys: set[str] = set()
        order = 1
        for tok in split_ingr_tokens(row["main_ingr_eng"]):
            norm = tok.lower()[:255]
            mkey = token_to_key.get(norm)
            if mkey and mkey not in seen_keys:
                seen_keys.add(mkey)
                link_rows.append(
                    {
                        "item_seq": item_seq,
                        "monograph_key": mkey,
                        "raw_ingr_norm": norm,
                        "display_order": order,
                    }
                )
                order += 1
        if seen_keys:
            linked_drugs += 1

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE drug_monograph_links;"))

    loaded = 0
    if link_rows:
        loaded = upsert_dataframe(
            pd.DataFrame(link_rows),
            table_name="drug_monograph_links",
            pk_columns=["item_seq", "monograph_key"],
            chunk_size=3000,
        )

    print(
        f"  [브릿지 갱신 완료] {linked_drugs:,}품목 ↔ 모노그래프 연결 (총 {loaded:,}건)"
    )
    return loaded


def _fetch_token_worker(
    row: dict[str, object],
    api_key: str,
    rx_limiter: RateLimiter,
    fda_limiter: RateLimiter,
    rxcui_cache: dict[str, tuple[str, str | None]],
    cache_lock: threading.Lock,
    thread_local: threading.local,
    clients: list[httpx.Client],
    clients_lock: threading.Lock,
) -> dict[str, object]:
    """워커 스레드에서 RxNorm + OpenFDA HTTP 조회만 수행해 결과를 반환한다."""
    client: httpx.Client | None = getattr(thread_local, "client", None)
    if client is None:
        client = httpx.Client(headers={"User-Agent": "yak-v2-etl/2.1"})
        thread_local.client = client
        with clients_lock:
            clients.append(client)

    raw_norm = str(row["raw_ingr_norm"])
    raw_sample = str(row["raw_ingr_sample"])
    base_clean = str(row["base_name_clean"] or raw_norm)

    try:
        rxcui, rx_name, rx_qnames, rx_syns, match_method = resolve_rxnorm(
            client, raw_norm, base_clean, limiter=rx_limiter
        )

        if rxcui:
            with cache_lock:
                cached = rxcui_cache.get(rxcui)
            if cached is not None:
                mkey, unii = cached
                return {
                    "kind": "CACHED",
                    "raw_norm": raw_norm,
                    "rxcui": rxcui,
                    "rx_name": rx_name,
                    "unii": unii,
                    "mkey": mkey,
                }

        query_names: list[str] = []
        for cand in [*rx_qnames, base_clean, raw_norm]:
            if cand and cand.lower() not in {q.lower() for q in query_names}:
                query_names.append(cand)

        label, score = fetch_best_openfda_label(
            client, api_key, query_names, limiter=fda_limiter
        )

        if label is None:
            return {
                "kind": "MISS",
                "raw_norm": raw_norm,
                "rxcui": rxcui,
                "rx_name": rx_name,
                "method": match_method,
                "status": "NO_FDA_LABEL" if rxcui else "NOT_FOUND",
            }

        mono = build_monograph_record(
            label=label,
            section_score=score,
            rxcui=rxcui,
            rx_name=rx_name,
            rx_synonyms=rx_syns,
            fallback_name=raw_sample,
        )
        return {
            "kind": "MATCHED",
            "raw_norm": raw_norm,
            "rxcui": rxcui,
            "rx_name": rx_name,
            "method": match_method or "DIRECT",
            "mono": mono,
        }

    except (httpx.HTTPError, ValueError, KeyError, TypeError) as err:
        return {
            "kind": "ERROR",
            "raw_norm": raw_norm,
            "error": str(err)[:500],
        }


def run_monograph_etl(
    limit: int | None = None,
    min_drugs: int = 1,
    workers: int = 4,
    retry_errors: bool = False,
    link_only: bool = False,
) -> None:
    t0 = time.perf_counter()
    workers = max(1, min(workers, 8))
    print(
        f"[Step 4: NIH RxNorm + OpenFDA 성분 모노그래프 ETL v2.1 시작 (workers={workers})]"
    )
    seed_global_map()

    if link_only:
        rebuild_drug_monograph_links()
        return

    api_key = os.environ.get("OPENFDA_API_KEY", "").strip()
    if api_key:
        # OpenFDA 키 한도: 240 req/min (4 req/s) -> 안전 마진 포함 3.5 req/s
        fda_limiter = RateLimiter(min_interval=0.29)
        print("  OpenFDA API Key 감지됨 (병렬 고속 모드: 최대 3.5 req/s 자동 제어)")
    else:
        # 무키 한도: 40 req/min -> 안전 마진 포함 1.6s 간격
        fda_limiter = RateLimiter(min_interval=1.6)
        workers = min(workers, 2)
        print(f"  [안내] OPENFDA_API_KEY 미설정 (무키 모드: workers={workers})")

    rx_limiter = RateLimiter(min_interval=0.06)

    engine = get_engine()
    target_statuses = ("PENDING", "ERROR") if retry_errors else ("PENDING",)

    query_sql = """
                SELECT raw_ingr_norm, raw_ingr_sample, drug_count, base_name_clean
                FROM ext_ingr_global_map
                WHERE status = ANY (:statuses)
                  AND drug_count >= :min_drugs
                ORDER BY drug_count DESC, raw_ingr_norm \
                """
    params: dict[str, object] = {
        "statuses": list(target_statuses),
        "min_drugs": min_drugs,
    }
    if limit is not None:
        query_sql += " LIMIT :lim"
        params["lim"] = limit

    with engine.connect() as conn:
        targets = [
            dict(r) for r in conn.execute(text(query_sql), params).mappings().all()
        ]
        existing_keys = {
            str(r[0])
            for r in conn.execute(
                text("SELECT monograph_key FROM ext_ingr_monographs")
            ).all()
        }
        rxcui_cache: dict[str, tuple[str, str | None]] = {
            str(r["rxcui"]): (str(r["monograph_key"]), r["unii"])
            for r in conn.execute(
                text("""
                     SELECT rxcui, monograph_key, unii
                     FROM ext_ingr_global_map
                     WHERE status = 'MATCHED'
                       AND rxcui IS NOT NULL
                       AND monograph_key IS NOT NULL
                     """)
            )
            .mappings()
            .all()
        }

    if not targets:
        print("  처리할 PENDING 성분이 없습니다. 브릿지만 갱신합니다.")
        rebuild_drug_monograph_links()
        return

    print(f"  수집 대상 토큰: {len(targets):,}종 (min_drugs>={min_drugs})")

    matched = 0
    cached_hits = 0
    no_label = 0
    not_found = 0
    errors = 0
    done_count = 0

    cache_lock = threading.Lock()
    clients_lock = threading.Lock()
    thread_local = threading.local()
    clients: list[httpx.Client] = []

    def _persist_outcome(res: dict[str, object]) -> None:
        nonlocal matched, cached_hits, no_label, not_found, errors
        kind = str(res["kind"])
        raw_norm = str(res["raw_norm"])

        try:
            if kind == "CACHED":
                with engine.begin() as conn:
                    conn.execute(
                        text("""
                             UPDATE ext_ingr_global_map
                             SET rxcui         = :rxcui,
                                 rx_ingr_name  = :rx_name,
                                 unii          = :unii,
                                 monograph_key = :mkey,
                                 match_method  = 'RXCUI_CACHE',
                                 status        = 'MATCHED',
                                 error_message = NULL,
                                 updated_at    = NOW()
                             WHERE raw_ingr_norm = :norm
                             """),
                        {
                            "rxcui": res["rxcui"],
                            "rx_name": res["rx_name"],
                            "unii": res["unii"],
                            "mkey": res["mkey"],
                            "norm": raw_norm,
                        },
                    )
                matched += 1
                cached_hits += 1

            elif kind == "MISS":
                status = str(res["status"])
                if status == "NO_FDA_LABEL":
                    no_label += 1
                else:
                    not_found += 1
                with engine.begin() as conn:
                    conn.execute(
                        text("""
                             UPDATE ext_ingr_global_map
                             SET rxcui         = :rxcui,
                                 rx_ingr_name  = :rx_name,
                                 match_method  = :method,
                                 status        = :status,
                                 error_message = NULL,
                                 updated_at    = NOW()
                             WHERE raw_ingr_norm = :norm
                             """),
                        {
                            "rxcui": res["rxcui"],
                            "rx_name": res["rx_name"],
                            "method": res["method"],
                            "status": status,
                            "norm": raw_norm,
                        },
                    )

            elif kind == "MATCHED":
                mono = res["mono"]
                assert isinstance(mono, dict)
                mkey = str(mono["monograph_key"])
                unii = str(mono["unii"]) if mono["unii"] else None
                rxcui = res["rxcui"]

                with engine.begin() as conn:
                    if mkey not in existing_keys:
                        conn.execute(UPSERT_MONOGRAPH_SQL, mono)
                        existing_keys.add(mkey)
                    conn.execute(
                        text("""
                             UPDATE ext_ingr_global_map
                             SET rxcui         = :rxcui,
                                 rx_ingr_name  = :rx_name,
                                 unii          = :unii,
                                 monograph_key = :mkey,
                                 match_method  = :method,
                                 status        = 'MATCHED',
                                 error_message = NULL,
                                 updated_at    = NOW()
                             WHERE raw_ingr_norm = :norm
                             """),
                        {
                            "rxcui": rxcui,
                            "rx_name": res["rx_name"],
                            "unii": unii,
                            "mkey": mkey,
                            "method": res["method"],
                            "norm": raw_norm,
                        },
                    )
                if isinstance(rxcui, str) and rxcui:
                    with cache_lock:
                        rxcui_cache[rxcui] = (mkey, unii)
                matched += 1

            else:
                errors += 1
                with engine.begin() as conn:
                    conn.execute(
                        text("""
                             UPDATE ext_ingr_global_map
                             SET status        = 'ERROR',
                                 error_message = :msg,
                                 updated_at    = NOW()
                             WHERE raw_ingr_norm = :norm
                             """),
                        {
                            "msg": str(res.get("error") or "unknown")[:500],
                            "norm": raw_norm,
                        },
                    )

        except SQLAlchemyError as db_err:
            errors += 1
            print(f"  [DB 오류] {raw_norm}: {db_err}")

    max_in_flight = workers * 3
    target_iter = iter(targets)
    in_flight: set[Future[dict[str, object]]] = set()
    interrupted = False

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for _ in range(min(max_in_flight, len(targets))):
                row = next(target_iter)
                in_flight.add(
                    pool.submit(
                        _fetch_token_worker,
                        row,
                        api_key,
                        rx_limiter,
                        fda_limiter,
                        rxcui_cache,
                        cache_lock,
                        thread_local,
                        clients,
                        clients_lock,
                    )
                )

            while in_flight:
                done_set, in_flight = wait(in_flight, return_when=FIRST_COMPLETED)
                for fut in done_set:
                    _persist_outcome(fut.result())
                    done_count += 1

                    if done_count % 50 == 0 or done_count == len(targets):
                        elapsed = time.perf_counter() - t0
                        rate = done_count / elapsed if elapsed > 0 else 0.0
                        eta_min = (
                            (len(targets) - done_count) / rate / 60.0
                            if rate > 0
                            else 0.0
                        )
                        print(
                            f"  진행 [{done_count:,}/{len(targets):,}] "
                            f"매칭:{matched:,}(캐시:{cached_hits:,}) | "
                            f"FDA미등재:{no_label:,} | 미발견:{not_found:,} | 오류:{errors:,} "
                            f"| {rate:.2f} tok/s (남은 예상 {eta_min:.1f}분)"
                        )

                    nxt = next(target_iter, None)
                    if nxt is not None:
                        in_flight.add(
                            pool.submit(
                                _fetch_token_worker,
                                nxt,
                                api_key,
                                rx_limiter,
                                fda_limiter,
                                rxcui_cache,
                                cache_lock,
                                thread_local,
                                clients,
                                clients_lock,
                            )
                        )
    except KeyboardInterrupt:
        interrupted = True
        print(
            "\n  [중단 요청] 지금까지 완료된 체크포인트는 DB에 안전하게 저장되었습니다."
        )
    finally:
        for c in clients:
            c.close()

    rebuild_drug_monograph_links()
    elapsed = time.perf_counter() - t0
    label_txt = "중단 저장" if interrupted else "완료"
    print(f"[Step 4 {label_txt}] 처리 {done_count:,}종, 총 {elapsed:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="NIH RxNorm + OpenFDA 성분 모노그래프 ETL"
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="최대 처리 성분 토큰 수"
    )
    parser.add_argument(
        "--min-drugs",
        type=int,
        default=1,
        help="정상 품목 최소 사용 건수 필터 (기본값: 1)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="병렬 워커 수 (기본값: 4, 최대: 8)",
    )
    parser.add_argument(
        "--retry-errors",
        action="store_true",
        help="ERROR 상태 토큰 재시도 포함",
    )
    parser.add_argument(
        "--link-only",
        action="store_true",
        help="API 호출 없이 품목-모노그래프 브릿지만 재구축",
    )
    args = parser.parse_args()
    run_monograph_etl(
        limit=args.limit,
        min_drugs=args.min_drugs,
        workers=args.workers,
        retry_errors=args.retry_errors,
        link_only=args.link_only,
    )


if __name__ == "__main__":
    main()
