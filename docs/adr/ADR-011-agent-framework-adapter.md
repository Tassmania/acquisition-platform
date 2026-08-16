# ADR-011-agent-framework-adapter

## Title

Hide agent framework behind PlatformAgent

## Status

Accepted

## Decision

Any initial agent SDK/framework is an implementation detail. Business
agents implement the internal PlatformAgent contract so
frameworks/models can change without rewriting domain logic.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
