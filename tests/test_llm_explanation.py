
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock

import codemap.llm_explanation as llm


@pytest.fixture
def evidence():

    return {
        "symbol": "add",
        "kind": "function",
        "signature": "def add(a, b)",
        "purpose": "Add two numbers.",
        "file": "example.py",
        "start_line": 1,
        "end_line": 3,
        "source": (
            "def add(a, b):\n"
            '    """Add two numbers."""\n'
            "    return a + b"
        ),
        "callees": [],
        "callers": [],
        "limitations": [
            "Static source analysis."
        ]
    }


@pytest.fixture
def mock_api(monkeypatch):

    monkeypatch.setenv(
        "GEMINI_API_KEY",
        "synthetic-test-key"
    )

    client = MagicMock()

    response = SimpleNamespace(
        text="Adds two numbers [example.py:1-3].",
        usage_metadata=SimpleNamespace(
            prompt_token_count=100,
            candidates_token_count=25,
            total_token_count=125
        )
    )

    client.models.generate_content.return_value = response

    factory = MagicMock(return_value=client)

    monkeypatch.setattr(
        llm.genai,
        "Client",
        factory
    )

    sleep = MagicMock()

    monkeypatch.setattr(
        llm.time,
        "sleep",
        sleep
    )

    return factory, client, response, sleep


def test_permission_required(evidence, mock_api):

    factory, client, response, sleep = mock_api

    with pytest.raises(PermissionError):

        llm.generate_ai_explanation(
            evidence,
            allow_external=False
        )

    factory.assert_not_called()


def test_missing_evidence(mock_api):

    factory, client, response, sleep = mock_api

    with pytest.raises(ValueError):

        llm.generate_ai_explanation(
            None,
            allow_external=True
        )

    factory.assert_not_called()


def test_sensitive_data_blocked(evidence, mock_api):

    factory, client, response, sleep = mock_api

    evidence["source"] += (
        '\npassword = "synthetic_password123"'
    )

    with pytest.raises(PermissionError):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True
        )

    factory.assert_not_called()


def test_missing_api_key(
    evidence,
    mock_api,
    monkeypatch
):

    factory, client, response, sleep = mock_api

    monkeypatch.delenv(
        "GEMINI_API_KEY",
        raising=False
    )

    with pytest.raises(
        RuntimeError,
        match="GEMINI_API_KEY"
    ):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True
        )

    factory.assert_not_called()


def test_successful_generation(evidence, mock_api):

    factory, client, response, sleep = mock_api

    result = llm.generate_ai_explanation(
        evidence,
        allow_external=True
    )

    assert result["symbol"] == "add"
    assert result["model"] == llm.DEFAULT_MODEL

    assert result["explanation"] == response.text

    assert result["attempts"] == 1

    assert result["citation_validation"]["passed"]
    assert result["security_screening"]["passed"]

    assert result["input_tokens"] == 100
    assert result["output_tokens"] == 25
    assert result["total_tokens"] == 125

    client.models.generate_content.assert_called_once()
    client.close.assert_called_once()

    sleep.assert_not_called()


def test_invalid_citation(evidence, mock_api):

    factory, client, response, sleep = mock_api

    response.text = "Explanation [invented.py:99]."

    result = llm.generate_ai_explanation(
        evidence,
        allow_external=True
    )

    assert result["citation_validation"]["passed"] is False

    assert (
        result["citation_validation"]["unsupported_citations"]
        == 1
    )

    client.close.assert_called_once()


def test_empty_response(evidence, mock_api):

    factory, client, response, sleep = mock_api

    response.text = ""

    with pytest.raises(
        RuntimeError,
        match="empty explanation"
    ):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True
        )

    client.close.assert_called_once()


def make_server_error(code):

    return llm.ServerError(
        code,
        {
            "error": {
                "code": code,
                "message": "Simulated server error",
                "status": "UNAVAILABLE"
            }
        }
    )


def test_retry_then_success(evidence, mock_api):

    factory, client, response, sleep = mock_api

    client.models.generate_content.side_effect = [
        make_server_error(503),
        response
    ]

    result = llm.generate_ai_explanation(
        evidence,
        allow_external=True,
        max_attempts=4
    )

    assert result["attempts"] == 2

    assert (
        client.models.generate_content.call_count == 2
    )

    sleep.assert_called_once_with(5)

    client.close.assert_called_once()


def test_retry_exhausted(evidence, mock_api):

    factory, client, response, sleep = mock_api

    client.models.generate_content.side_effect = [
        make_server_error(503),
        make_server_error(503),
        make_server_error(503)
    ]

    with pytest.raises(llm.ServerError):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True,
            max_attempts=3
        )

    assert (
        client.models.generate_content.call_count == 3
    )

    assert sleep.call_count == 2

    assert [
        call.args[0]
        for call in sleep.call_args_list
    ] == [5, 10]

    client.close.assert_called_once()


def test_non_retryable_error(evidence, mock_api):

    factory, client, response, sleep = mock_api

    client.models.generate_content.side_effect = (
        make_server_error(501)
    )

    with pytest.raises(llm.ServerError):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True
        )

    client.models.generate_content.assert_called_once()

    sleep.assert_not_called()

    client.close.assert_called_once()


@pytest.mark.parametrize("attempts", [0, 5])
def test_invalid_retry_limit(
    evidence,
    mock_api,
    attempts
):

    factory, client, response, sleep = mock_api

    with pytest.raises(ValueError):

        llm.generate_ai_explanation(
            evidence,
            allow_external=True,
            max_attempts=attempts
        )

    factory.assert_not_called()
