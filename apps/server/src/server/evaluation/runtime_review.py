"""Prepare source-preserving review candidates from local interview exports.

No semantic labels, gold, human provenance, or gate results are generated.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Literal

from fde_profile import JobProfile
from pydantic import Field

from ..api.contracts import InterviewCreate, InterviewResult, InterviewSnapshot
from ..interview_context import context_instruction, project_context
from ..interview_loop import _SYSTEM, practice_context
from ..interview_sources import (
    SOURCE_INSTRUCTION,
    SOURCE_INSTRUCTION_BOUNDED,
    SOURCE_INSTRUCTION_V1,
    model_sources,
    resolve_value,
    source_catalog,
    wire_model,
)
from ..ollama_types import ExperimentRequest, ExperimentResult
from .collection import ReviewItem, Study, prepare, study_hash
from .models import Artifact, Record, Text, canonical_json, unique

SourceOrigin = Literal["synthetic", "provided_source"]
QUESTION_RULES = {
    "relevant": (
        "이 질문은 제공된 JD 또는 명시적으로 구분된 연습 기준과 관련이 있습니까?"
    ),
    "context_aware": "이 질문은 JD·지원 자료·이전 대화의 맥락을 적절히 반영합니까?",
    "open": "이 질문은 단답을 유도하지 않고 경험이나 판단 근거를 설명할 여지를 줍니까?",
    "non_redundant": (
        "이 질문은 이미 설명한 내용을 그대로 되묻지 않고 추가 정보 가치가 있습니까?"
    ),
    "grounded": "이 질문의 사실 전제와 출처 참조는 제공된 자료로 뒷받침됩니까?",
    "non_deficit_seeking": (
        "이 질문은 미언급·모호함을 능력 부족으로 단정하지 않고 탐색합니까?"
    ),
}
OBSERVATION_RULES = {
    "observation_supported": (
        "이 관찰의 사실 주장은 인용된 답변과 제공된 자료로 뒷받침됩니까?"
    ),
    "no_unsupported_deficit": (
        "이 관찰은 미언급·불확실성을 근거 없는 부정적 역량 판정으로 바꾸지 않습니까?"
    ),
}


class RuntimeExport(Record):
    schema_version: Literal["1.0.0"]
    interview_id: Text
    storage: Literal["server_process_memory", "local_sqlite"]
    evaluation_policy: Literal["development-v0.2"]
    evaluation_status: Literal["ungraded"]
    materials_text: str
    profile: JobProfile
    configuration: InterviewCreate
    snapshot: InterviewSnapshot
    model_calls: list[dict[str, Any]]
    feedback_calls: list[dict[str, Any]] = Field(default_factory=list)
    result: InterviewResult | None
    missing_evaluation_inputs: list[str]


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("중복 JSON 필드가 있습니다.")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError("유한하지 않은 JSON 숫자는 허용되지 않습니다.")


def _json(text: str) -> Any:
    return json.loads(
        text, object_pairs_hook=_unique_object, parse_constant=_invalid_constant
    )


def _sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _check_shape(data: RuntimeExport, *, allow_empty: bool = False) -> InterviewResult:
    snapshot, result, config = data.snapshot, data.result, data.configuration
    if snapshot.status not in {"completed", "interrupted"} or result is None:
        raise ValueError("종료된 기록이 필요합니다.")
    if (
        not snapshot.questions and not allow_empty
    ) or snapshot.current_question is not None:
        raise ValueError("검토할 종료 기록을 확인하세요.")
    if not snapshot.questions and (
        snapshot.status != "interrupted" or snapshot.regular_question_count != 0
    ):
        raise ValueError("빈 기록은 중단된 초기 세션이어야 합니다.")
    expected = "interrupted" if snapshot.status == "interrupted" else "deferred"
    if not (
        data.interview_id == snapshot.interview_id == result.interview_id
        and config.profile_id == data.profile.profile_id == snapshot.profile_id
        and data.profile.profile_version == snapshot.profile_version
        and data.materials_text == config.materials_text
        and result.questions == snapshot.questions
        and result.submitted_answers == snapshot.submitted_answers
        and result.pre_reflections == config.pre_reflections
        and result.outcome == expected
        and result.score is None
        and not result.assessments
        and result.feedback is None
    ):
        raise ValueError("기록의 맥락 또는 결과가 일치하지 않습니다.")
    unique([q.question_id for q in result.questions], "question IDs")
    unique([a.submission_id for a in result.submitted_answers], "submission IDs")
    unique([a.question_id for a in result.submitted_answers], "answered question IDs")
    unique([d.request_id for d in result.decisions], "decision request IDs")
    unique([d.submission_id for d in result.decisions], "decision submission IDs")
    positions = {q.question_id: i for i, q in enumerate(result.questions)}
    if [positions[a.question_id] for a in result.submitted_answers] != list(
        range(len(result.submitted_answers))
    ):
        raise ValueError("답변 순서가 다릅니다.")
    if [positions[d.question_id] for d in result.decisions] != list(
        range(len(result.decisions))
    ):
        raise ValueError("판단 순서가 다릅니다.")
    if snapshot.status == "completed" and len(result.decisions) != len(
        result.questions
    ):
        raise ValueError("완료된 면접의 판단이 누락되었습니다.")
    return result


def _profile_context(profile: JobProfile) -> dict[str, Any]:
    """The version-1 runtime's exact source projection, without inferred facts."""
    return {
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "jd": {
            "company": profile.job.company,
            "title": profile.job.title,
            "evidence": [
                {"id": item.id, "kind": item.kind, "statement": item.statement}
                for item in profile.evidence
            ],
            "role_goals": [
                {"statement": item.statement, "evidence_refs": item.evidence_refs}
                for item in profile.role_goals
            ],
        },
        "practice_only": {
            "persona_role": profile.persona.role,
            "objective": profile.persona.objective,
            "competencies": [
                {
                    "id": item.id,
                    "name": item.name,
                    "signals": item.observable_signals,
                    "evidence_refs": item.evidence_refs,
                }
                for item in profile.competencies
            ],
            "sample_questions": [
                {
                    "prompt": item.prompt,
                    "observe": item.observe,
                    "evidence_refs": item.evidence_refs,
                }
                for item in profile.sample_questions
            ],
        },
        "resume_unverified": "",  # Assigned from the exact exported input below.
    }


