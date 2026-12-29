
import pytest

from codemap.security import (
    scan_sensitive_data,
    ensure_safe_for_external_api
)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("def add(a, b): return a + b", True),

        ("AIza" + "A" * 35, False),

        ("ghp_" + "A" * 36, False),

        ("sk-" + "A" * 40, False),

        ("AKIA" + "A" * 16, False),

        ("-----BEGIN RSA PRIVATE KEY-----", False),

        ('password = "example123456"', False),

        (
            "postgresql://demo:fakepassword@localhost/db",
            False
        ),

        ('os.environ.get("GEMINI_API_KEY")', True),

        ("", True)
    ]
)
def test_sensitive_data_detection(text, expected):

    result = scan_sensitive_data(text)

    assert result["passed"] == expected

    if expected:
        assert result["total_findings"] == 0
    else:
        assert result["total_findings"] > 0


def test_multiple_sensitive_categories():

    text = (
        "AIza" + "A" * 35
        + "\n"
        + "ghp_" + "B" * 36
    )

    result = scan_sensitive_data(text)

    categories = {
        item["category"]
        for item in result["findings"]
    }

    assert result["passed"] is False
    assert result["total_findings"] == 2

    assert "Google API key" in categories
    assert "GitHub access token" in categories


def test_safe_external_transmission():

    text = "def multiply(a, b): return a * b"

    result = ensure_safe_for_external_api(text)

    assert result["passed"] is True
    assert result["total_findings"] == 0


def test_unsafe_external_transmission():

    text = 'password = "synthetic_password123"'

    with pytest.raises(PermissionError):

        ensure_safe_for_external_api(text)


def test_secret_values_not_exposed():

    secret = "AIza" + "A" * 35

    result = scan_sensitive_data(secret)

    assert result["passed"] is False

    assert secret not in str(result)

    with pytest.raises(PermissionError) as error:

        ensure_safe_for_external_api(secret)

    assert secret not in str(error.value)
