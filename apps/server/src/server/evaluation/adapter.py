"""Read accepted loop state without fabricating raw JD, gold or semantic labels."""

import hashlib

from ..interview_loop import InterviewLoop
from .models import (
    Action,
    Artifact,
    Citation,
    Record,
    Text,
    Trial,
    Versions,
    canonical_json,
)

_ACTIONS: dict[str, Action] = {
    "confirm": "clarify",
    "deepen": "deepen",
    "transition": "move_on",
}


class CapturedDecision(Record):
    decision_id: Text
    runtime_action: Text
    action: Action
    asked_followup: bool
    citation: Citation
    observation: Text
    unknowns: str
    reason: Text
    bases: list[dict[str, str]]


class LoopCapture(Record):
    versions: Versions
    raw_model_responses_available: bool = False
    missing_inputs: list[str]
    artifacts: list[Artifact]
    decisions: list[CapturedDecision]


def _artifact(name: str, kind: str, text: str) -> Artifact:
    return Artifact.model_validate(
        dict(
            artifact_id=name,
            kind=kind,
            text=text,
            sha256=hashlib.sha256(text.encode()).hexdigest(),
        )
    )


def capture_loop(
    loop: InterviewLoop, versions: Versions, *, prompt_text: str
) -> LoopCapture:
    """Caller supplies exact prompt; profile evidence summaries are NOT raw JD."""
    if not prompt_text.strip():
        raise ValueError("Exact nonempty prompt is required")
    artifacts = [
        _artifact("resume", "resume", loop.materials_text),
        _artifact(
            "profile", "frame", canonical_json(loop.profile.model_dump(mode="json"))
        ),
        _artifact("prompt", "prompt", prompt_text),
        _artifact(
            "model-config", "model", canonical_json(loop.config.model_dump(mode="json"))
        ),
    ]
    answers = {a.submission_id: a for a in loop.answers}
    for answer in loop.answers:
        artifacts.append(
            _artifact(f"answer:{answer.submission_id}", "transcript", answer.text)
        )
    decisions: list[CapturedDecision] = []
    for decision in loop.decisions:
        answer = answers[decision.submission_id]
        start = answer.text.find(decision.observed_quote)
        if start < 0 or not decision.observed_quote.strip():
            raise ValueError("Accepted decision has no literal answer quote")
        action = _ACTIONS[decision.action]
        decisions.append(
            CapturedDecision(
                decision_id=decision.request_id,
                runtime_action=decision.action,
                action=action,
                asked_followup=action != "move_on",
                citation=Citation(
                    artifact_id=f"answer:{answer.submission_id}",
                    start=start,
                    end=start + len(decision.observed_quote),
                    quote=decision.observed_quote,
                ),
                observation=decision.observation,
                unknowns=decision.unknowns,
                reason=decision.reason,
                bases=[b.model_dump() for b in decision.bases],
            )
        )
    return LoopCapture(
        versions=versions,
        artifacts=artifacts,
        decisions=decisions,
        missing_inputs=[
            "job_description_raw",
            "independent_gold",
            "semantic_atomization_and_judgments",
            "trial_repeats",
            "raw_model_responses",
        ],
    )


def decision_trial(
    decision: CapturedDecision, target_criteria: list[str], *, trial_index: int
) -> Trial:
    """Candidate observation still needs external atomization and semantic judgment."""
    if not target_criteria:
        raise ValueError("Explicit criterion mapping is required")
    return Trial(
        case_id=decision.decision_id,
        trial_index=trial_index,
        raw_output={
            "action": decision.action,
            "asked_followup": decision.asked_followup,
            "target_criteria": target_criteria,
            "claims": [
                {
                    "claim_id": decision.decision_id,
                    "criterion_id": target_criteria[0],
                    "text": decision.observation,
                    "citation": decision.citation.model_dump(),
                    "support": None,
                    "critical": False,
                    "evaluative": True,
                }
            ],
            "question": {} if decision.asked_followup else None,
            "atoms": {},
        },
    )
