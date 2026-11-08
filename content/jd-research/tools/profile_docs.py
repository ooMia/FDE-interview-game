"""Render and audit JD profile documents; does not run an interview/model."""

import argparse
import json
import sys

from fde_profile import JobProfile
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError, ValidationError
from pydantic import ValidationError as ProfileValidationError

from profile_authoring.io import ROOT, SCHEMA, CATALOG, load_json
from profile_authoring.render import render, render_catalog
from profile_authoring.validation import validate_profile, validate_catalog, check_links


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["schema", "render", "check"])
    args = parser.parse_args()
    expected_schema = JobProfile.model_json_schema()
    if args.command == "schema":
        SCHEMA.write_text(
            json.dumps(expected_schema, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print("OK exported job-profile JSON Schema from Python JobProfile")
        return 0
    schema = load_json(SCHEMA)
    if schema != expected_schema:
        raise ValueError(
            "job-profile JSON schema is stale; run uv run tools/profile_docs.py schema"
        )
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    paths = sorted((ROOT / "profiles").glob("*.json"))
    if not paths:
        raise ValueError("no profile JSON files found")
    profiles = {}
    for path in paths:
        profile = load_json(path)
        validate_profile(profile, validator)
        if profile["profile_id"] != path.stem:
            raise ValueError(f"profile ID must match filename: {path.name}")
        profiles[profile["profile_id"]] = profile
        expected = render(profile)
        output = path.with_suffix(".md")
        if args.command == "render":
            output.write_text(expected, encoding="utf-8")
        elif not output.is_file() or output.read_text(encoding="utf-8") != expected:
            raise ValueError(f"generated Markdown is missing or stale: {output.name}")
        print(
            f"OK {profile['profile_id']}: {len(profile['evidence'])} evidence / {len(profile['competencies'])} competencies / {len(profile['sample_questions'])} regular question examples"
        )
    if CATALOG.is_file():
        catalog, indexed = validate_catalog(profiles)
        expected = render_catalog(catalog, indexed, profiles)
        output = ROOT / "docs/mvp-cohort.md"
        if args.command == "render":
            output.write_text(expected, encoding="utf-8")
        elif not output.is_file() or output.read_text(encoding="utf-8") != expected:
            raise ValueError("MVP catalog Markdown is missing or stale")
        print(
            f"OK MVP catalog: {len(catalog['companies'])} companies / {sum(len(row['profile_ids']) for row in catalog['companies'])} selected profiles / {len(catalog['reference_profile_ids'])} reference-only profiles"
        )
    if args.command == "check":
        print(
            f"OK {len(paths)} profiles; JSON Schema + references + weights + generated Markdown; {check_links()} local links"
        )
    return 0



if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        OSError,
        SchemaError,
        ValidationError,
        ProfileValidationError,
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
