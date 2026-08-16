"""Postgres WorkflowEngine adapter. Sole SQL mutator of assessments.lifecycle_state."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any
from uuid import uuid4

from packages.domain import Assessment
from packages.events import DomainEvent
from services.assessment.errors import TransitionError
from services.assessment.postgres import PostgresAssessmentRepository
from services.assessment.workflow import (
    TRACE_ACCEPTED,
    TRACE_REJECTED,
    TransitionOutcome,
    allowed_or_reason,
    build_lifecycle_event,
    build_trace,
    exception_target_or_reason,
    next_happy_or_reason,
    run_in_txn,
)

LIFECYCLE_CAS_SQL = (
    "UPDATE assessments SET lifecycle_state = %s "
    "WHERE id = %s AND lifecycle_state = %s"
)
INSERT_EVENT_SQL = (
    "INSERT INTO domain_events ("
    "event_id, event_type, schema_version, occurred_at, tenant_id, campaign_id, "
    "entity_id, correlation_id, causation_id, producer, idempotency_key, payload, "
    "claimed_at, published_at"
    ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, NULL)"
)
INSERT_TRACE_SQL = (
    "INSERT INTO execution_traces ("
    "id, assessment_id, agent, agent_version, status, correlation_id"
    ") VALUES (%s, %s, %s, %s, %s, %s)"
)


class PostgresWorkflowEngine:
    """Compare-and-swap lifecycle UPDATE + outbox + trace in one transaction."""

    def __init__(self, repository: PostgresAssessmentRepository) -> None:
        self.repository = repository

    def request_next_step(self, assessment_id: str) -> TransitionOutcome:
        self.repository.ensure_schema()
        assessment = self._require(assessment_id)
        nxt, reason = next_happy_or_reason(assessment.lifecycle_state)
        if nxt is None:
            return self._reject_graph(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, str(nxt))

    def request_transition(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        self.repository.ensure_schema()
        assessment = self._require(assessment_id)
        allowed, reason = allowed_or_reason(assessment.lifecycle_state, to_state)
        if not allowed:
            return self._reject_graph(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, to_state)

    def request_exception(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        self.repository.ensure_schema()
        assessment = self._require(assessment_id)
        target, reason = exception_target_or_reason(to_state)
        if target is None:
            return self._reject_graph(assessment, reason or "transition rejected")
        allowed, reason = allowed_or_reason(assessment.lifecycle_state, target)
        if not allowed:
            return self._reject_graph(assessment, reason or "transition rejected")
        return self._apply(assessment, assessment.lifecycle_state, str(target))

    def _require(self, assessment_id: str) -> Assessment:
        assessment = self.repository.get_assessment(assessment_id)
        if assessment is None:
            trace = build_trace(assessment_id, status=TRACE_REJECTED)
            self._persist_rejected_trace(trace)
            raise TransitionError(f"assessment {assessment_id} not found", trace=trace)
        return assessment

    def _reject_graph(self, assessment: Assessment, message: str) -> TransitionOutcome:
        trace = build_trace(assessment.id, status=TRACE_REJECTED)
        self._persist_rejected_trace(trace)
        raise TransitionError(message, assessment=assessment, trace=trace)

    def _apply(self, loaded: Assessment, from_state: str, to_state: str) -> TransitionOutcome:
        correlation_id = str(uuid4())
        event = build_lifecycle_event(
            loaded,
            from_state=from_state,
            to_state=to_state,
            correlation_id=correlation_id,
        )
        accepted = build_trace(loaded.id, status=TRACE_ACCEPTED, correlation_id=correlation_id)
        rejected = build_trace(loaded.id, status=TRACE_REJECTED, correlation_id=correlation_id)
        conn = self.repository._connect()
        try:
            outcome = run_in_txn(
                conn,
                lambda: self._cas_outbox_trace(conn, loaded, from_state, to_state, event, accepted, rejected),
            )
        finally:
            self.repository._release(conn)
        if outcome.event is None:
            raise TransitionError(
                f"stale lifecycle compare-and-swap for {loaded.id}",
                assessment=loaded,
                trace=outcome.trace,
            )
        return outcome

    def _cas_outbox_trace(
        self,
        conn: Any,
        loaded: Assessment,
        from_state: str,
        to_state: str,
        event: DomainEvent,
        accepted: Any,
        rejected: Any,
    ) -> TransitionOutcome:
        result = conn.execute(LIFECYCLE_CAS_SQL, (to_state, loaded.id, from_state))
        if _rowcount(result) < 1:
            conn.execute(
                INSERT_TRACE_SQL,
                (
                    rejected.id,
                    rejected.assessment_id,
                    rejected.agent,
                    rejected.agent_version,
                    rejected.status,
                    rejected.correlation_id,
                ),
            )
            return TransitionOutcome(assessment=loaded, event=None, trace=rejected)
        conn.execute(
            INSERT_EVENT_SQL,
            (
                event.event_id,
                event.event_type,
                event.schema_version,
                event.occurred_at,
                event.tenant_id,
                event.campaign_id,
                event.entity_id,
                event.correlation_id,
                event.causation_id,
                event.producer,
                event.idempotency_key,
                json.dumps(event.payload),
            ),
        )
        conn.execute(
            INSERT_TRACE_SQL,
            (
                accepted.id,
                accepted.assessment_id,
                accepted.agent,
                accepted.agent_version,
                accepted.status,
                accepted.correlation_id,
            ),
        )
        return TransitionOutcome(
            assessment=replace(loaded, lifecycle_state=to_state),
            event=event,
            trace=accepted,
        )

    def _persist_rejected_trace(self, trace: Any) -> None:
        conn = self.repository._connect()
        try:
            run_in_txn(
                conn,
                lambda: conn.execute(
                    INSERT_TRACE_SQL,
                    (
                        trace.id,
                        trace.assessment_id,
                        trace.agent,
                        trace.agent_version,
                        trace.status,
                        trace.correlation_id,
                    ),
                ),
            )
        finally:
            self.repository._release(conn)


def _rowcount(result: Any) -> int:
    if result is None:
        return 0
    count = getattr(result, "rowcount", None)
    if count is None:
        return 0
    try:
        numeric = int(count)
    except (TypeError, ValueError):
        return 0
    return numeric if numeric >= 1 else 0
