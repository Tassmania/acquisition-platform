# ADR-015-autonomy-switch-kill-switch

## Title

Implement hierarchical autonomy and emergency stop

## Status

Accepted

## Decision

Autonomy is controlled globally, by tenant/campaign, and by action.
Manual, Assisted, and Autonomous modes are supported. A dedicated
emergency control blocks new automated external writes without stopping
internal research/analysis.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