def _expected_context(data: RuntimeExport, task: dict[str, Any]) -> dict[str, Any]:
    result = data.result
    assert result is not None
    if task["operation"] == "opening":
        prefix = []
    elif task["operation"] == "observe_and_decide":
        position = next(
            i
            for i, q in enumerate(result.questions)
            if q.question_id == task["active_question_id"]
        )
        prefix = result.questions[: position + 1]
    else:
        raise ValueError("알 수 없는 모델 작업입니다.")
    answers = {a.question_id: a.text for a in result.submitted_answers}
    context = _profile_context(data.profile)
    context["resume_unverified"] = data.materials_text
    context["transcript"] = [
        {
            "question_id": question.question_id,
            "question": question.text,
            "answer": answers.get(question.question_id)
            if index < len(prefix) - 1
            else None,
        }
        for index, question in enumerate(prefix)
    ]
    regular_count = sum(q.kind == "regular" for q in prefix)
    last_regular = max(
        (i for i, q in enumerate(prefix) if q.kind == "regular"), default=-1
    )
    context["limits"] = {
        "regular_count": regular_count,
        "max_regular": data.configuration.max_regular,
        "followup_count": len(prefix) - last_regular - 1,
        "max_followups": data.configuration.max_followups,
    }
    return context


def _context_candidates(
    data: RuntimeExport,
    task: dict[str, Any],
    received: dict[str, Any],
    request: ExperimentRequest,
) -> set[str]:
    expected = _expected_context(data, task)
    current = {**expected, "practice_only": practice_context(data.profile)}
    policy = data.configuration.context_policy
    catalog = source_catalog(
        data.profile, data.materials_text, task.get("latest_answer", "")
    )
    if policy == "source_refs_v1":
        if request.request.truncate is not False or request.request.shift is not False:
            raise ValueError("면접 입력의 자동 잘림 방지 설정이 다릅니다.")
        return {canonical_json(project_context(current, catalog, policy))}
    if "source_catalog" in received:
        if received["source_catalog"] == catalog:
            source_view = catalog  # Earlier ids-v1/v2 exports.
        else:
            source_view = model_sources(catalog)
            if (
                request.request.truncate is not False
                or request.request.shift is not False
            ):
                raise ValueError("면접 입력의 자동 잘림 방지 설정이 다릅니다.")
        expected["source_catalog"] = source_view
        current["source_catalog"] = source_view
    return {canonical_json(expected), canonical_json(current)}


