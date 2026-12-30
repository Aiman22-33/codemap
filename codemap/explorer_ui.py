import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import streamlit as st

from .db import connect
from .explorer import architecture_answer, folders, imports, location, neighbors, rate, rating_key, ratings
from .investigation_db import connect_investigations
from .navigation import find_symbol
from .search import search


def trace(conn, start, key):
    st.markdown("#### Architecture trace")
    st.caption("Follow possible calls from this result. Static evidence cannot confirm runtime dispatch.")
    if st.checkbox("How does this result delegate work? Show two steps", key="answer_" + key + str(start)):
        st.text("\n".join(architecture_answer(conn, start)))
    sid = start
    seen = set()
    for depth in range(5):
        if sid in seen:
            st.info("Cycle detected. This definition is already in the trace.")
            break
        seen.add(sid)
        row = find_symbol(conn, sid)
        if row is None:
            st.warning("Index changed. Run the search again.")
            break
        st.text(f"{depth+1}. {location(row)}–{row['end_line']}")
        st.code(row["source"] or "", language="python")
        links = imports(conn, row["file_id"])
        if links:
            with st.expander("Static imports in " + row["path"]):
                st.dataframe(links, hide_index=True)
        if depth == 4:
            st.caption("Trace limit reached.")
            break
        options, unresolved = neighbors(conn, sid)
        if unresolved:
            st.text("Unresolved calls: " + ", ".join(unresolved))
        if not options:
            break
        st.caption("Up to 30 usages and 30 calls, with up to 10 candidates per call.")
        key += f"_{sid}"
        choice = st.selectbox("Follow a caller or callee", ["Stop here", *options], key=key)
        if choice not in options:
            break
        sid = options[choice]


def render_search(repo, query, mode, limit, path_filter, kind_filter):
    rid = repo["id"]
    revision = (repo.get("revision") or {}).get("content_fingerprint")
    db = Path(repo["db_path"])
    workspace = Path(__file__).resolve().parents[1] / ".codemap_workspace"
    with closing(connect(db)) as conn:
        package = st.selectbox("Package folder (includes subfolders)", [None, *folders(conn)],
                               format_func=lambda p: p or "All packages", key=f"pkg_{rid}")
        context = (rid, revision, db.stat().st_mtime_ns, query.strip(), mode, limit,
                   path_filter, kind_filter, package)
        key = sha256(repr(context).encode()).hexdigest()[:20]
        if st.session_state.get("search_context") != key:
            st.session_state.pop("search_hits", None)
            st.session_state.search_context = key
        if st.button("Search"):
            st.session_state.pop("search_hits", None)
            if not query.strip():
                st.warning("Please enter a search query.")
                return
            st.session_state.search_hits = search(
                conn, query.strip(), mode=mode, limit=limit, path_filter=path_filter or None,
                kind_filter=None if kind_filter == "All" else kind_filter, package_filter=package)
        hits = st.session_state.get("search_hits")
        if hits is None:
            return
        if not hits:
            st.warning("No matching symbols found.")
            return
        st.success(f"Found {len(hits)} results")
        st.caption("Rate individual matches locally. Match ratings are separate from investigation feedback.")
        with closing(connect_investigations(workspace / "investigations.db")) as store:
            saved = ratings(store, rid, revision, query, mode)
            scores = {rating_key(rid, revision, query, mode, r): r["rating"] for r in saved}
            for i, hit in enumerate(hits, 1):
                item = find_symbol(conn, hit["id"])
                if item is None:
                    st.warning("Refresh the search to see this definition.")
                    continue
                tag = f"{key}_{hit['id']}"
                with st.expander(f"{i}. {location(item)}"):
                    st.text(f"{item['kind']} · score {hit['score']:.4f}")
                    st.text(item["signature"] or "")
                    st.text(item["docstring"] or "No docstring")
                    snippet = (item["source"] or "").splitlines()[:12]
                    if snippet:
                        first = item["start_line"]
                        st.text(f"{item['path']}:{first}-{first+len(snippet)-1}")
                        st.code("\n".join(snippet), language="python")
                    if revision:
                        identity = rating_key(rid, revision, query, mode, item)
                        with st.form("rating_" + tag):
                            value = st.selectbox("Relevance (1 low, 5 high)", range(1, 6),
                                                 index=scores.get(identity, 3)-1)
                            if st.form_submit_button("Save match rating"):
                                rate(store, identity, value)
                                st.success("Match rating saved")
                    if st.button("Trace this result", key="open_" + tag):
                        st.session_state.trace_start = (key, hit["id"])
            saved = ratings(store, rid, revision, query, mode)
            if saved:
                st.download_button("Download ratings for this query and mode",
                                   json.dumps(saved, indent=2), "match_ratings.json", "application/json")
        trace_key, sid = st.session_state.get("trace_start", (None, None))
        if trace_key == key:
            trace(conn, sid, "trace_" + key)
