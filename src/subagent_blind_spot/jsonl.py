"""JSONL files: one JSON object per line."""

import json
from pathlib import Path


def read_jsonl(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line]


def write_jsonl(path: str | Path, rows: list[dict], mode: str = "w") -> None:
    with Path(path).open(mode) as f:
        f.write("".join(json.dumps(row) + "\n" for row in rows))
