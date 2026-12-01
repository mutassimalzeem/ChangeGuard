# ChangeGuard — Project Memory

**Version:** 0.1  
**Date:** October 27, 2026  
**Purpose:** Preserve product context, decisions, constraints, and lessons so future development remains coherent.

This file is the project’s long-term memory. Update it after every major decision, interview, pilot, failure, or architecture change.

---

## 1. Project identity

**Project name:** ChangeGuard  
**Working tagline:** Evidence-backed change-order and project-risk intelligence for construction teams.

**What it is:**

An AI-powered system that ingests fragmented construction project evidence and turns it into a traceable timeline of scope, cost, schedule, and responsibility.

**What it is not:**

- Not a generic document chatbot.
- Not a legal-advice tool.
- Not an ERP replacement.
- Not an autonomous contract-approval system.
- Not a generic research agent.

---

## 2. Founder context

**Builder:** Mutassim Al Shahriar Zeem  
**Background:** EEE student with Python, ML, backend, and AI Development.  
**Strategic advantage:** Combining electrical/embedded systems knowledge with AI systems engineering.

**Career positioning:**

> AI Systems Engineer specializing in agentic automation, AI reliability, and edge/industrial intelligence.

**Portfolio goal:**

Build one deep, commercially valuable system that proves the ability to take a messy real-world problem from discovery to deployed, evaluated, and measurable AI system.

---

## 3. Core product thesis

Construction contractors lose money because project evidence is fragmented.

The expensive problem is not document storage. It is:

> “Can we detect what is changing, connect it to evidence, understand its cost and schedule impact, and act before it becomes a dispute?”

ChangeGuard’s value comes from:

- Early detection of potential changes.
- Evidence-linked change-order packages.
- Missing-document detection.
- Duplicate and conflict detection.
- Approval-deadline tracking.
- Pending financial and schedule exposure.
- Human-approved workflows.

---

## 4. Target customer

### Initial beachhead

Mid-sized construction contractors in Bangladesh.

Priority segments:

- General contractors.
- MEP contractors.
- Fit-out contractors.
- Civil contractors.

### Ideal pilot customer

- 5–30 active projects.
- Multiple project managers and site engineers.
- Frequent RFIs, change orders, subcontractor coordination, and approvals.
- Existing pain from delayed approvals, missed changes, or disputes.
- Willing to provide anonymized project documents for a pilot.

---

## 5. Product boundaries

### In scope

- Project and document management.
- OCR and document extraction.
- Document classification.
- Structured field extraction.
- Entity and event extraction.
- Evidence-linked retrieval.
- Risk detection.
- Change-order workflow.
- Human approval.
- Audit trail.
- Project dashboard.
- Evidence-grounded Q&A.

### Out of scope for MVP

- Full ERP replacement.
- Autonomous client communication.
- Autonomous approval.
- Legal advice.
- Equipment control.
- Full accounting.
- Every document format.
- Enterprise SSO and compliance certifications.

---

## 6. Non-negotiable product principles

1. **Evidence first.** No claim without a source.
2. **No silent AI errors.** Low confidence enters review.
3. **Humans approve consequential actions.**
4. **Deterministic systems calculate money and deadlines.**
5. **Tenant isolation is absolute.**
6. **Original evidence is immutable.**
7. **Every AI action is traceable.**
8. **The system must say “insufficient evidence” when appropriate.**
9. **The workflow must be useful even if AI accuracy is imperfect.**
10. **Pilot before deep build.**

---

## 7. Current strategic decision

The current primary product bet is:

> **AI evidence-and-change-order intelligence for mid-sized construction contractors.**

Secondary candidate:

> **Freight exception and document-reconciliation copilot for small and mid-sized freight brokerages.**

Do not switch direction without:

- At least 20 discovery interviews.
- Evidence of willingness to pay.
- Access to real workflow data.
- A clear reason the current direction cannot work.

---

## 8. Discovery questions

Use these during customer interviews.

### Workflow questions

