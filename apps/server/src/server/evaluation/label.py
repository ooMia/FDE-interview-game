"""Reusable interactive labeling for Study packets; no manual CSV editing."""

import argparse
import csv
import hashlib
import io
import json
import os
import sys
import unicodedata
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import Field, model_validator

from .collection import FIELDS, Study, read_study, read_submission, study_hash
from .models import Record, Text, canonical_json

Label = Literal["yes", "no", "abstain"]
Origin = Literal["human", "synthetic"]
REASON_LIMIT = 10000
CHOICES: dict[str, Label] = {
    "1": "yes",
    "2": "no",
    "3": "abstain",
    "yes": "yes",
    "no": "no",
    "abstain": "abstain",
}


class LabelingError(ValueError):
    """Safe, actionable message containing no source or answer payload."""


class Answer(Record):
    item_id: Text
    label: Label | None = None
    reason: str = Field(default="", max_length=REASON_LIMIT)

    @model_validator(mode="after")
    def complete_pair(self) -> "Answer":
        if self.label is None and self.reason:
            raise LabelingError(
                "판정 없는 이유가 초안에 있습니다. 초안 파일을 확인하세요."
            )
        if self.label is not None and not self.reason.strip():
            raise LabelingError("판정한 항목에는 이유가 필요합니다.")
        return self


class Draft(Record):
    version: Literal["1.0.0"] = "1.0.0"
    study_hash: Text
    reviewer_id: Text
    origin: Origin
    index: int = Field(default=0, ge=0)
    answers: list[Answer]
    status: Literal["draft", "submitted"] = "draft"
    submission_sha256: str | None = None


def _safe_text(text: str) -> str:
    return "".join(
        "�" if unicodedata.category(char) == "Cc" and char not in "\n\t" else char
        for char in text
    )


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise LabelingError("초안에 중복 필드가 있습니다.")
        result[key] = value
    return result


def _save(draft: Draft, folder: Path) -> None:
    """Atomic replacement preserves the previous draft if a write is interrupted."""
    temporary = folder / f".draft-{uuid4().hex}.tmp"
    try:
        with temporary.open("x", encoding="utf-8", newline="") as handle:
            handle.write(canonical_json(draft.model_dump(mode="json")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, folder / "draft.json")
    finally:
        temporary.unlink(missing_ok=True)


def _validate_draft(draft: Draft, study: Study, reviewer: str) -> None:
    if draft.study_hash != study_hash(study) or draft.reviewer_id != reviewer:
        raise LabelingError(
            "다른 자료 또는 평가자의 작업 폴더입니다. 자기 작업 폴더를 선택하세요."
        )
    if [a.item_id for a in draft.answers] != [i.item_id for i in study.items]:
        raise LabelingError(
            "초안 문항과 원문 자료가 다릅니다. 원래 Study 파일을 사용하세요."
        )
    if draft.index >= len(study.items):
        raise LabelingError("초안의 현재 문항 위치가 잘못되었습니다.")


def _csv(study: Study, draft: Draft) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS)
    writer.writeheader()
    for answer in draft.answers:
        writer.writerow(
            dict(
                study_hash=draft.study_hash,
                reviewer_id=draft.reviewer_id,
                annotation_origin=draft.origin,
                item_id=answer.item_id,
                label=answer.label or "",
                reason=answer.reason,
            )
        )
    text = stream.getvalue()
    read_submission(study, text)
    return text


def _seal_existing(study: Study, draft: Draft, folder: Path) -> bool:
    path = folder / "submission.csv"
    if not path.exists():
        if draft.status == "submitted":
            raise LabelingError(
                "제출 원본이 없습니다. 저장한 submission.csv를 복원하세요."
            )
        return False
    expected = _csv(study, draft).encode("utf-8")
    actual = path.read_bytes()
    digest = hashlib.sha256(actual).hexdigest()
    if any(a.label is None for a in draft.answers) or actual != expected:
        raise LabelingError("제출 파일과 저장된 답이 다릅니다. 원본을 확인하세요.")
    if draft.submission_sha256 is not None and draft.submission_sha256 != digest:
        raise LabelingError("제출 원본이 변경되었습니다. 보존한 원본을 확인하세요.")
    # Also recovers a crash after CSV creation but before draft sealing.
    draft.status, draft.submission_sha256 = "submitted", digest
    _save(draft, folder)
    return True


