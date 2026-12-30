
import os
import time
import json

from google import genai
from google.genai import types
from google.genai.errors import ServerError

from .prompt_builder import build_explanation_prompt
from .security import ensure_safe_for_external_api
from .citation_validator import validate_citations


DEFAULT_MODEL = "gemini-3.5-flash-lite"


def generate_ai_explanation(
    evidence,
    model=DEFAULT_MODEL,
    allow_external=False,
    max_attempts=4
):
    """Generate a screened, source-grounded AI explanation."""

    # 1. Permission check
    if not allow_external:
        raise PermissionError(
            "Permission is required before sending "
            "repository evidence to Gemini."
        )

    if not evidence:
        raise ValueError("No source evidence available.")

    if not 1 <= max_attempts <= 4:
        raise ValueError("max_attempts must be between 1 and 4.")

    # 2. Screen original evidence before JSON serialization
    def screen_values(value):
        if isinstance(value, str):
            ensure_safe_for_external_api(value)
        elif isinstance(value, dict):
            for key, item in value.items():
                screen_values(key)
                screen_values(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                screen_values(item)

    screen_values(evidence)

    # 3. Build and screen the final prompt
    prompt, allowed_citations = build_explanation_prompt(
        evidence
    )

    security_result = ensure_safe_for_external_api(
        prompt
    )

    # 4. Check API configuration
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured."
        )

    client = genai.Client(api_key=api_key)

    start_time = time.perf_counter()

    try:

        # 5. Generate with bounded retries
        for attempt in range(1, max_attempts + 1):

            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        max_output_tokens=2048
                    )
                )

                break

            except ServerError as error:

                retryable = error.code in (
                    500, 502, 503, 504
                )

                if not retryable or attempt == max_attempts:
                    raise

                wait_time = 5 * (2 ** (attempt - 1))

                time.sleep(wait_time)

        elapsed = time.perf_counter() - start_time

        generated_text = response.text

        if not generated_text:
            raise RuntimeError(
                "Gemini returned an empty explanation."
            )

        # 6. Validate citations
        source_reference = (
            f"{evidence['file']}:"
            f"{evidence['start_line']}-"
            f"{evidence['end_line']}"
        )

        validation = validate_citations(
            generated_text,
            allowed_citations,
            source_reference=source_reference
        )

        usage = response.usage_metadata

        # 7. Return explanation and diagnostics
        return {
            "symbol": evidence["symbol"],
            "model": model,
            "explanation": generated_text,
            "allowed_citations": allowed_citations,
            "citation_validation": validation,
            "security_screening": security_result,
            "attempts": attempt,
            "latency_seconds": round(elapsed, 3),
            "prompt_characters": len(prompt),
            "input_tokens": (
                usage.prompt_token_count
                if usage else None
            ),
            "output_tokens": (
                usage.candidates_token_count
                if usage else None
            ),
            "total_tokens": (
                usage.total_token_count
                if usage else None
            )
        }

    finally:
        client.close()
