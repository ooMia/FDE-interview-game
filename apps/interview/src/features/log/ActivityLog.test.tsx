// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import ActivityLog from "./ActivityLog";
import { interviewLog, legacyLog, requestLog } from "./logEntries";
import type { PracticeRecord } from "../archive/types";
import fixture from "../interview/fixtures/saved-synthetic.json";
import type { Result, Snapshot } from "../interview/types";
import WorkspaceLog from "./WorkspaceLog";
import { interviewApi } from "../interview/api";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  localStorage.clear();
});
test("search finds evidence and unresolved work, filters preserve original input", () => {
  const entries = [
    { id: "a", kind: "interview" as const, type: "answer", title: "답변", body: "  원문\n 보존  " },
    {
      id: "b",
      kind: "verification" as const,
      type: "issue",
      title: "연결 오류",
      status: "실패",
      evidence: "합성 인용",
      unresolved: "timeout",
      nextAction: "최소 요청",
    },
  ];
  const before = JSON.stringify(entries);
  render(<ActivityLog entries={entries} />);
  fireEvent.change(screen.getByRole("searchbox"), { target: { value: "timeout" } });
  expect(screen.getByText("연결 오류")).toBeTruthy();
  expect(screen.queryByText("답변")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "질문 · 답변" }));
  expect(screen.getByText("이 조건의 기록이 없습니다.")).toBeTruthy();
  fireEvent.change(screen.getByRole("searchbox"), { target: { value: "" } });
  expect(
    screen.getByText(
      (_, element) => element?.className === "verbatim" && element.textContent === entries[0].body,
    ).textContent,
  ).toBe(entries[0].body);
  expect(JSON.stringify(entries)).toBe(before);
});
test("old archive chronology retains context, unsubmitted drafts and every evidence field", () => {
  const record = {
    archives: [
      {
        backendId: "old",
        finishedAt: 2000,
        events: [{ id: "a", type: "answer", text: "원문", at: 1000 }],
        unsubmittedDraft: "미전송",
      },
    ],
    session: {
      backendId: "current",
      events: [{ id: "q", type: "question", text: "현재 질문", at: 3000 }],
    },
    manualEvents: [
      {
        id: "x",
        type: "issue",
        at: 2500,
        text: "실패",
        criterion: "성공 기준",
        rationale: "실패 사유",
        unresolved: "미해결",
        nextAction: "한 요청",
      },
    ],
  } as unknown as PracticeRecord;
  const rows = legacyLog(record).filter((e) => !e.historical);
  expect(rows.map((e) => e.title)).toEqual([
    "원문",
    "이전 면접의 미제출 초안",
    "실패",
    "현재 질문",
  ]);
  expect(rows[2]).toMatchObject({
    reason: "실패 사유",
    criterion: "성공 기준",
    unresolved: "미해결",
    nextAction: "한 요청",
  });
  expect(rows[0].context).toBe("old");
});
test("server observations stay gated by self reflection and keep exact owned quotes", () => {
  const result = fixture.result as unknown as Result;
  const snapshot = fixture.snapshot as unknown as Snapshot;
  expect(
    interviewLog(snapshot, { ...result, reflection_submitted: false }).some(
      (e) => e.type === "decision",
    ),
  ).toBe(false);
  const decision = interviewLog(snapshot, result).find((e) => e.type === "decision")!;
  expect(result.submitted_answers.some((a) => a.text.includes(decision.evidence!))).toBe(true);
});
test("failed and repeated provider calls remain distinct and missing metrics stay unmeasured", () => {
  const rows = requestLog({
    model_calls: [
      { request: { request_id: "first" }, outcome: "error", error_type: "TimeoutError" },
      {
        request: { request_id: "second" },
        outcome: "returned",
        execution: { provider: "ollama" },
        response: { metrics: { prompt_eval_count: 12, eval_count: 3 } },
      },
    ],
  });
  expect(rows.map((e) => e.context)).toEqual(["first", "second"]);
  expect(rows[0]).toMatchObject({
    status: "호출 실패",
    unresolved: "TimeoutError",
    body: "입력 미측정 / 출력 미측정 토큰",
  });
  expect(rows[1].status).toBe("공급자 응답 반환");
});
test("opening logs only reads exported calls, refresh never generates", async () => {
  const read = vi.spyOn(interviewApi, "export").mockResolvedValue({ model_calls: [] });
  const generate = vi.spyOn(interviewApi, "feedback");
  render(
    <WorkspaceLog
      snapshot={fixture.snapshot as unknown as Snapshot}
      result={fixture.result as unknown as Result}
    />,
  );
  await screen.findByRole("heading", { name: "저장된 호출·재시도 기록" });
  expect(read).toHaveBeenCalledWith(fixture.summary.interview_id);
  fireEvent.click(screen.getByText("로그 새로고침"));
  expect(generate).not.toHaveBeenCalled();
});

test("verification status, criteria and next smallest task persist in the existing record", async () => {
  const { createSession } = await import("../../practice/engine.js");
  const { sourceProfile } = await import("../../practice/data.js");
  const { PRACTICE_KEY, readPracticeRecord } = await import("../archive/practiceRecord");
  localStorage.setItem(
    PRACTICE_KEY,
    JSON.stringify({
      schema: 1,
      baseline: {
        id: "synthetic",
        jdId: sourceProfile.jdId,
        areas: ["", "", ""],
        locked: true,
        resumeHash: "b".repeat(64),
      },
      session: createSession(),
      archives: [],
      manualEvents: [],
      checks: {},
      gapOrder: [],
      draft: "",
      resumeText: "",
      resumeVerified: false,
    }),
  );
  const view = render(<WorkspaceLog snapshot={null} result={null} />);
  fireEvent.change(screen.getByLabelText("기록 종류"), { target: { value: "issue" } });
  fireEvent.change(screen.getByLabelText("확인한 근거 또는 다음 작업"), {
    target: { value: "  합성 연결 실패\n" },
  });
  fireEvent.change(screen.getByLabelText("평가·성공 기준"), { target: { value: "인용 일치" } });
  fireEvent.change(screen.getByLabelText("남은 미해결 사항"), {
    target: { value: "원격 timeout" },
  });
  fireEvent.change(screen.getByLabelText("다음 가장 작은 검증 작업"), {
    target: { value: "합성 1건" },
  });
  const quota = vi.spyOn(Storage.prototype, "setItem").mockImplementationOnce(() => {
    throw new Error("quota");
  });
  fireEvent.click(screen.getByText("검증 기록 추가"));
  expect((screen.getByLabelText("확인한 근거 또는 다음 작업") as HTMLTextAreaElement).value).toBe(
    "  합성 연결 실패\n",
  );
  expect(readPracticeRecord().record!.manualEvents).toHaveLength(0);
  quota.mockRestore();
  fireEvent.click(screen.getByText("검증 기록 추가"));
  expect(readPracticeRecord().record!.manualEvents[0]).toMatchObject({
    type: "issue",
    text: "  합성 연결 실패\n",
    criterion: "인용 일치",
    unresolved: "원격 timeout",
    nextAction: "합성 1건",
  });
  view.unmount();
  render(<WorkspaceLog snapshot={null} result={null} />);
  expect(screen.getByText("미해결 · 원격 timeout")).toBeTruthy();
});
