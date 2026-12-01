# Hosted AWS pilot acceptance report

**Disposition:** NOT ACCEPTED — hosted acceptance was not executed.
**Report date:** 2026-12-01 (Asia/Dhaka)
**Candidate worktree:** `feat/customer-pilot`, `90b60bec` (`origin/main` locally resolved to `4803106`)
**Environment:** No AWS deployment account or hosted pilot endpoint was available to this session.

This report separates repository/static evidence and the earlier local synthetic rehearsal from the required live AWS and contractor acceptance. A local or fixture result does not satisfy a hosted check. No customer savings or live provider result is claimed.

## Execution boundary and evidence

- `aws` and `cfn-lint` are not installed; AWS credential/config files were not present in the checked user profile and no AWS-related environment variable names were present.
- `docker info` could not reach the Docker Engine named pipe. There is no local hosted rehearsal stack available from this session.
- GitHub CLI is not installed. `git ls-remote` and a direct GitHub API request were denied by the session's network restrictions, so current open/closed PR state and remote branch freshness could not be refreshed. The prior local report dated 2026-11-25 recorded 33 closed PRs and zero open PRs; that is historical only.
- The `feat/customer-pilot` worktree has uncommitted deployment, application, test, and documentation changes. These changes are not a reviewed/released candidate and must not be treated as deployable evidence.
- The CloudFormation file parsed as JSON locally and its parameter/resource/output inventory was inspected. This is syntax/inventory evidence only; AWS CloudFormation validation and `cfn-lint` were not run in this session. The 2026-11-25 verification report records an earlier `cfn-lint` pass for `us-east-1`; it has not been reproduced against a clean released candidate here.
- `docs/STAGING_CUSTOMER_PILOT_VERIFICATION.md` records local synthetic Compose results. Its pending items include AWS resource creation, public DNS/TLS, live OpenAI calls, hosted backup/restore, alarm delivery, and a real contractor.

## Hosted acceptance results

