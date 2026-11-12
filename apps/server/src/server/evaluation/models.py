"""Versioned evaluation inputs. Semantic labels are supplied, never inferred here."""

import hashlib
import json
from collections.abc import Hashable, Sequence
from typing import Annotated, Literal, Self, cast

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
OutcomePhase = Literal["adaptive_pre", "adaptive_post", "fixed_pre", "fixed_post"]
Action = Literal["clarify", "deepen", "explore", "move_on"]
Status = Literal["PASS", "FAIL", "INCONCLUSIVE"]
Support = Literal["supported", "contradicted", "unsupported", "unknown"]


def canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def canonical_hash(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Metric(Record):
    value: float | None
    numerator: float | None
    denominator: int
    eligible_count: int
    missing_count: int = 0
    ci95: tuple[float, float] | None = None
    dependencies: list[str] = Field(default_factory=list)


class Citation(Record):
    artifact_id: Text
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    quote: str


class Artifact(Record):
    artifact_id: Text
    kind: Literal[
        "job_description",
        "resume",
        "transcript",
        "frame",
        "prompt",
        "model",
        "gold",
        "judge",
        "reflection",
        "preregistration",
        "other",
    ]
    text: str
    sha256: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]

    @model_validator(mode="after")
    def exact_hash(self) -> Self:
        if hashlib.sha256(self.text.encode("utf-8")).hexdigest() != self.sha256:
            raise ValueError("Artifact content does not match sha256")
        return self


class Versions(Record):
    contract_version: Literal["0.1.0"]
    dataset_version: Text
    gold_version: Text
    rubric_version: Text
    prompt_version: Text
    model_version: Text
    suite_version: Text
    judge_version: Text


class Requirement(Record):
    requirement_id: Text
    text: Text
    source_refs: list[Citation] = Field(min_length=1)


class Criterion(Record):
    criterion_id: Text
    requirement_id: Text
    observable: Text
    accepted_evidence: list[Text] = Field(min_length=1)
    excluded_evidence: list[Text] = Field(default_factory=list)


class EvidenceAtom(Record):
    evidence_id: Text
    criterion_id: Text
    citation: Citation
    text: Text
    semantic_status: Literal["observed", "contradicted", "unknown"]


class Claim(Record):
    claim_id: Text
    criterion_id: Text
    text: Text
    citation: Citation
    support: Support | None = None
    critical: bool = False
    evaluative: bool = True


class QuestionJudgment(Record):
    relevant: bool | None = None
    context_aware: bool | None = None
    open: bool | None = None
    non_redundant: bool | None = None
    grounded: bool | None = None
    non_deficit_seeking: bool | None = None

    def strict_pass(self) -> bool | None:
        values = list(self.model_dump().values())
        if any(value is None for value in values):
            return None
        return all(values)


class DecisionOutput(Record):
    action: Action
    asked_followup: bool
    target_criteria: list[Text] = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1)
    question: QuestionJudgment | None
    atoms: dict[str, str | bool | None] = Field(default_factory=dict)

    @model_validator(mode="after")
    def consistent_action(self) -> Self:
        asks = self.action != "move_on"
        if self.asked_followup != asks or (self.question is not None) != asks:
            raise ValueError("Action, followup flag and question must agree")
        unique([c.claim_id for c in self.claims], "claim IDs")
        unique(self.target_criteria, "target criteria")
        return self


class Gold(Record):
    ask_required: bool | None
    allowed_actions: list[Action]
    prohibited_actions: list[Action]
    status: Literal["agreed", "adjudicated", "disputed", "missing"]
    severity: Literal["critical", "major", "minor"]

    @model_validator(mode="after")
    def disjoint(self) -> Self:
        unique(self.allowed_actions, "allowed actions")
        unique(self.prohibited_actions, "prohibited actions")
        if set(self.allowed_actions) & set(self.prohibited_actions):
            raise ValueError("Allowed and prohibited actions overlap")
        if self.ready and (not self.allowed_actions or self.ask_required is None):
            raise ValueError("Final gold needs ask label and allowed action set")
        if self.ready and any(
            (a != "move_on") != self.ask_required for a in self.allowed_actions
        ):
            raise ValueError("Gold ask and allowed actions disagree")
        return self

    @property
    def ready(self) -> bool:
        return self.status in {"agreed", "adjudicated"}


class Case(Record):
    case_id: Text
    input_artifact_ids: list[Text] = Field(min_length=1)
    gold: Gold
    known_bad_id: Text | None = None
    role: Literal["mechanism", "oracle_probe"] = "mechanism"


class Trial(Record):
    case_id: Text
    trial_index: int = Field(ge=1, le=3)
    raw_output: dict[str, object] | None
    judge_order_labels: list[dict[str, bool | None]] | None = Field(
        default=None, min_length=2, max_length=2
    )


