# ADR-009-separate-event-and-workflow

## Title

Separate event transport from durable workflow

## Status

Accepted

## Decision

Pub/Sub will not be treated as a workflow engine. Long-running waits,
follow-ups, and state transitions use a WorkflowEngine abstraction. V0.1
may use a persisted state machine, with future compatibility for a
durable engine such as Temporal.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
