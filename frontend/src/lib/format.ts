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

/** 생산실적(단위: 천원)을 화면 표시용 한국어 금액(억원/만원/천원)으로 축약 */
export function formatProductionAmount(
  amountThousand: number | null | undefined,
): string {
  if (amountThousand === null || amountThousand === undefined || Number.isNaN(amountThousand)) {
    return "-";
  }
  if (amountThousand === 0) {
    return "0원";
  }
  if (amountThousand >= 100_000) {
    const eok = Math.round((amountThousand / 100_000) * 10) / 10;
    return `${NUMBER_FMT.format(eok)}억원`;
  }
  if (amountThousand >= 10) {
    const man = Math.round(amountThousand / 10);
    return `${NUMBER_FMT.format(man)}만원`;
  }
  return `${NUMBER_FMT.format(amountThousand)}천원`;
}

/** 생산실적(단위: 천원) 원본 수치 표기 */
export function formatProductionThousand(
  amountThousand: number | null | undefined,
): string {
  if (amountThousand === null || amountThousand === undefined || Number.isNaN(amountThousand)) {
    return "-";
  }
  return `${NUMBER_FMT.format(amountThousand)}천원`;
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
