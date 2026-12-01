# Customer pilot release candidate

**Branch:** `release/customer-pilot-v0.1.0-rc.1`

**Base fetched for this work:** `origin/main` at `480310630ceec768b33bbe2a7bdf47e98967b570`
**Status:** Review candidate; hosted acceptance is pending. This is not a deployment approval or release tag.

## Branch preparation and conflict resolution

The root worktree remains on `feat/daily-delay-draft-review` with unrelated local
edits. The source `.tmp/customer-pilot` worktree remains on `feat/customer-pilot`
with its original commits and uncommitted changes preserved. The release branch
was created in a separate worktree from the fetched `origin/main`; commits
`0a90f9d` and `90b60be` were cherry-picked as `9a84b35` and `b8e3bcf`. Both
applied without conflicts. The source diff was then copied by category; no source
worktree files were reset or discarded.

The 2026-11-25 verification report recorded 33 closed PRs and no open PRs; that
is historical. This candidate has since been pushed as PR #34. At the latest
check, PR #34 was open and mergeable, based on the recorded `origin/main`, and
all GitHub Actions checks passed for head `e1779718c7456008251a35e07045cd9262a354f5`.
Refresh `origin/main`, PR state and CI again before merge or deployment.

## Change classification and file inventory

| Class | Included changes |
|---|---|
| Customer pilot workflow | Commits `9a84b35` and `b8e3bcf`: migration `backend/alembic/versions/0019_customer_pilot.py`; pilot route, schema, model and policy in `backend/app/api/v1/routes/customer_pilot.py`, `backend/app/domain/schemas/customer_pilot.py`, `backend/app/domain/models/pilot.py`, `backend/app/policy/pilot_invitation.py`; frontend onboarding and survey in `frontend/src/app/pilot/page.tsx`, `frontend/src/components/customer-pilot.tsx`, `frontend/src/components/weekly-survey.ts`, `frontend/src/components/pilot-value-report.ts`; API resources, model exports and existing value-report changes; tests in `backend/tests/test_customer_pilot.py`, `backend/tests/test_pilot_integration.py`, `backend/tests/test_database_schema.py`, `frontend/src/test/customer-pilot.test.ts`, `frontend/src/test/pilot-value.test.ts`; corresponding PRD/architecture/design/security/test/decision/memory and controlled-pilot updates. |
| Hosted deployment | `.gitattributes`, `.env.staging.example`, `docker-compose.staging.yml`; `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/.dockerignore`; all files under `deploy/aws/` (`cloudformation.json`, `compose.yml`, `Caddyfile`, `pilot.sh`, `host_ops.py`, PostgreSQL role initialization, systemd units and timers, `pilot.env.example`); `backend/scripts/hosted_pilot_provision.py`, `backend/scripts/staging_pilot_ops.py`; backend storage URL, timeouts, S3 signer, logging, Celery and Sentry changes; frontend signup configuration. |
| Smoke and tests | `backend/scripts/staging_pilot_smoke.py`; changed tests `backend/tests/test_documents.py`, `backend/tests/test_object_storage.py`, `backend/tests/test_production_readiness.py`; new `backend/tests/test_host_ops.py` covers shell-safe secret materialization. |
| Dependency changes | Removed unused `unstructured` from `backend/pyproject.toml` and `backend/requirements.txt`; added `frontend/package-lock.json`; aligned `frontend/package.json` ESLint and TypeScript ESLint versions with the current plugin peer ranges. `frontend/Dockerfile` uses `npm ci` with that lockfile. |
| Documentation | `DEPLOYMENT_CHECKLIST.md`, `docs/CONTROLLED_PILOT.md`, `docs/STAGING_CUSTOMER_PILOT.md`, `docs/STAGING_CUSTOMER_PILOT_VERIFICATION.md`, `docs/HOSTED_CUSTOMER_PILOT.md`, `docs/HOSTED_ACCEPTANCE_REPORT.md`, this file, `MEMORY.md`, and the hosted acceptance section of `tasks/todo.md`. |
| Excluded and preserved | `docs/DOCKER_DESKTOP_RECOVERY.md` concerns recovery of this developer's local Docker Desktop/WSL host, not the customer release; it remains in the original source worktree and is excluded from this branch. Root-worktree daily-delay edits are also untouched. No credential files, invitation codes or customer datasets are included. |

### Exact candidate file inventory

