
from datetime import datetime, timezone


SCHEMA_VERSION = "2"


def initialize_metadata_schema(conn):
    """Add metadata tables without removing existing data."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS file_metadata (
            path TEXT PRIMARY KEY,
            content_hash TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            modified_at_ns INTEGER NOT NULL,
            indexed_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS index_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    conn.execute("""
        INSERT OR IGNORE INTO index_metadata(key, value)
        VALUES ('schema_version', ?)
    """, (SCHEMA_VERSION,))


def save_file_metadata(conn, metadata):
    """Insert or update metadata for an indexed file."""

    indexed_at = datetime.now(
        timezone.utc
    ).isoformat()

    conn.execute("""
        INSERT INTO file_metadata (
            path,
            content_hash,
            size_bytes,
            modified_at_ns,
            indexed_at
        )
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(path) DO UPDATE SET
            content_hash = excluded.content_hash,
            size_bytes = excluded.size_bytes,
            modified_at_ns = excluded.modified_at_ns,
            indexed_at = excluded.indexed_at

    """, (
        metadata["path"],
        metadata["content_hash"],
        metadata["size_bytes"],
        metadata["modified_at_ns"],
        indexed_at
    ))


def load_file_metadata(conn):
    """Load previously indexed file metadata."""

    rows = conn.execute("""
        SELECT
            path,
            content_hash,
            size_bytes,
            modified_at_ns,
            indexed_at
        FROM file_metadata
        ORDER BY path
    """).fetchall()

    return {
        row["path"]: dict(row)
        for row in rows
    }


def delete_file_metadata(conn, path):
    """Remove metadata for a deleted source file."""

    cursor = conn.execute(
        "DELETE FROM file_metadata WHERE path = ?",
        (path,)
    )

    return cursor.rowcount > 0


def set_index_metadata(conn, key, value):
    """Store an index configuration or revision value."""

    conn.execute("""
        INSERT INTO index_metadata(key, value)
        VALUES (?, ?)

        ON CONFLICT(key) DO UPDATE SET
            value = excluded.value
    """, (key, str(value)))


def get_index_metadata(conn, key, default=None):
    """Retrieve an index metadata value."""

    row = conn.execute(
        "SELECT value FROM index_metadata WHERE key = ?",
        (key,)
    ).fetchone()

    if row is None:
        return default

    return row["value"]


def get_all_index_metadata(conn):
    """Retrieve all index configuration values."""

    rows = conn.execute("""
        SELECT key, value
        FROM index_metadata
        ORDER BY key
    """).fetchall()

    return {
        row["key"]: row["value"]
        for row in rows
    }
