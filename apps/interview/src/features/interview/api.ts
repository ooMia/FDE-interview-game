import { request } from "../../api/client";
import type { Answer, Create, Reflection, Result, Snapshot, Summary } from "./types";

const path = (id: string) => `/interviews/${encodeURIComponent(id)}`;
export const interviewApi = {
  list: () => request<Summary[]>("/interviews"),
  create: (body: Create) => request<Snapshot>("/interviews", body),
  get: (id: string) => request<Snapshot>(path(id)),
  submit: (id: string, body: Answer) => request<Snapshot>(`${path(id)}/answers`, body),
  resume: (id: string, request_id: string) =>
    request<Snapshot>(`${path(id)}/resume`, { request_id }),
  retry: (id: string) => request<Snapshot>(`${path(id)}/retry`, {}),
  interrupt: (id: string) => request<Snapshot>(`${path(id)}/interrupt`, {}),
  result: (id: string) => request<Result>(`${path(id)}/result`),
  feedback: (id: string) => request<Result>(`${path(id)}/feedback`, {}),
  reflect: (id: string, items: Reflection[]) =>
    request<Result>(`${path(id)}/reflections`, { items }),
  delete: (id: string) => request<{ deleted: boolean }>(`${path(id)}/delete`, {}),
  export: (id: string) => request<unknown>(`${path(id)}/export`),
};
