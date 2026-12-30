from codemap.change_detector import detect_file_changes


def metadata(files):
    return {
        path: {
            "path": path,
            "content_hash": content_hash,
            "size_bytes": 100,
            "modified_at_ns": 1000
        }
        for path, content_hash in files.items()
    }


def test_detect_added_file():
    previous = metadata({"main.py": "hash1"})

    current = metadata({
        "main.py": "hash1",
        "helper.py": "hash2"
    })

    changes = detect_file_changes(previous, current)

    assert changes["added"] == ["helper.py"]
    assert changes["unchanged"] == ["main.py"]
    assert changes["modified"] == []
    assert changes["deleted"] == []


def test_detect_modified_file():
    previous = metadata({"main.py": "hash1"})
    current = metadata({"main.py": "hash2"})

    changes = detect_file_changes(previous, current)

    assert changes["modified"] == ["main.py"]
    assert changes["added"] == []
    assert changes["deleted"] == []


def test_detect_deleted_file():
    previous = metadata({
        "main.py": "hash1",
        "legacy.py": "hash2"
    })

    current = metadata({"main.py": "hash1"})

    changes = detect_file_changes(previous, current)

    assert changes["deleted"] == ["legacy.py"]
    assert changes["unchanged"] == ["main.py"]


def test_detect_unchanged_files():
    previous = metadata({
        "main.py": "hash1",
        "helper.py": "hash2"
    })

    changes = detect_file_changes(previous, previous)

    assert changes["unchanged"] == ["helper.py", "main.py"]
    assert changes["added"] == []
    assert changes["modified"] == []
    assert changes["deleted"] == []
    assert changes["summary"]["has_changes"] is False


def test_detect_mixed_changes():
    previous = metadata({
        "main.py": "hash1",
        "legacy.py": "hash2",
        "utils.py": "hash3"
    })

    current = metadata({
        "main.py": "hash4",
        "utils.py": "hash3",
        "helper.py": "hash5"
    })

    changes = detect_file_changes(previous, current)

    assert changes["added"] == ["helper.py"]
    assert changes["modified"] == ["main.py"]
    assert changes["deleted"] == ["legacy.py"]
    assert changes["unchanged"] == ["utils.py"]


def test_empty_repositories():
    changes = detect_file_changes({}, {})

    assert changes["added"] == []
    assert changes["modified"] == []
    assert changes["deleted"] == []
    assert changes["unchanged"] == []
    assert changes["summary"]["has_changes"] is False


def test_initial_indexing():
    current = metadata({
        "main.py": "hash1",
        "utils.py": "hash2"
    })

    changes = detect_file_changes({}, current)

    assert changes["added"] == ["main.py", "utils.py"]
    assert changes["summary"]["files_to_reindex"] == 2


def test_all_files_deleted():
    previous = metadata({
        "main.py": "hash1",
        "utils.py": "hash2"
    })

    changes = detect_file_changes(previous, {})

    assert changes["deleted"] == ["main.py", "utils.py"]
    assert changes["summary"]["files_to_reindex"] == 0
    assert changes["summary"]["has_changes"] is True


def test_rename_detected_as_addition_and_deletion():
    previous = metadata({"old.py": "hash1"})
    current = metadata({"new.py": "hash1"})

    changes = detect_file_changes(previous, current)

    assert changes["added"] == ["new.py"]
    assert changes["deleted"] == ["old.py"]
    assert changes["modified"] == []


def test_timestamp_change_without_content_change():
    previous = metadata({"main.py": "hash1"})
    current = metadata({"main.py": "hash1"})

    current["main.py"]["modified_at_ns"] = 2000

    changes = detect_file_changes(previous, current)

    assert changes["unchanged"] == ["main.py"]
    assert changes["modified"] == []
    assert changes["summary"]["has_changes"] is False


def test_content_change_with_same_timestamp():
    previous = metadata({"main.py": "hash1"})
    current = metadata({"main.py": "hash2"})

    changes = detect_file_changes(previous, current)

    assert changes["modified"] == ["main.py"]
    assert changes["summary"]["has_changes"] is True


def test_change_summary_counts():
    previous = metadata({
        "main.py": "hash1",
        "legacy.py": "hash2",
        "utils.py": "hash3"
    })

    current = metadata({
        "main.py": "hash4",
        "utils.py": "hash3",
        "helper.py": "hash5"
    })

    summary = detect_file_changes(
        previous, current
    )["summary"]

    assert summary["added"] == 1
    assert summary["modified"] == 1
    assert summary["deleted"] == 1
    assert summary["unchanged"] == 1
    assert summary["previous_files"] == 3
    assert summary["current_files"] == 3
    assert summary["files_to_reindex"] == 2
    assert summary["has_changes"] is True


def test_results_are_sorted():
    current = metadata({
        "z.py": "hash1",
        "a.py": "hash2",
        "m.py": "hash3"
    })

    changes = detect_file_changes({}, current)

    assert changes["added"] == ["a.py", "m.py", "z.py"]


def test_nested_file_changes():
    previous = metadata({
        "package/main.py": "hash1"
    })

    current = metadata({
        "package/main.py": "hash2",
        "package/helpers/utils.py": "hash3"
    })

    changes = detect_file_changes(previous, current)

    assert changes["modified"] == ["package/main.py"]
    assert changes["added"] == ["package/helpers/utils.py"]
