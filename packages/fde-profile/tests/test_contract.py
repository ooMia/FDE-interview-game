"""Contract tests with synthetic inputs, independent of a JD catalog."""

from copy import deepcopy

import pytest
from fde_profile import JobProfile
from pydantic import ValidationError

DISCLAIMER = (
    "페르소나·평가기준·가중치는 JD를 근거로 설계한 연습용 가정이며 "
    "실제 회사의 면접관이나 채점표를 재현하지 않습니다."
)


@pytest.fixture
def profile_data() -> dict:
    return {
        "profile_id": "synthetic-job",
        "source": {
            "origin": "pasted_text",
            "url": None,
            "discovery_url": None,
            "accessed_on": "2026-01-01",
            "research_document": None,
            "notes": [],
        },
        "job": {
            "company": None,
            "title": None,
            "seniority": [],
            "location": [],
            "application_status": None,
            "discrepancies": [],
        },
        "evidence": [
            {
                "id": "E01",
                "kind": "responsibility",
                "source_section": "Responsibilities",
                "statement": "Integrate a service",
                "research_anchor": None,
            }
        ],
        "schema_version": "1.0.0",
        "profile_version": "1.0.0",
        "disclaimer": DISCLAIMER,
        "role_goals": [{"statement": "Integrate services", "evidence_refs": ["E01"]}],
        "competencies": [
            {
                "id": "integration",
                "name": "System integration",
                "priority": "essential",
                "weight": 100,
                "rationale": "Derived from the stated responsibility",
                "evidence_refs": ["E01"],
                "observable_signals": ["Defines an interface", "Verifies the behavior"],
                "anchors": {
                    str(n): f"Observed behavior at level {n}" for n in range(5)
                },
            }
        ],
        "persona": {
            "persona_id": "synthetic-interviewer",
            "fictional": True,
            "role": "Practice interviewer",
            "objective": "Examine integration reasoning",
            "tone": ["neutral"],
            "questioning_style": ["Ask for examples", "Ask for verification"],
            "priority_competency_ids": ["integration"],
            "reactions": {
                "interest": "When details are clear",
                "doubt": "When assumptions are hidden",
                "concern": "When testing is absent",
            },
            "clarification_style": "Ask what was observed",
            "evidence_refs": ["E01"],
        },
        "sample_questions": [
            {
                "id": "Q01",
                "type": "regular",
                "prompt": "Describe the integration",
                "observe": "Interface reasoning",
                "competency_ids": ["integration"],
                "evidence_refs": ["E01"],
            }
        ],
        "design_notes": ["Synthetic example", "Not a hiring assessment"],
    }


def test_roundtrip_is_independent_of_research_files(profile_data: dict) -> None:
    instance = JobProfile.model_validate(profile_data)
    assert instance.model_dump(mode="json") == profile_data
    assert JobProfile.model_validate_json(instance.model_dump_json()) == instance


def test_json_schema_exposes_existing_contract(profile_data: dict) -> None:
    schema = JobProfile.model_json_schema()
    assert "source" in schema["properties"]
    assert "competencies" in schema["properties"]
    assert JobProfile.model_validate(profile_data).schema_version == "1.0.0"


@pytest.mark.parametrize(
    "field,value",
    [
        ("schema_version", "2.0.0"),
        ("disclaimer", "This is the actual interviewer's scorecard"),
    ],
)
def test_invalid_contract_metadata_is_rejected(
    profile_data: dict, field: str, value: str
) -> None:
    modified = deepcopy(profile_data)
    modified[field] = value
    with pytest.raises(ValidationError):
        JobProfile.model_validate(modified)


def test_weights_must_sum_to_100(profile_data: dict) -> None:
    profile_data["competencies"][0]["weight"] = 90
    with pytest.raises(ValidationError, match="weights must sum to 100"):
        JobProfile.model_validate(profile_data)


def test_evidence_refs_must_exist(profile_data: dict) -> None:
    profile_data["role_goals"][0]["evidence_refs"] = ["E99"]
    with pytest.raises(ValidationError, match="unknown evidence reference"):
        JobProfile.model_validate(profile_data)


def test_fictional_persona_cannot_be_claimed_real(profile_data: dict) -> None:
    profile_data["persona"]["fictional"] = False
    with pytest.raises(ValidationError):
        JobProfile.model_validate(profile_data)


def test_research_file_and_anchor_are_required_together(profile_data: dict) -> None:
    profile_data["source"]["research_document"] = "research/example.md"
    with pytest.raises(ValidationError, match="research document and anchor"):
        JobProfile.model_validate(profile_data)
