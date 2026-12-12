import { Link } from "react-router-dom";
import { YakLogo } from "./YakLogo";

export function Footer() {
  return (
    <footer className="mt-16 border-t border-line bg-white">
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-5">
            <YakLogo size="sm" />
            <nav aria-label="푸터 링크" className="flex flex-wrap gap-4 text-xs text-slate-500">
              <Link to="/drugs" className="hover:text-slate-900">
                통합 검색
              </Link>
              <Link to="/drugs/advanced" className="hover:text-slate-900">
                상세 검색
              </Link>
              <Link to="/ident" className="hover:text-slate-900">
                낱알 식별
              </Link>
              <Link to="/dur" className="hover:text-slate-900">
                다제 DUR 점검
              </Link>
              <Link to="/diseases" className="hover:text-slate-900">
                상병 역검색
              </Link>
              <Link to="/recalls" className="hover:text-slate-900">
                회수·판매중지
              </Link>
            </nav>
          </div>
          <p className="text-xs text-slate-400">
            데이터 출처: 식약처 · 심평원 · KPIS · U.S. NLM · openFDA
          </p>
        </div>

        <p className="mt-4 text-xs leading-relaxed text-slate-400">
          본 플랫폼이 제공하는 의약품 정보는 공공데이터 기반 참고 자료이며, 의학적 진단·처방·투약
          결정을 대체하지 않습니다. 정확한 복약 상담은 의사 또는 약사와 상의하시기 바랍니다.
        </p>
      </div>
    </footer>
  );
}
