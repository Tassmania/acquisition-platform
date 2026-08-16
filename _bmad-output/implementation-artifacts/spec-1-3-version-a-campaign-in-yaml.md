---
title: 'Version a Campaign in YAML'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: '032ab61cf4138f04540784a6ace2d3e6ced8d93a'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `configs/campaigns/` is empty. Later assessments cannot attribute scores to a versioned Auda Chile Campaign, and Elena has no validated YAML load path.

**Approach:** Add `auda-chile-21719` YAML plus a loader that accepts the V0.1A subset, ignores unknown fields, fails missing required fields with a field-level error, and rejects same-version semantic edits using a persisted fingerprint that survives process restart. No Campaign Admin UI.

## Boundaries & Constraints

**Always:**
- Campaign file is `configs/campaigns/auda-chile-21719.yaml` (id `auda-chile-21719` under Story 1.2’s `configs/campaigns/`).
- Required: `id`, `version`, `geography`, `language`, `autonomy_mode` = `MANUAL`, Scoring Profile `id`+`version` or inline profile, `qualification_threshold`, `target_personas`, `outreach.language`, `outreach.messaging_policy_ref` that names no-unsupported-legal-claims.
- `minimum_assessment_confidence` is optional. If unset, treat confidence as display/log only — do not invent `70`.
- `discovery_sources` may be empty. Extra unknown fields are ignored safely.
- Missing required field → field-level load error; no Assessment is created.
- Changing weights, personas, or thresholds while keeping the same `id`+`version` is rejected; a new `version` is required. Persist the first accepted fingerprint for each `id`+`version` (sidecar under `configs/campaigns/` is enough) so the reject survives process restart. Fingerprint `scoring_profile` (`id`+`version` or inline weights), `target_personas`, and `qualification_threshold`. Same pair + same fingerprint → load succeeds. Same pair + different fingerprint → field/version error. Do not gitignore the sidecar if tests need it. No secrets in it.
- Loaded Campaign exposes `id` + `version` for later Assessment attribution.
- Keep Story 1.1 Compose and Story 1.2 CLI: `acquisition --help` works; no `assess` subcommand.

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- Adding Assessment/Company schema, `assess`, or a Campaign Admin UI.

**Never:**
- Redo Stories 1.1/1.2 or change Docker-to-Twenty networking; leave `CRM_BASE_URL` as `http://localhost:3000`.
- Implement Story 1.4 (PolicyEngine, kill switch, SecretProvider) or Epic 2.
- Create Assessment/Company schema, Chilean connectors, or start Twenty/Redis.
- Touch Auda_Systems3 / `compliance-*` / host ports `5432`, `5433`, `6379`.
- Default `minimum_assessment_confidence` to `70`. Import connectors from agents, or provider SDKs from domain.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Happy load | `configs/campaigns/auda-chile-21719.yaml` with V0.1A subset | Load succeeds; `id`=`auda-chile-21719`; `version` present; `autonomy_mode`=`MANUAL`; extras ignored | N/A |
| Optional confidence unset | File omits `minimum_assessment_confidence` | Loaded model treats confidence as display/log only; no `70` default | N/A |
| Empty discovery | `discovery_sources: []` or omitted | Load succeeds | N/A |
| Unknown extras | Extra keys (e.g. `product`, `name`, `autonomy:`) | Ignored; load still succeeds | N/A |
| Missing required | Omit a V0.1A required field | Load fails with a field-level error; no Assessment created | Fail closed |
| Same-version semantic edit | After a successful load of version `N`, reload same `id`+`version` with changed `scoring_profile`, personas, or `qualification_threshold` | Loader rejects | Field/version error; require new `version` |
| Same-version identical | Second load of the same file / same fingerprint | Load succeeds; `id`+`version` unchanged | N/A |
| Restart then semantic edit | Successful load writes sidecar; new process loads same `id`+`version` with a different fingerprint | Loader rejects using the persisted sidecar | Field/version error; require new `version` |

</frozen-after-approval>

## Code Map

**Read-only:**
- `_bmad-output/planning-artifacts/epics.md:326-350` — Story 1.3 ACs
- `ARCHITECTURE-SPINE.md:186,253,273-277` — AD-14 subset; optional confidence; empty `discovery_sources`; extras ignored
- `docs/examples/auda-campaign-example.md:3-36` — field names and Auda Chile values (`CL`, `es`, `75`, policy ref)
- `docs/SOURCE-OF-TRUTH.md:5-28` — implement from spine/epics/example
- `spec-1-2-seed-the-monorepo-and-ci-baseline.md` — CLI help-only; no `assess`

**Reuse (do not rewrite):**
- `src/acquisition/cli.py:8-18` and `tests/unit/test_cli.py:16-38` — help-only; `assess` rejected; no subparsers
- `configs/campaigns/.gitkeep`, `infra/docker/docker-compose.yml`, `tests/infra/test_compose_isolation.py`, `.github/workflows/ci.yml`

