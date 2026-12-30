from contextlib import closing

import numpy as np
import pytest

from codemap.db import connect
from codemap.explorer import folders, imports, neighbors, rate, rating_key, ratings
from codemap.incremental_indexer import incremental_index_repo
from codemap.investigation_db import connect_investigations
from codemap.investigation_manager import InvestigationManager
from codemap.navigation import find_symbol
from codemap.search import search


@pytest.fixture
def sample(tmp_path):
    root, db = tmp_path / "source", tmp_path / "test.db"
    for folder in ("a_b", "axb", "a_b2"):
        path = root / folder / "sample.py"
        path.parent.mkdir(parents=True)
        path.write_text("from .core import pay as send\ndef checkout():\n    return send()\n")
    (root / "helper.py").write_text("def run():\n    return checkout()\n")
    incremental_index_repo(root, db, embed=False)
    return root, db


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid"])
def test_scoped_search(sample, mode, monkeypatch):
    monkeypatch.setattr("codemap.search.embed_texts", lambda text: [np.ones(2)])
    with closing(connect(sample[1])) as c:
        c.execute("UPDATE symbols SET embedding=?", (np.ones(2, dtype="f").tobytes(),))
        assert folders(c) == ["a_b", "a_b2", "axb"]
        hits = search(c, "checkout", mode, package_filter="a_b", path_filter="sample",
                      kind_filter="function")
        assert [h["path"] for h in hits] == ["a_b/sample.py"]
        assert not search(c, "checkout", mode, package_filter="a_b", kind_filter="class")


def test_import_replacement(sample):
    root, db = sample
    with closing(connect(db)) as c:
        item = find_symbol(c, "checkout")
        assert imports(c, item["file_id"]) == [dict(line=1, module=".core.pay", binding="send")]
    (root / item["path"]).write_text("import json as j\n")
    incremental_index_repo(root, db, embed=False)
    with closing(connect(db)) as c:
        assert not imports(c, item["file_id"])
        assert c.execute("SELECT COUNT(*) FROM module_imports").fetchone()[0] == 3
        assert c.execute("SELECT binding FROM module_imports WHERE module='json'").fetchone()[0] == "j"


def test_trace_does_not_collapse_same_names(sample):
    with closing(connect(sample[1])) as c:
        start = find_symbol(c, "run")
        links, _ = neighbors(c, start["id"])
        assert len(set(links.values())) == 3
        for sid in links.values():
            back, unknown = neighbors(c, sid)
            assert start["id"] in back.values()
            assert unknown == ["send at line 3"]


@pytest.mark.parametrize("limit", ["MAX_FILES", "MAX_FILE_BYTES", "MAX_SOURCE_BYTES"])
def test_limits_preserve_database(sample, monkeypatch, limit):
    root, db = sample
    before = db.read_bytes()
    monkeypatch.setenv("CODEMAP_" + limit, "1")
    with pytest.raises(ValueError):
        incremental_index_repo(root, db, embed=False)
    assert db.read_bytes() == before


def test_exclusions_remove_indexed_content(sample, monkeypatch):
    root, db = sample
    (root / "secrets.py").write_text("def broken(")
    monkeypatch.setenv("CODEMAP_EXCLUDE", "a_b/*,helper.py")
    incremental_index_repo(root, db, embed=False)
    with closing(connect(db)) as c:
        assert folders(c) == ["a_b2", "axb"]
        assert not find_symbol(c, "run")
        assert not search(c, "run", "lexical")


def test_ratings_isolated(sample, tmp_path):
    db = tmp_path / "history.db"
    with closing(connect(sample[1])) as c:
        hits = search(c, "checkout", "lexical", path_filter="sample")
    ctx = ("repo", "rev", "checkout", "lexical")
    with closing(connect_investigations(db)) as c:
        for i, hit in enumerate(hits):
            rate(c, rating_key(*ctx, hit), i+1)
        rate(c, rating_key(*ctx, hits[0]), 5)
        with pytest.raises(ValueError):
            rate(c, rating_key(*ctx, hits[0]), 6)
    with closing(connect_investigations(db)) as c:
        assert sorted(r["rating"] for r in ratings(c, *ctx)) == [2,3,5]
        for i in range(4):
            assert not ratings(c, *ctx[:i], "different", *ctx[i+1:])
        assert not c.execute("SELECT * FROM feedback").fetchall()


def test_saved_revision(tmp_path):
    manager = InvestigationManager(tmp_path / "history.db")
    for value in (None, "fingerprint"):
        uid = manager.save_investigation("r", "repo", "Title", snapshot_hash=value)
        assert manager.get_investigation(uid)["snapshot_hash"] == value


def test_architecture_two_steps(tmp_path):
    from codemap.explorer import architecture_answer
    src = tmp_path / "main.py"
    src.write_text("def run(): return pay()\ndef pay(): return store()\ndef store(): return 1\n")
    db = tmp_path / "trace.db"
    incremental_index_repo(tmp_path, db, embed=False)
    with closing(connect(db)) as c:
        answer = architecture_answer(c, find_symbol(c, "run")["id"])
        assert "Step 1" in answer[1] and "main.py:1" in answer[1]
        assert "Step 2" in answer[2] and "store · main.py:3" in answer[2]


def test_architecture_ambiguous(sample):
    from codemap.explorer import architecture_answer
    with closing(connect(sample[1])) as c:
        answer = architecture_answer(c, find_symbol(c, "run")["id"])
        assert "ambiguous" in answer[1] and len(answer) == 2
