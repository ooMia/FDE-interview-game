"""Profile evidence, local links, and MVP catalog integrity."""

import re
from urllib.parse import unquote, urlsplit

from fde_profile import JobProfile
from jsonschema import Draft202012Validator, FormatChecker

from .io import ROOT, CATALOG, load_json, project_file


def validate_profile(profile: dict, validator: Draft202012Validator) -> None:
    validator.validate(profile)
    JobProfile.model_validate(profile)
    source = profile["source"]
    document = source["research_document"]
    report = project_file(document).read_text(encoding="utf-8") if document else None
    for row in profile["evidence"]:
        anchor = row["research_anchor"]
        if report is not None:
            match = re.search(rf"<a\s+id=[\"\']{re.escape(anchor)}[\"\'][^>]*>", report)
            if not match:
                raise ValueError(f"missing research anchor: {anchor}")
            excerpt = re.split(r"<a\s+id=", report[match.end() :], maxsplit=1)[0]
            if row["statement"] not in excerpt:
                raise ValueError(
                    f"{row['id']}: statement differs from research document"
                )



def check_links() -> int:
    count = 0
    for path in sorted(ROOT.rglob("*.md")):
        if any(
            part in {"graft", ".git", "node_modules", ".venv"}
            for part in path.relative_to(ROOT).parts
        ):
            continue
        content = path.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", content):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            linked = (
                (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
            )
            if not linked.is_file():
                raise ValueError(
                    f"{path.relative_to(ROOT)}: missing local link {target}"
                )
            if parsed.fragment:
                linked_text = linked.read_text(encoding="utf-8")
                if not re.search(
                    rf"id=[\"\']{re.escape(parsed.fragment)}[\"\']", linked_text
                ):
                    raise ValueError(
                        f"{path.relative_to(ROOT)}: missing explicit anchor {target}"
                    )
            count += 1
    return count



def validate_candidate_partition(
    included: set[str], excluded: set[str], excluded_jobs: list[dict], jobs: dict
) -> None:
    """Each researched candidate must be selected or excluded exactly once."""
    if (
        len(excluded) != len(excluded_jobs)
        or included & excluded
        or included | excluded != set(jobs)
    ):
        raise ValueError(
            "every discovered candidate must be explicitly selected or excluded once"
        )


def validate_catalog(profiles: dict[str, dict]) -> tuple[dict, dict]:
    catalog = load_json(CATALOG)
    schema = load_json(ROOT / "schemas/mvp-catalog.schema.json")
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(catalog)
    index = load_json(project_file(catalog["source_index"]))
    indexed = {row["company_id"]: row for row in index["companies"]}
    companies = catalog["companies"]
    if len(indexed) != len(index["companies"]) or len(
        {row["company_id"] for row in companies}
    ) != len(companies):
        raise ValueError("duplicate company in MVP source index/catalog")
    if set(indexed) != {row["company_id"] for row in companies}:
        raise ValueError("MVP catalog must retain every researched target company")
    selected = set()
    for company in companies:
        source = indexed[company["company_id"]]
        if (company["requested_name"], company["search_url"]) != (
            source["requested_name"],
            source["search_url"],
        ):
            raise ValueError("MVP company/search differs from source index")
        jobs = {row["profile_id"]: row for row in source["jobs"]}
        if len(jobs) != len(source["jobs"]):
            raise ValueError("duplicate source job ID")
        included = set(company["profile_ids"])
        excluded = {row["profile_id"] for row in company["excluded_jobs"]}
        validate_candidate_partition(included, excluded, company["excluded_jobs"], jobs)
        if bool(included) != (company["status"] == "ready"):
            raise ValueError("MVP ready status must match selected profiles")
        if selected & included:
            raise ValueError("same MVP profile assigned to multiple companies")
        selected |= included
        for profile_id in included:
            if profile_id not in profiles:
                raise ValueError(f"MVP profile is missing: {profile_id}")
            profile, job = profiles[profile_id], jobs[profile_id]
            if job["role_match"] != "explicit_fde":
                raise ValueError(
                    f"initial engineer MVP excludes adjacent-only roles: {profile_id}"
                )
            if (
                profile["job"] != job["job"]
                or profile["evidence"] != job["evidence"]
                or profile["source"] != job["source"]
            ):
                raise ValueError(
                    f"MVP profile facts differ from source index: {profile_id}"
                )
            if job["source"]["research_document"] != catalog["research_document"]:
                raise ValueError("MVP evidence document differs from catalog")
    references = set(catalog["reference_profile_ids"])
    if selected & references or not references.issubset(profiles):
        raise ValueError("reference profiles must exist and stay outside initial MVP")
    return catalog, indexed

