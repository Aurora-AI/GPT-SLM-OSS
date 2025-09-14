#!/usr/bin/env python3
"""Simple import grouper to reorder import blocks into stdlib/third-party/local groups.
This is a minimal helper when isort isn't available in the environment. It does not
replace isort but helps auto-fix common unsorted-imports issues for the audit.
"""
from pathlib import Path
from typing import List

STD_LIBS = set(
    [
        "os",
        "sys",
        "math",
        "json",
        "hashlib",
        "uuid",
        "time",
        "pathlib",
        "tempfile",
        "subprocess",
    ]
)

THIRD_PARTY_HINTS = (
    "fastapi",
    "pydantic",
    "sqlalchemy",
    "sqlmodel",
    "confluent_kafka",
    "prometheus_fastapi_instrumentator",
)


def classify_import(line: str) -> str:
    if line.startswith("from __future__"):
        return "future"
    # crude heuristic
    for lib in THIRD_PARTY_HINTS:
        if lib in line:
            return "third"
    for s in STD_LIBS:
        if line.startswith("import " + s) or line.startswith("from " + s):
            return "stdlib"
    # fallback: if starts with 'from aurora_' or 'from aurora', treat as local
    if "aurora" in line or line.startswith("from ."):
        return "local"
    return "third"


def fix_file(path: Path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    # find top import block (from start until first blank line after some imports)
    start = None
    end = None
    for idx, line in enumerate(lines[:200]):
        if line.strip().startswith("import ") or line.strip().startswith("from "):
            if start is None:
                start = idx
            end = idx
        elif start is not None and line.strip() == "":
            end = idx
            break
    if start is None:
        return False
    if end is None:
        end = start
    block = lines[start : end + 1]
    # separate docstring or comments at top
    before = lines[:start]
    after = lines[end + 1 :]
    # classify and group
    future = []
    stdlib = []
    third = []
    local = []
    others = []
    for line in block:
        s = line.strip()
        if s == "":
            continue
        c = classify_import(s)
        if c == "future":
            future.append(line)
        elif c == "stdlib":
            stdlib.append(line)
        elif c == "third":
            third.append(line)
        elif c == "local":
            local.append(line)
        else:
            others.append(line)
    new_block: List[str] = []
    if future:
        new_block.extend(future)
        new_block.append("")
    if stdlib:
        new_block.extend(sorted(set(stdlib)))
        new_block.append("")
    if third:
        new_block.extend(sorted(set(third)))
        new_block.append("")
    if local:
        new_block.extend(sorted(set(local)))
        new_block.append("")
    # strip trailing blank
    while new_block and new_block[-1] == "":
        new_block.pop()
    new_text = "\n".join(before + new_block + [""] + after)
    if new_text != text:
        path.write_text(new_text, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    import sys

    files = sys.argv[1:]
    changed = []
    for f in files:
        p = Path(f)
        if p.exists():
            ok = fix_file(p)
            if ok:
                changed.append(f)
    if changed:
        print("Fixed:", "\n".join(changed))
        raise SystemExit(0)
    else:
        print("No changes")
        raise SystemExit(0)
