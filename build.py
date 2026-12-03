#!/usr/bin/env python3
"""Strip comments, docstrings, and blank lines from subject.py into build/subject.py."""
from io import StringIO
from pathlib import Path
import tokenize


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "subject.py"
TARGET = ROOT / "build" / "subject.py"


def strip_source(source):
    out = []
    prev_toktype = tokenize.INDENT
    last_lineno = -1
    last_col = 0

    for toktype, toktext, (sline, scol), (eline, ecol), _ in tokenize.generate_tokens(StringIO(source).readline):
        if toktype == tokenize.COMMENT:
            continue
        if toktype == tokenize.STRING and prev_toktype in (tokenize.INDENT, tokenize.NEWLINE, tokenize.ENCODING):
            continue

        if sline > last_lineno:
            last_col = 0
        if scol > last_col:
            out.append(" " * (scol - last_col))
        out.append(toktext)
        prev_toktype = toktype
        last_col = ecol
        last_lineno = eline

    lines = []
    for line in "".join(out).splitlines():
        if not line.strip():
            continue
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        lines.append(" " * (indent // 4) + stripped)
    return "\n".join(lines) + "\n"


def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    stripped = strip_source(source)
    TARGET.write_text(stripped, encoding="utf-8")
    print(f"{SOURCE.name} ({len(source)} bytes) -> {TARGET.relative_to(ROOT)} ({len(stripped)} bytes)")


if __name__ == "__main__":
    main()