def _origin(read: Callable[[str], str], write: Callable[[str], None]) -> Origin:
    write("판정 출처를 선택하세요. 사례가 합성이어도 사람이 직접 판정하면 1입니다.")
    while True:
        choice = read("[1] 사람이 직접 작성  [2] 합성 테스트: ").strip()
        if choice in {"1", "2"}:
            return "human" if choice == "1" else "synthetic"
        write("1 또는 2를 입력하세요.")


def _reason(read: Callable[[str], str], write: Callable[[str], None]) -> str:
    while True:
        reason = read("원문·규칙에 근거한 이유 (한 줄, 중단은 Ctrl+C): ").strip()
        if reason and len(reason) <= REASON_LIMIT:
            return reason
        write(f"이유는 1~{REASON_LIMIT}자로 입력해야 합니다.")


def _show(
    study: Study, draft: Draft, write: Callable[[str], None], *, sources: bool
) -> None:
    item = study.items[draft.index]
    answered = sum(a.label is not None for a in draft.answers)
    write(
        f"\n진행 {answered}/{len(study.items)} · {draft.index + 1}번 · {item.item_id}"
    )
    write(f"사례: {item.case_id} · 규칙: {item.rule_id}")
    if sources:
        artifacts = {a.artifact_id: a for a in study.artifacts}
        for reference in item.source_ids:
            write(f"\n[원문: {reference}]\n{artifacts[reference].text}")
    write(f"\n[AI 응답]\n{item.candidate}\n\n[판정 질문]\n{item.question}")
    previous = draft.answers[draft.index]
    if previous.label is not None:
        write(f"현재 판정: {previous.label}\n현재 이유: {previous.reason}")
    write("1=그렇다(yes) · 2=아니다(no) · 3=판단 유보(abstain)")
    write("b=이전 · n=다음 · u=미응답 · s=원문 · f=제출 · q=저장 후 종료")


