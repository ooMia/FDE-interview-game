// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import InterviewApp from "./InterviewApp";

const profile = {
  profile_id: "synthetic",
  profile_version: "1",
  company: "합성 회사",
  title: "FDE",
  persona_role: "가상 면접관",
};
const question = {
  question_id: "q1",
  bundle_id: "b1",
  kind: "regular",
  text: "대안을 선택한 이유를 설명해 주세요.",
  intent: "근거 확인",
  bases: [],
};
const ready = {
  interview_id: "i1",
  profile_id: "synthetic",
  profile_version: "1",
  status: "ready",
  persona: { persona_id: "p", role: "가상 면접관", fictional: true },
  current_question: question,
  regular_question_count: 1,
  submitted_answers: [],
  questions: [question],
  last_error: null,
  question_deadline: null,
  interview_deadline: null,
  server_time: "2026-11-10T00:00:00Z",
};

function setup(uncertainCreation = false) {
  let state: Record<string, unknown> = { ...ready };
  const calls: { path: string; body: Record<string, unknown> | null }[] = [];
  let first = true;
  let reflectionSubmitted = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, options?: RequestInit) => {
      const body = typeof options?.body === "string" ? JSON.parse(options.body) : null;
      calls.push({ path, body });
      if (path === "/api/profiles") return Response.json([profile]);
      if (path === "/api/profiles/synthetic")
        return Response.json({
          ...profile,
          job: { company: profile.company, title: profile.title },
          source: { url: null, accessed_on: "2026-11-10" },
          persona: { role: profile.persona_role, objective: "합성 목표" },
          disclaimer: "가상 연습",
        });
      if (path === "/api/models") return Response.json({ models: [{ model: "synthetic" }] });
      if (path === "/api/interviews" && options?.method !== "POST")
        return Response.json([
          {
            interview_id: "i1",
            ...profile,
            status: state.status,
            created_at: "2026-11-10T00:00:00Z",
          },
        ]);
      if (path === "/api/interviews") {
        if (uncertainCreation && first) {
          first = false;
          throw new Error("uncertain delivery");
        }
        return Response.json(
          { ...ready, status: "generating", current_question: null, questions: [] },
          { status: 202 },
        );
      }
      if (path === "/api/interviews/i1/answers") {
        state = {
          ...ready,
          status: "completed",
          current_question: null,
          submitted_answers: [{ ...body, received_at: "2026-11-10T00:00:01Z" }],
        };
        return Response.json({ ...state, status: "generating" }, { status: 202 });
      }
      if (path === "/api/interviews/i1/interrupt") {
        state = { ...state, status: "interrupted", current_question: null };
        return Response.json(state);
      }
      if (path === "/api/interviews/i1/reflections") {
        reflectionSubmitted = true;
      }
      if (path === "/api/interviews/i1/result" || path === "/api/interviews/i1/reflections")
        return Response.json({
          interview_id: "i1",
          outcome: state.status === "interrupted" ? "interrupted" : "deferred",
          score: null,
          feedback: null,
          assessments: [],
          questions: [question],
          submitted_answers: state.submitted_answers,
          pre_reflections: ["기존 걱정"],
          reflections: body?.items ?? [],
          reflection_submitted: reflectionSubmitted,
          decisions: [
            {
              question_id: "q1",
              submission_id: (state.submitted_answers as { submission_id: string }[])[0]
                ?.submission_id,
              observation: "모델의 내부 관찰",
              observed_quote: "비용",
              unknowns: "범위 미확인",
              reason: "확인",
              action: "transition",
              bases: [],
              request_id: "r",
            },
          ],
        });
      if (path === "/api/interviews/i1") return Response.json(state);
      return Response.json({ code: "not_found", message: "not found" }, { status: 404 });
    }),
  );
  render(<InterviewApp />);
  return calls;
}

async function prepare(setOptions?: () => void) {
  fireEvent.click(await screen.findByRole("checkbox", { name: "합성 회사 · FDE" }));
  fireEvent.change(screen.getByLabelText("지원 자료 텍스트"), {
    target: { value: "  합성 지원 자료\n" },
  });
  fireEvent.click(screen.getByRole("button", { name: /면접 준비하기/ }));
  await waitFor(() =>
    expect(document.querySelector('#interview-models option[value="synthetic"]')).not.toBeNull(),
  );
  fireEvent.change(screen.getByLabelText("모델 이름"), { target: { value: "synthetic" } });
  fireEvent.change(screen.getByLabelText("면접 전 생각해 둔 질문"), {
    target: { value: "기존 걱정" },
  });
  setOptions?.();
  fireEvent.click(screen.getByRole("button", { name: "면접 시작" }));
}

