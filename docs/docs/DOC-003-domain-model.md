# DOC-003 - Domain Model and Persistence Architecture

> **Incomplete vs the final product.** Assessment is the aggregate of record (AD-2): lifecycle, orthogonal `CRM_SYNC_*`, Opportunity Score, Assessment Confidence, Qualification, campaign version, freshness, reproducibility. Implement from the architecture spine, not this entity list alone. See `docs/SOURCE-OF-TRUTH.md`.

## 1. Persistence strategy

Use PostgreSQL as the authoritative transactional store for V0.1. Avoid
a graph database initially. Represent the company digital twin as
normalized entities plus versioned observations/signals/evidence.

## 2. Core entities

### Tenant

Future SaaS isolation boundary.

### User

Platform administrator/reviewer identity.

### Campaign

Market/acquisition configuration and version.

### Company

Canonical organization identity.

Suggested fields: - id - legal/display name - normalized name - primary
domain - country - industry classification - status - created_at /
updated_at

### CompanyIdentifier

External IDs, domain, registry IDs where legitimately available, and
source.

### SourceRecord

Raw normalized record returned by a connector.

### Evidence

Source-backed support for observations.

Fields: - id - company_id - source_type - source_uri/reference -
acquired_at - content_hash - extractor - extractor_version -
confidence - metadata

### Observation

Atomic statement derived from evidence.

Fields: - id - company_id - type - value_json - evidence_id -
confidence - observed_at - extractor/version - supersedes_id

### Signal

Normalized feature used by scoring or policy.

Fields: - id - company_id - campaign_id nullable - signal_type - value -
confidence - evidence/observation references - producer/version

### ScoreProfile

Versioned deterministic score configuration.

### CompanyScore

-   company_id
-   campaign_id
-   score_profile_version
-   score
-   classification
-   explanation
-   calculated_at

### Person

Named individual.

### PersonCompanyRole

Role/title, company, source, start/end when known, persona
classification.

### ContactPoint

Email/phone/other business contact point, source, verification status,
confidence, suppression state.

### CommunicationDraft

Structured draft and supporting evidence.

### Communication

Sent/received message metadata, provider IDs, thread ID, status.

### Approval

Action, reviewer, timestamp, edited payload hash, policy context.

### Opportunity

Sales opportunity and CRM mapping.

### AgentDefinition / AgentVersion

Versioned runtime definition.

### AgentExecution

Input/output hashes, trace, model usage, cost, status, correlation IDs.

### ToolExecution

Tool invocation telemetry.

### WorkflowExecution

Long-running process state and current step.

### DomainEvent

Event envelope and processing state.

## 3. Provenance rules

A material observation should reference one or more evidence records. A
signal should reference observations. A score should reference signals
and the score profile version. An outreach draft should identify the
observations/evidence used for personalization.

## 4. Data retention

Define retention by category: - raw source snapshots: configurable -
evidence/observations: retained for audit unless policy requires
deletion - agent traces: configurable and privacy-minimized -
communication records: aligned with business/legal requirements -
suppressed contacts: retain minimum data necessary to enforce
suppression

## 5. PII minimization

Store only business contact data necessary for the acquisition purpose.
Avoid collecting sensitive personal information unrelated to the
business purpose.

## 6. Indexing priorities

-   company primary_domain
-   normalized company name/country
-   campaign/status
-   signals by company/type
-   scores by campaign/score
-   person-company relationships
-   verified contact points
-   communication provider/thread IDs
-   workflow/event correlation IDs
