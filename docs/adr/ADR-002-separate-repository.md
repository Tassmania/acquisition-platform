# ADR-002-separate-repository

## Title

Use a separate Git monorepo

## Status

Accepted

## Decision

The acquisition platform will begin in a separate Git monorepo from the
Auda application. Auda is the first consumer/reference implementation.
This preserves an independent product boundary while allowing later
integration through APIs/events/packages.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
