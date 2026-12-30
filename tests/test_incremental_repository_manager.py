import hashlib
import pytest

from pathlib import Path
from contextlib import closing

from codemap.db import connect
from codemap.repository_manager import RepositoryManager

from codemap.revision_tracker import (
    load_repository_revision
)

from codemap.source_freshness import (
    check_repository_freshness
)


@pytest.fixture
def workspace(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    (root / "main.py").write_text(
        "def main():\n    return 1\n"
    )

    workspace_path = tmp_path / "workspace"

    manager = RepositoryManager(workspace_path)

    return root, workspace_path, manager


def register(root, manager):

    return manager.add_repository(
        "Test Repository",
        str(root),
        embed=False
    )


def database_hash(path):

    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


def test_registration_uses_full_index(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    assert repo["indexing_mode"] == "full"
    assert repo["files"] == 1
    assert repo["symbols"] == 1
    assert repo["reindexed_files"] == 1


def test_registration_saves_revision(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    assert repo["revision"] is not None

    assert (
        repo["revision"]["file_count"] == 1
    )

    assert len(
        repo["revision"]["content_fingerprint"]
    ) == 64


def test_database_revision_matches_registry(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    with closing(connect(repo["db_path"])) as conn:

        revision = load_repository_revision(conn)

        assert revision == repo["revision"]


def test_embedding_model_disabled(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    assert repo["embedding_model"] == "none"


def test_unchanged_repository_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["indexing_mode"] == "unchanged"
    assert refreshed["reindexed_files"] == 0
    assert refreshed["generated_embeddings"] == 0


def test_unchanged_refresh_preserves_database(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    before = database_hash(repo["db_path"])

    manager.refresh_repository(repo["id"])

    assert database_hash(repo["db_path"]) == before


def test_modified_repository_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    (root / "main.py").write_text(
        "def updated_main():\n    return 100\n"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["indexing_mode"] == "incremental"
    assert refreshed["modified_files"] == 1
    assert refreshed["reindexed_files"] == 1


def test_revision_changes_after_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    original_fingerprint = (
        repo["revision"]["content_fingerprint"]
    )

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert (
        refreshed["revision"]["content_fingerprint"]
        != original_fingerprint
    )


def test_added_file_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    (root / "utils.py").write_text(
        "def helper():\n    return 2\n"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["indexing_mode"] == "incremental"
    assert refreshed["added_files"] == 1
    assert refreshed["files"] == 2
    assert refreshed["symbols"] == 2


def test_deleted_file_refresh(workspace):

    root, _, manager = workspace

    (root / "utils.py").write_text(
        "def helper():\n    return 2\n"
    )

    repo = register(root, manager)

    (root / "utils.py").unlink()

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["deleted_files"] == 1
    assert refreshed["reindexed_files"] == 0
    assert refreshed["files"] == 1


def test_renamed_file_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    (root / "main.py").rename(
        root / "renamed.py"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["added_files"] == 1
    assert refreshed["deleted_files"] == 1
    assert refreshed["files"] == 1


def test_registry_persistence(workspace):

    root, workspace_path, manager = workspace

    repo = register(root, manager)

    restored_manager = RepositoryManager(
        workspace_path
    )

    restored = restored_manager.get_repository(
        repo["id"]
    )

    assert restored == repo


def test_refresh_persistence(workspace):

    root, workspace_path, manager = workspace

    repo = register(root, manager)

    (root / "main.py").write_text(
        "def updated():\n    return 100\n"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    restored_manager = RepositoryManager(
        workspace_path
    )

    restored = restored_manager.get_repository(
        repo["id"]
    )

    assert restored == refreshed


def test_failed_refresh_preserves_database(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    before = database_hash(repo["db_path"])

    (root / "main.py").write_text(
        "def broken(:\n"
    )

    with pytest.raises((SyntaxError, RuntimeError)):

        manager.refresh_repository(repo["id"])

    assert database_hash(repo["db_path"]) == before


def test_failed_refresh_preserves_registry(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    before = manager.get_repository(repo["id"])

    (root / "main.py").write_text(
        "def broken(:\n"
    )

    with pytest.raises((SyntaxError, RuntimeError)):

        manager.refresh_repository(repo["id"])

    after = manager.get_repository(repo["id"])

    assert after == before


def test_recovery_after_failed_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    (root / "main.py").write_text(
        "def broken(:\n"
    )

    with pytest.raises((SyntaxError, RuntimeError)):

        manager.refresh_repository(repo["id"])

    (root / "main.py").write_text(
        "def recovered():\n    return 100\n"
    )

    refreshed = manager.refresh_repository(
        repo["id"]
    )

    assert refreshed["indexing_mode"] == "incremental"

    with closing(connect(refreshed["db_path"])) as conn:

        row = conn.execute(
            "SELECT name FROM symbols"
        ).fetchone()

        assert row["name"] == "recovered"


def test_freshness_restored_after_refresh(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    with closing(connect(repo["db_path"])) as conn:

        before = check_repository_freshness(
            conn, root
        )

        assert before["status"] == "outdated"

    manager.refresh_repository(repo["id"])

    with closing(connect(repo["db_path"])) as conn:

        after = check_repository_freshness(
            conn, root
        )

        assert after["status"] == "current"


def test_repository_removal_deletes_index(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    db_path = Path(repo["db_path"])

    assert db_path.exists()

    manager.remove_repository(repo["id"])

    assert not db_path.exists()


def test_repository_removal_preserves_source(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    original = (root / "main.py").read_bytes()

    manager.remove_repository(repo["id"])

    assert root.exists()

    assert (
        (root / "main.py").read_bytes()
        == original
    )


def test_removed_repository_not_in_registry(workspace):

    root, _, manager = workspace

    repo = register(root, manager)

    manager.remove_repository(repo["id"])

    with pytest.raises(KeyError):

        manager.get_repository(repo["id"])
