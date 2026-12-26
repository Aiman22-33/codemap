import streamlit as st
from codemap.db import connect
from codemap.indexer import index_repo
from codemap.search import search
from codemap.navigation import find_symbol, get_usages, get_impact

st.set_page_config(
    page_title="CodeMap",
    page_icon="🧭",
    layout="wide"
)

st.title("🧭 CodeMap")
st.subheader("Semantic Source-Code Navigator")
st.write("Explore Python repositories using lexical, semantic and hybrid search.")

# Sidebar
st.sidebar.header("Repository")
repo_path = st.sidebar.text_input(
    "Repository path",
    value="/content/requests"
)
db_path = st.sidebar.text_input(
    "Database path",
    value="/content/requests_codemap.db"
)

if st.sidebar.button("Index Repository"):
    with st.spinner("Indexing repository..."):
        try:
            stats = index_repo(repo_path, db_path, embed=True)
            st.sidebar.success("Indexing completed!")
            st.sidebar.write(f"Files: {stats['files']}")
            st.sidebar.write(f"Symbols: {stats['symbols']}")
            st.sidebar.write(f"Call edges: {stats['edges']}")
        except Exception as e:
            st.sidebar.error(str(e))

st.divider()

# Search
st.header("🔍 Search Code")

query = st.text_input(
    "What do you want to understand?",
    placeholder="How does the library send HTTP requests?"
)

col1, col2 = st.columns(2)

with col1:
    mode = st.selectbox(
        "Search mode",
        ["hybrid", "semantic", "lexical"]
    )

with col2:
    limit = st.slider("Number of results", 1, 20, 10)

if st.button("Search"):
    if query.strip():
        try:
            conn = connect(db_path)
            results = search(conn, query, mode=mode, limit=limit)
            conn.close()

            if results:
                st.success(f"Found {len(results)} results")

                for i, result in enumerate(results, 1):
                    with st.expander(
                        f"{i}. {result['qualname']} — {result['path']}:{result['start_line']}"
                    ):
                        st.write("**Type:**", result["kind"])
                        st.write("**Signature:**", result["signature"])
                        st.write("**Description:**", result["docstring"] or "No docstring")
                        st.write("**Score:**", round(result["score"], 4))
            else:
                st.warning("No matching symbols found.")

        except Exception as e:
            st.error(f"Search failed: {e}")
    else:
        st.warning("Please enter a search query.")

st.divider()
st.header("🧭 Code Navigation")

symbol = st.text_input(
    "Enter a function or class name",
    placeholder="Session.request"
)

tab1, tab2, tab3 = st.tabs([
    "Inspect Symbol",
    "Find Usages",
    "Impact Analysis"
])

with tab1:
    if st.button("Inspect Function"):
        if symbol.strip():
            conn = connect(db_path)
            row = find_symbol(conn, symbol)
            conn.close()

            if row:
                st.success(f"Found: {row['qualname']}")
                st.write("**Location:**", f"{row['path']}:{row['start_line']}-{row['end_line']}")
                st.write("**Signature:**", row["signature"])
                st.write("**Description:**", row["docstring"] or "No description")
                st.code(row["source"] or "", language="python")
            else:
                st.warning("Symbol not found.")

with tab2:
    if st.button("Find Callers"):
        if symbol.strip():
            conn = connect(db_path)
            rows = get_usages(conn, symbol, 30, include_tests=True)
            conn.close()

            if rows:
                st.success(f"Found {len(rows)} probable usages")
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

with tab3:
    depth = st.slider("Impact depth", 1, 5, 2, key="impact_depth")

    if st.button("Analyze Impact"):
        if symbol.strip():
            conn = connect(db_path)
            target, levels = get_impact(
                conn, symbol, depth, include_tests=True
            )
            conn.close()

            if target:
                st.success(f"Impact analysis: {target['qualname']}")
                st.write(
                    f"**Target:** {target['path']}:{target['start_line']}"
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
                                    "Yes" if "test" in r["path"].lower()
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
