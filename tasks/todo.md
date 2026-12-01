# Daily report slice

- [x] Persist project metadata and verify authenticated project creation.
- [x] Validate events and test delay rule, suppression and insufficient evidence.
- [x] Add timeline API and test tenant/project/source visibility.
- [x] Display actual timeline evidence and verify frontend contracts/build/browser.
- [x] Audit uploads, processing stages and risk creation; verify retry behavior.
- [x] Review changes, run checks, document results and update MEMORY.md.

Full-suite baseline failures and live integration limits are recorded in
`docs/DAILY_REPORT_SLICE.md`; deployment verification remains separate.

## Hosted AWS customer pilot acceptance

- [ ] Obtain the approved non-production AWS role/account, VPC/subnets, public hosted zone/domain, SNS destination, provider/Sentry configuration, and spend/data approvals.
- [x] Prepare an isolated release candidate from fetched `origin/main`; preserve source worktree changes and record exact included/excluded files in `docs/RELEASE_CANDIDATE.md`.
- [x] Create PR #34 and confirm its current CI results; refresh PR/base state before any merge.
- [ ] Complete human review and merge the approved immutable release before deployment.
- [ ] Validate CloudFormation with `cfn-lint` and AWS, review/execute the non-production change set, and verify DNS, ACM, HTTPS, ALB, EC2 services, S3, SSM, Sentry, alarms and alert delivery.
- [ ] Verify scheduled backup and isolated restore, live LLM/embedding/OCR, Celery processing, and the complete contractor workflow using an authorized sample and separate reviewer.
- [ ] Exercise invitation lifecycle, authorization revocation, audit correlation and worker restart idempotency; complete every row in the hosted acceptance report.

Release candidate checks are recorded in `docs/RELEASE_CANDIDATE.md`. Current
blockers include unavailable database/Docker/AWS validation services and an
unrefreshed GitHub PR/CI state. Do not create the `v0.1.0-rc.1` tag before the
release PR is approved and merged.

Hosted acceptance remains **not accepted** until the blockers and evidence in
`docs/HOSTED_ACCEPTANCE_REPORT.md` are closed. Follow
`docs/HOSTED_CUSTOMER_PILOT.md`; use synthetic data for failure injection and
never expose invitation codes or secrets.
