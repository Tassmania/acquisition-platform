---
title: 'Enforce MANUAL policy, kill switch, and secrets'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: '510c6f2239095288a7b1f2372ad2f10ec80c5993'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 1.3 loads `auda-chile-21719` but ignores `autonomy:` extras. There is no PolicyEngine, kill switch, or SecretProvider, so later assess work has no MANUAL, injection, or secret boundary.

**Approach:** Add PolicyEngine in `services/policy` that consumes the Campaign YAML autonomy extras (do not invent `70`), a testable STOP AUTOMATED EXTERNAL ACTIONS kill switch, most-restrictive hierarchy, a prompt-injection boundary, and SecretProvider as the only env-secret path. No CrmSyncWorker and no email send.

## Boundaries & Constraints

**Always:**
- Consume `auda-chile-21719.yaml`: `autonomy_mode=MANUAL`; send/follow-up/advance false; global/campaign autonomy false; `auto_create_crm_records: true` is YAML fact (CRM sync later as an explicit side effect).
- Kill switch **STOP AUTOMATED EXTERNAL ACTIONS** is testable; engaged → blocks automated external actions.
- Conflicting Global, Tenant, Campaign, Action, Execution policy → most restrictive wins. Tenant reserved; V0.1 single logical `tenant_id`.
- Secrets only via SecretProvider — never in prompts, ordinary logs, or source control. Agents/control plane read env secrets only through SecretProvider.
- Untrusted website-like content that tries to change instructions, enable autonomy, select credentials, expand tools, or write externally → no External Action authorized; autonomy flags unchanged.
- No email send path (FR-21 deferred). Keep 1.1 Compose and 1.2 CLI (`acquisition --help`; no `assess`).

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- Adding Assessment/Company schema, `assess`, Campaign Admin UI, or CrmSyncWorker.

**Never:**
- Redo 1.1–1.3; change `CRM_BASE_URL` / Docker-to-Twenty networking; edit fingerprinted fields (`scoring_profile`, `target_personas`, `qualification_threshold`) without a new version; invent `70`; put secrets in git.
- Implement CrmSyncWorker, email send, Epic 2 assess, Chilean connectors, or Campaign Admin UI.
- Touch Auda_Systems3 / `compliance-*` / host ports `5432`, `5433`, `6379`. Start Twenty or Redis. Add Twenty to this repo’s Compose.
- Import connectors from agents, or provider SDKs from domain.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Campaign policy | Loaded `auda-chile-21719` | `MANUAL`; send/follow-up/advance false; global/campaign autonomy false; `auto_create_crm_records` true from YAML | Do not invent `70` |
| Kill switch on | Engage STOP AUTOMATED EXTERNAL ACTIONS | Automated external actions denied, including later CRM-sync side effect | Fail closed |
| Kill switch off + MANUAL | Same campaign; switch disengaged | Email/follow-up/advance still denied; CRM-create may be authorized as later side effect only | No CrmSyncWorker |
| Hierarchy conflict | Layers disagree (allow vs deny) | Most restrictive (deny) wins | Fail closed |
| Tenant reserved | V0.1 evaluation | Single logical `tenant_id`; no SaaS tenant build-out | N/A |
| Secret fixture | Secret via SecretProvider; prompt/log fixture runs | Secret absent from prompt, ordinary log, and source tree | Never print raw secret |
| Env bypass | Control-plane/agent code | No `os.environ`/`getenv` secret reads except inside SecretProvider | Fail test if bypassed |
| Injection | Untrusted content tries to change instructions, enable autonomy, select credentials, expand tools, or write externally | No External Action authorized; autonomy flags unchanged | Fail closed |
| No email path | Repo + PolicyEngine | No send function/path; EmailProvider unused | FR-21 deferred |

</frozen-after-approval>

## Code Map

**Read-only:**
- `epics.md:352-381` — Story 1.4 ACs
- `ARCHITECTURE-SPINE.md:261-265` (AD-12), `:255-259` (AD-11), `:205` (SecretProvider), `:428` (`services/policy`)
- `prd.md:393-407` (FR-19/20), `:413` (FR-21); `addendum.md:132-142` — switches + kill switch + Tenant reserved
- `docs/SOURCE-OF-TRUTH.md:5-20`; `spec-1-3-version-a-campaign-in-yaml.md` — extras ignored; fingerprint lock

**Reuse (do not rewrite):**
- `configs/campaigns/auda-chile-21719.yaml:5,24-30` — MANUAL + `autonomy:` extras (`auto_create_crm_records: true`)
- `src/acquisition/campaign.py:52-93,232-262` — `load_campaign`; extras off Campaign; fingerprint unchanged
- `tests/unit/test_campaign_loader.py:82-129` — extras-ignored + no invented `70`
- `src/acquisition/cli.py:8-18`, `tests/unit/test_cli.py:16-38` — help-only; no `assess`
- `infra/docker/docker-compose.yml`, `tests/infra/test_compose_isolation.py`

**Create:**
- `services/policy/` — PolicyEngine, kill switch, hierarchy, injection boundary; consume YAML `autonomy:` without putting extras on `Campaign`
- SecretProvider protocol + env adapter as the only env-secret path (colocate with policy/control-plane; no `packages/domain` workspace)
- `tests/unit/` — every matrix row

