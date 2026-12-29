
from .navigation import get_callees, get_usages


def explain_symbol(conn, symbol):
    """Build a source-grounded explanation of an indexed symbol."""

    target, callees = get_callees(
        conn, symbol, limit=30
    )

    if target is None:
        return None

    callers = get_usages(
        conn,
        target["qualname"],
        limit=10,
        include_tests=False
    )

    explanation = {
        "symbol": target["qualname"],
        "kind": target["kind"],
        "signature": target["signature"],
        "purpose": (
            target["docstring"]
            or "No documented purpose is available."
        ),
        "file": target["path"],
        "start_line": target["start_line"],
        "end_line": target["end_line"],
        "source": target["source"],
        "callees": [],
        "callers": [],
        "limitations": [
            "Explanation is based on indexed source code.",
            "Call relationships are inferred statically.",
            "Dynamic runtime behavior may differ.",
            "Dependency results are limited to 30 outgoing calls.",
            "Caller results are limited to 10 non-test usages."
        ]
    }

    for callee in callees:

        candidates = callee["candidates"]

        dependency = {
            "call": callee["call"],
            "status": callee["status"],
            "citation": (
                f"{callee['call_file']}:"
                f"{callee['call_line']}"
            ),
            "definition": None,
            "definition_citation": None
        }

        if candidates:
            best = candidates[0]

            dependency["definition"] = best["qualname"]

            dependency["definition_citation"] = (
                f"{best['path']}:"
                f"{best['start_line']}-"
                f"{best['end_line']}"
            )

        explanation["callees"].append(dependency)

    for caller in callers:

        explanation["callers"].append({
            "symbol": caller["src_qualname"],
            "citation": (
                f"{caller['path']}:{caller['line']}"
            )
        })

    return explanation
