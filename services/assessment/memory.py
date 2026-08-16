"""In-memory repository for CI and unit tests."""

from __future__ import annotations

from packages.domain import Assessment, Company, CompanyIdentifier
from services.assessment.identity import best_identifier_confidence


class InMemoryAssessmentRepository:
    def __init__(self) -> None:
        self.companies: dict[str, Company] = {}
        self.assessments: dict[str, Assessment] = {}

    def get_company_by_normalized_domain(self, tenant_id: str, domain: str) -> Company | None:
        for company in self.companies.values():
            if company.tenant_id == tenant_id and company.primary_domain == domain:
                return company
        return None

    def find_company_by_identifiers(
        self,
        tenant_id: str,
        identifiers: tuple[CompanyIdentifier, ...] | list[CompanyIdentifier],
        *,
        threshold: float,
    ) -> Company | None:
        best_company: Company | None = None
        best_score = 0.0
        for company in self.companies.values():
            if company.tenant_id != tenant_id:
                continue
            score = best_identifier_confidence(identifiers, company.identifiers)
            if score > best_score:
                best_score = score
                best_company = company
        if best_company is not None and best_score >= threshold:
            return best_company
        return None

    def save_company(self, company: Company) -> None:
        if company.id not in self.companies:
            self.companies[company.id] = company

    def save_assessment(self, assessment: Assessment) -> None:
        self.assessments[assessment.id] = assessment

    def save_company_and_assessment(
        self,
        company: Company,
        assessment: Assessment,
    ) -> tuple[Company, Assessment]:
        self.save_company(company)
        self.save_assessment(assessment)
        return company, assessment

    def get_assessment(self, assessment_id: str) -> Assessment | None:
        return self.assessments.get(assessment_id)

    def list_assessments_for_company(self, company_id: str) -> list[Assessment]:
        return [row for row in self.assessments.values() if row.company_id == company_id]
