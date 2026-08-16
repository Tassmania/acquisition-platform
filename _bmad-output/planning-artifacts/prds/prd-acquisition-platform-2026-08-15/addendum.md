# PRD Addendum — Architecture & Implementation Notes

Companion to `prd.md` for **Auda AI Customer Acquisition Platform**.  
Holds technical-how, ADR locks, and deferred mechanism detail that must not bloat the PRD. Downstream: `bmad-architecture` should ratify/refine this — not reinvent product intent.

**Status:** final · **Date:** 2026-08-15  
**Sources:** `docs/` pack v0.1 (DOC-002–010, ADRs, examples) + PRD amendment review + Finalize fixes

---

## 1. Source → PRD FR mapping

| Source DOC-001 | PRD |
|---|---|
| FR-01 Company discovery | FR-3 (V0.1A seed) + FR-24 (V0.1B basic connectors) + FR-26 (large-scale deferred) |
| FR-02 Identity resolution | FR-4 |
| FR-03 Company intelligence | FR-6 |
| FR-04 Evidence and provenance | FR-7 |
| FR-05 Digital twin | FR-5 (+ freshness) |
| FR-06 Signal extraction | FR-8 (typed + UNKNOWN) |
| FR-07 Opportunity scoring | FR-9 + FR-9b (Assessment Confidence) |
| FR-08 Contact discovery | FR-11 (before scoring in lifecycle) |
| FR-09 Outreach generation | FR-12 |
| FR-10 Approval | FR-15 (no send) |
| FR-11 Communication (email) | FR-21 deferred |
| FR-12 Replies | FR-22 deferred |
| FR-13 Follow-up | FR-23 deferred |
| FR-14 CRM synchronization | FR-13 (independent of Assessment completion) |
| FR-15 Autonomy | FR-19 |
| FR-16 Auditability | FR-16, FR-18, FR-25 |
| *(new)* CLI/API assess + lifecycle | FR-2 |
| *(new)* Reviewer UI | FR-14 |
| *(new)* Qualification | FR-10 |
| *(new)* Error/retry | FR-17 |
| *(new)* Policy/injection | FR-20 |

---

## 2. Locked baseline technology (from ADRs / README)

| Decision | ADR / note |
|---|---|
| Separate Git monorepo from Auda product repos | ADR-002 |
| Vertical slice before generic platform abstractions | ADR-001 |
| Local-first development | ADR-003 |
| Docker / Docker Compose local stack | ADR-005 |
| Python agent/runtime | ADR-004 |
| PostgreSQL primary store; no graph DB in V0.1 | ADR-007 |
| Event-driven execution | ADR-008 |
| Separate event transport vs workflow engine | ADR-009 |
| Provider-independent AI Gateway | ADR-010 |
| Agent framework behind PlatformAgent adapter | ADR-011 |
| Twenty CRM as initial CRM (via adapter) | ADR-012 |
| Reuse workstation Twenty `v2.31.1` at localhost:3000; platform Postgres on :5434 | **ADR-023** / AD-17 |
| Gmail / Google Workspace as initial email provider (adapter; **no send in V0.1**) | ADR-013 |
| Human-in-the-loop default | ADR-014 |
| Autonomy switch + kill switch | ADR-015 |
| Evidence-first | ADR-016 |
| Deterministic scoring | ADR-017 |
| No restricted-platform scraping dependency | ADR-018 |
| GCP production; Cloud Run / Pub/Sub / Secret Manager; **no Kubernetes V0.1** | ADR-006, ADR-019 |
| Cursor CLI preferred operator/dev interface | ADR-020 |
| Separate Opportunity Score from Assessment Confidence; UNKNOWN ≠ FALSE | **ADR-021** |
| Assessment completion independent of CRM sync | **ADR-022** |

---

## 3. Logical architecture (product-facing summary)

```text
CLI / API / Reviewer UI
        │
  Control / Application services
        │
  Campaign · Policy · Approval · Agent registry · Discovery jobs
        │
  Event + Workflow layer  (Assessment lifecycle + orthogonal CRM sync)
        │
  Workers/Agents: discovery · research · contacts · signals · score · outreach · (later reply/follow-up)
        │
  Domain: Company twin · Evidence · Signals · Scores · Communications · Policy engine
        │
  Adapters: AI Gateway · CRM · Email · Discovery sources
```

Agents must not call Gmail/CRM/secrets directly or hold hidden cross-agent LLM state. Path: **Agent → Platform interfaces → Domain services / Events / Policies → Provider adapters.**

