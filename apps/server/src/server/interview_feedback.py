"""Source-linked practice prompts assembled from confirmed reflection and evidence.

No new inference, grading, or claims about the applicant are introduced here.
"""

from .api.contracts import InterviewResult, PracticeFeedback


def practice_feedback(result: InterviewResult) -> list[PracticeFeedback]:
    if not result.reflection_submitted:
        return []
    answers = {a.submission_id: a for a in result.submitted_answers}
    decisions = {d.submission_id: d for d in result.decisions}
    items = []
    for reflection in result.reflections:
        answer = answers[reflection.submission_id]
        decision = decisions.get(answer.submission_id)
        quote = decision.observed_quote if decision else answer.text[:400]
        if not quote or quote not in answer.text:
            quote = answer.text[:400]
        action = (
            "이 답변을 다시 설명하며, 회고에 적은 내용을 뒷받침할 "
            "구체적 사례와 확인 방법을 덧붙여 보세요."
            if reflection.useful
            else (
                "이 회고가 다음 준비에 필요한지 "
                "원래 질문과 답변을 보며 다시 선택해 보세요."
            )
        )
        items.append(
            PracticeFeedback(
                question_id=answer.question_id,
                submission_id=answer.submission_id,
                observed_quote=quote,
                reflection=reflection.text,
                observation=decision.observation
                if decision
                else "모델의 관찰이 기록되지 않았습니다.",
                unknowns=decision.unknowns
                if decision
                else "이 답변에 대한 모델 응답은 완료되지 않았습니다.",
                next_action=action,
            )
        )
    return items
