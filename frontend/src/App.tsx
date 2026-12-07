import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { DiseaseSearchPage } from "./pages/DiseaseSearchPage";
import { DrugDetailPage } from "./pages/DrugDetailPage";
import { HomePage } from "./pages/HomePage";
import { PillIdentifyPage } from "./pages/PillIdentifyPage";
import { SafetyCheckPage } from "./pages/SafetyCheckPage";
import { SearchPage } from "./pages/SearchPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="search" element={<SearchPage />} />
          <Route path="drugs/:itemSeq" element={<DrugDetailPage />} />
          <Route path="pills" element={<PillIdentifyPage />} />
          <Route path="safety" element={<SafetyCheckPage />} />
          <Route path="diseases" element={<DiseaseSearchPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
