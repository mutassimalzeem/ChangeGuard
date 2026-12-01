# ChangeGuard Pilot Deployment Checklist & Runbook

This document serves as the mandatory pre-flight verification checklist, operational runbook, and disaster recovery guide for deploying **ChangeGuard** to staging and pilot production environments.

> [!IMPORTANT]
> **Strict Deployment Gate**: Do not deploy to any environment until all CI pipeline checks and local automated verification suites (lint, type check, unit tests, integration tests, golden evaluation gates, and red-team security suites) have passed without errors.

---

## 1. Pre-Deployment Configuration & Secret Management

Ensure all production secrets are loaded from a secure secrets manager (e.g., AWS Secrets Manager, HashiCorp Vault, or environment injection) and **never** hardcoded or committed to version control.

### Mandatory Environment Variables

| Variable | Description | Validation Rule |
| :--- | :--- | :--- |
| `ENVIRONMENT` | Target environment (`staging` or `production`) | Must not be `development` |
| `DATABASE_URL` | PostgreSQL connection string with `asyncpg` | Must use non-default credentials and dedicated user |
| `JWT_SECRET` | Secret key for signing and verifying JWT tokens | Minimum 32 cryptographically random characters |
| `REDIS_URL` | Redis broker and cache connection string | Must include authentication (`redis://:password@host:port/0`) |
| `SENTRY_DSN` | Sentry error tracking endpoint | Valid URL starting with `https://` |
| `OBJECT_STORAGE_ENDPOINT` | Internal S3 endpoint in host:port form | Compose supplies `minio:9000` |
| `OBJECT_STORAGE_ACCESS_KEY` | Object storage access key ID | Scoped to the evidence bucket |
| `OBJECT_STORAGE_SECRET_KEY` | Object storage secret key | Separate from operator credentials |
| `OBJECT_STORAGE_BUCKET` | Dedicated bucket for ChangeGuard evidence | Private and covered by the staging encryption policy |
| `OBJECT_STORAGE_PUBLIC_URL` | Browser-facing origin for signed evidence downloads | HTTPS for hosted staging |
| `CELERY_WORKER_CONCURRENCY` | Maximum concurrent task processing threads | Integer between 1 and 64 (default: `4`) |
| `REQUEST_TIMEOUT_SECONDS` | API request timeout threshold before HTTP 504 | Integer between 1 and 300 (default: `60`) |

---

## 2. Infrastructure & Staging Deployment

### Staging Verification with Docker Compose

Use the [customer pilot staging runbook](docs/STAGING_CUSTOMER_PILOT.md) when deploying
`docker-compose.staging.yml`. It covers secret injection, ingress, migration jobs and
the service and workflow smoke tests.

1. **Verify configuration and environment variable substitutions:**
   ```bash
   docker compose --env-file .env.staging.local -p changeguard-pilot-staging -f docker-compose.staging.yml config --quiet
   ```

2. **Boot staging environment:**
   ```bash
   docker compose --env-file .env.staging.local -p changeguard-pilot-staging -f docker-compose.staging.yml up -d --build --wait
   ```

3. **Verify container runtime statuses:**
   ```bash
   docker compose --env-file .env.staging.local -p changeguard-pilot-staging -f docker-compose.staging.yml ps -a
   ```
   *Confirm PostgreSQL, Redis, object storage, API, worker, beat and frontend report `healthy`. The `storage-init` and `migrate` jobs should exit with code 0.*

4. **Verify container logs for startup errors:**
   ```bash
   docker compose --env-file .env.staging.local -p changeguard-pilot-staging -f docker-compose.staging.yml logs --tail 100 api worker beat
   ```

---

## 3. Database Migration & Schema Verification

Database migrations must run before traffic reaches newly deployed application containers.

1. **Check schema migrations.** The staging Compose `migrate` job applies `0019_customer_pilot`
   before API startup. In a running API container, verify the applied and bundled revisions.
   ```bash
   alembic current
   alembic heads
   ```

2. **Confirm pgvector extension and table migration status:**
   ```sql
   SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';
   SELECT version_num FROM alembic_version;
   ```

---

## 4. Health Checks & Readiness Probes

ChangeGuard provides fine-grained, dependency-specific health endpoints under `/api/v1/health/` and root `/health/`.

