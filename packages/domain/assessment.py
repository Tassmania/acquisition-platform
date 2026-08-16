"""Assessment aggregate, lifecycle graph, and ExecutionTrace skeleton."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class LifecycleState(StrEnum):
    CREATED = "CREATED"
    RESEARCHING = "RESEARCHING"
    RESEARCHED = "RESEARCHED"
    CONTACT_RESEARCH = "CONTACT_RESEARCH"
    SCORING = "SCORING"
    SCORED = "SCORED"
    DRAFTING = "DRAFTING"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    IRRELEVANT = "IRRELEVANT"


IN_PROGRESS_STATES = frozenset(
    {
        LifecycleState.RESEARCHING,
        LifecycleState.RESEARCHED,
        LifecycleState.CONTACT_RESEARCH,
        LifecycleState.SCORING,
        LifecycleState.SCORED,
        LifecycleState.DRAFTING,
    }
)
EXCEPTION_STATES = frozenset(
    {
        LifecycleState.PARTIAL,
        LifecycleState.FAILED,
        LifecycleState.CANCELLED,
    }
)
RESERVED_REVIEW_STATES = frozenset(
    {
        LifecycleState.APPROVED,
        LifecycleState.REJECTED,
        LifecycleState.IRRELEVANT,
    }
)
HAPPY_PATH_SUCCESSORS: dict[LifecycleState, LifecycleState] = {
    LifecycleState.CREATED: LifecycleState.RESEARCHING,
    LifecycleState.RESEARCHING: LifecycleState.RESEARCHED,
    LifecycleState.RESEARCHED: LifecycleState.CONTACT_RESEARCH,
    LifecycleState.CONTACT_RESEARCH: LifecycleState.SCORING,
    LifecycleState.SCORING: LifecycleState.SCORED,
    LifecycleState.SCORED: LifecycleState.DRAFTING,
    LifecycleState.DRAFTING: LifecycleState.READY_FOR_REVIEW,
}


def as_lifecycle_state(value: str | LifecycleState) -> LifecycleState:
    return value if isinstance(value, LifecycleState) else LifecycleState(value)


class AssessmentStateMachine:
    """Pure AD-3 graph. Does not persist."""

    @staticmethod
    def next_happy_path(current: str | LifecycleState) -> LifecycleState | None:
        return HAPPY_PATH_SUCCESSORS.get(as_lifecycle_state(current))

    @staticmethod
    def is_allowed(from_state: str | LifecycleState, to_state: str | LifecycleState) -> bool:
        current = as_lifecycle_state(from_state)
        target = as_lifecycle_state(to_state)
        if target in RESERVED_REVIEW_STATES:
            return False
        if HAPPY_PATH_SUCCESSORS.get(current) == target:
            return True
        return current in IN_PROGRESS_STATES and target in EXCEPTION_STATES


@dataclass(frozen=True)
class ExecutionTrace:
    id: str
    assessment_id: str
    agent: str
    agent_version: str
    status: str
    correlation_id: str


@dataclass(frozen=True)
class Assessment:
    id: str
    tenant_id: str
    company_id: str
    campaign_id: str
    campaign_version: int | str
    lifecycle_state: str
    crm_sync_status: str | None = None
    opportunity_score: int | float | None = None
    assessment_confidence: int | float | None = None
    confidence_formula_version: str | None = None
    qualification: str | None = None
    scoring_profile_id: str | None = None
    scoring_profile_version: int | str | None = None
