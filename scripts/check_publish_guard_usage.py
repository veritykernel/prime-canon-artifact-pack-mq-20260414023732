#!/usr/bin/env python3
from __future__ import annotations

import re
import stat
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(".").resolve()

ALLOWLIST = {
    "scripts/publish_guard.sh",
    "scripts/publish_guard_commit.sh",
    "scripts/publish_rendered_subject.sh",
    "scripts/publish_rendered_subject_commit.sh",
    "scripts/check_publish_guard_usage.py",
}

PUBLISH_PATTERNS = [
    r'\bcp\s+["\']?views/rendered/',
    r'\brsync\b.*views/rendered/',
    r'\bmv\s+["\']?views/rendered/',
    r'\bscp\b.*views/rendered/',
    r'/Users/Shared/nuum-work/stage/.*\.rendered\.md',
]

MAX_SCRIPT_BYTES = 1024 * 1024

def is_suspicious_publish_script(text: str) -> bool:
    return any(re.search(pattern, text, flags=re.MULTILINE) for pattern in PUBLISH_PATTERNS)

def check(repo: Path) -> list[str]:
    bad = []
    script_dir = repo / "scripts"
    if not script_dir.is_dir() or script_dir.is_symlink():
        return ["scripts: missing or symlinked"]
    for path in sorted(script_dir.rglob("*")):
        if path.is_dir() and not path.is_symlink():
            continue
        rel = path.relative_to(repo).as_posix()
        if "__pycache__" in path.parts:
            bad.append(f"{rel}: bytecode in source tree")
            continue
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_SCRIPT_BYTES:
            bad.append(f"{rel}: script is not a bounded regular file")
            continue
        if rel in ALLOWLIST:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if is_suspicious_publish_script(text):
            bad.append(f"{rel}: unguarded publication pattern")
    return bad


def main() -> None:
    bad = check(REPO)
    if bad:
        print("publish guard usage check failed:", file=sys.stderr)
        for rel in bad:
            print(rel, file=sys.stderr)
        raise SystemExit(1)
    print("publish guard usage check passed")

if __name__ == "__main__":
    main()
