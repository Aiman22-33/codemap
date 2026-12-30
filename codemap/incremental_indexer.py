
import os
import sqlite3
import tempfile

from pathlib import Path
from time import perf_counter
from contextlib import closing

from filelock import FileLock

from .db import connect

from .file_metadata import scan_repository_files

from .change_detector import detect_file_changes

from .metadata_store import (
    SCHEMA_VERSION,
    initialize_metadata_schema,
    load_file_metadata,
    set_index_metadata,
    get_index_metadata
)

from .index_operations import (
    insert_indexed_file,
    remove_indexed_file,
    get_index_counts
)


from .embeddings import MODEL_NAME

from .revision_tracker import (
    get_repository_revision,
    save_repository_revision,
    load_repository_revision
)

INDEX_FORMAT_VERSION = "3"


def check_compatible_index(target, root, embed):
    """Check whether an existing index supports reuse."""

    if not target.is_file():
        return False

    uri = target.as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as conn:

        conn.row_factory = sqlite3.Row

        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table'"
            )
        }

        required = {
            "files",
            "symbols",
            "edges",
            "module_imports",
            "symbols_fts",
            "file_metadata",
            "index_metadata"
        }

        if not required.issubset(tables):
            return False

        expected = {
            "schema_version": SCHEMA_VERSION,
            "index_format_version": INDEX_FORMAT_VERSION,
            "repository_root": str(root),
            "embedding_enabled": str(bool(embed)).lower(),
            "embedding_model": MODEL_NAME if embed else "none"
        }

        for key, value in expected.items():

            if get_index_metadata(conn, key) != value:
                return False

        indexed_paths = {
            row["path"]
            for row in conn.execute(
                "SELECT path FROM files"
            )
        }

        metadata_paths = set(
            load_file_metadata(conn)
        )

        if indexed_paths != metadata_paths:
            return False

        if embed:

            missing = conn.execute(
                "SELECT COUNT(*) FROM symbols "
                "WHERE embedding IS NULL"
            ).fetchone()[0]

            if missing:
                return False

        return True


def copy_existing_database(source, destination):
    """Copy a consistent SQLite database snapshot."""

    uri = source.as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as original:

        with closing(
            sqlite3.connect(str(destination))
        ) as copied:

            original.backup(copied)


def generate_pending_embeddings(conn, pending):
    """Generate embeddings only for newly indexed symbols."""

    if not pending:
        return 0

    from .embeddings import embed_texts, to_blob

    texts = [
        text
        for _, text in pending
    ]

    vectors = list(embed_texts(texts))

    if len(vectors) != len(pending):

        raise RuntimeError(
            "Embedding result count mismatch."
        )

    updates = [
        (to_blob(vector), symbol_id)

        for (symbol_id, _), vector
        in zip(pending, vectors)
    ]

    conn.executemany(
        "UPDATE symbols SET embedding = ? WHERE id = ?",
        updates
    )

    return len(updates)


def validate_index(conn, embed):
    """Validate index integrity before publication."""

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if integrity != "ok":

        raise RuntimeError(
            "Database integrity check failed."
        )

    if conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall():

        raise RuntimeError(
            "Foreign key integrity check failed."
        )

    counts = get_index_counts(conn)

    fts_count = conn.execute(
        "SELECT COUNT(*) FROM symbols_fts"
    ).fetchone()[0]

    if fts_count != counts["symbols"]:

        raise RuntimeError(
            "Lexical index count mismatch."
        )

    missing_fts = conn.execute("""
        SELECT id FROM symbols

        EXCEPT

        SELECT rowid FROM symbols_fts
    """).fetchone()

    if missing_fts is not None:

        raise RuntimeError(
            "Lexical index symbol mismatch."
        )

    indexed_paths = {
        row["path"]
        for row in conn.execute(
            "SELECT path FROM files"
        )
    }

    if indexed_paths != set(
        load_file_metadata(conn)
    ):

        raise RuntimeError(
            "File metadata mismatch."
        )

    if embed:

        missing = conn.execute(
            "SELECT COUNT(*) FROM symbols "
            "WHERE embedding IS NULL"
        ).fetchone()[0]

        if missing:

            raise RuntimeError(
                "Some embeddings are missing."
            )

    return counts