1. What takes the most time every week?
2. What information do you repeatedly search for?
3. Which decisions are difficult or delayed?
4. What work is still manual?
5. What gets copied between spreadsheets, email, and WhatsApp?
6. What information is trapped in PDFs, photos, or email threads?
7. What happens when someone misses a deadline or loses a document?

### Change-order questions

1. How many change orders do you handle per month?
2. How long does a typical approval take?
3. What causes delays in approval?
4. What documents are required to support a change?
5. What evidence is often missing?
6. How do you detect a scope change before it becomes formal?
7. Have you lost money because of a missed or poorly documented change?
8. How do you handle disputes?
9. Who owns change-order follow-up?
10. What tools do you currently use?

### Buying questions

1. Who would approve a purchase?
2. What budget exists for project-management or document tools?
3. What would make this worth paying for?
4. What would make you stop using it?
5. Would you participate in a 30-day pilot?
6. What outcome would justify renewal?

---

## 9. Validation log

| Date | Person / company | Segment | Key pain | Evidence | Willingness to pay | Next step |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |

Add one row for every interview. Do not rely on memory.

---

## 10. Technical memory

### Current architecture decisions

- Modular monolith.
- FastAPI + PostgreSQL + Redis + Celery.
- PostgreSQL full-text search plus pgvector.
- Object storage for immutable originals.
- Background workers for document processing.
- Model gateway for LLM calls.
- Evidence links as first-class entities.
- Human approval workflow.
- Evaluation suite as release gate.

### Core domain entities

- Tenant.
- User.
- Project.
- Document.
- DocumentChunk.
- ProjectEvent.
- Contract.
- ContractClause.
- BOQItem.
- RFI.
- ChangeOrder.
- Risk.
- Approval.
- EvidenceLink.
- AuditEvent.
- AITrace.

### Core workflows

- Upload and process document.
- Extract and validate fields.
- Link document to project entities.
- Detect risk.
- Create potential change.
- Build evidence package.
- Generate draft.
- Human review.
- Approve or reject.
- Track exposure.

---

## 11. Known risks

| Risk | Current mitigation |
|---|---|
| No access to real project data | Conduct interviews and secure pilot agreements early |
| Poor document quality | Review queue, image preprocessing, confidence thresholds |
| LLM hallucination | Citations, validation, deterministic calculations |
| Prompt injection | Treat documents as untrusted data, restrict tools |
| Complex construction terminology | Domain dictionary, feedback loop, human corrections |
| Low adoption | Start with upload and dashboard, avoid forcing workflow replacement |
| Overbuilding | Pilot-first development plan |
| Security failure | Tenant isolation, RBAC, audit, security tests |

---

## 12. Lessons learned

Record lessons here as the project progresses.

| Date | Lesson | Evidence | Change made |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

---

## 13. Weekly memory update template

Add this every Friday.

```text
## Week of YYYY-MM-DD

### What was built
-

### What was learned
-

### What failed
-

### Customer evidence
-

### Metrics
-

### Decisions made
-

### Next week
-
```

---

## 14. Pilot memory template

For each pilot customer, maintain:

```text
## Pilot: [Company]

### Contact
- Name:
- Role:
- Email:
- Decision maker:

### Projects onboarded
-

### Documents processed
-

### Key workflows
-

### Baseline metrics
- Manual evidence-gathering time:
- Approval cycle time:
- Missed change events:
- Dispute exposure:

### Pilot results
-

### Failures
-

### Customer quotes
-

### Renewal / payment signal
-

### Product changes required
-
```

---

## 15. Long-term ambition

By the end of the year, ChangeGuard should demonstrate:

1. A working product used by real construction teams.
2. Measurable time saved and risk visibility.
3. Evidence-backed AI outputs suitable for commercial review.
4. A defensible technical architecture.
5. At least 2–3 documented case studies.
6. A clear path from pilot to paid subscription.
7. A portfolio asset that proves advanced AI systems engineering ability.

## 2026-11-10: Daily report vertical slice

Repository inspection found uploads, immutable originals, Celery stages, OCR,
classification, strict grounded fields, potential-change events, evidence and a
deterministic risk engine already implemented. Reused those systems.

