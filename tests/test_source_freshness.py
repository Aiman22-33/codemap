import pytest

from contextlib import closing

from codemap.db import connect
from codemap.indexer import index_repo
from codemap.incremental_indexer import incremental_index_repo

from codemap.source_freshness import (
    has_file_metadata,
    check_repository_freshness,
    check_file_freshness,
    validate_source_reference,
    validate_source_references
)


@pytest.fixture
def workspace(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    db_path = tmp_path / "index.db"

    (root / "main.py").write_text(
        "def main():\n"
        "    value = 10\n"
        "    return value\n"
    )

    (root / "utils.py").write_text(
        "def helper():\n"
        "    return 20\n"
    )

    incremental_index_repo(
        root, db_path, embed=False
    )

    yield root, db_path


def test_file_metadata_available(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        assert has_file_metadata(conn)


def test_current_repository(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = check_repository_freshness(
            conn, root
        )

        assert result["status"] == "current"


def test_current_file(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = check_file_freshness(
            conn, root, "main.py"
        )

        assert result["status"] == "current"

        assert (
            result["indexed_hash"]
            == result["current_hash"]
        )


def test_file_line_count(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = check_file_freshness(
            conn, root, "main.py"
        )

        assert result["line_count"] == 3


def test_modified_file_detected(workspace):

    root, db = workspace

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    with closing(connect(db)) as conn:

        result = check_file_freshness(
            conn, root, "main.py"
        )

        assert result["status"] == "outdated"

        assert (
            result["indexed_hash"]
            != result["current_hash"]
        )


def test_modified_repository_detected(workspace):

    root, db = workspace

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    with closing(connect(db)) as conn:

        result = check_repository_freshness(
            conn, root
        )

        assert result["status"] == "outdated"
        assert result["modified"] == ["main.py"]


def test_added_file_detected(workspace):

    root, db = workspace

    (root / "new.py").write_text(
        "def new_function():\n    return 1\n"
    )

    with closing(connect(db)) as conn:

        result = check_repository_freshness(
            conn, root
        )

        assert result["status"] == "outdated"
        assert result["added"] == ["new.py"]


def test_deleted_file_detected(workspace):

    root, db = workspace

    (root / "main.py").unlink()

    with closing(connect(db)) as conn:

        result = check_file_freshness(
            conn, root, "main.py"
        )

        assert result["status"] == "missing"


def test_repository_deletion_detected(workspace):

    root, db = workspace

    (root / "main.py").unlink()

    with closing(connect(db)) as conn:

        result = check_repository_freshness(
            conn, root
        )

        assert result["status"] == "outdated"
        assert result["deleted"] == ["main.py"]


def test_unindexed_file(workspace):

    root, db = workspace

    (root / "new.py").write_text(
        "value = 100\n"
    )

    with closing(connect(db)) as conn:

        result = check_file_freshness(
            conn, root, "new.py"
        )

        assert result["status"] == "unknown"


def test_valid_single_line_reference(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "main.py:2"
        )

        assert result["valid"] is True
        assert result["start_line"] == 2
        assert result["end_line"] == 2


def test_valid_line_range(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "main.py:1-3"
        )

        assert result["valid"] is True
        assert result["start_line"] == 1
        assert result["end_line"] == 3


@pytest.mark.parametrize(
    "reference",
    [
        "main.py:0",
        "main.py:3-1",
        "main.py:1-100",
        "main.py:4"
    ]
)
def test_invalid_line_ranges(workspace, reference):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, reference
        )

        assert result["valid"] is False
        assert result["status"] == "invalid_range"


@pytest.mark.parametrize(
    "reference",
    [
        "main.py",
        "main.py:abc",
        "main.py:",
        "invalid reference"
    ]
)
def test_malformed_references(workspace, reference):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, reference
        )

        assert result["valid"] is False
        assert result["status"] == "invalid_reference"


def test_path_traversal_rejected(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "../outside.py:1"
        )

        assert result["valid"] is False
        assert result["status"] == "invalid_path"


def test_absolute_path_rejected(workspace):

    root, db = workspace

    reference = str(root / "main.py") + ":1"

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, reference
        )

        assert result["valid"] is False
        assert result["status"] == "invalid_path"


def test_symbolic_link_rejected(workspace):

    root, db = workspace

    outside = root.parent / "outside.py"
    outside.write_text("value = 100\n")

    (root / "linked.py").symlink_to(outside)

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "linked.py:1"
        )

        assert result["valid"] is False
        assert result["status"] == "invalid_path"


def test_outdated_reference_rejected(workspace):

    root, db = workspace

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "main.py:1-2"
        )

        assert result["valid"] is False
        assert result["status"] == "outdated"


def test_deleted_reference_rejected(workspace):

    root, db = workspace

    (root / "main.py").unlink()

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "main.py:1-2"
        )

        assert result["valid"] is False
        assert result["status"] == "missing"


def test_multiple_valid_references(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_references(
            conn,
            root,
            ["main.py:1-3", "utils.py:1-2"]
        )

        assert result["total_references"] == 2
        assert result["valid_references"] == 2
        assert result["invalid_references"] == 0
        assert result["freshness_rate"] == 100
        assert result["passed"] is True


def test_mixed_reference_validation(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_references(
            conn,
            root,
            ["main.py:1-3", "utils.py:1-100"]
        )

        assert result["total_references"] == 2
        assert result["valid_references"] == 1
        assert result["invalid_references"] == 1
        assert result["freshness_rate"] == 50
        assert result["passed"] is False


def test_empty_reference_list(workspace):

    root, db = workspace

    with closing(connect(db)) as conn:

        result = validate_source_references(
            conn, root, []
        )

        assert result["total_references"] == 0
        assert result["valid_references"] == 0
        assert result["passed"] is False
        assert result["freshness_rate"] is None


def test_freshness_restored_after_refresh(workspace):

    root, db = workspace

    (root / "main.py").write_text(
        "def main():\n    return 100\n"
    )

    incremental_index_repo(
        root, db, embed=False
    )

    with closing(connect(db)) as conn:

        repository_result = check_repository_freshness(
            conn, root
        )

        reference_result = validate_source_reference(
            conn, root, "main.py:1-2"
        )

        assert repository_result["status"] == "current"
        assert reference_result["valid"] is True


def test_legacy_index_freshness_unknown(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    (root / "main.py").write_text(
        "def main():\n    return 1\n"
    )

    db = tmp_path / "legacy.db"

    index_repo(
        root, db, embed=False
    )

    with closing(connect(db)) as conn:

        assert not has_file_metadata(conn)

        result = check_repository_freshness(
            conn, root
        )

        assert result["status"] == "unknown"


def test_legacy_reference_not_verified(tmp_path):

    root = tmp_path / "repository"
    root.mkdir()

    (root / "main.py").write_text(
        "def main():\n    return 1\n"
    )

    db = tmp_path / "legacy.db"

    index_repo(
        root, db, embed=False
    )

    with closing(connect(db)) as conn:

        result = validate_source_reference(
            conn, root, "main.py:1-2"
        )

        assert result["valid"] is False
        assert result["status"] == "unknown"
