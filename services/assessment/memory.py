"""In-memory repository, WorkflowEngine, and outbox store for CI."""

from __future__ import annotations

import threading
from dataclasses import dataclass, replace
from uuid import uuid4

from packages.domain import Assessment, Company, CompanyIdentifier, ExecutionTrace
from packages.events import DomainEvent
from services.assessment.identity import best_identifier_confidence
from services.assessment.errors import TransitionError
from services.assessment.workflow import (
    TRACE_ACCEPTED,
    TRACE_REJECTED,
    TransitionOutcome,
    allowed_or_reason,
    build_lifecycle_event,
    build_trace,
    exception_target_or_reason,
    next_happy_or_reason,
)


@dataclass
class OutboxRecord:
    event: DomainEvent
    claimed: bool = False
    published: bool = False


class InMemoryAssessmentRepository:
    def __init__(self) -> None:
        self.companies: dict[str, Company] = {}
        self.assessments: dict[str, Assessment] = {}
        self.outbox: list[OutboxRecord] = []
        self.traces: list[ExecutionTrace] = []
        self._outbox_lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()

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


class InMemoryWorkflowEngine:
    """Only in-memory mutator of lifecycle_state (compare-and-swap)."""

    def __init__(self, repository: InMemoryAssessmentRepository) -> None:
        self.repository = repository

    def request_next_step(self, assessment_id: str) -> TransitionOutcome:
        assessment = self._require(assessment_id)
        nxt, reason = next_happy_or_reason(assessment.lifecycle_state)
        if nxt is None:
            return self._reject(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, str(nxt))

    def request_transition(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        assessment = self._require(assessment_id)
        allowed, reason = allowed_or_reason(assessment.lifecycle_state, to_state)
        if not allowed:
            return self._reject(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, to_state)

    def request_exception(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        assessment = self._require(assessment_id)
        target, reason = exception_target_or_reason(to_state)
        if target is None:
            return self._reject(assessment, reason or "transition rejected")
        allowed, reason = allowed_or_reason(assessment.lifecycle_state, target)
        if not allowed:
            return self._reject(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, str(target))

    def _require(self, assessment_id: str) -> Assessment:
        assessment = self.repository.get_assessment(assessment_id)
        if assessment is None:
            self._reject_id(assessment_id, f"assessment {assessment_id} not found")
        return assessment

    def _reject_id(self, assessment_id: str, message: str) -> None:
        trace = build_trace(assessment_id, status=TRACE_REJECTED)
        self.repository.traces.append(trace)
        raise TransitionError(message, trace=trace)

    def _reject(self, assessment: Assessment, message: str) -> TransitionOutcome:
        trace = build_trace(assessment.id, status=TRACE_REJECTED)
        self.repository.traces.append(trace)
        raise TransitionError(message, assessment=assessment, trace=trace)

    def _apply(self, loaded: Assessment, from_state: str, to_state: str) -> TransitionOutcome:
        with self.repository._lifecycle_lock:
            current = self.repository.assessments.get(loaded.id)
            if current is None or current.lifecycle_state != from_state:
                trace = build_trace(loaded.id, status=TRACE_REJECTED)
                self.repository.traces.append(trace)
                raise TransitionError(
                    f"stale lifecycle compare-and-swap for {loaded.id}",
                    assessment=current or loaded,
                    trace=trace,
                )
            correlation_id = str(uuid4())
            event = build_lifecycle_event(
                current,
                from_state=from_state,
                to_state=to_state,
                correlation_id=correlation_id,
            )
            trace = build_trace(current.id, status=TRACE_ACCEPTED, correlation_id=correlation_id)
            updated = replace(current, lifecycle_state=to_state)
            self.repository.assessments[current.id] = updated
            self.repository.outbox.append(OutboxRecord(event=event))
            self.repository.traces.append(trace)
            return TransitionOutcome(assessment=updated, event=event, trace=trace)
