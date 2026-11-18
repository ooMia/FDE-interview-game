"""HTTP contracts only; no interview state or provider execution."""

from typing import Annotated, Literal, Self

from fde_profile import JobProfile
from pydantic import AwareDatetime, Field, model_validator

from .. import ollama_types
from ..interview_loop import Basis
from ..ollama_types import (
    Contract,
    ErrorCode,
    Identifier,
    ModelConfig,
    ProviderExecution,
)

ModelDetail = ollama_types.ModelDetail
ModelList = ollama_types.ModelList
ModelShowRequest = ollama_types.ModelShowRequest
ExperimentRequest = ollama_types.ExperimentRequest
ExperimentResult = ollama_types.ExperimentResult
ProfileDetail = JobProfile
Level = Annotated[int, Field(ge=0, le=4)]
SupervisorStyle = Literal["balanced", "coach", "challenger"]


class ProfileSummary(Contract):
    profile_id: Identifier
    profile_version: Identifier
    company: str | None
    title: str | None
    persona_role: str


class InterviewCreate(Contract):
    profile_id: Identifier
    materials_text: str = ""
    config: ModelConfig
    context_policy: Literal["full", "source_refs_v1"] = "full"
    supervisor_style: SupervisorStyle = "balanced"
    creation_id: Identifier | None = None
    max_regular: int = Field(default=3, ge=1, le=3)
    max_followups: int = Field(default=2, ge=0, le=2)
    duration_seconds: int = Field(default=900, ge=60, le=900)
    pre_reflections: list[Identifier] = Field(default_factory=list, max_length=3)


class ResumeRequest(Contract):
    request_id: Identifier


class AnswerSubmit(Contract):
    submission_id: Identifier
    question_id: Identifier
    text: Identifier
    input_mode: Literal["manual", "external_transcription"]


class SubmittedAnswer(AnswerSubmit):
    received_at: AwareDatetime


class Question(Contract):
    question_id: Identifier
    bundle_id: Identifier
    kind: Literal["regular", "clarification"]
    text: Identifier
    intent: str = ""
    bases: list[Basis] = Field(default_factory=list)


class PersonaView(Contract):
    persona_id: Identifier
    role: str
    fictional: Literal[True] = True
    objective: str = ""
    tone: list[str] = Field(default_factory=list)
    questioning_style: list[str] = Field(default_factory=list)
    competency_priority: list[str] = Field(default_factory=list)
    clarification_style: str = ""


class GenerationTrace(Contract):
    request_id: Identifier
    outcome: Literal["pending", "returned", "error", "cancelled"]
    execution: ProviderExecution | None = None
    metrics: ollama_types.GenerationMetrics | None = None
    input_characters: int | None = Field(default=None, ge=0)
    context_policy: Literal["full", "source_refs_v1"] = "full"


class SessionConfigView(Contract):
    """Frozen public session choices, without private materials or model prompts."""

    max_regular: int = Field(ge=1, le=3)
    max_followups: int = Field(ge=0, le=2)
    duration_seconds: int = Field(ge=60, le=900)
    context_policy: Literal["full", "source_refs_v1"]
    supervisor_style: SupervisorStyle


class InterviewSnapshot(Contract):
    interview_id: Identifier
    profile_id: Identifier
    profile_version: Identifier
    status: Literal["ready", "generating", "completed", "interrupted"]
    persona: PersonaView
    session_config: SessionConfigView | None = None
    current_question: Question | None
    regular_question_count: int = Field(ge=0)
    submitted_answers: list[SubmittedAnswer]
    server_time: AwareDatetime
    question_deadline: AwareDatetime | None
    interview_deadline: AwareDatetime | None
    questions: list[Question] = Field(default_factory=list)
    last_error: "ApiError | None" = None
    decisions: list["DecisionTrace"] = Field(default_factory=list)
    generation_trace: list[GenerationTrace] = Field(default_factory=list)


class ReflectionItem(Contract):
    text: Identifier
    submission_id: Identifier
    was_known: bool
    useful: bool


class ReflectionSubmit(Contract):
    items: list[ReflectionItem] = Field(default_factory=list, max_length=20)


class DecisionTrace(Contract):
    question_id: Identifier
    submission_id: Identifier
    action: Literal["confirm", "deepen", "transition"]
    observed_quote: str
    observation: str
    unknowns: str
    reason: str
    bases: list[Basis]
    request_id: Identifier


class InterviewSummary(Contract):
    interview_id: Identifier
    profile_id: Identifier
    profile_version: Identifier
    company: str | None
    title: str | None
    status: Literal["ready", "generating", "completed", "interrupted"]
    created_at: AwareDatetime


class AssessmentEvidence(Contract):
    submission_id: Identifier
    observation: str


class CompetencyAssessment(Contract):
    competency_id: Identifier
    level: Level | None
    evidence: list[AssessmentEvidence]


class Feedback(Contract):
    strengths: list[str]
    weaknesses: list[str]
    improved_answer: str
    next_action: str


class PracticeFeedback(Contract):
    question_id: Identifier
    submission_id: Identifier
    observed_quote: Identifier
    reflection: Identifier
    observation: str
    unknowns: str
    next_action: Identifier


class FeedbackEvidence(Contract):
    submission_id: Identifier
    question_id: Identifier
    quote: Identifier


class FeedbackCriterion(Contract):
    criterion: Literal["specificity", "reasoning", "verification"]
    rating: Literal["supported", "partial", "not_observed"]
    rationale: Identifier


