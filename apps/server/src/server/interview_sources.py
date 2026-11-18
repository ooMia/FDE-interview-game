"""Generated source-ID contracts; original evidence remains server-owned.

Provider responses and their raw JSON are never rewritten. Only the domain view
resolves validated IDs to exact original source spans.
"""

import json
import re
from enum import Enum
from typing import Annotated, Any, cast

from fde_profile import JobProfile
from pydantic import AfterValidator, BaseModel, Field, create_model

from .ollama_types import Contract, Identifier

SOURCE_INSTRUCTION_V1 = (
    "\nSource reference protocol ids-v1: use only IDs from source_catalog. "
    "Questions require jd_ref and resume_ref. Decisions use answer_ref and "
    "basis_ids. Never reproduce or paraphrase a quote inside a reference field. "
    "The server resolves selected IDs to the original text.\n"
)
SOURCE_INSTRUCTION = SOURCE_INSTRUCTION_V1.replace("ids-v1", "ids-v2") + (
    "Reference IDs are internal. Address the applicant using the source text. "
    "Never include reference IDs in question text, intent, observation, "
    "unknowns or reason; use them only in reference fields.\n"
)

SOURCE_INSTRUCTION_BOUNDED = SOURCE_INSTRUCTION.replace("ids-v2", "ids-v3") + (
    "Decision basis_ids must contain 1 to 6 distinct IDs. "
    "Choose the most relevant sources; never repeat an ID.\n"
)


def _unique_basis_ids(values: list[Any]) -> list[Any]:
    if len(values) != len(set(values)):
        raise ValueError("Source IDs must be distinct")
    return values


def text_spans(text: str, prefix: str) -> dict[str, str]:
    spans: dict[str, str] = {}
    for line in re.finditer(r"[^\r\n]+", text):
        value = line.group()
        for offset in range(0, len(value), 400):
            part = value[offset : offset + 400]
            if part.strip():
                spans[f"{prefix}{len(spans) + 1}"] = part
    return spans


def source_catalog(
    profile: JobProfile, resume: str, answer: str = ""
) -> dict[str, dict[str, str]]:
    result = {
        f"jd:{item.id}": {"kind": "jd", "ref": item.id, "text": item.statement}
        for item in profile.evidence
    }
    result.update(
        {
            f"practice:{item.id}": {
                "kind": "practice",
                "ref": item.id,
                "text": item.name,
            }
            for item in profile.competencies
        }
    )
    result.update(
        {
            f"resume:{ident}": {"kind": "resume", "ref": text, "text": text}
            for ident, text in text_spans(resume, "R").items()
        }
    )
    result.update(
        {
            f"answer:{ident}": {"kind": "answer", "ref": text, "text": text}
            for ident, text in text_spans(answer, "A").items()
        }
    )
    return result


def model_sources(catalog: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """Transmit source text once per catalog entry; refs stay server-owned."""
    return {
        key: {"kind": item["kind"], "text": item["text"]}
        for key, item in catalog.items()
    }


def _enum(name: str, values: list[str]) -> type[Enum]:
    if not values:
        raise ValueError("Missing source references")
    return cast(
        type[Enum],
        Enum(name, {f"ID{i}": value for i, value in enumerate(values)}, type=str),
    )


def wire_model(
    catalog: dict[str, dict[str, str]],
    *,
    decision: bool,
    terminal: bool = False,
    replace_question: bool = False,
    bounded: bool = False,
) -> type[BaseModel]:
    jd = _enum("JDReference", [k for k, v in catalog.items() if v["kind"] == "jd"])
    resume = _enum(
        "ResumeReference", [k for k, v in catalog.items() if v["kind"] == "resume"]
    )
    question = create_model(
        "SourceQuestion",
        __base__=Contract,
        text=(Identifier, ...),
        intent=(Identifier, ...),
        jd_ref=(jd, ...),
        resume_ref=(resume, ...),
    )
    if not decision:
        return question
    answer = _enum(
        "AnswerReference", [k for k, v in catalog.items() if v["kind"] == "answer"]
    )
    basis = _enum(
        "BasisReference", [k for k, v in catalog.items() if v["kind"] != "answer"]
    )
    from typing import Literal

    references = (
        Annotated[
            list[basis],  # type: ignore[valid-type]
            Field(min_length=1, max_length=6, json_schema_extra={"uniqueItems": True}),
            AfterValidator(_unique_basis_ids),
        ]
        if bounded
        else Annotated[list[basis], Field(min_length=1)]  # type: ignore[valid-type]
    )
    next_question = question if replace_question else question | None
    return create_model(
        "SourceDecision",
        __base__=Contract,
        action=(Literal["confirm", "deepen", "transition"], ...),
        answer_ref=(answer, ...),
        observation=(Identifier, ...),
        unknowns=(str, ...),
        reason=(Identifier, ...),
        basis_ids=(cast(Any, references), ...),
        next_question=(type(None) if terminal else next_question, ...),
    )


def resolve_value(
    value: Any,
    catalog: dict[str, dict[str, str]],
    *,
    decision: bool,
    bounded: bool = False,
) -> Any:
    # Domain adapters predating ids-v1 still use literal references. They retain
    # the existing exact-source validators; live requests use the strict ID schema.
    if not isinstance(value, dict) or not ({"jd_ref", "answer_ref"} & value.keys()):
        return value
    parsed = (
        wire_model(catalog, decision=decision, bounded=bounded)
        .model_validate_json(json.dumps(value, ensure_ascii=False), strict=True)
        .model_dump(mode="json")
    )

    def basis(ident: str) -> dict[str, str]:
        source = catalog[ident]
        return {"kind": source["kind"], "ref": source["ref"]}

    def question(item: dict[str, Any]) -> dict[str, Any]:
        return {
            "text": item["text"],
            "intent": item["intent"],
            "bases": [basis(item["jd_ref"]), basis(item["resume_ref"])],
        }

    if not decision:
        return question(parsed)
    return {
        "action": parsed["action"],
        "observed_quote": catalog[parsed["answer_ref"]]["text"],
        "observation": parsed["observation"],
        "unknowns": parsed["unknowns"],
        "reason": parsed["reason"],
        "bases": [basis(i) for i in parsed["basis_ids"]],
        "next_question": question(parsed["next_question"])
        if parsed["next_question"]
        else None,
    }
