import { useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { RotateCcw, Search, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ImeInput } from "@/components/ui/ImeInput";
import {
  SEARCH_FLAG_FILTERS,
  type SearchFlagKey,
} from "@/features/search/searchOptions";

type DistributionStatus = "active" | "inactive" | "all";

interface SearchFields {
  productName: string;
  ingredientName: string;
  insuranceCode: string;
  manufacturer: string;
  ingredientCode: string;
  atcCode: string;
  etcOtc: "" | "전문의약품" | "일반의약품";
  payType: "" | "급여" | "비급여";
  status: DistributionStatus;
  flags: Record<SearchFlagKey, boolean>;
}

const EMPTY_FIELDS: SearchFields = {
  productName: "",
  ingredientName: "",
  insuranceCode: "",
  manufacturer: "",
  ingredientCode: "",
  atcCode: "",
  etcOtc: "",
  payType: "",
  status: "active",
  flags: {
    bioeq: false,
    safety_otc: false,
    bundle: false,
    patent: false,
    monograph: false,
    pregnancy: false,
    safety_letter: false,
    recall: false,
    rare: false,
    narcotic: false,
  },
};

const TEXT_FIELDS = [
  {
    key: "productName",
    label: "제품명",
    placeholder: "제품명을 입력하세요",
    example: "예: 타이레놀",
  },
  {
    key: "ingredientName",
    label: "성분명",
    placeholder: "성분명을 입력하세요",
    example: "예: 아세트아미노펜",
  },
  {
    key: "insuranceCode",
    label: "보험코드",
    placeholder: "보험코드를 입력하세요",
    example: "예: 648700010",
  },
  {
    key: "manufacturer",
    label: "제조·판매사",
    placeholder: "업체명을 입력하세요",
    example: "예: 한국얀센",
  },
  {
    key: "ingredientCode",
    label: "주성분코드",
    placeholder: "주성분코드를 입력하세요",
    example: "예: 199501ATB, 101301ATB, M223125",
  },
] as const;

const TEXT_SEARCH_KEYS = [
  "productName",
  "ingredientName",
  "insuranceCode",
  "manufacturer",
] as const;

function createInitialFields(searchParams: URLSearchParams): SearchFields {
  const etcOtc = searchParams.get("etc_otc");
  const payType = searchParams.get("pay_type");
  const status = searchParams.get("status");

  return {
    ...EMPTY_FIELDS,
    productName: searchParams.get("q") ?? "",
    ingredientCode: searchParams.get("ingr_code") ?? "",
    atcCode: searchParams.get("atc_lvl4") ?? "",
    etcOtc:
      etcOtc === "전문의약품" || etcOtc === "일반의약품" ? etcOtc : "",
    payType: payType === "급여" || payType === "비급여" ? payType : "",
    status:
      status === "inactive" || status === "all" ? status : "active",
    flags: {
      bioeq: searchParams.get("bioeq") === "1",
      safety_otc: searchParams.get("safety_otc") === "1",
      bundle: searchParams.get("bundle") === "1",
      patent: searchParams.get("patent") === "1",
      monograph: searchParams.get("monograph") === "1",
      pregnancy: searchParams.get("pregnancy") === "1",
      safety_letter: searchParams.get("safety_letter") === "1",
      recall: searchParams.get("recall") === "1",
      rare: searchParams.get("rare") === "1",
      narcotic: searchParams.get("narcotic") === "1",
    },
  };
}

export function AdvancedDrugSearchPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [fields, setFields] = useState(() => createInitialFields(searchParams));

  function updateField<K extends keyof SearchFields>(
    key: K,
    value: SearchFields[K],
  ) {
    setFields((current) => ({ ...current, [key]: value }));
  }

  function updateFlag(key: SearchFlagKey, checked: boolean) {
    setFields((current) => ({
      ...current,
      flags: { ...current.flags, [key]: checked },
    }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const params = new URLSearchParams();
    const query = TEXT_SEARCH_KEYS.map((key) => fields[key].trim())
      .filter(Boolean)
      .join(" ");

    if (query) params.set("q", query);
    if (fields.ingredientCode.trim())
      params.set("ingr_code", fields.ingredientCode.trim());
    if (fields.atcCode.trim()) params.set("atc_lvl4", fields.atcCode.trim());
    if (fields.etcOtc) params.set("etc_otc", fields.etcOtc);
    if (fields.payType) params.set("pay_type", fields.payType);
    if (fields.status !== "active") params.set("status", fields.status);
    if (searchParams.get("mode") === "smart") params.set("mode", "smart");
    for (const filter of SEARCH_FLAG_FILTERS) {
      if (fields.flags[filter.key]) params.set(filter.key, "1");
    }

    const queryString = params.toString();
    navigate(queryString ? `/drugs?${queryString}` : "/drugs");
  }

  function resetFields() {
    setFields(EMPTY_FIELDS);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="mb-6">
        <div className="flex items-center gap-2 text-xs font-semibold text-brand-700">
          <SlidersHorizontal className="h-4 w-4" />
          의약품 검색
        </div>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          약품 상세 검색
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          제품·성분·코드와 의약품 조건을 조합해 필요한 품목을 찾아보세요.
        </p>
      </header>

      <form onSubmit={handleSubmit}>
        <Card className="p-0">
          <div className="flex flex-col gap-3 border-b border-line p-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <div>
              <h2 className="text-sm font-bold text-slate-900">검색 조건</h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-500">
                텍스트 입력값은 통합 검색어로 함께 조회하고, 선택한 조건은 필터로 적용합니다.
              </p>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={resetFields}
              className="self-start sm:self-auto"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              검색 초기화
            </Button>
          </div>

          <div className="divide-y divide-line px-4 sm:px-6">
            {TEXT_FIELDS.map((field) => (
              <label
                key={field.key}
                className="grid gap-2 py-4 sm:grid-cols-[9rem_minmax(0,1fr)] sm:items-start sm:gap-4"
              >
                <span className="pt-2 text-sm font-semibold text-slate-700">
                  {field.label}
                </span>
                <span>
                  <ImeInput
                    type="text"
                    value={fields[field.key]}
                    onValueChange={(value) => updateField(field.key, value)}
                    placeholder={field.placeholder}
                    className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-4 focus:ring-brand-100/70"
                  />
                  <span className="mt-1.5 block text-xs text-slate-400">
                    {field.example}
                  </span>
                </span>
              </label>
            ))}

            <label className="grid gap-2 py-4 sm:grid-cols-[9rem_minmax(0,1fr)] sm:items-start sm:gap-4">
              <span className="pt-2 text-sm font-semibold text-slate-700">
                ATC 코드
              </span>
              <span>
                <ImeInput
                  type="text"
                  value={fields.atcCode}
                  onValueChange={(value) => updateField("atcCode", value)}
                  placeholder="ATC 분류코드 (1~5단계 코드 또는 접두사)"
                  className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-4 focus:ring-brand-100/70"
                />
                <span className="mt-1.5 block text-xs text-slate-400">
                  예: C10AA, R05X, M01AE02
                </span>
              </span>
            </label>
          </div>

          <div className="border-t border-line px-4 py-5 sm:px-6">
            <div className="grid gap-5 md:grid-cols-3">
              <RadioGroup
                label="전문·일반"
                name="etcOtc"
                value={fields.etcOtc}
                options={[
                  { value: "", label: "전체" },
                  { value: "전문의약품", label: "전문" },
                  { value: "일반의약품", label: "일반" },
                ]}
                onChange={(value) => updateField("etcOtc", value)}
              />
              <RadioGroup
                label="급여 구분"
                name="payType"
                value={fields.payType}
                options={[
                  { value: "", label: "전체" },
                  { value: "급여", label: "급여" },
                  { value: "비급여", label: "비급여" },
                ]}
                onChange={(value) => updateField("payType", value)}
              />
              <RadioGroup
                label="유통 상태"
                name="status"
                value={fields.status}
                options={[
                  { value: "active", label: "유통 중" },
                  { value: "inactive", label: "유통 중지" },
                  { value: "all", label: "전체" },
                ]}
                onChange={(value) => updateField("status", value)}
              />
            </div>
          </div>

          <fieldset className="border-t border-line px-4 py-5 sm:px-6">
            <legend className="text-sm font-semibold text-slate-700">
              안전·임상 조건
            </legend>
            <div className="mt-3 flex flex-wrap gap-2">
              {SEARCH_FLAG_FILTERS.map((filter) => (
                <label
                  key={filter.key}
                  className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-full border border-slate-200 px-3.5 text-xs font-medium text-slate-600 transition hover:border-brand-200 hover:bg-brand-50/50"
                >
                  <input
                    type="checkbox"
                    checked={fields.flags[filter.key]}
                    onChange={(event) =>
                      updateFlag(filter.key, event.target.checked)
                    }
                    className="h-4 w-4 accent-brand-600"
                  />
                  {filter.label}
                </label>
              ))}
            </div>
          </fieldset>

          <div className="flex flex-col-reverse gap-2 border-t border-line bg-slate-50/70 p-4 sm:flex-row sm:justify-end sm:px-6">
            <Button type="button" variant="secondary" onClick={resetFields}>
              조건 초기화
            </Button>
            <Button type="submit" variant="primary">
              <Search className="h-4 w-4" />
              검색하기
            </Button>
          </div>
        </Card>
      </form>

      <p className="mt-4 text-xs leading-relaxed text-slate-500">
        검색 결과는 식약처·심평원 등 공개 데이터의 검색 색인과 선택한 조건을 기준으로
        제공됩니다.
      </p>
    </div>
  );
}

interface RadioGroupProps<Value extends string> {
  label: string;
  name: string;
  value: Value;
  options: ReadonlyArray<{ value: Value; label: string }>;
  onChange: (value: Value) => void;
}

function RadioGroup<Value extends string>({
  label,
  name,
  value,
  options,
  onChange,
}: RadioGroupProps<Value>) {
  return (
    <fieldset>
      <legend className="text-sm font-semibold text-slate-700">{label}</legend>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {options.map((option) => (
          <label
            key={option.value || "all"}
            className={`inline-flex min-h-9 cursor-pointer items-center rounded-full border px-3 text-xs font-medium transition ${
              value === option.value
                ? "border-brand-300 bg-brand-50 text-brand-700"
                : "border-slate-200 bg-white text-slate-500 hover:bg-slate-50"
            } focus-within:ring-2 focus-within:ring-brand-200 focus-within:ring-offset-1`}
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="sr-only"
            />
            {option.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
