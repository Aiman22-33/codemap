from pathlib import Path

SUPER_GENERIC = {
    "get", "set", "put", "post", "head", "patch", "delete", "options", "send",
    "read", "write", "open", "close", "run", "call", "load", "loads", "dump",
    "dumps", "update", "items", "keys", "values", "pop", "add", "remove",
    "clear", "copy", "format", "join", "split", "strip", "encode", "decode",
    "main", "init", "len", "str", "repr", "iter", "next", "enter", "exit",
    "start", "stop", "connect", "prepare", "text", "content", "json",
}


def is_test_path(path):
    if not path:
        return False
    p = Path(path)
    name = p.name.lower()
    return name.startswith("test_") or "tests" in p.parts or "test" in p.parts


def package_of(path):
    if not path:
        return ""
    parts = Path(path).with_suffix("").parts
    if "src" in parts:
        i = parts.index("src")
        if i + 1 < len(parts):
            return parts[i + 1]
    return parts[0] if len(parts) > 1 else ""


def find_symbol(conn, symbol):
    if isinstance(symbol, int):
        return conn.execute(
            "SELECT s.*, f.path FROM symbols s JOIN files f ON f.id=s.file_id WHERE s.id=?",
            (symbol,)
        ).fetchone()
    return conn.execute(
        """
        SELECT s.*, f.path
        FROM symbols s
        JOIN files f ON f.id = s.file_id
        WHERE s.qualname = ? OR s.name = ?
        ORDER BY CASE WHEN s.qualname = ? THEN 0 ELSE 1 END, length(s.qualname)
        LIMIT 1
        """,
        (symbol, symbol, symbol),
    ).fetchone()


def _target_dict(row, symbol):
    if row is not None:
        return {
            "id": row["id"],
            "name": row["name"],
            "qualname": row["qualname"],
            "kind": row["kind"],
            "path": row["path"],
        }
    return {
        "id": None,
        "name": symbol.split(".")[-1],
        "qualname": symbol,
        "kind": "function",
        "path": "",
    }


def match_call(dst, target, caller_qualname="", caller_path=""):
    """Case-sensitive, conservative matching of a call site to a target symbol."""
    if not dst:
        return False

    name = target["name"]
    qn = target["qualname"]
    kind = target["kind"]
    pkg = package_of(target.get("path", ""))

    if dst == qn:
        return True

    if kind == "class":
        return dst == name or dst.endswith("." + name)

    # Method / nested function (qualname contains a class)
    if "." in qn:
        class_part = qn.rsplit(".", 1)[0]
        cls_short = class_part.split(".")[-1]

        if dst in (
            f"self.{name}",
            f"cls.{name}",
            f"{cls_short}.{name}",
            f"{class_part}.{name}",
        ):
            return True

        if dst == name:
            return caller_qualname.startswith(class_part + ".") or caller_qualname.startswith(
                cls_short + "."
            )

        if name not in SUPER_GENERIC and dst.endswith("." + name):
            # avoid module-level api calls like requests.request being treated as Session.request
            if pkg and dst.startswith(pkg + "."):
                return False
            return True

        return False

    # Module-level function
    if dst == name:
        return True
    if pkg and dst == f"{pkg}.{name}":
        return True
    if name not in SUPER_GENERIC and dst.endswith("." + name):
        return True
    return False


def _all_edges(conn):
    return conn.execute(
        """
        SELECT e.dst_name, e.line,
               s.id AS src_id, s.qualname AS src_qualname, s.name AS src_name,
               s.kind AS src_kind, f.path AS src_path
        FROM edges e
        JOIN symbols s ON s.id = e.src_id
        JOIN files f ON f.id = s.file_id
        """
    ).fetchall()


