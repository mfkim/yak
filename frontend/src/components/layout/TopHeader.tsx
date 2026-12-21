import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  Building2,
  GitCompareArrows,
  LayoutGrid,
  Moon,
  Pill,
  ShieldAlert,
  Star,
  Stethoscope,
  Sun,
} from "lucide-react";
import { WatchlistDrawer } from "@/features/common/WatchlistDrawer";
import { SearchAutocompleteBox } from "@/features/search/SearchAutocompleteBox";
import { cn } from "@/lib/cn";
import { useWatchlistStore } from "@/stores/useWatchlistStore";
import { YakLogo } from "./YakLogo";

const TOOL_LINKS = [
  {
    to: "/ident",
    label: "식별",
    menuLabel: "약품 식별",
    desc: "모양·색상·각인으로 찾기",
    icon: Pill,
    group: "clinical",
  },
  {
    to: "/dur",
    label: "DUR",
    menuLabel: "DUR 점검",
    desc: "병용금기·효능중복 확인",
    icon: ShieldAlert,
    group: "clinical",
  },
  {
    to: "/compare",
    label: "비교",
    menuLabel: "약품 비교",
    desc: "여러 품목 정보 비교",
    icon: GitCompareArrows,
    group: "clinical",
  },
  {
    to: "/diseases",
    label: "상병",
    menuLabel: "상병 검색",
    desc: "질환별 연관 의약품",
    icon: Stethoscope,
    group: "clinical",
  },
  {
    to: "/recalls",
    label: "안전",
    menuLabel: "안전 알림",
    desc: "회수·공급부족·처분·서한",
    icon: AlertOctagon,
    group: "clinical",
  },
  {
    to: "/updates",
    label: "변동",
    menuLabel: "허가·약가 변동",
    desc: "인허가·약가·특허 만료 현황",
    icon: Activity,
    group: "intel",
  },
  {
    to: "/companies",
    label: "제약사",
    menuLabel: "제약사 · CMO",
    desc: "업체별 허가·수탁·규제 리포트",
    icon: Building2,
    group: "intel",
  },
] as const;