afterEach(() => {
  cleanup();
  localStorage.removeItem("fde.interview.drafts.v1");
  vi.unstubAllGlobals();
});

test("actual app sends materials and config, submits exact answer, collects reflection before interpretation", async () => {
  const calls = setup();
  await prepare(() => {
    fireEvent.change(screen.getByLabelText("감독관 성향"), { target: { value: "challenger" } });
    fireEvent.change(screen.getByLabelText("질문 초점"), { target: { value: "verification" } });
    fireEvent.change(screen.getByLabelText("주제별 후속 질문 상한"), { target: { value: "0" } });
  });
  await screen.findByRole("heading", { name: question.text });
  const created = calls.find((c) => c.path === "/api/interviews" && c.body)!.body!;
  expect(created).toMatchObject({
    duration_seconds: 900,
    max_followups: 0,
    max_regular: 3,
    supervisor_style: "challenger",
    context_policy: "source_refs_v1",
    config: { system_prompt: expect.stringContaining("직접 구현한 범위") },
  });
  expect(created.materials_text).toBe("  합성 지원 자료\n");
  expect(created.pre_reflections).toEqual(["기존 걱정"]);
  expect(created.config).toMatchObject({
    model: "synthetic",
    options: { num_ctx: 32768 },
    think: false,
  });
  fireEvent.change(screen.getByLabelText("면접 답변"), {
    target: { value: "  비용을 비교했습니다.\n" },
  });
  fireEvent.click(screen.getByRole("button", { name: "답변 전송" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  expect(calls.find((c) => c.path.endsWith("/answers"))!.body!.text).toBe(
    "  비용을 비교했습니다.\n",
  );
  expect(screen.queryByText("모델의 내부 관찰")).toBeNull();
  expect(screen.queryByRole("button", { name: "최종 피드백 받기" })).toBeNull();
  fireEvent.change(screen.getByLabelText("새로 떠오른 질문이나 설명할 내용"), {
    target: { value: "비교 비용의 범위는 무엇인가" },
  });
  fireEvent.change(screen.getByLabelText("면접 전부터 알고 있었나요?"), {
    target: { value: "no" },
  });
  fireEvent.change(screen.getByLabelText("다음 준비에 도움이 되나요?"), {
    target: { value: "yes" },
  });
  fireEvent.click(screen.getByRole("button", { name: "회고 제출" }));
  await screen.findByText("모델의 내부 관찰");
  expect(screen.getByRole("button", { name: "최종 피드백 받기" })).toBeTruthy();
  expect(calls.find((c) => c.path.endsWith("/reflections"))!.body!.items).toMatchObject([
    { text: "비교 비용의 범위는 무엇인가", was_known: false, useful: true },
  ]);
  expect(screen.queryByText(/합격|75점/)).toBeNull();
});

test("uncertain creation retries the same payload and does not invent an interview", async () => {
  const calls = setup(true);
  await prepare();
  await screen.findByRole("button", { name: "시작 요청 다시 확인" });
  expect(screen.queryByRole("heading", { name: question.text })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "시작 요청 다시 확인" }));
  await screen.findByRole("heading", { name: question.text });
  const attempts = calls.filter((c) => c.path === "/api/interviews" && c.body);
  expect(attempts).toHaveLength(2);
  expect(attempts[0].body).toEqual(attempts[1].body);
});

test("draft survives navigation and stop uses actual server interruption", async () => {
  const calls = setup();
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.change(screen.getByLabelText("면접 답변"), { target: { value: "전송하지 않은 초안" } });
  fireEvent.click(screen.getByRole("button", { name: "준비" }));
  fireEvent.click(screen.getByRole("button", { name: "면접" }));
  expect((screen.getByLabelText("면접 답변") as HTMLTextAreaElement).value).toBe(
    "전송하지 않은 초안",
  );
  fireEvent.click(screen.getByRole("button", { name: "면접 중단" }));
  await waitFor(() => expect(calls.some((c) => c.path.endsWith("/interrupt"))).toBe(true));
  await screen.findByText("중단한 면접 기록");
  expect(calls.some((c) => c.path.endsWith("/answers"))).toBe(false);
});

test("a definitive rejected start unlocks configuration for correction", async () => {
  setup();
  const original = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, options?: RequestInit) =>
    path === "/api/interviews" && options?.method === "POST"
      ? Promise.resolve(
          Response.json({ message: "선택한 JD를 찾을 수 없습니다." }, { status: 404 }),
        )
      : original(path, options),
  );
  await prepare();
  await screen.findByRole("alert");
  expect((screen.getByLabelText("모델 이름") as HTMLInputElement).disabled).toBe(false);
});

