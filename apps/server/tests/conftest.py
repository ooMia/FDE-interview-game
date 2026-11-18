"""All server tests load example settings; developer dotenv is never read."""

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest
from dotenv import dotenv_values

from server.settings import Settings

EXAMPLE_ENV = Path(__file__).resolve().parents[1] / ".env.example"


@pytest.fixture(autouse=True)
def example_server_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, str | None]:
    monkeypatch.setattr("server.ollama_host._system_ipv4", lambda hostname: set())
    for key in list(os.environ):
        if key.startswith("FDE_") or key in {
            "GROQ_API_KEY",
            "LLM_PROVIDER",
            "LLM_MODEL",
        }:
            monkeypatch.delenv(key)
    # Redirect the settings source itself, not just individual values: a missing
    # example field must never silently fall back to the developer's .env.
    monkeypatch.setitem(Settings.model_config, "env_file", EXAMPLE_ENV)
    values = dotenv_values(EXAMPLE_ENV)
    for key, value in values.items():
        if value is not None:
            monkeypatch.setenv(key, value)
    return values


DISCLAIMER = (
    "페르소나·평가기준·가중치는 JD를 근거로 설계한 연습용 가정이며 "
    "실제 회사의 면접관이나 채점표를 재현하지 않습니다."
)


def _synthetic_profile() -> dict[str, Any]:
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


@pytest.fixture
def profile_tree(tmp_path: Path) -> Path:
    """Synthetic profiles and selection metadata; no researched JD content."""
    root = tmp_path / "content"
    for folder in ("catalog", "schemas", "profiles"):
        (root / folder).mkdir(parents=True)
    schema = (
        Path(__file__).resolve().parents[3]
        / "content/jd-research/schemas/mvp-catalog.schema.json"
    )
    shutil.copyfile(schema, root / "schemas/mvp-catalog.schema.json")
    for profile_id in ("sample-b", "sample-a", "reference-only"):
        data = _synthetic_profile()
        data["profile_id"] = profile_id
        (root / "profiles" / f"{profile_id}.json").write_text(
            json.dumps(data), encoding="utf-8"
        )
    catalog = {
        "schema_version": "1.0.0",
        "catalog_version": "1.0.0",
        "updated_on": "2026-01-01",
        "source_index": "synthetic-source.json",
        "research_document": "synthetic-research.md",
        "selection_policy": ["Synthetic selection"],
        "companies": [
            {
                "company_id": "sample-company",
                "requested_name": "Synthetic company",
                "search_url": "https://example.invalid/search",
                "status": "ready",
                "profile_ids": ["sample-b", "sample-a"],
                "excluded_jobs": [
                    {"profile_id": "excluded-only", "reason": "Synthetic exclusion"}
                ],
                "note": "Synthetic catalog",
            }
        ],
        "reference_profile_ids": ["reference-only"],
    }
    (root / "catalog/initial-mvp.json").write_text(
        json.dumps(catalog), encoding="utf-8"
    )
    return root
