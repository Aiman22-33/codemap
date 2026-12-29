
import streamlit as st
from pathlib import Path
from contextlib import closing

from codemap.db import connect
from codemap.repository_manager import RepositoryManager
from codemap.search import search
from codemap.navigation import find_symbol, get_usages, get_impact


st.set_page_config(
    page_title="CodeMap",
    page_icon="🧭",
    layout="wide"
)

manager = RepositoryManager(
    Path(__file__).resolve().parent / ".codemap_workspace"
)

st.title("🧭 CodeMap")
st.subheader("Semantic Source-Code Navigator")
st.write(
    "Explore Python repositories using lexical, "
    "semantic and hybrid search."
)

# ==========================================
# Repository Management
# ==========================================

st.sidebar.header("📁 Repository Manager")

if "repo_message" in st.session_state:
    st.sidebar.success(st.session_state.pop("repo_message"))

with st.sidebar.expander("➕ Add Repository"):

    new_name = st.text_input(
        "Repository name",
        placeholder="Example: Flask"
    )

    new_path = st.text_input(
        "Repository path",
        placeholder="/content/flask"
    )

    enable_embeddings = st.checkbox(
        "Generate semantic embeddings",
        value=True
    )

    if st.button("Add and Index Repository"):

        if not new_name.strip() or not new_path.strip():
            st.warning("Enter a repository name and path.")

        else:
            with st.spinner("Indexing repository..."):
                try:
                    repo = manager.add_repository(
                        name=new_name,
                        repo_path=new_path,
                        embed=enable_embeddings
                    )

                    st.session_state["repo_message"] = (
                        f"{repo['name']} added successfully!"
                    )

                    st.rerun()

                except Exception as e:
                    st.error(str(e))


repositories = manager.list_repositories()

if not repositories:
    st.info("Add a repository using the sidebar to get started.")
    st.stop()


repo_options = {
    repo["id"]: repo for repo in repositories
}

selected_id = st.sidebar.selectbox(
    "Active repository",
    options=list(repo_options.keys()),
    format_func=lambda repo_id: repo_options[repo_id]["name"]
)

selected_repo = repo_options[selected_id]

repo_path = selected_repo["path"]
db_path = selected_repo["db_path"]


# ==========================================
# Repository Statistics
# ==========================================

st.sidebar.divider()
st.sidebar.subheader("📊 Repository Statistics")

st.sidebar.write("**Name:**", selected_repo["name"])
st.sidebar.write("**Status:**", selected_repo["status"])

col_a, col_b = st.sidebar.columns(2)

col_a.metric("Files", selected_repo["files"])
col_b.metric("Symbols", selected_repo["symbols"])

col_c, col_d = st.sidebar.columns(2)

col_c.metric("Call edges", selected_repo["edges"])
col_d.metric("Size", f"{selected_repo['size_mb']} MB")

st.sidebar.caption(
    f"Last indexed: {selected_repo['updated_at']}"
)

st.sidebar.caption(f"Source: {repo_path}")

st.sidebar.write(
    "**Embeddings:**",
    "Enabled" if selected_repo["embed"] else "Disabled"
)


# ==========================================
# Refresh Repository
# ==========================================

st.sidebar.divider()

if st.sidebar.button("🔄 Refresh Repository"):

    with st.spinner("Refreshing repository index..."):
        try:
            manager.refresh_repository(selected_id)

            st.session_state["repo_message"] = (
                f"{selected_repo['name']} refreshed successfully!"
            )

            st.rerun()

        except Exception as e:
            st.sidebar.error(f"Refresh failed: {e}")


# ==========================================
# Remove Repository
# ==========================================

with st.sidebar.expander("🗑️ Remove Repository"):

    st.warning(
        "This removes the registered index, "
        "not the original source code."
    )

    confirm_remove = st.checkbox(
        f"Confirm removal of {selected_repo['name']}",
        key=f"remove_{selected_id}"
    )

    if st.button(
        "Remove Repository",
        disabled=not confirm_remove
    ):
        try:
            manager.remove_repository(selected_id)

            st.session_state["repo_message"] = (
                f"{selected_repo['name']} removed successfully!"
            )

            st.rerun()

        except Exception as e:
            st.error(f"Removal failed: {e}")


# ==========================================
# Active Repository
# ==========================================

if not Path(db_path).is_file():
    st.error("Repository index is missing. Refresh the repository.")
    st.stop()

st.info(f"Active repository: {selected_repo['name']}")

st.divider()


# ==========================================
# Search Code
# ==========================================

st.header("🔍 Search Code")

query = st.text_input(
    "What do you want to understand?",
    placeholder="How does this library work?",
    key=f"query_{selected_id}"
)

col1, col2 = st.columns(2)

with col1:

    available_modes = (
        ["hybrid", "semantic", "lexical"]
        if selected_repo["embed"]
        else ["lexical"]
    )

    mode = st.selectbox(
        "Search mode",
        available_modes,
        key=f"mode_{selected_id}"
    )

