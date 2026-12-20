export function toCompanyPath(identifier: string): string {
  return `/companies/${encodeURIComponent(identifier.trim())}`;
}

export function formatBizRegNo(raw: string | null | undefined): string | null {
  if (!raw) return null;
  const clean = raw.trim();
  if (/^\d{10}$/.test(clean)) {
    return `${clean.slice(0, 3)}-${clean.slice(3, 5)}-${clean.slice(5)}`;
  }
  return clean || null;
}
