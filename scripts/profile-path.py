#!/usr/bin/env python3
"""Identify the active profile without printing or changing its content."""

import hashlib
import json
from pathlib import Path
import sys

NAMES = ("USER.md", "SOUL.md", "GOALS.md", "MEMORY.md")
# Fingerprints of the public, unchanged root templates from the legacy release.
ROOT_TEMPLATES = {
    'USER.md': '4e5c15edc04480a1ca824fc927c6d7d45984a2ea4ad5827ac786085649d08943',
    'SOUL.md': '1e7ee3e9b941cb55cbd211dcebe72686af26eebdf5a7c656669bc999213bf150',
    'GOALS.md': '103da72cbeef0bc89aa544f2b279614cd2cdec85c96e7f0bbd64ad2a3d3b2943',
    'MEMORY.md': '059f7eea3ab3e3852de0016c0135f3c638b0ac2c3d0917ec7feb64cd97f0d065',
}


def contains_profile(directory, templates):
    for name in NAMES:
        path = directory / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8-sig").strip()
        if text and hashlib.sha256(text.encode()).hexdigest() != templates.get(name):
            return True
    return False


def profile(project):
    has_local = contains_profile(project / "local", {})
    has_legacy = contains_profile(project, ROOT_TEMPLATES)
    if has_local and has_legacy:
        return {"status": "conflict", "profiles": ["local", "."]}
    prefix = Path("local") if has_local or not has_legacy else Path(".")
    return {
        "status": "local" if has_local else "legacy" if has_legacy else "new",
        "files": {name: (prefix / name).as_posix() for name in NAMES},
        "memory": (prefix / "memory").as_posix(),
        "knowledge": (prefix / "knowledge").as_posix(),
    }


if __name__ == "__main__":
    try:
        print(json.dumps(profile(Path.cwd())))
    except (OSError, UnicodeError) as error:
        print(f"Профиль не прочитан: {error}", file=sys.stderr)
        sys.exit(1)
