const MFDS_ITEM_DETAIL_URL =
  "https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache";

const NEDRUG_PDF_URL_RE =
  /^(?:https?:\/\/nedrug\.mfds\.go\.kr)?\/pbp\/cmn\/(?:pdfdownload|pdf\/drb)\/([^/?#\s]+)\/([^/?#\s]+)(.*)$/i;

const NEDRUG_IMG_URL_RE =
  /^https?:\/\/nedrug\.mfds\.go\.kr\/pbp\/cmn\/((?!pdf)[^\s#]+)$/i;

export function getMfdsItemDetailUrl(itemSeq: string): string {
  const url = new URL(MFDS_ITEM_DETAIL_URL);
  url.searchParams.set("cacheSeq", itemSeq);
  return url.toString();
}

export function normalizeMfdsDocUrl(
  raw: string | null | undefined,
): string | null {
  if (!raw || !raw.trim()) {
    return null;
  }
  const trimmed = raw.trim();
  const match = NEDRUG_PDF_URL_RE.exec(trimmed);
  if (match) {
    return `https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/${match[1]}/${match[2].toUpperCase()}${match[3]}`;
  }
  return trimmed.replace(/^https?:\/\/[^/]+/i, (origin) =>
    origin
      .toLowerCase()
      .replace(/^http:\/\/nedrug\.mfds\.go\.kr$/, "https://nedrug.mfds.go.kr"),
  );
}

export function toMfdsImageProxyUrl(
  raw: string | null | undefined,
): string | null {
  if (!raw || !raw.trim()) {
    return null;
  }
  const trimmed = raw.trim();
  const match = NEDRUG_IMG_URL_RE.exec(trimmed);
  if (match) {
    return `/mfds-img/${match[1]}`;
  }
  return trimmed;
}
