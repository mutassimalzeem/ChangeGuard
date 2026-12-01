# Customer pilot deployment verification

**Date** 2026-11-25

**Disposition** Isolated synthetic rehearsal completed for the checks below. Customer staging sign-off remains pending.

**Scope** All seven services ran in the isolated Compose project. The dependency outage and positive model-fixture exercises used local API, worker and beat processes with the same PostgreSQL, Redis and S3 services while the Linux image was building. The no-provider and model-fixture runs used separate databases and broker namespaces. All application data in these runs was synthetic.

**Last host check** The Compose smoke run completed at 21:55 Dhaka time. A subsequent optional frontend rebuild stalled and its Dockerfile edit was reverted. After the build helper was stopped, the local API and frontend probes still timed out and the Docker engine returned HTTP 500 on a container listing. The last successful rehearsal results below remain the evidence for service behavior. Current availability requires host recovery. The Docker host also runs unrelated containers.

## Current state

The active checkout was `feat/daily-delay-draft-review` at `7e4a7d4` with unrelated changes. The clean `.tmp/customer-pilot` worktree was at `90b60be` on `feat/customer-pilot`, with `0a90f9d` implementing the customer participation release and `90b60be` recording its prior verification. Both commits were ahead of `origin/main` at `4803106`. Work for this rehearsal was prepared in that worktree.

GitHub listed 33 closed pull requests and zero open pull requests when checked. Merged PRs #25–26 covered deployment and security, #27–28 covered ZIP intake and metrics, #29–30 covered evidence resolution and draft conversion, #31–32 covered the Review Queue and its performance, and #33 connected the controlled pilot workflow and value reporting. [#25](https://github.com/mutassimalzeem/ChangeGuard/pull/25) · [#26](https://github.com/mutassimalzeem/ChangeGuard/pull/26) · [#27](https://github.com/mutassimalzeem/ChangeGuard/pull/27) · [#28](https://github.com/mutassimalzeem/ChangeGuard/pull/28) · [#29](https://github.com/mutassimalzeem/ChangeGuard/pull/29) · [#30](https://github.com/mutassimalzeem/ChangeGuard/pull/30) · [#31](https://github.com/mutassimalzeem/ChangeGuard/pull/31) · [#32](https://github.com/mutassimalzeem/ChangeGuard/pull/32) · [#33](https://github.com/mutassimalzeem/ChangeGuard/pull/33)

| Area | Already implemented |
| --- | --- |
| Intake | Authenticated tenant/project access, project ZIP limits, byte-level validation, immutable originals, checksum deduplication, per-file receipts and review/correction overlays |
| Processing | Durable Celery stage checkpoints, retry/dead-letter handling, beat recovery, Tesseract adapter, centralized gateway, embeddings, versioned evidence links and deterministic risk checks |
| Commercial review | Timeline, scoped Review Queue and evidence details, draft conversion, human cost and schedule inputs, independent reasoned decisions and audit history |
| Pilot participation | Migration 0019, recipient-bound 48-hour invitations stored as digests, transactional single-use redemption, membership revocation handling, weekly surveys, and progress/final JSON/CSV/PDF |
| Existing deployment | A staging manifest and security runbooks existed. The manifest supplied static fallback secrets, lacked a private-bucket initializer and migration startup gate, and used the wrong browser API variable for the frontend build. |

The product and data-flow contracts were checked against README.md, PRD.md, ARCHITECTURE.md, DESIGN.md, TEST_PLAN.md, SECURITY.md, DECISIONS.md and MEMORY.md. The deployment and assurance baseline came from DEPLOYMENT_CHECKLIST.md, SECURITY_AUDIT_REPORT.md and REPORT.md. The feature and verification boundaries came from CONTROLLED_PILOT.md, DAILY_REPORT_SLICE.md, REVIEW_QUEUE_PERFORMANCE.md, tasks/plan.md and tasks/todo.md. Prior fixture-based, benchmark and CI results in those files are historical evidence.

## Exact file map

