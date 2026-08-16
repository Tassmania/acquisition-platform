"""Assessment / Company persistence port."""

from __future__ import annotations

from typing import Protocol

from packages.domain import Assessment, Company, CompanyIdentifier


class AssessmentRepository(Protocol):
    def get_company_by_normalized_domain(self, tenant_id: str, domain: str) -> Company | None:
        """Exact match on normalized primary domain."""

    def find_company_by_identifiers(
        self,
        tenant_id: str,
        identifiers: tuple[CompanyIdentifier, ...] | list[CompanyIdentifier],
        *,
        threshold: float,
    ) -> Company | None:
        """0.92 pass over known identifiers. Never domain fuzzy-merge."""

    def save_company(self, company: Company) -> None:
        """Insert a new Company. Existing rows are left unchanged."""

    def save_assessment(self, assessment: Assessment) -> None:
        """Insert an Assessment at CREATED. Callers must not UPDATE lifecycle_state."""

    def save_company_and_assessment(
        self,
        company: Company,
        assessment: Assessment,
    ) -> tuple[Company, Assessment]:
        """Persist Company + Assessment together. Return the stored pair."""

    def get_assessment(self, assessment_id: str) -> Assessment | None:
        """Return one Assessment or None."""

    def list_assessments_for_company(self, company_id: str) -> list[Assessment]:
        """Assessments attached to a Company Digital Twin."""
