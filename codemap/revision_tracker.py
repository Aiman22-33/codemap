
import hashlib
import json
import subprocess

from pathlib import Path
from datetime import datetime, timezone

from .file_metadata import scan_repository_files

from .metadata_store import (
    set_index_metadata,
    get_index_metadata
)


def run_git_command(root, arguments):
    """Read Git metadata without executing repository code."""

    try:

        result = subprocess.run(
            ["git", "-C", str(root), *arguments],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        if result.returncode == 0:

            return result.stdout.strip()

    except (
        OSError,
        subprocess.TimeoutExpired
    ):

        pass

    return None


def calculate_repository_fingerprint(metadata):
    """Calculate a deterministic content fingerprint."""

    records = [
        {
            "path": path,
            "content_hash": metadata[path]["content_hash"]
        }

        for path in sorted(metadata)
    ]

    serialized = json.dumps(
        records,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def get_repository_revision(
    repository_root,
    metadata=None
):
    """Collect Git and indexed Python content information."""

    root = Path(repository_root).resolve()

    if not root.is_dir():

        raise FileNotFoundError(
            f"Repository not found: {root}"
        )

    if metadata is None:

        metadata = scan_repository_files(root)

    fingerprint = calculate_repository_fingerprint(
        metadata
    )

    git_root = run_git_command(
        root,
        ["rev-parse", "--show-toplevel"]
    )

    is_git = (
        git_root is not None
        and Path(git_root).resolve() == root
    )

    commit = None
    branch = None
    dirty = None

    if is_git:

        commit = run_git_command(
            root,
            ["rev-parse", "HEAD"]
        )

        branch = run_git_command(
            root,
            ["symbolic-ref", "--short", "HEAD"]
        )

        status = run_git_command(
            root,
            [
                "-c", "core.fsmonitor=false",
                "status",
                "--porcelain",
                "--untracked-files=normal",
                "--ignore-submodules=all"
            ]
        )

        if status is not None:

            dirty = bool(status)

    return {
        "repository_root": str(root),
        "is_git_repository": is_git,
        "git_commit": commit,
        "git_branch": branch,
        "git_dirty": dirty,
        "content_fingerprint": fingerprint,
        "file_count": len(metadata),
        "captured_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def save_repository_revision(conn, revision):
    """Persist repository revision information."""

    set_index_metadata(
        conn,
        "repository_revision",
        json.dumps(
            revision,
            sort_keys=True
        )
    )


def load_repository_revision(conn):
    """Retrieve stored repository revision information."""

    value = get_index_metadata(
        conn,
        "repository_revision"
    )

    if value is None:

        return None

    return json.loads(value)


def compare_repository_revisions(
    indexed_revision,
    current_revision
):
    """Compare indexed and current repository versions."""

    if indexed_revision is None:

        return {
            "status": "unknown",
            "content_changed": None,
            "commit_changed": None,
            "branch_changed": None
        }

    content_changed = (
        indexed_revision["content_fingerprint"]
        != current_revision["content_fingerprint"]
    )

    commit_changed = (
        indexed_revision.get("git_commit")
        != current_revision.get("git_commit")
    )

    branch_changed = (
        indexed_revision.get("git_branch")
        != current_revision.get("git_branch")
    )

    return {
        "status": (
            "outdated"
            if content_changed
            else "current"
        ),
        "content_changed": content_changed,
        "commit_changed": commit_changed,
        "branch_changed": branch_changed
    }
