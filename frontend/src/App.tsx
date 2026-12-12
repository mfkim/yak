import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { AdvancedDrugSearchPage } from "@/pages/AdvancedDrugSearchPage";
import { ComparePage } from "@/pages/ComparePage";
import { DiseaseSearchPage } from "@/pages/DiseaseSearchPage";
import { DrugDetailPage } from "@/pages/DrugDetailPage";
import { DurCheckPage } from "@/pages/DurCheckPage";
import { HomePage } from "@/pages/HomePage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { PillIdentPage } from "@/pages/PillIdentPage";
import { RecallsPage } from "@/pages/RecallsPage";
import { SearchPage } from "@/pages/SearchPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<HomePage />} />
          <Route path="drugs/advanced" element={<AdvancedDrugSearchPage />} />
          <Route path="drugs" element={<SearchPage />} />
          <Route path="drugs/:itemSeq" element={<DrugDetailPage />} />
          <Route path="ident" element={<PillIdentPage />} />
          <Route path="dur" element={<DurCheckPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route path="diseases" element={<DiseaseSearchPage />} />
          <Route path="recalls" element={<RecallsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
