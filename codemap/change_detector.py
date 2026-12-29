
def detect_file_changes(previous_metadata, current_metadata):
    """Compare two repository metadata snapshots."""

    previous_paths = set(previous_metadata)
    current_paths = set(current_metadata)

    added = sorted(
        current_paths - previous_paths
    )

    deleted = sorted(
        previous_paths - current_paths
    )

    common_paths = (
        previous_paths & current_paths
    )

    modified = []
    unchanged = []

    for path in sorted(common_paths):

        previous_hash = previous_metadata[path]["content_hash"]

        current_hash = current_metadata[path]["content_hash"]

        if previous_hash != current_hash:

            modified.append(path)

        else:

            unchanged.append(path)

    return {
        "added": added,
        "modified": modified,
        "deleted": deleted,
        "unchanged": unchanged,
        "summary": {
            "added": len(added),
            "modified": len(modified),
            "deleted": len(deleted),
            "unchanged": len(unchanged),
            "previous_files": len(previous_paths),
            "current_files": len(current_paths),
            "files_to_reindex": len(added) + len(modified),
            "has_changes": bool(
                added or modified or deleted
            )
        }
    }
