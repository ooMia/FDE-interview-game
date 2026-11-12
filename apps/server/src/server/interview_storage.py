"""Local, transactional interview snapshots. No model work is resumed on load."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

from fde_profile import JobProfile
from pydantic import Field, ValidationError

from .api.contracts import (
    InterviewCreate,
    InterviewResult,
    InterviewSnapshot,
    InterviewSummary,
)
from .ollama_types import Contract


class InterviewStorageError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("면접 기록 저장소를 읽거나 저장하지 못했습니다.")


class StoredInterview(Contract):
    schema_version: Literal[1] = 1
    summary: InterviewSummary
    snapshot: InterviewSnapshot
    result: InterviewResult
    profile: dict[str, Any]
    configuration: InterviewCreate
    model_calls: list[dict[str, Any]]
    feedback_calls: list[dict[str, Any]] = Field(default_factory=list)
    resume_requests: list[str] = Field(default_factory=list)

    def export(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "interview_id": self.snapshot.interview_id,
            "storage": "local_sqlite",
            "evaluation_policy": "development-v0.2",
            "evaluation_status": "ungraded",
            "materials_text": self.configuration.materials_text,
            "profile": self.profile,
            "configuration": self.configuration.model_dump(mode="json"),
            "snapshot": self.snapshot.model_dump(mode="json"),
            "model_calls": self.model_calls,
            "feedback_calls": self.feedback_calls,
            "result": self.result.model_dump(mode="json"),
            "missing_evaluation_inputs": ["raw_job_description", "semantic_judgments"],
        }


class InterviewStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with self._connect() as connection:
                connection.execute("PRAGMA secure_delete=ON")
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS interviews "
                    "(id TEXT PRIMARY KEY, record TEXT NOT NULL)"
                )
        except (OSError, sqlite3.Error) as exc:
            raise InterviewStorageError() from exc

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            with connection:
                connection.execute("PRAGMA secure_delete=ON")
                yield connection
        finally:
            connection.close()

    def load(self) -> dict[str, StoredInterview]:
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    "SELECT id, record FROM interviews"
                ).fetchall()
            records: dict[str, StoredInterview] = {}
            for ident, text in rows:
                value = StoredInterview.model_validate_json(text)
                JobProfile.model_validate(value.profile)
                if not (
                    ident
                    == value.summary.interview_id
                    == value.snapshot.interview_id
                    == value.result.interview_id
                ):
                    raise ValueError("record identity mismatch")
                records[ident] = value
            return records
        except (sqlite3.Error, ValidationError, ValueError) as exc:
            raise InterviewStorageError() from exc

    def save(self, value: StoredInterview) -> None:
        try:
            with self._connect() as connection:
                connection.execute(
                    "INSERT INTO interviews(id, record) VALUES (?, ?) "
                    "ON CONFLICT(id) DO UPDATE SET record=excluded.record",
                    (value.snapshot.interview_id, value.model_dump_json()),
                )
        except sqlite3.Error as exc:
            raise InterviewStorageError() from exc

    def delete(self, ident: str) -> None:
        try:
            with self._connect() as connection:
                connection.execute("DELETE FROM interviews WHERE id = ?", (ident,))
        except sqlite3.Error as exc:
            raise InterviewStorageError() from exc
