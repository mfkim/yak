const SUBST_LABEL_MAP: Record<
  string,
  { label: string; isReference: boolean }
> = {
  생동성시험: { label: "가능 · 생동성 인정", isReference: false },
  비교용출시험: { label: "가능 · 비교용출 인정", isReference: false },
  생동대조: { label: "가능 · 생동 대조약", isReference: true },
  "생동+대조(생동)": { label: "가능 · 생동 대조약", isReference: true },
  동등대조: { label: "가능 · 동등성 대조약", isReference: true },
  "동등+대조(동등)": { label: "가능 · 동등성 대조약", isReference: true },
};

export function parseSubstPossibleType(
  raw: string | null | undefined,
): { label: string; isReference: boolean } | null {
  if (!raw || !raw.trim()) {
    return null;
  }
  const key = raw.trim();
  return SUBST_LABEL_MAP[key] ?? { label: key, isReference: false };
}
