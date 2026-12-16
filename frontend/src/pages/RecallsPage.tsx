import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Link,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  FileDown,
  Megaphone,
  Search,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber } from "@/lib/format";

type SafetyCenterTab = "recalls" | "safety-letters";

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : 1;
}

export function RecallsPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [expandedLetters, setExpandedLetters] = useState<Record<string, boolean>>(
    {},
  );

  const activeTab: SafetyCenterTab =
    location.pathname === "/safety-letters" ||
    searchParams.get("tab") === "safety-letters"
      ? "safety-letters"
      : "recalls";

  const q = searchParams.get("q") ?? "";
  const activeOnly = searchParams.get("active_only") !== "0";
  const page = parsePage(searchParams.get("page"));
  const debouncedQ = useDebounce(q.trim(), 250);

  const recallParams = {
    active_only: activeOnly,
    q: debouncedQ || undefined,
    page: activeTab === "recalls" ? page : 1,
    size: 20,
  };

  const letterParams = {
    q: debouncedQ || undefined,
    page: activeTab === "safety-letters" ? page : 1,
    size: 20,
  };

  const recallsQuery = useQuery({
    queryKey: queryKeys.recalls.list(recallParams),
    enabled: activeTab === "recalls",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: recallParams },
        }),
      ),
  });

  const safetyLettersQuery = useQuery({
    queryKey: queryKeys.safetyLetters.list(letterParams),
    enabled: activeTab === "safety-letters",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/safety-letters", {
          params: { query: letterParams },
        }),
      ),
  });

  // 비활성 탭의 전체 건수 배지용 경량 조회 (캐시 공유)
  const recallTotalQuery = useQuery({
    queryKey: queryKeys.recalls.list({ active_only: true, page: 1, size: 1 }),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: { active_only: true, page: 1, size: 1 } },
        }),
      ),
  });

  const letterTotalQuery = useQuery({
    queryKey: queryKeys.safetyLetters.list({ page: 1, size: 1 }),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/safety-letters", {
          params: { query: { page: 1, size: 1 } },
        }),
      ),
  });

  function switchTab(nextTab: SafetyCenterTab) {
    if (nextTab === activeTab) {
      return;
    }
    navigate(nextTab === "safety-letters" ? "/safety-letters" : "/recalls");
  }

  function update(updates: Record<string, string | null>, resetPage = true) {
    const next = new URLSearchParams(searchParams);
    next.delete("tab");
    for (const [k, v] of Object.entries(updates)) {
      if (v === null || v === "") {
        next.delete(k);
      } else {
        next.set(k, v);
      }
    }
    if (resetPage) {
      next.delete("page");
    }
    setSearchParams(next, { replace: true });
  }

  function toggleLetterExpand(letterNo: string) {
    setExpandedLetters((prev) => ({ ...prev, [letterNo]: !prev[letterNo] }));
  }

  const recallItems = recallsQuery.data?.data ?? [];
  const recallPagination = recallsQuery.data?.pagination;

  const letterItems = safetyLettersQuery.data?.data ?? [];
  const letterPagination = safetyLettersQuery.data?.pagination;

  const activeRecallBadgeCount = recallTotalQuery.data?.pagination.total;
  const totalLetterBadgeCount = letterTotalQuery.data?.pagination.total;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div>
        <span
          className={cn(
            "inline-flex items-center gap-1.5 text-xs font-bold",
            activeTab === "recalls" ? "text-rose-600" : "text-amber-600",
          )}
        >
          {activeTab === "recalls" ? (
            <AlertOctagon className="h-4 w-4" />
          ) : (
            <Megaphone className="h-4 w-4" />
          )}
          식약처 의약품 안전센터
        </span>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
          {activeTab === "recalls"
            ? "회수 · 판매중지 의약품"
            : "의약품 안전성 서한 · 속보"}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          {activeTab === "recalls"
            ? "품목명, 업체명, 회수사유 또는 제조번호(Lot)로 위해의약품 회수 명령 이력을 조회합니다."
            : "식약처가 발령한 긴급 의약품 안전성 서한·속보 원문과 의료인·환자 조치사항을 확인합니다."}
        </p>
      </div>

      {/* 상단 도메인 전환 탭 */}
      <div
        role="tablist"
        aria-label="의약품 안전 정보 구분"
        className="flex items-center gap-6 border-b border-line"
      >
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "recalls"}
          onClick={() => switchTab("recalls")}
          className={cn(
            "relative -mb-px inline-flex items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "recalls"
              ? "border-rose-600 text-rose-700"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <AlertOctagon className="h-4 w-4" />
          <span>회수 · 판매중지</span>
          {activeRecallBadgeCount !== undefined && (
            <Badge variant={activeTab === "recalls" ? "rose" : "slate"}>
              활성 {formatNumber(activeRecallBadgeCount)}
            </Badge>
          )}
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "safety-letters"}
          onClick={() => switchTab("safety-letters")}
          className={cn(
            "relative -mb-px inline-flex items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "safety-letters"
              ? "border-amber-600 text-amber-800"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <Megaphone className="h-4 w-4" />
          <span>안전성 서한 · 속보</span>
          {totalLetterBadgeCount !== undefined && (
            <Badge variant={activeTab === "safety-letters" ? "amber" : "slate"}>
              {formatNumber(totalLetterBadgeCount)}
            </Badge>
          )}
        </button>
      </div>

      {/* 필터 & 검색 바 */}
      <Card className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        {activeTab === "recalls" ? (
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => update({ active_only: null })}
              className={cn(
                "rounded-full border px-3.5 py-1.5 text-xs font-bold transition",
                activeOnly
                  ? "border-rose-600 bg-rose-600 text-white"
                  : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
              )}
            >
              활성 회수만
            </button>
            <button
              type="button"
              onClick={() => update({ active_only: "0" })}
              className={cn(
                "rounded-full border px-3.5 py-1.5 text-xs font-bold transition",
                !activeOnly
                  ? "border-brand-600 bg-brand-600 text-white"
                  : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
              )}
            >
              전체 이력
            </button>
          </div>
        ) : (
          <p className="text-xs font-medium text-slate-500">
            성분명·제품명·부작용 키워드로 발령 서한을 검색하고 원문 첨부파일을 내려받을 수 있습니다.
          </p>
        )}

        <div className="relative w-full sm:w-84">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <ImeInput
            type="search"
            value={q}
            onValueChange={(value) => update({ q: value || null })}
            placeholder={
              activeTab === "recalls"
                ? "품목명 · 업체명 · 회수사유 · 제조번호 검색"
                : "제목 · 성분명 · 요약 · 본문 키워드 검색"
            }
            className="h-9 w-full rounded-xl border border-slate-200 bg-surface-card pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
          />
        </div>
      </Card>

      {/* 탭별 본문 목록 */}
      {activeTab === "recalls" ? (
        recallsQuery.isError ? (
          <ErrorBanner
            error={recallsQuery.error}
            onRetry={() => void recallsQuery.refetch()}
          />
        ) : recallsQuery.isPending ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-28 rounded-2xl" />
            ))}
          </div>
        ) : recallItems.length === 0 ? (
          <EmptyState title="조건에 해당하는 회수·판매중지 이력이 없습니다" />
        ) : (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-slate-500">
              총{" "}
              <strong className="text-slate-900">
                {formatNumber(recallPagination?.total)}
              </strong>
              건
            </p>

            {recallItems.map((rec) => (
              <Card
                key={rec.recall_key}
                className={cn(
                  "space-y-2.5",
                  rec.is_active && "border-rose-200 bg-rose-50/20",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={rec.is_active ? "rose" : "slate"}>
                      {rec.is_active ? "진행 중(활성)" : "공개 종료"}
                    </Badge>
                    {rec.item_seq ? (
                      <Link
                        to={`/drugs/${rec.item_seq}`}
                        className="text-sm font-extrabold text-slate-900 hover:text-brand-700 hover:underline"
                      >
                        {rec.item_name ?? rec.item_seq}
                      </Link>
                    ) : (
                      <span className="text-sm font-extrabold text-slate-900">
                        {rec.item_name ?? "품목명 미상"}
                      </span>
                    )}
                    <span className="text-xs text-slate-500">
                      {rec.entp_name ?? "-"}
                    </span>
                  </div>
                  <span className="font-mono text-xs text-slate-500">
                    명령일 {formatDate(rec.command_date)}
                    {rec.open_end_date
                      ? ` ~ ${formatDate(rec.open_end_date)}`
                      : ""}
                  </span>
                </div>

                {rec.recall_reason && (
                  <p className="text-xs font-semibold text-rose-800">
                    회수사유: {rec.recall_reason}
                  </p>
                )}

                <dl className="grid grid-cols-1 gap-2 rounded-xl bg-white/80 p-3 text-xs sm:grid-cols-3">
                  <div>
                    <dt className="text-slate-400">제조번호(Lot)</dt>
                    <dd className="mt-0.5 break-all font-mono text-slate-800">
                      {rec.lot_no ?? "-"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">사용기한</dt>
                    <dd className="mt-0.5 text-slate-800">
                      {rec.shelf_life_raw ?? "-"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-400">포장단위</dt>
                    <dd className="mt-0.5 text-slate-800">
                      {rec.package_unit ?? "-"}
                    </dd>
                  </div>
                </dl>
              </Card>
            ))}

            {recallPagination && recallPagination.total_pages > 1 && (
              <Pagination
                page={recallPagination.page}
                totalPages={recallPagination.total_pages}
                onChange={(p) => update({ page: String(p) }, false)}
              />
            )}
          </div>
        )
      ) : safetyLettersQuery.isError ? (
        <ErrorBanner
          error={safetyLettersQuery.error}
          onRetry={() => void safetyLettersQuery.refetch()}
        />
      ) : safetyLettersQuery.isPending ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-32 rounded-2xl" />
          ))}
        </div>
      ) : letterItems.length === 0 ? (
        <EmptyState
          icon={<Megaphone className="h-6 w-6 text-amber-600" />}
          title="조건에 일치하는 의약품 안전성 서한·속보가 없습니다"
          description="다른 성분명이나 키워드로 다시 검색해 보세요."
        />
      ) : (
        <div className="space-y-3">
          <p className="text-xs font-semibold text-slate-500">
            총{" "}
            <strong className="text-slate-900">
              {formatNumber(letterPagination?.total)}
            </strong>
            건
          </p>

          {letterItems.map((sl) => {
            const isExpanded = Boolean(expandedLetters[sl.letter_no]);
            const hasMoreDetail = Boolean(
              (sl.content && sl.content !== sl.summary) || sl.action_detail,
            );
            const previewText = sl.summary ?? sl.content;

            return (
              <Card
                key={sl.letter_no}
                className="space-y-3 border-amber-200/80 bg-amber-50/15"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="amber">
                        {sl.div_name ?? "안전성서한"}
                      </Badge>
                      {sl.notice_no && (
                        <Badge variant="slate">{sl.notice_no}</Badge>
                      )}
                      {sl.dept_name && (
                        <span className="text-xs text-slate-500">
                          {sl.dept_name}
                        </span>
                      )}
                    </div>
                    <h2 className="text-sm font-extrabold leading-snug text-slate-900 sm:text-base">
                      {sl.title}
                    </h2>
                  </div>

                  <span className="shrink-0 font-mono text-xs text-slate-500">
                    공고일 {formatDate(sl.notice_date)}
                  </span>
                </div>

                {previewText && (
                  <p
                    className={cn(
                      "whitespace-pre-line text-xs leading-relaxed text-slate-700",
                      !isExpanded && "line-clamp-3",
                    )}
                  >
                    {previewText}
                  </p>
                )}

                {isExpanded && (
                  <div className="space-y-2.5 rounded-xl border border-amber-200/70 bg-white p-3.5 text-xs">
                    {sl.content && sl.content !== sl.summary && (
                      <div>
                        <p className="font-bold text-slate-800">상세 내용</p>
                        <p className="mt-1 whitespace-pre-line leading-relaxed text-slate-700">
                          {sl.content}
                        </p>
                      </div>
                    )}
                    {sl.action_detail && (
                      <div className="rounded-lg bg-amber-50/70 p-3">
                        <p className="font-bold text-amber-900">
                          주요 조치 및 당부사항
                        </p>
                        <p className="mt-1 whitespace-pre-line leading-relaxed text-slate-800">
                          {sl.action_detail}
                        </p>
                      </div>
                    )}
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {sl.attach_file_url && (
                      <a
                        href={sl.attach_file_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 transition hover:bg-amber-50"
                      >
                        <FileDown className="h-3.5 w-3.5" />
                        식약처 서한 원문 다운로드
                      </a>
                    )}
                    <Link
                      to="/drugs?safety_letter=1"
                      className="inline-flex items-center rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-50"
                    >
                      연관 의약품 모아보기
                    </Link>
                  </div>

                  {hasMoreDetail && (
                    <button
                      type="button"
                      onClick={() => toggleLetterExpand(sl.letter_no)}
                      className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                    >
                      {isExpanded ? (
                        <>
                          접기
                          <ChevronUp className="h-3.5 w-3.5" />
                        </>
                      ) : (
                        <>
                          전문 · 조치사항 보기
                          <ChevronDown className="h-3.5 w-3.5" />
                        </>
                      )}
                    </button>
                  )}
                </div>
              </Card>
            );
          })}

          {letterPagination && letterPagination.total_pages > 1 && (
            <Pagination
              page={letterPagination.page}
              totalPages={letterPagination.total_pages}
              onChange={(p) => update({ page: String(p) }, false)}
            />
          )}
        </div>
      )}
    </div>
  );
}
