# Auda AI Customer Acquisition Platform - Documentation Pack

Version: 0.1\
Status: **Source baseline — superseded where it conflicts with BMAD artifacts**

> **Source of truth:** `_bmad-output/planning-artifacts/` (PRD, addendum, architecture spine, UX, `epics.md`) plus `docs/adr/ADR-021`–`023`. See `SOURCE-OF-TRUTH.md`. Do not implement sequence, scoring-before-contact, V0.1 email send, or Compose-bundled Twenty from this pack.

## Purpose

This repository defines a reusable, event-driven AI customer acquisition
platform. The first reference implementation is Auda Systems in Chile,
initially focused on identifying and qualifying organizations for Auda's
Law 21.719 compliance offering.

The platform is intentionally product-independent. Auda-specific rules,
scoring, personas, messaging, and market configuration are layered on
top of generic discovery, intelligence, agent, workflow, communication,
CRM, and governance capabilities.

## Core principle

Build one production vertical slice first:

Company -\> Research -\> Evidence -\> Signals -\> Score -\> Contacts -\>
Outreach Draft -\> Approval -\> Email -\> Reply -\> CRM -\> Human Sales

Reusable platform abstractions are extracted from this real workflow
rather than designed speculatively.

## Baseline technology decisions

-   Local-first development using a dedicated Git monorepo.
-   Cursor CLI as the preferred development interface.
-   Python for agent/runtime code.
-   Docker / Docker Compose for local execution.
-   PostgreSQL as the primary transactional datastore.
-   Twenty CRM as the initial free/self-hosted CRM, accessed through a
    CRM adapter.
-   Google Cloud Platform for production.
-   Cloud Run for production APIs/workers/jobs.
-   Pub/Sub for production domain-event transport.
-   Google Secret Manager for production secrets.
-   Gmail API / Google Workspace for initial outbound email through an
    EmailProvider abstraction.
-   Provider-independent AI Gateway.
-   Agent framework hidden behind an internal PlatformAgent interface.
-   Human-in-the-loop by default.
-   Autonomy implemented as a policy-controlled switch with Manual,
    Assisted, and Autonomous modes plus an emergency external-action
    kill switch.
-   Evidence/provenance required for commercially material AI-derived
    claims.
-   Deterministic services used where AI reasoning is unnecessary.

## Documentation index

1.  DOC-001 Product Requirements and Feature Definition
2.  DOC-002 System Architecture and Component Design
3.  DOC-003 Domain Model and Persistence Architecture
4.  DOC-004 Agent SDK and Runtime Specification
5.  DOC-005 Event and Durable Workflow Specification
6.  DOC-006 Auda Chile Acquisition Reference Implementation
7.  DOC-007 Security, Governance, Autonomy and Human Approval
8.  DOC-008 Platform Operations, Deployment, Observability and Cost
    Controls
9.  DOC-009 API and Integration Contracts
10. DOC-010 Implementation and Validation Roadmap
11. ADR directory - recorded architecture decisions
12. schemas directory - starter JSON schemas
13. examples directory - reference flows and configuration examples

## First acceptance milestone

Given a Chilean company domain, the system produces a canonical company
record, evidence-backed business profile, Law 21.719 acquisition
signals, deterministic opportunity score, score explanation, likely
buyer personas, available decision-maker information, and a personalized
Spanish outreach draft, then stores the result in the CRM. No email must
be sent for this milestone.
