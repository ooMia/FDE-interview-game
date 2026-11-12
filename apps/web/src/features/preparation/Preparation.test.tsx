// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import InterviewPrototype from "../../InterviewPrototype";

const A = {
  profile_id: "synthetic-a",
  profile_version: "1.0.0",
  company: "합성 A",
  title: "직무 A",
  persona_role: "가상 리드 A",
};
const B = {
  ...A,
  profile_id: "synthetic-b",
  company: "합성 B",
  title: "직무 B",
  persona_role: "가상 리드 B",
};
const disclaimer =
  "페르소나·평가기준·가중치는 JD를 근거로 설계한 연습용 가정이며 실제 회사의 면접관이나 채점표를 재현하지 않습니다.";
function detail(item = A) {
  return {
    profile_id: item.profile_id,
    profile_version: item.profile_version,
    schema_version: "1.0.0",
    job: {
      company: item.company,
      title: item.title,
      seniority: [],
      location: [],
      application_status: null,
      discrepancies: [],
    },
    source: {
      origin: "web_listing",
      url: "https://example.com/synthetic",
      discovery_url: null,
      accessed_on: "2026-11-08",
      research_document: null,
      notes: [],
    },
    persona: {
      persona_id: "synthetic-persona",
      fictional: true,
      role: item.persona_role,
      objective: `목표 ${item.profile_id}`,
      tone: ["차분"],
      questioning_style: ["질문", "확인"],
      priority_competency_ids: ["synthetic"],
      reactions: { interest: "관심", doubt: "의심", concern: "우려" },
      clarification_style: "확인",
      evidence_refs: ["E01"],
    },
    disclaimer,
    evidence: [
      {
        id: "E01",
        kind: "required",
        source_section: "합성",
        statement: "합성 근거",
        research_anchor: null,
      },
    ],
    role_goals: [{ statement: "합성 목표", evidence_refs: ["E01"] }],
    competencies: [
      {
        id: "synthetic",
        name: "합성 역량",
        priority: "essential",
        weight: 100,
        rationale: "합성",
        evidence_refs: ["E01"],
        observable_signals: ["하나", "둘"],
        anchors: { "0": "0", "1": "1", "2": "2", "3": "3", "4": "4" },
      },
    ],
    sample_questions: [
      {
        id: "Q01",
        type: "regular",
        prompt: "합성 질문",
        observe: "합성 관찰",
        competency_ids: ["synthetic"],
        evidence_refs: ["E01"],
      },
    ],
    design_notes: ["합성 하나", "합성 둘"],
  };
}
function deferred() {
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
function setup(handler?: (path: string) => Promise<Response>) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", (path: string) => {
    calls.push(path);
    if (handler) return handler(path);
    return Promise.resolve(
      Response.json(
        path === "/api/profiles" ? [A, B] : detail(path.endsWith(B.profile_id) ? B : A),
      ),
    );
  });
  const view = render(<InterviewPrototype />);
  expect(calls).toEqual([]);
  fireEvent.click(screen.getByRole("button", { name: /01.*준비/ }));
  return { ...view, calls };
}
const select = (name: string) => fireEvent.click(screen.getByRole("checkbox", { name }));
const queue = () =>
  within(screen.getByRole("list", { name: "선택한 JD 순서" }))
    .queryAllByRole("listitem")
    .map((item) => item.textContent);
const preview = () => screen.getByRole("button", { name: /면접 미리보기/ }) as HTMLButtonElement;
const materials = () => screen.getByLabelText("지원 자료 텍스트") as HTMLTextAreaElement;
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("test_selects_in_click_order_and_preserves_materials_across_navigation", async () => {
  const { calls } = setup();
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  expect(queue()).toEqual([]);
  select("합성 B · 직무 B");
  select("합성 A · 직무 A");
  expect(queue()).toEqual(["합성 B · 직무 B", "합성 A · 직무 A"]);
  select("합성 B · 직무 B");
  select("합성 B · 직무 B");
  expect(queue()).toEqual(["합성 A · 직무 A", "합성 B · 직무 B"]);
  await screen.findByText(`목표 ${B.profile_id}`);
  fireEvent.change(materials(), { target: { value: "합성 지원 자료" } });
  fireEvent.click(screen.getByRole("button", { name: /03.*결과/ }));
  fireEvent.click(screen.getByRole("button", { name: /01.*준비/ }));
  expect(materials().value).toBe("합성 지원 자료");
  expect(queue()).toEqual(["합성 A · 직무 A", "합성 B · 직무 B"]);
  expect(screen.getByText(`목표 ${B.profile_id}`)).toBeTruthy();
  expect(calls.filter((path) => path === "/api/profiles")).toHaveLength(1);
});

