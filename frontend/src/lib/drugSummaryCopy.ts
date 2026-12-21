import type { DrugDetail } from "@/api/types";
import { formatPrice } from "@/lib/format";

/**
 * 복약지도·EMR 메모·메신저 공유용 의약품 핵심 요약 텍스트 생성.
 */
export function buildDrugSummaryText(detail: DrugDetail, url?: string): string {
  const lines: string[] = [];

  const titleParts = [
    detail.item_name,
    detail.entp_name ? `(${detail.entp_name})` : null,
  ].filter(Boolean);
  lines.push(`[의약품 요약] ${titleParts.join(" ")}`);

  const metaParts = [
    detail.etc_otc_name,
    detail.pay_type_label,
    detail.edi_code ? `EDI ${detail.edi_code}` : null,
    detail.max_price && detail.max_price > 0
      ? `상한가 ${formatPrice(detail.max_price)}/${detail.hira_spec ?? "1"}${detail.hira_unit ?? ""}`
      : null,
  ].filter(Boolean);
  if (metaParts.length > 0) {
    lines.push(`• 구분/약가: ${metaParts.join(" · ")}`);
  }

  const ingr =
    detail.hira_ingr_summary ?? detail.main_ingr_kor ?? detail.main_ingr_eng;
  if (ingr) {
    lines.push(`• 주성분: ${ingr}`);
  }

  const sig = detail.dispense_signal;
  if (sig && sig.is_oral_solid) {
    const dispenseBits = [
      sig.split_label ? `분할: ${sig.split_label}` : null,
      sig.crush_label ? `분쇄: ${sig.crush_label}` : null,
    ].filter(Boolean);
    if (dispenseBits.length > 0) {
      lines.push(`• 조제(분할/분쇄): ${dispenseBits.join(" / ")}`);
    }
  }

  const alerts: string[] = [];
  if (!detail.is_active_permit) {
    alerts.push(detail.cancel_status ?? "유통중지");
  }
  if (detail.safety_brief.has_active_recall) {
    alerts.push("활성 회수·판매중지");
  }
  if (detail.safety_brief.has_recent_supply_shortage) {
    alerts.push("최근 1년 공급부족 보고");
  }
  if (detail.safety_brief.has_active_admin_disposition) {
    alerts.push("행정처분 진행중");
  }
  if (detail.special_flags.is_narcotic) {
    alerts.push(detail.special_flags.narcotic_kind ?? "마약류");
  }
  if (alerts.length > 0) {
    lines.push(`• 안전 주의: ${alerts.join(", ")}`);
  }

  if (detail.efficacy_summary) {
    lines.push(`• 주요 효능: ${detail.efficacy_summary}`);
  }

  if (detail.storage_method) {
    lines.push(`• 보관: ${detail.storage_method}`);
  }

  if (url) {
    lines.push(`• 상세: ${url}`);
  }

  return lines.join("\n");
}