Implemented:

- Migration `0015_project_metadata`: persist client name, contract value and
  stakeholders; repair timestamp serialization and authenticated creator membership/
  audit handling. Financial fields remain permission-protected.
- Strict closed Pydantic event validation before event/evidence persistence.
- `daily_report_delay_without_link`: evidence-backed daily-report delay with no
  explicit linked RFI/change order. Links to the event and original, null impacts,
  insufficient_evidence when provenance/confidence is inadequate. Such risks cannot
  be accepted merely because an original-file link exists.
- `GET /api/v1/projects/{id}/timeline`: chronological events/risks with complete
  source visibility checks and pagination, plus the frontend timeline using real
  quotations/pages, signed-original access and five-second refresh.
- Audit records for upload, document deletion, processing outcomes and risk
  creation; server-generated upload request IDs propagate into worker audits.
- Unit/integration/contract tests including PDF/image worker stages, retries,
  tenant/project/restricted/deleted-source access and insufficient evidence.

Plan: `tasks/plan.md`. File map, deployment compatibility, manual verification and
known limitations: `docs/DAILY_REPORT_SLICE.md`.

Validation: full backend 914 passed / 13 skipped / 10 failed, with every failing
test ID reproduced on unchanged starting commit `9184f006` (its project module had
19 failures). No test/access controls were weakened. Focused backend 136 passed;
final new integration module 7 passed, including PDF/image worker execution and
insufficient-evidence rejection. Frontend 20 passed; typecheck/lint/production
build, focused Ruff, pip check and whitespace checks passed. Isolated Chrome
verified risk/evidence UI with intercepted API fixtures and zero runtime console
errors. PostgreSQL/pgvector was real; storage/model/OCR/broker boundaries were
faked in the new integration tests. Temporary test servers stopped afterward.

Remaining: live broker/storage/model/OCR deployment verification; automatic risk
resolution after later linking; deliberate historical backfill; broader language
and project-packet evaluation. Original create-only storage still requires bucket
retention/admin controls. Timeline follows existing commercial-read permissions.

## 2026-11-10: Backend contract and baseline-test repairs

Scope: repair the six reported failure areas without adding features or weakening
tenant, membership, financial, audit or human-approval controls. Reproduced the
starting project's 10 failures before editing.

| Area | Root cause | Fix and regression coverage |
| --- | --- | --- |
| Error envelopes | Domain exceptions used `error`, HTTP/framework validation used `detail`, and authentication constructed its own responses. Tests incorrectly treated a validation error list as a string. OpenAPI also advertised the old `HTTPValidationError` contract. | Shared `error_responses.py` supplies `{error: {code, message, details}}` for domain, HTTP, authentication and validation failures; OpenAPI 422 uses the same envelope. Preserve statuses and `WWW-Authenticate`/`Retry-After` headers. Generic validation details contain location/type and safe messages, never rejected input, body, context or custom exception text. Authentication responses remain generic and non-enumerating. Regression tests cover 401/404/405/409/422/429/500, header preservation, OpenAPI and secret reflection through custom validators. |
| Project list fixtures | Pagination/search/status fixtures inserted projects without assigning the non-admin caller. Correct membership filtering returned no rows, and the status test could pass vacuously on an empty list. | A fixture inserts active memberships in the proper tenant/project. Tests retain exact pagination/search assertions and now require an actual matching status result. Production membership filters are unchanged. |
| Own-tenant project creation | A test expected a caller from another fixture tenant to be forbidden from creating in their own authenticated tenant, despite the request containing no foreign tenant target. Its JWT helper also supplied token version in the roles argument. | Correct the helper to pass roles and keyword version. Assert creation in the caller's tenant and subsequent membership-protected access; add a rejected foreign `tenant_id` override case. Production tenant assignment remains derived exclusively from the authenticated user. |
| Project deletion | Tests expected project managers to hard-delete despite lacking delete permission and the policy/ORM requiring human approval. The service attempted a success audit/delete rather than reporting that policy outcome. | The service checks existing project policy before any mutation and returns 409 with `human_approval_required` for permitted owners/admins; unauthorized roles remain 403 and inaccessible/missing projects remain concealed. Keep the ORM guard. Tests verify project retention, no false success audit, rejection of self-declared confirmation, and service/ORM enforcement. No approval workflow was added: execution stays blocked until verified approval infrastructure exists. |
| Dates | A fixture assigned an ISO string directly to an ORM Date column. Pydantic already parses API dates, but PATCH validation only considered dates supplied together and missed conflicts with stored dates. | Convert fixture strings with `date.fromisoformat`. Before mutating a project, validate the merged incoming/persisted date pair. Tests verify typed ORM dates, start-only/end-only invalid ranges, atomic rejection and explicit null versus omitted dates. |
| Audit reads | Audit assertions queried using the request's project-manager session, which correctly lacks `audit.read`. | Read assertions through a separate, authenticated admin session on the test transaction, keeping the production audit guard unchanged. Add denial assertions for ORM rows, scalar IDs and aggregates from a project manager who otherwise has project access. Positive audit assertions still verify actor and recorded changes. |

