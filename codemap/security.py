
import re


SECRET_PATTERNS = {
    "Google API key": (
        r"\bAIza[0-9A-Za-z_-]{35}\b"
    ),

    "GitHub access token": (
        r"\b(?:ghp_|gho_|ghu_|ghs_|ghr_|github_pat_)"
        r"[A-Za-z0-9_]{20,}\b"
    ),

    "OpenAI-style API key": (
        r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"
    ),

    "AWS access key": (
        r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    ),

    "Private key": (
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    ),

    "Hardcoded credential": (
        r"""(?i)\b(?:password|passwd|secret|"""
        r"""api_key|access_token|client_secret)"""
        r"""\s*["']?\s*[:=]\s*["']"""
        r"""[^"'\r\n]{8,}["']"""
    ),

    "Database credentials": (
        r"(?i)\b(?:postgresql|postgres|mysql|"
        r"mongodb(?:\+srv)?|redis)://"
        r"[^:\s]+:[^@\s]+@"
    )
}


def scan_sensitive_data(text):
    """Detect common sensitive credential patterns."""

    findings = []

    for category, pattern in SECRET_PATTERNS.items():

        matches = list(
            re.finditer(pattern, text)
        )

        if matches:
            findings.append({
                "category": category,
                "count": len(matches)
            })

    return {
        "passed": len(findings) == 0,
        "findings": findings,
        "total_findings": sum(
            item["count"] for item in findings
        )
    }


def ensure_safe_for_external_api(text):
    """Block external transmission when patterns match."""

    result = scan_sensitive_data(text)

    if not result["passed"]:

        categories = ", ".join(
            item["category"]
            for item in result["findings"]
        )

        raise PermissionError(
            "External API request blocked. "
            "Potential sensitive data detected: "
            + categories
        )

    return result
