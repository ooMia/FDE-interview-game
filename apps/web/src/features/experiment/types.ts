/** JSON wire values. Server Pydantic/JSON Schema validation remains authoritative. */
export type JsonValue = null | boolean | number | string | JsonValue[] | JsonObject;
export type JsonObject = { [key: string]: JsonValue };
export type Think = boolean | string | null;

export interface ModelSummary {
  name?: string | null;
  model?: string | null;
  size?: number | null;
  modified_at?: string | null;
  digest?: string | null;
  details?: JsonObject | null;
}
export interface ModelList {
  models?: ModelSummary[] | null;
}
/** Optional provider metadata is preserved; missing support is not inferred. */
export type ModelDetail = JsonObject;
export interface ChatRequest {
  model: string;
  messages: { role: "system" | "user" | "assistant"; content: string; thinking?: string | null }[];
  format: JsonObject;
  options?: JsonObject;
  think?: Think;
  stream?: false;
  keep_alive?: string | number;
}
export interface ExperimentRequest {
  request_id: string;
  request: ChatRequest;
  expose_thinking?: boolean;
}
export interface GenerationMetrics {
  /** Durations are nanoseconds; counts are tokens. */
  total_duration?: number | null;
  load_duration?: number | null;
  prompt_eval_count?: number | null;
  prompt_eval_duration?: number | null;
  eval_count?: number | null;
  eval_duration?: number | null;
}
export interface ExperimentResult {
  request_id: string;
  value: JsonValue;
  content: string;
  thinking: string | null;
  raw_response: JsonObject;
  metrics: GenerationMetrics;
}
export interface ApiError {
  code: string;
  message: string;
  request_id: string | null;
  retryable: boolean;
}
export interface ValidationError {
  detail: { loc: (string | number)[]; msg: string; type: string; [key: string]: JsonValue }[];
}
