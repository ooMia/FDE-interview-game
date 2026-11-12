"""Small G0 collection bridge: blind files -> independent labels -> calibration.

No database, HTTP, human-label generation, or automatic provenance promotion.
"""

import argparse
import csv
import hashlib
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import Field, model_validator

from .models import (
    Artifact,
    Calibration,
    Dataset,
    Record,
    Text,
    canonical_hash,
    canonical_json,
    require_refs,
    unique,
)

FIELDS = [
    "study_hash",
    "reviewer_id",
    "annotation_origin",
    "item_id",
    "label",
    "reason",
]
BINDINGS = ["left_sha256", "right_sha256"]
LABELS = {"yes": True, "no": False, "abstain": None, "": None}


class ReviewItem(Record):
    item_id: Text
    case_id: Text
    question: Text
    candidate: Text
    source_ids: list[Text] = Field(min_length=1)
    rule_id: Text
    critical: bool
    purpose: Literal["general", "reflection"]


class Study(Record):
    schema_version: Literal["1.0.0"]
    study_id: Text
    target_dataset_hash: Text | None = None
    source_origin: Literal["synthetic", "provided_source"]
    rubric_version: Text
    guideline: Text
    artifacts: list[Artifact] = Field(min_length=1)
    items: list[ReviewItem] = Field(min_length=1)

    @model_validator(mode="after")
    def references(self) -> Self:
        unique([a.artifact_id for a in self.artifacts], "study artifact IDs")
        unique([i.item_id for i in self.items], "review item IDs")
        if any(
            a.kind
            not in {"job_description", "resume", "transcript", "frame", "reflection"}
            for a in self.artifacts
        ):
            raise ValueError(
                "Blind studies must not contain gold, judge or model artifacts"
            )
        for item in self.items:
            unique(item.source_ids, "item source IDs")
            require_refs(
                set(item.source_ids),
                {a.artifact_id for a in self.artifacts},
                "item sources",
            )
        return self


def study_hash(study: Study) -> str:
    return canonical_hash(study.model_dump(mode="json"))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _template(study: Study, reviewer: str, *, adjudication: bool = False) -> str:
    stream = io.StringIO(newline="")
    fields = FIELDS + (BINDINGS if adjudication else [])
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for item in study.items:
        writer.writerow(
            dict(
                study_hash=study_hash(study), reviewer_id=reviewer, item_id=item.item_id
            )
        )
    return stream.getvalue()


def _instructions(study: Study) -> str:
    lines = [
        f"# {study.study_id}",
        "",
        f"자료 출처: {study.source_origin}",
        f"Rubric: {study.rubric_version}",
        f"Study hash: {study_hash(study)}",
        "",
        study.guideline,
        "",
        "## 작성",
        "",
        "자기 CSV만 작성하고 다른 평가자의 판정이나 Judge 결과를 먼저 보지 마세요.",
        "annotation_origin: 실제 사람 판정은 human, 합성 판정은 synthetic.",
        "label: yes / no / abstain. 빈 값은 미응답이며 유보와 다릅니다.",
        "reason에 원문·규칙에 근거한 이유를 적으세요. ID/hash는 유지하세요.",
        "실제 독립성과 held-out 조건은 파일이나 서로 다른 ID만으로 인증되지 않습니다.",
        "조정자는 left_sha256/right_sha256에 두 제출 hash를 적고 불일치만 판정합니다.",
        "",
        "## 원문",
        "",
    ]
    for artifact in study.artifacts:
        lines.extend([f"### {artifact.artifact_id}", "", artifact.text, ""])
    lines.extend(["## 원자 판정 항목", ""])
    for item in study.items:
        lines.extend(
            [
                f"### {item.item_id} ({item.case_id})",
                "",
                f"규칙: {item.rule_id}",
                f"원문: {', '.join(item.source_ids)}",
                f"대상: {item.candidate}",
                f"질문: {item.question}",
                "",
            ]
        )
    return "\n".join(lines)


