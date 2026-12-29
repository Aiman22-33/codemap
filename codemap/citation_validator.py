
import re



CITATION_PATTERN = re.compile(
    r"\[([^\[\]\n]*\.py\s*:[^\[\]\n]*)\]"
)


def parse_reference(reference):
    """Parse a Python file and line reference."""

    match = re.fullmatch(
        r"(.+\.py):(\d+)(?:-(\d+))?",
        reference.strip()
    )

    if not match:
        return None

    path = match.group(1)
    start = int(match.group(2))
    end = int(match.group(3) or start)

    if start < 1 or end < start:
        return None

    return path, start, end


def extract_citations(text):
    """Extract individual and grouped source citations."""

    citations = []

    for match in CITATION_PATTERN.finditer(text):

        path = None
        for part in match.group(1).split(","):
            token = part.strip()
            full = re.fullmatch(r"(.+?\.py)\s*:\s*(.*)", token)
            if full:
                path, token = full.groups()
            # Preserve malformed components so validation rejects the group.
            citations.append(f"{path}:{token}" if path else token)

    return list(dict.fromkeys(citations))


def validate_citations(
    text,
    allowed_citations,
    source_reference=None
):
    """Check citations against indexed evidence."""

    allowed = set(allowed_citations)

    source_range = (
        parse_reference(source_reference)
        if source_reference else None
    )

    citations = extract_citations(text)

    results = []

    for citation in citations:

        parsed = parse_reference(citation)

        if parsed is None:
            status = "Unsupported"

        elif citation in allowed:
            status = "Exact match"

        elif source_range:

            path, start, end = parsed

            source_path, source_start, source_end = (
                source_range
            )

            if (
                path == source_path
                and source_start <= start
                and end <= source_end
            ):
                status = "Supported range"

            else:
                status = "Unsupported"

        else:
            status = "Unsupported"

        results.append({
            "citation": citation,
            "status": status
        })

    exact = sum(
        r["status"] == "Exact match"
        for r in results
    )

    supported = sum(
        r["status"] == "Supported range"
        for r in results
    )

    unsupported = sum(
        r["status"] == "Unsupported"
        for r in results
    )

    total = len(results)

    return {
        "total_citations": total,
        "exact_matches": exact,
        "supported_ranges": supported,
        "unsupported_citations": unsupported,
        "exact_match_rate": (
            round(exact / total * 100, 2)
            if total else None
        ),
        "citation_validity": (
            round((exact + supported) / total * 100, 2)
            if total else None
        ),
        "passed": total > 0 and unsupported == 0,
        "details": results
    }
