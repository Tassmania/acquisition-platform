"""Assessment aggregate. Story 2.1 inserts CREATED only — no lifecycle UPDATE."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class LifecycleState(StrEnum):
    CREATED = "CREATED"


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
