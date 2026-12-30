import ast
import os
import tempfile
from pathlib import Path

from .db import connect

EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    "node_modules", "site-packages", "build", "dist", ".mypy_cache",
    ".pytest_cache", ".tox", ".eggs",
}


def iter_py_files(root: Path):
    from .limits import eligible_files
    yield from eligible_files(root, EXCLUDE_DIRS)


def store_imports(conn, file_id, tree):
    """Record static import statements, including conditional and local imports."""
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if isinstance(node, ast.Import):
                    module = alias.name
                    binding = alias.asname or module.split(".")[0]
                else:
                    prefix = "." * node.level + (node.module or "")
                    module = prefix + ("" if prefix.endswith(".") else ".") + alias.name
                    binding = alias.asname or alias.name
                rows.append((file_id, node.lineno, module, binding))
    conn.executemany("INSERT INTO module_imports VALUES (?,?,?,?)", rows)


def call_name(node):
    """Best-effort dotted name for a Call node's function expression."""
    parts = []
    cur = node.func
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    if parts:
        return parts[-1]
    return None


class CallCollector(ast.NodeVisitor):
    """Collect calls inside a function, ignoring nested function/class bodies."""

    def __init__(self, root):
        self.root = root
        self.calls = []

    def visit_Call(self, node):
        self.calls.append(node)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        if node is self.root:
            self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        if node is self.root:
            self.generic_visit(node)


class Extractor(ast.NodeVisitor):
    def __init__(self, lines):
        self.lines = lines
        self.stack = []
        self.records = []

    def _source(self, node):
        start = node.lineno - 1
        end = getattr(node, "end_lineno", node.lineno)
        return "\n".join(self.lines[start:end])

    def _signature(self, node):
        try:
            args = ast.unparse(node.args)
        except Exception:
            args = "..."
        ret = ""
        if getattr(node, "returns", None) is not None:
            try:
                ret = f" -> {ast.unparse(node.returns)}"
            except Exception:
                pass
        prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
        return f"{prefix} {node.name}({args}){ret}"

    def _add_function(self, node):
        qualname = ".".join(self.stack + [node.name])
        cc = CallCollector(node)
        cc.visit(node)
        calls = []
        for c in cc.calls:
            nm = call_name(c)
            if nm:
                calls.append((nm, getattr(c, "lineno", node.lineno)))
        self.records.append({
            "name": node.name,
            "qualname": qualname,
            "kind": "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function",
            "start_line": node.lineno,
            "end_line": getattr(node, "end_lineno", node.lineno),
            "signature": self._signature(node),
            "docstring": ast.get_docstring(node) or "",
            "source": self._source(node),
            "calls": calls,
        })

    def visit_FunctionDef(self, node):
        self._add_function(node)
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        qualname = ".".join(self.stack + [node.name])
        try:
            bases = ", ".join(ast.unparse(b) for b in node.bases)
        except Exception:
            bases = ""
        self.records.append({
            "name": node.name,
            "qualname": qualname,
            "kind": "class",
            "start_line": node.lineno,
            "end_line": getattr(node, "end_lineno", node.lineno),
            "signature": f"class {node.name}({bases})" if bases else f"class {node.name}",
            "docstring": ast.get_docstring(node) or "",
            "source": self._source(node),
            "calls": [],
        })
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()


def _build_index(root, db_path=".codemap.db", embed=True):
    root = Path(root).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Repository not found: {root}")

    conn = connect(db_path)
    n_files = n_symbols = n_edges = 0
    pending = []

    for p in iter_py_files(root):
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(text)
        except (SyntaxError, ValueError, OSError):
            continue

        lines = text.splitlines()
        ex = Extractor(lines)
        ex.visit(tree)

        rel = str(p.relative_to(root)).replace("\\", "/")
        cur = conn.execute("INSERT INTO files(path, loc) VALUES (?, ?)", (rel, len(lines)))
        fid = cur.lastrowid
        store_imports(conn, fid, tree)
        n_files += 1

        for rec in ex.records:
            cur = conn.execute(
                """INSERT INTO symbols(file_id, name, qualname, kind, start_line, end_line,
                                       signature, docstring, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (fid, rec["name"], rec["qualname"], rec["kind"], rec["start_line"],
                 rec["end_line"], rec["signature"], rec["docstring"], rec["source"]),
            )
            sid = cur.lastrowid
            n_symbols += 1

            conn.execute(
                "INSERT INTO symbols_fts(rowid, name, qualname, docstring, source) "
                "VALUES (?, ?, ?, ?, ?)",
                (sid, rec["name"], rec["qualname"], rec["docstring"], rec["source"]),
            )

            for dst, line in rec["calls"]:
                conn.execute(
                    "INSERT INTO edges(src_id, dst_name, line) VALUES (?, ?, ?)",
                    (sid, dst, line),
                )
                n_edges += 1

            if embed:
                embed_text = (
                    f"{rec['kind']} {rec['qualname']}\n"
                    f"{rec['docstring']}\n"
                    f"{rec['source'][:1200]}"
                )
                pending.append((sid, embed_text))

    conn.commit()

    if embed and pending:
        try:
            from .embeddings import embed_texts, to_blob
            print(f"Embedding {len(pending)} symbols (first run downloads the model)...")
            vecs = embed_texts([t for _, t in pending])
            conn.executemany(
                "UPDATE symbols SET embedding = ? WHERE id = ?",
                [(to_blob(v), sid) for (sid, _), v in zip(pending, vecs)],
            )
            conn.commit()
        except Exception as exc:
            conn.close()
            raise RuntimeError(f"Embedding failed: {exc}") from exc

    conn.close()
    return {"files": n_files, "symbols": n_symbols, "edges": n_edges}


def index_repo(root, db_path=".codemap.db", embed=True):
    """Build a new index before replacing the existing database."""

    root = Path(root).resolve()

    if not root.is_dir():
        raise FileNotFoundError(f"Repository not found: {root}")

    target = Path(db_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix=".codemap_build_",
        dir=target.parent
    ) as temp_dir:

        temp_db = Path(temp_dir) / "index.db"

        stats = _build_index(root, str(temp_db), embed=embed)

        if stats["files"] == 0:
            raise ValueError("No valid Python files found.")

        conn = connect(str(temp_db))

        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]

            if integrity != "ok":
                raise RuntimeError("Database integrity check failed.")

            if embed:
                missing = conn.execute(
                    "SELECT COUNT(*) FROM symbols WHERE embedding IS NULL"
                ).fetchone()[0]

                if missing:
                    raise RuntimeError("Some embeddings are missing.")

        finally:
            conn.close()

        for suffix in ("-wal", "-shm", "-journal"):
            if Path(str(target) + suffix).exists():
                raise RuntimeError("Target database has active SQLite sidecar files.")

        os.replace(temp_db, target)

    return stats
