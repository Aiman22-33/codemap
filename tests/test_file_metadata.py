import hashlib
import pytest

from codemap.file_metadata import (
    calculate_file_hash,
    get_file_metadata,
    scan_repository_files
)


def test_calculate_file_hash(tmp_path):
    file = tmp_path / "example.py"
    content = b"def example():\n    return 1\n"
    file.write_bytes(content)

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_file_hash(file) == expected


def test_hash_is_deterministic(tmp_path):
    file = tmp_path / "example.py"
    file.write_text("value = 10")

    assert calculate_file_hash(file) == calculate_file_hash(file)


def test_hash_changes_after_modification(tmp_path):
    file = tmp_path / "example.py"

    file.write_text("value = 10")
    original_hash = calculate_file_hash(file)

    file.write_text("value = 20")
    modified_hash = calculate_file_hash(file)

    assert original_hash != modified_hash


def test_identical_content_has_identical_hash(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"

    first.write_text("value = 10")
    second.write_text("value = 10")

    assert calculate_file_hash(first) == calculate_file_hash(second)


def test_file_metadata_fields(tmp_path):
    file = tmp_path / "example.py"
    file.write_text("value = 10")

    metadata = get_file_metadata(file, tmp_path)

    assert metadata["path"] == "example.py"
    assert metadata["content_hash"] == calculate_file_hash(file)
    assert metadata["size_bytes"] == file.stat().st_size
    assert metadata["modified_at_ns"] == file.stat().st_mtime_ns


def test_nested_relative_path(tmp_path):
    folder = tmp_path / "package"
    folder.mkdir()

    file = folder / "module.py"
    file.write_text("value = 10")

    metadata = get_file_metadata(file, tmp_path)

    assert metadata["path"] == "package/module.py"


def test_scan_python_files(tmp_path):
    (tmp_path / "first.py").write_text("value = 1")
    (tmp_path / "second.py").write_text("value = 2")
    (tmp_path / "README.md").write_text("Documentation")
    (tmp_path / "data.csv").write_text("1,2,3")

    metadata = scan_repository_files(tmp_path)

    assert set(metadata) == {"first.py", "second.py"}


def test_scan_nested_python_files(tmp_path):
    folder = tmp_path / "package"
    folder.mkdir()

    (folder / "module.py").write_text("value = 1")
    (tmp_path / "main.py").write_text("value = 2")

    metadata = scan_repository_files(tmp_path)

    assert set(metadata) == {
        "main.py",
        "package/module.py"
    }


@pytest.mark.parametrize(
    "excluded_directory",
    [
        ".git",
        ".venv",
        "__pycache__",
        "node_modules",
        "build",
        "dist"
    ]
)
def test_excluded_directories(tmp_path, excluded_directory):
    folder = tmp_path / excluded_directory
    folder.mkdir()

    (folder / "ignored.py").write_text("value = 1")
    (tmp_path / "included.py").write_text("value = 2")

    metadata = scan_repository_files(tmp_path)

    assert set(metadata) == {"included.py"}


def test_empty_repository(tmp_path):
    assert scan_repository_files(tmp_path) == {}


def test_missing_file_hash(tmp_path):
    with pytest.raises(FileNotFoundError):
        calculate_file_hash(tmp_path / "missing.py")


def test_file_outside_repository(tmp_path):
    root = tmp_path / "repository"
    root.mkdir()

    outside = tmp_path / "outside.py"
    outside.write_text("value = 1")

    with pytest.raises(ValueError):
        get_file_metadata(outside, root)


def test_scan_ignores_symbolic_links(tmp_path):
    root = tmp_path / "repository"
    root.mkdir()

    outside = tmp_path / "outside.py"
    outside.write_text("value = 1")

    (root / "linked.py").symlink_to(outside)
    (root / "normal.py").write_text("value = 2")

    metadata = scan_repository_files(root)

    assert set(metadata) == {"normal.py"}
