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
    <div className="app-shell">
      <header className="site-header">
        <div className="site-header-inner">
          <Link to="/" aria-label="yak 홈" className="brand-link">
            <span className="brand-mark">
              <Activity className="h-[18px] w-[18px]" strokeWidth={2.2} aria-hidden="true" />
            </span>
            <div className="brand-copy">
              <span className="brand-name">yak</span>
              <span className="brand-caption">의약품 정보 플랫폼</span>
            </div>
          </Link>

          {!isHome && (
            <div className="header-search">
              <SearchBox size="sm" />
            </div>
          )}

          <nav className="site-nav" aria-label="주요 메뉴">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                aria-label={label}
                className={({ isActive }) =>
                  `site-nav-link${isActive || (to === "/search" && pathname.startsWith("/drugs/")) ? " is-active" : ""}`
                }
              >
                <Icon className="h-[17px] w-[17px]" aria-hidden="true" />
                <span>{label}</span>
                {to === "/safety" && basketCount > 0 && (
                  <span className="nav-count">
                    {basketCount}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="site-main">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="site-footer-inner">
          <p className="footer-note">의약품 정보는 참고용입니다. 복용 및 변경 전 의료 전문가와 상담하세요.</p>
          <p>데이터 출처 · 식품의약품안전처 · 건강보험심사평가원 · NIH RxNorm · OpenFDA</p>
        </div>
      </footer>

      <SafetyFloatingBar />
    </div>
  );
}
