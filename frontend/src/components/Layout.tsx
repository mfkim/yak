import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Activity, Pill, Search, ShieldCheck, Stethoscope } from "lucide-react";
import { useBasketStore } from "../store/useBasketStore";
import { SafetyFloatingBar } from "./SafetyFloatingBar";
import { SearchBox } from "./SearchBox";

const NAV_ITEMS = [
  { to: "/search", label: "통합검색", icon: Search },
  { to: "/pills", label: "낱알식별", icon: Pill },
  { to: "/safety", label: "안전성점검", icon: ShieldCheck },
  { to: "/diseases", label: "상병역검색", icon: Stethoscope },
];

export function Layout() {
  const { pathname } = useLocation();
  const basketCount = useBasketStore((s) => s.basket.length);
  const isHome = pathname === "/";

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
        <div className="mx-auto flex h-[68px] max-w-6xl items-center gap-4 px-4">
          <Link to="/" aria-label="yak 홈" className="flex shrink-0 items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-700 text-white">
              <Activity className="h-[18px] w-[18px]" strokeWidth={2.2} />
            </span>
            <div className="leading-tight">
              <span className="text-[17px] font-bold tracking-tight text-slate-950">yak</span>
              <span className="ml-2 hidden text-xs font-medium text-slate-500 sm:inline">
                의약품 정보
              </span>
            </div>
          </Link>

          {!isHome && (
            <div className="hidden max-w-md flex-1 md:block">
              <SearchBox size="sm" />
            </div>
          )}

          <nav className="ml-auto flex items-center gap-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                aria-label={label}
                className={({ isActive }) =>
                  `relative inline-flex items-center gap-1.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors sm:px-3 ${
                    isActive
                      ? "bg-blue-50 text-blue-800"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-950"
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                <span className="hidden sm:inline">{label}</span>
                {to === "/safety" && basketCount > 0 && (
                  <span className="ml-0.5 rounded-full bg-blue-600 px-1.5 py-0.2 text-[10px] font-bold text-white">
                    {basketCount}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 pb-24">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200/80 bg-white py-5">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 text-xs leading-5 text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <p>의약품 정보는 참고용이며, 복용 및 변경은 의료 전문가와 상담하세요.</p>
          <p>데이터 출처: 식품의약품안전처 · 건강보험심사평가원 · NIH RxNorm · OpenFDA</p>
        </div>
      </footer>

      <SafetyFloatingBar />
    </div>
  );
}
