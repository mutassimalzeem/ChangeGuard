# Controlled construction project pilot

## Inspection and delivery

Main commit `146b7ce` included merged PRs #27–32. The onboarding page, per-file ZIP validation, hash deduplication, classification/extraction review, audited change-order workflow, weekly CSV and readiness PDF already existed. The implementation plan was to reuse these paths, bring eligible pilot findings into the queue at any severity, enforce pilot submission inputs, then connect current-access measurement to the page and exports. Implementation uses existing tables, permissions and audit events.

| Area | Files |
| --- | --- |
| Source visibility and queue category | `backend/app/policy/{project_evidence_visibility.sql,review_page.sql,review_page.py,scope.py}`, `backend/app/domain/schemas/review_workspace.py`, `frontend/src/lib/review-queue.ts` |
| Report and workflow | `backend/app/api/v1/routes/{pilot,pilot_metrics}.py`, `backend/app/domain/services/{change_orders,pilot_metrics,pilot_value}.py`, `backend/app/domain/schemas/pilot_metrics.py` |
| Operator interface | `frontend/src/app/{pilot,review-queue}/page.tsx`, `frontend/src/app/projects/[projectId]/change-orders/[orderId]/page.tsx`, `frontend/src/lib/api/{pilot,resources}.ts`, `frontend/src/components/pilot-value-report.ts` |
| Verification | `backend/tests/{conftest,test_daily_report_integration,test_pilot_integration,test_pilot_metrics,test_pilot_metrics_integration}.py`, `frontend/src/test/pilot-value.test.ts`, `.github/workflows/ci.yml` |
| Product and operations | PRD.md, ARCHITECTURE.md, DESIGN.md, SECURITY.md, TEST_PLAN.md, DECISIONS.md, MEMORY.md, this runbook and docs/PILOT_METRICS.md |

## Operator walkthrough

1. Sign in as an authorized pilot creator, open **Pilot onboarding** and create a project. Assign project members and an independent approver. Agree on measurement dates and collect a baseline if the customer wants to evaluate savings.
2. Import an approved ZIP of daily reports, RFIs, drawings and supporting evidence. Verify per-file outcomes. Import the same ZIP again and confirm duplicate rows are skipped. Inspect failed/quarantined files and processing stages.
3. Compare a completed classification and extraction with the original. Save a reason and provenance for a correction. Confirm that the source file and original prediction are retained.
4. Open the project's timeline and Review Queue. Inspect a cited finding and create an eligible draft. Check that an insufficient-evidence finding cannot be converted. Enter cost items and schedule impact. Submit with a reason and cost confirmation. A different authorized user records an approval or rejection reason. Inspect the resulting history.
5. As an owner/admin, review the sample counts, confidence distribution, failures, visible risk/decision counts, timing, missing evidence and recommended actions. Download both value exports. Repeat with a viewer and confirm financial reports are unavailable. Restrict a supporting source from a manager and refresh readiness; remove a source and refresh the value report.

## Deployment verification

Use the [hosted AWS runbook](HOSTED_CUSTOMER_PILOT.md) for HTTPS, runtime secrets, live-provider verification, monitoring, backups and customer sign-off.

Follow the [customer pilot staging runbook](STAGING_CUSTOMER_PILOT.md) for the Compose deployment,
service and workflow smoke checks, fault exercises, and rollback. The [deployment verification
report](STAGING_CUSTOMER_PILOT_VERIFICATION.md) records the local rehearsal evidence and remaining gates.

Use the existing deployment checklist for database migrations, storage, Redis, worker health, secret configuration and gateway pricing. Deploy API and frontend together. Run the walkthrough first against an approved staging project. Confirm that background processing completes after closing the browser and that independent user sessions see their own authorized records. Verify CSV content type, PDF pagination and the no-store response header. PR #33 used the existing schema. The customer pilot release below requires migration 0019.

The test suite uses controlled external services. Actual customer data, cold-start processing latency, provider invoices and customer savings have to be verified during the pilot. Cost means cover traced resources. Document review queue duration ends with the first recorded human pilot review. Risk review latency measures detection to first recorded reviewer action among reviewed findings. Neither duration measures active screen time. Historical date ranges reflect current visible source state. Re-exporting after a correction or revocation can change results.

## Customer pilot release

On 2026-11-24, remote main was `4803106`. GitHub showed PRs #27–33 merged and no open pull request. PRs #27–28 supplied intake and metrics, #29–32 supplied reviewed evidence and commercial workflows, and #33 connected them. The remaining delivery plan was to add secure participant activation, capture weekly feedback once, extend the reporting view, and rehearse the joined workflow.

