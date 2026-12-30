
import ast
import hashlib

from pathlib import Path

from .indexer import Extractor, store_imports

from .metadata_store import (
    save_file_metadata,
    delete_file_metadata
)


def remove_indexed_file(conn, relative_path):
    """Remove a file and all its associated index records."""

    row = conn.execute(
        "SELECT id FROM files WHERE path = ?",
        (relative_path,)
    ).fetchone()

    if row is None:

        delete_file_metadata(conn, relative_path)

        return {
            "files": 0,
            "symbols": 0,
            "edges": 0
        }

    file_id = row["id"]

    symbol_ids = [
        record["id"]
        for record in conn.execute(
            "SELECT id FROM symbols WHERE file_id = ?",
            (file_id,)
        )
    ]

    removed_edges = 0

    for symbol_id in symbol_ids:

        cursor = conn.execute(
            "DELETE FROM edges WHERE src_id = ?",
            (symbol_id,)
        )

        removed_edges += cursor.rowcount

        conn.execute(
            "DELETE FROM symbols_fts WHERE rowid = ?",
            (symbol_id,)
        )

    conn.execute(
        "DELETE FROM symbols WHERE file_id = ?",
        (file_id,)
    )

    conn.execute(
        "DELETE FROM files WHERE id = ?",
        (file_id,)
    )

    delete_file_metadata(conn, relative_path)

    return {
        "files": 1,
        "symbols": len(symbol_ids),
        "edges": removed_edges
    }


def insert_indexed_file(
    conn,
    repository_root,
    metadata,
    embed=True
):
    """Parse and index one Python file."""

    root = Path(repository_root).resolve()

    relative_path = metadata["path"]

    path = root / relative_path

    if path.is_symlink():

        raise ValueError(
            f"Symbolic link not allowed: {relative_path}"
        )

    path = path.resolve()

    if not path.is_relative_to(root):

        raise ValueError(
            f"Unsafe file path: {relative_path}"
        )

    raw = path.read_bytes()

    actual_hash = hashlib.sha256(raw).hexdigest()

    if actual_hash != metadata["content_hash"]:

        raise RuntimeError(
            f"File changed after scanning: {relative_path}"
        )

    text = raw.decode(
        "utf-8",
        errors="ignore"
    )

    tree = ast.parse(
        text,
        filename=relative_path
    )

    lines = text.splitlines()

    extractor = Extractor(lines)

    extractor.visit(tree)

    cursor = conn.execute(
        "INSERT INTO files(path, loc) VALUES (?, ?)",
        (relative_path, len(lines))
    )

    file_id = cursor.lastrowid
    store_imports(conn, file_id, tree)

    pending_embeddings = []

    n_symbols = 0
    n_edges = 0

    for record in extractor.records:

        cursor = conn.execute("""
            INSERT INTO symbols (
                file_id,
                name,
                qualname,
                kind,
                start_line,
                end_line,
                signature,
                docstring,
                source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            file_id,
            record["name"],
            record["qualname"],
            record["kind"],
            record["start_line"],
            record["end_line"],
            record["signature"],
            record["docstring"],
            record["source"]
        ))

        symbol_id = cursor.lastrowid

        n_symbols += 1

        conn.execute("""
            INSERT INTO symbols_fts (
                rowid,
                name,
                qualname,
                docstring,
                source
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            symbol_id,
            record["name"],
            record["qualname"],
            record["docstring"],
            record["source"]
        ))

        for destination, line in record["calls"]:

            conn.execute("""
                INSERT INTO edges (
                    src_id,
                    dst_name,
                    line
                )
                VALUES (?, ?, ?)
            """, (
                symbol_id,
                destination,
                line
            ))

            n_edges += 1

        if embed:

            embedding_text = (
                f"{record['kind']} "
                f"{record['qualname']}\n"
                f"{record['docstring']}\n"
                f"{record['source'][:1200]}"
            )

            pending_embeddings.append(
                (symbol_id, embedding_text)
            )

    save_file_metadata(conn, metadata)

    return {
        "files": 1,
        "symbols": n_symbols,
        "edges": n_edges,
        "pending_embeddings": pending_embeddings
    }


def get_index_counts(conn):
    """Return current database index statistics."""

    return {
        "files": conn.execute(
            "SELECT COUNT(*) FROM files"
        ).fetchone()[0],

        "symbols": conn.execute(
            "SELECT COUNT(*) FROM symbols"
        ).fetchone()[0],

        "edges": conn.execute(
            "SELECT COUNT(*) FROM edges"
        ).fetchone()[0]
    }
