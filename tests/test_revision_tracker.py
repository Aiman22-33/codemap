import subprocess
import pytest

from contextlib import closing

from codemap.db import connect

from codemap.file_metadata import (
    scan_repository_files
)

from codemap.metadata_store import (
    initialize_metadata_schema
)

from codemap.revision_tracker import (
    calculate_repository_fingerprint,
    get_repository_revision,
    compare_repository_revisions,
    save_repository_revision,
    load_repository_revision,
    run_git_command
)


@pytest.fixture
def repository(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    (root / "main.py").write_text(
        "def main():\n    return 1\n"
    )

    (root / "utils.py").write_text(
        "def helper():\n    return 2\n"
    )

    return root


def git(root, *args):

    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=True
    )

    return result.stdout.strip()


@pytest.fixture
def git_repository(repository):

    git(repository, "init", "-b", "main")

    git(
        repository, "config",
        "user.name", "CodeMap Test"
    )

    git(
        repository, "config",
        "user.email", "test@example.com"
    )

    git(repository, "add", ".")

    git(
        repository, "commit",
        "-m", "Initial test commit"
    )

    return repository


def test_fingerprint_is_deterministic(repository):

    metadata = scan_repository_files(repository)

    first = calculate_repository_fingerprint(metadata)
    second = calculate_repository_fingerprint(metadata)

    assert first == second
    assert len(first) == 64


def test_fingerprint_independent_of_order(repository):

    metadata = scan_repository_files(repository)

    reversed_metadata = dict(
        reversed(list(metadata.items()))
    )

    assert (
        calculate_repository_fingerprint(metadata)
        == calculate_repository_fingerprint(
            reversed_metadata
        )
    )


def test_fingerprint_changes_after_modification(repository):

    before = get_repository_revision(repository)

    (repository / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    after = get_repository_revision(repository)

    assert (
        before["content_fingerprint"]
        != after["content_fingerprint"]
    )


def test_fingerprint_changes_after_addition(repository):

    before = get_repository_revision(repository)

    (repository / "new.py").write_text(
        "def new_function():\n    return 3\n"
    )

    after = get_repository_revision(repository)

    assert (
        before["content_fingerprint"]
        != after["content_fingerprint"]
    )

    assert after["file_count"] == 3


def test_fingerprint_changes_after_deletion(repository):

    before = get_repository_revision(repository)

    (repository / "main.py").unlink()

    after = get_repository_revision(repository)

    assert (
        before["content_fingerprint"]
        != after["content_fingerprint"]
    )

    assert after["file_count"] == 1


def test_fingerprint_changes_after_rename(repository):

    before = get_repository_revision(repository)

    (repository / "main.py").rename(
        repository / "renamed.py"
    )

    after = get_repository_revision(repository)

    assert (
        before["content_fingerprint"]
        != after["content_fingerprint"]
    )


def test_non_python_files_do_not_change_fingerprint(repository):

    before = get_repository_revision(repository)

    (repository / "README.md").write_text(
        "Project documentation"
    )

    after = get_repository_revision(repository)

    assert (
        before["content_fingerprint"]
        == after["content_fingerprint"]
    )


def test_non_git_repository_revision(repository):

    revision = get_repository_revision(repository)

    assert revision["is_git_repository"] is False
    assert revision["git_commit"] is None
    assert revision["git_branch"] is None
    assert revision["file_count"] == 2

    assert revision["repository_root"] == str(
        repository.resolve()
    )


def test_git_repository_detected(git_repository):

    revision = get_repository_revision(git_repository)

    assert revision["is_git_repository"] is True


def test_git_commit_detected(git_repository):

    revision = get_repository_revision(git_repository)

    expected = git(
        git_repository, "rev-parse", "HEAD"
    )

    assert revision["git_commit"] == expected


def test_git_branch_detected(git_repository):

    revision = get_repository_revision(git_repository)

    assert revision["git_branch"] == "main"


def test_clean_git_repository(git_repository):

    revision = get_repository_revision(git_repository)

    assert revision["git_dirty"] is False


def test_dirty_git_repository(git_repository):

    (git_repository / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    revision = get_repository_revision(git_repository)

    assert revision["git_dirty"] is True


def test_untracked_file_detected(git_repository):

    (git_repository / "new.py").write_text(
        "value = 10\n"
    )

    revision = get_repository_revision(git_repository)

    assert revision["git_dirty"] is True


def test_git_commit_change_detected(git_repository):

    before = get_repository_revision(git_repository)

    (git_repository / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    git(git_repository, "add", ".")

    git(
        git_repository, "commit",
        "-m", "Update main function"
    )

    after = get_repository_revision(git_repository)

    assert before["git_commit"] != after["git_commit"]

    comparison = compare_repository_revisions(
        before, after
    )

    assert comparison["status"] == "outdated"
    assert comparison["commit_changed"] is True
    assert comparison["content_changed"] is True


def test_compare_unchanged_revisions(repository):

    first = get_repository_revision(repository)
    second = get_repository_revision(repository)

    comparison = compare_repository_revisions(
        first, second
    )

    assert comparison["status"] == "current"
    assert comparison["content_changed"] is False


def test_compare_modified_revisions(repository):

    before = get_repository_revision(repository)

    (repository / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    after = get_repository_revision(repository)

    comparison = compare_repository_revisions(
        before, after
    )

    assert comparison["status"] == "outdated"
    assert comparison["content_changed"] is True


def test_compare_missing_revision(repository):

    current = get_repository_revision(repository)

    comparison = compare_repository_revisions(
        None, current
    )

    assert comparison["status"] == "unknown"


def test_branch_change_without_content_change(git_repository):

    before = get_repository_revision(git_repository)

    git(
        git_repository,
        "checkout", "-b", "feature-test"
    )

    after = get_repository_revision(git_repository)

    comparison = compare_repository_revisions(
        before, after
    )

    assert comparison["branch_changed"] is True
    assert comparison["content_changed"] is False
    assert comparison["status"] == "current"


def test_revision_persistence(repository, tmp_path):

    db_path = tmp_path / "revision.db"

    revision = get_repository_revision(repository)

    with closing(connect(db_path)) as conn:

        with conn:

            initialize_metadata_schema(conn)

            save_repository_revision(
                conn, revision
            )

    with closing(connect(db_path)) as conn:

        restored = load_repository_revision(conn)

        assert restored == revision


def test_missing_saved_revision(tmp_path):

    db_path = tmp_path / "empty.db"

    with closing(connect(db_path)) as conn:

        with conn:
            initialize_metadata_schema(conn)

        assert load_repository_revision(conn) is None


def test_invalid_git_command(git_repository):

    result = run_git_command(
        git_repository,
        ["invalid-codemap-command"]
    )

    assert result is None


def test_git_command_outside_repository(repository):

    result = run_git_command(
        repository,
        ["rev-parse", "HEAD"]
    )

    assert result is None
