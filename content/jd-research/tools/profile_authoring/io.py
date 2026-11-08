"""Project paths and duplicate-safe JSON loading."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SCHEMA = ROOT / "schemas/job-profile.schema.json"

TEMPLATE = ROOT / "templates/jd-profile.md"

CATALOG = ROOT / "catalog/initial-mvp.json"



def load_json(path: Path) -> dict:
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"{path.name}: duplicate JSON key {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)



def project_file(relative: str) -> Path:
    target = (ROOT / relative).resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError(f"file must be inside project: {relative}")
    return target

