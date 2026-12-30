
import pytest

from codemap.citation_validator import validate_citations


SOURCE = "src/requests/sessions.py:557-653"

ALLOWED = [
    SOURCE,
    "src/requests/sessions.py:619",
    "src/requests/api.py:71"
]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("[src/requests/sessions.py:557-653]", True),
        ("[src/requests/sessions.py:619-625]", True),
        ("[src/requests/api.py:71]", True),
        ("[fake.py:10-20]", False),
        ("[src/requests/sessions.py:9999]", False),
        ("[src/requests/sessions.py:650-600]", False),
        ("No citations available.", False),
        (
            "[src/requests/sessions.py:619] "
            "[fake.py:100]",
            False
        ),
        ("[src/requests/sessions.py:619, 620, 624]", True),
        ("[src/requests/sessions.py:0]", False),
        ("[src/requests/sessions.py:650-700]", False)
    ]
)
def test_citation_validation(text, expected):

    result = validate_citations(
        text,
        ALLOWED,
        source_reference=SOURCE
    )

    assert result["passed"] == expected


@pytest.mark.parametrize(
    "malformed",
    [
        "abc",
        "619-",
        "619--620",
        "",
        "619.5",
        "-10",
        "619, abc",
        "619-abc"
    ]
)
def test_malformed_citations(malformed):

    text = (
        "[src/requests/sessions.py:619] "
        f"[src/requests/sessions.py:{malformed}]"
    )

    result = validate_citations(
        text,
        ALLOWED,
        source_reference=SOURCE
    )

    assert result["passed"] is False
    assert result["unsupported_citations"] > 0


def test_citation_metrics():

    text = (
        "[src/requests/sessions.py:619] "
        "[src/requests/sessions.py:620-625] "
        "[fake.py:10]"
    )

    result = validate_citations(
        text,
        ALLOWED,
        source_reference=SOURCE
    )

    assert result["total_citations"] == 3
    assert result["exact_matches"] == 1
    assert result["supported_ranges"] == 1
    assert result["unsupported_citations"] == 1
    assert result["citation_validity"] == 66.67
    assert result["passed"] is False


def test_duplicate_citations():

    text = (
        "[src/requests/sessions.py:619] "
        "[src/requests/sessions.py:619]"
    )

    result = validate_citations(
        text,
        ALLOWED,
        source_reference=SOURCE
    )

    assert result["total_citations"] == 1
    assert result["citation_validity"] == 100.0
    assert result["passed"] is True