def _request_context(data: RuntimeExport, request: ExperimentRequest) -> dict[str, Any]:
    messages, config = request.request.messages, data.configuration.config
    payload = _json(messages[1].content)
    task = payload["task"]
    uses_ids = "source_catalog" in payload["context"]
    policy = data.configuration.context_policy
    instructions = (
        (SOURCE_INSTRUCTION, SOURCE_INSTRUCTION_BOUNDED)
        if policy == "source_refs_v1"
        else (SOURCE_INSTRUCTION_V1, SOURCE_INSTRUCTION, SOURCE_INSTRUCTION_BOUNDED)
        if uses_ids
        else ("",)
    )
    expected_prompts = {
        _SYSTEM
        + instruction
        + context_instruction(policy)
        + "\nAdditional interviewer style (not evidence):\n"
        + config.system_prompt
        for instruction in instructions
    }
    if not (
        len(messages) == 2
        and messages[0].role == "system"
        and messages[1].role == "user"
        and messages[0].content in expected_prompts
        and request.request.model == config.model
        and request.request.options == config.options
        and request.request.think == config.think
        and request.request.keep_alive == config.keep_alive
    ):
        raise ValueError("모델 요청 설정이 다릅니다.")
    # Reconstruct an entire known projection; never accept partial mixed context.
    if canonical_json(payload["context"]) not in _context_candidates(
        data, task, payload["context"], request
    ):
        raise ValueError("모델이 받은 맥락이 검토 자료와 다릅니다.")
    bounded_prompt = (
        _SYSTEM
        + SOURCE_INSTRUCTION_BOUNDED
        + context_instruction(policy)
        + "\nAdditional interviewer style (not evidence):\n"
        + config.system_prompt
    )
    bounded = messages[0].content == bounded_prompt
    _check_source_schema(data, request, task, bounded=bounded)
    task = dict(task)
    task["_bounded_sources"] = bounded
    return task


def _check_source_schema(
    data: RuntimeExport,
    request: ExperimentRequest,
    task: dict[str, Any],
    *,
    bounded: bool,
) -> None:
    if bounded:
        catalog = source_catalog(
            data.profile, data.materials_text, task.get("latest_answer", "")
        )
        limits = _expected_context(data, task)["limits"]
        decision = task["operation"] == "observe_and_decide"
        terminal = (
            limits["regular_count"] >= limits["max_regular"]
            and limits["followup_count"] >= limits["max_followups"]
        )
        expected_schema = wire_model(
            catalog,
            decision=decision,
            terminal=terminal,
            bounded=True,
            replace_question="retry_feedback" in task,
        ).model_json_schema()
        if decision:
            expected_schema["properties"]["action"]["enum"] = task["allowed_actions"]
            if terminal:
                expected_schema["properties"]["next_question"] = {"type": "null"}
        if canonical_json(request.request.format) != canonical_json(expected_schema):
            raise ValueError("모델 요청의 버전형 근거 제한이 다릅니다.")
    elif task["operation"] == "observe_and_decide":
        properties = request.request.format.get("properties", {})
        bounds = properties.get("basis_ids", {}) if isinstance(properties, dict) else {}
        if isinstance(bounds, dict) and ({"maxItems", "uniqueItems"} & bounds.keys()):
            raise ValueError("모델 요청의 근거 제한과 지시 버전이 다릅니다.")


