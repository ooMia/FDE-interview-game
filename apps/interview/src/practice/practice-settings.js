/** Practice emphasis derived from the owning FDE profile, never company predictions. */
export const practiceFocuses = [
  {
    id: "balanced",
    label: "기본 FDE 리드",
    description: "문제 이해부터 구현·협업·검증까지 균형 있게",
    instruction: "프로필의 기본 관찰 우선순위와 질문 방식을 적용하세요.",
  },
  {
    id: "verification",
    label: "구현과 검증",
    description: "구현 선택, 비교 조건, 검증·실패 복구를 더 확인",
    instruction:
      "같은 답변에서 직접 구현한 범위, 대안 선택 이유, 실제 검증 방법과 실패 복구를 우선 확인하세요. 이미 답한 수치나 방법을 다시 요구하지 말고 남은 미확인 한 가지에 집중하세요.",
  },
  {
    id: "ownership",
    label: "주도성과 협업",
    description: "본인 판단, 역할 경계, 고객·동료와의 합의를 더 확인",
    instruction:
      "같은 답변에서 본인이 내린 판단과 책임 범위, 고객·동료와 합의한 기준, 의견 차이를 해결한 과정을 우선 확인하세요. 구현 세부를 반복하기보다 아직 설명하지 않은 역할과 의사결정을 물으세요.",
  },
];
export function practiceFocus(id) {
  return practiceFocuses.find((f) => f.id === id) || practiceFocuses[0];
}
export function interviewInstructions(id) {
  return (
    "질문, 질문 의도, 관찰, 미확인 사항과 판단 이유를 모두 한국어로 작성하세요. 이미 답한 내용을 반복하지 말고, 현재 답변의 의미나 검증 근거를 더 확인할 가치가 있을 때만 확인 또는 심화 질문을 선택하세요.\n연습용 질문 성향: " +
    practiceFocus(id).instruction +
    " 실제 기업 면접관의 특성이라고 주장하지 마세요. 질문에 E01, jd: 등의 내부 근거 식별자를 쓰지 말고 그 의미를 자연스러운 말로 물으세요. 답변에 없는 내용을 능력 부족이나 설명 불능으로 단정하지 말고 아직 확인되지 않은 범위로 표현하세요. 모든 후속 질문은 현재 답변의 정확한 인용과 판단을 근거로 하세요."
  );
}

export function focusFromPrompt(prompt) {
  return practiceFocuses.find((f) => interviewInstructions(f.id) === prompt)?.id ?? null;
}
