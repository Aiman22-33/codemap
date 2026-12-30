
import json
import streamlit as st

from pathlib import Path
from contextlib import closing

from .db import connect
from .navigation import find_symbol
from .investigation_manager import InvestigationManager
from .feedback_manager import FeedbackManager


def render_investigations(
    repository_id,
    repository_name,
    query,
    search_mode,
    symbol,
    db_path,
    workspace_path, revision=None
):

    storage_path = (
        Path(workspace_path) / "investigations.db"
    )

    investigations = InvestigationManager(storage_path)
    feedback = FeedbackManager(storage_path)

    st.subheader("Saved Investigations")

    st.caption(
        "Save, revisit and manage your code investigations."
    )

    if "investigation_message" in st.session_state:
        st.success(
            st.session_state.pop("investigation_message")
        )

    # ==========================================
    # Save Current Investigation
    # ==========================================

    st.markdown("### Save Current Investigation")

    st.write("**Repository:**", repository_name)
    st.write("**Query:**", query or "No query entered")
    st.write("**Search mode:**", search_mode)
    st.write("**Symbol:**", symbol or "No symbol selected")

    references = []

    if symbol.strip():

        try:
            with closing(connect(db_path)) as conn:

                target = find_symbol(
                    conn,
                    symbol.strip()
                )

                if target is not None:

                    references.append(
                        f"{target['path']}:"
                        f"{target['start_line']}-"
                        f"{target['end_line']}"
                    )

        except Exception:
            st.warning(
                "Unable to retrieve the source reference."
            )

    if references:
        st.write("**Source references:**")

        for reference in references:
            st.code(reference)

    default_title = (
        symbol.strip()
        or query.strip()
        or "Code Investigation"
    )

    with st.form(
        key=f"save_investigation_{repository_id}"
    ):

        title = st.text_input(
            "Investigation title",
            value=default_title
        )

        notes = st.text_area(
            "Investigation notes",
            placeholder=(
                "Describe what you discovered "
                "or what you want to investigate."
            )
        )

        save_clicked = st.form_submit_button(
            "Save Investigation"
        )

    if save_clicked:

        try:
            investigations.save_investigation(
                repository_id=repository_id,
                repository_name=repository_name,
                title=title,
                query=query,
                search_mode=search_mode,
                symbol=symbol,
                notes=notes,
                source_references=references, snapshot_hash=revision
            )

            st.session_state["investigation_message"] = (
                "Investigation saved successfully."
            )

            st.rerun()

        except Exception as error:
            st.error(f"Unable to save: {error}")

    # ==========================================
    # Investigation History
    # ==========================================

    st.divider()

    st.markdown("### Investigation History")

    current_records = investigations.list_investigations(
        repository_id
    )

    all_records = investigations.list_investigations()

    col1, col2 = st.columns(2)

    col1.metric(
        "Current repository",
        len(current_records)
    )

    col2.metric(
        "All investigations",
        len(all_records)
    )

    scope = st.radio(
        "Show investigations",
        [
            "Current repository",
            "All repositories"
        ],
        horizontal=True,
        key="investigation_scope"
    )

    records = (
        current_records
        if scope == "Current repository"
        else all_records
    )

    if not records:

        st.info("No saved investigations yet.")
        return

    record_map = {
        record["id"]: record
        for record in records
    }

    selected_record_id = st.selectbox(
        "Select an investigation",
        options=list(record_map.keys()),
        format_func=lambda record_id: (
            record_map[record_id]["title"]
            + " — "
            + record_map[record_id]["repository_name"]
            + " | ID: "
            + record_id[:8]
        ),
        key="selected_investigation"
    )

    record = record_map[selected_record_id]

    st.markdown("### Investigation Details")

    st.write("**Title:**", record["title"])
    st.write("**Repository:**", record["repository_name"])
    st.write("**Query:**", record["query"] or "None")
    st.write("**Search mode:**", record["search_mode"])
    st.write("**Symbol:**", record["symbol"] or "None")
    st.write("**Created:**", record["created_at"])
    st.write("**Updated:**", record["updated_at"])

    st.markdown("**Notes**")

    st.text(record["notes"] or "No notes.")

    st.markdown("**Saved source references**")

    if not record.get("snapshot_hash") or not revision or record["repository_id"] != repository_id:
        st.caption("Revision unverified for this selection.")
    elif record["snapshot_hash"] != revision:
        st.warning("Indexed Python content has changed since this investigation was saved.")
    else:
        st.caption("Saved fingerprint matches the active index. Check live source freshness separately.")

    if record["source_references"]:

        for reference in record["source_references"]:
            st.code(reference)

        st.caption(
            "Saved references may become outdated "
            "after repository changes."
        )

    else:
        st.caption("No source references saved.")

    # ==========================================
    # Edit Investigation
    # ==========================================

    with st.expander("Edit Investigation"):

        with st.form(
            key=f"edit_{selected_record_id}"
        ):

            updated_title = st.text_input(
                "Title",
                value=record["title"]
            )

            updated_notes = st.text_area(
                "Notes",
                value=record["notes"]
            )

            update_clicked = st.form_submit_button(
                "Update Investigation"
            )

        if update_clicked:

            try:
                updated = investigations.update_investigation(
                    selected_record_id,
                    title=updated_title,
                    notes=updated_notes
                )

                if updated:

                    st.session_state[
                        "investigation_message"
                    ] = "Investigation updated successfully."

                    st.rerun()

                else:
                    st.warning("Investigation no longer exists.")

            except Exception as error:
                st.error(f"Update failed: {error}")

    # ==========================================
    # User Feedback
    # ==========================================

    st.divider()

    st.markdown("### Investigation Feedback")

    summary = feedback.get_feedback_summary(
        selected_record_id
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Feedback entries",
        summary["total_feedback"]
    )

    average = summary["average_rating"]

    col2.metric(
        "Average rating",
        f"{average}/5"
        if average is not None
        else "N/A"
    )

    rate = summary["helpfulness_rate"]

    col3.metric(
        "Helpfulness",
        f"{rate}%"
        if rate is not None
        else "N/A"
    )

    with st.form(
        key=f"feedback_{selected_record_id}"
    ):

        rating = st.selectbox(
            "Overall rating",
            [None, 1, 2, 3, 4, 5],
            format_func=lambda value: (
                "Not rated"
                if value is None
                else f"{value}/5"
            )
        )

        helpful_choice = st.radio(
            "Was this investigation helpful?",
            ["Not answered", "Yes", "No"],
            horizontal=True
        )

        comments = st.text_area(
            "Feedback comments"
        )

        feedback_clicked = st.form_submit_button(
            "Submit Feedback"
        )

    if feedback_clicked:

        helpful = {
            "Not answered": None,
            "Yes": True,
            "No": False
        }[helpful_choice]

        try:
            feedback.add_feedback(
                investigation_id=selected_record_id,
                rating=rating,
                helpful=helpful,
                comments=comments
            )

            st.session_state[
                "investigation_message"
            ] = "Feedback submitted successfully."

            st.rerun()

        except Exception as error:
            st.error(f"Feedback failed: {error}")

    feedback_records = feedback.list_feedback(
        selected_record_id
    )

    with st.expander("View Feedback History"):

        if feedback_records:

            st.dataframe(
                feedback_records,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No feedback submitted yet.")

    # ==========================================
    # Export Investigation
    # ==========================================

    st.divider()

    st.markdown("### Export Investigation")

    export_data = {
        "investigation": record,
        "feedback": feedback_records,
        "feedback_summary": summary
    }

    export_json = json.dumps(
        export_data,
        indent=2,
        ensure_ascii=False
    )

    st.download_button(
        label="Download Investigation (JSON)",
        data=export_json.encode("utf-8"),
        file_name=(
            f"investigation_{selected_record_id}.json"
        ),
        mime="application/json",
        key=f"export_{selected_record_id}",
        on_click="ignore"
    )

    with st.expander("Preview or Copy JSON"):

        st.caption(
            "If the browser download fails, "
            "copy the JSON below and save it "
            "as a .json file."
        )

        st.code(
            export_json,
            language="json"
        )

    # ==========================================
    # Delete Investigation
    # ==========================================

    with st.expander("Delete Investigation"):

        st.warning(
            "Deleting this investigation also "
            "deletes its associated feedback."
        )

        confirmed = st.checkbox(
            "I confirm permanent deletion.",
            key=f"confirm_delete_{selected_record_id}"
        )

        if st.button(
            "Delete Investigation",
            disabled=not confirmed,
            key=f"delete_{selected_record_id}"
        ):

            if investigations.delete_investigation(
                selected_record_id
            ):

                st.session_state[
                    "investigation_message"
                ] = "Investigation deleted successfully."

                st.rerun()

            else:
                st.warning("Investigation no longer exists.")
