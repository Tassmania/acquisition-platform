# ADR-003-local-first-development

## Title

Use local-first development

## Status

Accepted

## Decision

Development and most integration testing will run on the developer
workstation using Docker Compose. Production-facing webhooks, scheduled
production jobs, and live workloads move to GCP. The laptop is not the
long-term production runtime.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