def ensure_no_sidecars(target):
    """Avoid replacing a database with active sidecar files."""

    for suffix in ("-wal", "-shm", "-journal"):

        if Path(str(target) + suffix).exists():

            raise RuntimeError(
                "Target database has active SQLite sidecar files."
            )


def incremental_index_repo(
    root,
    db_path=".codemap.db",
    embed=True
):
    """Build or incrementally refresh a repository index."""

    started = perf_counter()

    root = Path(root).resolve()

    if not root.is_dir():

        raise FileNotFoundError(
            f"Repository not found: {root}"
        )

    target = Path(db_path).resolve()

    target.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    lock = FileLock(
        str(target) + ".lock",
        timeout=600
    )

    with lock:

        current = scan_repository_files(root)

        revision = get_repository_revision(
            root,
            metadata=current
        )

        compatible = check_compatible_index(
            target,
            root,
            embed
        )

        with tempfile.TemporaryDirectory(
            prefix=".codemap_incremental_",
            dir=target.parent
        ) as directory:

            temp_db = Path(directory) / "index.db"

            if compatible:

                copy_existing_database(
                    target,
                    temp_db
                )

            with closing(connect(temp_db)) as conn:

                with conn:

                    initialize_metadata_schema(conn)

                    previous = (
                        load_file_metadata(conn)
                        if compatible
                        else {}
                    )

                    changes = detect_file_changes(
                        previous,
                        current
                    )

                    summary = changes["summary"]

                    if compatible and not summary["has_changes"]:

                        mode = "unchanged"

                    elif compatible:

                        mode = "incremental"

                    else:

                        mode = "full"

                    pending = []

                    removed_symbols = 0

                    if mode != "unchanged":

                        for path in (
                            changes["deleted"]
                            + changes["modified"]
                        ):

                            removed = remove_indexed_file(
                                conn,
                                path
                            )

                            removed_symbols += removed["symbols"]

                        for path in (
                            changes["added"]
                            + changes["modified"]
                        ):

                            result = insert_indexed_file(
                                conn,
                                root,
                                current[path],
                                embed=embed
                            )

                            pending.extend(
                                result["pending_embeddings"]
                            )

                        generated = (
                            generate_pending_embeddings(
                                conn,
                                pending
                            )
                            if embed
                            else 0
                        )

                        set_index_metadata(
                            conn,
                            "index_format_version",
                            INDEX_FORMAT_VERSION
                        )

                        set_index_metadata(
                            conn,
                            "repository_root",
                            str(root)
                        )

                        set_index_metadata(
                            conn,
                            "embedding_enabled",
                            str(bool(embed)).lower()
                        )

                        set_index_metadata(
                            conn,
                            "embedding_model",
                            MODEL_NAME if embed else "none"
                        )

                        save_repository_revision(
                            conn,
                            revision
                        )

                    else:

                        generated = 0

                        revision = load_repository_revision(conn)

                    counts = validate_index(
                        conn,
                        embed
                    )

                    if mode == "full" and counts["files"] == 0:

                        raise ValueError(
                            "No Python files found."
                        )

                    final_snapshot = scan_repository_files(root)

                    final_changes = detect_file_changes(
                        current,
                        final_snapshot
                    )

                    if final_changes["summary"]["has_changes"]:

                        raise RuntimeError(
                            "Repository changed during indexing. "
                            "Please retry."
                        )

            if mode != "unchanged":

                ensure_no_sidecars(target)

                os.replace(
                    temp_db,
                    target
                )

            return {
                **counts,
                "mode": mode,
                "revision": revision,
                "embedding_model": MODEL_NAME if embed else "none",
                "added_files": summary["added"],
                "modified_files": summary["modified"],
                "deleted_files": summary["deleted"],
                "unchanged_files": summary["unchanged"],
                "reindexed_files": summary["files_to_reindex"],
                "removed_symbols": removed_symbols,
                "generated_embeddings": generated,
                "elapsed_seconds": round(
                    perf_counter() - started,
                    4
                )
            }
