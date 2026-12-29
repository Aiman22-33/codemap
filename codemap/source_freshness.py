
import re
import hashlib

from pathlib import Path

from .file_metadata import scan_repository_files

from .change_detector import detect_file_changes

from .metadata_store import load_file_metadata


def has_file_metadata(conn):
    """Check whether the database supports file metadata."""

    row = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'file_metadata'
    """).fetchone()

    return row is not None


def check_repository_freshness(conn, repository_root):
    """Compare indexed files with the current repository."""

    if not has_file_metadata(conn):

        return {
            "status": "unknown",
            "message": "Repository must be re-indexed."
        }

    previous = load_file_metadata(conn)

    current = scan_repository_files(repository_root)

    changes = detect_file_changes(
        previous,
        current
    )

    return {
        "status": (
            "outdated"
            if changes["summary"]["has_changes"]
            else "current"
        ),
        **changes
    }


def check_file_freshness(
    conn,
    repository_root,
    relative_path
):
    """Check whether an indexed source file is current."""

    root = Path(repository_root).resolve()

    relative = Path(relative_path)

    result = {
        "path": relative_path,
        "status": "unknown",
        "indexed_hash": None,
        "current_hash": None,
        "line_count": None,
        "message": ""
    }

    if relative.is_absolute() or ".." in relative.parts:

        result["status"] = "invalid_path"

        result["message"] = "Unsafe source path."

        return result

    path = root / relative

    if path.is_symlink() or not path.resolve().is_relative_to(root):

        result["status"] = "invalid_path"

        result["message"] = "Unsafe source path."

        return result

    if not path.is_file():

        result["status"] = "missing"

        result["message"] = "Source file no longer exists."

        return result

    if not has_file_metadata(conn):

        result["message"] = "File metadata unavailable."

        return result

    row = conn.execute("""
        SELECT content_hash
        FROM file_metadata
        WHERE path = ?
    """, (relative.as_posix(),)).fetchone()

    if row is None:

        result["message"] = "Source file is not indexed."

        return result

    try:

        raw = path.read_bytes()

    except OSError:

        result["status"] = "unavailable"

        result["message"] = "Source file cannot be read."

        return result

    current_hash = hashlib.sha256(raw).hexdigest()

    indexed_hash = row["content_hash"]

    result["indexed_hash"] = indexed_hash

    result["current_hash"] = current_hash

    result["line_count"] = len(
        raw.decode(
            "utf-8",
            errors="ignore"
        ).splitlines()
    )

    if indexed_hash == current_hash:

        result["status"] = "current"

        result["message"] = "Source matches indexed content."

    else:

        result["status"] = "outdated"

        result["message"] = "Source changed after indexing."

    return result


def validate_source_reference(
    conn,
    repository_root,
    reference
):
    """Validate a Python source reference and its freshness."""

    match = re.fullmatch(
        r"(.+\.py):(\d+)(?:-(\d+))?",
        reference.strip()
    )

    if match is None:

        return {
            "reference": reference,
            "status": "invalid_reference",
            "valid": False,
            "message": "Invalid source reference format."
        }

    path = match.group(1)

    start_line = int(match.group(2))

    end_line = int(
        match.group(3) or match.group(2)
    )

    if start_line < 1 or end_line < start_line:

        return {
            "reference": reference,
            "status": "invalid_range",
            "valid": False,
            "message": "Invalid source line range."
        }

    freshness = check_file_freshness(
        conn,
        repository_root,
        path
    )

    result = {
        **freshness,
        "reference": reference,
        "start_line": start_line,
        "end_line": end_line,
        "valid": False
    }

    if freshness["status"] != "current":

        return result

    if end_line > freshness["line_count"]:

        result["status"] = "invalid_range"

        result["message"] = (
            "Reference exceeds source file length."
        )

        return result

    result["valid"] = True

    result["message"] = (
        "Source is current and line range is valid."
    )

    return result


def validate_source_references(
    conn,
    repository_root,
    references
):
    """Validate multiple source references."""

    results = [
        validate_source_reference(
            conn,
            repository_root,
            reference
        )

        for reference in references
    ]

    valid_count = sum(
        item["valid"]
        for item in results
    )

    total = len(results)

    return {
        "total_references": total,
        "valid_references": valid_count,
        "invalid_references": total - valid_count,
        "freshness_rate": (
            round(valid_count / total * 100, 2)
            if total
            else None
        ),
        "passed": total > 0 and valid_count == total,
        "details": results
    }