def get_usages(conn, symbol, limit=30, include_tests=True):
    target = _target_dict(find_symbol(conn, symbol), symbol)
    rows = []
    for e in _all_edges(conn):
        if not include_tests and is_test_path(e["src_path"]):
            continue
        if match_call(e["dst_name"], target, e["src_qualname"], e["src_path"]):
            rows.append(
                {
                    "src_id": e["src_id"],
                    "src_qualname": e["src_qualname"],
                    "src_name": e["src_name"],
                    "src_kind": e["src_kind"],
                    "path": e["src_path"],
                    "line": e["line"],
                    "dst_name": e["dst_name"],
                }
            )
    rows.sort(key=lambda r: (r["path"], r["line"], r["src_qualname"]))
    return rows[:limit]


def get_impact(conn, symbol, depth=2, include_tests=True):
    target_row = find_symbol(conn, symbol)
    target = _target_dict(target_row, symbol)
    edges = _all_edges(conn)

    seen = set()
    if target["id"] is not None:
        seen.add(target["id"])

    current = [target]
    levels = []

    for d in range(1, depth + 1):
        if not current:
            break

        callers = {}
        for node in current:
            for e in edges:
                if not include_tests and is_test_path(e["src_path"]):
                    continue
                if e["src_id"] in seen:
                    continue
                if match_call(e["dst_name"], node, e["src_qualname"], e["src_path"]):
                    callers[e["src_id"]] = {
                        "id": e["src_id"],
                        "name": e["src_name"],
                        "qualname": e["src_qualname"],
                        "kind": e["src_kind"],
                        "path": e["src_path"],
                    }

        if not callers:
            break

        rows = list(callers.values())
        rows.sort(key=lambda r: (is_test_path(r["path"]), r["path"], r["qualname"]))

        for r in rows:
            seen.add(r["id"])

        levels.append((d, rows))
        current = rows

    return target_row, levels



def get_callees(conn, symbol, limit=50):
    """Find outgoing calls and possible indexed definitions."""

    target = find_symbol(conn, symbol)

    if target is None:
        return None, []

    edges = conn.execute(
        """
        SELECT dst_name, line
        FROM edges
        WHERE src_id = ?
        ORDER BY line, dst_name
        """,
        (target["id"],)
    ).fetchall()

    candidates = conn.execute(
        """
        SELECT s.id, s.name, s.qualname, s.kind,
               s.start_line, s.end_line, f.path
        FROM symbols s
        JOIN files f ON f.id = s.file_id
        """
    ).fetchall()

    results = []

    for edge in edges[:limit]:
        dst = edge["dst_name"]
        matches = []

        for candidate in candidates:
            if match_call(
                dst,
                dict(candidate),
                target["qualname"],
                target["path"]
            ):
                matches.append(dict(candidate))

        for candidate in matches:
            candidate["resolution_score"] = rank_callee_candidate(
                dst, candidate, target
            )

        matches.sort(
            key=lambda c: (
                -c["resolution_score"],
                c["path"],
                c["start_line"]
            )
        )

        if len(matches) == 1:
            status = "Probable match"
        elif len(matches) > 1:
            status = "Ambiguous"
        else:
            status = "Unresolved"

        results.append({
            "caller": target["qualname"],
            "call": dst,
            "call_file": target["path"],
            "call_line": edge["line"],
            "status": status,
            "candidates": matches
        })

    return target, results



def rank_callee_candidate(dst, candidate, caller):
    """Rank possible definitions using static source context."""

    score = 0

    caller_class = caller["qualname"].rsplit(".", 1)[0]
    candidate_class = candidate["qualname"].rsplit(".", 1)[0]

    if (
        dst.startswith(("self.", "cls."))
        and "." in caller["qualname"]
        and "." in candidate["qualname"]
        and caller_class == candidate_class
        and candidate["path"] == caller["path"]
    ):
        score += 100

    if dst == candidate["qualname"]:
        score += 80

    if candidate["path"] == caller["path"]:
        score += 30

    if package_of(candidate["path"]) == package_of(caller["path"]):
        score += 10

    if is_test_path(candidate["path"]) and not is_test_path(caller["path"]):
        score -= 20

    return score
