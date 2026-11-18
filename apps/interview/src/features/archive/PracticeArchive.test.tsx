// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import { createSession } from "../../practice/engine.js";
import { sourceProfile } from "../../practice/data.js";
import { savedRuntime } from "../interview/runtimeDraft";
import DraftBoundary from "../interview/DraftBoundary";
import { useDrafts } from "../interview/draftContext";
import PracticeArchive from "./PracticeArchive";
import {
  PRACTICE_KEY,
  importedPracticeRecord,
  practiceDraft,
  readPracticeRecord,
  writePracticeRecord,
} from "./practiceRecord";
import type { PracticeRecord } from "./types";
import { DRAFT_KEY } from "./draftTransfer";

const fixture = (): PracticeRecord => ({
  schema: 1,
  baseline: {
    id: "syn-baseline",
    jdId: sourceProfile.jdId,
    areas: ["합성 사전 인식", "", ""],
    locked: true,
    resumeHash: "b".repeat(64),
  },
  session: createSession(),
  archives: [],
  manualEvents: [],
  checks: {},
  gapOrder: [],
  draft: "",
  resumeText: "합성 지원 원문",
  resumeVerified: true,
});
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("manual legacy session continues with an exact answer, custom followup, owned reflection and reload", () => {
  const model = vi.fn();
  vi.stubGlobal("fetch", model);
  const record = fixture();
  localStorage.setItem(PRACTICE_KEY, JSON.stringify(record));
  render(<PracticeArchive />);
  const answer = "  합성 실패 조건을 검증했습니다.\n";
  fireEvent.change(screen.getByLabelText("미제출 답변"), { target: { value: answer } });
  fireEvent.click(screen.getByText("수동 답변 기록"));
  fireEvent.change(screen.getByLabelText("ChatGPT 후속 질문"), {
    target: { value: "다음에 어떤 조건을 고정하시겠습니까?" },
  });
  fireEvent.change(screen.getByLabelText("직전 답변을 인용한 판단 근거"), {
    target: { value: "실패 조건을 검증했습니다." },
  });
  fireEvent.click(screen.getByText("받은 후속 질문으로 이어가기"));
  fireEvent.change(screen.getByLabelText("새롭게 발견한 준비 과제"), {
    target: { value: "합성 측정 범위 정하기" },
  });
  fireEvent.click(screen.getByText("발견 기록"));
  const saved = readPracticeRecord().record!;
  expect(saved.session?.answers.map((a) => a.text)).toEqual([answer]);
  expect(saved.session?.events.at(-2)).toMatchObject({
    evidence: answer,
    rationale: "실패 조건을 검증했습니다.",
  });
  expect(saved.session?.gaps[0]).toMatchObject({
    title: "합성 측정 범위 정하기",
    evidence: answer,
  });
  cleanup();
  render(<PracticeArchive />);
  expect(screen.getByText("합성 측정 범위 정하기")).toBeTruthy();
  expect(model).not.toHaveBeenCalled();
});

test("an unreadable or concurrently changed practice record stays intact", () => {
  localStorage.setItem(PRACTICE_KEY, "{bad}");
  render(<PracticeArchive />);
  expect(screen.getByText("손상 기록 원본 내보내기")).toBeTruthy();
  expect(localStorage.getItem(PRACTICE_KEY)).toBe("{bad}");
  expect(() => writePracticeRecord(fixture(), null)).toThrow("다른 탭");
  expect(() => importedPracticeRecord("{}")).toThrow();
  expect(localStorage.getItem(PRACTICE_KEY)).toBe("{bad}");
});

test("transferred practice answer retains original submission and interview IDs without model calls", () => {
  const record = fixture();
  record.session!.mode = "server";
  record.session!.backendId = "s1";
  record.session!.frozenBaseline = record.baseline;
  const pending = {
    question_id: "q1",
    submission_id: "same-id",
    text: "  재시도 원문\n",
    input_mode: "manual" as const,
  };
  record.backend = { pendingAnswer: pending };
  const imported = importedPracticeRecord(JSON.stringify(record));
  expect(imported.resumeText).toBe("");
  const draft = savedRuntime(practiceDraft(imported, imported.session, "").runtime);
  expect(draft).toMatchObject({
    sessionId: "s1",
    pendingAnswer: pending,
    pre: "합성 사전 인식\n\n",
  });
});