test("a definitive rejected answer preserves an editable draft", async () => {
  setup();
  const original = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, options?: RequestInit) =>
    path.endsWith("/answers")
      ? Promise.resolve(Response.json({ message: "현재 질문을 확인해 주세요." }, { status: 409 }))
      : original(path, options),
  );
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.change(screen.getByLabelText("면접 답변"), { target: { value: "보존할 초안" } });
  fireEvent.click(screen.getByRole("button", { name: "답변 전송" }));
  await screen.findByRole("alert");
  await waitFor(() =>
    expect((screen.getByLabelText("면접 답변") as HTMLTextAreaElement).disabled).toBe(false),
  );
  expect((screen.getByLabelText("면접 답변") as HTMLTextAreaElement).value).toBe("보존할 초안");
});

test("terminal results can be retried after a temporary read failure", async () => {
  setup();
  const original = globalThis.fetch;
  let fail = true;
  vi.stubGlobal("fetch", (path: string, options?: RequestInit) => {
    if (path.endsWith("/result") && fail) {
      fail = false;
      return Promise.resolve(Response.json({ message: "일시 오류" }, { status: 503 }));
    }
    return original(path, options);
  });
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.click(screen.getByRole("button", { name: "면접 중단" }));
  await screen.findByRole("alert");
  fireEvent.click(screen.getByRole("button", { name: "결과" }));
  fireEvent.click(screen.getByRole("button", { name: "결과 다시 불러오기" }));
  await screen.findByText("중단한 면접 기록");
});

