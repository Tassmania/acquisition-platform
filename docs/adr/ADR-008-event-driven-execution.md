# ADR-008-event-driven-execution

## Title

Use event-driven execution

## Status

Accepted

## Decision

Meaningful domain transitions emit versioned events. Production event
transport is Pub/Sub. Consumers assume at-least-once delivery and must
be idempotent.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