export function TopHeader() {
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const isHome = location.pathname === "/";
  const isSearchPage = location.pathname === "/drugs";

  const urlQuery = isSearchPage ? (searchParams.get("q") ?? "") : "";
  const urlSmart = isSearchPage ? searchParams.get("mode") === "smart" : false;

  const [menuOpen, setMenuOpen] = useState(false);
  const [watchlistOpen, setWatchlistOpen] = useState(false);
  const [isDark, setIsDark] = useState(() =>
    document.documentElement.classList.contains("dark"),
  );
  const menuRef = useRef<HTMLDivElement>(null);
  const drugsCount = useWatchlistStore((s) => s.drugs.length);
  const ingredientsCount = useWatchlistStore((s) => s.ingredients.length);
  const companiesCount = useWatchlistStore((s) => s.companies.length);
  const hasWatchlist = drugsCount + ingredientsCount + companiesCount > 0;

  useEffect(() => {
    function openDrawer() {
      setWatchlistOpen(true);
    }
    window.addEventListener("yak:open-watchlist-drawer", openDrawer);
    return () =>
      window.removeEventListener("yak:open-watchlist-drawer", openDrawer);
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
    window.localStorage.setItem("yak-theme", isDark ? "dark" : "light");
    const themeColor = document.querySelector<HTMLMetaElement>(
      'meta[name="theme-color"]',
    );
    if (themeColor) {
      themeColor.content = isDark ? "#0b1220" : "#f6f8fc";
    }
  }, [isDark]);

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const clinicalLinks = TOOL_LINKS.filter((i) => i.group === "clinical");
  const intelLinks = TOOL_LINKS.filter((i) => i.group === "intel");

  return (
    <>
      <header
        className={cn(
          "sticky top-0 z-40 border-b transition-colors",
          isHome
            ? "border-transparent bg-white/85 backdrop-blur-xl dark:border-line"
            : "border-line bg-white/95 backdrop-blur-xl",
        )}
      >
      <div className="mx-auto flex min-h-16 max-w-6xl flex-wrap items-center justify-between gap-x-3 gap-y-2 px-4 py-2 sm:px-6 md:flex-nowrap md:py-0">
        <Link
          to="/"
          className="shrink-0 rounded-lg focus-visible:outline-2 focus-visible:outline-brand-600"
        >
          <YakLogo size="sm" />
        </Link>

        {!isHome && (
          <div className="order-3 basis-full md:order-none md:flex-1 md:px-4">
            <SearchAutocompleteBox
              key={`${location.pathname}|${urlQuery}|${String(urlSmart)}`}
              variant="header"
              initialQuery={urlQuery}
              initialSmart={urlSmart}
            />
          </div>
        )}

        <div className="flex items-center gap-1 sm:gap-2">
          <nav
            aria-label="주요 도구"
            className="hidden shrink-0 items-center gap-0.5 lg:flex"
          >
            {TOOL_LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    "whitespace-nowrap rounded-lg px-2 py-1.5 text-xs font-medium transition",
                    isActive ||
                      (item.to === "/recalls" &&
                        [
                          "/safety-letters",
                          "/supply-shortages",
                          "/admin-dispositions",
                        ].includes(location.pathname))
                      ? "bg-brand-50 text-brand-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <button
            type="button"
            onClick={() => setWatchlistOpen(true)}
            aria-label={
              hasWatchlist
                ? `내 관심 목록 열기 (품목 ${drugsCount} · 성분 ${ingredientsCount} · 제약사 ${companiesCount})`
                : "내 관심 목록 열기"
            }
            title={
              hasWatchlist
                ? `내 관심 목록 (품목 ${drugsCount} · 성분 ${ingredientsCount} · 제약사 ${companiesCount})`
                : "내 관심 목록"
            }
            className="flex h-9 w-9 items-center justify-center rounded-full text-slate-600 transition hover:bg-slate-100 hover:text-amber-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          >
            <Star
              className={cn(
                "h-4 w-4",
                hasWatchlist && "fill-amber-500 text-amber-500",
              )}
            />
          </button>

          <button
            type="button"
            onClick={() => setIsDark((previous) => !previous)}
            aria-label={isDark ? "라이트 모드로 전환" : "다크 모드로 전환"}
            aria-pressed={isDark}
            className="flex h-9 w-9 items-center justify-center rounded-full text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <div className="relative lg:hidden" ref={menuRef}>
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-expanded={menuOpen}
              aria-label="전체 의약품 도구 열기"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-600 text-white shadow-xs transition hover:bg-brand-700"
            >
              <LayoutGrid className="h-4 w-4" />
            </button>

            {menuOpen && (
              <div className="absolute right-0 mt-2 w-[min(18rem,calc(100vw-2rem))] rounded-2xl border border-line bg-white p-2 shadow-xl">
                <p className="px-3 py-1.5 text-[11px] font-bold text-slate-400">
                  조제 · 임상 도구
                </p>
                <div className="space-y-0.5">
                  {clinicalLinks.map((item) => {
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.to}
                        to={item.to}
                        onClick={() => setMenuOpen(false)}
                        className="flex items-center gap-3 rounded-xl px-3 py-2 transition hover:bg-brand-50/70"
                      >
                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                          <Icon className="h-4 w-4" />
                        </span>
                        <span className="min-w-0">
                          <span className="block text-sm font-semibold text-slate-800">
                            {item.menuLabel}
                          </span>
                          <span className="block truncate text-xs text-slate-500">
                            {item.desc}
                          </span>
                        </span>
                      </Link>
                    );
                  })}
                </div>

                <div className="my-1.5 border-t border-line" />
                <p className="px-3 py-1.5 text-[11px] font-bold text-slate-400">
                  시장 · 업계 분석
                </p>
                <div className="space-y-0.5">
                  {intelLinks.map((item) => {
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.to}
                        to={item.to}
                        onClick={() => setMenuOpen(false)}
                        className="flex items-center gap-3 rounded-xl px-3 py-2 transition hover:bg-brand-50/70"
                      >
                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                          <Icon className="h-4 w-4" />
                        </span>
                        <span className="min-w-0">
                          <span className="block text-sm font-semibold text-slate-800">
                            {item.menuLabel}
                          </span>
                          <span className="block truncate text-xs text-slate-500">
                            {item.desc}
                          </span>
                        </span>
                      </Link>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      </header>
      <WatchlistDrawer
        open={watchlistOpen}
        onClose={() => setWatchlistOpen(false)}
      />
    </>
  );
}
