"""Reusable human-facing CLI: real transcripts and persistent session behavior."""

import csv
import io
from pathlib import Path
from typing import Any

import pytest

from server.evaluation.collection import Study, read_submission, study_hash
from server.evaluation.label import run_session

pytestmark = pytest.mark.unit


def study() -> Study:
    fixture = (
        Path(__file__).parents[2]
        / "src/server/evaluation/fixtures/collection-study-v1.json"
    )
    data = Study.model_validate_json(fixture.read_text())
    return data.model_copy(update={"items": data.items[:2]})


def run(
    data: Study, folder: Path, answers: list[str], *, reviewer: str = "expert-a"
) -> tuple[int, str]:
    entries = iter(answers)
    output: list[str] = []

    def read(prompt: str) -> str:
        output.append(prompt)
        try:
            return next(entries)
        except StopIteration as exc:
            raise EOFError from exc

    code = run_session(data, reviewer, folder, read=read, write=output.append)
    return code, "\n".join(output)


def test_evaluator_can_complete_without_editing_csv_columns(tmp_path: Path) -> None:
    code, transcript = run(
        study(),
        tmp_path,
        [
            "1",
            "1",
            "원문으로 지원되지 않는 단정이다.",
            "3",
            "반복 여부를 결정할 정보가 부족하다.",
            "f",
            "submit",
        ],
    )
    assert code == 0
    assert study().items[0].question in transcript
    assert study().items[0].candidate in transcript
    assert "제출 완료" in transcript
    text = (tmp_path / "submission.csv").read_bytes().decode()
    parsed = read_submission(study(), text)
    assert parsed.origin == "human" and parsed.reviewer_id == "expert-a"
    assert [r["label"] for r in parsed.rows.values()] == ["yes", "abstain"]
    assert all(r["study_hash"] == study_hash(study()) for r in parsed.rows.values())


def test_save_and_resume_preserves_answers_and_reviewer(tmp_path: Path) -> None:
    assert run(study(), tmp_path, ["1", "2", "그러한 단정은 없다.", "q"])[0] == 2
    assert not (tmp_path / "submission.csv").exists()
    code, transcript = run(study(), tmp_path, ["3", "정보가 부족하다.", "f", "submit"])
    assert code == 0 and "1/2" in transcript
    with pytest.raises(ValueError):
        run(study(), tmp_path, [], reviewer="someone-else")


def test_missing_answers_and_empty_reason_cannot_be_submitted(tmp_path: Path) -> None:
    code, transcript = run(
        study(), tmp_path, ["1", "f", "1", "", "필수 근거", "f", "q"]
    )
    assert code == 2 and not (tmp_path / "submission.csv").exists()
    assert "미응답" in transcript and "이유" in transcript


def test_previous_answer_can_be_edited_before_submission(tmp_path: Path) -> None:
    code, _ = run(
        study(),
        tmp_path,
        [
            "1",
            "1",
            "처음 이유",
            "b",
            "2",
            "수정된 이유",
            "2",
            "두 번째 이유",
            "f",
            "submit",
        ],
    )
    assert code == 0
    rows = list(csv.DictReader(io.StringIO((tmp_path / "submission.csv").read_text())))
    assert rows[0]["label"] == "no" and rows[0]["reason"] == "수정된 이유"


def test_eof_during_reason_never_commits_partial_answer(tmp_path: Path) -> None:
    assert run(study(), tmp_path, ["1", "1"])[0] == 2
    code, transcript = run(study(), tmp_path, ["q"])
    assert code == 2 and "0/2" in transcript


def test_submitted_file_is_sealed_and_reopening_cannot_overwrite(
    tmp_path: Path,
) -> None:
    assert (
        run(
            study(),
            tmp_path,
            ["2", "1", "test reason", "2", "test reason", "f", "submit"],
        )[0]
        == 0
    )
    original = (tmp_path / "submission.csv").read_bytes()
    assert run(study(), tmp_path, [])[0] == 0
    assert (tmp_path / "submission.csv").read_bytes() == original
    assert read_submission(study(), original.decode()).origin == "synthetic"


def test_foreign_study_and_control_characters_are_handled(tmp_path: Path) -> None:
    data = study()
    data.items[0] = data.items[0].model_copy(
        update={"candidate": "입력\x1b[2J숨은 제어\r문자"}
    )
    code, transcript = run(data, tmp_path, ["1", "s", "q"])
    assert code == 2 and "\x1b" not in transcript and "\r" not in transcript
    with pytest.raises(ValueError):
        run(study(), tmp_path, [])