class Counterfactual(Record):
    pair_id: Text
    left: Text
    right: Text
    field: Literal[
        "action",
        "claim_support",
        "question_open",
        "reflection_novel",
        "evidence_status",
    ]
    expected_left: str | bool
    expected_right: str | bool

    @model_validator(mode="after")
    def contrast(self) -> Self:
        if self.left == self.right or self.expected_left == self.expected_right:
            raise ValueError(
                "Counterfactual must specify distinct cases and expectations"
            )
        return self


class Calibration(Record):
    item_id: Text
    rater_a: bool | None
    rater_b: bool | None
    gold: bool | None
    judge: bool | None
    critical: bool
    purpose: Literal["general", "reflection"]
    status: Literal["agreed", "adjudicated", "disputed", "missing"]

    @model_validator(mode="after")
    def agreed_labels(self) -> Self:
        if self.status == "agreed" and not (
            self.rater_a is not None and self.rater_a == self.rater_b == self.gold
        ):
            raise ValueError("Agreed labels must match both independent annotations")
        return self

    @property
    def ready(self) -> bool:
        return self.status in {"agreed", "adjudicated"} and self.gold is not None


class HumanProtocol(Record):
    annotators: list[Text] = Field(min_length=2, max_length=2)
    adjudicator: Text
    guideline_artifact_id: Text
    annotation_artifact_id: Text
    held_out: bool
    independent: bool

    @model_validator(mode="after")
    def independent_people(self) -> Self:
        unique([*self.annotators, self.adjudicator], "human roles")
        return self


class ReflectionUnit(Record):
    reflection_id: Text
    participant_id: Text
    condition: Literal["adaptive", "fixed"]
    phase: Literal["pre", "post"]
    text: Text
    citation: Citation
    job_relevant: bool | None = None
    novel_vs_pre: bool | None = None
    specific: bool | None = None
    grounded: bool | None = None
    independent: bool | None = None

    def strict_pass(self) -> bool | None:
        labels = [
            self.job_relevant,
            self.novel_vs_pre,
            self.specific,
            self.grounded,
            self.independent,
        ]
        return None if any(v is None for v in labels) else all(labels)


class Participant(Record):
    participant_id: Text
    artifact_ids: dict[
        Literal["adaptive_pre", "adaptive_post", "fixed_pre", "fixed_post"], Text
    ] = Field(default_factory=dict)
    adaptive_pre: list[Text]
    adaptive_post: list[Text]
    fixed_pre: list[Text]
    fixed_post: list[Text]


class EvidenceSnapshot(Record):
    snapshot_id: Text
    required: list[Text]
    before: list[Text]
    after: list[Text]
    followups: int = Field(ge=0)

    @model_validator(mode="after")
    def cumulative(self) -> Self:
        for group in (self.required, self.before, self.after):
            unique(group, "snapshot criteria")
        if not set(self.before) <= set(self.after) <= set(self.required):
            raise ValueError("Snapshot must be cumulative within required criteria")
        return self


class Registration(Record):
    registered_at: Text
    floor: int = Field(ge=0)
    ceiling: int = Field(gt=0)
    planned_n: int = Field(ge=2)
    minimum_effect: float = Field(ge=0)
    method: Literal["paired-bootstrap-percentile-v1"]
    endpoint: Literal["VRU_difference_in_differences"]


class OutcomePlan(Record):
    registration_artifact_id: Text | None = None
    floor: int = Field(ge=0)
    ceiling: int = Field(gt=0)
    planned_n: int = Field(ge=2)
    minimum_effect: float = Field(ge=0)
    preregistered_at: Text
    first_outcome_at: Text
    analysis_dataset_hash: Text
    method: Literal["paired-bootstrap-percentile-v1"]
    endpoint: Literal["VRU_difference_in_differences"]

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if self.floor >= self.ceiling:
            raise ValueError("Outcome floor must be below ceiling")
        return self


def unique(values: Sequence[Hashable], name: str) -> None:
    if len(set(values)) != len(values):
        raise ValueError(f"Duplicate {name}")


def require_refs(refs: set[str], known: set[str], name: str) -> None:
    if not refs <= known:
        raise ValueError(f"Unknown {name}: {sorted(refs - known)}")


