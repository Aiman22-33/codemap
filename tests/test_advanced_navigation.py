
import pytest

from codemap.db import connect
from codemap.indexer import index_repo
from codemap.navigation import get_callees
from codemap.explanation import explain_symbol
from codemap.prompt_builder import build_explanation_prompt


@pytest.fixture
def indexed_repo(tmp_path):

    repo = tmp_path / "sample_repo"
    repo.mkdir()

    (repo / "calculator.py").write_text(
        '''
def helper(value):
    """Double a number."""
    return value * 2


def calculate(value):
    """Calculate a doubled value."""
    return helper(value)


def external_call(value):
    return unknown_function(value)


def ambiguous_call(value):
    return process(value)


def main():
    return calculate(10)
''',
        encoding="utf-8"
    )

    (repo / "module_a.py").write_text(
        '''
def process(value):
    return value + 1
''',
        encoding="utf-8"
    )

    (repo / "module_b.py").write_text(
        '''
def process(value):
    return value - 1
''',
        encoding="utf-8"
    )

    db_path = str(tmp_path / "test.db")

    index_repo(
        str(repo),
        db_path,
        embed=False
    )

    conn = connect(db_path)

    try:
        yield conn
    finally:
        conn.close()


def test_outgoing_dependency(indexed_repo):

    target, callees = get_callees(
        indexed_repo,
        "calculate"
    )

    assert target is not None

    matches = [
        item for item in callees
        if item["call"] == "helper"
    ]

    assert len(matches) == 1

    assert matches[0]["status"] == "Probable match"

    assert matches[0]["candidates"][0]["name"] == "helper"


def test_unresolved_dependency(indexed_repo):

    target, callees = get_callees(
        indexed_repo,
        "external_call"
    )

    assert target is not None

    matches = [
        item for item in callees
        if item["call"] == "unknown_function"
    ]

    assert len(matches) == 1
    assert matches[0]["status"] == "Unresolved"
    assert not matches[0]["candidates"]


def test_ambiguous_dependency(indexed_repo):

    target, callees = get_callees(
        indexed_repo,
        "ambiguous_call"
    )

    assert target is not None

    matches = [
        item for item in callees
        if item["call"] == "process"
    ]

    assert len(matches) == 1
    assert matches[0]["status"] == "Ambiguous"

    assert len(matches[0]["candidates"]) >= 2


def test_local_explanation(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "calculate"
    )

    assert result is not None
    assert result["symbol"] == "calculate"
    assert result["kind"] == "function"

    assert "Calculate a doubled value" in result["purpose"]

    assert "calculator.py" in result["file"]

    assert "helper(value)" in result["source"]

    assert result["start_line"] > 0

    assert result["end_line"] >= result["start_line"]


def test_explanation_dependencies(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "calculate"
    )

    assert any(
        item["call"] == "helper"
        for item in result["callees"]
    )


def test_explanation_callers(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "calculate"
    )

    assert any(
        item["symbol"] == "main"
        for item in result["callers"]
    )


def test_explanation_limitations(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "calculate"
    )

    assert len(result["limitations"]) > 0

    assert any(
        "static" in item.lower()
        for item in result["limitations"]
    )


def test_missing_symbol(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "nonexistent_symbol"
    )

    assert result is None


def test_prompt_contains_source_evidence(indexed_repo):

    result = explain_symbol(
        indexed_repo,
        "calculate"
    )

    prompt, allowed = build_explanation_prompt(result)

    reference = (
        f"{result['file']}:"
        f"{result['start_line']}-"
        f"{result['end_line']}"
    )

    assert "calculate" in prompt
    assert "helper(value)" in prompt
    assert reference in allowed
    assert reference in prompt


def test_prompt_rejects_missing_evidence():

    with pytest.raises(ValueError):

        build_explanation_prompt(None)
