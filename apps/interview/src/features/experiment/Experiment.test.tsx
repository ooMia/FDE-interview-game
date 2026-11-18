// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import InterviewPrototype from "../../InterviewPrototype";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function setup() {
  const calls: { path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
    calls.push({ path, body: init?.body ? JSON.parse(init.body as string) : null });
    if (path === "/api/models")
      return Promise.resolve(Response.json({ models: [{ model: "org/example:tag" }] }));
    if (path === "/api/models/show")
      return Promise.resolve(Response.json({ details: {}, thinking: { values: [false, true] } }));
    return Promise.resolve(
      Response.json({
        request_id: "synthetic",
        value: { reply: "hello" },
        content: '{"reply":"hello"}',
        thinking: null,
        raw_response: { done: true },
        metrics: { total_duration: 100 },
      }),
    );
  });
  render(<InterviewPrototype />);
  fireEvent.click(screen.getByRole("button", { name: /04.*실험/ }));
  return calls;
}

test("synchronizes JSON and forms without losing schema or extension options", async () => {
  setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  const editor = screen.getByRole("textbox", { name: "JSON 요청" });
  fireEvent.change(editor, {
    target: {
      value: JSON.stringify({
        model: "org/example:tag",
        messages: [],
        format: { type: "object" },
        options: { seed: 7 },
        stream: false,
      }),
    },
  });
  await screen.findByRole("option", { name: "false" });
  fireEvent.change(screen.getByLabelText("Temperature"), { target: { value: "0.2" } });
  expect(JSON.parse((editor as HTMLTextAreaElement).value)).toMatchObject({
    format: { type: "object" },
    options: { seed: 7, temperature: 0.2 },
  });
  fireEvent.change(screen.getByLabelText("사고 옵션"), { target: { value: "false" } });
  expect(JSON.parse((editor as HTMLTextAreaElement).value).think).toBe(false);
  fireEvent.change(screen.getByLabelText("사고 옵션"), { target: { value: "default" } });
  expect(JSON.parse((editor as HTMLTextAreaElement).value)).not.toHaveProperty("think");
});

test("runs one request envelope and retains input and result across navigation", async () => {
  const calls = setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  fireEvent.change(screen.getByLabelText("모델"), { target: { value: "org/example:tag" } });
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  await waitFor(() => expect(screen.getByLabelText("검증된 값").textContent).toContain("hello"));
  const sent = calls.find((c) => c.path === "/api/experiments/chat")?.body;
  expect(sent).toMatchObject({
    request_id: expect.stringMatching(/^[a-f0-9-]{36}$/),
    expose_thinking: false,
    request: { model: "org/example:tag", stream: false },
  });
  expect(sent).not.toHaveProperty("request.think");
  fireEvent.click(screen.getByRole("button", { name: /01.*준비/ }));
  fireEvent.click(screen.getByRole("button", { name: /04.*실험/ }));
  expect(screen.getByLabelText("검증된 값").textContent).toContain("hello");
  expect((screen.getByLabelText("모델") as HTMLSelectElement).value).toBe("org/example:tag");
});

test.each(["{", "[]", "null"])("blocks invalid editor root %s before sending", async (value) => {
  const calls = setup();
  fireEvent.change(screen.getByRole("textbox", { name: "JSON 요청" }), { target: { value } });
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  expect(screen.getByRole("alert").textContent).toContain("JSON");
  expect(calls.some((c) => c.path === "/api/experiments/chat")).toBe(false);
});

test("locks editing and prevents duplicate runs while navigating during a request", async () => {
  const calls = setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  let finish!: (value: Response) => void;
  const original = globalThis.fetch;
  let generations = 0;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
    if (path !== "/api/experiments/chat") return original(path, init);
    generations++;
    return new Promise<Response>((resolve) => {
      finish = resolve;
    });
  });
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  fireEvent.click(screen.getByRole("button", { name: "실행 중…" }));
  expect((screen.getByLabelText("JSON 요청") as HTMLTextAreaElement).disabled).toBe(true);
  expect((screen.getByLabelText("사고 출력 표시") as HTMLInputElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: /02.*면접/ }));
  fireEvent.click(screen.getByRole("button", { name: /04.*실험/ }));
  expect((screen.getByRole("button", { name: "실행 중…" }) as HTMLButtonElement).disabled).toBe(
    true,
  );
  finish(
    Response.json({
      request_id: "pending",
      value: 42,
      content: "42",
      thinking: null,
      raw_response: {},
      metrics: {},
    }),
  );
  await waitFor(() => expect(screen.getByLabelText("검증된 값").textContent).toBe("42"));
  expect(generations).toBe(1);
  expect(calls.filter((c) => c.path === "/api/models")).toHaveLength(1);
});

test.each([422, 404, 503, 504])(
  "retains editable inputs and shows server failure %s without retry",
  async (status) => {
    setup();
    await screen.findByRole("option", { name: "org/example:tag" });
    const original = globalThis.fetch;
    let generations = 0;
    vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
      if (path !== "/api/experiments/chat") return original(path, init);
      generations++;
      return Promise.resolve(
        Response.json(
          status === 422
            ? { detail: [{ msg: "required", loc: ["body"], type: "missing" }] }
            : { code: "synthetic_failure", message: "safe", request_id: "id", retryable: true },
          { status },
        ),
      );
    });
    const editor = screen.getByLabelText("JSON 요청") as HTMLTextAreaElement;
    const before = editor.value;
    fireEvent.click(screen.getByRole("button", { name: "실행" }));
    expect((await screen.findByRole("alert")).textContent).toContain(String(status));
    expect(editor.value).toBe(before);
    expect(editor.disabled).toBe(false);
    expect(generations).toBe(1);
  },
);

