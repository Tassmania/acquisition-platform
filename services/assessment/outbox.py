"""Outbox claim: SKIP LOCKED (Postgres) or locked pop (memory). Claim does not advance lifecycle."""

from __future__ import annotations

import json
from typing import Any, Protocol

from packages.events import DomainEvent
from services.assessment.memory import InMemoryAssessmentRepository
from services.assessment.postgres import PostgresAssessmentRepository
from services.assessment.workflow import run_in_txn

CLAIM_SKIP_LOCKED_SQL = (
    "SELECT event_id, event_type, schema_version, occurred_at, tenant_id, campaign_id, "
    "entity_id, correlation_id, causation_id, producer, idempotency_key, payload "
    "FROM domain_events "
    "WHERE published_at IS NULL "
    "ORDER BY occurred_at ASC "
    "FOR UPDATE SKIP LOCKED "
    "LIMIT 1"
)
ACK_CLAIMED_PUBLISHED_SQL = (
    "UPDATE domain_events SET claimed_at = NOW(), published_at = NOW() "
    "WHERE event_id = %s"
)


CLAIM_SKIP_LOCKED_TYPES_SQL = (
    "SELECT event_id, event_type, schema_version, occurred_at, tenant_id, campaign_id, "
    "entity_id, correlation_id, causation_id, producer, idempotency_key, payload "
    "FROM domain_events "
    "WHERE published_at IS NULL AND event_type = ANY(%s) "
    "ORDER BY occurred_at ASC "
    "FOR UPDATE SKIP LOCKED "
    "LIMIT 1"
)


class OutboxClaimer(Protocol):
    def claim_and_ack(self, event_types: frozenset[str] | None = None) -> DomainEvent | None:
        """Claim one unpublished row and mark claimed/published in the same transaction."""


class InMemoryOutboxClaimer:
    def __init__(self, repository: InMemoryAssessmentRepository) -> None:
        self.repository = repository

    def claim_and_ack(self, event_types: frozenset[str] | None = None) -> DomainEvent | None:
        with self.repository._outbox_lock:
            for record in self.repository.outbox:
                if record.published:
                    continue
                if event_types is not None and record.event.event_type not in event_types:
                    continue
                record.claimed = True
                record.published = True
                return record.event
        return None


class PostgresOutboxClaimer:
    def __init__(self, repository: PostgresAssessmentRepository) -> None:
        self.repository = repository

    def claim_and_ack(self, event_types: frozenset[str] | None = None) -> DomainEvent | None:
        self.repository.ensure_schema()
        conn = self.repository._connect()
        try:
            return run_in_txn(conn, lambda: self._claim_locked(conn, event_types))
        finally:
            self.repository._release(conn)

    def _claim_locked(self, conn: Any, event_types: frozenset[str] | None = None) -> DomainEvent | None:
        if event_types is not None:
            row = conn.execute(CLAIM_SKIP_LOCKED_TYPES_SQL, (list(event_types),)).fetchone()
        else:
            row = conn.execute(CLAIM_SKIP_LOCKED_SQL).fetchone()
        if row is None:
            return None
        conn.execute(ACK_CLAIMED_PUBLISHED_SQL, (row[0],))
        return _event_from_row(row)


def _event_from_row(row: Any) -> DomainEvent:
    payload = row[11]
    if isinstance(payload, str):
        payload = json.loads(payload)
    return DomainEvent(
        event_id=row[0],
        event_type=row[1],
        schema_version=row[2],
        occurred_at=_as_text(row[3]),
        tenant_id=row[4],
        campaign_id=row[5],
        entity_id=row[6],
        correlation_id=row[7],
        causation_id=row[8],
        producer=row[9],
        idempotency_key=row[10],
        payload=payload or {},
    )


def _as_text(value: Any) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def build_outbox_claimer(repository: Any) -> OutboxClaimer:
    if isinstance(repository, PostgresAssessmentRepository):
        return PostgresOutboxClaimer(repository)
    if isinstance(repository, InMemoryAssessmentRepository):
        return InMemoryOutboxClaimer(repository)
    raise TypeError(f"cannot build outbox claimer for {type(repository)!r}")
