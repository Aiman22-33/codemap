import pytest

from contextlib import closing

from codemap.db import connect
from codemap.file_metadata import get_file_metadata

from codemap.metadata_store import (
    initialize_metadata_schema,
    load_file_metadata
)

from codemap.index_operations import (
    insert_indexed_file,
    remove_indexed_file,
    get_index_counts
)


@pytest.fixture
def workspace(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    db_path = tmp_path / "test.db"

    with closing(connect(db_path)) as conn:

        with conn:
            initialize_metadata_schema(conn)

        yield root, conn


def add_file(root, conn, name, source, embed=False):

    file = root / name

    file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file.write_text(
        source,
        encoding="utf-8"
    )

    metadata = get_file_metadata(file, root)

    return insert_indexed_file(
        conn,
        root,
        metadata,
        embed=embed
    )


def test_empty_index_counts(workspace):

    root, conn = workspace

    assert get_index_counts(conn) == {
        "files": 0,
        "symbols": 0,
        "edges": 0
    }


def test_insert_python_file(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    assert get_index_counts(conn)["files"] == 1


def test_insert_function_symbol(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    row = conn.execute(
        "SELECT name, kind FROM symbols"
    ).fetchone()

    assert row["name"] == "hello"
    assert row["kind"] == "function"


def test_insert_multiple_symbols(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def first():\n    return 1\n\n"
        "def second():\n    return 2\n"
    )

    assert get_index_counts(conn)["symbols"] == 2


def test_insert_call_edges(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def helper():\n    return 1\n\n"
        "def main():\n    return helper()\n"
    )

    assert get_index_counts(conn)["edges"] == 1

    edge = conn.execute(
        "SELECT dst_name FROM edges"
    ).fetchone()

    assert edge["dst_name"] == "helper"


def test_insert_fts_record(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def unique_function():\n    return 1\n"
    )

    rows = conn.execute(
        "SELECT name FROM symbols_fts "
        "WHERE symbols_fts MATCH ?",
        ("unique_function",)
    ).fetchall()

    assert len(rows) == 1
    assert rows[0]["name"] == "unique_function"


def test_insert_file_metadata(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    metadata = load_file_metadata(conn)

    assert "main.py" in metadata

    assert metadata["main.py"]["content_hash"] == (
        get_file_metadata(
            root / "main.py", root
        )["content_hash"]
    )


def test_embedding_disabled(workspace):

    root, conn = workspace

    result = add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n",
        embed=False
    )

    assert result["pending_embeddings"] == []

    row = conn.execute(
        "SELECT embedding FROM symbols"
    ).fetchone()

    assert row["embedding"] is None


def test_embedding_queue_created(workspace):

    root, conn = workspace

    result = add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n",
        embed=True
    )

    assert len(result["pending_embeddings"]) == 1

    symbol_id, text = result["pending_embeddings"][0]

    assert isinstance(symbol_id, int)
    assert "hello" in text


def test_remove_indexed_file(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    remove_indexed_file(conn, "main.py")

    assert get_index_counts(conn) == {
        "files": 0,
        "symbols": 0,
        "edges": 0
    }


def test_remove_call_edges(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def main():\n    return helper()\n"
    )

    assert get_index_counts(conn)["edges"] == 1

    remove_indexed_file(conn, "main.py")

    assert get_index_counts(conn)["edges"] == 0


def test_remove_fts_records(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    remove_indexed_file(conn, "main.py")

    count = conn.execute(
        "SELECT COUNT(*) FROM symbols_fts"
    ).fetchone()[0]

    assert count == 0


def test_remove_file_metadata(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    remove_indexed_file(conn, "main.py")

    assert load_file_metadata(conn) == {}


def test_remove_preserves_other_files(workspace):

    root, conn = workspace

    add_file(
        root, conn, "first.py",
        "def first():\n    return 1\n"
    )

    add_file(
        root, conn, "second.py",
        "def second():\n    return 2\n"
    )

    remove_indexed_file(conn, "first.py")

    assert get_index_counts(conn)["files"] == 1
    assert get_index_counts(conn)["symbols"] == 1

    row = conn.execute(
        "SELECT name FROM symbols"
    ).fetchone()

    assert row["name"] == "second"


def test_remove_missing_file(workspace):

    root, conn = workspace

    before = get_index_counts(conn)

    remove_indexed_file(conn, "missing.py")

    assert get_index_counts(conn) == before


def test_replace_modified_file(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def old_function():\n    return 1\n"
    )

    remove_indexed_file(conn, "main.py")

    add_file(
        root, conn, "main.py",
        "def new_function():\n    return 2\n"
    )

    names = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM symbols"
        )
    }

    assert names == {"new_function"}


def test_invalid_python_syntax(workspace):

    root, conn = workspace

    with pytest.raises(SyntaxError):

        add_file(
            root, conn, "invalid.py",
            "def broken(:\n"
        )

    assert get_index_counts(conn)["files"] == 0
    assert get_index_counts(conn)["symbols"] == 0


def test_changed_file_after_metadata_scan(workspace):

    root, conn = workspace

    file = root / "main.py"

    file.write_text(
        "def hello():\n    return 1\n"
    )

    metadata = get_file_metadata(file, root)

    file.write_text(
        "def hello():\n    return 2\n"
    )

    with pytest.raises(RuntimeError):

        insert_indexed_file(
            conn,
            root,
            metadata,
            embed=False
        )

    assert get_index_counts(conn)["files"] == 0


def test_foreign_key_integrity(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def main():\n    return helper()\n"
    )

    remove_indexed_file(conn, "main.py")

    violations = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    assert violations == []


def test_database_integrity(workspace):

    root, conn = workspace

    add_file(
        root, conn, "main.py",
        "def hello():\n    return 1\n"
    )

    result = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    assert result == "ok"
