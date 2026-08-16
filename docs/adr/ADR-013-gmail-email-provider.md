# ADR-013-gmail-email-provider

## Title

Use Gmail API / Google Workspace initially

## Status

Accepted

## Decision

Initial outbound email will use a dedicated Auda Google Workspace
mailbox through Gmail API/OAuth. EmailProvider abstracts Gmail so
Microsoft 365, SES, SendGrid, or other providers can be added later.

## Consequences

This decision is part of the Version 0.1 architecture baseline and
should be revisited only when measured requirements or implementation
evidence justify a change.
