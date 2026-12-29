import pytest

from contextlib import closing

from codemap.db import connect

from codemap.metadata_store import (
    SCHEMA_VERSION,
    initialize_metadata_schema,
    save_file_metadata,
    load_file_metadata,
    delete_file_metadata,
    set_index_metadata,
    get_index_metadata,
    get_all_index_metadata
)


@pytest.fixture
def database(tmp_path):

    db_path = tmp_path / "test.db"

    with closing(connect(db_path)) as conn:

        with conn:
            initialize_metadata_schema(conn)

        yield conn


def make_metadata(path="main.py", content_hash="hash1"):

    return {
        "path": path,
        "content_hash": content_hash,
        "size_bytes": 100,
        "modified_at_ns": 1000
    }


def test_metadata_tables_created(database):

    tables = {
        row["name"]
        for row in database.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table'"
        )
    }

    assert "file_metadata" in tables
    assert "index_metadata" in tables


def test_schema_version(database):

    assert get_index_metadata(
        database, "schema_version"
    ) == SCHEMA_VERSION


def test_empty_file_metadata(database):

    assert load_file_metadata(database) == {}


def test_save_file_metadata(database):

    metadata = make_metadata()

    save_file_metadata(database, metadata)

    stored = load_file_metadata(database)

    assert "main.py" in stored
    assert stored["main.py"]["content_hash"] == "hash1"
    assert stored["main.py"]["size_bytes"] == 100
    assert stored["main.py"]["modified_at_ns"] == 1000


def test_save_multiple_files(database):

    save_file_metadata(
        database, make_metadata("main.py")
    )

    save_file_metadata(
        database, make_metadata("utils.py", "hash2")
    )

    stored = load_file_metadata(database)

    assert set(stored) == {"main.py", "utils.py"}


def test_update_existing_metadata(database):

    save_file_metadata(
        database, make_metadata()
    )

    updated = make_metadata(
        content_hash="updated_hash"
    )

    updated["size_bytes"] = 200
    updated["modified_at_ns"] = 2000

    save_file_metadata(database, updated)

    stored = load_file_metadata(database)

    assert len(stored) == 1

    assert (
        stored["main.py"]["content_hash"]
        == "updated_hash"
    )

    assert stored["main.py"]["size_bytes"] == 200
    assert stored["main.py"]["modified_at_ns"] == 2000


def test_delete_file_metadata(database):

    save_file_metadata(
        database, make_metadata()
    )

    assert delete_file_metadata(
        database, "main.py"
    )

    assert load_file_metadata(database) == {}


def test_delete_missing_metadata(database):

    assert not delete_file_metadata(
        database, "missing.py"
    )


def test_delete_preserves_other_files(database):

    save_file_metadata(
        database, make_metadata("main.py")
    )

    save_file_metadata(
        database, make_metadata("utils.py")
    )

    delete_file_metadata(database, "main.py")

    assert set(
        load_file_metadata(database)
    ) == {"utils.py"}


def test_set_and_get_index_metadata(database):

    set_index_metadata(
        database, "embedding_enabled", "true"
    )

    assert get_index_metadata(
        database, "embedding_enabled"
    ) == "true"


def test_update_index_metadata(database):

    set_index_metadata(
        database, "repository_root", "/old/path"
    )

    set_index_metadata(
        database, "repository_root", "/new/path"
    )

    assert get_index_metadata(
        database, "repository_root"
    ) == "/new/path"


def test_missing_index_metadata(database):

    assert get_index_metadata(
        database, "missing_key"
    ) is None


def test_custom_default_metadata(database):

    assert get_index_metadata(
        database,
        "missing_key",
        default="unknown"
    ) == "unknown"


def test_get_all_index_metadata(database):

    set_index_metadata(
        database, "embedding_enabled", "true"
    )

    set_index_metadata(
        database, "embedding_model", "test-model"
    )

    stored = get_all_index_metadata(database)

    assert stored["schema_version"] == SCHEMA_VERSION
    assert stored["embedding_enabled"] == "true"
    assert stored["embedding_model"] == "test-model"


def test_schema_initialization_is_idempotent(database):

    save_file_metadata(
        database, make_metadata()
    )

    set_index_metadata(
        database, "custom_key", "custom_value"
    )

    initialize_metadata_schema(database)
    initialize_metadata_schema(database)

    assert "main.py" in load_file_metadata(database)

    assert get_index_metadata(
        database, "custom_key"
    ) == "custom_value"


def test_metadata_persistence(tmp_path):

    db_path = tmp_path / "persistent.db"

    with closing(connect(db_path)) as conn:

        with conn:

            initialize_metadata_schema(conn)

            save_file_metadata(
                conn, make_metadata()
            )

            set_index_metadata(
                conn, "custom_key", "saved_value"
            )

    with closing(connect(db_path)) as conn:

        stored = load_file_metadata(conn)

        assert stored["main.py"]["content_hash"] == "hash1"

        assert get_index_metadata(
            conn, "custom_key"
        ) == "saved_value"


def test_migration_preserves_existing_index(tmp_path):

    db_path = tmp_path / "legacy.db"

    with closing(connect(db_path)) as conn:

        with conn:

            conn.execute(
                "INSERT INTO files(path, loc) VALUES (?, ?)",
                ("existing.py", 10)
            )

        before = conn.execute(
            "SELECT id, path, loc FROM files"
        ).fetchall()

        with conn:
            initialize_metadata_schema(conn)

        after = conn.execute(
            "SELECT id, path, loc FROM files"
        ).fetchall()

        assert [tuple(row) for row in before] == [
            tuple(row) for row in after
        ]

        assert len(after) == 1


def test_metadata_transaction_rollback(database):

    database.commit()

    with pytest.raises(RuntimeError):

        with database:

            save_file_metadata(
                database, make_metadata()
            )

            set_index_metadata(
                database, "temporary_key", "temporary_value"
            )

            raise RuntimeError("Simulated failure")

    assert load_file_metadata(database) == {}

    assert get_index_metadata(
        database, "temporary_key"
    ) is None


def test_database_integrity(database):

    save_file_metadata(
        database, make_metadata()
    )

    result = database.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    assert result == "ok"


def test_unicode_metadata_paths(database):

    path = "package/café.py"

    save_file_metadata(
        database, make_metadata(path)
    )

    assert path in load_file_metadata(database)
