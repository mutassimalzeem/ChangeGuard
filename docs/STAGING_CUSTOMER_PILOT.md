# Customer pilot staging runbook

## Deployment scope

Use a dedicated Compose project, database, Redis instance, S3 bucket and model project. Start with synthetic files and separate operator, contractor and reviewer sessions. The rehearsal below leaves synthetic records for verification. Customer participation requires permission to use the source documents, an authorized tenant owner and an independent reviewer.

The API and frontend bind to loopback on the Compose host. PostgreSQL, Redis and the object-storage console have no published port. The storage API has a loopback listener for a separate evidence origin. For remote access, terminate TLS at approved ingress, restrict it to the pilot group, and forward to the loopback listeners. Route the evidence origin to S3 using the original Host, request path, and query string so SigV4 remains valid. Expose only signed object retrieval under the evidence bucket path. Disable caching and query-string logging there. Apply HTTPS to all three browser-facing origins and use a dedicated evidence origin for untrusted uploaded files. Keep health detail endpoints operator-only at ingress.

## Release and migration

1. Review the [verification report](STAGING_CUSTOMER_PILOT_VERIFICATION.md), CI for the candidate revision and resolved image digests. Save the previous release's build artifacts, frontend API origin, and deployment settings. For an existing environment, schedule a write pause and drain processing before migration.
2. Copy [.env.staging.example](../.env.staging.example) to the ignored `.env.staging.local`. Use a private, access-restricted file or environment injection from a secret manager. Use distinct random values for the storage operator and application accounts and generate at least 32 random bytes per password and JWT secret. Use hex for the database and Redis secrets because Compose puts them in DSNs. With an existing data volume, check the current database and storage credentials before starting. PostgreSQL startup settings initialize new volumes only.
3. Set `CHANGEGUARD_RELEASE` to the candidate identifier. Set `FRONTEND_URL` to the exact frontend origin and `NEXT_PUBLIC_API_BASE_URL` to the browser-facing API URL ending in `/api/v1`. The frontend bakes that URL into the JavaScript bundle. Set `OBJECT_STORAGE_PUBLIC_URL` to the separate evidence origin. Local rehearsals can use loopback HTTP. Keep SMTP and external delivery unconfigured. Inject an approved, budget-limited OpenAI credential for the live provider gate. Configure pricing only from validated rates.
4. Take a PostgreSQL custom-format backup after the write pause, verify its SHA-256 and restore it to an isolated clone. Preserve the object-store snapshot or recoverable versions at the same cutoff. Capture the pre-deploy revision and migration head. For a new deployment, there is no prior dataset to back up. Use the [backup and restore procedures](../DEPLOYMENT_CHECKLIST.md#6-database-backup--disaster-recovery-procedures).
5. From the repository root, validate Compose without printing interpolated secrets. Start the stack and check both one-time jobs. `migrate` applies 0019 before the API starts. `storage-init` creates the private bucket, attaches the bucket-scoped application policy and keeps the root credentials outside the API, worker and beat. If replacing an existing MinIO deployment, use a freshly initialized staging volume or rehearse the Silo image change with a separate copy of the old volume first.

   ```powershell
   $stage = @('--env-file', '.env.staging.local', '-f', 'docker-compose.staging.yml', '-p', 'changeguard-pilot-staging')
   docker compose @stage config --quiet
   docker compose @stage up -d --build --wait --wait-timeout 180
   docker compose @stage ps -a
   docker compose @stage exec -T api alembic current
   docker compose @stage exec -T api alembic heads
   docker compose @stage exec -T postgres psql -U changeguard -d changeguard -tAc "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
   ```

6. Confirm PostgreSQL, Redis, S3, API, worker, beat and frontend are healthy. Both initialization jobs must have exited 0 and current/head must show one revision, `0019_customer_pilot`. Strict API readiness includes broker connectivity. Confirm active worker registration separately and watch a scheduled recovery task complete on the worker.

## Smoke test

Run the script on the Compose host with the backend Python environment active. It creates a synthetic pilot tenant and project plus a separate tenant for access checks. It uses temporary passwords and real HTTP sessions, generates its source ZIP in memory, and retains the synthetic records for audit. Secrets, invitation codes, signed queries, document bodies and raw provider errors stay out of its output. The live provider checks return a blocked result without an approved credential and the script exits nonzero for failed or blocked checks.

```powershell
python backend/scripts/staging_pilot_smoke.py --env-file .env.staging.local --project changeguard-pilot-staging --api-url https://api.pilot.example.com/api/v1 --frontend-url https://pilot.example.com --storage-url https://evidence.pilot.example.com --report .tmp/staging-smoke.json
```

Use `--exercise-restart --exercise-outages` on an isolated synthetic stack. These switches restart the worker and stop and restore Redis and object storage. The broker recovery check can take about six minutes after the outage upload. A provider timeout and HTTP 503 are tested inside a disposable process against a loopback endpoint. Live provider connectivity and live worker processing have separate results.

## Manual verification checklist

- [ ] Confirm CI, exact release, signed-off staging origin, backup restore and a single current migration head. Verify API and frontend through approved ingress from an operator device.
- [ ] Use approved account provisioning for the contractor and independent reviewer. Confirm they can sign in to the intended tenant, and their session lacks project access before the grant. Operator issues one 48-hour code and transfers it through the approved private channel. Contractor pastes it in the signed-in app. Confirm the project opens and the separate reviewer has the intended role and membership.
- [ ] Import a small ZIP with a daily report, RFI, drawing and photo. Review per-file receipts, terminal states and quarantined files. Reimport and check 409s with the original bytes unchanged. Confirm a download resolves through the evidence origin and matches the source file. Browser closure should leave worker processing active.
- [ ] Open the project timeline and Review Queue as the contractor. Verify the daily report delay finding is attached to its source page and exact quotation. Inspect the original and confirm a restricted or deleted source removes access to the derived evidence when viewed by another member. Repeat a derived detail request with another tenant's token.
- [ ] Convert an eligible finding to a draft. Confirm cost and schedule start unknown. Enter human quantity and rate, schedule impact (zero is a valid explicit input), confirmation and submission reason. Try submitting before completing each required input. Verify a second authorized user approves one order and rejects a separate order with reasons. Inspect history in both sessions and confirm self-decisions fail.
- [ ] As the contractor, submit weekly feedback and verify the receipt and idempotent retry. As owner, check weekly progress and final reports and compare CSV/PDF with JSON for the same cutoff. Confirm a non-audit role cannot export, feedback comments remain private, and unknown savings stay unmeasured.
- [ ] Match API write request IDs to documented worker processing audit events. Record actor, tenant, project, action and trace ID where present. Record only sanitized evidence in the deployment report.
- [ ] Have the authorized pilot operator attest the browser walkthrough and separately record any contractor outcome measurements and baselines.

## Failure-path checklist

| Exercise | Expected result |
| --- | --- |
| Expiry, wrong recipient, replacement and reuse | One unexpired code for its authenticated account redeems once. Rejections are generic 404s. The smoke script backdates only its one synthetic pending grant. |
| Membership removal or deactivation | Existing session immediately loses project, report and document access and an outstanding grant cannot reactivate the member. Previously signed object URLs remain usable until their expiry. |
| Unsafe archive, corrupt file, duplicate bytes | Invalid archive is rejected before persistence. Supported names with invalid contents are quarantined and unavailable for download. Existing originals are immutable and duplicate bytes in the same project produce conflicts. |
| Redis disconnected during upload | Liveness stays 200, strict readiness returns 503 and the original remains stored with a durable queued row. After Redis returns, beat republishes stale queue rows and the worker finishes or reaches an attributable failure state. |
| S3 disconnected during upload | Strict readiness returns 503. Storage failure returns a per-file 503 and a failed registry row with no signed download. Confirm the current operator recovery procedure before a customer retry. |
| Worker restart and broker replay | Compare IDs of documents, project events, risks, orders and audits before and after replay. Processing a completed or terminal record again leaves its prior effects intact. Inspect stalled running stages after lease recovery separately. |
| Provider timeout or HTTP 503 | Confirm timeout and bounded retry at the gateway, a sanitized failure, and one stage checkpoint per attempt. Keep observations from a controlled fault endpoint distinct from live provider results. |
| Invalid, missing or revoked provider credential | Operations depending on structured extraction or embeddings stop visibly with a durable failure and retain originals. No downstream risk or draft is inferred from missing evidence. |
| Approval and reporting permissions | Self-decision, unsupported evidence, missing human values and unauthorized exports are denied. The second reviewer must still have project access when deciding. |

## Security checklist

- [ ] Configure TLS, pilot-only ingress, fresh scoped credentials, non-root application containers and debug/demo login disabled. Keep SMTP unset. Verify public reachability is limited to the selected frontend/API and signed evidence access from the approved pilot network.
- [ ] Inspect bucket policy and unsigned access. Keep original storage private, redact signed query strings, confirm no-store on credentials and export/download responses, and confirm restore/retention procedures match the data agreement.
- [ ] Scan approved private logs for the synthetic invitation values in memory. Confirm request and worker audit records carry scoped identifiers and exclude authorization values, provider bodies and original document content.
- [ ] Check immediate cross-tenant, member-revocation and source-restriction behavior with existing tokens. Confirm permission evaluation uses the current database state.
- [ ] Confirm separate human submitter and reviewer, reasons and workflow audit events. Keep results in the authorized distribution group. Record measured outcomes and denominators with period and provenance.

## Rollback

1. Pause new traffic, grant issuance and uploads. Preserve current database and object-store state and record queue depth and pending approvals. Gracefully drain the worker and stop beat before switching releases.
2. Restore routing to the previous approved API, frontend, worker and beat images as a matched set. Start the previous release through its own Compose configuration or an explicit application-service update. Keep migration 0019 applied because it adds tables and triggers. Bring the previous workers up with the appropriate queue routes and verify access, strict readiness and one recovery scheduler before restoring ingress.
3. For a required schema rollback, rehearse on a restored clone using the candidate migration image. Check current revision, schema/object counts and triggers, run `alembic downgrade 0018_review_workspace`, confirm the previous app works and re-upgrade to `0019_customer_pilot`. The downgrade drops invitations and feedback. Existing project memberships, project records and retained object bytes remain, and prior pilot audit events persist without 0019's pilot immutability trigger until re-upgrade. Control access to the database and preserve the backup through the retention decision.
4. If recovery requires a live database restore, use the verified backup with explicit approval for the selected target and record any gap since the snapshot. Reconcile object versions, queue items and scopes before resuming. Verify approved participants and outstanding invitations again.

## Known limitations

- This Compose stack uses single-node PostgreSQL, Redis and S3. It needs a secured host, encrypted disks and backups, approved TLS ingress and operator-only Docker access. The bundled PostgreSQL service uses its bootstrap owner for the application. A managed staging installation should use separate migration and runtime roles with the required privileges.
- The project ZIP and registry use same-project checksum deduplication. A storage-write failure leaves a failed registry record that can block retry of the identical bytes. Use the approved operator recovery process.
- The API stops issuing new signed links as soon as access is revoked. Existing signed object URLs remain usable for up to the current one-hour TTL.
- Weekly and final reports reflect current source visibility and include self-reported survey inputs. Re-exported values can change after access changes. Missing evidence, unpriced usage and unknown savings remain visible as coverage gaps.
- A local fault result establishes gateway behavior for the injected responses. Live provider availability, organization-specific model access, remote ingress and a real contractor's experience require separate evidence.
