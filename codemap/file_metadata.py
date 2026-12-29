
import hashlib
from pathlib import Path

from .indexer import iter_py_files


def calculate_file_hash(file_path):
    """Calculate a SHA-256 fingerprint of a file."""

    path = Path(file_path)

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(65536),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_file_metadata(file_path, repository_root):
    """Collect metadata for a repository source file."""

    root = Path(repository_root).resolve()
    path = Path(file_path).resolve()

    relative_path = path.relative_to(root).as_posix()

    before = path.stat()

    content_hash = calculate_file_hash(path)

    after = path.stat()

    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise RuntimeError(
            f"File changed during scanning: {relative_path}"
        )

    return {
        "path": relative_path,
        "content_hash": content_hash,
        "size_bytes": after.st_size,
        "modified_at_ns": after.st_mtime_ns
    }


def scan_repository_files(repository_root):
    """Collect metadata for eligible Python files."""

    root = Path(repository_root).resolve()

    if not root.is_dir():

        raise FileNotFoundError(
            f"Repository not found: {root}"
        )

    metadata = {}

    for path in sorted(iter_py_files(root)):

        if path.is_symlink():
            continue

        record = get_file_metadata(path, root)

        metadata[record["path"]] = record

    return metadata
