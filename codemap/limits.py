"""Shared ingestion policy for the command line and managed indexes."""
from pathlib import Path
import os
from fnmatch import fnmatchcase


def positive(name, default):
    value = int(os.getenv("CODEMAP_" + name, default))
    if value <= 0:
        raise ValueError(f"CODEMAP_{name} must be positive")
    return value


def eligible_files(root, excluded_dirs):
    cap = positive("MAX_FILE_BYTES", 2 * 1024**2)
    total_cap = positive("MAX_SOURCE_BYTES", 100 * 1024**2)
    count_cap = positive("MAX_FILES", 10000)
    patterns = ["secrets.py", "credentials.py", "local_settings.py"]
    patterns.extend(p.strip() for p in os.getenv("CODEMAP_EXCLUDE", "").split(",")
                    if p.strip())

    def excluded(p):
        rel = p.relative_to(root).as_posix().lower()
        return p.is_symlink() or any(
            fnmatchcase(rel, pat.lower()) or fnmatchcase(p.name.lower(), pat.lower())
            for pat in patterns
        )

    def fail(error):
        raise error

    count = total = 0
    for folder, dirs, names in os.walk(root, onerror=fail, followlinks=False):
        base = Path(folder)
        dirs[:] = sorted(n for n in dirs if n not in excluded_dirs
                         and n != ".codemap_workspace" and not excluded(base / n))
        for name in sorted(names):
            p = base / name
            if not name.endswith(".py") or excluded(p) or not p.is_file():
                continue
            size = p.stat().st_size
            count += 1
            total += size
            if size > cap:
                raise ValueError(f"File exceeds CODEMAP_MAX_FILE_BYTES: {p.relative_to(root)}")
            if count > count_cap or total > total_cap:
                raise ValueError("Repository exceeds Python file count or source byte limit")
            yield p
