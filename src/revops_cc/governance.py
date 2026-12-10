"""Data privacy and PII governance guardrails for external AI/MCP payloads."""

import re
from typing import Any, Dict

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

SENSITIVE_KEYS = frozenset({"email", "contact_email", "phone", "contact_phone", "ssn", "mrn"})


def redact_text(value: str) -> str:
    """Mask emails, phone numbers, and SSNs in free-form text."""
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    masked = _SSN_RE.sub("[REDACTED_SSN]", masked)
    masked = _PHONE_RE.sub("[REDACTED_PHONE]", masked)
    return masked


def redact_payload(payload: Any) -> Any:
    """Recursively redact sensitive fields and PII patterns from dict/list structures."""
    if isinstance(payload, dict):
        sanitized: Dict[str, Any] = {}
        for key, val in payload.items():
            if key.lower() in SENSITIVE_KEYS:
                sanitized[key] = "[REDACTED]"
            else:
                sanitized[key] = redact_payload(val)
        return sanitized
    if isinstance(payload, list):
        return [redact_payload(item) for item in payload]
    if isinstance(payload, str):
        return redact_text(payload)
    return payload
