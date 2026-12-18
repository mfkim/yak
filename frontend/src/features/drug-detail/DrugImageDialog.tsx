import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatPrice } from "@/lib/format";
import { toMfdsImageProxyUrl } from "@/lib/mfds";

interface DrugImageDialogProps {
  detail: DrugDetail;
  imageUrl: string;
  onClose: () => void;
}

export function DrugImageDialog({
  detail,
  imageUrl,
  onClose,
}: DrugImageDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const proxiedUrl = toMfdsImageProxyUrl(imageUrl);
  const imgFailed = Boolean(proxiedUrl && failedUrl === proxiedUrl);

  const identQuery = useQuery({
    queryKey: queryKeys.drugs.ident(detail.item_seq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/ident", {
          params: { path: { item_seq: detail.item_seq } },
        }),
      ).data,
  });

  useEffect(() => {
    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeButtonRef.current?.focus();

    return () => {
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, []);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key !== "Tab") return;

    const focusable = dialogRef.current?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
    );
    if (!focusable?.length) return;

    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  const price =
    detail.max_price && detail.max_price > 0
      ? formatPrice(detail.max_price)
      : detail.pay_type_label;

  const rows = [
    {
      label: "주성분",
      value:
        detail.hira_ingr_summary ??
        detail.main_ingr_kor ??
        detail.main_ingr_eng,
    },
    { label: "제조·판매사", value: detail.entp_name },
    {
      label: "보험코드 · 약가",
      value: [detail.edi_code, price].filter(Boolean).join(" · "),
    },
    {
      label: "ATC 분류",
      value: [detail.atc_code, detail.atc_name].filter(Boolean).join(" · "),
    },
    {
      label: "제형 · 투여경로",
      value: [detail.form_name, detail.route].filter(Boolean).join(" · "),
    },
    { label: "성상", value: detail.appearance },
  ].filter((row) => Boolean(row.value));

  const ident = identQuery.data;
  const identRows = ident
    ? [
        { label: "성상", value: ident.appearance },
        {
          label: "모양 · 제형",
          value: [ident.drug_shape, ident.dosage_form_name]
            .filter(Boolean)
            .join(" · "),
        },
        {
          label: "색상 앞·뒤",
          value: [ident.color_front, ident.color_back]
            .filter(Boolean)
            .join(" / "),
        },
        {
          label: "각인 앞·뒤",
          value: [ident.print_front, ident.print_back]
            .filter(Boolean)
            .join(" / "),
        },
        {
          label: "분할선 앞·뒤",
          value: [ident.line_front, ident.line_back]
            .filter(Boolean)
            .join(" / "),
        },
        {
          label: "크기",
          value: [
            ident.length_long,
            ident.length_short,
            ident.thickness,
          ].some(Boolean)
            ? `${[
                ident.length_long,
                ident.length_short,
                ident.thickness,
              ]
                .filter(Boolean)
                .join(" × ")} mm`
            : null,
        },
        {
          label: "식별 마크",
          value: [ident.mark_front_desc, ident.mark_back_desc]
            .filter(Boolean)
            .join(" / "),
        },
      ].filter((row) => Boolean(row.value))
    : [];

  const showSeparateIdentThumb = Boolean(
    ident?.image_url && ident.image_url !== imageUrl,
  );

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/75 p-3 backdrop-blur-sm sm:p-6"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="drug-image-dialog-title"
        onKeyDown={handleKeyDown}
        className="grid max-h-[90dvh] w-full max-w-5xl grid-cols-1 overflow-y-auto rounded-3xl bg-white text-slate-900 shadow-2xl lg:grid-cols-[minmax(0,1.2fr)_minmax(22rem,0.9fr)] lg:overflow-hidden"
      >
        {/* 좌측 대형 이미지 뷰어 */}
        <div className="flex min-h-[18rem] flex-col items-center justify-between bg-slate-100/80 p-5 sm:p-8 lg:min-h-[34rem] dark:bg-slate-950/60">
          <div className="flex w-full flex-1 items-center justify-center">
            {proxiedUrl && !imgFailed ? (
              <img
                src={proxiedUrl}
                alt={detail.item_name}
                referrerPolicy="no-referrer"
                onError={() => setFailedUrl(proxiedUrl)}
                className="max-h-[min(65vh,32rem)] w-full rounded-2xl object-contain shadow-sm"
              />
            ) : (
              <DrugThumb
                src={null}
                alt={detail.item_name}
                size="lg"
                formName={detail.form_name}
                route={detail.route}
              />
            )}
          </div>
          <p className="mt-4 text-center text-[11px] font-medium text-slate-400">
            출처: 식품의약품안전처 의약품 낱알식별·허가정보
          </p>
        </div>

        {/* 우측 품목·식별 정보 패널 */}
        <section className="min-w-0 p-5 sm:p-7 lg:max-h-[min(84vh,48rem)] lg:overflow-y-auto">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="text-xs font-semibold tracking-wide text-brand-700">
                의약품 이미지 및 품목 정보
              </p>
              <h2
                id="drug-image-dialog-title"
                className="mt-2 break-words text-xl font-bold tracking-tight text-slate-900"
              >
                {detail.item_name}
              </h2>
              {detail.item_eng_name && (
                <p className="mt-1 break-words text-sm text-slate-500">
                  {detail.item_eng_name}
                </p>
              )}
            </div>
            <button
              ref={closeButtonRef}
              type="button"
              onClick={onClose}
              aria-label="이미지 정보 닫기"
              className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-slate-200 text-slate-500 transition hover:bg-slate-50 hover:text-slate-900"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="mt-4 flex flex-wrap gap-1.5">
            {detail.etc_otc_name && (
              <Badge
                variant={
                  detail.etc_otc_name === "전문의약품" ? "blue" : "sky"
                }
              >
                {detail.etc_otc_name}
              </Badge>
            )}
            <Badge
              variant={detail.pay_type_label === "급여" ? "emerald" : "slate"}
            >
              {detail.pay_type_label}
            </Badge>
            <Badge variant={detail.is_active_permit ? "emerald" : "rose"}>
              {detail.is_active_permit
                ? "유통 중"
                : (detail.cancel_status ?? "유통 중지")}
            </Badge>
          </div>

          <dl className="mt-6 divide-y divide-slate-100 border-y border-slate-100">
            {rows.map((row) => (
              <div
                key={row.label}
                className="grid grid-cols-[6rem_minmax(0,1fr)] gap-3 py-3.5 text-sm"
              >
                <dt className="text-slate-500">{row.label}</dt>
                <dd className="break-words font-medium leading-relaxed text-slate-800">
                  {row.value}
                </dd>
              </div>
            ))}
            <div className="grid grid-cols-[6rem_minmax(0,1fr)] gap-3 py-3.5 text-sm">
              <dt className="text-slate-500">품목기준코드</dt>
              <dd className="break-all font-mono font-medium text-slate-800">
                {detail.item_seq}
              </dd>
            </div>
          </dl>

          <section className="mt-6">
            <h3 className="text-sm font-bold text-slate-900">낱알 식별 정보</h3>
            {identQuery.isError ? (
              <div className="mt-3">
                <ErrorBanner
                  error={identQuery.error}
                  onRetry={() => void identQuery.refetch()}
                />
              </div>
            ) : identQuery.isPending ? (
              <div className="mt-3 space-y-2">
                <Skeleton className="h-10 w-full rounded-lg" />
                <Skeleton className="h-10 w-full rounded-lg" />
              </div>
            ) : !ident ? (
              <p className="mt-2 text-sm leading-relaxed text-slate-500">
                등록된 낱알 식별 정보가 없습니다.
              </p>
            ) : (
              <div className="mt-3 flex flex-col gap-3 sm:flex-row">
                {showSeparateIdentThumb && (
                  <DrugThumb
                    src={ident.image_url}
                    alt={`${detail.item_name} 낱알 식별 이미지`}
                    size="md"
                    formName={detail.form_name}
                    route={detail.route}
                  />
                )}
                {identRows.length > 0 && (
                  <dl className="min-w-0 flex-1 divide-y divide-slate-100 rounded-xl border border-slate-100 px-3">
                    {identRows.map((row) => (
                      <div
                        key={row.label}
                        className="grid grid-cols-[6rem_minmax(0,1fr)] gap-2 py-2 text-xs"
                      >
                        <dt className="text-slate-500">{row.label}</dt>
                        <dd className="break-words font-medium leading-relaxed text-slate-800">
                          {row.value}
                        </dd>
                      </div>
                    ))}
                  </dl>
                )}
              </div>
            )}
          </section>

          <p className="mt-5 text-xs leading-relaxed text-slate-500">
            이미지는 품목 확인을 위한 참고 자료입니다. 실제 포장과 외관은
            제조번호 및 공급 시점에 따라 다를 수 있습니다.
          </p>
        </section>
      </div>
    </div>,
    document.body,
  );
}
