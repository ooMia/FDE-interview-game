import { afterEach, expect, test, vi } from "vite-plus/test";
import { api, ApiRequestError } from "./api";

afterEach(() => vi.unstubAllGlobals());

test("uses relative routes and preserves model names and experiment settings", async () => {
  const sent: Array<{ url: string; init?: RequestInit }> = [];
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) => {
    sent.push({ url, init });
    return Promise.resolve(Response.json({ models: [] }));
  });
  expect(await api.listModels()).toEqual({ models: [] });
  await api.showModel("org/model:tag");
  await api.chat({
    request_id: "synthetic",
    expose_thinking: false,
    request: {
      model: "org/model:tag",
      messages: [{ role: "user", content: "hello" }],
      format: { type: "object" },
      stream: false,
      think: false,
    },
  });
  expect(sent.map((item) => item.url)).toEqual([
    "/api/models",
    "/api/models/show",
    "/api/experiments/chat",
  ]);
  expect(JSON.parse(sent[1].init?.body as string)).toEqual({ model: "org/model:tag" });
  expect(JSON.parse(sent[2].init?.body as string)).toMatchObject({
    request_id: "synthetic",
    expose_thinking: false,
    request: { stream: false, think: false },
  });
  expect(new Headers(sent[2].init?.headers).get("Content-Type")).toBe("application/json");
});

test.each([404, 503, 504])("preserves API errors without retrying (%s)", async (status) => {
  const fetch = vi.fn(() =>
    Promise.resolve(
      Response.json(
        { code: "timeout", message: "safe", request_id: "id", retryable: true },
        { status },
      ),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  await expect(api.listModels()).rejects.toMatchObject({
    status,
    body: { code: "timeout", request_id: "id", retryable: true },
  });
  expect(fetch).toHaveBeenCalledTimes(1);
});

test("keeps FastAPI validation details and handles non-JSON proxy failures", async () => {
  vi.stubGlobal("fetch", () =>
    Promise.resolve(
      Response.json(
        { detail: [{ loc: ["body", "model"], msg: "required", type: "missing" }] },
        { status: 422 },
      ),
    ),
  );
  await expect(api.showModel("")).rejects.toMatchObject({
    status: 422,
    body: { detail: [{ msg: "required" }] },
  });
  vi.stubGlobal("fetch", () => Promise.resolve(new Response("proxy unavailable", { status: 502 })));
  await expect(api.listModels()).rejects.toBeInstanceOf(ApiRequestError);
});

test("reports a network failure without retrying", async () => {
  const fetch = vi.fn(() => Promise.reject(new TypeError("Failed to fetch")));
  vi.stubGlobal("fetch", fetch);
  await expect(api.listModels()).rejects.toMatchObject({ status: null, body: null });
  expect(fetch).toHaveBeenCalledTimes(1);
});

test("classifies a disconnected response body as a network failure", async () => {
  const response = new Response();
  vi.spyOn(response, "text").mockRejectedValue(new TypeError("terminated"));
  vi.stubGlobal("fetch", () => Promise.resolve(response));
  await expect(api.listModels()).rejects.toMatchObject({ status: null, body: null });
});