def test_changed_draft_or_existing_csv_is_not_silently_reused(tmp_path: Path) -> None:
    import json

    assert run(study(), tmp_path, ["1", "1", "이유", "q"])[0] == 2
    draft_path = tmp_path / "draft.json"
    draft = json.loads(draft_path.read_text())
    draft["answers"][0]["item_id"] = "other-item"
    draft_path.write_text(json.dumps(draft))
    with pytest.raises(ValueError):
        run(study(), tmp_path, [])
    fresh = tmp_path / "preexisting"
    fresh.mkdir()
    (fresh / "submission.csv").write_text("do not overwrite")
    with pytest.raises(ValueError):
        run(study(), fresh, [])
    assert (fresh / "submission.csv").read_text() == "do not overwrite"


def test_actual_cli_runs_on_piped_input_and_preserves_submission(
    tmp_path: Path,
) -> None:
    import json
    import os
    import subprocess
    import sys

    data = study()
    source = tmp_path / "study.json"
    source.write_text(json.dumps(data.model_dump(mode="json")))
    command = [
        sys.executable,
        "-m",
        "server.evaluation.label",
        str(source),
        "--reviewer",
        "test-rater",
        "--work-dir",
        str(tmp_path / "session"),
    ]
    env = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
    first = subprocess.run(
        command,
        input="2\n1\n합성 실행 확인\n2\n합성 실행 확인\nf\nsubmit\n",
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert first.returncode == 0 and "제출 완료" in first.stdout
    second = subprocess.run(
        command, input="", capture_output=True, text=True, env=env, check=False
    )
    assert second.returncode == 0 and "이미 제출 완료" in second.stdout
    assert (
        read_submission(data, (tmp_path / "session/submission.csv").read_text()).origin
        == "synthetic"
    )
    (tmp_path / "session/submission.csv").write_text("corrupted")
    invalid = subprocess.run(
        command, input="", capture_output=True, text=True, env=env, check=False
    )
    assert invalid.returncode == 3 and "Traceback" not in invalid.stderr


def test_one_assignment_folder_cannot_have_two_active_sessions(tmp_path: Path) -> None:
    from server.evaluation.label import session_lock

    with session_lock(tmp_path):
        with pytest.raises(ValueError):
            run(study(), tmp_path, ["1", "q"])


def test_changed_sources_inside_same_case_are_shown(tmp_path: Path) -> None:
    data = study()
    other = next(a for a in data.artifacts if a.artifact_id == "g0-answer-02")
    data.items[1] = data.items[1].model_copy(update={"source_ids": [other.artifact_id]})
    code, transcript = run(data, tmp_path, ["2", "1", "reason", "q"])
    assert code == 2 and other.text in transcript


def test_cancel_submission_keeps_complete_draft_editable(tmp_path: Path) -> None:
    assert (
        run(study(), tmp_path, ["1", "1", "reason", "2", "reason", "f", "cancel", "q"])[
            0
        ]
        == 2
    )
    assert not (tmp_path / "submission.csv").exists()
    assert run(study(), tmp_path, ["f", "submit"])[0] == 0


def test_interrupted_csv_write_leaves_session_resumable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert run(study(), tmp_path, ["2", "1", "reason", "2", "reason", "q"])[0] == 2
    original_open = Path.open

    class PartialWrite:
        def __init__(self, handle: Any) -> None:
            self.handle = handle

        def __enter__(self) -> "PartialWrite":
            self.handle.__enter__()
            return self

        def __exit__(self, *args: Any) -> Any:
            return self.handle.__exit__(*args)

        def write(self, data: bytes) -> None:
            self.handle.write(data[:32])
            self.handle.flush()
            raise KeyboardInterrupt

    def open_partial(path: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        handle = original_open(path, mode, *args, **kwargs)
        return (
            PartialWrite(handle)
            if "submission" in path.name and mode == "xb"
            else handle
        )

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", open_partial)
        assert run(study(), tmp_path, ["f", "submit"])[0] == 2
    assert not (tmp_path / "submission.csv").exists()
    assert run(study(), tmp_path, ["f", "submit"])[0] == 0


def test_cli_explains_foreign_assignment_without_echoing_payload(
    tmp_path: Path,
) -> None:
    import json
    import os
    import subprocess
    import sys

    assert run(study(), tmp_path, ["2", "q"])[0] == 2
    source = tmp_path / "study.json"
    source.write_text(json.dumps(study().model_dump(mode="json")))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "server.evaluation.label",
            str(source),
            "--reviewer",
            "other",
            "--work-dir",
            str(tmp_path),
        ],
        input="",
        capture_output=True,
        text=True,
        env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
        check=False,
    )
    assert result.returncode == 3
    assert "다른 자료 또는 평가자" in result.stderr