| Files | Work |
| --- | --- |
| `docker-compose.staging.yml`, `.env.staging.example` | Staging secrets, private data-service ports, bucket initialization, migration gating, strict service probes and release tags |
| `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/.dockerignore` | Build-context allowlists and frontend build-time API origin, demo setting and supported Node runtime |
| `backend/requirements.txt`, `backend/pyproject.toml` | Remove the unused `unstructured` dependency and its large transitive downloads |
| `backend/app/core/config.py`, `backend/app/domain/services/object_storage.py`, `backend/app/api/v1/routes/documents.py` | Browser-facing S3 signature origin, bounded S3 socket timeouts and no-store on signed URL responses |
| `backend/tests/test_object_storage.py`, `backend/tests/test_documents.py` | Signer separation and no-store regression assertions |
| `backend/scripts/staging_pilot_smoke.py`, `backend/scripts/staging_pilot_ops.py` | Staging smoke runner, synthetic account provisioning, scoped probes and replay |
| `DEPLOYMENT_CHECKLIST.md`, `docs/CONTROLLED_PILOT.md`, `docs/STAGING_CUSTOMER_PILOT.md`, `docs/STAGING_CUSTOMER_PILOT_VERIFICATION.md` | Updated procedures, checklists, rollback, limitations and observed results |

The deployment plan and manual, failure and security checklists are in the [staging runbook](STAGING_CUSTOMER_PILOT.md).

## Verification results

**Local** means actual services in the isolated rehearsal. **Fixture** means the application used real local services and an OpenAI-shaped loopback model endpoint that returned controlled output. It establishes the application workflow through its provider boundary. **Pending** requires a further environment or participant.

| # | Required check | Result |
| ---: | --- | --- |
| 1 | Apply 0019 | **Local pass.** Upgraded the live rehearsal database through 0018 to 0019. |
| 2 | Migration status and rollback safety | **Local pass.** Current and head matched at 0019 with pgvector 0.8.7. A SHA-256-verified PostgreSQL backup restored with two invitation rows and one survey row. An isolated clone downgraded to 0018 and re-upgraded to 0019. The pilot tables were dropped and recreated empty. Project, membership, document and audit counts stayed at 1, 3, 8 and 47. The rehearsal DB stayed at 0019 and retained its survey. The previous API at `4803106` passed strict readiness, authentication and pilot creation/read against the expanded schema. |
| 3 | Start API, worker, beat, PostgreSQL, Redis, object storage | **Local pass.** All seven containers started with the final images. The migration and storage initialization jobs both exited 0. |
| 4 | Health checks | **Local pass.** All seven containers reached healthy. Strict readiness, dependency probes, active worker ping and frontend HTTP/CORS passed. Structured Celery logs confirmed scheduler recovery task completion. |
| 5 | Object storage lifecycle | **Local pass.** Private bucket initialization, conditional write, denied overwrite, exact authenticated read, unsigned 403, signed download through the browser origin, and probe object delete verified. |
| 6 | Celery broker and worker registration | **Local pass.** Real auth-backed Redis broker connection and registered ingestion/recovery tasks. |
| 7 | OCR, embedding and LLM connectivity | **Partial.** The final API container's Tesseract adapter recognized the synthetic image. The embedding and text gateway paths responded through a local HTTP fixture. **Pending** approved provider credential and live provider calls. |
| 8 | Contractor tenant and account | **Local pass.** Registered a synthetic tenant owner through the API, provisioned a project manager and separate commercial reviewer, and authenticated the three accounts. **Pending** real participant. |
| 9 | Issue 48-hour single-use code | **Local pass.** API expiry matched the 48-hour window and the issuance response was no-store. |
| 10 | Redeem code and verify membership | **Local pass.** Project access changed from 404 to authorized in the existing contractor session. A separate invitation granted the reviewer membership. |
| 11 | Upload representative ZIP | **Local pass.** Two synthetic daily reports, RFI, drawing, photo and one malformed PDF exercised per-file responses. |
| 12 | Per-file processing and failure handling | **Local and fixture pass.** Corrupt file quarantined, unsafe archive rejected and ZIP replay returned per-file 409s. Without a provider four textual files reached an attributable dead-letter state. With the fixture, both daily reports and the photo reached review-required, and the RFI and drawing completed. |
| 13 | Evidence-backed risk | **Fixture pass.** Two daily reports produced separate delay findings in the timeline. Each cited page 1 of its own report and the expected delay quotation. |
| 14 | Review Queue and evidence inspection | **Fixture pass.** The contractor inspected both findings. The separate tenant was denied Review Queue access. |
| 15 | Draft conversion | **Fixture pass.** Converted both risks after the model fixture was updated to return cited narrative. Initial cost and schedule fields were null. |
| 16 | Human cost/schedule and submission | **Fixture pass.** Submission was refused until quantity, rate and a schedule impact were entered. An explicit zero-day impact, confirmation and reason allowed submission. |
| 17 | Independent approval and rejection | **Fixture pass.** The submitter's approval and rejection attempts were denied. The separate commercial reviewer approved one order and rejected the other with reasons. |
| 18 | Feedback | **Local pass.** Survey submitted, same-body retry accepted, changed retry rejected, and receipt verified. |
| 19 | Weekly and final exports | **Local pass.** Both JSON reports matched their CSV rows and had readable PDFs. Export response no-store verified. A role without audit permission could not export. |
| 20 | Code expiry, reuse, replacement and revocation | **Local pass.** Used a backdated synthetic grant for expiry and verified wrong account, replay, replacement and immediate access removal. Pending grants were invalidated on membership revocation. |
| 21 | Audits across API and worker | **Local and fixture pass.** Correlated 24 processing rows in the final Compose run, 29 in the outage run, and 52 in the successful fixture run to authenticated upload request IDs. Verified submit, approve and reject audit actions in the fixture run. Scanned API and worker logs for the synthetic invitation values with zero matches. |
| 22 | Restart and no duplicates | **Local and fixture pass.** Restarted the Compose worker and the worker in the separate fixture run. Republished terminal documents through Redis, confirmed task completion and compared exact record IDs across documents, project events, risks, change orders and audit events. |
| 23 | Redis and S3 outages | **Local pass.** Stopped and restored each dependency. Redis outage left a durable queued row. Beat recovered it after Redis returned. S3 outage returned a per-file 503 and retained one failed registry entry with no signed download. Strict readiness fell to 503 and liveness stayed 200 during each exercise. |
| 24 | Provider timeout or failure | **Local and fixture pass.** Real worker recorded a sanitized unconfigured-provider failure. The OpenAI SDK boundary called a loopback endpoint that timed out or returned HTTP 503. The gateway retried each exactly once under the configured test policy and returned the sanitized error. Outreach to the live provider remains pending. |
| 25 | Verification report | **Complete.** This report records outcomes, evidence limits and participant sign-off status. |

