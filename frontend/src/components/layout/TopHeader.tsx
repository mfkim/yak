import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useSearchParams } from "react-router-dom";
import {
  AlertOctagon,
  GitCompareArrows,
  LayoutGrid,
  Pill,
  ShieldAlert,
  Stethoscope,
} from "lucide-react";
import { SearchAutocompleteBox } from "@/features/search/SearchAutocompleteBox";
import { cn } from "@/lib/cn";
import { YakLogo } from "./YakLogo";

const TOOL_LINKS = [
  {
    to: "/ident",
    label: "약품 식별 검색",
    desc: "모양·색상·각인 역검색",
    icon: Pill,
  },
  {
    to: "/dur",
    label: "다제 DUR 점검",
    desc: "병용금기·효능중복 분석",
    icon: ShieldAlert,
  },
  {
    to: "/compare",
    label: "의약품 비교",
    desc: "2~5품목 나란히 비교",
    icon: GitCompareArrows,
  },
  {
    to: "/diseases",
    label: "상병코드 역검색",
    desc: "KCD-8 질환별 치료약",
    icon: Stethoscope,
  },
  {
    to: "/recalls",
    label: "회수·판매중지",
    desc: "식약처 위해의약품 알림",
    icon: AlertOctagon,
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
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  return (
    <header
      className={cn(
        "sticky top-0 z-40 h-16 border-b transition-colors",
        isHome
          ? "border-transparent bg-white/80 backdrop-blur-md"
          : "border-line bg-white/95 backdrop-blur-md",
      )}
    >
      <div className="mx-auto flex h-full max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link
          to="/"
          className="shrink-0 rounded-lg focus-visible:outline-2 focus-visible:outline-brand-600"
        >
          <YakLogo size="sm" />
        </Link>

        {!isHome && (
          <SearchAutocompleteBox
            key={`${location.pathname}|${urlQuery}|${String(urlSmart)}`}
            variant="header"
            initialQuery={urlQuery}
            initialSmart={urlSmart}
          />
        )}

        <div className="flex items-center gap-1 sm:gap-2">
          <nav aria-label="주요 도구" className="hidden items-center gap-1 lg:flex">
            {TOOL_LINKS.slice(0, 4).map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    "rounded-lg px-2.5 py-1.5 text-xs font-medium transition",
                    isActive
                      ? "bg-brand-50 text-brand-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="relative" ref={menuRef}>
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
              <div className="absolute right-0 mt-2 w-72 rounded-2xl border border-line bg-white p-2 shadow-xl">
                <p className="px-3 py-2 text-xs font-semibold text-slate-400">
                  yak 전문 의약품 도구
                </p>
                <div className="space-y-0.5">
                  {TOOL_LINKS.map((item) => {
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.to}
                        to={item.to}
                        onClick={() => setMenuOpen(false)}
                        className="flex items-center gap-3 rounded-xl px-3 py-2.5 transition hover:bg-brand-50/70"
                      >
                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                          <Icon className="h-4 w-4" />
                        </span>
                        <span className="min-w-0">
                          <span className="block text-sm font-semibold text-slate-800">
                            {item.label}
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
  );
}
