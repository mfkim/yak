import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Pill, ShieldCheck, Stethoscope } from "lucide-react";
import { api } from "../api/client";
import { SearchBox } from "../components/SearchBox";

const SAMPLE_QUERIES = ["타이레놀", "아세트아미노펜", "이부프로펜", "아스피린"];

const FEATURES = [
  {
    to: "/pills",
    title: "낱알 식별",
    desc: "모양, 색상, 각인으로 약을 찾아보세요.",
    icon: Pill,
  },
  {
    to: "/safety",
    title: "복용 안전성 점검",
    desc: "함께 복용하는 약의 주의 정보를 확인하세요.",
    icon: ShieldCheck,
  },
  {
    to: "/diseases",
    title: "질환으로 의약품 찾기",
    desc: "질환명이나 상병코드로 허가 의약품을 검색하세요.",
    icon: Stethoscope,
  },
];

export function HomePage() {
  const navigate = useNavigate();
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    staleTime: 300_000,
  });

  return (
    <div className="home-page">
      <section className="home-hero">
        <div className="home-hero-copy">
          <div className="home-eyebrow">
            <span className="status-dot" />
            의약품 정보를 더 쉽고 정확하게
            {health && <span className="catalog-count">{health.drugs.toLocaleString("ko-KR")}개 품목</span>}
          </div>
          <h1>
            약에 대한 모든 정보,
            <br />
            <span>한 곳에서 정확하게.</span>
          </h1>
          <p className="home-intro">
            의약품을 검색하고, 성분과 허가 정보를 확인하고,
            <br className="desktop-break" /> 함께 복용하는 약의 안전성까지 살펴보세요.
          </p>

          <div className="home-search">
            <SearchBox size="lg" placeholder="의약품명, 성분명으로 검색" />
          </div>

          <div className="home-quick-search">
            <span className="quick-search-label">빠른 검색</span>
            {SAMPLE_QUERIES.map((term) => (
              <button
                key={term}
                type="button"
                onClick={() => navigate(`/search?q=${encodeURIComponent(term)}`)}
                className="quick-search-chip"
              >
                {term}
              </button>
            ))}
          </div>
        </div>

      </section>

      <section className="home-tools" aria-labelledby="features-heading">
        <div className="section-heading">
          <div>
            <p className="section-eyebrow">둘러보기</p>
            <h2 id="features-heading">필요한 도구를 바로 시작하세요</h2>
            <p>원하는 정보에 맞는 기능을 선택해 보세요.</p>
          </div>
        </div>

        <div className="home-feature-grid">
          {FEATURES.map(({ to, title, desc, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className="home-feature-card"
            >
              <span className="feature-icon">
                <Icon className="h-5 w-5" strokeWidth={1.8} aria-hidden="true" />
              </span>
              <span className="feature-copy">
                <strong>{title}</strong>
                <span>{desc}</span>
              </span>
              <ArrowRight className="feature-arrow" aria-hidden="true" />
            </Link>
          ))}
        </div>

        <div className="home-extra-link">
          <Link
            to="/search?has_monograph=true"
            className="inline-flex items-center gap-1.5"
          >
            FDA 임상약리 정보가 있는 의약품 살펴보기
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>
    </div>
  );
}