### Assessment lifecycle vs CRM sync

Architecture must model **two state dimensions**:

1. Assessment Lifecycle State (CREATED … READY_FOR_REVIEW … APPROVED/REJECTED/IRRELEVANT | PARTIAL | FAILED | CANCELLED)
2. CRM Sync Status (`CRM_SYNC_PENDING` | `CRM_SYNC_SUCCEEDED` | `CRM_SYNC_FAILED`) — retryable side effect

Canonical intelligence order: RESEARCHED → **CONTACT_RESEARCH** → SCORING → SCORED → DRAFTING → READY_FOR_REVIEW  
(Rationale: contactability feeds Scoring Profile; see PRD §5.2.)

---

## 4. Suggested repository / config shape (example)

- `configs/campaigns/auda-chile-21719.yaml`
- `docs/schemas/domain-event.schema.json`
- `docs/examples/auda-campaign-example.md`

```text
assess_company(domain="some-company.cl", campaign="auda-chile-21719")
```

```bash
acquisition assess --domain example.cl --campaign auda-chile-21719
```

```http
POST /api/v1/assessments
```

---

## 5. Auda Chile reference (configuration layer)

Not platform core — see `docs/docs/DOC-006-auda-chile-reference.md`:

- Geography: Chile · Language: Spanish · Framework: Law 21.719
- Autonomy: MANUAL · Provisional Opportunity Score threshold: **75/100** (hypothesis)
- Outreach: readiness/diagnostic conversation — not legal accusation
- Signal/weight hypotheses: DOC-006 (calibrate)
- **Open:** cite authoritative Chilean sources for Law 21.719 timing/enforcement in DOC-006 (kept out of generic PRD)

---

## 6. Autonomy switches (data model; MANUAL in V0.1)

- `global_autonomy_enabled`, `campaign_autonomy_enabled`
- `auto_send_email`, `auto_follow_up`, `auto_create_crm_records`, `auto_advance_pipeline`
- `minimum_opportunity_score`, `minimum_confidence` (Assessment Confidence)
- `maximum_daily_external_actions`, allowed hours/timezone
- `require_verified_contact`, `require_no_risk_flags`
- Emergency: **STOP AUTOMATED EXTERNAL ACTIONS**

Policy hierarchy: Global → Tenant → Campaign → Action → Execution context.  
V0.1: Tenant reserved; no SaaS tenancy build-out.

---

## 7. Roadmap alignment

| Gate | Content |
|---|---|
| **V0.1A** | Single-domain assessment vertical slice + Reviewer UI after CLI/API |
| **V0.1B** | 2–3 authorized Chilean discovery connectors → assessment queue (**gated on V0.1A**) |
| Later | Email/send, replies, follow-up, large-scale continuous discovery, commercialize decision |

Hardening trigger: after ~**10–20** materially different Chilean Assessments succeed, invest in Agent/Connector SDKs and workflow abstractions.

---

## 8. Options considered

| Option | Why not / why amended |
|---|---|
| Defer all automated discovery past V0.1 | Rejected — product purpose is automated customer search; keep basic discovery as V0.1B |
| CONTACT_RESEARCH after SCORING | Rejected for canonical path — contactability is in Scoring Profile |
| Single combined score | Rejected — ADR-021 |
| CRM failure fails Assessment | Rejected — ADR-022 |
| Multi-tenant SaaS / visual builder / K8s / graph / LLM-hidden scoring | Still out of V0.1 |

---

## 9. Handoff notes for next BMAD skills

- **`bmad-ux`:** Minimal Sales Reviewer — show Opportunity Score **and** Assessment Confidence, typed Signals, lifecycle + CRM sync status. Skip Campaign Admin.
- **`bmad-architecture`:** Implement PRD lifecycle; Assessment Confidence formula; freshness fields; discovery job model for V0.1B; CRM retry worker; event vs workflow split; ratify ADR-021/022/023 (local Docker: external Twenty, platform PG :5434).
- **`bmad-create-epics-and-stories`:** Epic 0 bootstrap → Epic 1 V0.1A assess slice → Epic 2 Reviewer UI → Epic 3 V0.1B discovery → later email/reply.

---

## 10. Rejected for PRD body (kept here)

- Full DOC-002 diagrams / Cloud Run sizing
- JSON event envelope field lists
- Exact Twenty CRM field maps
- Prompt templates / model routing
- Provisional numeric score weights as immutable law
- Precise Law 21.719 statutory claims (belong in DOC-006 with citations)