| Deliverable | Files created or modified |
| --- | --- |
| Persistence and authorization | `backend/alembic/versions/0019_customer_pilot.py`, `backend/app/domain/models/{pilot,__init__}.py`, `backend/app/policy/{scope,pilot_invitation}.py` |
| Survey and reports | `backend/app/api/v1/router.py`, `backend/app/api/v1/routes/customer_pilot.py`, `backend/app/domain/schemas/customer_pilot.py`, `backend/app/domain/services/pilot_value.py` |
| Customer interface | `frontend/src/app/pilot/page.tsx`, `frontend/src/lib/api/pilot.ts`, `frontend/src/components/{customer-pilot.tsx,weekly-survey.ts,pilot-value-report.ts}` |
| Automated checks | `backend/tests/{test_customer_pilot,test_database_schema,test_daily_report_integration}.py`, `frontend/src/test/{customer-pilot,pilot-value}.test.ts`, `.github/workflows/ci.yml` |
| Documentation | `PRD.md`, `ARCHITECTURE.md`, `DESIGN.md`, `TEST_PLAN.md`, `SECURITY.md`, `DECISIONS.md`, `MEMORY.md`, `DEPLOYMENT_CHECKLIST.md`, this runbook |

### Contractor and operator walkthrough

1. Provision active tenant accounts for the contractor and an independent approver. Choose a role that can review risks and submit drafts for the contractor. As owner/admin, create or select the project, enter the recipient's email and share the generated code privately.
2. In a separate browser session, sign in as the recipient, open **Pilot onboarding**, and paste the code. Check the assigned project opens and a second redemption is refused. Issue a replacement before redemption and confirm only the new code works. Removing a membership invalidates outstanding codes.
3. Follow steps 2–4 in the operator walkthrough above. Verify per-file outcomes for a representative ZIP, repeat the upload, and check corrections against the preserved original. Check an order with unknown amounts, a blocked conversion and an independent rejection or approval.
4. As a participant, choose the Monday of the survey week. Submit ratings, missed and false alarms, review time, estimated savings, approval experience, product comments and renewal intent. Refresh to verify the receipt. Try an unmeasured time and a measured zero.
5. In the **Pilot dashboard**, compare visible document counts with the file list. As an administrator read the week’s product comments, select **Weekly progress report**, then **Final report**. Use the agreed closeout cutoff and export CSV and PDF. Compare dates, observed counts, priced-call coverage, missing evidence and survey denominators across all three formats. Check that the participant can give feedback while a role lacking audit or financial access cannot download the full report.
6. Revoke a participant’s project membership and retry the survey and document URLs in that session. Remove access to a supporting source and compare the applicable readiness metrics. Follow up on incomplete samples in the case study. Obtain separate permission before publishing quotes or attributing results.

### Deployment and interpretation

Apply migration `0019_customer_pilot` before deploying this API. Confirm `alembic current` matches `alembic heads`. Exercise the walkthrough against staging storage, worker and gateway. Check audit events for issuance, acceptance, survey submission and export, including actor and project. Share the code only through the operator's chosen channel. For rollback, redeploy the preceding API/frontend and retain the additive tables. Downgrading the schema removes survey and invitation data.

The progress view covers a Monday-based UTC week. A final report covers the project from inception through its selected cutoff. Both use currently authorized sources and the operational metric definitions in [Pilot metrics](PILOT_METRICS.md). A weekly response received after a past cutoff is excluded from that report. Cumulative reports include it once received. A participant can appear in more than one week's sample. Self-reported time saved, intent to pay and renewal comments need separate corroboration before claiming a business outcome. No customer outcome or publication permission is implied by submitting the survey.

### Local verification on 2026-11-24

The full backend suite on disposable PostgreSQL 16 with pgvector passed 1,060 tests with 14 skipped. The database foundation test verified migration round-trip and ORM metadata parity. All 22 frontend tests, Ruff, mypy, ESLint, TypeScript, the production Next.js build and Python dependency checks passed. Headless Chrome exercised code redemption, invitation issuance, survey submission, period selection and both export controls with fixture API responses. API tests separately compared exported CSV rows and read the generated PDFs. These runs used synthetic inputs. Live contractor data, deployed storage/worker/provider behavior and customer savings still require the staging and pilot walkthroughs.