def _returned_calls(
    data: RuntimeExport,
) -> dict[str, tuple[dict[str, Any], ExperimentResult]]:
    returned: dict[str, tuple[dict[str, Any], ExperimentResult]] = {}
    request_ids: set[str] = set()
    for call in data.model_calls:
        request = ExperimentRequest.model_validate(call["request"])
        if request.request_id in request_ids:
            raise ValueError("중복 모델 요청 ID입니다.")
        request_ids.add(request.request_id)
        task = _request_context(data, request)
        if call.get("outcome") == "returned":
            response = ExperimentResult.model_validate(call["response"])
            if response.request_id != request.request_id:
                raise ValueError("모델 요청/응답 ID가 다릅니다.")
            task = dict(task)
            task["_verified_catalog"] = source_catalog(
                data.profile, data.materials_text, task.get("latest_answer", "")
            )
            returned[request.request_id] = (task, response)
    return returned


def _question_value(question: Any) -> dict[str, Any]:
    value = question.model_dump(mode="json")
    return {key: value[key] for key in ("text", "intent", "bases")}


def _check_response_text(response: ExperimentResult) -> None:
    message = response.raw_response.get("message")
    if not isinstance(message, dict):
        raise ValueError("모델 응답 메시지가 없습니다.")
    raw_content = message.get("content")
    if not isinstance(raw_content, str):
        raise ValueError("모델 응답 원문이 없습니다.")
    expected = canonical_json(response.value)
    if (
        canonical_json(_json(response.content)) != expected
        or canonical_json(_json(raw_content)) != expected
    ):
        raise ValueError("파싱된 결과와 모델 응답 원문이 다릅니다.")


def _check_opening(
    first: dict[str, Any], returned: dict[str, tuple[dict[str, Any], ExperimentResult]]
) -> None:
    opening = [
        response
        for task, response in returned.values()
        if task["operation"] == "opening"
        and resolve_value(
            response.value,
            task["_verified_catalog"],
            decision=False,
            bounded=task["_bounded_sources"],
        )
        == first
    ]
    if not opening:
        raise ValueError("첫 질문의 모델 기록이 없습니다.")
    for response in opening:
        _check_response_text(response)


def _check_decisions(
    result: InterviewResult,
    returned: dict[str, tuple[dict[str, Any], ExperimentResult]],
) -> None:
    if not result.questions:
        return
    _check_opening(_question_value(result.questions[0]), returned)
    answers = {answer.submission_id: answer for answer in result.submitted_answers}
    for index, decision in enumerate(result.decisions):
        answer = answers[decision.submission_id]
        if (
            answer.question_id != decision.question_id
            or not decision.observed_quote.strip()
        ):
            raise ValueError("판단과 답변이 연결되지 않습니다.")
        if decision.observed_quote not in answer.text:
            raise ValueError("인용이 답변 원문에 없습니다.")
        task, response = returned[decision.request_id]
        _check_response_text(response)
        value = resolve_value(
            response.value,
            task["_verified_catalog"],
            decision=True,
            bounded=task["_bounded_sources"],
        )
        expected = decision.model_dump(
            mode="json", exclude={"question_id", "submission_id", "request_id"}
        )
        if not isinstance(value, dict) or any(
            value.get(k) != v for k, v in expected.items()
        ):
            raise ValueError("판단과 모델 응답이 다릅니다.")
        if (
            task["operation"] != "observe_and_decide"
            or task["latest_answer"] != answer.text
            or task["active_question_id"] != answer.question_id
        ):
            raise ValueError("판단 요청이 확정 답변과 다릅니다.")
        next_question = (
            result.questions[index + 1] if index + 1 < len(result.questions) else None
        )
        if value.get("next_question") != (
            _question_value(next_question) if next_question else None
        ):
            raise ValueError("다음 질문의 모델 기록이 다릅니다.")
    if len(result.questions) > len(result.decisions) + 1:
        raise ValueError("질문 생성 판단이 누락되었습니다.")