test("pending reflection prevents replacing the session and releases busy afterwards", async () => {
  setup();
  const original = globalThis.fetch;
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  vi.stubGlobal("fetch", async (path: string, options?: RequestInit) => {
    if (path.endsWith("/reflections")) await gate;
    return original(path, options);
  });
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.click(screen.getByRole("button", { name: "면접 중단" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  fireEvent.click(screen.getByRole("button", { name: "새 발견 없음으로 마치기" }));
  fireEvent.click(screen.getByRole("button", { name: "준비" }));
  fireEvent.click(screen.getByRole("button", { name: /면접 준비하기/ }));
  expect(screen.queryByRole("heading", { name: "면접 시작 전" })).toBeNull();
  release();
  fireEvent.click(screen.getByRole("button", { name: "결과" }));
  await screen.findByText("새 발견 없음으로 기록했습니다.");
  fireEvent.click(screen.getByRole("button", { name: "준비" }));
  fireEvent.click(screen.getByRole("button", { name: /면접 준비하기/ }));
  await screen.findByRole("heading", { name: "면접 시작 전" });
  expect((screen.getByRole("button", { name: "면접 시작" }) as HTMLButtonElement).disabled).toBe(
    false,
  );
});

test("reflection limit includes draft and rejected submissions remain editable", async () => {
  const calls = setup();
  const original = globalThis.fetch;
  vi.stubGlobal("fetch", (path: string, options?: RequestInit) =>
    path.endsWith("/reflections")
      ? Promise.resolve(Response.json({ detail: "invalid reflection" }, { status: 422 }))
      : original(path, options),
  );
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.change(screen.getByLabelText("면접 답변"), { target: { value: "합성 답변" } });
  fireEvent.click(screen.getByRole("button", { name: "답변 전송" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  for (let i = 0; i < 20; i++) {
    fireEvent.change(screen.getByLabelText("새로 떠오른 질문이나 설명할 내용"), {
      target: { value: `회고 ${i}` },
    });
    fireEvent.change(screen.getByLabelText("면접 전부터 알고 있었나요?"), {
      target: { value: "no" },
    });
    fireEvent.change(screen.getByLabelText("다음 준비에 도움이 되나요?"), {
      target: { value: "yes" },
    });
    fireEvent.click(screen.getByRole("button", { name: "회고 항목 추가" }));
  }
  expect(
    (screen.getByRole("button", { name: "회고 항목 추가" }) as HTMLButtonElement).disabled,
  ).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "회고 항목 1 삭제" }));
  fireEvent.click(screen.getByRole("button", { name: "회고 제출" }));
  await screen.findByRole("alert");
  expect(
    (screen.getByLabelText("새로 떠오른 질문이나 설명할 내용") as HTMLTextAreaElement).disabled,
  ).toBe(false);
  expect(calls.filter((c) => c.path.endsWith("/answers"))).toHaveLength(1);
});

test("existing server interview can be reopened without creating another session", async () => {
  const calls = setup();
  fireEvent.click(screen.getByRole("button", { name: "결과" }));
  fireEvent.click(await screen.findByRole("button", { name: /기록 열기/ }));
  await screen.findByRole("heading", { name: question.text });
  expect(calls.filter((c) => c.path === "/api/interviews" && c.body !== null)).toHaveLength(0);
});

test("installed models remain suggestions until the user chooses one", async () => {
  const calls = setup();
  fireEvent.click(await screen.findByRole("checkbox", { name: "합성 회사 · FDE" }));
  fireEvent.change(screen.getByLabelText("지원 자료 텍스트"), {
    target: { value: "합성 지원 자료" },
  });
  fireEvent.click(screen.getByRole("button", { name: /면접 준비하기/ }));
  await waitFor(() =>
    expect(document.querySelector('#interview-models option[value="synthetic"]')).not.toBeNull(),
  );
  const input = screen.getByLabelText("모델 이름") as HTMLInputElement;
  const start = screen.getByRole("button", { name: "면접 시작" }) as HTMLButtonElement;
  expect(input.value).toBe("");
  expect(start.disabled).toBe(true);
  expect(calls.filter((call) => call.path === "/api/interviews" && call.body)).toHaveLength(0);
  fireEvent.change(input, { target: { value: "synthetic" } });
  expect(start.disabled).toBe(false);
  fireEvent.click(start);
  await screen.findByRole("heading", { name: question.text });
  expect(
    calls.find((call) => call.path === "/api/interviews" && call.body)?.body?.config,
  ).toMatchObject({
    model: "synthetic",
  });
});

function archiveService(failDelete = false, status = "completed") {
  const calls: string[] = [];
  let deleted = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string) => {
      calls.push(path);
      if (path === "/api/profiles") return Response.json([]);
      if (path === "/api/interviews")
        return Response.json(
          deleted
            ? []
            : [
                {
                  ...profile,
                  interview_id: "saved",
                  status,
                  created_at: "2026-11-10T00:00:00Z",
                },
              ],
        );
      if (path === "/api/interviews/saved")
        return Response.json({
          ...ready,
          interview_id: "saved",
          status,
          current_question: null,
        });
      if (path.endsWith("/result"))
        return Response.json({
          interview_id: "saved",
          outcome: "deferred",
          questions: [question],
          submitted_answers: [],
          pre_reflections: ["보존된 사전 기록"],
          reflections: [],
          reflection_submitted: true,
          decisions: [],
        });
      if (path.endsWith("/delete")) {
        if (failDelete)
          return Response.json({ message: "기록을 삭제하지 못했습니다." }, { status: 503 });
        deleted = true;
        return Response.json({ deleted: true });
      }
      return Response.json({ message: "not found" }, { status: 404 });
    }),
  );
  render(<InterviewApp />);
  return calls;
}

test("saved interviews can be opened directly from the first screen", async () => {
  const calls = archiveService();
  fireEvent.click(await screen.findByRole("button", { name: "기록 열기" }));
  await screen.findByText("보존된 사전 기록");
  expect(calls.filter((path) => path === "/api/interviews/saved/result")).toHaveLength(1);
});

