#!/usr/bin/env python3
"""Copy the tracked public template from a checkout into an empty project."""

import argparse
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("jarvis-onboarding", "jarvis-audience-research", "jarvis-content-plan")
REQUIRED = {
    "AGENTS.md", "CLAUDE.md", "INSTALL.md", "README.md", ".gitignore",
    "scripts/profile-path.py",
    *(f"{folder}/skills/{skill}/SKILL.md"
      for folder in (".agents", ".claude") for skill in SKILLS),
}


def install(target):
    if not target.is_dir() or any(target.iterdir()):
        raise ValueError(f"Нужна открытая пустая папка проекта: {target}")

    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached"],
        check=True, stdout=subprocess.PIPE,
    )
    paths = sorted({os.fsdecode(name) for name in result.stdout.split(b"\0") if name})
    missing = REQUIRED.difference(paths)
    if missing:
        raise ValueError("Шаблон неполный: " + ", ".join(sorted(missing)))

    for name in paths:
        relative = Path(name)
        source = ROOT / relative
        if (relative.is_absolute() or ".." in relative.parts
                or relative.parts[0] in {".git", "local"}
                or any((ROOT / p).is_symlink() for p in relative.parents)
                or not stat.S_ISREG(source.lstat().st_mode)):
            raise ValueError(f"Недопустимый путь в шаблоне: {name}")

    files, directories = [], []
    try:
        for name in paths:
            source, destination = ROOT / name, target / name
            for parent in reversed(destination.relative_to(target).parents):
                directory = target / parent
                if directory != target and directory not in directories:
                    directory.mkdir()
                    directories.append(directory)
            with source.open("rb") as original, destination.open("xb") as copy:
                files.append(destination)
                shutil.copyfileobj(original, copy)
            shutil.copymode(source, destination)
        for name in REQUIRED:
            if not (target / name).is_file():
                raise OSError(f"Файл не скопирован: {name}")
    except OSError:
        # Roll back only entries created by this invocation.
        for path in reversed(files):
            path.unlink(missing_ok=True)
        for directory in reversed(directories):
            try:
                directory.rmdir()
            except OSError:
                pass
        raise
    print(f"Установлено файлов: {len(files)}. Папка проекта: {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    try:
        install(parser.parse_args().target.resolve(strict=True))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Установка остановлена. {error}", file=sys.stderr)
        sys.exit(1)
