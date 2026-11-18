"""Check the exported contract through its file-authoring CLI."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.integration


@pytest.fixture
def project(tmp_path: Path) -> Path:
    # Preserve the monorepo relationship: the content workspace validates links
    # into its separately installed contract library.
    target = tmp_path / "content" / "jd-research"
    target.parent.mkdir(parents=True, exist_ok=True)
    ignored = shutil.ignore_patterns(
        "graft", ".git", ".venv", "__pycache__", ".pytest_cache", "dist"
    )
    shutil.copytree(ROOT, target, ignore=ignored)
    library = tmp_path / "packages" / "fde-profile"
    library.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        ROOT.parents[1] / "packages" / "fde-profile", library, ignore=ignored
    )
    return target


def cli(project: Path, command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(project / "tools/profile_docs.py"), command],
        check=False,
        text=True,
        capture_output=True,
        cwd=project,
    )


def test_schema_command_exports_contract_and_existing_documents_still_validate(
    project: Path,
) -> None:
    exported = cli(project, "schema")
    assert exported.returncode == 0, exported.stderr
    schema = json.loads((project / "schemas/job-profile.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    Draft202012Validator.check_schema(schema)
    for path in (project / "profiles").glob("*.json"):
        validator.validate(json.loads(path.read_text()))
    invalid = json.loads((project / "profiles/wanted-375402.json").read_text())
    invalid["source"]["url"] = None
    assert not validator.is_valid(invalid)
    invalid = json.loads((project / "profiles/wanted-375402.json").read_text())
    del invalid["competencies"][0]["anchors"]["4"]
    assert not validator.is_valid(invalid)
    checked = cli(project, "check")
    assert checked.returncode == 0, checked.stderr


def test_check_rejects_a_hand_edited_schema_instead_of_using_stale_rules(
    project: Path,
) -> None:
    result = cli(project, "schema")
    assert result.returncode == 0, result.stderr
    path = project / "schemas/job-profile.schema.json"
    changed = json.loads(path.read_text())
    changed["title"] = "hand-edited schema"
    path.write_text(json.dumps(changed))
    result = cli(project, "check")
    assert result.returncode != 0
    assert "schema" in result.stderr.lower() and "stale" in result.stderr.lower()
