"""Local-only schema checks and structured experiment output conversion."""

from copy import deepcopy

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from pydantic import ConfigDict, JsonValue, RootModel
from referencing import Registry
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012

from .ollama_types import (
    ExperimentRequest,
    ExperimentResult,
    GenerationMetrics,
    parse_structured_response,
)


class InvalidExperimentSchema(ValueError):
    """The caller's schema cannot safely be used for an experiment."""


class JsonDocument(RootModel[JsonValue]):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)


class JsonObject(RootModel[dict[str, JsonValue]]):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)


def validate_experiment_schema(schema: dict[str, JsonValue]) -> None:
    """Accept Draft 2020-12 with locally resolvable refs; never retrieve resources.

    Walk actual subschemas, not arbitrary JSON annotations such as examples/const.
    Registry has no retrieval callback, including during subsequent validation.
    """
    try:
        Draft202012Validator.check_schema(schema)
        resource = DRAFT202012.create_resource(schema)
        registry = Registry().with_resource("", resource)
        pending = [(resource, registry.resolver_with_root(resource))]
        visited: set[int] = set()
        while pending:
            current, resolver = pending.pop()
            contents = current.contents
            if id(contents) in visited:
                continue
            visited.add(id(contents))
            if not isinstance(contents, dict):
                continue
            dialect = contents.get("$schema")
            if dialect is not None and dialect not in (
                "https://json-schema.org/draft/2020-12/schema",
                "https://json-schema.org/draft/2020-12/schema#",
            ):
                raise ValueError("Unsupported schema dialect")
            for keyword in ("$ref", "$dynamicRef"):
                ref = contents.get(keyword)
                if ref is not None:
                    if not isinstance(ref, str):
                        raise ValueError("References must be strings")
                    resolved = resolver.lookup(ref)
                    target = resolved.contents
                    if not isinstance(target, (dict, bool)):
                        raise ValueError("Reference must resolve to a schema")
                    Draft202012Validator.check_schema(target)
                    pending.append(
                        (DRAFT202012.create_resource(target), resolved.resolver)
                    )
            for child in current.subresources():
                pending.append((child, resolver.in_subresource(child)))
    except (SchemaError, Unresolvable, ValueError, RecursionError) as exc:
        # Schema-library exceptions must not expose user content in HTTP errors.
        raise InvalidExperimentSchema("Invalid or unsupported JSON Schema.") from exc


def without_thinking(value: JsonValue) -> JsonValue:
    if isinstance(value, dict):
        return {
            key: without_thinking(item)
            for key, item in value.items()
            if key != "thinking"
        }
    if isinstance(value, list):
        return [without_thinking(item) for item in value]
    return value


def parse_experiment_response(
    payload: dict[str, object], body: ExperimentRequest
) -> ExperimentResult:
    """Validate original wire data and dynamic JSON before building a UI result."""
    original = JsonObject.model_validate(payload).root
    parsed = parse_structured_response(original, JsonDocument)
    value = parsed.value.root
    Draft202012Validator(body.request.format, registry=Registry()).validate(value)
    raw = deepcopy(original)
    if not body.expose_thinking:
        raw = JsonObject.model_validate(without_thinking(raw)).root
    metrics = GenerationMetrics.model_validate(
        {
            key: original[key]
            for key in GenerationMetrics.model_fields
            if key in original
        }
    )
    return ExperimentResult(
        request_id=body.request_id,
        value=value,
        content=parsed.raw.message.content or "",
        thinking=parsed.raw.message.thinking if body.expose_thinking else None,
        raw_response=raw,
        metrics=metrics,
    )