def prepare(
    study: Study, destination: Path, left: str, right: str, adjudicator: str
) -> None:
    """Create a review kit in an absent directory; original labels do not exist."""
    unique([left, right, adjudicator], "reviewer roles")
    for name in [left, right, adjudicator]:
        if not name or not all(c.isalnum() or c in "-_" for c in name):
            raise ValueError(
                "Reviewer IDs must use letters, numbers, hyphen or underscore"
            )
    contents = {
        "study.json": canonical_json(study.model_dump(mode="json")) + "\n",
        "readme.md": _instructions(study),
        f"reviewer-{left}.csv": _template(study, left),
        f"reviewer-{right}.csv": _template(study, right),
        f"adjudicator-{adjudicator}.csv": _template(
            study, adjudicator, adjudication=True
        ),
        "judge.csv": _template(study, "judge-model-version"),
    }
    destination.mkdir(parents=False, exist_ok=False)
    for filename, content in contents.items():
        with (destination / filename).open("x", encoding="utf-8", newline="") as handle:
            handle.write(content)


@dataclass(frozen=True)
class Submission:
    reviewer_id: str
    origin: str
    rows: dict[str, dict[str, str]]
    text: str

    @property
    def sha256(self) -> str:
        return _sha(self.text)


def read_submission(
    study: Study, text: str, *, adjudication: bool = False, judge: bool = False
) -> Submission:
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""))
    fields = FIELDS + (BINDINGS if adjudication else [])
    if reader.fieldnames != fields:
        raise ValueError("CSV headers differ from the collection contract")
    expected = {i.item_id for i in study.items}
    rows: dict[str, dict[str, str]] = {}
    identities, origins = set(), set()
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Malformed CSV row")
        if row["study_hash"] != study_hash(study):
            raise ValueError("Submission belongs to another source/rubric snapshot")
        item_id = row["item_id"]
        if item_id in rows or item_id not in expected:
            raise ValueError("Duplicate or unknown item")
        label = row["label"]
        if label not in LABELS or (label and not row["reason"].strip()):
            raise ValueError("Invalid label or missing judgment reason")
        identities.add(row["reviewer_id"])
        # Unused adjudication rows can remain blank.
        if label or not adjudication:
            origins.add(row["annotation_origin"])
        rows[item_id] = row
    if (
        set(rows) != expected
        or len(identities) != 1
        or not next(iter(identities)).strip()
    ):
        raise ValueError("Missing items or inconsistent reviewer identity")
    allowed = {"model", "synthetic"} if judge else {"human", "synthetic"}
    if (
        not origins <= allowed
        or (not adjudication and len(origins) != 1)
        or len(origins) > 1
    ):
        raise ValueError(
            "Annotation origin must be explicitly and consistently declared"
        )
    return Submission(
        next(iter(identities)), next(iter(origins), "unconfirmed"), rows, text
    )


def _adjudicated_value(
    item_id: str, left: Submission, right: Submission, adjudication: Submission | None
) -> tuple[bool | None, str | None]:
    if adjudication is None:
        return None, None
    row = adjudication.rows[item_id]
    if not row["label"]:
        return None, None
    if row["left_sha256"] != left.sha256 or row["right_sha256"] != right.sha256:
        raise ValueError("Adjudication is not bound to both original submissions")
    value = LABELS[row["label"]]
    return value, "adjudicated" if value is not None else None


def _calibration(
    study: Study,
    left: Submission,
    right: Submission,
    adjudication: Submission | None,
    judge: Submission | None,
) -> list[Calibration]:
    result = []
    for item in study.items:
        a, b = (
            LABELS[left.rows[item.item_id]["label"]],
            LABELS[right.rows[item.item_id]["label"]],
        )
        agreed = a is not None and a == b
        gold = a if agreed else None
        status = (
            "agreed"
            if agreed
            else "disputed"
            if a is not None and b is not None
            else "missing"
        )
        resolved, resolution = _adjudicated_value(
            item.item_id, left, right, adjudication
        )
        if resolution:
            if a is None or b is None:
                raise ValueError(
                    "Adjudication requires two substantive opposing judgments"
                )
            if agreed:
                raise ValueError("Adjudication cannot overwrite an existing agreement")
            gold, status = resolved, resolution
        result.append(
            Calibration.model_validate(
                dict(
                    item_id=item.item_id,
                    rater_a=a,
                    rater_b=b,
                    gold=gold,
                    status=status,
                    judge=LABELS[judge.rows[item.item_id]["label"]] if judge else None,
                    critical=item.critical,
                    purpose=item.purpose,
                )
            )
        )
    return result


