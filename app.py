
import streamlit as st
from pathlib import Path
from contextlib import closing

from codemap.db import connect

from codemap.repository_health_ui import (
    render_repository_health,
    render_reference_freshness
)
from codemap.repository_manager import RepositoryManager
from codemap.search import search
from codemap.explanation import explain_symbol
from codemap.investigation_ui import render_investigations
from codemap.visualization import build_dependency_graph
from codemap.navigation import find_symbol, get_usages, get_impact, get_callees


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
            refreshed = manager.refresh_repository(
                selected_id
            )

            st.session_state["repo_message"] = (
                f"{refreshed['name']} refreshed successfully! "
                f"Mode: {refreshed['indexing_mode']}. "
                f"Reindexed: {refreshed['reindexed_files']} files."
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

repository_freshness = render_repository_health(
    selected_repo
)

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

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Inspect Symbol",
    "Find Usages",
    "Impact Analysis",
    "Find Callees",
    "Explain Symbol",
    "Saved Investigations"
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

                    render_reference_freshness(
                        db_path,
                        repo_path,
                        [
                            f"{row['path']}:"
                            f"{row['start_line']}-"
                            f"{row['end_line']}"
                        ]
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



# ==========================================
# Find Callees
# ==========================================

with tab4:

    st.subheader("Outgoing Dependencies")

    st.caption(
        "Explore functions called by the selected symbol. "
        "Matches are inferred from static source analysis "
        "and are not guaranteed runtime dependencies."
    )

    callee_limit = st.slider(
        "Maximum outgoing calls",
        10,
        100,
        50,
        key="callee_limit"
    )

    if st.button("Find Outgoing Calls"):

        if not symbol.strip():
            st.warning("Enter a symbol name.")

        else:
            try:
                with closing(connect(db_path)) as conn:
                    target, callees = get_callees(
                        conn,
                        symbol.strip(),
                        limit=callee_limit
                    )

                if target is None:
                    st.warning("Symbol not found.")

                elif not callees:
                    st.info("No outgoing calls found.")

                else:
                    st.success(
                        f"Found {len(callees)} outgoing call sites"
                    )

                    st.write(
                        "**Selected symbol:**",
                        target["qualname"]
                    )

                    st.caption(
                        f"Source: {target['path']}:"
                        f"{target['start_line']}-"
                        f"{target['end_line']}"
                    )

                    probable = sum(
                        c["status"] == "Probable match"
                        for c in callees
                    )

                    ambiguous = sum(
                        c["status"] == "Ambiguous"
                        for c in callees
                    )

                    unresolved = sum(
                        c["status"] == "Unresolved"
                        for c in callees
                    )

                    c1, c2, c3 = st.columns(3)

                    c1.metric("Probable matches", probable)
                    c2.metric("Ambiguous", ambiguous)
                    c3.metric("Unresolved", unresolved)

                    st.divider()

                    st.subheader("Dependency Graph")

                    st.caption(
                        "Blue: selected symbol | "
                        "Green: probable match | "
                        "Yellow: ambiguous | "
                        "Grey: unresolved"
                    )

                    graph = build_dependency_graph(
                        target, callees
                    )

                    st.graphviz_chart(graph)

                    st.caption(
                        "The graph shows direct outgoing calls "
                        "and top-ranked candidate definitions. "
                        "Dashed arrows indicate uncertainty."
                    )

                    st.divider()
                    st.subheader("Detailed Call Results")

                    for i, callee in enumerate(callees, 1):

                        status = callee["status"]

                        icon = {
                            "Probable match": "🟢",
                            "Ambiguous": "🟡",
                            "Unresolved": "⚪"
                        }.get(status, "⚪")

                        with st.expander(
                            f"{icon} {i}. {callee['call']} "
                            f"— Line {callee['call_line']} "
                            f"— {status}"
                        ):

                            st.write(
                                "**Call site:**",
                                f"{callee['call_file']}:"
                                f"{callee['call_line']}"
                            )

                            st.write("**Status:**", status)

                            candidates = callee["candidates"]

                            if candidates:

                                best = candidates[0]

                                st.write(
                                    "**Top-ranked candidate:**",
                                    best["qualname"]
                                )

                                st.caption(
                                    f"{best['path']}:"
                                    f"{best['start_line']}"
                                )

                                st.dataframe(
                                    [
                                        {
                                            "Rank": rank,
                                            "Definition": c["qualname"],
                                            "Type": c["kind"],
                                            "File": c["path"],
                                            "Start line": c["start_line"],
                                            "End line": c["end_line"],
                                            "Score": c.get(
                                                "resolution_score", 0
                                            )
                                        }
                                        for rank, c in enumerate(
                                            candidates, 1
                                        )
                                    ],
                                    use_container_width=True,
                                    hide_index=True
                                )

                                st.caption(
                                    "Scores are heuristic ranking "
                                    "values, not probabilities."
                                )

                            else:
                                st.info(
                                    "No matching indexed definition. "
                                    "This may be a built-in function, "
                                    "external dependency or "
                                    "unresolved dynamic call."
                                )

            except Exception as e:
                st.error(f"Callee navigation failed: {e}")



# ==========================================
# Explain Symbol
# ==========================================


with tab5:

    st.subheader("Source-Grounded Code Explanation")

    st.caption(
        "Understand Python symbols using indexed source "
        "code, documentation and probable dependencies."
    )

    explanation_mode = st.radio(
        "Explanation mode",
        [
            "Local source-based explanation",
            "Gemini AI explanation"
        ],
        key=f"explanation_mode_{selected_id}"
    )

    use_ai = explanation_mode == "Gemini AI explanation"

    consent = False

    if use_ai:

        st.warning(
            "AI mode sends selected repository evidence "
            "to Google Gemini. Only proceed if you are "
            "authorized to share this source code."
        )

        consent = st.checkbox(
            "I authorize sending the selected source "
            "evidence to Gemini.",
            key=f"ai_consent_{selected_id}_{symbol.strip()}"
        )

    # Identify the current repository and index version
    index_path = Path(db_path)

    index_version = (
        index_path.stat().st_mtime_ns
        if index_path.exists()
        else None
    )

    explanation_context = (
        selected_id,
        str(db_path),
        index_version,
        repository_freshness["status"],
        symbol.strip(),
        explanation_mode,
        consent
    )

    # Clear previous results when the context changes
    if (
        st.session_state.get("explanation_context")
        != explanation_context
    ):
        st.session_state.pop("explanation_result", None)
        st.session_state.pop("ai_explanation_result", None)
        st.session_state.pop("explanation_notice", None)

        st.session_state["explanation_context"] = (
            explanation_context
        )

    if use_ai and repository_freshness["status"] != "current":

        st.warning(
            "AI generation requires a verified current index. "
            "Refresh the repository first."
        )

    generate_clicked = st.button(
        "Generate Explanation",
        disabled=use_ai and (
            not consent
            or repository_freshness["status"] != "current"
        ),
        key="generate_code_explanation"
    )

    if generate_clicked:

        st.session_state.pop("explanation_result", None)
        st.session_state.pop("ai_explanation_result", None)
        st.session_state.pop("explanation_notice", None)

        if not symbol.strip():

            st.warning("Enter a symbol name.")

        else:

            try:

                with closing(connect(db_path)) as conn:

                    result = explain_symbol(
                        conn,
                        symbol.strip()
                    )

                if result is None:

                    st.warning("Symbol not found.")

                else:

                    st.session_state[
                        "explanation_result"
                    ] = result

                    if use_ai:

                        try:

                            from codemap.llm_explanation import (
                                generate_ai_explanation
                            )

                            with st.spinner(
                                "Generating AI explanation..."
                            ):

                                ai_result = generate_ai_explanation(
                                    result,
                                    allow_external=consent,
                                    max_attempts=4
                                )

                            validation = ai_result[
                                "citation_validation"
                            ]

                            if validation["passed"]:

                                st.session_state[
                                    "ai_explanation_result"
                                ] = ai_result

                            else:

                                st.session_state[
                                    "explanation_notice"
                                ] = (
                                    "AI citation validation failed. "
                                    "Showing the local explanation."
                                )

                        except PermissionError:

                            st.session_state[
                                "explanation_notice"
                            ] = (
                                "External generation blocked by "
                                "privacy or permission checks. "
                                "Showing the local explanation."
                            )

                        except Exception:

                            st.session_state[
                                "explanation_notice"
                            ] = (
                                "AI generation is unavailable. "
                                "Check API configuration, quota "
                                "or connectivity. Showing the "
                                "local explanation."
                            )

            except Exception:

                st.error(
                    "Unable to retrieve the selected "
                    "symbol explanation."
                )

    # Restore results across Streamlit reruns
    result = st.session_state.get(
        "explanation_result"
    )

    ai_result = st.session_state.get(
        "ai_explanation_result"
    )

    notice = st.session_state.get(
        "explanation_notice"
    )

    if notice:

        st.warning(notice)

    # AI explanation section
    if ai_result is not None:

        st.success(
            "AI explanation generated. "
            "Citation reference checks passed."
        )

        st.caption(
            f"Model: {ai_result['model']}"
        )

        st.subheader("Gemini AI Explanation")

        st.markdown(
            ai_result["explanation"]
        )

        validation = ai_result[
            "citation_validation"
        ]

        security = ai_result[
            "security_screening"
        ]

        st.subheader("AI Evaluation Metrics")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Citation validity",
            f"{validation['citation_validity']}%"
        )

        col2.metric(
            "Latency",
            f"{ai_result['latency_seconds']} s"
        )

        col3.metric(
            "Total tokens",
            ai_result["total_tokens"]
            if ai_result["total_tokens"] is not None
            else "N/A"
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Unique citations",
            validation["total_citations"]
        )

        col5.metric(
            "Unsupported citations",
            validation["unsupported_citations"]
        )

        col6.metric(
            "API attempts",
            ai_result["attempts"]
        )

        with st.expander("Citation Validation Details"):

            st.dataframe(
                validation["details"],
                use_container_width=True,
                hide_index=True
            )

        with st.expander("Privacy and Token Metrics"):

            st.write(
                "Security screening passed:",
                security["passed"]
            )

            st.write(
                "Sensitive-data findings:",
                security["total_findings"]
            )

            st.write(
                "Input tokens:",
                ai_result["input_tokens"]
            )

            st.write(
                "Output tokens:",
                ai_result["output_tokens"]
            )

            st.write(
                "Prompt characters:",
                ai_result["prompt_characters"]
            )

        st.info(
            "Citation validation checks source references, "
            "not the factual accuracy of every AI claim. "
            "Review the supporting source evidence below."
        )

        st.divider()

    # Local source-grounded explanation
    if result is not None:

        st.subheader("Local Source-Based Explanation")

        references = [
            f"{result['file']}:"
            f"{result['start_line']}-"
            f"{result['end_line']}"
        ]

        for callee in result["callees"]:

            if callee.get("citation"):
                references.append(callee["citation"])

            if callee.get("definition_citation"):
                references.append(
                    callee["definition_citation"]
                )

        for caller in result["callers"]:

            if caller.get("citation"):
                references.append(caller["citation"])

        render_reference_freshness(
            db_path,
            repo_path,
            list(dict.fromkeys(references))
        )

        st.success(
            f"Explanation: {result['symbol']}"
        )

        st.caption(
            f"Source: {result['file']}:"
            f"{result['start_line']}-"
            f"{result['end_line']}"
        )

        st.write(
            "**Symbol type:**",
            result["kind"]
        )

        st.subheader("Purpose")

        purpose = result["purpose"]

        summary = purpose.split(
            chr(10) * 2
        )[0]

        st.text(summary)

        with st.expander("Full Documentation"):

            st.text(purpose)

        with st.expander("Function Signature"):

            st.code(
                result["signature"] or "",
                language="python"
            )

        col1, col2 = st.columns(2)

        col1.metric(
            "Outgoing calls shown",
            len(result["callees"])
        )

        col2.metric(
            "Probable callers shown",
            len(result["callers"])
        )

        st.subheader("Outgoing Dependencies")

        if result["callees"]:

            st.dataframe(
                [
                    {
                        "Call": c["call"],
                        "Status": c["status"],
                        "Call-site citation": c["citation"],
                        "Top candidate": (
                            c["definition"] or "Unknown"
                        ),
                        "Definition citation": (
                            c["definition_citation"] or "N/A"
                        )
                    }
                    for c in result["callees"]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No outgoing calls found.")

        st.subheader("Probable Callers")

        if result["callers"]:

            st.dataframe(
                [
                    {
                        "Caller": c["symbol"],
                        "Call-site citation": c["citation"]
                    }
                    for c in result["callers"]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No probable callers found.")

        with st.expander("Supporting Source Code"):

            st.caption(
                f"{result['file']}:"
                f"{result['start_line']}-"
                f"{result['end_line']}"
            )

            st.code(
                result["source"] or "",
                language="python"
            )

        st.subheader("Explanation Limitations")

        for limitation in result["limitations"]:

            st.write("-", limitation)

        st.info(
            "The local explanation is extracted from "
            "indexed source evidence and does not "
            "require an external AI service."
        )


# ==========================================
# Saved Investigations
# ==========================================

with tab6:

    render_investigations(
        repository_id=selected_id,
        repository_name=selected_repo["name"],
        query=query,
        search_mode=mode,
        symbol=symbol,
        db_path=db_path,
        workspace_path=(
            Path(__file__).resolve().parent
            / ".codemap_workspace"
        )
    )
