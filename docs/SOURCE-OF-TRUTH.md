# Source of truth

This pack (`docs/docs/DOC-*`, ADRs 001–020, examples, schemas) is a **source baseline** from v0.1 planning. It is not the implementation contract.

## Canonical (implement from these)

| Artifact | Path |
|---|---|
| PRD | `_bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/prd.md` |
| PRD addendum | `_bmad-output/planning-artifacts/prds/prd-acquisition-platform-2026-08-15/addendum.md` |
| Architecture spine | `_bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md` |
| UX | `_bmad-output/planning-artifacts/ux-designs/ux-acquisition-platform-2026-08-15/DESIGN.md` and `EXPERIENCE.md` |
| Epics and stories | `_bmad-output/planning-artifacts/epics.md` |
| ADRs 021–023 | `docs/adr/ADR-021-*.md`, `ADR-022-*.md`, `ADR-023-*.md` |

## Pack statements that are superseded

| Pack claim | Superseded by |
|---|---|
| Email send optional in V0.1 / until V0.3 (DOC-001) | PRD: **no send in V0.1** (FR-21 deferred) |
| Score before contact research (DOC-001 workflow) | PRD / AD-3: **CONTACT_RESEARCH before SCORING** |
| Email (DOC-010 Phase 3) before automated discovery (Phase 5) | PRD: V0.1A assess + Reviewer; **V0.1B discovery**; send later |
| Twenty inside this repo’s Docker Compose (DOC-002 / DOC-010) | AD-17 / ADR-023: reuse workstation Twenty `v2.31.1` at `localhost:3000`; platform Postgres on **5434** only |
| Domain model without Assessment aggregate (DOC-003) | AD-2: **Assessment** is the aggregate of record |
| Event catalog score-before-contact (DOC-005) | AD-3 / spine: Assessment lifecycle events; contact before score |
| CRM status as bare PENDING/SUCCEEDED/FAILED | Canonical enum: `CRM_SYNC_PENDING` \| `CRM_SYNC_SUCCEEDED` \| `CRM_SYNC_FAILED` |

When pack and canonical artifacts disagree, **canonical wins**. Do not implement from DOC-001–010 alone.
