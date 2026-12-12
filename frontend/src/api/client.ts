import createClient from "openapi-fetch";
import type { paths } from "./schema";

export interface ProblemDetails {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  code?: string;
  request_id?: string;
  errors?: unknown;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly title: string;
  readonly detail: string;
  readonly requestId?: string;

  constructor(params: {
    status: number;
    code: string;
    title: string;
    detail: string;
    requestId?: string;
  }) {
    super(params.detail || params.title);
    this.name = "ApiError";
    this.status = params.status;
    this.code = params.code;
    this.title = params.title;
    this.detail = params.detail;
    this.requestId = params.requestId;
  }
}

export const apiClient = createClient<paths>({
  baseUrl: "",
  headers: {
    Accept: "application/json",
  },
});

/** openapi-fetch 응답을 언랩하고 실패 시 RFC 9457 ApiError를 던집니다. */
export function unwrapApi<T>(result: {
  data?: T;
  error?: unknown;
  response: Response;
}): T {
  if (result.data !== undefined && result.response.ok) {
    return result.data;
  }

  const raw = (result.error ?? {}) as ProblemDetails;
  const status = raw.status ?? result.response.status ?? 500;
  const code = raw.code ?? (status === 404 ? "NOT_FOUND" : "API_ERROR");
  const title = raw.title ?? "요청을 처리하지 못했습니다";
  const detail =
    raw.detail ??
    (status >= 500
      ? "일시적인 서버 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
      : "요청 파라미터를 다시 확인해 주세요.");

  throw new ApiError({
    status,
    code,
    title,
    detail,
    requestId: raw.request_id ?? result.response.headers.get("X-Request-ID") ?? undefined,
  });
}