test("shows thinking separately only when requested and clears old result on toggle", async () => {
  setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  const original = globalThis.fetch;
  let body: unknown;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
    if (path !== "/api/experiments/chat") return original(path, init);
    body = JSON.parse(init?.body as string);
    return Promise.resolve(
      Response.json({
        request_id: "id",
        value: { reply: "final" },
        content: "final",
        thinking: "synthetic thought",
        raw_response: { message: { thinking: "synthetic thought" } },
        metrics: { eval_count: 7 },
      }),
    );
  });
  fireEvent.click(screen.getByLabelText("사고 출력 표시"));
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  await waitFor(() =>
    expect(screen.getByLabelText("사고 출력 / thinking").textContent).toBe("synthetic thought"),
  );
  expect(body).toMatchObject({ expose_thinking: true });
  expect(screen.getByLabelText("최종 내용 / content").textContent).toBe("final");
  fireEvent.click(screen.getByLabelText("사고 출력 표시"));
  expect(screen.queryByLabelText("사고 출력 / thinking")).toBeNull();
  expect(screen.queryByLabelText("원문 / raw_response")).toBeNull();
});

test("ignores stale detail responses after a model change", async () => {
  setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  let resolveOld!: (value: Response) => void;
  vi.stubGlobal("fetch", (_path: string, init?: RequestInit) => {
    const model = (JSON.parse(init?.body as string) as { model: string }).model;
    if (model === "old")
      return new Promise<Response>((resolve) => {
        resolveOld = resolve;
      });
    return Promise.resolve(Response.json({ thinking: { values: ["low", "high"] } }));
  });
  const editor = screen.getByLabelText("JSON 요청") as HTMLTextAreaElement;
  fireEvent.change(editor, { target: { value: JSON.stringify({ model: "old" }) } });
  fireEvent.change(editor, { target: { value: JSON.stringify({ model: "new" }) } });
  await screen.findByRole("option", { name: "high" });
  await act(async () => {
    resolveOld(Response.json({ thinking: { values: [false, true] } }));
  });
  await waitFor(() => expect(screen.queryByRole("option", { name: "false" })).toBeNull());
  expect(screen.getByRole("option", { name: "high" })).toBeTruthy();
});

test("loads models only after first entry and supports empty/error/explicit refresh", async () => {
  let count = 0;
  vi.stubGlobal("fetch", () => {
    count++;
    if (count === 1) return Promise.resolve(Response.json({ models: [] }));
    if (count === 2)
      return Promise.resolve(
        Response.json(
          { code: "connection", message: "offline", retryable: true, request_id: null },
          { status: 503 },
        ),
      );
    return Promise.resolve(Response.json({ models: [{ name: "recovered" }] }));
  });
  render(<InterviewPrototype />);
  expect(count).toBe(0);
  fireEvent.click(screen.getByRole("button", { name: /04.*실험/ }));
  await screen.findByText("설치된 모델이 없습니다.");
  expect((screen.getByLabelText("모델") as HTMLSelectElement).value).toBe("");
  fireEvent.click(screen.getByRole("button", { name: "모델 목록 새로고침" }));
  expect((await screen.findByRole("alert")).textContent).toContain("503");
  fireEvent.click(screen.getByRole("button", { name: "모델 목록 새로고침" }));
  await screen.findByRole("option", { name: "recovered" });
  expect(count).toBe(3);
  expect((screen.getByLabelText("모델") as HTMLSelectElement).value).toBe("");
});

test("keeps unknown think values from JSON and removes the previous result before a new run", async () => {
  setup();
  await screen.findByRole("option", { name: "org/example:tag" });
  const editor = screen.getByLabelText("JSON 요청") as HTMLTextAreaElement;
  const original = globalThis.fetch;
  let finish!: (response: Response) => void;
  let sent: unknown;
  vi.stubGlobal("fetch", (path: string, init?: RequestInit) => {
    if (path === "/api/models/show") return Promise.resolve(Response.json({ details: {} }));
    if (path !== "/api/experiments/chat") return original(path, init);
    sent = JSON.parse(init?.body as string);
    return new Promise<Response>((resolve) => {
      finish = resolve;
    });
  });
  fireEvent.change(editor, {
    target: {
      value: JSON.stringify({
        model: "manual-model",
        messages: [],
        format: { type: "object" },
        think: "high",
      }),
    },
  });
  await screen.findByText(/사고 옵션 지원 여부 미확인/);
  expect((screen.getByLabelText("사고 옵션") as HTMLSelectElement).value).toBe('"high"');
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  expect(sent).toMatchObject({ request: { think: "high" } });
  finish(
    Response.json({
      request_id: "id",
      value: 1,
      content: "1",
      thinking: null,
      raw_response: {},
      metrics: {},
    }),
  );
  await screen.findByLabelText("검증된 값");
  fireEvent.click(screen.getByRole("button", { name: "실행" }));
  expect(screen.queryByLabelText("검증된 값")).toBeNull();
  finish(
    Response.json(
      { code: "timeout", message: "safe", request_id: "id", retryable: true },
      { status: 504 },
    ),
  );
  await screen.findByRole("alert");
});
