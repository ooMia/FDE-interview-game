"""G0 collection files are data, never fabricated independent gold."""

import csv
import hashlib
import io
from pathlib import Path
from typing import Any

import pytest

from server.evaluation.collection import Study, collect, prepare, study_hash

pytestmark = pytest.mark.unit


def study() -> Study:
    text = "지원자는 지연을 측정했다고 답했다."
    return Study.model_validate(
        dict(
            schema_version="1.0.0",
            study_id="practice-1",
            source_origin="synthetic",
            rubric_version="rubric-1",
            guideline="원문을 보고 명제의 오류 여부를 판정하세요. 모르면 abstain.",
            artifacts=[
                dict(
                    artifact_id="source",
                    kind="transcript",
                    text=text,
                    sha256=hashlib.sha256(text.encode()).hexdigest(),
                )
            ],
            items=[
                dict(
                    item_id=f"i{i}",
                    case_id="case-1",
                    question="명제가 원문으로 지원되지 않습니까?",
                    candidate="지연을 측정했다.",
                    source_ids=["source"],
                    rule_id="SUPPORT-1",
                    critical=i == 1,
                    purpose="general",
                )
                for i in range(1, 4)
            ],
        )
    )


def submission(
    data: Study, reviewer: str, labels: list[str], origin: str = "human", **extra: Any
) -> str:
    stream = io.StringIO(newline="")
    fields = [
        "study_hash",
        "reviewer_id",
        "annotation_origin",
        "item_id",
        "label",
        "reason",
        *extra,
    ]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for item, label in zip(data.items, labels, strict=True):
        writer.writerow(
            dict(
                study_hash=study_hash(data),
                reviewer_id=reviewer,
                annotation_origin=origin,
                item_id=item.item_id,
                label=label,
                reason="근거를 확인함" if label else "",
                **extra,
            )
        )
    return stream.getvalue()


def test_independent_blank_files_contain_no_judge_or_gold(tmp_path: Path) -> None:
    folder = tmp_path / "pack"
    prepare(study(), folder, "a", "b", "c")
    first = list(csv.DictReader((folder / "reviewer-a.csv").read_text().splitlines()))
    assert len(first) == 3
    assert all(not row["label"] and not row["annotation_origin"] for row in first)
    assert "지연을 측정했다." in (folder / "readme.md").read_text()
    assert not {"gold", "judge"} & set(first[0])
    original = (folder / "reviewer-a.csv").read_bytes()
    with pytest.raises(FileExistsError):
        prepare(study(), folder, "a", "b", "c")
    assert (folder / "reviewer-a.csv").read_bytes() == original


def test_agreement_disagreement_and_abstain_keep_missingness() -> None:
    data = study()
    result = collect(
        data,
        submission(data, "a", ["yes", "yes", "abstain"]),
        submission(data, "b", ["yes", "no", "abstain"]),
    )
    records = result["calibration"]
    assert records[0]["status"] == "agreed" and records[0]["gold"] is True
    assert records[1]["status"] == "disputed" and records[1]["gold"] is None
    assert records[2]["status"] == "missing" and records[2]["gold"] is None
    assert all(r["judge"] is None for r in records)
    assert result["collection_status"] == "INCOMPLETE"
    assert "human_protocol" not in result and "provenance" not in result


@pytest.mark.parametrize(
    "mutation",
    [
        "same_person",
        "wrong_hash",
        "duplicate",
        "missing_row",
        "bad_label",
        "unknown_item",
        "no_reason",
        "unconfirmed_origin",
    ],
)
def test_corrupt_or_incomplete_submissions_are_rejected(mutation: str) -> None:
    data = study()
    left = submission(data, "a", ["yes", "no", "yes"])
    right = submission(data, "b", ["yes", "no", "yes"])
    if mutation == "same_person":
        right = submission(data, "a", ["yes", "no", "yes"])
    elif mutation == "wrong_hash":
        right = right.replace(study_hash(data), "0" * 64)
    elif mutation == "duplicate":
        right += right.splitlines()[1] + "\n"
    elif mutation == "missing_row":
        right = "\n".join(right.splitlines()[:-1]) + "\n"
    elif mutation == "bad_label":
        right = right.replace(",yes,", ",1,")
    elif mutation == "unknown_item":
        right = right.replace(",i1,", ",unknown,")
    elif mutation == "no_reason":
        right = right.replace("근거를 확인함", "")
    else:
        right = right.replace(",human,", ",,")
    with pytest.raises(ValueError):
        collect(data, left, right)


def test_judge_is_separate_and_collection_is_reproducible() -> None:
    data = study()
    left = submission(data, "a", ["yes", "no", "yes"])
    right = submission(data, "b", ["yes", "no", "yes"])
    judge = submission(data, "model-v1", ["no", "abstain", "yes"], origin="model")
    result = collect(data, left, right, judge_text=judge)
    assert [r["judge"] for r in result["calibration"]] == [False, None, True]
    assert result == collect(data, left, right, judge_text=judge)
    assert result["collection_status"] == "GOLD_READY"
    assert result["source_origin"] == "synthetic"