with col2:
    limit = st.slider("Number of results", 1, 20, 10)


# Search filters

st.subheader("Search Filters")

col3, col4 = st.columns(2)

with col3:
    path_filter = st.text_input(
        "Filter by file path",
        placeholder="e.g. src/requests",
        key=f"path_{selected_id}"
    )

with col4:
    kind_filter = st.selectbox(
        "Filter by symbol type",
        ["All", "function", "async_function", "class"]
    )


if st.button("Search"):

    if not query.strip():
        st.warning("Please enter a search query.")

    else:
        try:
            with closing(connect(db_path)) as conn:

                results = search(
                    conn,
                    query,
                    mode=mode,
                    limit=limit,
                    path_filter=path_filter or None,
                    kind_filter=(
                        None if kind_filter == "All"
                        else kind_filter
                    )
                )

            if results:
                st.success(f"Found {len(results)} results")

                for i, result in enumerate(results, 1):

                    with st.expander(
                        f"{i}. {result['qualname']} — "
                        f"{result['path']}:{result['start_line']}"
                    ):

                        st.write("**Type:**", result["kind"])
                        st.write("**Signature:**", result["signature"])

                        st.write(
                            "**Description:**",
                            result["docstring"] or "No docstring"
                        )

                        st.write(
                            "**Score:**",
                            round(result["score"], 4)
                        )

                        st.caption(
                            f"Source: {result['path']}:"
                            f"{result['start_line']}"
                        )

            else:
                st.warning("No matching symbols found.")

        except Exception as e:
            st.error(f"Search failed: {e}")


# ==========================================
# Code Navigation
# ==========================================

st.divider()
st.header("🧭 Code Navigation")

symbol = st.text_input(
    "Enter a function or class name",
    placeholder="Session.request",
    key=f"symbol_{selected_id}"
)

tab1, tab2, tab3 = st.tabs([
    "Inspect Symbol",
    "Find Usages",
    "Impact Analysis"
])


# Inspect Symbol

with tab1:

    if st.button("Inspect Function"):

        if not symbol.strip():
            st.warning("Enter a symbol name.")

        else:
            try:
                with closing(connect(db_path)) as conn:
                    row = find_symbol(conn, symbol)

                if row:
                    st.success(f"Found: {row['qualname']}")

                    st.write(
                        "**Location:**",
                        f"{row['path']}:{row['start_line']}-"
                        f"{row['end_line']}"
                    )

                    st.write("**Signature:**", row["signature"])

                    st.write(
                        "**Description:**",
                        row["docstring"] or "No description"
                    )

                    st.code(
                        row["source"] or "",
                        language="python"
                    )

                else:
                    st.warning("Symbol not found.")

            except Exception as e:
                st.error(f"Inspection failed: {e}")


# Find Usages

with tab2:

    st.caption(
        "Call relationships are inferred using static analysis "
        "and may contain false matches."
    )

    if st.button("Find Callers"):

        if not symbol.strip():
            st.warning("Enter a symbol name.")

        else:
            try:
                with closing(connect(db_path)) as conn:

                    rows = get_usages(
                        conn,
                        symbol,
                        30,
                        include_tests=True
                    )

                if rows:
                    st.success(
                        f"Found {len(rows)} probable usages"
                    )

                    st.dataframe([
                        {
                            "Caller": r["src_qualname"],
                            "File": r["path"],
                            "Line": r["line"],
                            "Calls": r["dst_name"]
                        }
                        for r in rows
                    ], use_container_width=True)

                else:
                    st.info("No usages found.")

            except Exception as e:
                st.error(f"Usage search failed: {e}")


# Impact Analysis

with tab3:

    st.caption(
        "Impact analysis shows probable direct and indirect "
        "callers, not confirmed runtime dependencies."
    )

    depth = st.slider(
        "Impact depth",
        1,
        5,
        2,
        key="impact_depth"
    )

    if st.button("Analyze Impact"):

        if not symbol.strip():
            st.warning("Enter a symbol name.")

        else:
            try:
                with closing(connect(db_path)) as conn:

                    target, levels = get_impact(
                        conn,
                        symbol,
                        depth,
                        include_tests=True
                    )

                if target:

                    st.success(
                        f"Impact analysis: {target['qualname']}"
                    )

                    st.write(
                        f"**Target:** {target['path']}:"
                        f"{target['start_line']}"
                    )

                    if levels:

                        for d, rows in levels:

                            st.subheader(
                                "Direct callers" if d == 1
                                else f"Indirect callers (depth {d})"
                            )

                            st.dataframe([
                                {
                                    "Function": r["qualname"],
                                    "File": r["path"],
                                    "Test": (
                                        "Yes"
                                        if "test" in r["path"].lower()
                                        or r["name"].startswith("test_")
                                        else "No"
                                    )
                                }
                                for r in rows
                            ], use_container_width=True)

                    else:
                        st.info("No callers found.")

                else:
                    st.warning("Symbol not found.")

            except Exception as e:
                st.error(f"Impact analysis failed: {e}")
