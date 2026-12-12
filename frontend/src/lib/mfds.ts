const MFDS_ITEM_DETAIL_URL =
  "https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache";

export function getMfdsItemDetailUrl(itemSeq: string): string {
  const url = new URL(MFDS_ITEM_DETAIL_URL);
  url.searchParams.set("cacheSeq", itemSeq);
  return url.toString();
}
