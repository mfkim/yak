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
