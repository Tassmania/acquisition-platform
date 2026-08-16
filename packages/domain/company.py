"""Company Digital Twin and deterministic identifiers (FR-3 / FR-4)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompanyIdentifier:
    """External or registry identifier. Type `domain` is never used for 0.92 matching."""

    type: str
    value: str
    source: str | None = None


@dataclass(frozen=True)
class Company:
    id: str
    tenant_id: str
    primary_domain: str
    identifiers: tuple[CompanyIdentifier, ...] = ()
