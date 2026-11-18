"""Import original SQLite records once, leaving both original databases intact."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


class HistoryConflict(RuntimeError):
    pass


def import_history(target: Path, sources: dict[str, Path]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        os.close(descriptor)

    with closing(sqlite3.connect(target, timeout=10)) as dest, dest:
        dest.execute("BEGIN IMMEDIATE")
        dest.execute(
            "CREATE TABLE IF NOT EXISTS interviews "
            "(id TEXT PRIMARY KEY, record TEXT NOT NULL)"
        )
        dest.execute(
            "CREATE TABLE IF NOT EXISTS imported_interview_stores "
            "(source TEXT PRIMARY KEY)"
        )
        for label, original in sources.items():
            if not original.is_file() or original.resolve() == target.resolve():
                continue
            if dest.execute(
                "SELECT 1 FROM imported_interview_stores WHERE source=?", (label,)
            ).fetchone():
                continue
            # SQLite's read transaction includes committed WAL records. Do not copy
            # live database files or change their journal mode/contents.
            with closing(
                sqlite3.connect(
                    original.resolve().as_uri() + "?mode=ro", uri=True, timeout=10
                )
            ) as source:
                source.execute("BEGIN")
                if source.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise RuntimeError(f"{label} 면접 DB 무결성 검사가 실패했습니다.")
                for ident, record in source.execute(
                    "SELECT id, record FROM interviews"
                ):
                    existing = dest.execute(
                        "SELECT record FROM interviews WHERE id=?", (ident,)
                    ).fetchone()
                    if existing is None:
                        dest.execute(
                            "INSERT INTO interviews VALUES (?,?)", (ident, record)
                        )
                    elif existing[0] != record and json.dumps(
                        json.loads(existing[0]), sort_keys=True
                    ) != json.dumps(json.loads(record), sort_keys=True):
                        raise HistoryConflict(
                            f"{label}에 같은 ID의 다른 기록이 있습니다. 이번 이전은 취소했습니다. "
                            "FDE_INTERVIEW_DB_PATH로 열 DB를 직접 선택할 수 있습니다."
                        )
            dest.execute("INSERT INTO imported_interview_stores VALUES (?)", (label,))
