"""Location-specific navigation and local result judgments."""
from pathlib import PurePosixPath
from .navigation import get_callees, get_usages, find_symbol


def folders(conn):
    return sorted({parent.as_posix()
                   for (path,) in conn.execute("SELECT path FROM files")
                   for parent in PurePosixPath(path).parents if parent.parts})


def imports(conn, file_id):
    return [dict(row) for row in conn.execute(
        "SELECT line, module, binding FROM module_imports WHERE file_id=? ORDER BY line",
        (file_id,))]


def location(row):
    return f"{row['qualname']} · {row['path']}:{row['start_line']}"


def neighbors(conn, sid):
    """Offer explicit branches. Never silently choose an ambiguous definition."""
    options = {}
    for usage in get_usages(conn, sid, limit=30):
        label = f"Possible caller · {usage['src_qualname']} · {usage['path']}:{usage['line']}"
        options[label] = usage["src_id"]
    _, calls = get_callees(conn, sid, limit=30)
    unresolved = []
    for call in calls:
        label = f"{call['call']} at line {call['call_line']}"
        if not call["candidates"]:
            unresolved.append(label)
        for candidate in call["candidates"][:10]:
            key = f"{call['status']} · {label} → {location(candidate)}"
            options[key] = candidate["id"]
    return options, unresolved


def rating_key(repo, revision, query, mode, row):
    return (repo, revision, query.strip(), mode, row["path"], row["qualname"], row["start_line"])


def rate(conn, key, value):
    if not key[1] or type(value) is not int or not 1 <= value <= 5:
        raise ValueError("A revision and integer rating from 1 to 5 are required.")
    with conn:
        conn.execute("INSERT OR REPLACE INTO match_ratings VALUES (?,?,?,?,?,?,?,?)",
                     (*key, value))


def ratings(conn, repo, revision, query, mode):
    return [dict(r) for r in conn.execute(
        "SELECT * FROM match_ratings WHERE repository=? AND revision=? AND query=? AND mode=? "
        "ORDER BY path, qualname, start_line", (repo, revision, query.strip(), mode))]


def architecture_answer(conn, start, depth=2):
    """Bounded, source-cited static answer for the selected search result."""
    if depth not in (1, 2):
        raise ValueError("Select one or two steps")
    root = find_symbol(conn, start)
    if root is None:
        return ["No indexed definition found."]
    lines = [f"Starting point: {location(root)}"]
    queue = [(start, 0)]
    visited = set()
    for sid, level in queue:
        if sid in visited or level >= depth:
            continue
        visited.add(sid)
        row, calls = get_callees(conn, sid, limit=6)
        if not calls:
            lines.append(f"{location(row)} has no recorded calls.")
        for call in calls[:5]:
            dest = call["candidates"]
            site = f"{row['path']}:{call['call_line']}"
            head = f"Step {level+1} · {row['qualname']} calls {call['call']} [{site}]"
            if len(dest) == 1:
                lines.append(f"{head} — probable target {location(dest[0])}")
                queue.append((dest[0]["id"], level+1))
            elif dest:
                lines.append(f"{head} — ambiguous ({len(dest)} candidates). Trace manually.")
            else:
                lines.append(f"{head} — no indexed target confirmed.")
        if len(calls) > 5:
            lines.append("Only the first five calls are shown for this definition.")
    return lines
