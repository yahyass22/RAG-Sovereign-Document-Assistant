from __future__ import annotations

import os
import re
from urllib.parse import urlparse

from dotenv import load_dotenv


LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def env_flag(name: str, default: bool = False) -> bool:
    """Read a boolean environment flag with safe defaults."""
    load_dotenv()
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "y", "on"}


def is_local_endpoint(base_url: str | None) -> bool:
    """Return True when an OpenAI-compatible endpoint is hosted locally."""
    if not base_url:
        return False

    parsed = urlparse(base_url)
    hostname = parsed.hostname or ""
    return hostname.lower() in LOCAL_HOSTS


def evaluate_llm_policy(base_url: str | None) -> tuple[bool, str]:
    """
    Decide whether the configured LLM route is allowed.

    This lets the prototype run against an API while making the production
    boundary explicit and easy to enforce later.
    """
    load_dotenv()
    mode = os.getenv("LLM_MODE", "api").strip().lower()
    allow_external = env_flag("ALLOW_EXTERNAL_LLM", default=True)

    if is_local_endpoint(base_url):
        return False, "Local OpenAI-compatible endpoint allowed."

    if mode == "strict_local":
        return True, "STRICT_LOCAL mode blocks non-local LLM endpoints."

    if not allow_external:
        return True, "ALLOW_EXTERNAL_LLM=false blocks non-local LLM endpoints."

    return False, "External OpenAI-compatible endpoint allowed for prototype mode."


def redact_sensitive_text(text: str) -> tuple[str, dict[str, int]]:
    """Apply lightweight redaction before optional API-based generation."""
    patterns = [
        (
            "email",
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            "[REDACTED_EMAIL]",
        ),
        (
            "moroccan_phone",
            r"(?<!\d)(?:\+212|0)(?:[\s.-]?\d){9}(?!\d)",
            "[REDACTED_PHONE]",
        ),
        (
            "iban",
            r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b",
            "[REDACTED_IBAN]",
        ),
        (
            "rib_24_digits",
            r"(?<!\d)\d{24}(?!\d)",
            "[REDACTED_RIB]",
        ),
        (
            "card_like_number",
            r"(?<!\d)(?:\d[ -]*?){13,19}(?!\d)",
            "[REDACTED_CARD]",
        ),
        (
            "cnie_like_id",
            r"\b[A-Z]{1,2}\d{5,8}\b",
            "[REDACTED_ID]",
        ),
    ]

    redacted = text
    counts: dict[str, int] = {}
    for label, pattern, replacement in patterns:
        redacted, count = re.subn(pattern, replacement, redacted)
        if count:
            counts[label] = count

    return redacted, counts


def prepare_context_for_llm(text: str, base_url: str | None) -> tuple[str, dict[str, object]]:
    """Prepare retrieved context and return an audit-friendly privacy report."""
    redaction_enabled = env_flag("ENABLE_REDACTION", default=True)
    blocked, policy_message = evaluate_llm_policy(base_url)

    safe_text = text
    redactions: dict[str, int] = {}
    if redaction_enabled:
        safe_text, redactions = redact_sensitive_text(text)

    report: dict[str, object] = {
        "blocked": blocked,
        "policy_message": policy_message,
        "redaction_enabled": redaction_enabled,
        "redactions": redactions,
        "external_endpoint": not is_local_endpoint(base_url),
    }
    return safe_text, report