test("deleting a saved interview requires confirmation and removes it from history", async () => {
  const calls = archiveService();
  fireEvent.click(await screen.findByRole("button", { name: "기록 삭제" }));
  expect(calls.some((path) => path.endsWith("/delete"))).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "삭제 취소" }));
  expect(calls.some((path) => path.endsWith("/delete"))).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "기록 삭제" }));
  fireEvent.click(screen.getByRole("button", { name: "영구 삭제" }));
  await waitFor(() => expect(screen.queryByRole("button", { name: "기록 열기" })).toBeNull());
  expect(calls.filter((path) => path.endsWith("/delete"))).toHaveLength(1);
});

test("failed deletion preserves the record and shows the server message", async () => {
  archiveService(true);
  fireEvent.click(await screen.findByRole("button", { name: "기록 삭제" }));
  fireEvent.click(screen.getByRole("button", { name: "영구 삭제" }));
  await screen.findByText("기록을 삭제하지 못했습니다.");
  expect(screen.getByRole("button", { name: "기록 열기" })).not.toBeNull();
});

test("active interview records cannot be deleted from history", async () => {
  archiveService(false, "ready");
  const button = await screen.findByRole("button", { name: "기록 삭제" });
  expect((button as HTMLButtonElement).disabled).toBe(true);
});

test("temporary model outage offers retry without interrupting or resubmitting the answer", async () => {
  const calls = setup();
  const original = globalThis.fetch;
  let recovered = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, options?: RequestInit) => {
      if (path === "/api/interviews/i1/retry") {
        recovered = true;
        calls.push({ path, body: {} });
        return Response.json({ ...ready, status: "generating" }, { status: 202 });
      }
      if (path === "/api/interviews/i1" && !recovered)
        return Response.json({
          ...ready,
          current_question: null,
          last_error: { code: "overloaded", message: "일시적인 모델 오류", retryable: true },
        });
      return original(path, options);
    }),
  );
  await prepare();
  fireEvent.click(await screen.findByRole("button", { name: "응답 다시 받기" }));
  await screen.findByText(question.text);
  expect(calls.filter((c) => c.path.endsWith("/retry"))).toHaveLength(1);
  expect(
    calls.filter((c) => c.path.endsWith("/answers") || c.path.endsWith("/interrupt")),
  ).toHaveLength(0);
});

test("an interrupted unreflected record can explicitly resume the original session", async () => {
  archiveService(false, "interrupted");
  const originalFetch = globalThis.fetch;
  let resumeBody: Record<string, unknown> | null = null;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, options?: RequestInit) => {
      if (path === "/api/interviews/saved/result")
        return Response.json({
          interview_id: "saved",
          outcome: "interrupted",
          questions: [question],
          submitted_answers: [],
          pre_reflections: [],
          reflections: [],
          reflection_submitted: false,
          decisions: [],
        });
      if (path === "/api/interviews/saved/resume") {
        resumeBody = JSON.parse(typeof options?.body === "string" ? options.body : "{}");
        return Response.json({ ...ready, interview_id: "saved" }, { status: 202 });
      }
      return originalFetch(path, options);
    }),
  );
  fireEvent.click(await screen.findByRole("button", { name: "기록 열기" }));
  fireEvent.click(await screen.findByRole("button", { name: "이 면접 이어하기" }));
  await screen.findByText(question.text);
  expect(resumeBody).toEqual({ request_id: expect.any(String) });
});

test("opted-in preparation restores exact raw text and JD order after remount", async () => {
  setup();
  fireEvent.click(await screen.findByRole("checkbox", { name: "합성 회사 · FDE" }));
  fireEvent.change(screen.getByLabelText("지원 자료 텍스트"), {
    target: { value: "  원문\n줄바꿈\n" },
  });
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  cleanup();
  render(<InterviewApp />);
  expect(screen.getByRole("button", { name: "보관한 입력 복원" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "보관한 입력 복원" }));
  await screen.findByRole("checkbox", { name: "합성 회사 · FDE" });
  expect((screen.getByLabelText("지원 자료 텍스트") as HTMLTextAreaElement).value).toBe(
    "  원문\n줄바꿈\n",
  );
  expect(
    (screen.getByRole("checkbox", { name: "합성 회사 · FDE" }) as HTMLInputElement).checked,
  ).toBe(true);
});

