// @vitest-environment jsdom
import { useState } from "react";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import { interviewApi } from "./api";
import SupervisorFeedback from "./SupervisorFeedback";
import type { FinalFeedback, Result } from "./types";

const evidence = { submission_id: "a", question_id: "q", quote: "  비교 비용을 확인했습니다.  " };
const point = { message: "같은 조건의 측정 결과를 준비하세요.", evidence: [evidence] };
const content: NonNullable<FinalFeedback["content"]> = {
  summary: "선택 근거를 설명했으며 검증 조건을 더 구체화할 수 있습니다.",
  reviews: [
    {
      submission_id: "a",
      question_id: "q",
      opinion: "대안 비교는 드러나며 수치의 맥락은 미확인입니다.",
      evidence: [evidence],
      criteria: [
        { criterion: "specificity", rating: "partial", rationale: "조건을 덧붙일 수 있습니다." },
        { criterion: "reasoning", rating: "supported", rationale: "비교 기준을 설명했습니다." },
        {
          criterion: "verification",
          rating: "not_observed",
          rationale: "측정 방법은 이 답변에 없습니다.",
        },
      ],
    },
  ],
  strengths: [point],
  improvements: [point],
  next_steps: [point],
  limitations: ["실제 업무 수행 능력은 미확인입니다."],
};
const result: Result = {
  interview_id: "i",
  outcome: "deferred",
  questions: [
    {
      question_id: "q",
      bundle_id: "b",
      kind: "regular",
      text: "선택 이유는?",
      intent: "판단 근거",
      bases: [],
    },
  ],
  submitted_answers: [
    { submission_id: "a", question_id: "q", text: evidence.quote, input_mode: "manual" },
  ],
  pre_reflections: [],
  reflections: [],
  reflection_submitted: true,
  decisions: [],
};
function withFeedback(status: FinalFeedback["status"]): Result {
  return {
    ...result,
    final_feedback: {
      status,
      request_id: "f",
      content: status === "ready" ? content : null,
      error:
        status === "error"
          ? { code: "connection", message: "연결을 확인한 뒤 다시 요청하세요.", retryable: true }
          : null,
    },
  };
}
function Harness({ initial = result }: { initial?: Result }) {
  const [value, setValue] = useState(initial);
  return <SupervisorFeedback key={value.interview_id} result={value} onChange={setValue} />;
}
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.useRealTimers();
});

test("saved synthesis renders supervisor opinions, criteria, linked evidence and next steps without generating again", () => {
  const generate = vi.spyOn(interviewApi, "feedback");
  render(<Harness initial={withFeedback("ready")} />);
  expect(screen.getByText(content.summary)).toBeTruthy();
  expect(screen.getByText(content.reviews[0].opinion)).toBeTruthy();
  expect(screen.getByText("판단 근거와 대안 · 답변에서 확인됨")).toBeTruthy();
  expect(screen.getByText("결과 검증 방법 · 이 대화에서 미확인")).toBeTruthy();
  expect(
    screen.getAllByRole("link", { name: "원래 질문과 답변 보기" })[0].getAttribute("href"),
  ).toBe("#answer-a");
  expect(generate).not.toHaveBeenCalled();
});

test("offline generation can retry and polling outages do not discard the completed interview", async () => {
  vi.useFakeTimers();
  const generate = vi
    .spyOn(interviewApi, "feedback")
    .mockResolvedValueOnce(withFeedback("error"))
    .mockResolvedValueOnce(withFeedback("generating"));
  vi.spyOn(interviewApi, "result")
    .mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValue(withFeedback("ready"));
  render(<Harness />);
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "최종 피드백 받기" }));
  });
  expect(screen.getByRole("alert").textContent).toContain("연결을 확인");
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "최종 피드백 다시 받기" }));
  });
  expect(screen.getByText(/서버 연결을 다시 확인/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "최종 피드백 다시 받기" })).toBeNull();
  await act(async () => {
    await vi.advanceTimersByTimeAsync(1000);
  });
  expect(screen.getByText(content.summary)).toBeTruthy();
  expect(generate).toHaveBeenCalledTimes(2);
});

test("uncertain POST delivery reconciles by reading status, without repeating generation", async () => {
  const generate = vi.spyOn(interviewApi, "feedback").mockRejectedValue(new Error("uncertain"));
  vi.spyOn(interviewApi, "result").mockResolvedValue(withFeedback("ready"));
  render(<Harness />);
  fireEvent.click(screen.getByRole("button", { name: "최종 피드백 받기" }));
  await screen.findByText(content.summary);
  expect(generate).toHaveBeenCalledTimes(1);
});

test("a late POST cannot replace another interview after navigating away", async () => {
  let resolve!: (value: Result) => void;
  vi.spyOn(interviewApi, "feedback").mockImplementation(
    () =>
      new Promise((r) => {
        resolve = r;
      }),
  );
  const change = vi.fn();
  const { unmount } = render(<SupervisorFeedback result={result} onChange={change} />);
  fireEvent.click(screen.getByRole("button", { name: "최종 피드백 받기" }));
  unmount();
  await act(async () => {
    resolve(withFeedback("ready"));
  });
  await waitFor(() => expect(change).not.toHaveBeenCalled());
});

test("interrupted interviews retain their observations without offering a final assessment", () => {
  render(<Harness initial={{ ...result, outcome: "interrupted" }} />);
  expect(screen.queryByRole("button", { name: "최종 피드백 받기" })).toBeNull();
  expect(screen.getByText(/중단된 면접에는 최종 평가/)).toBeTruthy();
});