| # | Acceptance requirement | Result | Evidence needed to close |
|---:|---|---|---|
| 1 | Validate CloudFormation and deployment parameters | **Partial — local JSON parse and parameter inventory only.** AWS validation and `cfn-lint` not run here. | Run `cfn-lint -r us-east-1 deploy/aws/cloudformation.json` and `aws cloudformation validate-template` in the approved release environment; verify each supplied value against the account, region, VPC, subnet, hosted zone, SNS topic, domain and quota. |
| 2 | Deploy non-production AWS stack | **Blocked — not run.** | Approved AWS account/role, region, parameter values, spend approval, and clean reviewed release with immutable image digests. |
| 3 | Route 53 DNS resolution | **Blocked — no hosted domain/stack.** | Resolve the configured hostname from an external resolver and record the resulting ALB target and time. |
| 4 | ACM issuance and HTTPS | **Blocked — no hosted certificate/endpoint.** | ACM `ISSUED`, hostname match, trusted certificate chain, HTTP redirect, HTTPS API and frontend checks. |
| 5 | ALB target health | **Blocked — no ALB.** | Target group healthy and listener/host routing verified. |
| 6 | API, worker, beat/recovery, PostgreSQL/pgvector, Redis | **Blocked — no hosted EC2 stack.** | SSM host inspection, strict API readiness, worker ping, beat recovery task, database extension/version and Redis authenticated connectivity. |
| 7 | Private S3 upload, signed download, delete, unauthorized denial | **Blocked — no hosted bucket.** | Synthetic object lifecycle, unsigned denial, scoped IAM denial, signed browser download and version recovery evidence. |
| 8 | SSM secret retrieval and log secrecy | **Blocked — no SSM parameter/host.** | SecureString retrieval through instance role; verify mode-0600 ephemeral file handling and scan restricted logs for secret canaries without printing them. |
| 9 | Scrubbed Sentry tracing | **Blocked — no hosted Sentry transaction.** | Synthetic request trace with correlation IDs; inspect payload and prove bodies, headers, task arguments, queries, signed links and locals are absent. |
| 10 | All eight CloudWatch alarm classes | **Blocked — no hosted metrics/alarms.** | Trigger or safely inject API, worker, DB, Redis, object storage, provider, error-rate and latency conditions; confirm alarm state and recovery. |
| 11 | Alert delivery | **Blocked — no approved SNS destination.** | Confirm delivery to an authorized operations destination with no external email configured. |
| 12 | Scheduled backup and restore | **Blocked — no hosted backup.** | Run scheduled backup, verify checksum and restore into isolated pgvector service; record migration head, pilot tables, duration and backup key. |
| 13 | Live OpenAI LLM call | **Blocked — no approved provider credential.** | Bounded synthetic call using approved model/key; record masked request reference, model, latency, usage and provider-console evidence. |
| 14 | Live embedding call | **Blocked — no approved provider credential.** | Verify the configured 1,536-dimension embedding response through the gateway and persist no secret or raw input in the report. |
| 15 | Live OCR call/adapter | **Blocked — no hosted OCR run.** | Process synthetic marker plus an approved scanned sample through the deployed Tesseract adapter; record extracted marker and failure behavior. |
| 16 | Real Celery delivery and processing | **Blocked — no hosted worker.** | Upload synthetic files and correlate API request IDs through Redis, Celery worker stages, beat recovery and terminal per-file statuses. |
| 17 | Contractor tenant and account | **Blocked — no authorized participant.** | Provision intended tenant owner, contractor and separate reviewer through the SSM-only helper; verify role and tenant scopes. |
| 18 | 48-hour single-use invitation | **Blocked — no hosted issuance.** | Issue recipient-bound invitation; record digest/audit reference and expiry without recording or logging the code. |
| 19 | Redeem and verify project membership | **Blocked — no hosted redemption.** | Redeem once as intended recipient; verify membership and immediate authorization behavior using current sessions. |
| 20 | Upload real/anonymized project ZIP | **Blocked — no approved customer sample.** | Obtain data authorization; upload a small sample through HTTPS and retain provenance under the pilot data agreement. |
| 21 | Per-file processing and failure handling | **Blocked — no hosted processing.** | Check each file's receipt/status; exercise corrupt, unsafe, duplicate and provider-failure cases using synthetic inputs. |
| 22 | Evidence-backed risk creation | **Blocked — no hosted customer evidence.** | Verify risk source page/snippet and exact evidence linkage; preserve insufficient-evidence outcomes. |
| 23 | Review Queue and evidence inspection | **Blocked — no contractor session.** | Verify contractor visibility, source inspection, cross-tenant denial and current evidence visibility rules. |
| 24 | Change-order draft conversion | **Blocked — no hosted workflow.** | Convert eligible risk; confirm evidence linkage and initially unknown cost/schedule. |
| 25 | Human cost/schedule entry and submission | **Blocked — no hosted workflow.** | Contractor enters and confirms cost and schedule with a reason; test submission denial while required inputs are missing. |
| 26 | Independent approval and rejection | **Blocked — no hosted reviewer.** | Separate reviewer approves one and rejects one with reasons; submitter self-decision remains denied. |
| 27 | Feedback submission | **Blocked — no contractor feedback.** | Submit authorized weekly response, verify receipt/idempotency and protect feedback visibility. |
| 28 | Weekly/final reports and export | **Blocked — no hosted report data.** | Verify JSON/CSV/PDF agreement, role restrictions, source visibility, denominators and unknown savings. |
| 29 | Expiry, reuse, replacement invalidation and membership revocation | **Blocked — no hosted lifecycle run.** | Use synthetic grants; verify expired/wrong-recipient/replayed/replaced grants fail, revocation removes access, and document signed-link TTL separately. |
| 30 | API/worker audit correlation | **Blocked — no hosted audit stream.** | Correlate request, actor, tenant, project, document, stage and worker audit records without raw content or credentials. |
| 31 | Worker restart idempotency | **Blocked — no hosted restart.** | Snapshot document/event/risk/order/audit IDs, restart worker and replay; prove no duplicate records or side effects. |
| 32 | Record all results in hosted report | **Partial — this report records current blockers, not passing acceptance.** | Update this matrix with timestamped hosted evidence references after each run; acceptance remains NOT ACCEPTED until required gates pass. |

## Preconditions to resume

1. Provide an approved AWS role/account in `us-east-1`, an authorized operator session, a same-account public Route 53 zone, two public subnets in distinct AZs, VPC ID, approved pilot hostname, and an approved SNS operations topic. Confirm spend, retention, document processing terms and a rollback owner.
2. Provide approved private ECR repositories and a reviewed candidate release. Resolve the uncommitted worktree state, refresh `origin/main` and current PR/CI state from a network-enabled release environment, and record source/image digests.
3. Create the scoped evidence IAM user credential and populate the SSM SecureString through an approved secret-entry workflow. Required JSON string keys: `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `LLM_API_KEY`, `SENTRY_DSN`. Use distinct random values; do not place them in parameters, shell history, logs, CI, or this report. The OpenAI key and Sentry project must be approved and budgeted.
4. Approve a real or anonymized ZIP, contractor/reviewer identities, private invitation-code transfer method, and pilot acceptance window. Never add invitation codes or raw customer document content to this report.

## Next execution

Follow [HOSTED_CUSTOMER_PILOT.md](HOSTED_CUSTOMER_PILOT.md) for CloudFormation parameters, deployment commands, release preparation, secret setup, smoke execution, alarms, backup/restore, customer workflow, rollback and incident response. Keep invitation issuance paused until infrastructure, security, provider, backup and alert checks pass. Record each completed result in this report using masked resource identifiers and private evidence references.
