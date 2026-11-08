import type {
  ExperimentRequest,
  ExperimentResult,
  JsonValue,
  ModelDetail,
  ModelList,
} from "./types";

/** HTTP errors retain JSON (including FastAPI 422); network errors have no status. */
export class ApiRequestError extends Error {
  readonly status: number | null;
  readonly body: JsonValue;

  constructor(status: number | null, body: JsonValue, cause?: unknown) {
    super(status === null ? "API 서버에 연결할 수 없습니다." : `API 요청 실패 (HTTP ${status})`, {
      cause,
    });
    this.name = "ApiRequestError";
    this.status = status;
    this.body = body;
  }
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  let response: Response;
  let text: string;
  try {
    response = await fetch(
      `/api${path}`,
      body === undefined
        ? undefined
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          },
    );
    text = await response.text();
  } catch (cause) {
    throw new ApiRequestError(null, null, cause);
  }
  // Proxy errors may be plain text. Never turn an HTTP failure into a JSON parse error.
  let payload: JsonValue;
  try {
    payload = JSON.parse(text) as JsonValue;
  } catch (cause) {
    throw new ApiRequestError(response.status, null, cause);
  }
  if (!response.ok) throw new ApiRequestError(response.status, payload);
  return payload as T;
}

/** No automatic retry, browser timeout, conversation state or model fallback. */
export const api = {
  listModels: (): Promise<ModelList> => request("/models"),
  showModel: (model: string): Promise<ModelDetail> => request("/models/show", { model }),
  chat: (body: ExperimentRequest): Promise<ExperimentResult> => request("/experiments/chat", body),
};
