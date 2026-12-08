from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import unquote

import httpx
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ApiSpec:
    idx: int
    code: str
    name: str
    env_var: str
    default_url: str
    key_param: str = "serviceKey"
    extra_params: tuple[tuple[str, str], ...] = (("type", "json"),)


# 공공데이터포털 8종 Open API 목록 (URL 버전이 다르면 .env로 개별 오버라이드 가능)
API_SPECS: list[ApiSpec] = [
    ApiSpec(
        idx=1,
        code="mfds_permit",
        name="식약처 허가상세(15095677)",
        env_var="MFDS_PERMIT_URL",
        default_url="https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService08/getDrugPrdtPrmsnDtlInq08",
    ),
    ApiSpec(
        idx=2,
        code="mfds_ident",
        name="식약처 낱알식별(15057639)",
        env_var="MFDS_IDENT_URL",
        default_url="https://apis.data.go.kr/1471000/MdcinGrnIdntfcInfoService03/getMdcinGrnIdntfcInfoList03",
    ),
    ApiSpec(
        idx=3,
        code="mfds_easy",
        name="식약처 e약은요(15075057)",
        env_var="MFDS_EASY_URL",
        default_url="https://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList",
    ),
    ApiSpec(
        idx=4,
        code="mfds_dur",
        name="식약처 DUR병용금기(15059486)",
        env_var="MFDS_DUR_URL",
        default_url="https://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03",
    ),
    ApiSpec(
        idx=5,
        code="mfds_bioeq",
        name="식약처 생동성인정(15058447)",
        env_var="MFDS_BIOEQ_URL",
        default_url="https://apis.data.go.kr/1471000/MdcBioEqInfoService01/getMdcBioEqList01",
    ),
    ApiSpec(
        idx=6,
        code="mfds_comp",
        name="식약처 대조약조회(15058806)",
        env_var="MFDS_COMP_URL",
        default_url="https://apis.data.go.kr/1471000/MdcCompDrugInfoService04/getMdcCompDrugList04",
        extra_params=(),  # XML 기본 응답
    ),
    ApiSpec(
        idx=7,
        code="hira_price",
        name="심평원 약가기준(15054445)",
        env_var="HIRA_PRICE_URL",
        default_url="https://apis.data.go.kr/B551182/dgamtCrtrInfoService1.2/getDgamtList",
        key_param="ServiceKey",
        extra_params=(("itmNm", "%"),),  # 전량 조회 와일드카드 필수
    ),
    ApiSpec(
        idx=8,
        code="hira_ingr",
        name="심평원 성분약효(15021027)",
        env_var="HIRA_INGR_URL",
        default_url="https://apis.data.go.kr/B551182/msupCmpnMeftInfoService/getMajorCmpnNmCdList",
        key_param="ServiceKey",
        extra_params=(("gnlNm", "%"),),  # 전량 조회 와일드카드 필수
    ),
]


def parse_json_payload(payload: dict) -> tuple[str, str, int, list[dict]]:
    root = payload.get("response", payload)
    header = root.get("header", {})
    code = str(header.get("resultCode", ""))
    msg = str(header.get("resultMsg", ""))

    body = root.get("body", {})
    total_count = int(body.get("totalCount") or 0)
    raw_items = body.get("items", [])

    if isinstance(raw_items, dict):
        items = raw_items.get("item", [])
        if isinstance(items, dict):
            items = [items]
    elif isinstance(raw_items, list):
        items = raw_items
    else:
        items = []

    return code, msg, total_count, items


def parse_xml_payload(text: str) -> tuple[str, str, int, list[dict]]:
    root = ET.fromstring(text)

    # 공공데이터포털 게이트웨이 오류 포맷(OpenAPI_ServiceResponse) 감지
    err_header = root.find("cmmMsgHeader")
    if err_header is not None:
        err_code = (err_header.findtext("returnReasonCode") or "ERR").strip()
        err_msg = (
            err_header.findtext("returnAuthMsg") or err_header.findtext("errMsg") or ""
        ).strip()
        return err_code, err_msg, 0, []

    code = (root.findtext(".//header/resultCode") or "").strip()
    msg = (root.findtext(".//header/resultMsg") or "").strip()
    total_str = (root.findtext(".//body/totalCount") or "0").strip()
    total_count = int(total_str) if total_str.isdigit() else 0

    items: list[dict] = []
    for item_el in root.findall(".//body/items/item"):
        row = {child.tag: (child.text or "").strip() for child in item_el}
        items.append(row)

    return code, msg, total_count, items


def probe_one(client: httpx.Client, spec: ApiSpec, api_key: str) -> dict:
    url = os.environ.get(spec.env_var, spec.default_url).strip()
    params = {
        spec.key_param: api_key,
        "pageNo": "1",
        "numOfRows": "2",
        **dict(spec.extra_params),
    }

    try:
        resp = client.get(url, params=params, timeout=20.0)
        if resp.status_code != 200:
            return {
                "spec": spec,
                "ok": False,
                "fmt": "-",
                "total": 0,
                "fields": [],
                "error": f"HTTP {resp.status_code} ({url})",
            }

        raw_text = resp.text.strip()
        if raw_text.startswith("{"):
            fmt = "JSON"
            code, msg, total, items = parse_json_payload(resp.json())
        elif raw_text.startswith("<"):
            fmt = "XML"
            code, msg, total, items = parse_xml_payload(raw_text)
        else:
            return {
                "spec": spec,
                "ok": False,
                "fmt": "UNKNOWN",
                "total": 0,
                "fields": [],
                "error": f"예상치 못한 응답: {raw_text[:80]}",
            }

        ok = code in ("00", "0", "0000")
        fields = list(items[0].keys()) if items else []
        return {
            "spec": spec,
            "ok": ok,
            "fmt": fmt,
            "total": total,
            "fields": fields,
            "error": "" if ok else f"code={code}, msg={msg}",
        }
    except (
        httpx.HTTPError,
        ET.ParseError,
        ValueError,
        TypeError,
        AttributeError,
    ) as err:
        return {
            "spec": spec,
            "ok": False,
            "fmt": "-",
            "total": 0,
            "fields": [],
            "error": str(err),
        }


def main() -> None:
    raw_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not raw_key or raw_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_key = unquote(raw_key)

    print("=" * 86)
    print(" 공공데이터포털 Open API 8종 일괄 연결 테스트 (--probe)")
    print("=" * 86)

    results: list[dict] = []
    with httpx.Client() as client:
        for spec in API_SPECS:
            res = probe_one(client, spec, api_key)
            results.append(res)
            status = "OK  " if res["ok"] else "FAIL"
            detail = (
                f"total={res['total']:,} | fields={len(res['fields'])}"
                if res["ok"]
                else res["error"]
            )
            print(
                f"[{spec.idx}] {status} | {res['fmt']:4s} | {spec.name:28s} | {detail}"
            )

    ok_cnt = sum(1 for r in results if r["ok"])
    print("=" * 86)
    print(f" 요약: {ok_cnt} / {len(results)} 성공")
    print("=" * 86)

    for r in results:
        if r["ok"] and r["fields"]:
            print(f"\n[{r['spec'].idx}] {r['spec'].name} 필드 ({len(r['fields'])}개):")
            print("  " + ", ".join(r["fields"]))


if __name__ == "__main__":
    main()