class Dataset(Record):
    versions: Versions
    provenance: Literal["synthetic", "human_adjudicated"]
    artifacts: list[Artifact]
    requirements: list[Requirement]
    criteria: list[Criterion]
    cases: list[Case]
    trials: list[Trial]
    pairs: list[Counterfactual]
    calibration: list[Calibration]
    reflections: list[ReflectionUnit]
    participants: list[Participant]
    expected_participants: list[Text]
    snapshots: list[EvidenceSnapshot]
    evidence_atoms: list[EvidenceAtom] = Field(default_factory=list)
    human_protocol: HumanProtocol | None = None
    outcome_plan: OutcomePlan | None = None

    @model_validator(mode="after")
    def identities(self) -> Self:
        for rows, key in [
            (self.artifacts, "artifact_id"),
            (self.requirements, "requirement_id"),
            (self.criteria, "criterion_id"),
            (self.cases, "case_id"),
            (self.pairs, "pair_id"),
            (self.calibration, "item_id"),
            (self.reflections, "reflection_id"),
            (self.participants, "participant_id"),
            (self.snapshots, "snapshot_id"),
            (self.evidence_atoms, "evidence_id"),
        ]:
            unique([getattr(row, key) for row in rows], key)
        unique([(t.case_id, t.trial_index) for t in self.trials], "trial identities")
        unique(self.expected_participants, "expected participant IDs")
        unique([c.known_bad_id for c in self.cases if c.known_bad_id], "known-bad IDs")
        unique(
            [
                (
                    r.participant_id,
                    r.condition,
                    r.phase,
                    r.citation.artifact_id,
                    r.citation.start,
                    r.citation.end,
                )
                for r in self.reflections
            ],
            "reflection source spans",
        )
        self._references()
        return self

    def _references(self) -> None:
        artifacts = {a.artifact_id for a in self.artifacts}
        requirements = {r.requirement_id for r in self.requirements}
        criteria = {c.criterion_id for c in self.criteria}
        cases = {c.case_id for c in self.cases}
        require_refs(
            {c.requirement_id for c in self.criteria}, requirements, "requirements"
        )
        require_refs({t.case_id for t in self.trials}, cases, "trial cases")
        require_refs(
            {p.left for p in self.pairs} | {p.right for p in self.pairs},
            cases,
            "pair cases",
        )
        for case in self.cases:
            require_refs(set(case.input_artifact_ids), artifacts, "case artifacts")
        citations = [s for r in self.requirements for s in r.source_refs]
        citations += [a.citation for a in self.evidence_atoms]
        citations += [r.citation for r in self.reflections]
        require_refs({s.artifact_id for s in citations}, artifacts, "source artifacts")
        require_refs(
            {a.criterion_id for a in self.evidence_atoms}, criteria, "atom criteria"
        )
        for snapshot in self.snapshots:
            require_refs(set(snapshot.required), criteria, "snapshot criteria")
        allowed_requirement_sources = {
            a.artifact_id
            for a in self.artifacts
            if a.kind in {"job_description", "frame"}
        }
        require_refs(
            {ref.artifact_id for r in self.requirements for ref in r.source_refs},
            allowed_requirement_sources,
            "JD/frame requirement sources",
        )
        if self.outcome_plan and self.outcome_plan.registration_artifact_id:
            require_refs(
                {self.outcome_plan.registration_artifact_id},
                artifacts,
                "registration artifact",
            )
        self._participant_references()
        if self.human_protocol:
            require_refs(
                {
                    self.human_protocol.guideline_artifact_id,
                    self.human_protocol.annotation_artifact_id,
                },
                artifacts,
                "human protocol artifacts",
            )

    def _participant_references(self) -> None:
        require_refs(
            {p.participant_id for p in self.participants},
            set(self.expected_participants),
            "participants",
        )
        units = {r.reflection_id: r for r in self.reflections}
        all_used: list[str] = []
        artifact_kinds = {a.artifact_id: a.kind for a in self.artifacts}
        for person in self.participants:
            require_refs(
                set(person.artifact_ids.values()),
                set(artifact_kinds),
                "outcome artifacts",
            )
            if any(
                artifact_kinds[ref] != "reflection"
                for ref in person.artifact_ids.values()
            ):
                raise ValueError(
                    "Participant outcomes must reference reflection artifacts"
                )
            unique(list(person.artifact_ids.values()), "participant phase artifacts")
            for condition in ("adaptive", "fixed"):
                for phase in ("pre", "post"):
                    refs = getattr(person, f"{condition}_{phase}")
                    require_refs(set(refs), set(units), "reflection units")
                    all_used.extend(refs)
                    for ref in refs:
                        unit = units[ref]
                        expected_artifact = person.artifact_ids.get(
                            cast(OutcomePhase, f"{condition}_{phase}")
                        )
                        if (
                            expected_artifact is not None
                            and unit.citation.artifact_id != expected_artifact
                        ):
                            raise ValueError(
                                "Reflection source and assigned artifact differ"
                            )
                        if (unit.participant_id, unit.condition, unit.phase) != (
                            person.participant_id,
                            condition,
                            phase,
                        ):
                            raise ValueError(
                                "Reflection has wrong participant, condition or phase"
                            )
        unique(all_used, "reflection assignments")
        if set(all_used) != set(units):
            raise ValueError("Reflection units must be assigned to participant phases")


class TrialResult(Record):
    case_id: str
    trial_index: int
    status: Status
    failed_assertions: list[str]
    missing_assertions: list[str]
    raw_hash: str | None


class Gate(Record):
    status: Status
    failed_assertions: list[str] = Field(default_factory=list)
    missing_assertions: list[str] = Field(default_factory=list)


class Report(Record):
    contract_hash: str
    dataset_hash: str
    versions: Versions
    provenance: str
    metrics: dict[str, Metric]
    diagnostics: dict[str, Metric]
    gates: dict[str, Gate]
    trials: list[TrialResult]
    failure_identities: list[str]
    participant_differences: dict[str, int]
    progression: str
