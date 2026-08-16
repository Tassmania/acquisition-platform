# ADR-017-deterministic-scoring

## Title

Keep scoring arithmetic deterministic

## Status

Accepted

## Decision

AI may infer normalized signals, but opportunity score arithmetic is
performed by a versioned deterministic scoring service. This improves
explainability, calibration, regression testing, and auditability.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
