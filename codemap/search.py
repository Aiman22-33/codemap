import re

import numpy as np

from .embeddings import embed_texts, from_blob

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "this", "to", "with",
}


def fts_query(query):
    raw = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", query)
    tokens = []

    for tok in raw:
        low = tok.lower()
        if len(low) < 2 or low in STOPWORDS:
            continue

        tokens.append(tok)

        for part in tok.split("_"):
            if len(part) >= 2 and part.lower() not in STOPWORDS and part != tok:
                tokens.append(part)

    seen = set()
    out = []

    for t in tokens:
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)

    return " OR ".join(f'"{t}"' for t in out)


def _row_to_result(r, score=0.0):
    return {
        "id": r["id"],
        "name": r["name"],
        "qualname": r["qualname"],
        "kind": r["kind"],
        "signature": r["signature"],
        "docstring": r["docstring"],
        "path": r["path"],
        "start_line": r["start_line"],
        "score": float(score),
    }


def _filter_conditions(path_filter=None, kind_filter=None, package_filter=None):
    conditions = []
    params = []

    if package_filter:
        conditions.append("instr(f.path, ?) = 1")
        params.append(package_filter.rstrip("/") + "/")
    if path_filter:
        conditions.append("f.path LIKE ?")
        params.append("%" + path_filter + "%")

    if kind_filter:
        conditions.append("s.kind = ?")
        params.append(kind_filter)

    return conditions, params


def lexical_search(conn, query, limit=10,
                   path_filter=None, kind_filter=None, package_filter=None):

    fq = fts_query(query)

    if not fq:
        return []

    conditions, params = _filter_conditions(
        path_filter, kind_filter, package_filter
    )

    conditions.insert(0, "symbols_fts MATCH ?")
    params.insert(0, fq)

    where_clause = " AND ".join(conditions)

    rows = conn.execute(
        f"""
        SELECT s.id, s.name, s.qualname, s.kind, s.signature, s.docstring,
               s.start_line, f.path,
               bm25(symbols_fts, 10.0, 5.0, 1.0, 1.0) AS bm
        FROM symbols_fts
        JOIN symbols s ON s.id = symbols_fts.rowid
        JOIN files f ON f.id = s.file_id
        WHERE {where_clause}
        ORDER BY bm ASC
        LIMIT ?
        """,
        (*params, limit),
    ).fetchall()

    return [_row_to_result(r, -r["bm"]) for r in rows]


def semantic_search(conn, query, limit=10,
                    path_filter=None, kind_filter=None, package_filter=None):

    conditions, params = _filter_conditions(
        path_filter, kind_filter, package_filter
    )

    conditions.insert(0, "s.embedding IS NOT NULL")
    where_clause = " AND ".join(conditions)

    rows = conn.execute(
        f"""
        SELECT s.id, s.name, s.qualname, s.kind, s.signature, s.docstring,
               s.start_line, f.path, s.embedding
        FROM symbols s
        JOIN files f ON f.id = s.file_id
        WHERE {where_clause}
        """,
        params,
    ).fetchall()

    if not rows:
        return []

    qv = embed_texts([query])[0]
    qn = float(np.linalg.norm(qv)) + 1e-9

    scored = []

    for r in rows:
        v = from_blob(r["embedding"])
        vn = float(np.linalg.norm(v)) + 1e-9
        sim = float(np.dot(qv, v) / (qn * vn))
        scored.append((sim, r))

    scored.sort(key=lambda x: x[0], reverse=True)

    return [
        _row_to_result(r, sim)
        for sim, r in scored[:limit]
    ]


def hybrid_search(conn, query, limit=10, k=60,
                  lex_weight=1.0, sem_weight=1.0,
                  path_filter=None, kind_filter=None, package_filter=None):

    lex = lexical_search(
        conn, query, limit * 3, path_filter, kind_filter, package_filter
    )

    sem = semantic_search(
        conn, query, limit * 3, path_filter, kind_filter, package_filter
    )

    scores = {}
    meta = {}

    for rank, r in enumerate(lex, 1):
        scores[r["id"]] = (
            scores.get(r["id"], 0.0)
            + lex_weight / (k + rank)
        )
        meta[r["id"]] = r

    for rank, r in enumerate(sem, 1):
        scores[r["id"]] = (
            scores.get(r["id"], 0.0)
            + sem_weight / (k + rank)
        )
        meta.setdefault(r["id"], r)

    ordered = sorted(
        scores.items(),
        key=lambda kv: kv[1],
        reverse=True
    )[:limit]

    out = []

    for sid, sc in ordered:
        item = dict(meta[sid])
        item["score"] = sc
        out.append(item)

    return out


def search(conn, query, mode="hybrid", limit=10,
           lex_weight=1.0, sem_weight=1.0,
           path_filter=None, kind_filter=None, package_filter=None):

    if mode == "lexical":
        return lexical_search(
            conn, query, limit, path_filter, kind_filter, package_filter
        )

    if mode == "semantic":
        return semantic_search(
            conn, query, limit, path_filter, kind_filter, package_filter
        )

    if mode == "hybrid":
        return hybrid_search(
            conn, query, limit,
            lex_weight=lex_weight,
            sem_weight=sem_weight,
            path_filter=path_filter,
            kind_filter=kind_filter, package_filter=package_filter
        )

    raise ValueError(f"Unknown search mode: {mode}")
