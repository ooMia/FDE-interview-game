"""Hand-calculated contract examples and anti-vacuity boundaries."""

import pytest
from pydantic import ValidationError

from server.evaluation import metrics as m
from server.evaluation.contract import metric_contract
from server.evaluation.models import Artifact, Citation, canonical_hash

pytestmark = pytest.mark.unit


def test_confusion_matrix_counts_both_classes_and_unknown_gold() -> None:
    result = m.decisions(
        [
            (True, True),
            (True, False),
            (False, True),
            (False, False),
            (False, False),
            (None, True),
        ]
    )
    assert result["M05"].value == 0.5
    assert result["M06"].value == 0.5
    assert result["M07"].value == pytest.approx(2 / 3)
    assert result["M08"].value == pytest.approx(7 / 12)
    assert result["M08"].missing_count == 1


@pytest.mark.parametrize("rows", [[], [(True, True)], [(False, False)]])
def test_balanced_accuracy_requires_both_classes(
    rows: list[tuple[bool | None, bool]],
) -> None:
    assert m.decisions(rows)["M08"].value is None


def test_ratio_preserves_counts_and_zero_denominator() -> None:
    empty = m.ratio(0, 0, missing=2)
    assert empty.value is None and empty.ci95 is None
    assert empty.missing_count == 2
    metric = m.ratio(9, 10)
    assert metric.numerator == 9 and metric.denominator == 10
    assert metric.eligible_count == 10
    assert metric.ci95 == pytest.approx((0.5958436145024278, 0.9821242504842788))


@pytest.mark.parametrize("n,d", [(-1, 2), (3, 2), (0, -1)])
def test_invalid_ratios_are_rejected(n: int, d: int) -> None:
    with pytest.raises(ValueError):
        m.ratio(n, d)


def test_evidence_gain_is_cumulative_and_uses_missing_before() -> None:
    gain, efficiency = m.evidence_gain({"a", "b", "c"}, {"a"}, {"a", "b"}, 2)
    assert gain.value == 0.5 and efficiency.value == 0.5
    assert m.evidence_gain({"a"}, {"a"}, {"a"}, 0)[0].value is None


@pytest.mark.parametrize("before,after", [({"a"}, set()), (set(), {"x"})])
def test_evidence_gain_rejects_non_cumulative_or_foreign_criteria(
    before: set[str], after: set[str]
) -> None:
    with pytest.raises(ValueError):
        m.evidence_gain({"a"}, before, after, 1)


def test_citations_use_nonempty_unicode_codepoint_offsets() -> None:
    sources = {"s": "가😀나"}
    assert m.span_valid(Citation(artifact_id="s", start=1, end=2, quote="😀"), sources)
    for start, end, quote in [(0, 0, ""), (1, 3, "😀"), (3, 4, "나")]:
        assert not m.span_valid(
            Citation(artifact_id="s", start=start, end=end, quote=quote), sources
        )
    assert not m.span_valid(
        Citation(artifact_id="other", start=0, end=1, quote="가"), sources
    )


def test_artifact_hash_checks_exact_bytes_and_strict_types() -> None:
    import hashlib

    text = "가\n"
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert Artifact(artifact_id="s", kind="transcript", text=text, sha256=digest)
    with pytest.raises(ValidationError):
        Artifact(artifact_id="s", kind="transcript", text=text + " ", sha256=digest)
    with pytest.raises(ValidationError):
        Citation(artifact_id="s", start=True, end=2, quote="x")


def test_agreement_reports_kappa_and_degenerate_prevalence() -> None:
    raw, kappa = m.agreement(
        [(True, True), (True, True), (False, False), (False, True)]
    )
    assert raw.value == 0.75
    assert kappa.value == 0.5
    assert m.agreement([(True, True)])[1].value is None


def test_bootstrap_is_reproducible_and_preserves_paired_effect() -> None:
    metric = m.treatment_effect([2, 2, 2])
    assert metric.value == 2 and metric.ci95 == (2, 2)
    assert m.treatment_effect([]).value is None
    assert (
        m.treatment_effect([1, -2, 4]).model_dump()
        == m.treatment_effect([1, -2, 4]).model_dump()
    )


def test_metric_contract_is_complete_and_hash_is_canonical() -> None:
    registry = metric_contract()
    assert [r["id"] for r in registry] == [f"M{i:02}" for i in range(1, 19)]
    for row in registry:
        assert all(
            row[key]
            for key in [
                "definition",
                "formula",
                "grader_type",
                "dependencies",
                "applicability",
                "missing_rule",
            ]
        )
    assert canonical_hash({"b": 2, "a": 1}) == canonical_hash({"a": 1, "b": 2})
