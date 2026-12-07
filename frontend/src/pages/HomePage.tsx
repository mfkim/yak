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
    <div className="mx-auto max-w-5xl space-y-16 py-12 md:space-y-20 md:py-20">
      <section className="mx-auto max-w-3xl text-center">
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-600">
          <span className="h-1.5 w-1.5 rounded-full bg-blue-600" />
          의약품 통합 정보
          {health && (
            <>
              <span className="h-3 w-px bg-slate-200" />
              <span>{health.drugs.toLocaleString("ko-KR")}개 품목</span>
            </>
          )}
        </div>

        <h1 className="text-4xl font-bold leading-tight tracking-tight text-slate-950 sm:text-5xl sm:leading-[1.2]">
          약에 대한 모든 정보,
          <br />
          <span className="text-blue-700">한 곳에서 정확하게.</span>
        </h1>
        <p className="mx-auto mt-5 max-w-xl text-sm leading-7 text-slate-500 sm:text-base">
          의약품을 검색하고, 성분과 허가 정보를 확인하고,
          <br className="hidden sm:block" /> 함께 복용하는 약의 안전성까지 살펴보세요.
        </p>

        <div className="mx-auto mt-9 max-w-2xl">
          <SearchBox size="lg" placeholder="의약품명, 성분명으로 검색" />
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
          <span className="mr-1 text-xs font-medium text-slate-400">빠른 검색</span>
          {SAMPLE_QUERIES.map((term) => (
            <button
              key={term}
              type="button"
              onClick={() => navigate(`/search?q=${encodeURIComponent(term)}`)}
              className="rounded-full border border-slate-200/80 bg-white/70 px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700"
            >
              {term}
            </button>
          ))}
        </div>
      </section>

      <section aria-labelledby="features-heading">
        <div className="mb-5 flex items-end justify-between gap-4">
          <div>
            <h2 id="features-heading" className="text-lg font-bold tracking-tight text-slate-900">
              필요한 정보를 찾아보세요
            </h2>
            <p className="mt-1 text-sm text-slate-500">자주 사용하는 기능을 바로 시작할 수 있어요.</p>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          {FEATURES.map(({ to, title, desc, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className="group flex min-h-36 items-start gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 transition-all hover:-translate-y-0.5 hover:border-blue-200 hover:shadow-lg hover:shadow-slate-900/[0.04] sm:p-6"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                <Icon className="h-5 w-5" strokeWidth={1.8} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center justify-between gap-2 text-sm font-semibold text-slate-900">
                  {title}
                  <ArrowRight className="h-4 w-4 shrink-0 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-blue-700" />
                </span>
                <span className="mt-1.5 block text-sm leading-6 text-slate-500">{desc}</span>
              </span>
            </Link>
          ))}
        </div>

        <div className="mt-5 text-center">
          <Link
            to="/search?has_monograph=true"
            className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 transition-colors hover:text-blue-700"
          >
            FDA 임상약리 모노그래프가 있는 의약품 보기
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>
    </div>
  );
}
