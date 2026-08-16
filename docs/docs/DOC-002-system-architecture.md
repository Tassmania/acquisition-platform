# DOC-002 - System Architecture and Component Design

> **Superseded as implementation contract.** Use `ARCHITECTURE-SPINE.md` (AD-17 / ADR-023): this repo’s Compose is `control-api` + `worker` + platform Postgres on host **5434**. Twenty `v2.31.1` is **external** at `localhost:3000`. Do not start Twenty (or Auda_Systems3) from this repo. See `docs/SOURCE-OF-TRUTH.md`.

## 1. Architectural style

Modular, event-driven platform with a control plane, execution plane,
domain services, adapters, and durable workflow state. Local development
uses Docker Compose. Production uses managed GCP services selectively.

## 2. Logical architecture

``` text
Admin UI
  |
Control API
  |
  +-- Campaign/Policy Service
  +-- Agent Registry
  +-- Approval Service
  +-- Provider Configuration
  |
Event / Workflow Layer
  |
  +-- Discovery Workers
  +-- Research Agents
  +-- Signal Extraction
  +-- Scoring Service
  +-- Contact Research
  +-- Outreach Agent
  +-- Reply Classifier
  +-- Follow-up Workflow
  |
Domain Services
  +-- Company Intelligence
  +-- Evidence
  +-- Communications
  +-- CRM Adapter
  +-- Email Adapter
  +-- AI Gateway
  +-- Policy Engine
  |
PostgreSQL / Object Storage / Secrets / External Providers
```

## 3. Control plane

Responsibilities: - campaigns and ICP definitions - scoring profiles -
autonomy and communication policies - agent and prompt versions -
provider configuration - approvals - execution inspection - cost and
operational dashboards

The control plane never embeds provider-specific logic.

## 4. Execution plane

Workers/agents receive typed work, fetch required state, invoke tools
through platform interfaces, emit typed outputs/events, and terminate or
wait through durable workflow mechanisms.

Workers should be stateless. Persistent state belongs in PostgreSQL,
object storage, workflow state, or event history.

## 5. Service boundaries

### Discovery Service

Runs source connectors and creates discovery candidates.

### Identity Resolution Service

Maps candidates to canonical companies.

### Company Intelligence Service

Maintains observations, evidence, and derived signals.

### Scoring Service

Applies deterministic versioned score profiles.

### Contact Service

Stores personas, people, contact points, verification, and suppression
state.

### Communication Service

Owns drafts, approvals, send requests, provider delivery identifiers,
threads, replies, and suppression.

### Workflow Service

Owns long-running acquisition/follow-up state.

### Policy Service

Evaluates autonomy, external-action permission, limits, confidence
thresholds, and kill switch.

### CRM Integration Service

Maps platform domain entities to the selected CRM.

### AI Gateway

Routes model calls and centralizes model policy, structured output,
telemetry, retry, and cost.

## 6. Local topology

Docker Compose should initially run: - PostgreSQL - Twenty CRM - Control
API - Worker process - local event transport - optional local object
storage - admin UI when implemented

Local development may use a lightweight event adapter rather than GCP
Pub/Sub, provided the event interface is identical.

## 7. Production topology

Initial GCP deployment: - Cloud Run service: Control API/webhooks -
Cloud Run services/jobs: workers and batch discovery - Pub/Sub: domain
event transport - Cloud SQL PostgreSQL: when production persistence
moves off local - Cloud Storage: raw source snapshots/artifacts when
required - Secret Manager: credentials - Cloud Logging/Monitoring:
operational telemetry

## 8. No premature microservices

The codebase may be a monorepo and may deploy multiple logical modules
together initially. A bounded context becomes an independent deployable
only when scaling, reliability, security, commercial exposure, or
operational isolation justifies it.

## 9. Provider abstractions

Required interfaces: - AIProvider / AIGateway - CRMAdapter -
EmailProvider - DiscoveryConnector - ContactEnrichmentProvider -
EventBus - WorkflowEngine - SecretProvider - ObjectStore

## 10. Failure model

-   duplicate event: idempotency key prevents duplicate external action
-   agent crash: event/workflow retries
-   provider timeout: bounded retry with backoff
-   repeated failure: dead-letter/manual review
-   ambiguous AI result: lower confidence / human review
-   policy failure: action blocked and audited
-   email reply: pending follow-ups cancelled
-   kill switch: external autonomous writes blocked immediately

## 11. Trust boundaries

External web content and discovered data are untrusted inputs. They must
not directly control tool execution, provider credentials, policy
configuration, or system prompts.

## 12. Architecture quality attributes

Priority order: 1. auditability 2. correctness of external actions 3.
modularity/replaceability 4. cost control 5. development speed 6.
scalability 7. maximum autonomy
