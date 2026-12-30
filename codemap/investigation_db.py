
import sqlite3
from pathlib import Path


DEFAULT_DB = ".codemap_workspace/investigations.db"


SCHEMA = """
CREATE TABLE IF NOT EXISTS investigations (
    id TEXT PRIMARY KEY,
    repository_id TEXT NOT NULL,
    repository_name TEXT NOT NULL,
    title TEXT NOT NULL,
    query TEXT NOT NULL DEFAULT '',
    search_mode TEXT NOT NULL DEFAULT 'hybrid',
    symbol TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    source_references TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS match_ratings (
    repository TEXT, revision TEXT, query TEXT, mode TEXT,
    path TEXT, qualname TEXT, start_line INTEGER,
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    PRIMARY KEY(repository, revision, query, mode, path, qualname, start_line)
);

CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY,
    investigation_id TEXT NOT NULL,
    rating INTEGER CHECK(rating BETWEEN 1 AND 5),
    helpful INTEGER CHECK(helpful IN (0, 1)),
    comments TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,

    FOREIGN KEY(investigation_id)
        REFERENCES investigations(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_investigation_repository
ON investigations(repository_id);

CREATE INDEX IF NOT EXISTS idx_investigation_updated
ON investigations(updated_at);

CREATE INDEX IF NOT EXISTS idx_feedback_investigation
ON feedback(investigation_id);
"""


def connect_investigations(db_path=DEFAULT_DB):

    path = Path(db_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(
        str(path),
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)

        if "snapshot_hash" not in {r[1] for r in conn.execute("PRAGMA table_info(investigations)")}:
            conn.execute("ALTER TABLE investigations ADD COLUMN snapshot_hash TEXT")
        return conn

    except Exception:
        conn.close()
        raise
