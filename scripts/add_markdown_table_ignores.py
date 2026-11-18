#!/usr/bin/env python3
"""Add Prettier ignore comments before tables in tracked Markdown files."""

import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IGNORE = "<!--prettier-ignore-->"
SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


def add_ignores(text: str) -> tuple[str, int]:
    lines = text.splitlines()
    result = []
    inserted = 0

    for index, line in enumerate(lines):
        is_table = (
            index + 1 < len(lines)
            and "|" in line
            and SEPARATOR.fullmatch(lines[index + 1])
        )
        if is_table and (index == 0 or lines[index - 1].strip() != IGNORE):
            result.append(IGNORE)
            inserted += 1
        result.append(line)

    newline = "\r\n" if "\r\n" in text else "\n"
    output = newline.join(result)
    if text.endswith(("\n", "\r")):
        output += newline
    return output, inserted


def main() -> None:
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--", "*.md"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    updated = directives = 0

    for name in tracked:
        path = ROOT / name
        original = path.read_text(encoding="utf-8")
        revised, count = add_ignores(original)
        if count:
            path.write_text(revised, encoding="utf-8")
            updated += 1
            directives += count

    print(
        f"Updated {updated} Markdown file(s); inserted {directives} ignore directive(s)."
    )


if __name__ == "__main__":
    main()