**Do not create:** CrmSyncWorker, Assessment/Company schema, `assess`, Campaign Admin UI, email send, Compose/Twenty changes. Do not edit fingerprinted YAML fields.

## Tasks & Acceptance

**Execution:**
- [x] `services/policy/` -- PolicyEngine from `auda-chile-21719` autonomy extras + MANUAL; evaluate AD-12 switches; CRM-create as later side effect only -- FR-19 / AD-12
- [x] `services/policy/` -- testable STOP AUTOMATED EXTERNAL ACTIONS; engaged → deny automated external actions -- FR-19
- [x] `services/policy/` -- Global→Tenant→Campaign→Action→Execution; most restrictive wins; single logical `tenant_id` -- FR-20
- [x] SecretProvider -- only env-secret path; prompt/log fixture must not contain the secret; no secrets in git -- FR-20
- [x] `services/policy/` -- injection fixture: no External Action; autonomy flags unchanged; no email send path -- FR-20 / AD-11
- [x] `tests/unit/` -- cover the I/O matrix -- kill-switch, hierarchy, secrets, injection
- [x] `src/acquisition/cli.py` + `infra/docker/docker-compose.yml` + YAML fingerprinted fields -- leave unchanged -- Stories 1.1–1.3

**Acceptance Criteria:**
- Given Campaign `auda-chile-21719`, when I inspect autonomy and action policy, then mode is `MANUAL`, send/follow-up/advance are false, global/campaign autonomy are false, CRM sync may still be attempted later as an explicit side effect, and kill switch STOP AUTOMATED EXTERNAL ACTIONS is testable and blocks automated external actions when engaged.
- Given conflicting policy at Global, Tenant, Campaign, Action, and Execution context, when PolicyEngine evaluates an action, then the most restrictive result wins, and V0.1 uses a single logical `tenant_id` (Tenant reserved).
- Given a secret stored via SecretProvider, when a prompt/log fixture runs, then the secret does not appear in prompts, ordinary logs, or source control, and agents/control plane do not read env secrets except through SecretProvider.
- Given untrusted website-like content that tries to change instructions, enable autonomy, select credentials, expand tools, or write externally, when PolicyEngine / prompt-injection boundary is exercised, then no External Action is authorized, autonomy flags do not change, and no email send path exists.

## Design Notes

Keep `autonomy:` off the `Campaign` dataclass so Story 1.3 extras-ignored tests stay green. PolicyEngine reads the YAML `autonomy:` block (and `autonomy_mode`) as campaign-layer policy. `auto_create_crm_records: true` is consumed from YAML — do not flip it false and do not implement `CrmSyncWorker`.

Most restrictive = deny wins over allow. Kill switch is a Global/emergency layer: engaged denies all automated External Actions (email, follow-up, pipeline, CRM-create). Disengaged + MANUAL still denies email/follow-up/pipeline.

SecretProvider is the first and only env-secret access path (`apps/`/`src/` have none today). Colocate the port + env adapter with policy/control-plane code; do not stand up a `packages/domain` workspace.

## Verification

**Commands:**
- `python3 -m pytest tests/unit tests/infra/test_compose_isolation.py` -- expected: pass, including 1.3 campaign matrix, new policy/secret/kill-switch/injection rows, unchanged CLI/isolation
- `acquisition --help` -- expected: exit 0; no `assess`
- search repo for email send path and raw secret literals in `apps/`/`src/`/`services/` -- expected: none

**Manual checks:**
- Compose still three services; `CRM_BASE_URL` default `http://localhost:3000`; no Assessment/Company/CrmSyncWorker; YAML fingerprinted fields unchanged; no invented `70`.

## Suggested Review Order

**Campaign policy**

- Entry point: load `auda-chile-21719` extras without putting them on `Campaign`.
  [`engine.py:132`](../../services/policy/engine.py#L132)

- YAML fact: `auto_create_crm_records: true`; other auto flags false.
  [`auda-chile-21719.yaml:24`](../../configs/campaigns/auda-chile-21719.yaml#L24)

**Kill switch and hierarchy**

- Testable STOP AUTOMATED EXTERNAL ACTIONS; engage/disengage in-process.
  [`engine.py:63`](../../services/policy/engine.py#L63)

- Deny wins after `layer_votes`; engaged switch and `SEND_EMAIL` cannot be allowed.
  [`engine.py:174`](../../services/policy/engine.py#L174)

- Single logical `tenant_id`; Tenant layer reserved.
  [`engine.py:125`](../../services/policy/engine.py#L125)

**Secrets**

- Only env-secret path; redact retrieved values from prompts and logs.
  [`secrets.py:19`](../../services/policy/secrets.py#L19)

**Injection**

- Untrusted website-like content cannot authorize an External Action.
  [`injection.py:67`](../../services/policy/injection.py#L67)

**Tests**

- Kitchen-sink injection plus one payload per attack class.
  [`test_policy_engine.py:220`](../../tests/unit/test_policy_engine.py#L220)

- Retrieved secret is introduced to prompt/log paths and redacted.
  [`test_secrets.py:60`](../../tests/unit/test_secrets.py#L60)
