import { useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { FloatingTrayBar } from "./FloatingTrayBar";
import { Footer } from "./Footer";
import { TopHeader } from "./TopHeader";

export function AppShell() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname]);

  return (
    <div className="flex min-h-dvh flex-col bg-surface text-slate-900">
      <TopHeader />
      <main className="min-w-0 flex-1">
        <Outlet />
      </main>
      <Footer />
      <FloatingTrayBar />
    </div>
  );
}