class AnswerReview(Contract):
    submission_id: Identifier
    question_id: Identifier
    opinion: Identifier
    criteria: list[FeedbackCriterion] = Field(min_length=3, max_length=3)
    evidence: list[FeedbackEvidence] = Field(min_length=1)

    @model_validator(mode="after")
    def all_criteria_once(self) -> Self:
        if {c.criterion for c in self.criteria} != {
            "specificity",
            "reasoning",
            "verification",
        }:
            raise ValueError("Each feedback criterion must occur exactly once")
        if any(e.submission_id != self.submission_id for e in self.evidence):
            raise ValueError("Review evidence must belong to its answer")
        return self


class FeedbackPoint(Contract):
    message: Identifier
    evidence: list[FeedbackEvidence] = Field(min_length=1)


class FinalFeedbackContent(Contract):
    summary: Identifier
    reviews: list[AnswerReview] = Field(min_length=1, max_length=9)
    strengths: list[FeedbackPoint] = Field(max_length=5)
    improvements: list[FeedbackPoint] = Field(max_length=5)
    next_steps: list[FeedbackPoint] = Field(min_length=1, max_length=5)
    limitations: list[Identifier] = Field(min_length=1, max_length=5)


class FinalFeedbackState(Contract):
    status: Literal["not_requested", "generating", "ready", "error"] = "not_requested"
    content: FinalFeedbackContent | None = None
    error: "ApiError | None" = None
    request_id: Identifier | None = None

    @model_validator(mode="after")
    def consistent_state(self) -> Self:
        if (self.status == "ready") != (self.content is not None):
            raise ValueError("Only ready feedback has content")
        if (self.status == "error") != (self.error is not None):
            raise ValueError("Only failed feedback has an error")
        return self


class InterviewResult(Contract):
    interview_id: Identifier
    outcome: Literal["pass", "fail", "deferred", "interrupted"]
    score: Annotated[float, Field(ge=0, le=100)] | None
    assessments: list[CompetencyAssessment]
    feedback: Feedback | None
    questions: list[Question] = Field(default_factory=list)
    submitted_answers: list[SubmittedAnswer] = Field(default_factory=list)
    decisions: list[DecisionTrace] = Field(default_factory=list)
    pre_reflections: list[str] = Field(default_factory=list)
    reflections: list[ReflectionItem] = Field(default_factory=list)
    reflection_submitted: bool = False
    practice_feedback: list[PracticeFeedback] = Field(default_factory=list)

    final_feedback: FinalFeedbackState = Field(default_factory=FinalFeedbackState)

    @model_validator(mode="after")
    def final_feedback_is_grounded(self) -> Self:
        content = self.final_feedback.content
        if content is None:
            return self
        if not self.reflection_submitted or self.outcome == "interrupted":
            raise ValueError("Final feedback requires a completed, reflected interview")
        answers = {a.submission_id: a for a in self.submitted_answers}
        ids = [r.submission_id for r in content.reviews]
        if len(ids) != len(set(ids)) or set(ids) != set(answers):
            raise ValueError("Final feedback must cover every answer exactly once")
        evidence = [e for review in content.reviews for e in review.evidence]
        for review in content.reviews:
            if review.question_id != answers[review.submission_id].question_id:
                raise ValueError("Review must identify its original question")
        for point in [*content.strengths, *content.improvements, *content.next_steps]:
            evidence.extend(point.evidence)
        questions = {q.question_id for q in self.questions}
        for item in evidence:
            answer = answers.get(item.submission_id)
            if (
                answer is None
                or item.question_id != answer.question_id
                or item.question_id not in questions
                or item.quote not in answer.text
            ):
                raise ValueError(
                    "Final feedback evidence must be an original answer span"
                )
        return self

    @model_validator(mode="after")
    def practice_feedback_is_grounded(self) -> Self:
        if self.practice_feedback and not self.reflection_submitted:
            raise ValueError("Practice feedback requires submitted reflection")
        answers = {a.submission_id: a for a in self.submitted_answers}
        decisions = {d.submission_id: d for d in self.decisions}
        for item in self.practice_feedback:
            answer = answers.get(item.submission_id)
            if (
                answer is None
                or item.question_id != answer.question_id
                or item.question_id not in {q.question_id for q in self.questions}
                or not item.observed_quote.strip()
                or item.observed_quote not in answer.text
                or not any(
                    r.submission_id == item.submission_id and r.text == item.reflection
                    for r in self.reflections
                )
            ):
                raise ValueError("Practice feedback must reference original evidence")
            decision = decisions.get(item.submission_id)
            if decision and (
                item.observed_quote != decision.observed_quote
                or item.observation != decision.observation
                or item.unknowns != decision.unknowns
            ):
                raise ValueError(
                    "Practice feedback must preserve recorded interpretation"
                )
        return self

    @model_validator(mode="after")
    def interrupted_is_unassessed(self) -> Self:
        if self.outcome == "interrupted" and (
            self.score is not None or self.assessments or self.feedback is not None
        ):
            raise ValueError("Interrupted interviews have no final assessment")
        return self


class ApiError(Contract):
    code: (
        ErrorCode
        | Literal[
            "not_implemented",
            "not_found",
            "conflict",
            "profile_unavailable",
            "storage_unavailable",
        ]
    )
    message: str
    request_id: Identifier | None = None
    retryable: bool = False


FinalFeedbackState.model_rebuild()
InterviewSnapshot.model_rebuild()
InterviewResult.model_rebuild()
