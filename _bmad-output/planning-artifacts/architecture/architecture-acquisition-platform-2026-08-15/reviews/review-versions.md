# Version / Technology Review — Architecture Spine

**Date:** 2026-08-15  
**Spine:** `ARCHITECTURE-SPINE.md` (draft, updated 2026-08-15)  
**Scope:** Every committed technology/version decision in the Stack table, Structural Seed soft pins, Consistency Conventions that imply runtime APIs, and named prod/local adapters.  
**Method:** Web-verified against upstream release pages / product docs on 2026-08-15. Items without a web check are marked **UNCONFIRMED**.

---

## Verdict

**PASS WITH FLAGS** — Core version claims (Python, PostgreSQL upstream, Twenty image + TAG pin pattern, GCP product names) are current and fit a greenfield V0.1. One Stack label is stale (**Docker Compose “v2”** vs current Compose **5.x**). Two fit caveats: Cloud SQL lags upstream Postgres minor; UUID v7 preference conflicts with Python 3.13 stdlib.

---

## Inventory of committed decisions

Extracted from spine Stack + related committed wording:

| # | Decision | Spine wording | Type |
|---|---|---|---|
| 1 | Python | `3.13` baseline; `3.14.7` “current latest as of 2026-08-15” | Version pin + currency claim |
| 2 | PostgreSQL | `18.x` (`18.6` verified current) | Version pin + currency claim |
| 3 | Docker Compose | `v2` (local topology) | Version / product line |
| 4 | Twenty CRM | image `twentycrm/twenty`; Compose `TAG` pinned at lock time | Product + pin policy |
| 5 | Local EventBus | Postgres outbox + `FOR UPDATE SKIP LOCKED` | Pattern `[ASSUMPTION]` |
| 6 | Prod EventBus | GCP Pub/Sub | Product name |
| 7 | WorkflowEngine V0.1 | Persisted Postgres state machine; Temporal-compatible port later | Pattern + deferred product |
| 8 | AI Gateway | Provider-independent port (vendor unpinned) | Port only |
| 9 | Email | Gmail / Google Workspace via `EmailProvider` — no send | Product + constraint |
| 10 | Prod target | GCP Cloud Run, Pub/Sub, Secret Manager, Cloud SQL | Product names |
| 11 | ObjectStore later | Cloud Storage | Product name (deferred path) |
| 12 | Explicit non-goals | Kubernetes, graph DB, Temporal (port reserved), multi-tenant SaaS UX | Non-goals |
| 13 | Control API | FastAPI (or equivalent) | Soft framework default |
| 14 | IDs | UUID v7 preferred for new rows | Convention |
| 15 | Twenty sidecars | Redis + Twenty’s own DB in Compose | Topology dependency |

---

## Item-by-item verification

### 1. Python — **CONFIRMED / FIT**