test("test_list_loading_empty_failure_and_manual_retry", async () => {
  const pending = deferred();
  let lists = 0;
  const { calls } = setup(() => {
    lists++;
    if (lists === 1) return pending.promise;
    if (lists === 2) return Promise.resolve(Response.json({}, { status: 503 }));
    if (lists === 3) return Promise.reject(new Error("offline"));
    return Promise.resolve(Response.json([A]));
  });
  expect(screen.getByRole("status").textContent).toContain("목록을 불러오는 중");
  expect(preview().disabled).toBe(true);
  fireEvent.change(materials(), { target: { value: "합성 지원 자료" } });
  await act(async () => pending.resolve(Response.json([])));
  expect(screen.getByText("선택 가능한 JD가 없습니다.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "목록 새로고침" }));
  expect((await screen.findByRole("alert")).textContent).toContain("503");
  expect(calls).toHaveLength(2);
  fireEvent.click(screen.getByRole("button", { name: "목록 다시 시도" }));
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("연결"));
  expect(calls).toHaveLength(3);
  expect(materials().value).toBe("합성 지원 자료");
  expect(preview().disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "목록 다시 시도" }));
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  expect(queue()).toEqual([]);
  expect(preview().disabled).toBe(true);
});

test("test_refreshed_list_prunes_only_missing_ids", async () => {
  let lists = 0;
  const old = deferred();
  const refresh = deferred();
  setup((path) => {
    if (path === "/api/profiles") {
      lists++;
      return lists === 1 ? Promise.resolve(Response.json([A, B])) : refresh.promise;
    }
    if (path.endsWith(B.profile_id)) return old.promise;
    return Promise.resolve(Response.json(detail()));
  });
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  select("합성 B · 직무 B");
  select("합성 A · 직무 A");
  await screen.findByText(`목표 ${A.profile_id}`);
  fireEvent.click(screen.getByRole("button", { name: "합성 B · 직무 B 상세" }));
  fireEvent.change(materials(), { target: { value: "합성 지원 자료" } });
  fireEvent.click(screen.getByRole("button", { name: "목록 새로고침" }));
  expect(preview().disabled).toBe(true);
  expect(
    (screen.getByRole("checkbox", { name: "합성 A · 직무 A" }) as HTMLInputElement).disabled,
  ).toBe(true);
  await act(async () => refresh.resolve(Response.json([A])));
  expect(queue()).toEqual(["합성 A · 직무 A"]);
  await act(async () => old.resolve(Response.json(detail(B))));
  expect(screen.queryByText(`목표 ${B.profile_id}`)).toBeNull();
  expect(screen.queryByRole("region", { name: "JD 상세" })).toBeNull();
  expect(materials().value).toBe("합성 지원 자료");
});

test("test_stale_detail_and_detail_failure_do_not_change_queue", async () => {
  const old = deferred();
  let b = 0;
  setup((path) => {
    if (path === "/api/profiles") return Promise.resolve(Response.json([A, B]));
    if (path.endsWith(A.profile_id)) return old.promise;
    b++;
    if (b === 1) return Promise.resolve(Response.json(detail(B)));
    return Promise.resolve(Response.json({}, { status: b === 2 ? 404 : 503 }));
  });
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  select("합성 A · 직무 A");
  select("합성 B · 직무 B");
  await screen.findByText(`목표 ${B.profile_id}`);
  await act(async () => old.resolve(Response.json(detail())));
  expect(screen.queryByText(`목표 ${A.profile_id}`)).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "합성 B · 직무 B 상세" }));
  expect((await screen.findByRole("alert")).textContent).toContain("404");
  fireEvent.click(screen.getByRole("button", { name: "상세 다시 시도" }));
  await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("503"));
  expect(queue()).toEqual(["합성 A · 직무 A", "합성 B · 직무 B"]);
  expect(b).toBe(3);
});

