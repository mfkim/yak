import { Suspense, lazy, type ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { Skeleton } from "@/components/ui/Skeleton";

const HomePage = lazy(() =>
  import("@/pages/HomePage").then((m) => ({ default: m.HomePage })),
);
const SearchPage = lazy(() =>
  import("@/pages/SearchPage").then((m) => ({ default: m.SearchPage })),
);
const AdvancedDrugSearchPage = lazy(() =>
  import("@/pages/AdvancedDrugSearchPage").then((m) => ({
    default: m.AdvancedDrugSearchPage,
  })),
);
const DrugDetailPage = lazy(() =>
  import("@/pages/DrugDetailPage").then((m) => ({ default: m.DrugDetailPage })),
);
const PillIdentPage = lazy(() =>
  import("@/pages/PillIdentPage").then((m) => ({ default: m.PillIdentPage })),
);
const DurCheckPage = lazy(() =>
  import("@/pages/DurCheckPage").then((m) => ({ default: m.DurCheckPage })),
);
const ComparePage = lazy(() =>
  import("@/pages/ComparePage").then((m) => ({ default: m.ComparePage })),
);
const DiseaseSearchPage = lazy(() =>
  import("@/pages/DiseaseSearchPage").then((m) => ({
    default: m.DiseaseSearchPage,
  })),
);
const UpdatesPage = lazy(() =>
  import("@/pages/UpdatesPage").then((m) => ({ default: m.UpdatesPage })),
);
const CompaniesPage = lazy(() =>
  import("@/pages/CompaniesPage").then((m) => ({ default: m.CompaniesPage })),
);
const CompanyDetailPage = lazy(() =>
  import("@/pages/CompanyDetailPage").then((m) => ({
    default: m.CompanyDetailPage,
  })),
);
const RecallsPage = lazy(() =>
  import("@/pages/RecallsPage").then((m) => ({ default: m.RecallsPage })),
);
const NotFoundPage = lazy(() =>
  import("@/pages/NotFoundPage").then((m) => ({ default: m.NotFoundPage })),
);

function RouteFallback() {
  return (
    <div className="mx-auto max-w-6xl space-y-4 px-3 py-6 sm:px-6">
      <Skeleton className="h-10 w-56 rounded-xl" />
      <Skeleton className="h-40 w-full rounded-2xl" />
      <Skeleton className="h-64 w-full rounded-2xl" />
    </div>
  );
}

function LazyPage({ children }: { children: ReactNode }) {
  return <Suspense fallback={<RouteFallback />}>{children}</Suspense>;
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route
            index
            element={
              <LazyPage>
                <HomePage />
              </LazyPage>
            }
          />
          <Route
            path="drugs/advanced"
            element={
              <LazyPage>
                <AdvancedDrugSearchPage />
              </LazyPage>
            }
          />
          <Route
            path="drugs"
            element={
              <LazyPage>
                <SearchPage />
              </LazyPage>
            }
          />
          <Route
            path="drugs/:itemSeq"
            element={
              <LazyPage>
                <DrugDetailPage />
              </LazyPage>
            }
          />
          <Route
            path="ident"
            element={
              <LazyPage>
                <PillIdentPage />
              </LazyPage>
            }
          />
          <Route
            path="dur"
            element={
              <LazyPage>
                <DurCheckPage />
              </LazyPage>
            }
          />
          <Route
            path="compare"
            element={
              <LazyPage>
                <ComparePage />
              </LazyPage>
            }
          />
          <Route
            path="diseases"
            element={
              <LazyPage>
                <DiseaseSearchPage />
              </LazyPage>
            }
          />
          <Route
            path="updates"
            element={
              <LazyPage>
                <UpdatesPage />
              </LazyPage>
            }
          />
          <Route path="radar" element={<Navigate to="/updates" replace />} />
          <Route
            path="companies"
            element={
              <LazyPage>
                <CompaniesPage />
              </LazyPage>
            }
          />
          <Route
            path="companies/:identifier"
            element={
              <LazyPage>
                <CompanyDetailPage />
              </LazyPage>
            }
          />
          <Route
            path="recalls"
            element={
              <LazyPage>
                <RecallsPage />
              </LazyPage>
            }
          />
          <Route
            path="supply-shortages"
            element={
              <LazyPage>
                <RecallsPage />
              </LazyPage>
            }
          />
          <Route
            path="admin-dispositions"
            element={
              <LazyPage>
                <RecallsPage />
              </LazyPage>
            }
          />
          <Route
            path="safety-letters"
            element={
              <LazyPage>
                <RecallsPage />
              </LazyPage>
            }
          />
          <Route
            path="*"
            element={
              <LazyPage>
                <NotFoundPage />
              </LazyPage>
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