test("private input stays out of browser storage until opt-in and leaving is protected", async () => {
  setup();
  fireEvent.change(await screen.findByLabelText("지원 자료 텍스트"), {
    target: { value: "민감한 원문" },
  });
  expect(localStorage.getItem("fde.interview.drafts.v1")).toBeNull();
  const event = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(event);
  expect(event.defaultPrevented).toBe(true);
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  expect(localStorage.getItem("fde.interview.drafts.v1")).toContain("민감한 원문");
  fireEvent.click(screen.getByRole("button", { name: "보관한 입력 삭제" }));
  expect(localStorage.getItem("fde.interview.drafts.v1")).toBeNull();
  expect((screen.getByLabelText("지원 자료 텍스트") as HTMLTextAreaElement).value).toBe(
    "민감한 원문",
  );
});

test("reload after uncertain answer delivery reuses the exact submission ID", async () => {
  const calls = setup();
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  const original = globalThis.fetch;
  let blocked = true;
  let firstBody: unknown;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, options?: RequestInit) => {
      if (blocked && (path === "/api/interviews/i1/answers" || path === "/api/interviews/i1")) {
        if (typeof options?.body === "string") firstBody = JSON.parse(options.body);
        throw new Error("connection lost");
      }
      return original(path, options);
    }),
  );
  fireEvent.change(screen.getByLabelText("면접 답변"), { target: { value: "  재전송할 원문\n" } });
  fireEvent.click(screen.getByRole("button", { name: "답변 전송" }));
  await screen.findByRole("alert");
  cleanup();
  blocked = false;
  render(<InterviewApp />);
  fireEvent.click(screen.getByRole("button", { name: "보관한 입력 복원" }));
  await screen.findByRole("heading", { name: question.text });
  expect((screen.getByLabelText("면접 답변") as HTMLTextAreaElement).value).toBe(
    "  재전송할 원문\n",
  );
  fireEvent.click(screen.getByRole("button", { name: "전송 결과 다시 확인" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  expect(calls.find((c) => c.path.endsWith("/answers"))?.body).toEqual(firstBody);
});

test("unsent reflection survives explicit reload restoration without a new model operation", async () => {
  const calls = setup();
  await prepare();
  await screen.findByRole("heading", { name: question.text });
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  fireEvent.change(screen.getByLabelText("면접 답변"), { target: { value: "답변 원문" } });
  fireEvent.click(screen.getByRole("button", { name: "답변 전송" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  fireEvent.change(screen.getByLabelText("새로 떠오른 질문이나 설명할 내용"), {
    target: { value: "  복기 초안\n" },
  });
  fireEvent.change(screen.getByLabelText("면접 전부터 알고 있었나요?"), {
    target: { value: "no" },
  });
  const operations = calls.filter((c) => c.body).length;
  cleanup();
  render(<InterviewApp />);
  fireEvent.click(screen.getByRole("button", { name: "보관한 입력 복원" }));
  await screen.findByRole("heading", { name: "사후 회고" });
  expect(
    (screen.getByLabelText("새로 떠오른 질문이나 설명할 내용") as HTMLTextAreaElement).value,
  ).toBe("  복기 초안\n");
  expect((screen.getByLabelText("면접 전부터 알고 있었나요?") as HTMLSelectElement).value).toBe(
    "no",
  );
  expect(calls.filter((c) => c.body).length).toBe(operations);
});

test("selected context capacity survives reload and reaches the interview request", async () => {
  const calls = setup();
  fireEvent.click(await screen.findByRole("checkbox", { name: "합성 회사 · FDE" }));
  fireEvent.change(screen.getByLabelText("지원 자료 텍스트"), { target: { value: "지원 자료" } });
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  fireEvent.click(screen.getByRole("button", { name: /면접 준비하기/ }));
  fireEvent.change(screen.getByLabelText("모델 이름"), { target: { value: "synthetic" } });
  fireEvent.change(screen.getByLabelText("참고 자료 수용량"), { target: { value: "65536" } });
  cleanup();
  render(<InterviewApp />);
  fireEvent.click(screen.getByRole("button", { name: "보관한 입력 복원" }));
  expect(((await screen.findByLabelText("참고 자료 수용량")) as HTMLSelectElement).value).toBe(
    "65536",
  );
  fireEvent.click(screen.getByRole("button", { name: "면접 시작" }));
  await screen.findByRole("heading", { name: question.text });
  expect(calls.find((c) => c.path === "/api/interviews" && c.body)?.body?.config).toMatchObject({
    options: { num_ctx: 65536 },
  });
});
