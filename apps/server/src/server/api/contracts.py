"""HTTP contracts only; no interview state or provider execution."""

from typing import Annotated, Literal, Self

from fde_profile import JobProfile
from ollama import ListResponse, ShowResponse
from pydantic import AwareDatetime, ConfigDict, Field, JsonValue, model_validator

from ..ollama_types import (
    ChatRequest,
    Contract,
    ErrorCode,
    GenerationMetrics,
    Identifier,
    ModelConfig,
    ModelRequest,
)

ProfileDetail = JobProfile
ModelList = ListResponse
ModelShowRequest = ModelRequest
Level = Annotated[int, Field(ge=0, le=4)]


class ModelDetail(ShowResponse):
    """SDK fields plus provider extension metadata, without inferred support."""

    model_config = ConfigDict(extra="allow")


class ProfileSummary(Contract):
    profile_id: Identifier
    profile_version: Identifier
    company: str
    title: str
    persona_role: str


class InterviewCreate(Contract):
    profile_id: Identifier
    materials_text: str = ""
    config: ModelConfig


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


class PersonaView(Contract):
    persona_id: Identifier
    role: str
    fictional: Literal[True] = True


class InterviewSnapshot(Contract):
    interview_id: Identifier
    profile_id: Identifier
    profile_version: Identifier
    status: Literal["ready", "generating", "completed", "interrupted"]
    persona: PersonaView
    current_question: Question | None
    regular_question_count: int = Field(ge=0)
    submitted_answers: list[SubmittedAnswer]
    server_time: AwareDatetime
    question_deadline: AwareDatetime | None
    interview_deadline: AwareDatetime | None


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


class InterviewResult(Contract):
    interview_id: Identifier
    outcome: Literal["pass", "fail", "deferred", "interrupted"]
    score: Annotated[float, Field(ge=0, le=100)] | None
    assessments: list[CompetencyAssessment]
    feedback: Feedback | None

    @model_validator(mode="after")
    def interrupted_is_unassessed(self) -> Self:
        if self.outcome == "interrupted" and (
            self.score is not None or self.assessments or self.feedback is not None
        ):
            raise ValueError("Interrupted interviews have no final assessment")
        return self


class ExperimentRequest(Contract):
    request_id: Identifier
    request: ChatRequest
    expose_thinking: bool = False


class ExperimentResult(Contract):
    request_id: Identifier
    value: JsonValue
    content: str
    thinking: str | None = None
    raw_response: dict[str, JsonValue]
    metrics: GenerationMetrics = Field(default_factory=GenerationMetrics)


class ApiError(Contract):
    code: ErrorCode | Literal["not_implemented", "not_found", "conflict"]
    message: str
    request_id: Identifier | None = None
    retryable: bool = False