### Health Endpoints Reference

| Endpoint | Target Component | Success Criteria |
| :--- | :--- | :--- |
| `GET /health/live` | API Process Liveness | HTTP 200 `{"status": "alive"}` |
| `GET /api/v1/health/db` | PostgreSQL (`asyncpg` probe) | HTTP 200 with `status: healthy` and `database: connected` |
| `GET /api/v1/health/redis` | Redis cache ping | HTTP 200 with `status: healthy` and `redis: connected` |
| `GET /api/v1/health/storage` | S3 HeadBucket probe | HTTP 200 with `status: healthy` and `storage: connected` |
| `GET /api/v1/health/worker` | Celery worker inspect ping | HTTP 200 with `worker: active` and a nonempty `active_workers` |
| `GET /api/v1/health/ready?strict=true` | Full Aggregated Readiness | HTTP 200 `{"status": "ready"}` with all sub-checks healthy |

### Worker Container Internal Health Probe

Staging uses a targeted Celery inspect ping to verify an active worker. The generic probe below
can succeed with broker connectivity alone.
```bash
python -m app.core.worker_health
```

---

## 5. Error Tracking & Observability Verification

1. **Sentry Error Tracking Hook:**
   - ChangeGuard initializes Sentry in `app/core/sentry.py` on startup if `SENTRY_DSN` is configured.
   - Sentry hook automatically scrubs Authorization headers, cookies, passwords, and tokens from error payloads.
   - Celery `task_failure` signals are intercepted and forwarded with full task metadata.
   - If Sentry is disabled or unreachable, errors fall back to local structured JSON logging without crashing.

2. **Test Error Capture:**
   - Trigger a controlled test exception or verify initialization in startup logs:
     ```json
     {"action": "sentry_initialized", "environment": "staging", "traces_sample_rate": 0.1}
     ```

---

## 6. Database Backup & Disaster Recovery Procedures

ChangeGuard includes automated PostgreSQL backup and restore scripts supporting custom directory formats, SHA-256 integrity verification, and metadata manifests.

### Automated Database Backup

- **Linux / macOS (Bash):**
  ```bash
  # Execute backup with default 14-day retention pruning:
  ./scripts/backup_db.sh

  # Or specify target output directory:
  ./scripts/backup_db.sh /var/backups/changeguard
  ```

- **Windows (PowerShell):**
  ```powershell
  .\scripts\backup_db.ps1 -BackupDir "C:\backups\changeguard" -RetentionDays 14
  ```

- **Output Artifacts:**
  1. `changeguard_backup_<timestamp>.dump` (PostgreSQL custom compressed format `-Fc`)
  2. `changeguard_backup_<timestamp>.dump.sha256` (SHA-256 cryptographic checksum)
  3. `changeguard_backup_<timestamp>.meta.json` (Manifest with host, database, user, size, and timestamp)

### Database Restore Procedure

> [!CAUTION]
> Restoring a database overwrites existing data. The restore script requires an explicit `--confirm` flag and verifies the SHA-256 checksum prior to execution.

1. **Execute restore with checksum verification:**
   ```bash
   ./scripts/restore_db.sh --file /var/backups/changeguard/changeguard_backup_<timestamp>.dump --confirm
   ```

2. **Windows PowerShell restore:**
   ```powershell
   .\scripts\restore_db.ps1 -BackupFile "C:\backups\changeguard\changeguard_backup_<timestamp>.dump" -Confirm
   ```

3. **Post-restore validation:**
   - The script outputs the restored table counts automatically.
   - Run the readiness probe:
     ```bash
     curl -f http://localhost:8000/api/v1/health/ready?strict=true
     ```

---

## 7. Graceful Shutdown & Worker Lifecycle

ChangeGuard enforces graceful termination to prevent truncated in-flight requests and orphaned Celery tasks:

1. **FastAPI Web Server:**
   - Lifespan context manager (`app/main.py`) handles `SIGTERM`/`SIGINT`.
   - Flushes pending Sentry events (`flush_sentry(timeout=5.0)`).
   - Closes database connection pools gracefully (`close_db()`).
   - Uvicorn timeout graceful shutdown configured to `30s`.