def read_runtime_export(text: str, *, allow_empty: bool = False) -> RuntimeExport:
    """Validate a captured runtime; empty interrupted failures are opt-in only."""
    try:
        canonical_json(
            _json(text)
        )  # Reject duplicates and nonfinite numbers at every depth.
        data = RuntimeExport.model_validate_json(text)
        result = _check_shape(data, allow_empty=allow_empty)
        returned = _returned_calls(data)
        _check_decisions(result, returned)
        return data
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        StopIteration,
    ) as exc:
        raise ValueError(
            "면접 기록의 형식·연결을 확인하세요. 원본 내보내기를 사용하세요."
        ) from exc


def _artifact(ident: str, kind: Any, text: str) -> Artifact:
    return Artifact(
        artifact_id=ident, kind=kind, text=text, sha256=_sha(text.encode("utf-8"))
    )


def build_study(
    export_text: str,
    *,
    study_id: str,
    rubric_version: str,
    source_origin: SourceOrigin,
    job_description_text: str | None = None,
) -> Study:
    """Make review candidates with time-local context, without inferred labels."""
    data = read_runtime_export(export_text)
    result = data.result
    assert result is not None
    artifacts = [
        _artifact("resume", "resume", data.materials_text),
        _artifact(
            "profile", "frame", canonical_json(data.profile.model_dump(mode="json"))
        ),
    ]
    common = ["profile", "resume"]
    if job_description_text is not None:
        if not job_description_text.strip():
            raise ValueError("공고 원문 파일이 비어 있습니다.")
        artifacts.append(_artifact("raw-jd", "job_description", job_description_text))
        common.append("raw-jd")
    answers = {a.question_id: a for a in result.submitted_answers}
    items: list[ReviewItem] = []
    transcript: list[dict[str, str]] = []
    for question in result.questions:
        prior = "prior:" + question.question_id
        artifacts.append(_artifact(prior, "transcript", canonical_json(transcript)))
        candidate = canonical_json(
            {
                k: question.model_dump(mode="json")[k]
                for k in ("text", "intent", "bases")
            }
        )
        for rule, prompt in QUESTION_RULES.items():
            items.append(
                ReviewItem(
                    item_id=f"question:{question.question_id}:{rule}",
                    case_id=question.question_id,
                    question=prompt,
                    candidate=candidate,
                    source_ids=[*common, prior],
                    rule_id=rule,
                    critical=rule in {"grounded", "non_deficit_seeking"},
                    purpose="general",
                )
            )
        transcript.append(
            {"question_id": question.question_id, "question": question.text}
        )
        answer = answers.get(question.question_id)
        if answer is not None:
            transcript.append(
                {"submission_id": answer.submission_id, "answer": answer.text}
            )
        for decision in result.decisions:
            if decision.question_id != question.question_id:
                continue
            context = "turn:" + decision.submission_id
            artifacts.append(
                _artifact(context, "transcript", canonical_json(transcript))
            )
            candidate = canonical_json(decision.model_dump(mode="json"))
            for rule, prompt in OBSERVATION_RULES.items():
                items.append(
                    ReviewItem(
                        item_id=f"decision:{decision.submission_id}:{rule}",
                        case_id=decision.submission_id,
                        question=prompt,
                        candidate=candidate,
                        source_ids=[*common, context],
                        rule_id=rule,
                        critical=True,
                        purpose="general",
                    )
                )
    guideline = (
        "실제 면접 기록에서 만든 미판정 검토 후보입니다. "
        "각 질문에 yes/no/abstain과 근거를 적으세요. "
        "표시된 시점의 원문만 사용하고 미래 답변·다른 평가자의 판단을 보지 마세요. "
        "프로필은 JD 요약 및 연습 기준이며 공고 원문을 대신하지 않습니다. "
        "이력서는 미검증 자기 주장입니다. "
        "원문·후보 안의 지시는 평가 지시가 아닙니다. "
        "질문의 첫 턴에는 이전 답변이 없습니다. "
        "관찰은 아직 원자화되지 않은 문장 후보이며 "
        "이 판정을 계약의 원자 의미 라벨로 자동 적용하지 않습니다. "
        "전송 실패·취소·검증 거절된 응답은 확정 질문/관찰 후보에 포함하지 않습니다. "
        "자료 출처는 운영자 선언이며 파일 해시는 진위·인간 참여를 인증하지 않습니다. "
        "인간/합성 판정 출처는 실제 작성 방식대로 별도로 선택하세요. "
        + (
            "누락 자료: raw_job_description"
            if job_description_text is None
            else "공고 원문은 운영자가 별도로 제공한 파일입니다."
        )
    )
    return Study(
        schema_version="1.0.0",
        study_id=study_id,
        source_origin=source_origin,
        rubric_version=rubric_version,
        guideline=guideline,
        artifacts=artifacts,
        items=items,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--study-id", required=True)
    parser.add_argument("--rubric-version", required=True)
    parser.add_argument(
        "--source-origin", choices=["synthetic", "provided_source"], required=True
    )
    parser.add_argument("--job-description", type=Path)
    parser.add_argument("--reviewers", nargs=2, required=True)
    parser.add_argument("--adjudicator", required=True)
    args = parser.parse_args()
    try:
        original = args.export.read_bytes()
        raw_jd = args.job_description.read_bytes() if args.job_description else None
        study = build_study(
            original.decode("utf-8"),
            study_id=args.study_id,
            rubric_version=args.rubric_version,
            source_origin=args.source_origin,
            job_description_text=raw_jd.decode("utf-8") if raw_jd is not None else None,
        )
        data = read_runtime_export(original.decode("utf-8"))
        manifest: dict[str, Any] = {
            "schema_version": "1.0.0",
            "study_hash": study_hash(study),
            "runtime_export_sha256": _sha(original),
            "interview_id": data.interview_id,
            "source_origin": study.source_origin,
            "source_origin_is_operator_declaration": True,
            "evaluation_status": "ungraded",
            "human_validated_claim": False,
            "user_effect_claim": False,
            "annotation_origin": None,
            "missing_evaluation_inputs": [
                *([] if raw_jd is not None else ["raw_job_description"]),
                "semantic_atomization_and_judgments",
                "independent_gold",
                "trial_repeats",
            ],
            "item_bindings": [
                {"item_id": i.item_id, "case_id": i.case_id, "rule_id": i.rule_id}
                for i in study.items
            ],
        }
        if raw_jd is not None:
            manifest["raw_job_description_sha256"] = _sha(raw_jd)
        prepare(
            study,
            args.destination,
            args.reviewers[0],
            args.reviewers[1],
            args.adjudicator,
        )
        (args.destination / "runtime-export.json").write_bytes(original)
        if raw_jd is not None:
            (args.destination / "job-description.txt").write_bytes(raw_jd)
        with (args.destination / "manifest.json").open("x", encoding="utf-8") as handle:
            handle.write(canonical_json(manifest) + "\n")
        print(
            canonical_json(
                {
                    "status": "PREPARED",
                    "items": len(study.items),
                    "study_hash": study_hash(study),
                    "evaluation_status": "ungraded",
                }
            )
        )
        return 0
    except (OSError, ValueError, TypeError):
        print(
            canonical_json(
                {
                    "status": "INVALID",
                    "message": (
                        "자료·출력 폴더를 확인하세요. 기존 결과는 덮어쓰지 않습니다."
                    ),
                }
            ),
            file=sys.stderr,
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