def collect(
    study: Study,
    left_text: str,
    right_text: str,
    *,
    adjudication_text: str | None = None,
    judge_text: str | None = None,
) -> dict[str, Any]:
    left, right = read_submission(study, left_text), read_submission(study, right_text)
    adjudication = (
        read_submission(study, adjudication_text, adjudication=True)
        if adjudication_text
        else None
    )
    judge = read_submission(study, judge_text, judge=True) if judge_text else None
    roles = [left.reviewer_id, right.reviewer_id]
    if adjudication:
        roles.append(adjudication.reviewer_id)
    if judge:
        roles.append(judge.reviewer_id)
    unique(roles, "reviewer roles")
    records = _calibration(study, left, right, adjudication, judge)
    submissions = (
        [left, right]
        + ([adjudication] if adjudication else [])
        + ([judge] if judge else [])
    )
    return dict(
        collection_version="1.0.0",
        study_hash=study_hash(study),
        source_origin=study.source_origin,
        study=study.model_dump(mode="json"),
        collection_status="GOLD_READY"
        if all(c.ready for c in records)
        else "INCOMPLETE",
        g0_status="NOT_EVALUATED",
        roles=dict(
            left=left.reviewer_id,
            right=right.reviewer_id,
            adjudicator=adjudication.reviewer_id if adjudication else None,
            judge=judge.reviewer_id if judge else None,
        ),
        calibration=[c.model_dump(mode="json") for c in records],
        left_sha256=left.sha256,
        right_sha256=right.sha256,
        originals=[
            dict(
                reviewer_id=s.reviewer_id,
                annotation_origin=s.origin,
                sha256=s.sha256,
                text=s.text,
            )
            for s in submissions
        ],
        missing_inputs=[
            "independence_and_held_out_evidence",
            "complete_evaluation_dataset",
        ],
    )


def verify_collection(bundle: dict[str, Any]) -> dict[str, Any]:
    """Recompute gold from immutable originals rather than summary fields."""
    try:
        study = Study.model_validate(bundle["study"])
        originals = {row["reviewer_id"]: row["text"] for row in bundle["originals"]}
        if len(originals) != len(bundle["originals"]):
            raise ValueError("Duplicate original submission")
        roles = bundle["roles"]
        recomputed = collect(
            study,
            originals[roles["left"]],
            originals[roles["right"]],
            adjudication_text=originals[roles["adjudicator"]]
            if roles["adjudicator"]
            else None,
            judge_text=originals[roles["judge"]] if roles["judge"] else None,
        )
        if canonical_hash(recomputed) != canonical_hash(bundle):
            raise ValueError("Collection result differs from its original submissions")
        return recomputed
    except (KeyError, TypeError) as exc:
        raise ValueError("Malformed collection bundle") from exc


def apply_collection(
    base: Dataset, bundle: dict[str, Any], *, dataset_version: str, gold_version: str
) -> Dataset:
    collected = verify_collection(bundle)
    study = Study.model_validate(collected["study"])
    _match_dataset(base, study, collected)
    if study.rubric_version != base.versions.rubric_version:
        raise ValueError("Collection and evaluation rubric versions differ")
    if (
        dataset_version == base.versions.dataset_version
        or gold_version == base.versions.gold_version
    ):
        raise ValueError("Collected gold requires new dataset and gold versions")
    if base.provenance == "human_adjudicated" and any(
        s["annotation_origin"] == "synthetic" for s in collected["originals"]
    ):
        raise ValueError("Synthetic annotations cannot be exported as human gold")
    data = base.model_dump(mode="json")
    data["versions"]["dataset_version"] = dataset_version
    data["versions"]["gold_version"] = gold_version
    data["calibration"] = collected["calibration"]
    identity = f"collection:{study.study_id}:{study_hash(study)[:12]}"
    guideline_id, annotation_id = identity + ":guideline", identity + ":annotations"
    additional = [a.model_dump(mode="json") for a in study.artifacts]
    for artifact_id, kind, text in [
        (guideline_id, "other", study.guideline),
        (annotation_id, "gold", canonical_json(collected)),
    ]:
        additional.append(
            dict(artifact_id=artifact_id, kind=kind, text=text, sha256=_sha(text))
        )
    _append_artifacts(data["artifacts"], additional)
    protocol = data["human_protocol"]
    if protocol is not None:
        roles = collected["roles"]
        if protocol["annotators"] != [roles["left"], roles["right"]]:
            raise ValueError("Human protocol does not identify these two annotators")
        if roles["adjudicator"] and protocol["adjudicator"] != roles["adjudicator"]:
            raise ValueError("Human protocol identifies another adjudicator")
        protocol["guideline_artifact_id"] = guideline_id
        protocol["annotation_artifact_id"] = annotation_id
    # All provenance, independent and held_out declarations remain exactly as supplied.
    return Dataset.model_validate(data)


