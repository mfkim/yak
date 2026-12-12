import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertOctagon,
  GitCompareArrows,
  LayoutGrid,
  Pill,
  Search,
  ShieldAlert,
  Sparkles,
  Stethoscope,
} from "lucide-react";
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

interface HeaderSearchFormProps {
  initialQuery: string;
  initialSmart: boolean;
}

function HeaderSearchForm({ initialQuery, initialSmart }: HeaderSearchFormProps) {
  const navigate = useNavigate();
  const [query, setQuery] = useState(initialQuery);
  const [smartMode, setSmartMode] = useState(initialSmart);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = query.trim();
    const next = new URLSearchParams();
    if (trimmed) {
      next.set("q", trimmed);
    }
    if (smartMode) {
      next.set("mode", "smart");
    }
    const qs = next.toString();
    navigate(qs ? `/drugs?${qs}` : "/drugs");
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex max-w-xl flex-1 items-center rounded-full border border-slate-200 bg-slate-50/80 px-2 py-1 transition focus-within:border-brand-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-brand-100"
    >
      <button
        type="button"
        onClick={() => setSmartMode((prev) => !prev)}
        aria-pressed={smartMode}
        title="스마트 검색: 질환명·효능군까지 확장 검색"
        className={cn(
          "flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold transition",
          smartMode
            ? "bg-brand-600 text-white"
            : "border border-slate-200 bg-white text-slate-500 hover:text-slate-700",
        )}
      >
        <Sparkles className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">스마트</span>
      </button>
      <input
        type="search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="약품명, 성분명, 보험코드, 질환명 검색"
        className="min-w-0 flex-1 bg-transparent px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none"
      />
      <button
        type="submit"
        aria-label="검색"
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-slate-500 transition hover:bg-brand-50 hover:text-brand-600"
      >
        <Search className="h-4 w-4" />
      </button>
    </form>
  );
}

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
          <HeaderSearchForm
            key={`${location.pathname}|${urlQuery}|${String(urlSmart)}`}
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