def test_adjudication_is_bound_to_both_original_files() -> None:
    data = study()
    left = submission(data, "a", ["yes", "yes", "no"])
    right = submission(data, "b", ["yes", "no", "no"])
    extra = dict(
        left_sha256=hashlib.sha256(left.encode()).hexdigest(),
        right_sha256=hashlib.sha256(right.encode()).hexdigest(),
    )
    adjudication = submission(data, "c", ["", "no", ""], **extra)
    result = collect(data, left, right, adjudication_text=adjudication)
    assert result["calibration"][1]["gold"] is False
    assert result["calibration"][1]["status"] == "adjudicated"
    with pytest.raises(ValueError):
        collect(data, left + "\n", right, adjudication_text=adjudication)
    with pytest.raises(ValueError):
        collect(
            data,
            left,
            right,
            adjudication_text=submission(data, "a", ["", "no", ""], **extra),
        )


def bound_study():
    from server.evaluation.models import Case, Dataset, canonical_hash

    base = Dataset.model_validate_json(
        (
            Path(__file__).parents[2]
            / "src/server/evaluation/fixtures/synthetic-v1.json"
        ).read_text()
    )
    data = study().model_copy(update={"rubric_version": base.versions.rubric_version})
    base.artifacts.extend(data.artifacts)
    base.cases.append(
        Case.model_validate(
            dict(
                case_id="case-1",
                input_artifact_ids=["source"],
                gold=dict(
                    ask_required=None,
                    allowed_actions=[],
                    prohibited_actions=[],
                    status="missing",
                    severity="major",
                ),
                role="oracle_probe",
            )
        )
    )
    return base, data.model_copy(
        update={"target_dataset_hash": canonical_hash(base.model_dump(mode="json"))}
    )


def test_collection_applies_without_promoting_synthetic_provenance() -> None:

    from server.evaluation.collection import apply_collection

    base, data = bound_study()
    bundle = collect(
        data,
        submission(data, "a", ["yes", "no", "yes"]),
        submission(data, "b", ["yes", "no", "yes"]),
    )
    exported = apply_collection(
        base, bundle, dataset_version="data-v2", gold_version="gold-v2"
    )
    assert exported.provenance == "synthetic" and exported.human_protocol is None
    assert exported.calibration[0].rater_a is True
    assert exported.calibration[0].judge is None
    assert any(a.kind == "gold" for a in exported.artifacts)
    assert base.versions.dataset_version == "synthetic-v1"
    assert exported.versions.gold_version == "gold-v2"
    bundle["calibration"][0]["gold"] = False
    with pytest.raises(ValueError):
        apply_collection(
            base, bundle, dataset_version="data-v2", gold_version="gold-v2"
        )


def test_synthetic_annotations_cannot_be_applied_as_human_gold() -> None:

    from server.evaluation.collection import apply_collection

    base, data = bound_study()
    base.provenance = "human_adjudicated"
    from server.evaluation.models import canonical_hash

    data = data.model_copy(
        update={"target_dataset_hash": canonical_hash(base.model_dump(mode="json"))}
    )
    bundle = collect(
        data,
        submission(data, "a", ["yes", "no", "yes"], "synthetic"),
        submission(data, "b", ["yes", "no", "yes"], "synthetic"),
    )
    with pytest.raises(ValueError):
        apply_collection(
            base, bundle, dataset_version="data-v2", gold_version="gold-v2"
        )


