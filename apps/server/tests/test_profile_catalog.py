"""File loading uses synthetic content and fails without partial results."""

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from server.profile_catalog import ProfileCatalogError, load_profiles

pytestmark = pytest.mark.integration


def _catalog(root: Path) -> dict[str, Any]:
    return json.loads((root / "catalog/initial-mvp.json").read_text(encoding="utf-8"))


def _write_catalog(root: Path, data: dict[str, Any]) -> None:
    (root / "catalog/initial-mvp.json").write_text(json.dumps(data), encoding="utf-8")


def test_loads_only_selected_profiles_in_catalog_order(profile_tree: Path) -> None:
    profiles = load_profiles(profile_tree)
    assert [p.profile_id for p in profiles] == ["sample-b", "sample-a"]


def test_preserves_company_and_profile_order(profile_tree: Path) -> None:
    data = _catalog(profile_tree)
    second = deepcopy(data["companies"][0])
    second.update(company_id="second", profile_ids=["sample-a"], excluded_jobs=[])
    data["companies"][0]["profile_ids"] = ["sample-b"]
    data["companies"].append(second)
    _write_catalog(profile_tree, data)
    assert [p.profile_id for p in load_profiles(profile_tree)] == [
        "sample-b",
        "sample-a",
    ]


def test_empty_selection_is_valid(profile_tree: Path) -> None:
    data = _catalog(profile_tree)
    data["companies"][0].update(profile_ids=[], status="no_matching_role")
    _write_catalog(profile_tree, data)
    assert load_profiles(profile_tree) == []


@pytest.mark.parametrize(
    "path",
    [
        "catalog/initial-mvp.json",
        "schemas/mvp-catalog.schema.json",
        "profiles/sample-a.json",
    ],
)
@pytest.mark.parametrize("failure", ["missing", "json", "invalid", "encoding"])
def test_missing_or_invalid_catalog_fails(
    profile_tree: Path, path: str, failure: str
) -> None:
    target = profile_tree / path
    if failure == "missing":
        target.unlink()
    elif failure == "encoding":
        target.write_bytes(b"\xff")
    else:
        target.write_text("{" if failure == "json" else '{"type": 7}', encoding="utf-8")
    with pytest.raises(ProfileCatalogError) as error:
        load_profiles(profile_tree)
    assert str(profile_tree) not in str(error.value)


def test_one_invalid_selected_profile_rejects_entire_catalog(
    profile_tree: Path,
) -> None:
    path = profile_tree / "profiles/sample-a.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["competencies"][0]["weight"] = 90
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


@pytest.mark.parametrize(
    "failure",
    [
        "local-duplicate",
        "global-duplicate",
        "reference-overlap",
        "excluded-overlap",
        "reference-excluded-overlap",
        "excluded-duplicate",
        "reference-duplicate",
        "company-duplicate",
        "ready-empty",
        "selected-not-ready",
    ],
)
def test_duplicate_or_overlapping_selection_fails(
    profile_tree: Path, failure: str
) -> None:
    data = _catalog(profile_tree)
    company = data["companies"][0]
    if failure == "local-duplicate":
        company["profile_ids"].append("sample-b")
    elif failure in ("global-duplicate", "company-duplicate"):
        second = deepcopy(company)
        if failure == "global-duplicate":
            second["company_id"] = "second"
            second["excluded_jobs"] = []
        else:
            second.update(profile_ids=[], excluded_jobs=[], status="blocked")
        data["companies"].append(second)
    elif failure == "reference-overlap":
        data["reference_profile_ids"].append("sample-a")
    elif failure == "excluded-overlap":
        company["excluded_jobs"][0]["profile_id"] = "sample-a"
    elif failure == "reference-excluded-overlap":
        company["excluded_jobs"][0]["profile_id"] = "reference-only"
    elif failure == "excluded-duplicate":
        company["excluded_jobs"].append(deepcopy(company["excluded_jobs"][0]))
    elif failure == "reference-duplicate":
        data["reference_profile_ids"].append("reference-only")
    elif failure == "ready-empty":
        company["profile_ids"] = []
    else:
        company["status"] = "needs_review"
    _write_catalog(profile_tree, data)
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


def test_id_filename_mismatch_fails(profile_tree: Path) -> None:
    path = profile_tree / "profiles/sample-a.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["profile_id"] = "other-profile"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


@pytest.mark.parametrize(
    "target",
    [
        "selected",
        "reference",
        "excluded",
        "profile-symlink",
        "catalog-symlink",
        "schema-symlink",
    ],
)
def test_unsafe_id_and_escaping_symlink_fail(profile_tree: Path, target: str) -> None:
    if target.endswith("symlink"):
        relative = {
            "profile-symlink": "profiles/sample-a.json",
            "catalog-symlink": "catalog/initial-mvp.json",
            "schema-symlink": "schemas/mvp-catalog.schema.json",
        }[target]
        path = profile_tree / relative
        outside = profile_tree.parent / "outside.json"
        outside.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(outside)
    else:
        data = _catalog(profile_tree)
        if target == "selected":
            data["companies"][0]["profile_ids"][0] = "../outside"
        elif target == "reference":
            data["reference_profile_ids"][0] = "../outside"
        else:
            data["companies"][0]["excluded_jobs"][0]["profile_id"] = "../outside"
        _write_catalog(profile_tree, data)
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


def test_external_schema_reference_is_never_retrieved(profile_tree: Path) -> None:
    path = profile_tree / "schemas/mvp-catalog.schema.json"
    path.write_text(
        '{"$ref":"https://example.invalid/remote-schema"}', encoding="utf-8"
    )
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


def test_content_root_is_resolved_before_checking_boundaries(
    profile_tree: Path,
) -> None:
    unnormalized = profile_tree / ".." / profile_tree.name
    assert [p.profile_id for p in load_profiles(unnormalized)] == [
        "sample-b",
        "sample-a",
    ]


def test_symlink_loop_is_a_catalog_error(profile_tree: Path) -> None:
    path = profile_tree / "profiles/sample-a.json"
    path.unlink()
    path.symlink_to(path.name)
    with pytest.raises(ProfileCatalogError):
        load_profiles(profile_tree)


def test_programming_errors_are_not_hidden(
    profile_tree: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typing import Never

    from fde_profile import JobProfile

    def broken_validator(*args: Any, **kwargs: Any) -> Never:
        raise TypeError("synthetic programming error")

    monkeypatch.setattr(JobProfile, "model_validate_json", broken_validator)
    with pytest.raises(TypeError, match="synthetic programming error"):
        load_profiles(profile_tree)