The candidate includes the following changed or added files relative to the
fetched `origin/main` base. Files under `deploy/aws/` are listed individually
so reviewers can check the infrastructure and host configuration as a unit.

```text
.env.staging.example
.gitattributes
.github/workflows/ci.yml
ARCHITECTURE.md
DECISIONS.md
DEPLOYMENT_CHECKLIST.md
DESIGN.md
MEMORY.md
PRD.md
SECURITY.md
TEST_PLAN.md
backend/.dockerignore
backend/Dockerfile
backend/alembic/versions/0019_customer_pilot.py
backend/app/api/v1/router.py
backend/app/api/v1/routes/customer_pilot.py
backend/app/api/v1/routes/documents.py
backend/app/core/celery_app.py
backend/app/core/config.py
backend/app/core/logging.py
backend/app/core/request_logging.py
backend/app/core/sentry.py
backend/app/domain/models/__init__.py
backend/app/domain/models/pilot.py
backend/app/domain/schemas/customer_pilot.py
backend/app/domain/services/object_storage.py
backend/app/domain/services/pilot_value.py
backend/app/policy/pilot_invitation.py
backend/app/policy/scope.py
backend/pyproject.toml
backend/requirements.txt
backend/scripts/hosted_pilot_provision.py
backend/scripts/staging_pilot_ops.py
backend/scripts/staging_pilot_smoke.py
backend/tests/test_customer_pilot.py
backend/tests/test_daily_report_integration.py
backend/tests/test_database_schema.py
backend/tests/test_documents.py
backend/tests/test_host_ops.py
backend/tests/test_object_storage.py
backend/tests/test_production_readiness.py
deploy/aws/Caddyfile
deploy/aws/changeguard-backup.timer
deploy/aws/changeguard-monitor.timer
deploy/aws/changeguard-provider.timer
deploy/aws/changeguard-task@.service
deploy/aws/changeguard.service
deploy/aws/cloudformation.json
deploy/aws/compose.yml
deploy/aws/host_ops.py
deploy/aws/pilot.env.example
deploy/aws/pilot.sh
deploy/aws/postgres-roles.sh
docker-compose.staging.yml
docs/CONTROLLED_PILOT.md
docs/HOSTED_ACCEPTANCE_REPORT.md
docs/HOSTED_CUSTOMER_PILOT.md
docs/RELEASE_CANDIDATE.md
docs/STAGING_CUSTOMER_PILOT.md
docs/STAGING_CUSTOMER_PILOT_VERIFICATION.md
frontend/.dockerignore
frontend/Dockerfile
frontend/package-lock.json
frontend/package.json
frontend/src/app/login/page.tsx
frontend/src/app/pilot/page.tsx
frontend/src/components/customer-pilot.tsx
frontend/src/components/pilot-value-report.ts
frontend/src/components/weekly-survey.ts
frontend/src/lib/api/pilot.ts
frontend/src/test/customer-pilot.test.ts
frontend/src/test/pilot-value.test.ts
tasks/todo.md
```

The changes are classified above as workflow, hosted deployment, smoke/test,
dependency or documentation work. The source-only Docker recovery instructions
and unrelated daily-delay branch edits are excluded and remain in their source
worktrees; they were not deleted.

All included source changes map to the customer workflow, hosted runtime, smoke
coverage, tests, required dependencies or release documentation. No experimental
feature changes were identified. The source worktree remains the recovery copy
for the original uncommitted diff.

## Validation evidence

- Backend suite: **657 passed, 423 skipped**. Database-backed tests skip because
  `TEST_DATABASE_ADMIN_URL` is not configured; therefore the migration
  round-trip was not rerun in this session. The earlier local rehearsal report
  records a 0018 → 0019 → 0018 → 0019 round-trip; repeat it on a disposable
  database before merge.
- Backend Ruff: pass. CI initially resolved Sentry SDK 3.x from the open-ended
  dependency range, which broke initialization and typing; both manifests now
  constrain Sentry to `>=2,<3`. After the correction, all 136 `backend/app`
  files pass local mypy and all 8 production-readiness tests pass. A separate
  repository-wide mypy run reports one error in unchanged
  `backend/tests/fixtures/extraction/generate.py:74` (`Document.save(Path)` type
  mismatch); that file is unchanged from `origin/main`.