Compatibility: clients must consume the canonical `error` envelope; validation
issues are under `error.details.errors`. The existing frontend recognizes the
`error` envelope. Authentication failure commits, no-store headers, rate limiting,
permissions and secret-redaction protections remain intact. No migration or new
feature is required.

Final validation: **942 passed, 13 skipped, zero failures** in the full backend
suite against a disposable pgvector PostgreSQL database, with all migrations
applied. The existing 13 skips cover unconfigured live MinIO/Redis integrations
and unavailable native OCR tools; no skip was added. Focused Ruff, `pip check`,
`git diff --check` and staged whitespace checks passed. Test temporary files used
the workspace `.tmp` directory. The disposable database container was stopped;
existing developer containers/databases were left unchanged.

## 2026-11-10: Resolution after explicit later evidence linkage

- Added `POST /api/v1/projects/{project_id}/events/{event_id}/links` for existing
  RFIs/change orders, with a mandatory reason. It resolves only
  `daily_report_delay_without_link` risks whose `project_event_id` exactly matches
  the linked event. No text similarity, document-level association or LLM judgment
  alone resolves a risk; investigation/model capabilities are unchanged.
- Existing human change-order creation with `source_event_id`, and explicitly
  appending an event as change-order evidence, use the same service. Copied source
  provenance is deliberately excluded so events merely mentioned in a copied
  evidence package do not acquire explicit resolving relationships.
- Migration `0016_risk_resolution` adds immutable `event_entity_links` and risk
  resolution fields. Composite foreign keys bind event/entity/project/tenant and
  the exact risk source event. Resolution records entity type/ID, actor, UTC
  timestamp and reason, with `project_event.link_entity` and `risk.resolve` audits.
  Failed audit writes roll back the link/status transition; a deferred database
  constraint also forbids unaudited resolution.
- Original risk IDs, descriptions, impacts, confidence and evidence are retained.
  The first resolution remains immutable on retries or later additional links.
  Review decisions cannot reopen it. Worker checks respect explicit links and
  preserve resolved risks without creating another unlinked-delay risk.
- Linking requires existing project/source access, document and financial read,
  risk-review permission and the relevant RFI/CO write permission. Risk and timeline
  reads also recheck resolving-entity visibility to avoid leaking restricted IDs
  or reasons. Both expose additive `resolution` metadata; the timeline's existing
  status rendering shows `resolved`.
- Full backend validation: **967 passed, 13 existing skips, zero failures**.
  New resolution tests cover RFI/CO links, existing CO paths, unrelated/similar/
  copied evidence, tenant/project/role/source permissions, retries, rule reruns,
  audit failure rollback, immutable SQL history and unaudited-write rejection.
  Migration round-trip/metadata checks, focused Ruff, pip check and whitespace
  checks pass. Validation uses disposable PostgreSQL/pgvector; no live model calls
  are needed. Existing developer containers/databases are unchanged.