2. **Celery Background Worker:**
   - Workers hook into `worker_shutting_down` and `worker_shutdown` signals (`app/core/celery_app.py`).
   - Active tasks are allowed up to the graceful shutdown window to complete or cleanly retry before termination.

---

## 8. Rollback Plan

For `0019_customer_pilot`, follow the [customer pilot rollback plan](docs/STAGING_CUSTOMER_PILOT.md#rollback).
Keep the expanded schema during an application rollback. Rehearse a downgrade on a database clone.

In the event of an unrecoverable failure during deployment:

1. **Revert Routing / DNS:**
   - Direct ingress traffic back to the previous stable container image or blue/green cluster.

2. **Confirm schema compatibility.** Leave additive migrations in place during an application
   rollback. For an incompatible revision, use its reviewed downgrade or restore plan after
   rehearsing it on an isolated clone.

3. **Restart Workers with Previous Image:**
   ```bash
   # Use the previous release's deployment configuration and release tag.
   docker compose --env-file .env.staging.local -p changeguard-pilot-staging -f docker-compose.staging.yml up -d --no-deps --no-build api worker beat frontend
   ```

---

## 9. Pilot Onboarding Sign-off Matrix

Before handing over the environment to pilot users, verify and sign off on each item:

- [ ] **CI Pipeline Passed**: All 7 CI jobs (`lint`, `typecheck`, `unit-tests`, `integration-tests`, `golden-evaluation`, `security-tests`, `docker-build`) green on main branch.
- [ ] **Golden Evaluation Gates Passed**: 100% classification accuracy, 100% field extraction accuracy, 100% citation coverage, 0 unsupported claims.
- [ ] **Red-Team Security Tests Passed**: All prompt injection and document integrity attack vectors rejected.
- [ ] **Non-Root Containers Verified**: Containers run as non-root `appuser` (backend UID 10001) and `nextjs` (frontend UID 10001).
- [ ] **Staging Readiness Probe**: `GET /api/v1/health/ready?strict=true` returns HTTP 200 with all dependencies healthy.
- [ ] **Sentry Error Reporting**: Test exception captured and verified in Sentry dashboard with scrubbed credentials.
- [ ] **Backup Script Scheduled**: Cron job / scheduled task configured to execute `backup_db.sh` daily with automated retention pruning.
- [ ] **Pilot Admins Provisioned**: Owner and Admin tenant accounts created with strong credentials and verified login.

## Operational review workspace verification

1. Back up the database. Deploy the backend with `alembic upgrade head` and check `alembic current` shows `0018_review_workspace`. Serve the matching frontend bundle. For a frontend rollback, the existing project review-queue list remains available.
2. Set `REVIEW_HIGH_VALUE_THRESHOLDS` to an approved JSON currency map in the API environment only when the business has specified thresholds. For a staging boundary test, `{"EUR":"1000.00"}` flags an existing EUR 1,000 change. Restart the API after configuration changes and verify an unconfigured currency stays out.
3. Sign in as a project manager. Open Review Queue, select an assigned project, filter by type and date, change sort order, and inspect source page and quotation. Open the original, then close the dialog using the keyboard. Confirm a viewer cannot access the queue.
4. Assign a reviewer, add a note to two items, request evidence and inspect the history. Verify an unsupported risk cannot be accepted. Convert a supported risk, open the draft and find the original under Converted to change order. Retry the original command key and verify one draft and one decision.
5. Have a second eligible manager decide a submitted change with a reason. Confirm the creator cannot self-approve. Restrict a source, refresh as a different project manager, and verify the item disappears and an old command is denied. Verify the immutable audit records and original document are retained.

## Customer pilot deployment

For internet-facing rollout, use the [AWS hosted pilot runbook](docs/HOSTED_CUSTOMER_PILOT.md).
For the local Docker incident and a clean restart, use the [Docker Desktop recovery runbook](docs/DOCKER_DESKTOP_RECOVERY.md).

Back up PostgreSQL, apply Alembic through `0019_customer_pilot`, confirm one current head, then deploy the matching API and frontend. Verify the recipient account and independent approver are active in the intended tenant. Run the invitation, revocation, survey, report and export checks in [the staging walkthrough](docs/CONTROLLED_PILOT.md) before distributing a customer code. For an application rollback retain the additive schema and feedback. A schema downgrade drops collected invitations and surveys and requires a verified backup and retention decision.
