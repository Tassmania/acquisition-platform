# DOC-001 - Product Requirements and Feature Definition

> **Superseded as implementation contract.** Use the final PRD at `_bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/prd.md`. This file is a source baseline. Conflicts: V0.1 has **no email send**; **CONTACT_RESEARCH before SCORING**; discovery is V0.1B after V0.1A — see `docs/SOURCE-OF-TRUTH.md`.

## 1. Product objective

Create a reusable AI-native B2B acquisition platform that continuously
converts a configured market into qualified sales opportunities. Auda
Systems is the first customer of the platform, not the platform itself.

## 2. Business outcome

The primary output is qualified sales opportunities, not email volume,
agent count, or raw leads.

## 3. Reference workflow

Market definition -\> company discovery -\> identity resolution -\>
website/public-source research -\> evidence collection -\> signal
extraction -\> opportunity scoring -\> contact discovery -\> outreach
generation -\> policy/human approval -\> communication -\> reply
classification -\> follow-up -\> CRM -\> human sales.

## 4. User roles

### Platform Administrator

Configures providers, credentials, global policies, model access, data
sources, agent versions, limits, and platform security.

### Campaign Administrator

Defines ICP, geography, industry, personas, scoring profile, messaging
policy, language, autonomy mode, and campaign state.

### Sales Reviewer

Reviews qualified organizations, evidence, scores, contacts, drafts,
replies, and opportunities; approves, edits, rejects, pauses, blocks, or
escalates.

## 5. Campaign configuration

A campaign contains: - product and offer - geography - supported
languages - ICP and exclusions - target industries and size bands -
target personas - discovery sources - scoring profile - qualification
threshold - outreach templates/policies - follow-up policy - autonomy
policy - daily/weekly limits - status and version

## 6. Functional requirements

### FR-01 Company discovery

Support connector-based discovery from authorized/public sources, manual
seed lists, and future commercial providers.

### FR-02 Identity resolution

Normalize and deduplicate company records using deterministic
identifiers first and confidence-based matching second.

### FR-03 Company intelligence

Analyze websites and authorized public information to create structured
observations about business model, data intensity, geography,
technologies, customer interaction, privacy/compliance signals, and
organizational characteristics.

### FR-04 Evidence and provenance

Every material derived observation stores source, timestamp,
extractor/version, confidence, and a content fingerprint or stable
source reference.

### FR-05 Digital twin

Maintain an evolving company representation rather than regenerating a
flat lead record per campaign.

### FR-06 Signal extraction

Convert observations into normalized signals such as ecommerce=true,
consumer_data=high, privacy_policy=true, sensitive_data_possible=medium.

### FR-07 Opportunity scoring

Use deterministic scoring profiles fed by normalized signals. AI may
infer signals but does not perform hidden score arithmetic.

### FR-08 Contact discovery

Identify likely buyer personas and, where legitimate sources allow,
named decision makers and business contact points with source and
verification state.

### FR-09 Outreach generation

Produce structured, evidence-backed, personalized communication drafts
in the campaign language.

### FR-10 Approval

Support approve, edit-and-approve, reject, regenerate, pause contact,
suppress contact, and block company.

### FR-11 Communication

Send approved email through a provider abstraction. Initial provider:
Gmail API / Google Workspace.

### FR-12 Replies

Ingest replies, classify intent, cancel inappropriate pending
follow-ups, update CRM, and escalate substantive opportunities.

### FR-13 Follow-up

Execute campaign-defined durable follow-up schedules while respecting
reply, suppression, policy, and autonomy state.

### FR-14 CRM synchronization

Synchronize companies, people, activities, communications, opportunity
state, and pipeline stages through a CRM adapter.

### FR-15 Autonomy

Support Manual, Assisted, and Autonomous modes plus action-specific
policies and an emergency stop for automated external actions.

### FR-16 Auditability

Record who/what caused each external action, model/tool use, policy
result, approval, event chain, and execution outcome.

## 7. Non-functional requirements

-   Idempotent externally consequential actions.
-   Replaceable AI, CRM, email, and discovery providers.
-   Stateless workers where practical.
-   Durable workflow state.
-   Versioned events and agent definitions.
-   Secrets excluded from prompts and ordinary logs.
-   Cost attribution by tenant/campaign/company/agent/model.
-   Internationalization and future multi-tenancy.
-   Ability to scale without requiring Kubernetes for V0.1.
-   Evidence-first explainability.

## 8. V0.1 scope

V0.1 accepts one or more company domains/records and produces
researched, evidence-backed, scored Auda prospects with contacts where
available and a Spanish outreach draft. Human approval is mandatory and
sending is optional until V0.3.

## 9. Out of scope

-   General agent marketplace
-   visual workflow designer
-   hundreds of connectors
-   unrestricted autonomous sales
-   automated legal conclusions
-   automatic contract negotiation
-   graph database
-   Kubernetes
-   one-microservice-per-capability
-   proprietary LLM framework

## 10. Success metrics

-   qualified opportunities generated
-   human minutes per qualified opportunity
-   cost per researched company
-   cost per qualified company
-   valid contact rate
-   approval rate of generated drafts
-   reply rate
-   discovery-call conversion
-   demo conversion
-   proposal conversion
-   won revenue and MRR attributed to platform
