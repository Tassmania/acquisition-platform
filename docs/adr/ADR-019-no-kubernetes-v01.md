# ADR-019-no-kubernetes-v01

## Title

Do not use Kubernetes in V0.1

## Status

Accepted

## Decision

Cloud Run and local Docker provide sufficient deployment capability for
the initial workload. Kubernetes will only be considered after a
measured requirement justifies its operational complexity.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
