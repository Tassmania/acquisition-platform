"""WorkflowEngine port. Only adapters persist lifecycle UPDATEs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from packages.domain import Assessment, AssessmentStateMachine, ExecutionTrace, LifecycleState
from packages.domain.assessment import EXCEPTION_STATES, as_lifecycle_state
from packages.events import DomainEvent, lifecycle_event_type
from packages.events.domain_event import SCHEMA_VERSION

WORKFLOW_AGENT = "workflow-engine"
WORKFLOW_AGENT_VERSION = "1"
WORKFLOW_PRODUCER = "workflow-engine"
TRACE_ACCEPTED = "accepted"
TRACE_REJECTED = "rejected"


@dataclass(frozen=True)
class TransitionOutcome:
    assessment: Assessment
    event: DomainEvent | None
    trace: ExecutionTrace


class WorkflowEngine(Protocol):
    def request_next_step(self, assessment_id: str) -> TransitionOutcome:
        """Advance to the unique happy-path successor."""

    def request_transition(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        """Request an explicit target, including exception states."""

    def request_exception(self, assessment_id: str, to_state: str) -> TransitionOutcome:
        """Explicit PARTIAL | FAILED | CANCELLED only."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_trace(
    assessment_id: str,
    *,
    status: str,
    correlation_id: str | None = None,
) -> ExecutionTrace:
    return ExecutionTrace(
        id=str(uuid4()),
        assessment_id=assessment_id,
        agent=WORKFLOW_AGENT,
        agent_version=WORKFLOW_AGENT_VERSION,
        status=status,
        correlation_id=correlation_id or str(uuid4()),
    )


def build_lifecycle_event(
    assessment: Assessment,
    *,
    from_state: str,
    to_state: str,
    correlation_id: str,
) -> DomainEvent:
    event_type = lifecycle_event_type(to_state)
    return DomainEvent(
        event_id=str(uuid4()),
        event_type=event_type,
        schema_version=SCHEMA_VERSION,
        occurred_at=now_iso(),
        tenant_id=assessment.tenant_id,
        entity_id=assessment.id,
        correlation_id=correlation_id,
        producer=WORKFLOW_PRODUCER,
        payload={
            "assessment_id": assessment.id,
            "from_state": from_state,
            "to_state": to_state,
        },
        campaign_id=assessment.campaign_id,
        causation_id=None,
        idempotency_key=f"{assessment.id}:{from_state}:{to_state}",
    )


def parse_lifecycle(value: str | LifecycleState | None) -> LifecycleState:
    if value is None or (isinstance(value, str) and not str(value).strip()):
        raise ValueError("invalid lifecycle state")
    return as_lifecycle_state(value)


def next_happy_or_reason(current: str | LifecycleState | None) -> tuple[LifecycleState | None, str | None]:
    try:
        nxt = AssessmentStateMachine.next_happy_path(parse_lifecycle(current))
    except (TypeError, ValueError):
        return None, f"invalid lifecycle state {current!r}"
    if nxt is None:
        return None, f"no happy-path successor from {current}"
    return nxt, None


def allowed_or_reason(
    from_state: str | LifecycleState | None,
    to_state: str | LifecycleState | None,
) -> tuple[bool, str | None]:
    try:
        parse_lifecycle(from_state)
        parse_lifecycle(to_state)
    except (TypeError, ValueError):
        return False, "invalid lifecycle state"
    if AssessmentStateMachine.is_allowed(from_state, to_state):
        return True, None
    return False, f"transition {from_state} -> {to_state} is not allowed"


def exception_target_or_reason(
    to_state: str | LifecycleState | None,
) -> tuple[LifecycleState | None, str | None]:
    try:
        target = parse_lifecycle(to_state)
    except (TypeError, ValueError):
        return None, f"invalid exception state {to_state!r}"
    if target not in EXCEPTION_STATES:
        return None, "request_exception only accepts PARTIAL | FAILED | CANCELLED"
    return target, None


def run_in_txn(conn: object, fn: object) -> object:
    """Commit fn() or rollback on failure when the connection has no transaction()."""
    if hasattr(conn, "transaction"):
        with conn.transaction():
            return fn()
    try:
        result = fn()
    except Exception:
        if hasattr(conn, "rollback"):
            conn.rollback()
        raise
    if hasattr(conn, "commit"):
        conn.commit()
    return result
