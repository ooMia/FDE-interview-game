"""Versioned, lossless request projections; original records remain untouched."""

from copy import deepcopy
from typing import Any, Literal

from .interview_sources import model_sources

ContextPolicy = Literal["full", "source_refs_v1"]
CONTEXT_INSTRUCTION = (
    "\nContext projection source_refs_v1: JD source_id and resume source_ids "
    "refer to exact source_catalog text. Resume gaps and tail preserve its "
    "original spacing; resume claims remain unverified. The full prior "
    "transcript and latest_answer are verbatim, not summaries. "
    "References do not mean evidence is missing.\n"
)


def context_instruction(policy: ContextPolicy) -> str:
    if policy not in {"full", "source_refs_v1"}:
        raise ValueError("Unknown interview context policy")
    return CONTEXT_INSTRUCTION if policy == "source_refs_v1" else ""


def _source(catalog: dict[str, Any], ident: Any, kind: str) -> str:
    item = catalog.get(ident) if isinstance(ident, str) else None
    if (
        not isinstance(item, dict)
        or set(item) != {"kind", "text"}
        or item["kind"] != kind
        or not isinstance(item["text"], str)
        or not item["text"]
    ):
        raise ValueError("Invalid compact source reference")
    return item["text"]


def _resume_projection(text: str, catalog: dict[str, Any]) -> dict[str, Any]:
    ids = [key for key, value in catalog.items() if value["kind"] == "resume"]
    gaps, cursor = [], 0
    for ident in ids:
        span = _source(catalog, ident, "resume")
        start = text.find(span, cursor)
        if start < 0 or text[cursor:start].strip():
            raise ValueError("Resume sources do not cover the original input")
        gaps.append(text[cursor:start])
        cursor = start + len(span)
    if not ids or text[cursor:].strip():
        raise ValueError("Resume sources do not cover the original input")
    return {
        "claims_verified": False,
        "source_ids": ids,
        "gaps": gaps,
        "tail": text[cursor:],
    }


def project_context(
    full_context: dict[str, Any],
    catalog: dict[str, dict[str, str]],
    policy: ContextPolicy = "full",
) -> dict[str, Any]:
    """Remove only duplicate JD/resume text; keep every prior answer intact."""
    context_instruction(policy)  # Reject unknown policies before projecting.
    result = deepcopy(full_context)
    if "source_catalog" in result or "context_policy" in result:
        raise ValueError("Context has already been projected")
    sources = model_sources(catalog)
    result["source_catalog"] = sources
    if policy == "full":
        return result
    for item in result["jd"]["evidence"]:
        ident = f"jd:{item['id']}"
        if _source(sources, ident, "jd") != item.pop("statement"):
            raise ValueError("JD sources differ from the original evidence")
        item["source_id"] = ident
    result["resume_unverified"] = _resume_projection(
        result["resume_unverified"], sources
    )
    result["context_policy"] = "source_refs_v1"
    return result


def _resume_text(value: Any, catalog: dict[str, Any]) -> str:
    if (
        not isinstance(value, dict)
        or set(value) != {"claims_verified", "source_ids", "gaps", "tail"}
        or value["claims_verified"] is not False
        or not isinstance(value["source_ids"], list)
        or not value["source_ids"]
        or not isinstance(value["gaps"], list)
        or len(value["source_ids"]) != len(value["gaps"])
        or not isinstance(value["tail"], str)
        or value["tail"].strip()
    ):
        raise ValueError("Invalid compact resume representation")
    parts = []
    for ident, gap in zip(value["source_ids"], value["gaps"], strict=True):
        if not isinstance(gap, str) or gap.strip():
            raise ValueError("Invalid compact resume spacing")
        parts.append(gap + _source(catalog, ident, "resume"))
    return "".join(parts) + value["tail"]


def expand_source_refs(projected: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct the full projection for deterministic fidelity verification."""
    result = deepcopy(projected)
    if result.pop("context_policy", None) != "source_refs_v1":
        raise ValueError("Invalid compact context policy")
    catalog = result["source_catalog"]
    for item in result["jd"]["evidence"]:
        ident = item.pop("source_id")
        if ident != f"jd:{item['id']}":
            raise ValueError("JD source does not identify its evidence")
        item["statement"] = _source(catalog, ident, "jd")
    result["resume_unverified"] = _resume_text(result["resume_unverified"], catalog)
    return result
