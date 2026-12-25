import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codemap.db import connect
from codemap.search import search

# (label, mode, extra kwargs)
MODES = [
    ("Lexical", "lexical", {}),
    ("Semantic", "semantic", {}),
    ("Hybrid (1:1)", "hybrid", {}),
    ("Hybrid (sem×2)", "hybrid", {"sem_weight": 2.0}),
    ("Hybrid (sem×3)", "hybrid", {"sem_weight": 3.0}),
]


def pct(x):
    return f"{x * 100:.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--queries", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    queries = json.loads(Path(args.queries).read_text())
    conn = connect(args.db)

    existing = {r["qualname"] for r in conn.execute("SELECT qualname FROM symbols")}
    missing = sorted({t for q in queries for t in q["targets"] if t not in existing})
    if missing:
        print("WARNING — targets not found in DB (fix or remove these queries):")
        for m in missing:
            print("  -", m)
        print()

    # Warm-up: load embedding model + cache, not timed
    try:
        search(conn, "warmup query", mode="semantic", limit=1)
        search(conn, "warmup query", mode="hybrid", limit=1)
    except Exception as exc:
        print(f"[warn] warm-up failed: {exc}")

    labels = [m[0] for m in MODES]
    ranks = {lab: [] for lab in labels}
    lats = {lab: [] for lab in labels}
    per_query = []

    for q in queries:
        row = {"query": q["query"], "targets": q["targets"]}
        for label, mode, kwargs in MODES:
            t0 = time.perf_counter()
            results = search(conn, q["query"], mode=mode, limit=args.limit, **kwargs)
            dt_ms = (time.perf_counter() - t0) * 1000
            lats[label].append(dt_ms)

            rank = None
            for i, r in enumerate(results, 1):
                if r["qualname"] in q["targets"]:
                    rank = i
                    break
            ranks[label].append(rank)
            row[label] = {"rank": rank, "latency_ms": round(dt_ms, 1)}
        per_query.append(row)

    conn.close()

    n = len(queries)
    summary = {}
    for label in labels:
        rs = ranks[label]
        hit1 = sum(1 for r in rs if r == 1) / n
        hit5 = sum(1 for r in rs if r is not None and r <= 5) / n
        mrr = sum((1.0 / r) if r else 0.0 for r in rs) / n
        avg_lat = sum(lats[label]) / n
        summary[label] = {
            "hit@1": round(hit1, 4),
            "hit@5": round(hit5, 4),
            "mrr": round(mrr, 4),
            "avg_latency_ms": round(avg_lat, 2),
        }

    print(f"\n=== Evaluation: {Path(args.db).name} | {n} queries | top-{args.limit} ===")
    print("\nMarkdown summary (paste into report):\n")
    print("| Mode | Hit@1 | Hit@5 | MRR | Avg latency (ms) |")
    print("|---|---|---|---|---|")
    for label in labels:
        s = summary[label]
        print(
            f"| {label} | {pct(s['hit@1'])} | {pct(s['hit@5'])} "
            f"| {s['mrr']:.3f} | {s['avg_latency_ms']:.1f} |"
        )

    print("\nPer-query ranks:\n")
    header = "| Query | " + " | ".join(labels) + " |"
    sep = "|---|" + "---|" * len(labels)
    print(header)
    print(sep)
    for row in per_query:
        cells = []
        for label in labels:
            r = row[label]["rank"]
            cells.append(str(r) if r else "—")
        print(f"| {row['query'][:60]} | " + " | ".join(cells) + " |")

    out_path = (
        Path(args.out)
        if args.out
        else Path(args.queries).with_name("results_" + Path(args.db).stem + ".json")
    )
    out_path.write_text(json.dumps({"summary": summary, "per_query": per_query}, indent=2))
    print(f"\nSaved JSON → {out_path}")


if __name__ == "__main__":
    main()
