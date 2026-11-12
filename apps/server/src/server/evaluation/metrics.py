"""Deterministic arithmetic. Undefined quantities stay null."""

from math import ceil, sqrt
from random import Random
from statistics import mean

from .models import Citation, Metric


def ratio(n: int, d: int, *, missing: int = 0) -> Metric:
    if not 0 <= n <= d or missing < 0:
        raise ValueError("Invalid ratio counts")
    ci = None
    if d:
        p, z = n / d, 1.96
        div = 1 + z * z / d
        center = (p + z * z / (2 * d)) / div
        margin = z * sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / div
        ci = (center - margin, center + margin)
    return Metric(
        value=n / d if d else None,
        numerator=n,
        denominator=d,
        eligible_count=d,
        missing_count=missing,
        ci95=ci,
    )


def span_valid(citation: Citation, sources: dict[str, str]) -> bool:
    source = sources.get(citation.artifact_id)
    return (
        source is not None
        and bool(citation.quote.strip())
        and 0 <= citation.start < citation.end <= len(source)
        and source[citation.start : citation.end] == citation.quote
    )


def decisions(rows: list[tuple[bool | None, bool]]) -> dict[str, Metric]:
    eligible = [(gold, actual) for gold, actual in rows if gold is not None]
    tp = sum(g is True and a for g, a in eligible)
    fp = sum(g is False and a for g, a in eligible)
    fn = sum(g is True and not a for g, a in eligible)
    tn = sum(g is False and not a for g, a in eligible)
    missing = len(rows) - len(eligible)
    precision = ratio(tp, tp + fp, missing=missing)
    recall = ratio(tp, tp + fn, missing=missing)
    specificity = ratio(tn, tn + fp, missing=missing)
    balanced = None
    if recall.value is not None and specificity.value is not None:
        balanced = (recall.value + specificity.value) / 2
    return {
        "M05": precision,
        "M06": recall,
        "M07": specificity,
        "M08": Metric(
            value=balanced,
            numerator=None,
            denominator=len(eligible),
            eligible_count=len(eligible),
            missing_count=missing,
            dependencies=["M06", "M07"],
        ),
    }


def evidence_gain(
    required: set[str], before: set[str], after: set[str], followups: int
) -> tuple[Metric, Metric]:
    if not before <= after <= required or followups < 0:
        raise ValueError("Evidence must be cumulative and reference known criteria")
    gained = len(after - before)
    gain = ratio(gained, len(required - before))
    efficiency = Metric(
        value=gained / followups if followups else None,
        numerator=gained,
        denominator=followups,
        eligible_count=followups,
    )
    return gain, efficiency


def agreement(rows: list[tuple[bool, bool]]) -> tuple[Metric, Metric]:
    total = len(rows)
    raw = ratio(sum(a == b for a, b in rows), total)
    expected = None
    if total:
        pa = sum(a for a, _ in rows) / total
        pb = sum(b for _, b in rows) / total
        expected = pa * pb + (1 - pa) * (1 - pb)
    kappa = None
    if expected is not None and expected < 1 and raw.value is not None:
        kappa = (raw.value - expected) / (1 - expected)
    return raw, Metric(
        value=kappa,
        numerator=None,
        denominator=total,
        eligible_count=total,
        dependencies=["human_rater_pairs"],
    )


def treatment_effect(differences: list[int]) -> Metric:
    size = len(differences)
    value = mean(differences) if size else None
    ci = None
    if size >= 2:
        rng = Random(0)
        samples = sorted(mean(rng.choices(differences, k=size)) for _ in range(10000))
        ci = (samples[ceil(0.025 * 10000) - 1], samples[ceil(0.975 * 10000) - 1])
    return Metric(
        value=value,
        numerator=sum(differences),
        denominator=size,
        eligible_count=size,
        ci95=ci,
        dependencies=["M17", "paired_pre_post", "condition_assignment"],
    )
