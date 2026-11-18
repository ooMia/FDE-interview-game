"""Exercise the public schema against real profiles and invalid authoring input."""

import json
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

import fde_profile
import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
PROFILES = sorted((ROOT / "profiles").glob("*.json"))

pytestmark = pytest.mark.unit


def model() -> type[fde_profile.JobProfile]:
    result = getattr(fde_profile, "JobProfile", None)
    assert result is not None, "Python JobProfile schema has not been implemented"
    return result


@pytest.fixture
def payload() -> dict:
    return json.loads((ROOT / "profiles/wanted-375402.json").read_text())


def set_at(payload: dict, path: tuple, value: Any) -> None:
    current = payload
    for key in path[:-1]:
        current = current[key]
    current[path[-1]] = value


@pytest.mark.parametrize("path", PROFILES, ids=lambda path: path.stem)
def test_existing_profile_round_trips_without_changing_source_values(
    path: Path,
) -> None:
    raw = path.read_text()
    profile = model().model_validate_json(raw)
    assert profile.model_dump(mode="json") == json.loads(raw)
    assert isinstance(profile.source.accessed_on, date)
    assert profile.competencies[0].anchors.zero


def test_python_dict_and_json_accept_the_same_iso_date(payload: dict) -> None:
    instance = model().model_validate(payload)
    assert instance.source.accessed_on == date(2026, 11, 7)
    assert instance.model_dump(mode="json") == payload


def test_mutated_model_is_revalidated_at_the_public_boundary(payload: dict) -> None:
    instance = model().model_validate(payload)
    instance.competencies[0].weight = True
    instance.competencies[1].weight = 59
    with pytest.raises(ValidationError):
        model().model_validate(instance)


@pytest.mark.parametrize(
    "path,value",
    [
        (("source", "origin"), "unknown"),
        (("source", "url"), None),
        (("source", "url"), "ftp://example.com/job"),
        (("source", "url"), "https://"),
        (("source", "accessed_on"), "2026-02-30"),
        (("source", "accessed_on"), "20261107"),
        (("source", "accessed_on"), "2026-11-07T00:00:00"),
        (("source", "accessed_on"), datetime(2026, 11, 7)),
        (("job", "company"), "  \n"),
        (("evidence", 0, "kind"), "nice_to_have"),
        (("competencies", 0, "priority"), "optional"),
        (("competencies", 0, "weight"), "30"),
        (("competencies", 0, "weight"), 30.0),
        (("competencies", 0, "weight"), 0),
        (("competencies", 0, "weight"), 101),
        (("competencies", 0, "anchors", "2"), 2),
        (("persona", "fictional"), False),
        (("persona", "fictional"), 1),
        (("sample_questions", 0, "type"), "clarification"),
        (("schema_version",), "2.0.0"),
    ],
    ids=lambda value: str(value),
)
def test_invalid_field_has_a_validation_error(
    payload: dict, path: tuple, value: Any
) -> None:
    set_at(payload, path, value)
    with pytest.raises(ValidationError):
        model().model_validate(payload)


def test_boolean_is_not_an_integer_weight_even_when_total_would_be_100(
    payload: dict,
) -> None:
    payload["competencies"][0]["weight"] = True
    payload["competencies"][1]["weight"] = 59
    with pytest.raises(ValidationError) as error:
        model().model_validate(payload)
    assert ("competencies", 0, "weight") in {
        item["loc"] for item in error.value.errors()
    }


@pytest.mark.parametrize(
    "path", [(), ("source",), ("job",), ("evidence", 0), ("persona",)]
)
def test_extra_fields_are_rejected_at_each_nested_level(
    payload: dict, path: tuple
) -> None:
    target = payload
    for key in path:
        target = target[key]
    target["unknown_field"] = "not in contract"
    with pytest.raises(ValidationError):
        model().model_validate(payload)


@pytest.mark.parametrize("key", ["company", "title", "application_status"])
def test_nullable_job_fields_still_must_be_present(payload: dict, key: str) -> None:
    del payload["job"][key]
    with pytest.raises(ValidationError):
        model().model_validate(payload)


def test_pasted_jd_can_preserve_missing_company_title_and_urls(payload: dict) -> None:
    payload["source"].update(
        origin="pasted_text", url=None, discovery_url=None, research_document=None
    )
    for item in payload["evidence"]:
        item["research_anchor"] = None
    payload["job"].update(
        company=None, title=None, application_status=None, seniority=[], location=[]
    )
    assert model().model_validate(payload).model_dump(mode="json") == payload


@pytest.mark.parametrize(
    "label,change",
    [
        ("total must equal 100", lambda p: p["competencies"][0].update(weight=29)),
        (
            "one essential competency",
            lambda p: [c.update(priority="supporting") for c in p["competencies"]],
        ),
        (
            "unique evidence IDs",
            lambda p: p["evidence"].append(deepcopy(p["evidence"][0])),
        ),
        (
            "unique competency IDs",
            lambda p: p["competencies"][1].update(id=p["competencies"][0]["id"]),
        ),
        (
            "unique question IDs",
            lambda p: p["sample_questions"][1].update(
                id=p["sample_questions"][0]["id"]
            ),
        ),
        (
            "role goal evidence exists",
            lambda p: p["role_goals"][0].update(evidence_refs=["E99"]),
        ),
        (
            "competency evidence exists",
            lambda p: p["competencies"][0].update(evidence_refs=["E99"]),
        ),
        (
            "persona evidence exists",
            lambda p: p["persona"].update(evidence_refs=["E99"]),
        ),
        (
            "question evidence exists",
            lambda p: p["sample_questions"][0].update(evidence_refs=["E99"]),
        ),
        (
            "question competency exists",
            lambda p: p["sample_questions"][0].update(competency_ids=["unknown"]),
        ),
        (
            "priorities cover all competencies",
            lambda p: p["persona"]["priority_competency_ids"].pop(),
        ),
        (
            "priorities have no duplicates",
            lambda p: p["persona"]["priority_competency_ids"].append(
                p["persona"]["priority_competency_ids"][0]
            ),
        ),
        (
            "evidence refs have no duplicates",
            lambda p: p["role_goals"][0].update(evidence_refs=["E01", "E01"]),
        ),
        (
            "signals have no duplicates",
            lambda p: p["competencies"][0].update(
                observable_signals=["signal", "signal"]
            ),
        ),
        (
            "all score anchors required",
            lambda p: p["competencies"][0]["anchors"].pop("4"),
        ),
        (
            "extra score anchor forbidden",
            lambda p: p["competencies"][0]["anchors"].update({"5": "invalid"}),
        ),
        (
            "research document requires anchors",
            lambda p: p["evidence"][0].update(research_anchor=None),
        ),
        (
            "anchor requires document",
            lambda p: p["source"].update(research_document=None),
        ),
    ],
    ids=lambda value: value if isinstance(value, str) else None,
)
def test_cross_field_invariants_are_enforced(
    payload: dict, label: str, change: Callable[[dict], None]
) -> None:
    change(payload)
    with pytest.raises(ValidationError):
        model().model_validate(payload)


def test_discrepancy_is_a_typed_record_with_at_least_two_observations() -> None:
    payload = json.loads((ROOT / "profiles/wanted-392765.json").read_text())
    profile = model().model_validate(payload)
    assert profile.job.discrepancies[0].field == "seniority"
    assert profile.job.discrepancies[0].handling == "preserve_without_resolution"
    payload["job"]["discrepancies"][0]["observations"].pop()
    with pytest.raises(ValidationError):
        model().model_validate(payload)