def _publish_submission(folder: Path, content: bytes) -> None:
    """Sync all bytes, then atomically link a new final name without overwrite."""
    temporary = folder / f".submission-{uuid4().hex}.tmp"
    try:
        with temporary.open("xb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, folder / "submission.csv")
    finally:
        temporary.unlink(missing_ok=True)


def _submit(
    study: Study,
    draft: Draft,
    folder: Path,
    read: Callable[[str], str],
    write: Callable[[str], None],
) -> bool:
    missing = [i + 1 for i, a in enumerate(draft.answers) if a.label is None]
    if missing:
        write(f"미응답 {len(missing)}개가 있습니다. 첫 미응답: {missing[0]}번")
        return False
    counts = {
        label: sum(a.label == label for a in draft.answers)
        for label in ("yes", "no", "abstain")
    }
    write(
        f"제출 요약: {len(draft.answers)}개 · yes {counts['yes']} · no {counts['no']}"
        f" · 유보 {counts['abstain']}"
    )
    write("제출하면 원본 CSV를 보존합니다. 수정본은 새 작업 폴더에서 작성하세요.")
    if read("확인 후 submit 입력 (다른 입력은 취소): ").strip() != "submit":
        write("제출을 취소했습니다. 입력한 답은 저장되어 있습니다.")
        return False
    text = _csv(study, draft)
    _publish_submission(folder, text.encode("utf-8"))
    draft.status = "submitted"
    draft.submission_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _save(draft, folder)
    write(f"제출 완료: {folder / 'submission.csv'}")
    write("이 파일을 운영자에게 전달하세요. G0 통과 여부는 별도 평가에서 계산합니다.")
    return True


def _loop(
    study: Study,
    draft: Draft,
    folder: Path,
    read: Callable[[str], str],
    write: Callable[[str], None],
) -> int:
    show_sources = True
    while True:
        _show(study, draft, write, sources=show_sources)
        command = read("선택: ").strip().lower()
        previous_item = study.items[draft.index]
        previous_context = (previous_item.case_id, previous_item.source_ids)
        if command in CHOICES:
            answer = Answer(
                item_id=study.items[draft.index].item_id,
                label=CHOICES[command],
                reason=_reason(read, write),
            )
            draft.answers[draft.index] = answer
            draft.index = min(draft.index + 1, len(study.items) - 1)
            _save(draft, folder)
            write("저장했습니다.")
        elif command in {"b", "n"}:
            draft.index = max(
                0,
                min(draft.index + (-1 if command == "b" else 1), len(study.items) - 1),
            )
            _save(draft, folder)
        elif command == "u":
            missing = [i for i, a in enumerate(draft.answers) if a.label is None]
            draft.index = next(
                (i for i in missing if i > draft.index),
                missing[0] if missing else draft.index,
            )
            _save(draft, folder)
        elif command == "s":
            _show(study, draft, write, sources=True)
        elif command == "q":
            _save(draft, folder)
            write("초안을 저장했습니다. 같은 명령으로 재개할 수 있습니다.")
            return 2
        elif command == "f":
            if _submit(study, draft, folder, read, write):
                return 0
        else:
            write("1/2/3 또는 안내된 이동·저장 명령을 입력하세요.")
        next_item = study.items[draft.index]
        show_sources = (next_item.case_id, next_item.source_ids) != previous_context


@contextmanager
def session_lock(folder: Path) -> Iterator[None]:
    """OS-held lock is released even if the process dies; no stale PID recovery."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".session.lock").open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0, 2)
                if handle.tell() == 0:
                    handle.write(b"0")
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise LabelingError(
                "다른 창에서 이 폴더를 사용 중입니다. 그 창을 닫고 재개하세요."
            ) from exc
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def run_session(
    study: Study,
    reviewer: str,
    folder: Path,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> int:
    with session_lock(folder):
        return _run_locked(study, reviewer, folder, read=read, write=write)


def _run_locked(
    study: Study,
    reviewer: str,
    folder: Path,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> int:
    """0=submitted, 2=saved/incomplete. Invalid session data raises ValueError."""
    if not reviewer or not all(c.isalnum() or c in "-_" for c in reviewer):
        raise LabelingError("평가자 ID는 문자·숫자·하이픈·밑줄만 사용하세요.")
    output = write

    def safe_write(text: str) -> None:
        output(_safe_text(text))

    safe_write(f"FDE 라벨링 · {study.study_id} · 평가자 {reviewer}")
    safe_write("각 판정 질문에 답하세요. 상대 판정·Judge 결과는 보지 마세요.")
    safe_write(f"사례 출처: {study.source_origin}\n\n[공통 안내]\n{study.guideline}")
    draft: Draft | None = None
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "draft.json"
        if path.exists():
            draft = Draft.model_validate(
                json.loads(
                    path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object
                )
            )
            _validate_draft(draft, study, reviewer)
        else:
            if (folder / "submission.csv").exists():
                raise LabelingError(
                    "초안 없이 제출 파일만 있습니다. 새 작업 폴더를 선택하세요."
                )
            draft = Draft(
                study_hash=study_hash(study),
                reviewer_id=reviewer,
                origin=_origin(read, safe_write),
                answers=[Answer(item_id=i.item_id) for i in study.items],
            )
            _save(draft, folder)
        if _seal_existing(study, draft, folder):
            safe_write(
                f"이미 제출 완료: {folder / 'submission.csv'} · 원본을 보존합니다."
            )
            return 0
        return _loop(study, draft, folder, read, safe_write)
    except (EOFError, KeyboardInterrupt):
        if draft is not None:
            _save(draft, folder)
        safe_write("입력을 중단했습니다. 마지막으로 완료한 답까지 저장했습니다.")
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--reviewer", required=True, help="평가자 식별자")
    parser.add_argument(
        "--work-dir", required=True, type=Path, help="초안과 제출 원본 보관 폴더"
    )
    args = parser.parse_args()
    try:
        study = read_study(args.study.read_bytes().decode("utf-8-sig"))
        return run_session(study, args.reviewer, args.work_dir)
    except (OSError, ValueError, csv.Error) as exc:
        message = (
            str(exc)
            if isinstance(exc, LabelingError)
            else ("자료 형식과 폴더 접근 권한을 확인하세요. " + type(exc).__name__)
        )
        print(_safe_text(message), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
