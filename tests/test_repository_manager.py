
import pytest
from concurrent.futures import ThreadPoolExecutor

from codemap.repository_manager import RepositoryManager


def create_repo(path):
    path.mkdir(parents=True, exist_ok=True)

    (path / "example.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n",
        encoding="utf-8"
    )

    return path


def test_add_repository(tmp_path):
    manager = RepositoryManager(tmp_path / "workspace")
    source = create_repo(tmp_path / "repo")

    repo = manager.add_repository(
        "Example", source, embed=False
    )

    assert repo["name"] == "Example"
    assert repo["files"] == 1
    assert repo["symbols"] == 1
    assert len(manager.list_repositories()) == 1


def test_multiple_repositories(tmp_path):
    manager = RepositoryManager(tmp_path / "workspace")

    first = create_repo(tmp_path / "repo1")
    second = create_repo(tmp_path / "repo2")

    repo1 = manager.add_repository(
        "First", first, embed=False
    )

    repo2 = manager.add_repository(
        "Second", second, embed=False
    )

    assert len(manager.list_repositories()) == 2
    assert repo1["db_path"] != repo2["db_path"]


def test_duplicate_repository(tmp_path):
    manager = RepositoryManager(tmp_path / "workspace")
    source = create_repo(tmp_path / "repo")

    manager.add_repository(
        "Example", source, embed=False
    )

    with pytest.raises(ValueError):
        manager.add_repository(
            "Duplicate", source, embed=False
        )


def test_refresh_repository(tmp_path):
    manager = RepositoryManager(tmp_path / "workspace")
    source = create_repo(tmp_path / "repo")

    repo = manager.add_repository(
        "Example", source, embed=False
    )

    with (source / "example.py").open("a") as f:
        f.write(
            "\ndef multiply(a, b):\n"
            "    return a * b\n"
        )

    refreshed = manager.refresh_repository(repo["id"])

    assert refreshed["symbols"] == 2
    assert len(manager.list_repositories()) == 1


def test_remove_repository(tmp_path):
    from pathlib import Path

    manager = RepositoryManager(tmp_path / "workspace")
    source = create_repo(tmp_path / "repo")

    repo = manager.add_repository(
        "Example", source, embed=False
    )

    db_path = Path(repo["db_path"])

    assert db_path.exists()

    manager.remove_repository(repo["id"])

    assert len(manager.list_repositories()) == 0
    assert not db_path.exists()
    assert source.exists()
    assert (source / "example.py").exists()


def test_concurrent_repository_registration(tmp_path):
    workspace = tmp_path / "workspace"

    first = create_repo(tmp_path / "repo1")
    second = create_repo(tmp_path / "repo2")

    def register(name, source):
        manager = RepositoryManager(workspace)

        return manager.add_repository(
            name, source, embed=False
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        task1 = executor.submit(register, "First", first)
        task2 = executor.submit(register, "Second", second)

        task1.result()
        task2.result()

    manager = RepositoryManager(workspace)

    names = {
        repo["name"]
        for repo in manager.list_repositories()
    }

    assert names == {"First", "Second"}
