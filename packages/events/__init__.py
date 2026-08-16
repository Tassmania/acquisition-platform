"""Domain event envelope (docs/schemas/domain-event.schema.json)."""

from packages.events.domain_event import DomainEvent, lifecycle_event_type

__all__ = [
    "DomainEvent",
    "lifecycle_event_type",
]