**Create:**
- `configs/campaigns/auda-chile-21719.yaml` — example V0.1A fields; omit `minimum_assessment_confidence`; keep extras
- Campaign model + loader in `src/acquisition/` — importable; no new `packages/domain` workspace
- Sidecar under `configs/campaigns/` — first accepted fingerprint per `id`+`version`; not gitignored; no secrets
- `tests/unit/` — every matrix row, including restart-surviving semantic reject
- YAML dependency in `pyproject.toml` if needed

**Do not create:** Assessment/Company schema, `assess`, Campaign Admin UI, PolicyEngine, `policies/` implementation, `configs/campaigns/auda-chile/` (stale), Compose/Twenty changes.

**Path lock:** `auda-chile-21719.yaml` under `configs/campaigns/` wins over spine `auda-chile/` and stale `docs/examples/repository-structure.md`.

## Tasks & Acceptance

**Execution:**
- [x] `configs/campaigns/auda-chile-21719.yaml` -- write V0.1A Auda Chile file from the example; no invented `70` -- FR-1 / AD-14
- [x] `src/acquisition/` Campaign model + loader -- validate required subset; ignore extras; expose `id`+`version`; no Assessment -- control-plane load
- [x] loader version guard + sidecar -- persist first accepted fingerprint; reject same `id`+`version` after restart when `scoring_profile`, personas, or `qualification_threshold` change -- FR-1 / epics.md:347-349
- [x] `tests/unit/` -- cover the I/O matrix -- including missing-field, semantic-edit, and restart-sidecar rows
- [x] `src/acquisition/cli.py` -- leave help-only; do not add `assess` -- Story 1.2 contract
- [x] `infra/docker/docker-compose.yml` -- leave topology and `CRM_BASE_URL` unchanged -- Story 1.1 contract

**Acceptance Criteria:**
- Given Story 1.2’s `configs/campaigns/`, when I load `auda-chile-21719`, then the file has the V0.1A required subset, `autonomy_mode` is `MANUAL`, `minimum_assessment_confidence` may be unset (display/log only), `discovery_sources` may be empty, extra fields are ignored, and there is no Campaign Admin UI.
- Given YAML missing a required V0.1A field, when the loader validates it, then load fails with a field-level error and no Assessment is created.
- Given a valid Campaign at version `N`, when I change `scoring_profile`, personas, or `qualification_threshold` without a new `version` — including after process restart — then the loader rejects using the persisted sidecar, and a successful load exposes `id` + `version` for later Assessment attribution.

## Design Notes

Loader is an importable function in `src/acquisition/` — no campaign CLI verb, so Story 1.2 no-subparser / no-`assess` tests stay green.

Persist the first accepted fingerprint in a sidecar under `configs/campaigns/` (not in-memory only). Fingerprint `scoring_profile` (`id`+`version` or inline weights), `target_personas`, and `qualification_threshold`. Same pair + same fingerprint → succeed; same pair + different fingerprint → field/version error. Do not gitignore the sidecar if tests need it. No secrets in it.

`messaging_policy_ref` is a string only (`policies/auda-chile-no-unsupported-legal-claims`). The example `autonomy:` block is an extra field — ignore it; Story 1.4 owns those switches.

## Verification

**Commands:**
- `python3 -m pytest tests/unit tests/infra/test_compose_isolation.py` -- expected: pass, including campaign matrix, restart-sidecar reject, and unchanged CLI/isolation
- `acquisition --help` -- expected: exit 0; no `assess`
- search `infra/docker` for Auda_Systems3, `compliance-`, `5433`, `6379` -- expected: no matches

**Manual checks:**
- `configs/campaigns/auda-chile-21719.yaml` exists; no Campaign Admin UI; no Assessment/Company schema; Compose still three services and `CRM_BASE_URL` default `http://localhost:3000`.

## Suggested Review Order

**Campaign YAML**

- Acceptance file for `auda-chile-21719`: V0.1A subset, no invented `70`, extras kept.
  [`auda-chile-21719.yaml:1`](../../configs/campaigns/auda-chile-21719.yaml#L1)

**Loader**

- Importable load path; extras ignored; no Campaign CLI verb.
  [`campaign.py:71`](../../src/acquisition/campaign.py#L71)

- Required V0.1A fields; `MANUAL`; unset confidence stays display-only.
  [`campaign.py:103`](../../src/acquisition/campaign.py#L103)

**Persisted version guard**

- Fingerprint `scoring_profile`, personas, and `qualification_threshold` only.
  [`campaign.py:232`](../../src/acquisition/campaign.py#L232)

- First accepted digest is written to sidecar; same-version mismatch fails closed.
  [`campaign.py:249`](../../src/acquisition/campaign.py#L249)

- Committed sidecar so the reject survives process restart.
  [`campaign-fingerprints.json:1`](../../configs/campaigns/campaign-fingerprints.json#L1)

**Tests**

- Restart subprocess writes sidecar; later semantic edit is rejected.
  [`test_campaign_loader.py:194`](../../tests/unit/test_campaign_loader.py#L194)

- Rejected edit must not overwrite the first accepted digest.
  [`test_campaign_loader.py:143`](../../tests/unit/test_campaign_loader.py#L143)