def test_collection_cli_prepares_and_merges_blank_kit(tmp_path: Path) -> None:
    import os
    import subprocess
    import sys
    from pathlib import Path

    source = (
        Path(__file__).parents[2]
        / "src/server/evaluation/fixtures/collection-study-v1.json"
    )
    destination = tmp_path / "kit"
    command = [sys.executable, "-m", "server.evaluation.collection"]
    env = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
    prepared = subprocess.run(
        [
            *command,
            "prepare",
            str(source),
            str(destination),
            "--reviewers",
            "a",
            "b",
            "--adjudicator",
            "c",
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert prepared.returncode == 0
    assert (
        len(Study.model_validate_json((destination / "study.json").read_text()).items)
        == 50
    )
    # Unconfirmed blank templates must not count as submitted gold.
    result = subprocess.run(
        [
            *command,
            "merge",
            str(destination / "study.json"),
            str(destination / "reviewer-a.csv"),
            str(destination / "reviewer-b.csv"),
            "--output",
            str(destination / "merged.json"),
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 3 and not (destination / "merged.json").exists()


@pytest.mark.parametrize("label", ["", "abstain"])
def test_adjudicator_cannot_replace_two_missing_human_judgments(label: str) -> None:
    data = study()
    left = submission(data, "a", [label, label, label])
    right = submission(data, "b", [label, label, label])
    extra = dict(
        left_sha256=hashlib.sha256(left.encode()).hexdigest(),
        right_sha256=hashlib.sha256(right.encode()).hexdigest(),
    )
    with pytest.raises(ValueError):
        collect(
            data,
            left,
            right,
            adjudication_text=submission(data, "c", ["yes", "no", "yes"], **extra),
        )


def test_unrelated_study_cannot_borrow_dataset_declarations() -> None:
    from server.evaluation.collection import apply_collection
    from server.evaluation.models import Dataset

    base = Dataset.model_validate_json(
        (
            Path(__file__).parents[2]
            / "src/server/evaluation/fixtures/synthetic-v1.json"
        ).read_text()
    )
    data = study().model_copy(update={"rubric_version": base.versions.rubric_version})
    bundle = collect(
        data,
        submission(data, "a", ["yes", "no", "yes"]),
        submission(data, "b", ["yes", "no", "yes"]),
    )
    with pytest.raises(ValueError):
        apply_collection(
            base, bundle, dataset_version="data-v2", gold_version="gold-v2"
        )


def test_judge_version_must_match_imported_judge_identity() -> None:
    from server.evaluation.collection import apply_collection

    base, data = bound_study()
    bundle = collect(
        data,
        submission(data, "a", ["yes", "no", "yes"]),
        submission(data, "b", ["yes", "no", "yes"]),
        judge_text=submission(
            data, "other-judge", ["yes", "no", "yes"], origin="model"
        ),
    )
    with pytest.raises(ValueError, match="Judge identity"):
        apply_collection(
            base, bundle, dataset_version="data-v2", gold_version="gold-v2"
        )


def test_full_file_pipeline_exports_to_existing_evaluator(tmp_path: Path) -> None:
    import json
    import os
    import subprocess
    import sys

    from server.evaluation.collection import read_study
    from server.evaluation.models import Dataset

    fixtures = Path(__file__).parents[2] / "src/server/evaluation/fixtures"
    data = read_study((fixtures / "collection-study-v1.json").read_text())
    left, right, merged, exported = [
        tmp_path / name for name in ["a.csv", "b.csv", "merged.json", "dataset.json"]
    ]
    labels = ["yes" if index % 2 else "no" for index in range(50)]
    left.write_text(submission(data, "a", labels, origin="synthetic"), newline="")
    right.write_text(submission(data, "b", labels, origin="synthetic"), newline="")
    command = [sys.executable, "-m", "server.evaluation.collection"]
    env = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run(
        [
            *command,
            "merge",
            str(fixtures / "collection-study-v1.json"),
            str(left),
            str(right),
            "--output",
            str(merged),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    result = subprocess.run(
        [
            *command,
            "apply",
            str(fixtures / "collection-base-v1.json"),
            str(merged),
            "--dataset-version",
            "collected-v2",
            "--gold-version",
            "gold-v2",
            "--output",
            str(exported),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    output = Dataset.model_validate_json(exported.read_text())
    assert output.provenance == "synthetic" and len(output.calibration) == 50
    evaluation = subprocess.run(
        [
            sys.executable,
            "-m",
            "server.evaluation",
            "evaluate",
            str(exported),
            "--gate",
            "G0",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert evaluation.returncode in {1, 2}
    assert json.loads(evaluation.stdout)["gates"]["G0"]["status"] != "PASS"


def test_oversize_csv_returns_invalid_without_traceback(tmp_path: Path) -> None:
    import os
    import subprocess
    import sys

    from server.evaluation.models import canonical_json

    data = study()
    source, left, right, output = [
        tmp_path / name
        for name in ["study.json", "left.csv", "right.csv", "result.json"]
    ]
    source.write_text(canonical_json(data.model_dump(mode="json")))
    left.write_text(
        submission(data, "a", ["yes", "no", "yes"]).replace(
            "근거를 확인함", "x" * 140000
        )
    )
    right.write_text(submission(data, "b", ["yes", "no", "yes"]))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "server.evaluation.collection",
            "merge",
            str(source),
            str(left),
            str(right),
            "--output",
            str(output),
        ],
        env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 3 and "Traceback" not in result.stderr
    assert not output.exists()


@pytest.mark.parametrize("mismatch", ["target", "source", "case", "same_version"])
def test_target_binding_and_versions_are_checked_before_export(mismatch: str) -> None:
    from server.evaluation.collection import apply_collection

    base, data = bound_study()
    if mismatch == "target":
        data.target_dataset_hash = "different"
    elif mismatch == "source":
        data.artifacts[0] = data.artifacts[0].model_copy(
            update={"artifact_id": "other"}
        )
        data.items = [
            item.model_copy(update={"source_ids": ["other"]}) for item in data.items
        ]
    elif mismatch == "case":
        data.items[0] = data.items[0].model_copy(update={"case_id": "absent"})
    bundle = collect(
        data,
        submission(data, "a", ["yes", "no", "yes"]),
        submission(data, "b", ["yes", "no", "yes"]),
    )
    with pytest.raises(ValueError):
        apply_collection(
            base,
            bundle,
            dataset_version=base.versions.dataset_version
            if mismatch == "same_version"
            else "data-v2",
            gold_version="gold-v2",
        )
