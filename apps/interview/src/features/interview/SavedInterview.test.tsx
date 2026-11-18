// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import InterviewApp from "./InterviewApp";
import fixture from "./fixtures/saved-synthetic.json";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  localStorage.clear();
});

test("opens stored synthetic questions, original answers and saved evaluation using reads only after remount", async () => {
  const calls: { path: string; method: string }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, options?: RequestInit) => {
      calls.push({ path, method: options?.method ?? "GET" });
      if (path === "/api/interviews") return Response.json([fixture.summary]);
      if (path === "/api/profiles") return Response.json([]);
      if (path.endsWith("/result")) return Response.json(fixture.result);
      if (path.endsWith(fixture.summary.interview_id)) return Response.json(fixture.snapshot);
      if (path.endsWith("/export")) return Response.json(fixture);
      throw new Error("Unexpected request " + path);
    }),
  );
  for (let load = 0; load < 2; load++) {
    const view = render(<InterviewApp />);
    fireEvent.click(await screen.findByRole("button", { name: "기록 열기" }));
    await screen.findByText(fixture.result.final_feedback.content.summary);
    expect(screen.getAllByText(fixture.result.questions[0].text).length).toBeGreaterThan(0);
    expect(screen.getAllByText(fixture.result.submitted_answers[0].text).length).toBeGreaterThan(0);
    const quote = fixture.result.final_feedback.content.reviews[0].evidence[0].quote;
    expect(fixture.result.submitted_answers.some((answer) => answer.text.includes(quote))).toBe(
      true,
    );
    expect(screen.getAllByText(quote).length).toBeGreaterThan(0);
    await waitFor(() => expect(calls.some((call) => call.path.endsWith("/result"))).toBe(true));
    view.unmount();
  }
  expect(calls.every((call) => call.method === "GET")).toBe(true);
});
