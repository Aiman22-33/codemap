import hashlib
import pytest
import numpy as np

from contextlib import closing

from codemap.db import connect
from codemap.indexer import index_repo
from codemap import embeddings

from codemap.incremental_indexer import (
    incremental_index_repo,
    check_compatible_index,
    INDEX_FORMAT_VERSION
)

from codemap.metadata_store import (
    get_index_metadata,
    load_file_metadata
)


@pytest.fixture
def workspace(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    db_path = tmp_path / "index.db"

    (root / "main.py").write_text(
        "def main():\n    return 1\n"
    )

    (root / "utils.py").write_text(
        "def helper():\n    return 2\n"
    )

    return root, db_path


@pytest.fixture
def mock_embeddings(monkeypatch):

    calls = []

    def fake_embed_texts(texts):

        texts = list(texts)
        calls.extend(texts)

        vectors = []

        for text in texts:

            digest = hashlib.sha256(
                text.encode("utf-8")
            ).digest()

            vector = np.frombuffer(
                digest,
                dtype=np.uint8
            ).astype(np.float32)

            vectors.append(
                np.tile(vector, 12) / 255.0
            )

        return vectors

    monkeypatch.setattr(
        embeddings,
        "embed_texts",
        fake_embed_texts
    )

    return calls


def database_hash(db_path):

    return hashlib.sha256(
        db_path.read_bytes()
    ).hexdigest()


def read_symbols(db_path):

    with closing(connect(db_path)) as conn:

        return {
            row["name"]: dict(row)
            for row in conn.execute(
                "SELECT id, name, source, embedding "
                "FROM symbols"
            )
        }


def test_initial_full_index(workspace):

    root, db = workspace

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "full"
    assert stats["files"] == 2
    assert stats["symbols"] == 2
    assert stats["reindexed_files"] == 2


def test_unchanged_refresh(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "unchanged"
    assert stats["unchanged_files"] == 2
    assert stats["reindexed_files"] == 0
    assert stats["generated_embeddings"] == 0


def test_unchanged_database_preserved(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    before = database_hash(db)

    incremental_index_repo(
        root, db, embed=False
    )

    assert database_hash(db) == before


def test_add_file_incrementally(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "new.py").write_text(
        "def new_function():\n    return 3\n"
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "incremental"
    assert stats["added_files"] == 1
    assert stats["reindexed_files"] == 1
    assert stats["files"] == 3
    assert stats["symbols"] == 3


def test_modify_file_incrementally(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").write_text(
        "def updated_main():\n    return 100\n"
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "incremental"
    assert stats["modified_files"] == 1
    assert stats["reindexed_files"] == 1

    symbols = read_symbols(db)

    assert "main" not in symbols
    assert "updated_main" in symbols


def test_delete_file_incrementally(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").unlink()

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "incremental"
    assert stats["deleted_files"] == 1
    assert stats["reindexed_files"] == 0
    assert stats["files"] == 1

    assert set(read_symbols(db)) == {"helper"}


def test_rename_file_incrementally(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").rename(
        root / "renamed.py"
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["added_files"] == 1
    assert stats["deleted_files"] == 1
    assert stats["reindexed_files"] == 1
    assert stats["files"] == 2


def test_mixed_incremental_changes(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").write_text(
        "def updated():\n    return 10\n"
    )

    (root / "utils.py").unlink()

    (root / "new.py").write_text(
        "def new_function():\n    return 20\n"
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["added_files"] == 1
    assert stats["modified_files"] == 1
    assert stats["deleted_files"] == 1
    assert stats["reindexed_files"] == 2
    assert stats["files"] == 2


def test_unchanged_symbol_id_preserved(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    before = read_symbols(db)

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    incremental_index_repo(
        root, db, embed=False
    )

    after = read_symbols(db)

    assert before["helper"]["id"] == after["helper"]["id"]


def test_stale_fts_records_removed(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").write_text(
        "def updated_main():\n    return 100\n"
    )

    incremental_index_repo(
        root, db, embed=False
    )

    with closing(connect(db)) as conn:

        names = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM symbols_fts"
            )
        }

        assert "main" not in names
        assert "updated_main" in names


def test_invalid_syntax_preserves_database(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    before = database_hash(db)

    (root / "main.py").write_text(
        "def broken(:\n"
    )

    with pytest.raises(Exception):

        incremental_index_repo(
            root, db, embed=False
        )

    assert database_hash(db) == before


def test_recovery_after_invalid_syntax(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").write_text(
        "def broken(:\n"
    )

    with pytest.raises(Exception):

        incremental_index_repo(
            root, db, embed=False
        )

    (root / "main.py").write_text(
        "def recovered():\n    return 100\n"
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "incremental"
    assert "recovered" in read_symbols(db)


def test_legacy_index_rebuilt(workspace):

    root, db = workspace

    index_repo(
        root, db, embed=False
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "full"

    with closing(connect(db)) as conn:

        assert get_index_metadata(
            conn, "index_format_version"
        ) == INDEX_FORMAT_VERSION

    assert check_compatible_index(
        db.resolve(),
        root.resolve(),
        False
    )


def test_legacy_index_reused_after_migration(workspace):

    root, db = workspace

    index_repo(
        root, db, embed=False
    )

    incremental_index_repo(
        root, db, embed=False
    )

    stats = incremental_index_repo(
        root, db, embed=False
    )

    assert stats["mode"] == "unchanged"


def test_full_embedding_generation(
    workspace, mock_embeddings
):

    root, db = workspace

    stats = incremental_index_repo(
        root, db, embed=True
    )

    assert stats["generated_embeddings"] == 2
    assert len(mock_embeddings) == 2

    assert all(
        row["embedding"] is not None
        for row in read_symbols(db).values()
    )


def test_unchanged_embeddings_not_regenerated(
    workspace, mock_embeddings
):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=True
    )

    mock_embeddings.clear()

    stats = incremental_index_repo(
        root, db, embed=True
    )

    assert stats["generated_embeddings"] == 0
    assert mock_embeddings == []


def test_modified_file_embedding_regenerated(
    workspace, mock_embeddings
):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=True
    )

    before = read_symbols(db)

    mock_embeddings.clear()

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    stats = incremental_index_repo(
        root, db, embed=True
    )

    after = read_symbols(db)

    assert stats["generated_embeddings"] == 1
    assert len(mock_embeddings) == 1

    assert (
        before["main"]["embedding"]
        != after["main"]["embedding"]
    )

    assert (
        before["helper"]["embedding"]
        == after["helper"]["embedding"]
    )

    assert (
        before["helper"]["id"]
        == after["helper"]["id"]
    )


def test_deleted_file_needs_no_embeddings(
    workspace, mock_embeddings
):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=True
    )

    mock_embeddings.clear()

    (root / "main.py").unlink()

    stats = incremental_index_repo(
        root, db, embed=True
    )

    assert stats["generated_embeddings"] == 0
    assert mock_embeddings == []


def test_embedding_configuration_change(
    workspace, mock_embeddings
):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    stats = incremental_index_repo(
        root, db, embed=True
    )

    assert stats["mode"] == "full"
    assert stats["generated_embeddings"] == 2


def test_database_integrity_after_update(workspace):

    root, db = workspace

    incremental_index_repo(
        root, db, embed=False
    )

    (root / "main.py").unlink()

    incremental_index_repo(
        root, db, embed=False
    )

    with closing(connect(db)) as conn:

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []

        assert set(
            load_file_metadata(conn)
        ) == {"utils.py"}
