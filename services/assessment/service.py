"""Single ApplicationService for CLI and Control API (AD-8)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from uuid import uuid4

from acquisition.campaign import Campaign, load_campaign
from packages.domain import Assessment, Company, CompanyIdentifier, LifecycleState
from services.assessment.identity import (
    DOMAIN_IDENTIFIER_TYPE,
    IDENTITY_MATCH_THRESHOLD,
    is_known_identifier,
    normalize_domain,
)
from services.assessment.repository import AssessmentRepository
from services.assessment.workflow import WorkflowEngine
from services.policy.engine import DEFAULT_TENANT_ID


@dataclass(frozen=True)
class AssessmentResult:
    assessment_id: str
    lifecycle_state: str
    company_id: str
    assessment: Assessment
    company: Company


class AssessmentApplicationService:
    """Create or match a Company and insert an Assessment at CREATED. No pipeline."""

    def __init__(
        self,
        repository: AssessmentRepository,
        *,
        workflow_engine: WorkflowEngine | None = None,
        campaign_loader: Callable[[str], Campaign] = load_campaign,
        tenant_id: str = DEFAULT_TENANT_ID,
    ) -> None:
        self.repository = repository
        self.workflow_engine = (
            workflow_engine if workflow_engine is not None else infer_workflow_engine(repository)
        )
        self._load_campaign = campaign_loader
        self.tenant_id = DEFAULT_TENANT_ID
        _ = tenant_id

    def assess_company(
        self,
        domain: str,
        campaign: str,
        identifiers: Sequence[CompanyIdentifier] | None = None,
    ) -> AssessmentResult:
        normalized = normalize_domain(domain)
        loaded = self._load_campaign(campaign)
        incoming = tuple(identifiers or ())
        company = self._resolve_company(normalized, incoming)
        assessment = Assessment(
            id=str(uuid4()),
            tenant_id=self.tenant_id,
            company_id=company.id,
            campaign_id=loaded.id,
            campaign_version=loaded.version,
            lifecycle_state=LifecycleState.CREATED,
        )
        company, assessment = self.repository.save_company_and_assessment(company, assessment)
        return AssessmentResult(
            assessment_id=assessment.id,
            lifecycle_state=assessment.lifecycle_state,
            company_id=company.id,
            assessment=assessment,
            company=company,
        )

    def request_next_step(self, assessment_id: str) -> Assessment:
        """Ask WorkflowEngine for the unique happy-path successor."""
        return self.workflow_engine.request_next_step(assessment_id).assessment

    def request_exception(self, assessment_id: str, to_state: str) -> Assessment:
        """Explicit exception request (PARTIAL | FAILED | CANCELLED). Not 'next'."""
        return self.workflow_engine.request_exception(assessment_id, to_state).assessment

    def _resolve_company(
        self,
        normalized_domain: str,
        incoming: tuple[CompanyIdentifier, ...],
    ) -> Company:
        exact = self.repository.get_company_by_normalized_domain(self.tenant_id, normalized_domain)
        if exact is not None:
            return exact

        known = tuple(item for item in incoming if is_known_identifier(item))
        if known:
            matched = self.repository.find_company_by_identifiers(
                self.tenant_id,
                known,
                threshold=IDENTITY_MATCH_THRESHOLD,
            )
            if matched is not None:
                return matched

        return Company(
            id=str(uuid4()),
            tenant_id=self.tenant_id,
            primary_domain=normalized_domain,
            identifiers=(
                CompanyIdentifier(type=DOMAIN_IDENTIFIER_TYPE, value=normalized_domain),
                *known,
            ),
        )


def infer_workflow_engine(repository: AssessmentRepository) -> WorkflowEngine:
    from services.assessment.memory import InMemoryAssessmentRepository, InMemoryWorkflowEngine
    from services.assessment.postgres import PostgresAssessmentRepository
    from services.assessment.workflow_postgres import PostgresWorkflowEngine

    if isinstance(repository, InMemoryAssessmentRepository):
        return InMemoryWorkflowEngine(repository)
    if isinstance(repository, PostgresAssessmentRepository):
        return PostgresWorkflowEngine(repository)
    raise TypeError(f"cannot infer WorkflowEngine for {type(repository)!r}")
