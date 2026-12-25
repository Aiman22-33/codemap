import textwrap

from codemap.db import connect
from codemap.indexer import index_repo
from codemap.search import lexical_search, fts_query
from codemap.navigation import get_usages, get_impact


SAMPLE = textwrap.dedent('''
    class Greeter:
        """Says hello."""

        def greet(self, name):
            """Greet someone by name."""
            return self.build(name)

        def build(self, name):
            return "Hello " + name


    def main():
        g = Greeter()
        print(g.greet("world"))
''')


def _make_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "sample.py").write_text(SAMPLE)
    return repo


def test_index_extracts_symbols(tmp_path):
    repo = _make_repo(tmp_path)
    db = tmp_path / "test.db"
    stats = index_repo(repo, str(db))

    assert stats["files"] == 1
    assert stats["symbols"] == 4

    conn = connect(str(db))
    names = {r["qualname"] for r in conn.execute("SELECT qualname FROM symbols")}
    conn.close()

    assert "Greeter" in names
    assert "Greeter.greet" in names
    assert "Greeter.build" in names
    assert "main" in names


def test_index_extracts_call_edges(tmp_path):
    repo = _make_repo(tmp_path)
    db = tmp_path / "test.db"
    index_repo(repo, str(db))

    conn = connect(str(db))
    calls = {r["dst_name"] for r in conn.execute("SELECT dst_name FROM edges")}
    conn.close()

    assert "self.build" in calls
    assert "g.greet" in calls
    assert "print" in calls


def test_fts_query_drops_stopwords():
    q = fts_query("send the request with timeout")
    assert "the" not in q
    assert "with" not in q
    assert "request" in q
    assert "timeout" in q


def test_lexical_search_ranks_function(tmp_path):
    repo = _make_repo(tmp_path)
    db = tmp_path / "test.db"
    index_repo(repo, str(db), embed=False)

    conn = connect(str(db))
    results = lexical_search(conn, "greet someone", limit=5)
    conn.close()

    assert results, "expected at least one result"
    assert results[0]["qualname"] == "Greeter.greet"


def test_usages_finds_caller(tmp_path):
    repo = _make_repo(tmp_path)
    db = tmp_path / "test.db"
    index_repo(repo, str(db), embed=False)

    conn = connect(str(db))
    rows = get_usages(conn, "Greeter.greet", include_tests=False)
    conn.close()

    callers = {r["src_qualname"] for r in rows}
    assert "main" in callers


def test_impact_direct_callers(tmp_path):
    repo = _make_repo(tmp_path)
    db = tmp_path / "test.db"
    index_repo(repo, str(db), embed=False)

    conn = connect(str(db))
    target, levels = get_impact(conn, "Greeter.greet", depth=1, include_tests=False)
    conn.close()

    assert target is not None
    assert levels, "expected direct callers"
    depth1 = {r["qualname"] for r in levels[0][1]}
    assert "main" in depth1
