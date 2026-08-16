"""Normalized-exact domain match; 0.92 only for known (non-domain) identifiers."""

from __future__ import annotations

from difflib import SequenceMatcher
from urllib.parse import urlparse

from packages.domain import CompanyIdentifier
from services.assessment.errors import DomainValidationError

IDENTITY_MATCH_THRESHOLD = 0.92
DOMAIN_IDENTIFIER_TYPE = "domain"


def normalize_domain(raw: str) -> str:
    """Lowercase; strip scheme, www., path, port, and trailing dots."""

    if raw is None or not str(raw).strip():
        raise DomainValidationError("domain is empty")

    text = str(raw).strip()
    if any(ch.isspace() for ch in text):
        raise DomainValidationError("domain is unparseable")

    try:
        parsed = urlparse(text if "://" in text else f"https://{text}", allow_fragments=True)
        host = parsed.hostname
    except (ValueError, UnicodeError) as exc:
        raise DomainValidationError("domain is unparseable") from exc
    if not host:
        raise DomainValidationError("domain is unparseable")

    host = host.rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    host = host.rstrip(".")
    if not host:
        raise DomainValidationError("domain is unparseable")
    return host


def _identifier_type(identifier: CompanyIdentifier) -> str:
    return identifier.type.strip().lower()


def is_known_identifier(identifier: CompanyIdentifier) -> bool:
    return _identifier_type(identifier) != DOMAIN_IDENTIFIER_TYPE


def identifier_confidence(left: CompanyIdentifier, right: CompanyIdentifier) -> float:
    """Score two known identifiers. Domain types never participate."""

    if not is_known_identifier(left) or not is_known_identifier(right):
        return 0.0
    if _identifier_type(left) != _identifier_type(right):
        return 0.0
    a = left.value.strip().lower()
    b = right.value.strip().lower()
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def best_identifier_confidence(
    incoming: tuple[CompanyIdentifier, ...] | list[CompanyIdentifier],
    existing: tuple[CompanyIdentifier, ...] | list[CompanyIdentifier],
) -> float:
    best = 0.0
    for left in incoming:
        for right in existing:
            score = identifier_confidence(left, right)
            if score > best:
                best = score
    return best