| Claim | Web check (2026-08-15) | Result |
|---|---|---|
| Latest = 3.14.7 | [python.org 3.14.7](https://www.python.org/downloads/release/python-3147/) released 2026-08-05; Python Insider same day also shipped 3.13.15 | **Accurate** |
| Baseline 3.13 | 3.13 still supported (3.13.15, 2026-08-05) | **Fit** for conservative greenfield |

**Greenfield note:** 3.13 is a sound ops-stable baseline; 3.14 is available if the team wants stdlib UUIDv7 (see §14). No change required to the currency claim.

---

### 2. PostgreSQL — **CONFIRMED UPSTREAM / PROD CAVEAT**

| Claim | Web check | Result |
|---|---|---|
| Current minor 18.6 | [PostgreSQL news 2026-08-13](https://www.postgresql.org/about/news/postgresql-186-1711-1615-1519-1424-and-19-beta-3-released-3365/): 18.6 released; 18.5 skipped | **Accurate** |
| Major 18.x | PG 18 first released 2025-09-25; supported through 2030-11-14 | **Fit** greenfield default |
| Cloud SQL alignment | [Cloud SQL PG db-versions](https://docs.cloud.google.com/sql/docs/postgres/db-versions): **PostgreSQL 18 is default**; documented minor **18.4** (as of page fetch 2026-08-15) | **Flag** — local `18.6` vs Cloud SQL `18.4` minor lag |

**Recommendation:** Keep `18.x` as the committed major. Soften “18.6 verified current” to “upstream 18.6; pin Compose image to a minor Cloud SQL can match within ~30 days of GA,” or pin local to `18.4` until Cloud SQL rolls 18.6.

---

### 3. Docker Compose — **OUT OF DATE LABEL**

| Claim | Web check | Result |
|---|---|---|
| “Docker Compose v2” | [docker/compose v5.4.0](https://github.com/docker/compose/releases/tag/v5.4.0) published **2026-08-03**; release line is **5.x** (3.x/4.x skipped historically) | **Stale** |

**Fit:** Using Compose for local `api` / `worker` / `postgres` / `twenty` remains the greenfield default. The **CLI** is still `docker compose`. Calling the product “v2” reads as the 2022 plugin era and will confuse readers with Compose file format versioning.

**Recommendation:** Reword to e.g. `Docker Compose (CLI plugin; current line 5.x as of 2026-08 — use desktop-bundled or pin ≥5.4)` — do **not** pin “v2”.

---

### 4. Twenty CRM — **CONFIRMED / FIT**

| Claim | Web check | Result |
|---|---|---|
| Image `twentycrm/twenty` | [Docker Hub](https://hub.docker.com/r/twentycrm/twenty) active (updated ~2026-08-12) | **Exists** |
| Compose `TAG` env | Official [`docker-compose.yml`](https://github.com/twentyhq/twenty/blob/main/packages/twenty-docker/docker-compose.yml): `image: twentycrm/twenty:${TAG:-latest}`; docs/install script pin TAG | **Matches vendor practice** |
| Still a CRM fit for adapter | Product active; marketing releases through **2.26.0** (2026-07-31); Hub semver tags through **v2.31.1** (2026-08-12) | **Fit** |

**Caveats (not blockers):**

- Docker Hub is vendor SoT for self-host tags (known GitHub Releases lag historically).
- Spine correctly defers exact object/stage field map (PRD Q3).
- Redis remains a Twenty dependency — spine already states Redis is not the platform bus.

**Recommendation at lock time:** Pin something like `TAG=v2.31.1` (or the then-current Hub semver), not `latest`.

---

### 5. Local EventBus (Postgres outbox + SKIP LOCKED) — **FIT / PATTERN**

No version claim. Pattern remains standard for single-operator / low-fan-out greenfield. Marked `[ASSUMPTION]` — appropriate. **UNCONFIRMED** as a “library version”; no issue.

---

### 6. GCP Pub/Sub (prod bus) — **CONFIRMED**

[Pub/Sub product](https://cloud.google.com/pubsub) still current; at-least-once delivery model matches spine EventBus semantics. Name accurate.

---

### 7. WorkflowEngine (Postgres SM; Temporal later) — **FIT**

Persisted SM for V0.1 remains a reasonable greenfield choice. **Temporal** still exists and is actively developed (Replay 2026 features; Cloud Run serverless workers pre-release) — deferral + reserved port still valid. Non-goal of adopting Temporal in V0.1 is coherent.

---

### 8. AI Gateway (vendor unpinned) — **FIT**

Intentional non-pin. Appropriate for architecture altitude. No library/version to verify.

---

### 9. Gmail / Google Workspace via EmailProvider — **FIT / UNCONFIRMED DETAIL**

Product family still exists; “no send in V0.1” is a policy constraint, not a version. Specific Gmail API surface / OAuth scopes **not re-verified** in depth — **UNCONFIRMED** beyond product existence. Acceptable for spine.

---

### 10. Prod target: Cloud Run, Pub/Sub, Secret Manager, Cloud SQL — **CONFIRMED**

| Product | Status |
|---|---|
| Cloud Run | Current serverless containers product |
| Pub/Sub | Current |
| Secret Manager | Current ([product page](https://cloud.google.com/security/products/secret-manager)) |
| Cloud SQL | Current; **PostgreSQL 18 is default** major |

Stack names are not renamed/deprecated. Good greenfield GCP default for API + workers without Kubernetes (aligns with explicit non-goal).

---

### 11. Cloud Storage (ObjectStore later) — **CONFIRMED**

Still the standard GCS object store. Deferred path is fine.

---

### 12. Explicit non-goals — **STILL VALID**

| Non-goal | Note |
|---|---|
| Kubernetes | Still the heavy alternative to Cloud Run; deferral OK |
| Graph DB | No spine need for V0.1 twin/evidence model |
| Temporal | Exists; correctly deferred |
| Multi-tenant SaaS UX | Product scope, not version |

---

### 13. FastAPI (or equivalent) — **FIT / SOFT PIN**

| Claim | Web check | Result |
|---|---|---|
| FastAPI as Control API default | PyPI / release notes: **0.141.1** (2026-07-29); still Python 3.10+ | **Exists / fit** |

Spine wisely says “or equivalent” — not a hard pin. Greenfield default remains sound. No action required until implementation lock.

---

### 14. UUID v7 preferred — **TENSION WITH PYTHON 3.13**

| Claim | Web check | Result |
|---|---|---|
| Prefer UUID v7 | RFC 9562; good DB index locality | Pattern still preferred |
| Stdlib `uuid.uuid7()` | Added in **Python 3.14** ([docs](https://docs.python.org/3/library/uuid.html)) — **not** in 3.13 | **Mismatch** with baseline |

**Recommendation:** Either (a) note “via `uuid6`/`uuid_utils` (or equiv.) on 3.13,” (b) raise baseline to 3.14 for greenfield, or (c) soften to “time-sortable UUID (v7 preferred when available).”

---

### 15. Twenty Redis/DB sidecars — **CONFIRMED**

Official Twenty Compose still depends on Postgres + Redis for Twenty itself. Spine topology (`twenty` + vendor sidecars) is correct; platform Postgres remains separate.

---

## Out-of-date / unconfirmed summary

| Severity | Item | Issue | Action |
|---|---|---|---|
| **High (label)** | Docker Compose “v2” | Current release line is **5.4.0** (2026-08-03) | Reword Stack row; stop saying v2 |
| **Medium** | Postgres “18.6 verified” vs Cloud SQL | Upstream 18.6; Cloud SQL docs still list **18.4** | Qualify currency claim; align local pin with Cloud SQL |
| **Medium** | UUID v7 + Python 3.13 | Stdlib v7 only in 3.14 | Document library or bump baseline |
| **Low** | Twenty TAG | Policy OK; no candidate pin recorded | Record Hub tag at infra lock (~v2.31.1 today) |
| **Low** | FastAPI | Soft, unpinned | Pin at app scaffold |
| **Info** | Gmail API scopes | Existence OK; API detail UNCONFIRMED | Verify when implementing dry-run adapter |
| **Info** | Cursor CLI (AD-15) | Operator preference, not Stack version | Not version-audited here |

---

## Greenfield defaults assessment

| Choice | Still a good 2026-08 greenfield default? |
|---|---|
| Python 3.13 (or 3.14) | Yes |
| PostgreSQL 18 | Yes (Cloud SQL default major) |
| Docker Compose local | Yes (use current 5.x tooling) |
| Twenty as initial CRM | Yes (active OSS CRM + official Compose) |
| Postgres outbox locally / Pub/Sub in prod | Yes |
| Postgres SM now / Temporal port later | Yes |
| Cloud Run + Cloud SQL + Secret Manager | Yes |
| FastAPI Control API | Yes |
| No K8s / no Temporal / no graph DB in V0.1 | Yes |

---

## Suggested Stack table edits (non-binding)

```text
Python          | 3.13 baseline (3.14.7 latest as of 2026-08-15; optional for stdlib uuid7)
PostgreSQL      | 18.x — upstream current 18.6; prefer local minor ≤ Cloud SQL supported (18.4 as of docs 2026-08-15)
Docker Compose  | docker compose CLI — current plugin line 5.x (e.g. 5.4.0); not “v2”
Twenty CRM      | twentycrm/twenty — pin TAG at lock (Hub ~v2.31.1 as of 2026-08-12)
```

---

## Sources checked (2026-08-15)

- https://www.python.org/downloads/release/python-3147/
- https://blog.python.org/2026/08/python-3147-31315/
- https://www.postgresql.org/about/news/postgresql-186-1711-1615-1519-1424-and-19-beta-3-released-3365/
- https://www.postgresql.org/support/versioning/
- https://docs.cloud.google.com/sql/docs/postgres/db-versions
- https://github.com/docker/compose/releases/tag/v5.4.0
- https://hub.docker.com/r/twentycrm/twenty (+ Hub tags API)
- https://docs.twenty.com/developers/self-host/capabilities/docker-compose
- https://twenty.com/releases
- https://cloud.google.com/pubsub , https://cloud.google.com/sql , https://cloud.google.com/security/products/secret-manager
- https://docs.python.org/3/library/uuid.html (uuid7 added 3.14)
- https://pypi.org/project/fastapi/ (0.141.1)
- https://temporal.io/changelog (deferred product still active)

---

## Bottom line for spine authors

Version currency is **mostly solid**. Fix the Compose “v2” wording before finalize. Clarify Postgres minor vs Cloud SQL. Resolve UUID v7 vs Python 3.13. Everything else is either confirmed current or an intentional soft/deferred pin appropriate for architecture altitude.
