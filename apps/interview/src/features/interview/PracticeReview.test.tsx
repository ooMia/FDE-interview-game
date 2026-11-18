// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vite-plus/test";
import { ConversationTimeline, PracticeComparison } from "./PracticeReview";
import type { Result } from "./types";

function fixture(id: string): Result {
  const reflections = ["첫째", "둘째", "셋째", "넷째"].map((text) => ({
    text,
    submission_id: "s1",
    was_known: false,
    useful: true,
  }));
  return {
    interview_id: id,
    outcome: "deferred",
    pre_reflections: [`${id} 사전 기록`],
    reflection_submitted: true,
    reflections,
    questions: [
      {
        question_id: "q1",
        bundle_id: "b1",
        kind: "regular",
        text: "처음 물은 내용",
        intent: "근거 확인",
        bases: [],
      },
      {
        question_id: "q2",
        bundle_id: "b1",
        kind: "clarification",
        text: "뒤이어 물은 내용",
        intent: "추가 확인",
        bases: [],
      },
    ],
    submitted_answers: [
      {
        submission_id: "s1",
        question_id: "q1",
        text: "  사전 시험만 확인했습니다.\n",
        input_mode: "manual",
      },
    ],
    decisions: [
      {
        question_id: "q1",
        submission_id: "s1",
        action: "deepen",
        observed_quote: "사전 시험만",
        observation: "실험 범위를 밝혔다",
        unknowns: "실제 환경 미검증",
        reason: "범위 밖을 확인",
        bases: [],
      },
    ],
  };
}

afterEach(() => {
  cleanup();
  localStorage.clear();
});

test("Top 3 can include a fourth discovery; its order survives reopening only its own interview", () => {
  const first = fixture("i1");
  const original = structuredClone(first);
  const view = render(<PracticeComparison result={first} />);
  const ranked = () =>
    within(screen.getByRole("region", { name: "같은 Baseline의 Top 3 비교" })).getAllByRole(
      "list",
    )[1]!;
  expect(ranked().textContent).not.toContain("넷째");
  fireEvent.click(screen.getByText("나머지 회고 1개"));
  fireEvent.click(screen.getByRole("button", { name: "4순위 위로" }));
  expect(ranked().textContent).toContain("넷째");
  expect(ranked().textContent).not.toContain("셋째");
  expect(first).toEqual(original);
  view.unmount();
  const next = render(<PracticeComparison result={fixture("i2")} />);
  expect(ranked().textContent).not.toContain("넷째");
  next.unmount();
  render(<PracticeComparison result={first} />);
  expect(ranked().textContent).toContain("넷째");
});

test("timeline retains the exact answer and orders its decision before the following question only after self-reflection", () => {
  const result = fixture("i1");
  const view = render(<ConversationTimeline result={{ ...result, reflection_submitted: false }} />);
  expect(screen.queryByText("실험 범위를 밝혔다")).toBeNull();
  view.rerender(<ConversationTimeline result={result} />);
  const entries = screen.getAllByRole("listitem");
  expect(within(entries[0]!).getByText("사전 시험만 확인했습니다.").textContent).toBe(
    "  사전 시험만 확인했습니다.\n",
  );
  expect(within(entries[0]!).getByText("사전 시험만")).toBeTruthy();
  expect(within(entries[1]!).getByText("뒤이어 물은 내용")).toBeTruthy();
  expect(within(entries[1]!).queryByText("실험 범위를 밝혔다")).toBeNull();
});
