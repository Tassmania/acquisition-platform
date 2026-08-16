# ADR-007-postgresql-primary-store

## Title

Use PostgreSQL as primary transactional store

## Status

Accepted

## Decision

PostgreSQL will store canonical domain state. We will not introduce a
graph database in V0.1. The company digital twin is represented through
normalized entities, observations, signals, evidence, and relationships.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