function Seed() {
  const { seed } = useDrafts();
  return <pre aria-label="복원된 초안">{JSON.stringify(seed)}</pre>;
}
test("web draft transfer asks before restoring and retains destination bytes until opt-in", async () => {
  const original = JSON.stringify({
    version: 1,
    parts: { preparation: { selected: ["old"], materials: "목적지 원문" } },
  });
  localStorage.setItem(DRAFT_KEY, original);
  render(
    <DraftBoundary>
      <Seed />
    </DraftBoundary>,
  );
  const moved = { preparation: { selected: ["b", "a"], materials: "  합성 이전 주소 초안\n" } };
  const file = new File([JSON.stringify({ version: 1, parts: moved })], "moved.json");
  Object.defineProperty(file, "text", {
    value: async () => JSON.stringify({ version: 1, parts: moved }),
  });
  fireEvent.change(screen.getByLabelText("초안 파일 열기"), { target: { files: [file] } });
  await screen.findByText("선택한 입력으로 이어가기");
  expect(localStorage.getItem(DRAFT_KEY)).toBe(original);
  fireEvent.click(screen.getByText("선택한 입력으로 이어가기"));
  expect(screen.getByLabelText("복원된 초안").textContent).toBe(JSON.stringify(moved));
  expect(
    (screen.getByRole("checkbox", { name: "입력 자동 보관" }) as HTMLInputElement).checked,
  ).toBe(false);
  expect(localStorage.getItem(DRAFT_KEY)).toBe(original);
  fireEvent.click(screen.getByRole("checkbox", { name: "입력 자동 보관" }));
  await waitFor(() => expect(JSON.parse(localStorage.getItem(DRAFT_KEY)!).parts).toEqual(moved));
});

test("checklist and Top 3 order are preserved with the selected baseline after reload", () => {
  const first = fixture();
  const gap = (id: string) => ({
    id,
    title: "과제 " + id,
    evidence: "합성 근거",
    criterion: "판단 근거",
    area: "운영",
    verification: "본인 확인",
  });
  first.session!.gaps = ["g1", "g2", "g3", "g4"].map(gap);
  first.gapOrder = ["g3", "g2", "g1", "g4"];
  localStorage.setItem(PRACTICE_KEY, JSON.stringify(first));
  render(<PracticeArchive />);
  const summary = screen.getByText("검증 체크리스트와 근거 기록");
  fireEvent.click(summary);
  const lastStep = screen.getByRole("checkbox", { name: /사전 인식과 비교/ });
  fireEvent.click(lastStep);
  fireEvent.change(screen.getByLabelText("확인한 근거 또는 다음 작업"), {
    target: { value: "합성 다음 검증" },
  });
  fireEvent.click(screen.getByText("검증 기록 추가"));
  fireEvent.click(screen.getAllByText("아래로")[0]);
  cleanup();
  render(<PracticeArchive />);
  expect(readPracticeRecord().record!.gapOrder).toEqual(["g2", "g3", "g1", "g4"]);
  expect(readPracticeRecord().record!.checks.comparison).toBe(true);
  expect(readPracticeRecord().record!.manualEvents.at(-1)?.text).toBe("합성 다음 검증");
  expect(screen.queryByRole("listitem", { name: "과제 g4" })).toBeNull();
});

test("corrupt web draft cannot be silently replaced by defaults", () => {
  localStorage.setItem(DRAFT_KEY, "{interrupted");
  render(
    <DraftBoundary>
      <Seed />
    </DraftBoundary>,
  );
  expect(screen.getByRole("alert").textContent).toContain("원본");
  expect(screen.queryByText("보관한 입력 복원")).toBeNull();
  expect(localStorage.getItem(DRAFT_KEY)).toBe("{interrupted");
});