- Backend dependency declaration parity: 56 package names match between
  `pyproject.toml` and `requirements.txt`. `pip check`: pass. Python
  bytecode compilation: pass.
- Frontend lockfile install: `npm ci --ignore-scripts` pass on Node 24.21.0.
  Frontend tests: **22 passed**; lint: pass; typecheck: pass; production build:
  pass with the hosted API URL and self-registration disabled.
- npm full and production-only audits: **0 vulnerabilities** after updating
  `typescript-eslint` to 8.74.0.
- Hosted and staging Compose `config --quiet`: pass with synthetic values.
  CloudFormation JSON and structural-reference checks: pass for 14 parameters,
  37 resources and 9 outputs. `cfn-lint` and AWS CloudFormation validation were
  unavailable in this environment.
- Docker image builds and hosted smoke were not run because Docker Engine is
  unavailable. Hosted AWS acceptance remains not accepted; see
  `HOSTED_ACCEPTANCE_REPORT.md`.
- GitHub Actions for PR #34 at `e1779718c7456008251a35e07045cd9262a354f5`:
  lint, production Docker build, security/red-team, integration, type check,
  golden dataset gates and unit tests all passed. The first CI attempt failed
  because Sentry SDK 3.x was selected; after pinning `<3`, the replacement run
  passed. The PR remains subject to review and approval.

## Deployment prerequisites

- Refresh GitHub branch/PR/CI state, obtain review approval, and merge the
  approved candidate before deployment.
- Provide the approved non-production AWS account/role, `us-east-1` VPC and two
  public subnets in distinct AZs, public Route 53 zone, pilot hostname, SNS
  operations topic, private ECR repositories, quotas and spend approval.
- Build/test immutable API, frontend, pgvector, Redis and Caddy image digests.
  Put the runtime values only in the documented SSM SecureString; keep
  credentials out of shell history, CI, CloudFormation parameters and logs.
- Approve provider budget/Sentry project, retention and data-processing terms,
  contractor/reviewer participants, a small authorized or anonymized ZIP, and
  a private invitation-code transfer method.
- Complete every hosted gate in `HOSTED_ACCEPTANCE_REPORT.md` before issuing an
  invitation. Local rehearsal and fixture results are not hosted evidence.

## Rollback and known limitations

Follow the application rollback in `HOSTED_CUSTOMER_PILOT.md`: pause intake and
grants, preserve a verified backup and S3 versions, restore the previous paired
image digests while retaining migration 0019, and restore traffic only after
authorization, readiness and recovery checks. Rehearse any schema downgrade or
database restore on an isolated clone; downgrade 0019 drops invitation and
feedback data.

The pilot remains a single EC2 host with self-managed PostgreSQL and Redis; a
host/AZ failure takes the service offline. Existing signed object links can
remain valid for up to one hour after access revocation. Failed original-storage
registry rows can block retry of identical bytes. No customer savings have been
measured. The current npm lint plugins support ESLint through v9 while ESLint
9.39.5 is deprecated upstream; lint passes, but update the lint stack once the
plugins publish supported ESLint 10 peer ranges.

## Proposed release PR

**Title:** `feat: prepare ChangeGuard customer pilot release candidate`

**Description:**

This PR packages the existing contractor pilot workflow with the AWS deployment
tooling, smoke runner, security hardening, regression coverage and operator
documentation needed for a controlled pilot. It does not enable automatic email,
client notifications, approvals or financial calculations.

**Validation:** Backend 657 passed / 423 skipped (database-backed tests need a
disposable `TEST_DATABASE_ADMIN_URL`); frontend 22 passed, lint, typecheck and
production build passed; backend Ruff, targeted mypy, Python compilation,
  dependency parity, `pip check`, npm audits and Compose configuration passed.
CloudFormation JSON/structural checks passed. cfn-lint, AWS validation, Docker
image build and hosted smoke remain pending in an AWS/Docker-enabled CI runner.

**Deployment prerequisites and rollback:** See the sections above and
`HOSTED_CUSTOMER_PILOT.md`. A reviewed release, approved AWS account and spend,
SSM secrets, provider budget, alarm destination, backup restore, and authorized
contractor/reviewer are required.

**Hosted acceptance is pending.** No AWS resources were deployed, no live
provider call or real contractor workflow was verified, and no savings claim is
made. Do not tag `v0.1.0-rc.1` until the PR is reviewed and merged; keep the tag
and hosted deployment behind explicit release approval.