Deployment: apply `alembic upgrade head` before restarting API/workers. Downgrade
refuses to discard link/resolution history. No automatic historical reconciliation
or unlink/reopen workflow is included. Existing pre-deployment links can be
explicitly replayed through the new endpoint. API/manual steps and limitations:
`docs/RISK_RESOLUTION.md`. This supersedes the earlier vertical-slice limitation
that later event linkage could not resolve an existing risk.

## 2026-11-10: Review Queue & Delay Risk Conversion to Change-Order Draft

Scope: Implement the commercial Review Queue and the complete 10-step conversion
workflow turning an evidence-backed delay risk into a grounded change-order draft.

### Review Queue Core Capabilities
- Surfaces items across all six core review categories:
  1. `insufficient_evidence_risk`
  2. `low_confidence_extraction`
  3. `missing_required_field`
  4. `potential_duplicate`
  5. `conflicting_evidence`
  6. `high_severity_risk`
- Displays all 8 mandatory fields on every review card: title, risk type, confidence score,
  evidence links, source quotations with page citations, link to original document,
  recommended action/correction, and current status.
- Actions: Accept risk, Dismiss risk, Request more evidence, Convert risk to change order.
- Invariants: Insufficient-evidence risks strictly blocked from acceptance as supported evidence
  (throws 422 / error). Dismissal and overrides require mandatory justifications. Every action
  appends an immutable `AuditEvent`.

### Evidence-Backed Delay Risk to Change-Order Draft Flow & Constraints
- Flow:
  1. User selects "Create change-order draft" in Timeline or Review Queue.
  2. Backend validates risk existence and verifies linked evidence links. If risk has status
     `insufficient_evidence` or 0 evidence links, rejects with 422 HTTP exception ("Every draft must cite evidence").
  3. LLM Model Gateway (`TaskType.DRAFTING`) drafts narrative text only, citing evidence sources ($E_1, E_2, \dots$).
     Monetary and schedule calculations are strictly excluded from automated drafting.
  4. Change order is created with `status="drafted"`, `amount=None`, `time_impact_days=None`, `cost_items=[]`,
     `source_event_id=risk.project_event_id`, and `responsible_party` recorded from the risk.
  5. Evidence package is copied/linked from the risk to the change order.
  6. Original risk remains linked (`risk.change_order_id = order.id`, `risk.status = "converted"`).
  7. User can edit the draft (`patch()`), entering cost items, deterministic total `amount`, and schedule impact.
     Draft citations are preserved during human edits to keep submission validation intact.
  8. User submits for approval (`drafted -> submitted`), requiring human cost confirmation and creating a pending `Approval`.
  9. Explicit human approval or rejection requires non-empty reason; self-approval/rejection by creator or submitter
     is strictly forbidden (`403 Forbidden`).
  10. Every transition emits structured `AuditEvent` records. No automated external communication (emails/webhooks) is sent.

### Verification & Quality Assurance
- Backend unit and authorization tests: **63 passed, zero failures** (`pytest backend/tests/test_risk_to_change_order_draft.py backend/tests/test_review_queue_authorization.py`).
- Frontend Node native test runner tests: **34 passed, zero failures** (`node --test src/test/*.test.ts`).
- Frontend static typing & linting: `tsc --noEmit` exited `0` with zero errors; ESLint exited `0` with zero warnings.
- Backend Ruff lint and format: `ruff check` and `ruff format` passed with zero errors.


## 2026-11-19 — Operational review workspace

Extended the merged review queue with high-value changes, approval requests, assignment, notes, filtered pages, retry-safe human commands and item-level history. The earlier queue already handled six categories and draft conversion. Approval decisions must acquire locks in the order used by the existing change-order workflow. Scope a retry key to its actor and subject, and check evidence again before returning a prior result.

High-value review needs explicit currency configuration. The review owner is a workflow assignment and does not grant project access. Risk-only approvals support review notes and assignment; commercial approval decisions use the linked change-order workflow. Exact visible totals currently require hydrating matching candidates. Next task: measure query cost on representative large projects before moving more of the evidence-visibility projection into SQL.