test("test_null_facts_and_fictional_disclaimer_are_visible", async () => {
  const nullable = { ...A, company: null, title: null };
  setup((path) =>
    Promise.resolve(
      Response.json(
        path === "/api/profiles"
          ? [nullable]
          : {
              ...detail(),
              job: { ...detail().job, company: null, title: null },
              source: { ...detail().source, origin: "pasted_text", url: null },
            },
      ),
    ),
  );
  await screen.findByRole("checkbox", { name: "회사 미기재 · 직무명 미기재" });
  fireEvent.click(screen.getByRole("button", { name: "회사 미기재 · 직무명 미기재 상세" }));
  const region = await screen.findByRole("region", { name: "JD 상세" });
  for (const text of [
    "회사 미기재",
    "직무명 미기재",
    "출처 URL 미기재",
    "2026-11-08",
    "가상 리드 A",
    disclaimer,
  ])
    expect(region.textContent).toContain(text);
  expect(queue()).toEqual([]);
  expect((screen.getByLabelText("새 JD 원문") as HTMLTextAreaElement).disabled).toBe(true);
});

test("test_preview_uses_first_selection_without_starting_an_interview", async () => {
  let lists = 0;
  const { calls } = setup((path) => {
    if (path === "/api/profiles") {
      lists++;
      return Promise.resolve(
        lists === 2 ? Response.json({}, { status: 503 }) : Response.json([A, B]),
      );
    }
    return Promise.resolve(Response.json(detail(path.endsWith(B.profile_id) ? B : A)));
  });
  expect(preview().disabled).toBe(true);
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  select("합성 B · 직무 B");
  select("합성 A · 직무 A");
  await screen.findByText(`목표 ${A.profile_id}`);
  expect((screen.getByRole("link", { name: "JD 출처" }) as HTMLAnchorElement).href).toBe(
    "https://example.com/synthetic",
  );
  fireEvent.click(screen.getByRole("button", { name: "목록 새로고침" }));
  await screen.findByRole("alert");
  expect(preview().disabled).toBe(true);
  expect(queue()).toEqual(["합성 B · 직무 B", "합성 A · 직무 A"]);
  expect(
    (screen.getByRole("checkbox", { name: "합성 A · 직무 A" }) as HTMLInputElement).disabled,
  ).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "목록 다시 시도" }));
  await waitFor(() => expect(preview().disabled).toBe(false));
  expect(screen.getByText("JD만 반영한 PoC · 질문·페르소나·시계는 합성 예시")).toBeTruthy();
  fireEvent.click(preview());
  expect(
    within(screen.getByRole("region", { name: "면접관" })).getByText("합성 B · 직무 B"),
  ).toBeTruthy();
  expect(screen.getByText("합성 페르소나")).toBeTruthy();
  expect(screen.getByText("정적 표시 예시 · 실제 시계 미연결")).toBeTruthy();
  expect(
    calls.some((path) => path.startsWith("/api/interviews") || path === "/api/experiments/chat"),
  ).toBe(false);
});

test("test_remount_resets_local_inputs", async () => {
  const { unmount } = setup();
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  select("합성 A · 직무 A");
  await screen.findByText(`목표 ${A.profile_id}`);
  fireEvent.change(materials(), { target: { value: "합성 지원 자료" } });
  unmount();
  setup();
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  expect(queue()).toEqual([]);
  expect(materials().value).toBe("");
});

test("test_refresh_reloads_detail_for_changed_profile_version", async () => {
  let lists = 0;
  let details = 0;
  const next = deferred();
  const updated = { ...A, profile_version: "1.1.0" };
  setup((path) => {
    if (path === "/api/profiles") {
      lists++;
      return Promise.resolve(Response.json(lists === 1 ? [A] : [updated]));
    }
    details++;
    return details === 1 ? Promise.resolve(Response.json(detail())) : next.promise;
  });
  await screen.findByRole("checkbox", { name: "합성 A · 직무 A" });
  select("합성 A · 직무 A");
  await screen.findByText(`목표 ${A.profile_id}`);
  fireEvent.click(screen.getByRole("button", { name: "목록 새로고침" }));
  await waitFor(() => expect(details).toBe(2));
  expect(screen.queryByText(`목표 ${A.profile_id}`)).toBeNull();
  await act(async () =>
    next.resolve(
      Response.json({
        ...detail(updated),
        persona: { ...detail().persona, objective: "새 버전 목표" },
      }),
    ),
  );
  expect(screen.getByText("새 버전 목표")).toBeTruthy();
  expect(queue()).toEqual(["합성 A · 직무 A"]);
});

test("resume file attachment preserves the complete original text", async () => {
  setup();
  const original = "  합성 지원자\n\nAPI 통합 경험\n공백도 보존합니다.  ";
  const file = Object.assign(new File([original], "resume.txt", { type: "text/plain" }), {
    text: async () => original,
  });
  fireEvent.change(screen.getByLabelText("이력서 원문 파일 첨부"), { target: { files: [file] } });
  await waitFor(() => expect(materials().value).toBe(original));
});