## Release gates and limitations

- Hosted ingress, TLS, provider account permissions and a real contractor session were outside the authorized local rehearsal. Obtain the pilot operator's sign-off before inviting a customer.
- A migration downgrade removes invitations and feedback. The local compatibility check used the previous API source and the expanded schema. The selected previous deployment image and its ingress should also be verified before a hosted rollback.
- Positive extraction, embeddings, risk creation and cited narration need a repeat against the approved live provider before customer sign-off. The fixture generated controlled responses and incurred no measured provider spend.
- Docker startup and the image results below apply to the isolated rehearsal. The bundled stack uses a single-node data plane. Infrastructure redundancy, customer retention controls, and remote network policy need separate evidence.
- The tested frontend image carries the build dependencies. The full npm install reported eight moderate advisories and the production-only dependency audit reported zero. Review the build-tool advisories and the release image before hosted deployment.
- Redis broker recovery can exceed five minutes after upload. The application retains failed original-storage registry entries, which can block re-upload of the same bytes. Existing signed links can stay valid for up to one hour after access is revoked. Pilot savings remain unmeasured.

## Packaging and automated checks

Compose quiet validation and private-bucket initialization passed. Silo and its client were pinned by digest after the original MinIO image pull was denied by its registry. The frontend browser base URL is built into the bundle. Node.js 24 LTS replaces the original end-of-life Node 20 base. The backend builder uses digest-pinned uv and the repository requirements. Removing the unused `unstructured` dependency cut the need to download spaCy and LLVM artifacts during the build. [Silo source](https://github.com/pgsty/silo) · [Next.js environment variables](https://nextjs.org/docs/app/guides/environment-variables) · [Node.js releases](https://nodejs.org/en/about/previous-releases) · [uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/)

The Linux backend and Node 24 frontend built and started healthy as UID 10001. The container build checked 159 installed Python packages for dependency compatibility. All 22 frontend tests passed in the container. The production dependency audit reported zero advisories in the resolved frontend build. The focused backend run passed 157 tests on disposable databases, including migration metadata parity, customer pilot APIs, storage signing, visibility, health, gateway and red-team cases. Ruff, mypy on the three changed application modules, Python bytecode compilation, and the backend virtual environment dependency check passed.
