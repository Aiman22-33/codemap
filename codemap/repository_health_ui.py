
import streamlit as st

from pathlib import Path
from contextlib import closing

from .db import connect

from .source_freshness import (
    check_repository_freshness,
    validate_source_references
)


def render_repository_health(repository):

    st.subheader("Repository Health")

    repo_id = repository["id"]

    mode = repository.get("indexing_mode")

    with st.expander(
        "Indexing Statistics and Repository Revision",
        expanded=True
    ):

        if mode is None:

            st.warning(
                "Legacy index detected. Refresh the repository "
                "to enable incremental indexing and revision tracking."
            )

        else:

            st.write(
                "**Last indexing mode:**",
                mode.capitalize()
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Added files",
                repository.get("added_files", 0)
            )

            c2.metric(
                "Modified files",
                repository.get("modified_files", 0)
            )

            c3.metric(
                "Deleted files",
                repository.get("deleted_files", 0)
            )

            c4.metric(
                "Unchanged files",
                repository.get("unchanged_files", 0)
            )

            c5, c6, c7 = st.columns(3)

            c5.metric(
                "Reindexed files",
                repository.get("reindexed_files", 0)
            )

            c6.metric(
                "New embeddings",
                repository.get("generated_embeddings", 0)
            )

            c7.metric(
                "Indexing duration",
                f"{repository.get('indexing_seconds', 0):.3f} s"
            )

            total = repository.get("files", 0)

            reused = repository.get("unchanged_files", 0)

            if total > 0:

                reuse_rate = min(reused / total, 1.0)

                st.progress(reuse_rate)

                st.caption(
                    f"Unchanged files reused: "
                    f"{reuse_rate * 100:.1f}%"
                )

            if mode == "unchanged":

                st.success(
                    "No Python source changes detected. "
                    "Existing index reused."
                )

            elif mode == "incremental":

                st.success(
                    "Only new and modified files were reindexed."
                )

            elif mode == "full":

                st.info(
                    "A complete repository index was created."
                )

        st.divider()

        st.markdown("#### Indexed Repository Revision")

        revision = repository.get("revision")

        if revision:

            st.write(
                "**Git branch:**",
                revision.get("git_branch") or "N/A"
            )

            st.write(
                "**Indexed Git commit:**",
                revision.get("git_commit") or "N/A"
            )

            dirty = revision.get("git_dirty")

            st.write(
                "**Working tree at capture:**",
                "Modified" if dirty is True
                else "Clean" if dirty is False
                else "Unknown"
            )

            st.caption("Indexed Python content fingerprint")

            st.code(
                revision.get("content_fingerprint", ""),
                language=None
            )

            st.write(
                "**Revision captured:**",
                revision.get("captured_at", "Unknown")
            )

            st.write(
                "**Embedding model:**",
                repository.get("embedding_model", "Unknown")
            )

        else:

            st.info("Indexed revision metadata is unavailable.")

    # Repository freshness check

    st.markdown("#### Source Freshness")

    try:

        with closing(connect(repository["db_path"])) as conn:

            freshness = check_repository_freshness(
                conn,
                repository["path"]
            )

    except Exception:

        freshness = {
            "status": "unavailable"
        }

    status = freshness["status"]

    if status == "current":

        st.success(
            "Indexed Python files match the current repository."
        )

    elif status == "outdated":

        st.warning(
            "Repository source has changed since indexing. "
            "Refresh the repository before relying on citations."
        )

        summary = freshness["summary"]

        c1, c2, c3 = st.columns(3)

        c1.metric("Pending additions", summary["added"])
        c2.metric("Pending modifications", summary["modified"])
        c3.metric("Pending deletions", summary["deleted"])

        with st.expander("View Changed Source Files"):

            for category in ["added", "modified", "deleted"]:

                st.write(f"**{category.capitalize()} files**")

                paths = freshness.get(category, [])

                if paths:

                    for path in paths:

                        st.code(path, language=None)

                else:

                    st.caption("None")

    elif status == "unknown":

        st.warning(
            "Source freshness cannot be verified. "
            "Refresh this legacy repository index."
        )

    else:

        st.warning(
            "Source freshness check unavailable."
        )

    st.caption(
        "Freshness reflects Python source content at the time "
        "of this check, not runtime behavior."
    )

    st.button(
        "Check Source Freshness Again",
        key=f"freshness_{repo_id}"
    )

    return freshness


def render_reference_freshness(
    db_path,
    repository_root,
    references
):

    try:

        with closing(connect(db_path)) as conn:

            summary = validate_source_references(
                conn,
                repository_root,
                references
            )

        if summary["passed"]:

            st.success(
                "Source references match the current index "
                "and live source files."
            )

        else:

            st.warning(
                "One or more source references are outdated, "
                "missing or unverified."
            )

        st.caption(
            f"Verified references: "
            f"{summary['valid_references']}/"
            f"{summary['total_references']}"
        )

        with st.expander("Source Freshness Details"):

            st.dataframe(
                [
                    {
                        "Reference": item["reference"],
                        "Status": item["status"],
                        "Message": item["message"]
                    }
                    for item in summary["details"]
                ],
                hide_index=True,
                use_container_width=True
            )

        return summary

    except Exception:

        st.warning("Unable to verify source freshness.")

        return None
