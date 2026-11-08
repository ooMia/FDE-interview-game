"""Portable in-memory JD profile contracts; no file I/O or interview execution."""

import re
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AnyHttpUrl,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    model_validator,
)

Disclaimer = Literal[
    "페르소나·평가기준·가중치는 JD를 근거로 설계한 연습용 가정이며 실제 회사의 면접관이나 채점표를 재현하지 않습니다."
]
_HTTP_URL = TypeAdapter(AnyHttpUrl)


def _web_url(value: str) -> str:
    _HTTP_URL.validate_python(value)
    return value  # Validate the URL without rewriting the recorded source string.


def _iso_date(value: object) -> date:
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return date.fromisoformat(value)
    raise ValueError("expected a date or an ISO YYYY-MM-DD string")


def _unique(values: list[str]) -> list[str]:
    if len(values) != len(set(values)):
        raise ValueError("items must be unique")
    return values


def _fictional(value: object) -> bool:
    if value is not True:
        raise ValueError("fictional must be the boolean true")
    return True


Text = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
EvidenceId = Annotated[str, StringConstraints(pattern=r"^E[0-9]{2}$")]
QuestionId = Annotated[str, StringConstraints(pattern=r"^Q[0-9]{2}$")]
Version = Annotated[str, StringConstraints(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")]
Anchor = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$")]
WebUrl = Annotated[
    str,
    StringConstraints(pattern=r"^[Hh][Tt][Tt][Pp][Ss]?://\S+$"),
    AfterValidator(_web_url),
    Field(json_schema_extra={"format": "uri"}),
]
ISODate = Annotated[date, BeforeValidator(_iso_date)]
EvidenceRefs = Annotated[
    list[EvidenceId],
    Field(min_length=1, json_schema_extra={"uniqueItems": True}),
    AfterValidator(_unique),
]
CompetencyRefs = Annotated[
    list[Identifier],
    Field(min_length=1, json_schema_extra={"uniqueItems": True}),
    AfterValidator(_unique),
]


class ProfileModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        serialize_by_alias=True,
        revalidate_instances="always",
    )


class SourceBase(ProfileModel):
    discovery_url: WebUrl | None
    accessed_on: ISODate
    research_document: Text | None
    notes: list[Text]


class WebListingSource(SourceBase):
    origin: Literal["web_listing"]
    url: WebUrl


class PastedTextSource(SourceBase):
    origin: Literal["pasted_text"]
    url: WebUrl | None


Source = Annotated[WebListingSource | PastedTextSource, Field(discriminator="origin")]


class Observation(ProfileModel):
    section: Text
    value: Text


class Discrepancy(ProfileModel):
    field: Literal["seniority", "location", "other"]
    observations: Annotated[list[Observation], Field(min_length=2)]
    handling: Literal["preserve_without_resolution"]


class Job(ProfileModel):
    company: Text | None
    title: Text | None
    seniority: list[Observation]
    location: list[Observation]
    application_status: Text | None
    discrepancies: list[Discrepancy]


class Evidence(ProfileModel):
    id: EvidenceId
    kind: Literal["context", "responsibility", "required", "preferred"]
    source_section: Text
    statement: Text
    research_anchor: Anchor | None


class RoleGoal(ProfileModel):
    statement: Text
    evidence_refs: EvidenceRefs


class ScoreAnchors(ProfileModel):
    zero: Text = Field(alias="0")
    one: Text = Field(alias="1")
    two: Text = Field(alias="2")
    three: Text = Field(alias="3")
    four: Text = Field(alias="4")


class Competency(ProfileModel):
    id: Identifier
    name: Text
    priority: Literal["essential", "supporting"]
    weight: Annotated[int, Field(ge=1, le=100)]
    rationale: Text
    evidence_refs: EvidenceRefs
    observable_signals: Annotated[
        list[Text],
        Field(min_length=2, json_schema_extra={"uniqueItems": True}),
        AfterValidator(_unique),
    ]
    anchors: ScoreAnchors


class Reactions(ProfileModel):
    interest: Text
    doubt: Text
    concern: Text


class InterviewerPersona(ProfileModel):
    persona_id: Identifier
    fictional: Annotated[Literal[True], BeforeValidator(_fictional)]
    role: Text
    objective: Text
    tone: Annotated[list[Text], Field(min_length=1)]
    questioning_style: Annotated[list[Text], Field(min_length=2)]
    priority_competency_ids: CompetencyRefs
    reactions: Reactions
    clarification_style: Text
    evidence_refs: EvidenceRefs


class SampleQuestion(ProfileModel):
    id: QuestionId
    type: Literal["regular"]
    prompt: Text
    observe: Text
    competency_ids: CompetencyRefs
    evidence_refs: EvidenceRefs


class JobProfile(ProfileModel):
    """JD facts and explicitly fictional practice design, using the v1 JSON shape."""

    model_config = ConfigDict(
        title="JD-based fictional interviewer profile v1",
        json_schema_extra={"$schema": "https://json-schema.org/draft/2020-12/schema"},
    )

    profile_id: Identifier
    source: Source
    job: Job
    evidence: Annotated[list[Evidence], Field(min_length=1)]
    schema_version: Literal["1.0.0"]
    profile_version: Version
    disclaimer: Disclaimer
    role_goals: Annotated[list[RoleGoal], Field(min_length=1)]
    competencies: Annotated[list[Competency], Field(min_length=1)]
    persona: InterviewerPersona
    sample_questions: Annotated[list[SampleQuestion], Field(min_length=1)]
    design_notes: Annotated[list[Text], Field(min_length=2)]

    @model_validator(mode="after")
    def validate_relationships(self) -> Self:
        evidence_ids = {item.id for item in self.evidence}
        competency_ids = {item.id for item in self.competencies}
        question_ids = {item.id for item in self.sample_questions}
        for name, unique, count in [
            ("evidence", evidence_ids, len(self.evidence)),
            ("competency", competency_ids, len(self.competencies)),
            ("question", question_ids, len(self.sample_questions)),
        ]:
            if len(unique) != count:
                raise ValueError(f"duplicate {name} ID")
        if sum(item.weight for item in self.competencies) != 100:
            raise ValueError("competency weights must sum to 100")
        if not any(item.priority == "essential" for item in self.competencies):
            raise ValueError("at least one essential competency is required")
        if set(self.persona.priority_competency_ids) != competency_ids:
            raise ValueError(
                "persona priorities must name every competency exactly once"
            )
        rows = [
            *self.role_goals,
            *self.competencies,
            self.persona,
            *self.sample_questions,
        ]
        for row in rows:
            unknown = set(row.evidence_refs) - evidence_ids
            if unknown:
                raise ValueError(f"unknown evidence reference: {sorted(unknown)}")
        for question in self.sample_questions:
            unknown = set(question.competency_ids) - competency_ids
            if unknown:
                raise ValueError(
                    f"{question.id}: unknown competency reference: {sorted(unknown)}"
                )
        for item in self.evidence:
            if (self.source.research_document is not None) != (
                item.research_anchor is not None
            ):
                raise ValueError(
                    f"{item.id}: research document and anchor must be supplied together"
                )
        return self
