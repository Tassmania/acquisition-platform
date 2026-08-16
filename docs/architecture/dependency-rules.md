# Dependency rules

This repository follows the AD-7 execution-boundary rule.

## Allowed direction

- `apps` / `agents` → `packages/agent-sdk` → `packages/domain` and `packages/events`
- `services/*` → `packages/domain` and ports
- `connectors` / adapters → port implementations

Control plane (Control API + CLI sharing one ApplicationService) must not import provider SDKs. Provider SDKs live only in adapters and connectors.

## Forbidden

- Never `agents → connectors`
- Never `domain → provider SDKs`
