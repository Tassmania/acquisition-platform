# ADR-010-provider-independent-ai-gateway

## Title

Use a provider-independent AI Gateway

## Status

Accepted

## Decision

Agents call an internal AI Gateway rather than model vendors directly.
The gateway owns routing, structured output, retries, telemetry,
prompt/model policy, and cost tracking.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
