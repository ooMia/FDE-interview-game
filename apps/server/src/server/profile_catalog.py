"""Load selected JD profiles from local files without an HTTP dependency."""

import json
import re
from pathlib import Path
from typing import Any

from fde_profile import JobProfile
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError
from jsonschema.exceptions import ValidationError as SchemaValidationError
from pydantic import ValidationError
from referencing import Registry
from referencing.exceptions import Unresolvable


class ProfileCatalogError(Exception):
    """Invalid or unavailable profile content, safe to describe to a consumer."""


def _resolve_path(path: Path) -> Path:
    try:
        return path.resolve()
    except RuntimeError as exc:
        # Path.resolve on Python 3.12 reports symlink loops as RuntimeError.
        raise ProfileCatalogError("Profile content path cannot be resolved") from exc


def _content_path(root: Path, relative: str) -> Path:
    path = _resolve_path(root / relative)
    if not path.is_relative_to(root):
        raise ProfileCatalogError("Profile content path escapes its directory")
    return path


def _read_json(root: Path, relative: str) -> Any:
    return json.loads(_content_path(root, relative).read_text(encoding="utf-8"))


def _selected_ids(catalog: dict[str, Any]) -> list[str]:
    selected: list[str] = []
    seen_ids: set[str] = set()
    company_ids: set[str] = set()
    for company in catalog["companies"]:
        if company["company_id"] in company_ids:
            raise ProfileCatalogError("Catalog contains duplicate companies")
        company_ids.add(company["company_id"])
        if bool(company["profile_ids"]) != (company["status"] == "ready"):
            raise ProfileCatalogError("Catalog ready status differs from selection")
        selected.extend(company["profile_ids"])
    all_ids = [
        *selected,
        *catalog["reference_profile_ids"],
        *(
            job["profile_id"]
            for company in catalog["companies"]
            for job in company["excluded_jobs"]
        ),
    ]
    for profile_id in all_ids:
        if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", profile_id) is None:
            raise ProfileCatalogError("Catalog contains an unsafe profile ID")
        if profile_id in seen_ids:
            raise ProfileCatalogError("Catalog profile IDs duplicate or overlap")
        seen_ids.add(profile_id)
    return selected


def load_profiles(
    content_dir: Path, *, include_references: bool = False
) -> list[JobProfile]:
    """Validate the whole selection before returning profiles in catalog order.

    Only explicitly cataloged JSON files are read. References are opt-in.
    Registry has no retrieval callback, so
    catalog schema references can never trigger remote or filesystem retrieval.
    """
    try:
        root = _resolve_path(content_dir)
        schema = _read_json(root, "schemas/mvp-catalog.schema.json")
        catalog = _read_json(root, "catalog/initial-mvp.json")
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(
            schema, format_checker=FormatChecker(), registry=Registry()
        ).validate(catalog)
        profiles: list[JobProfile] = []
        profile_ids = _selected_ids(catalog)
        if include_references:
            profile_ids.extend(catalog["reference_profile_ids"])
        for profile_id in profile_ids:
            path = _content_path(root, f"profiles/{profile_id}.json")
            profile = JobProfile.model_validate_json(path.read_text(encoding="utf-8"))
            if profile.profile_id != profile_id:
                raise ProfileCatalogError("Profile ID differs from its filename")
            profiles.append(profile)
        return profiles
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        SchemaError,
        SchemaValidationError,
        Unresolvable,
        ValidationError,
    ) as exc:
        raise ProfileCatalogError("Profile content is unavailable or invalid") from exc