## 2026-11-20 — Review Queue query performance

At `ad94a6f`, profiling a 500-item project found 3,861 first-page SQL statements, 1,336 for a severity/confidence filter and 11 for risk inspection. The old path hydrated candidates, checked each source and looked it up again for its quotation. One authenticated, set-based PostgreSQL read now checks all sources, computes the exact total and hydrates just the selected page. Access decisions have zero cache lifetime.

Local warm p95 in milliseconds (first page / filter / inspection) was 30,059 / 9,480 / 104 on the baseline, 121 / 196 / 39 for 500 items after optimization, and 300 / 272 / 120 for 10,000. Each optimized request issued two SQL statements including authentication. Baseline used three measured requests per operation, optimized runs used twenty. Exact totals and indirect access still scale with project metadata. Large individual histories and changes between offset pages remain limitations. Next task: profile deep pages, high citation fan-out and concurrent users against representative multi-project pilot data. See the [benchmark report](docs/REVIEW_QUEUE_PERFORMANCE.md).

## 2026-11-20 — Controlled project pilot

PRs #27 and #28 had already delivered ZIP intake, corrections, readiness and measurement infrastructure. PRs #30–32 supplied evidence-backed conversions, review decisions and set-based visibility. Connecting these surfaced two gaps: ordinary-severity pilot findings could fall outside queue categories, and readiness previously counted commercial subjects without checking every linked source. The pilot marker now includes visible findings in the queue and activates required schedule and submission reason checks. Screen, CSV and PDF reuse the cumulative measurement projection.

Limits: live provider, storage, broker and customer timings require a staging or customer run. A report is a current-access cohort view. The software has no measured savings baseline. Next task: run the operator walkthrough with an authorized pilot team, record sample coverage and compare observed review delays to a separately collected pre-pilot baseline.

## 2026-11-24 — Customer pilot participation

Merged intake, correction, review, independent approval and metric services provided the contractor workflow. The customer-pilot branch adds manual invitation issuance, atomic account-bound redemption, weekly feedback and scoped progress/final exports. An existing tenant account can receive a project grant before it has project access. A fixed command tied to that actor avoids broadening the project read policy. Counts of responses and distinct participants answer different questions when a participant returns over several weeks.

Limits include manual account provisioning and invitation delivery, current-access reports, and self-reported timing and purchase intent. Next task is to rehearse with staging services, agree the baseline and reporting period with the contractor, then collect the first week of authorized results. See [controlled pilot operations](docs/CONTROLLED_PILOT.md).

## 2026-12-01 — Customer pilot release candidate

Prepared `release/customer-pilot-v0.1.0-rc.1` in a separate worktree from
fetched `origin/main` `480310630ceec768b33bbe2a7bdf47e98967b570`. The customer
workflow commits were cherry-picked without conflicts; the remaining source
worktree diff was classified and copied without deleting it. The developer
Docker Desktop recovery note and unrelated daily-delay work were excluded.
See [release candidate record](docs/RELEASE_CANDIDATE.md) for exact inventory,
validation, deployment prerequisites, rollback and limitations.

Local checks recorded 657 backend tests passed and 423 skipped, 22 frontend
tests passed, plus lint, typecheck, build, dependency and static deployment
checks. Blockers before merge/deployment: database-backed tests and migration
round-trip need a disposable PostgreSQL/pgvector service; Docker image builds,
AWS/cfn-lint validation, hosted smoke and all hosted acceptance remain pending.
PR #34 is open at `https://github.com/mutassimalzeem/ChangeGuard/pull/34`.
Its first CI run exposed the unbounded Sentry SDK major-version range; the
candidate now pins `<3`; all PR checks passed for head
`e1779718c7456008251a35e07045cd9262a354f5`. A separate repository-wide mypy
run retains one error in an unchanged extraction fixture. Review/approval,
merge, migration round-trip, deployment and hosted acceptance remain pending.
Do not tag
`v0.1.0-rc.1` until the reviewed candidate is merged. No hosted acceptance or
customer savings have been established.
