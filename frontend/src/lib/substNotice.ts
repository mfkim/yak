import { formatPrice, formatSignedPrice } from "@/lib/format";

export interface SubstSourceInfo {
  itemName: string;
  entpName?: string | null;
  ediCode?: string | null;
  maxPrice?: number | null;
}

export interface SubstCandidateInfo {
  itemName: string;
  entpName?: string | null;
  ediCode?: string | null;
  maxPrice?: number | null;
  priceDiff?: number | null;
  altTypeLabel?: string | null;
  isBioeq?: boolean;
  isCompDrug?: boolean;
  isSameBundle?: boolean;
  substPossibleType?: string | null;
}

export function buildSubstNoticeText(
  source: SubstSourceInfo,
  alt: SubstCandidateInfo,
): string {
  const srcParts = [
    source.entpName?.trim(),
    source.ediCode ? `EDI ${source.ediCode}` : null,
    source.maxPrice && source.maxPrice > 0
      ? formatPrice(source.maxPrice)
      : null,
  ].filter(Boolean);

  const altParts = [
    alt.entpName?.trim(),
    alt.ediCode ? `EDI ${alt.ediCode}` : null,
    alt.maxPrice && alt.maxPrice > 0 ? formatPrice(alt.maxPrice) : null,
    typeof alt.priceDiff === "number" && alt.priceDiff !== 0
      ? formatSignedPrice(alt.priceDiff)
      : null,
  ].filter(Boolean);

  const grounds: string[] = [];
  if (alt.altTypeLabel) {
    grounds.push(alt.altTypeLabel);
  }
  if (alt.isSameBundle) {
    grounds.push("동일 제조소(위수탁 묶음)");
  }
  if (alt.isCompDrug) {
    grounds.push("생동성 대조약");
  } else if (alt.isBioeq) {
    grounds.push("생물학적동등성 인정");
  } else if (alt.substPossibleType?.trim()) {
    grounds.push(alt.substPossibleType.trim());
  }

  const lines = [
    "[대체조제 사후통보]",
    `- 원처방: ${source.itemName}${srcParts.length > 0 ? ` (${srcParts.join(" / ")})` : ""}`,
    `- 대체조제: ${alt.itemName}${altParts.length > 0 ? ` (${altParts.join(" / ")})` : ""}`,
  ];
  if (grounds.length > 0) {
    lines.push(`- 대체근거: ${grounds.join(" · ")}`);
  }
  return lines.join("\n");
}
