import { savedRuntime } from "../interview/runtimeDraft";

export const DRAFT_KEY = "fde.interview.drafts.v1";
export type DraftParts = Record<string, unknown>;

export function decodeDraft(raw: string): DraftParts {
  const value = JSON.parse(raw);
  const parts = value?.parts;
  if (value?.version !== 1 || !parts || typeof parts !== "object" || Array.isArray(parts)) {
    throw new Error("지원하는 입력 초안 파일이 아닙니다.");
  }
  if (parts.runtime !== undefined && !savedRuntime(parts.runtime)) {
    throw new Error("면접 설정 또는 전송 대기 중인 답변을 복원할 수 없습니다.");
  }
  if (parts.preparation !== undefined) {
    const prep = parts.preparation;
    if (
      !prep ||
      !Array.isArray(prep.selected) ||
      !prep.selected.every((v: unknown) => typeof v === "string") ||
      typeof prep.materials !== "string"
    ) {
      throw new Error("보관한 JD 선택과 지원 자료를 읽을 수 없습니다.");
    }
  }
  return parts;
}

export function downloadJSON(name: string, raw: string) {
  const url = URL.createObjectURL(new Blob([raw], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
