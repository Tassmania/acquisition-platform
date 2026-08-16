# ADR-006-gcp-production

## Title

Use GCP managed services for production

## Status

Accepted

## Decision

Because Auda already uses GCP, initial production deployment will use
Cloud Run, Pub/Sub, Secret Manager, and Cloud SQL/Storage as required.
Managed/serverless services reduce operations and can scale to low usage
economically.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
