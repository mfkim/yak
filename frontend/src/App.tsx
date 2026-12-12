import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { HomePage } from "@/pages/HomePage";
import { PlaceholderPage } from "@/pages/PlaceholderPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<HomePage />} />
          <Route
            path="drugs"
            element={
              <PlaceholderPage
                milestone="Milestone F2"
                title="의약품 통합 검색"
                description="유통 중/중지 Facet 탭, 필터, 스마트 검색 및 트레이 체크박스 화면이 구성됩니다."
              />
            }
          />
          <Route
            path="drugs/:itemSeq"
            element={
              <PlaceholderPage
                milestone="Milestone F3"
                title="의약품 상세 정보"
                description="6개 세그먼트 탭과 하단 대체가능 의약품(2탭·절감액) 화면이 구성됩니다."
              />
            }
          />
          <Route
            path="ident"
            element={
              <PlaceholderPage
                milestone="Milestone F4"
                title="약품 식별 검색"
                description="알약 모양·색상·분할선·각인 역검색 도구가 구성됩니다."
              />
            }
          />
          <Route
            path="dur"
            element={
              <PlaceholderPage
                milestone="Milestone F4"
                title="다제 처방 DUR 점검"
                description="2~20개 품목 병용금기·효능군중복·동일성분 통합 점검 도구가 구성됩니다."
              />
            }
          />
          <Route
            path="compare"
            element={
              <PlaceholderPage
                milestone="Milestone F4"
                title="의약품 나란히 비교"
                description="2~5개 품목 성분·약가·DUR·특수지정 비교 매트릭스가 구성됩니다."
              />
            }
          />
          <Route
            path="diseases"
            element={
              <PlaceholderPage
                milestone="Milestone F4"
                title="KCD-8 상병 역검색"
                description="상병코드·상병명 기반 연관 치료약 역조회 도구가 구성됩니다."
              />
            }
          />
          <Route
            path="recalls"
            element={
              <PlaceholderPage
                milestone="Milestone F4"
                title="회수·판매중지 알림"
                description="식약처 위해의약품 활성 회수 목록이 구성됩니다."
              />
            }
          />
          <Route
            path="*"
            element={
              <PlaceholderPage
                milestone="404"
                title="페이지를 찾을 수 없습니다"
                description="요청하신 경로가 존재하지 않거나 이동되었습니다."
              />
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
