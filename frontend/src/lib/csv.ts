// 화면 성격별 CSV 추출 상한 (추후 Pro/B2B 티어 도입 시 상한 확장 레버)
export const CSV_EXPLORE_MAX_ROWS = 100;
export const CSV_WATCHLIST_MAX_ROWS = 300;

const CSV_RATE_STORAGE_KEY = "yak-csv-rate-v1";
const CSV_MAX_PER_MINUTE = 10;
const CSV_MAX_PER_DAY = 100;

export interface CsvColumn<T> {
  header: string;
  value: (row: T) => string | number | boolean | null | undefined;
  /**
   * 품목기준코드(item_seq), 보험코드(edi_code), 표준바코드(kd_barcode), 사업자번호 등
   * MS Excel에서 앞자리 0 소실 및 지수 표기(1.99E+08)를 막기 위해 ="..." 텍스트 포맷 적용.
   */
  asCode?: boolean;
}

export interface CsvRateLimitResult {
  allowed: boolean;
  reason?: string;
}

export function checkAndRecordCsvRateLimit(): CsvRateLimitResult {
  try {
    const now = Date.now();
    const raw = window.localStorage.getItem(CSV_RATE_STORAGE_KEY);
    const parsed: number[] = raw ? (JSON.parse(raw) as number[]) : [];
    const dayAgo = now - 24 * 60 * 60 * 1000;
    const minAgo = now - 60 * 1000;

    const validTimestamps = Array.isArray(parsed)
      ? parsed.filter((ts) => typeof ts === "number" && ts > dayAgo)
      : [];

    const recentMin = validTimestamps.filter((ts) => ts > minAgo).length;
    if (recentMin >= CSV_MAX_PER_MINUTE) {
      return {
        allowed: false,
        reason: `잠시 후 다시 시도해 주세요 (분당 최대 ${CSV_MAX_PER_MINUTE}회 추출 가능).`,
      };
    }
    if (validTimestamps.length >= CSV_MAX_PER_DAY) {
      return {
        allowed: false,
        reason: `일일 CSV 내보내기 한도(${CSV_MAX_PER_DAY}회)에 도달했습니다.`,
      };
    }

    validTimestamps.push(now);
    window.localStorage.setItem(
      CSV_RATE_STORAGE_KEY,
      JSON.stringify(validTimestamps),
    );
    return { allowed: true };
  } catch {
    return { allowed: true };
  }
}

const FORMULA_INJECTION_PREFIX_RE = /^[=+\-@\t\r]/;

function escapeCsvField(raw: string): string {
  if (
    raw.includes(",") ||
    raw.includes('"') ||
    raw.includes("\n") ||
    raw.includes("\r")
  ) {
    return `"${raw.replace(/"/g, '""')}"`;
  }
  return raw;
}

function formatCellValue(
  val: string | number | boolean | null | undefined,
  asCode = false,
): string {
  if (val === null || val === undefined) {
    return "";
  }
  if (typeof val === "boolean") {
    return val ? "Y" : "N";
  }
  if (typeof val === "number") {
    if (!Number.isFinite(val)) return "";
    if (asCode) {
      return `"=""${String(val)}"""`;
    }
    return String(val);
  }

  const trimmed = val.replace(/\r\n/g, "\n").trim();
  if (!trimmed) {
    return "";
  }

  if (asCode) {
    // MS Excel에서 앞자리 0 및 9~13자리 코드 변형 방지: ="064890013"
    const safeInner = trimmed.replace(/"/g, '""');
    return `"=""${safeInner}"""`;
  }

  // 일반 텍스트 셀의 수식 인젝션 방어
  const neutralized = FORMULA_INJECTION_PREFIX_RE.test(trimmed)
    ? `'${trimmed}`
    : trimmed;
  return escapeCsvField(neutralized);
}

export function buildCsvContent<T>(
  columns: readonly CsvColumn<T>[],
  rows: readonly T[],
): string {
  const headerLine = columns.map((c) => escapeCsvField(c.header)).join(",");
  const dataLines = rows.map((row) =>
    columns.map((c) => formatCellValue(c.value(row), c.asCode)).join(","),
  );
  // UTF-8 BOM(\uFEFF) + CRLF (MS Excel 한글 완벽 호환)
  return "\uFEFF" + [headerLine, ...dataLines].join("\r\n") + "\r\n";
}

export function formatCsvDateStamp(date = new Date()): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}${m}${d}`;
}

export function downloadCsv<T>(
  filenamePrefix: string,
  columns: readonly CsvColumn<T>[],
  rows: readonly T[],
): void {
  const csv = buildCsvContent(columns, rows);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const safePrefix = filenamePrefix.replace(/[^A-Za-z0-9가-힣_-]+/g, "_");
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${safePrefix}_${formatCsvDateStamp()}.csv`;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const CSV_TRUNCATED_100_NOTICE =
  "현재 정렬 기준 상위 100건이 추출되었습니다. 원하는 항목이 없다면 필터를 좁혀주세요.";
