---
title: 'Seed the monorepo and CI baseline'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: 'NO_VCS'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** After Story 1.1, this repo has Compose stubs but no AD-15 package tree, no `acquisition` CLI, and no CI that enforces isolation — later assessment work has nowhere safe to land.

**Approach:** Seed the approved empty monorepo layout, add a Python 3.13 CLI that only prints help, document the AD-7 dependency rule, and add CI that installs, runs a unit-test placeholder, and fails on AD-17 isolation violations.

## Boundaries & Constraints

**Always:**
- Keep Story 1.1 Compose: only `control-api`, `worker`, `postgres`; host `5434:5432`; `CRM_BASE_URL` default `http://localhost:3000`.
- Python baseline is 3.13. `acquisition --help` works. No `assess` subcommand.
- Empty package directories satisfy the seed. `services/discovery/` and `connectors/chile/` stay empty stubs.
- CI isolation guard fails if Compose or infra scripts reference Auda_Systems3, `compliance-*`, host ports `5432`/`5433`/`6379`, or start Twenty/Redis in this repo.
- Documented dependency rule: never `agents → connectors` or `domain → provider SDKs`.

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- Adding Assessment/Company models or Campaign YAML.

**Never:**
- Redo Story 1.1 or change Docker-to-Twenty networking; leave `CRM_BASE_URL` as a host pointer.
- Create Assessment or Company schema; implement Chilean connectors; add a Campaign loader or `assess`.
- Start Twenty or Redis; bind host ports `5432`, `5433`, or `6379`.
- Touch Auda_Systems3 / `compliance-*` / `Documents/Auda_Systems3/docker-compose.local.yml`.
- Import connectors from agents, or provider SDKs from `packages/domain`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| CLI help | `acquisition --help` after install | Exit 0; help text; no `assess` subcommand | Uninstalled → command not found |
| Unit CI | PR workflow | Install + unit-test placeholder succeeds | Fail on install or test error |
| Isolation clean | Current 1.1 Compose/infra | Guard job succeeds | N/A |
| Isolation violate | Compose/infra mentions Auda_Systems3, `compliance-*`, host `5432`/`5433`/`6379`, or starts Twenty/Redis | Guard fails the build | Fail closed |

</frozen-after-approval>

## Code Map

**Read-only:**
- `_bmad-output/planning-artifacts/epics.md:304-324` — Story 1.2 ACs
- `ARCHITECTURE-SPINE.md:94` (AD-7 rule), `:249-253` (AD-10 empty discovery/chile), `:279-283` (AD-15), `:291-302` (AD-17), `:332` (Python 3.13), `:344-376` (seed tree; no agent subpackages or `auda-chile/` YAML)
- `docs/adr/ADR-023-local-docker-reuse-twenty.md:13-32` — external Twenty; no Redis; forbidden ports
- `docs/adr/ADR-020-cursor-cli.md` — CLI-first operator interface
- `spec-1-1-start-the-isolated-local-platform.md` — done; do not redo

**Reuse (do not rewrite):**
- `infra/docker/docker-compose.yml:1-48` — three services; `5434:5432`; `CRM_BASE_URL` host default
- `tests/infra/test_compose_isolation.py:19-42` and `:124-181` — existing AD-17 guard; wire into CI
- `apps/control-api/`, `apps/worker/`, `docs/adapters/twenty.md` — 1.1 stubs + Twenty pin

**Create:**
- Empty seed dirs (`.gitkeep`): `apps/reviewer-web/`, `agents/`, `services/{assessment,scoring,crm-sync,discovery,policy}/`, `connectors/{chile,web,crm/twenty,email/gmail}/`, `packages/{agent-sdk,domain,events,ai-gateway,observability}/`, `configs/campaigns/`
- Root `pyproject.toml` — `requires-python = ">=3.13"`; console script `acquisition`; CLI help only
- `docs/architecture/dependency-rules.md` — AD-7 rule
- `tests/unit/` — CLI help / no-assess placeholder
- `.github/workflows/ci.yml` — Python 3.13 install + unit tests + isolation guard

