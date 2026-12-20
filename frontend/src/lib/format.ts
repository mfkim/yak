const NUMBER_FMT = new Intl.NumberFormat("ko-KR");

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "-";
  }
  return NUMBER_FMT.format(value);
}

export function formatPrice(value: number | null | undefined): string {
  if (value === null || value === undefined || value <= 0) {
    return "-";
  }
  return `${NUMBER_FMT.format(value)}원`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "-";
  }
  return value.replaceAll("-", ".");
}

export function formatSignedPrice(diff: number | null | undefined): string {
  if (diff === null || diff === undefined) {
    return "-";
  }
  if (diff === 0) {
    return "동일";
  }
  const sign = diff > 0 ? "+" : "-";
  return `${sign}${NUMBER_FMT.format(Math.abs(diff))}원`;
}

/** 부호 포함 증감률(%) 표기 */
export function formatSignedPercent(pct: number | null | undefined): string {
  if (pct === null || pct === undefined || Number.isNaN(pct)) {
    return "-";
  }
  if (pct === 0) {
    return "0.0%";
  }
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(1)}%`;
}

/** 13자리 표준바코드 또는 9자리 보험/품목코드 형태 여부 판별 */
export function isCodeQuery(raw: string): boolean {
  const trimmed = raw.trim();
  return /^\d{9}$/.test(trimmed) || /^\d{13}$/.test(trimmed);
}

const PHARM_UNIT_MAP: Record<string, string> = {
  마이크로그램: "μg",
  마이크로그람: "μg",
  마이크로리터: "μL",
  마이크로리타: "μL",
  마이크로몰: "μmol",
  킬로그램: "kg",
  킬로그람: "kg",
  밀리그램: "mg",
  밀리그람: "mg",
  미리그램: "mg",
  미리그람: "mg",
  밀리리터: "mL",
  밀리리타: "mL",
  미리리터: "mL",
  밀리당량: "mEq",
  밀리몰: "mmol",
  나노그램: "ng",
  나노그람: "ng",
  국제단위: "IU",
  퍼센트: "%",
  피피엠: "ppm",
  그램: "g",
  그람: "g",
  리터: "L",
  리타: "L",
};

export function normalizePharmUnitText(
  raw: string | null | undefined,
): string {
  if (!raw) return "";
  return raw
    .trim()
    .replace(/(?:밀리그램|밀리그람|미리그램|미리그람)\s*\(\s*(?:mg|㎎)\s*\)/gi, "mg")
    .replace(/(?:마이크로그램|마이크로그람)\s*\(\s*(?:μg|ug|mcg|㎍)\s*\)/gi, "μg")
    .replace(/(?:킬로그램|킬로그람)\s*\(\s*(?:kg|㎏)\s*\)/gi, "kg")
    .replace(/(?:나노그램|나노그람)\s*\(\s*ng\s*\)/gi, "ng")
    .replace(/(?:그램|그람)\s*\(\s*g\s*\)/gi, "g")
    .replace(/(?:밀리리터|밀리리타|미리리터)\s*\(\s*(?:ml|㎖)\s*\)/gi, "mL")
    .replace(/(?:마이크로리터|마이크로리타)\s*\(\s*(?:μl|ul|㎕)\s*\)/gi, "μL")
    .replace(/(?:리터|리타)\s*\(\s*(?:l|ℓ)\s*\)/gi, "L")
    .replace(/국제단위\s*\(\s*(?:IU|I\.U\.)\s*\)/gi, "IU")
    .replace(/밀리당량\s*\(\s*mEq\s*\)/gi, "mEq")
    .replace(/밀리몰\s*\(\s*mmol\s*\)/gi, "mmol")
    .replace(/㎎/g, "mg")
    .replace(/㎍/g, "μg")
    .replace(/㎏/g, "kg")
    .replace(/㎖/g, "mL")
    .replace(/㎕/g, "μL")
    .replace(/ℓ/g, "L")
    .replace(
      /(^|[^가-힣])(마이크로그램|마이크로그람|마이크로리터|마이크로리타|마이크로몰|킬로그램|킬로그람|밀리그램|밀리그람|미리그램|미리그람|밀리리터|밀리리타|미리리터|밀리당량|밀리몰|나노그램|나노그람|국제단위|퍼센트|피피엠|그램|그람|리터|리타)(?![가-힣])/g,
      (_full, prefix: string, unit: string) =>
        `${prefix}${PHARM_UNIT_MAP[unit] ?? unit}`,
    );
}

export function formatPharmQuantity(
  quantity: string | number | null | undefined,
  unit: string | null | undefined,
): string {
  let q =
    quantity !== null && quantity !== undefined
      ? normalizePharmUnitText(String(quantity))
      : "";
  const u = normalizePharmUnitText(unit);

  if (!q && !u) return "-";
  if (!q) return u;
  if (!u) return q;

  if (
    q.length > u.length &&
    q.toLowerCase().endsWith(u.toLowerCase()) &&
    /[\d.\s]$/.test(q.slice(0, q.length - u.length))
  ) {
    q = q.slice(0, q.length - u.length).trimEnd();
  }

  const attachTight =
    /\d$/.test(q) &&
    /^(?:mg|μg|mcg|ug|ng|kg|g|mL|ml|μL|L|%|ppm|IU|mEq|mmol|μmol)(?:$|[^A-Za-z])/.test(
      u,
    );

  return attachTight ? `${q}${u}` : `${q} ${u}`;
}