def _match_dataset(base: Dataset, study: Study, collected: dict[str, Any]) -> None:
    if study.target_dataset_hash != canonical_hash(base.model_dump(mode="json")):
        raise ValueError("Study is not bound to this target dataset snapshot")
    artifacts = {a.artifact_id: a for a in base.artifacts}
    for source in study.artifacts:
        if (
            source.artifact_id not in artifacts
            or source != artifacts[source.artifact_id]
        ):
            raise ValueError("Study source does not match the target dataset")
    cases = {c.case_id: c for c in base.cases}
    for item in study.items:
        if item.case_id not in cases or not set(item.source_ids) <= set(
            cases[item.case_id].input_artifact_ids
        ):
            raise ValueError("Review item refers to another case or unavailable source")
    judge = collected["roles"]["judge"]
    if judge is not None and judge != base.versions.judge_version:
        raise ValueError("Judge identity differs from the target judge version")


def _append_artifacts(
    artifacts: list[dict[str, Any]], additional: list[dict[str, Any]]
) -> None:
    existing = {a["artifact_id"]: a for a in artifacts}
    for artifact in additional:
        old = existing.get(artifact["artifact_id"])
        if old is not None and old != artifact:
            raise ValueError(
                "Collection source ID collides with different artifact bytes"
            )
        if old is None:
            artifacts.append(artifact)
            existing[artifact["artifact_id"]] = artifact


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def read_study(text: str) -> Study:
    return Study.model_validate(json.loads(text, object_pairs_hook=_unique_object))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("prepare")
    pack.add_argument("study", type=Path)
    pack.add_argument("destination", type=Path)
    pack.add_argument("--reviewers", nargs=2, required=True)
    pack.add_argument("--adjudicator", required=True)
    merge = commands.add_parser("merge")
    merge.add_argument("study", type=Path)
    merge.add_argument("left", type=Path)
    merge.add_argument("right", type=Path)
    merge.add_argument("--adjudication", type=Path)
    merge.add_argument("--judge", type=Path)
    merge.add_argument("--output", type=Path, required=True)
    apply = commands.add_parser("apply")
    apply.add_argument("dataset", type=Path)
    apply.add_argument("collection", type=Path)
    apply.add_argument("--dataset-version", required=True)
    apply.add_argument("--gold-version", required=True)
    apply.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "apply":
            base = Dataset.model_validate(
                json.loads(_read(args.dataset), object_pairs_hook=_unique_object)
            )
            bundle = json.loads(
                _read(args.collection), object_pairs_hook=_unique_object
            )
            exported = apply_collection(
                base,
                bundle,
                dataset_version=args.dataset_version,
                gold_version=args.gold_version,
            )
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(canonical_json(exported.model_dump(mode="json")) + "\n")
            print(
                canonical_json(dict(status="EXPORTED", provenance=exported.provenance))
            )
            return 0
        study = read_study(_read(args.study))
        if args.command == "prepare":
            prepare(
                study,
                args.destination,
                args.reviewers[0],
                args.reviewers[1],
                args.adjudicator,
            )
            print(
                canonical_json(
                    dict(
                        status="PREPARED",
                        study_hash=study_hash(study),
                        items=len(study.items),
                    )
                )
            )
        else:
            result = collect(
                study,
                _read(args.left),
                _read(args.right),
                adjudication_text=_read(args.adjudication)
                if args.adjudication
                else None,
                judge_text=_read(args.judge) if args.judge else None,
            )
            with args.output.open("x", encoding="utf-8") as handle:
                handle.write(canonical_json(result) + "\n")
            print(
                canonical_json(
                    dict(status=result["collection_status"], g0_status="NOT_EVALUATED")
                )
            )
    except (OSError, ValueError, csv.Error) as exc:
        print(
            canonical_json(dict(status="INVALID", error_type=type(exc).__name__)),
            file=sys.stderr,
        )
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
