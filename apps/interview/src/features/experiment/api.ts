import { request } from "../../api/client";
export { ApiRequestError } from "../../api/client";
import type { ExperimentRequest, ExperimentResult, ModelDetail, ModelList } from "./types";

/** No automatic retry, browser timeout, conversation state or model fallback. */
export const api = {
  listModels: (): Promise<ModelList> => request("/models"),
  showModel: (model: string): Promise<ModelDetail> => request("/models/show", { model }),
  chat: (body: ExperimentRequest): Promise<ExperimentResult> => request("/experiments/chat", body),
};