**Do not create:** Assessment/Company schema, Campaign YAML, Chilean connector code, `assess`, Compose/Twenty networking changes. Leave `apps/control-api/`, `apps/worker/`, `infra/docker/`, `tests/infra/`. Ignore stale `docs/examples/repository-structure.md` (`admin-web`).

## Tasks & Acceptance

**Execution:**
- [x] listed seed directories -- create empty placeholders; `reviewer-web` is a placeholder; discovery/chile stay empty -- AD-15 / AD-10
- [x] `pyproject.toml` + CLI module -- Python 3.13; `acquisition --help`; no `assess` -- ADR-020
- [x] `docs/architecture/dependency-rules.md` -- never agents→connectors or domain→provider SDKs -- AD-7
- [x] `tests/unit/` -- cover CLI help / no-assess matrix row -- unit-test placeholder
- [x] `.github/workflows/ci.yml` -- install + unit placeholder + run `tests/infra/test_compose_isolation.py` -- AD-17
- [x] `infra/docker/docker-compose.yml` -- leave `CRM_BASE_URL` and topology unchanged -- Story 1.1 contract

**Acceptance Criteria:**
- Given Story 1.1’s `infra/docker/`, when I inspect the repository root, then the AD-15 structural seed exists (empty dirs enough), Python is 3.13, `acquisition --help` runs, there is no `assess` subcommand, there is no Assessment/Company schema, and `services/discovery/` plus `connectors/chile/` remain empty stubs.
- Given a pull request, when CI runs, then install + unit-test placeholder succeeds, and the isolation guard fails the build if Compose or infra scripts reference Auda_Systems3, `compliance-*`, host ports `5432`/`5433`/`6379`, or start Twenty/Redis in this repo.
- Given the repo docs, when I read the dependency rule, then it states never `agents → connectors` or `domain → provider SDKs`.

## Design Notes

Reuse `tests/infra/test_compose_isolation.py` as the CI isolation guard. Seed only the Story 1.2 AC directories — not spine agent subpackages or `configs/campaigns/auda-chile/` (Story 1.3). Root console script `acquisition` so later stories can share ApplicationService with `apps/control-api`. Keep `CRM_BASE_URL=http://localhost:3000` as a host pointer.

## Verification

**Commands:**
- editable install with test extras, then `acquisition --help` -- expected: exit 0; no `assess`
- `python3 -m pytest tests/unit tests/infra/test_compose_isolation.py` -- expected: pass
- search `infra/docker` for Auda_Systems3, `compliance-`, `5433`, `6379` -- expected: no matches; `5432` only as container side of `5434:5432`

**Manual checks:**
- Seed dirs exist; discovery/chile have no implementations; Compose still has exactly three services and `CRM_BASE_URL` default `http://localhost:3000`.

## Suggested Review Order

**CLI baseline**

- Root console script is the operator entry; help only, no `assess`.
  [`pyproject.toml:15`](../../pyproject.toml#L15)

- Python 3.13 is the install floor for this package and CI.
  [`pyproject.toml:8`](../../pyproject.toml#L8)

- Argparse CLI prints help and rejects unknown tokens such as `assess`.
  [`cli.py:8`](../../src/acquisition/cli.py#L8)

**Dependency rule**

- Documented AD-7 ban: never agents→connectors or domain→provider SDKs.
  [`dependency-rules.md:15`](../../docs/architecture/dependency-rules.md#L15)

**CI isolation**

- After install, CI must invoke `acquisition --help` so the script cannot vanish silently.
  [`ci.yml:17`](../../.github/workflows/ci.yml#L17)

- Isolation job reuses the Story 1.1 Compose guard; it fails on Auda/Twenty/Redis/forbidden ports.
  [`ci.yml:21`](../../.github/workflows/ci.yml#L21)

**Tests and hygiene**

- Unit placeholder pins help, no subcommands, and the installed binary.
  [`test_cli.py:16`](../../tests/unit/test_cli.py#L16)

- Installed-binary check prefers the venv sibling and fails if missing.
  [`test_cli.py:49`](../../tests/unit/test_cli.py#L49)

- Ignore venv, egg-info, and pytest caches so the new package does not pollute the tree.
  [`.gitignore:1`](../../.gitignore#L1)
