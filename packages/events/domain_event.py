"""DomainEvent matching docs/schemas/domain-event.schema.json."""

from __future__ import annotations

from dataclasses import dataclass

from packages.domain.assessment import LifecycleState, as_lifecycle_state

SCHEMA_VERSION = "1"
CRM_SYNC_REQUESTED = "crm.sync.requested"


def lifecycle_event_type(to_state: str | LifecycleState) -> str:
    state = as_lifecycle_state(to_state)
    event_type = f"assessment.{state.name.lower()}"
    if event_type == CRM_SYNC_REQUESTED:
        raise ValueError("crm.sync.requested is not emitted in this story")
    return event_type


@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: str
    schema_version: str
    occurred_at: str
    tenant_id: str
    entity_id: str
    correlation_id: str
    producer: str
    payload: dict
    campaign_id: str | None = None
    causation_id: str | None = None
    idempotency_key: str | None = None

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "schema_version": self.schema_version,
            "occurred_at": self.occurred_at,
            "tenant_id": self.tenant_id,
            "campaign_id": self.campaign_id,
            "entity_id": self.entity_id,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "producer": self.producer,
            "idempotency_key": self.idempotency_key,
            "payload": self.payload,
        }
