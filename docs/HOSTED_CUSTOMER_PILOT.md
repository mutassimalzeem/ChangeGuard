# Hosted ChangeGuard customer pilot

## Acceptance status

Hosted acceptance is **not accepted and has not been executed**. The current
session had no AWS CLI or credentials, no available Docker engine, and no
approved hosted domain, provider credential, alarm destination, or contractor
participant. The dated result matrix and exact blockers are in
[HOSTED_ACCEPTANCE_REPORT.md](HOSTED_ACCEPTANCE_REPORT.md). Local synthetic
rehearsal results in `STAGING_CUSTOMER_PILOT_VERIFICATION.md` are not hosted
acceptance evidence.

## Current state

The main checkout was on `feat/daily-delay-draft-review` at `7e4a7d4` with unrelated work in progress. The customer-pilot worktree was on `feat/customer-pilot` at `90b60be`, above the implementation commit `0a90f9d`. GitHub reported main at `4803106`, 33 closed pull requests and zero open pull requests. PRs 25–26 delivered deployment and security foundations, 27–28 delivered intake and metrics, 29–32 delivered the evidence and commercial Review Queue workflow, and 33 linked the controlled pilot. [Merged pilot workflow](https://github.com/mutassimalzeem/ChangeGuard/pull/33)

Migration `0019_customer_pilot`, 48-hour recipient-bound invitations, ZIP intake, per-file processing, Celery checkpoints and recovery, evidence-backed Review Queue, draft conversion, independent approval/rejection, feedback and progress/final exports already existed. The prior isolated work added staging Compose, S3 signing, a local smoke runner, and results for real local services plus a controlled model fixture. Limits are recorded in the [local staging report](STAGING_CUSTOMER_PILOT_VERIFICATION.md). The current [Docker incident and recovery guide](DOCKER_DESKTOP_RECOVERY.md) covers the Windows host separately.

The inspection used the README, PRD, architecture, design, test plan, security policy, decisions, repository memory, deployment checklist, security audit and report, both existing pilot runbooks and the verification report, daily report slice, Review Queue performance report and task plan/checklist.

## AWS topology and trade-offs

| Component | Hosted configuration |
| --- | --- |
| DNS and HTTPS | A same-account Route 53 public zone hosts the pilot alias. ACM provides an automatically renewed DNS-validated certificate. The internet-facing ALB redirects port 80 to HTTPS and routes only the configured hostname. TLS terminates at the ALB. The host security group permits port 8080 only from the ALB security group. |
| Application and scheduler | One Amazon Linux 2023 EC2 host runs Caddy, Next.js, FastAPI, two Celery prefork processes and one beat scheduler. Caddy proxies requests on a separate Docker ingress network. Signup and sensitive readiness routes are restricted to operator access. The host is administered through SSM Session Manager. |
| PostgreSQL with pgvector | Self-hosted PostgreSQL 16 on encrypted EBS. The migration owner applies 0019 before API startup. Runtime uses a separate non-owner database role. Separate roles and durable volumes reduce error impact. Host or volume failure still takes the database offline. |
| Redis | Self-hosted with authentication, append-only persistence and no broker eviction. Only the application network reaches Redis. The worker retains late acknowledgments and beat republishes durable queue entries. A shared host outage affects both Redis and Celery. |
| Objects and backups | Three private, encrypted, versioned S3 buckets cover evidence, PostgreSQL backup and trusted release artifacts. Evidence IAM permissions are limited to the evidence bucket. Signed downloads use the regional S3 HTTPS origin with the existing application access check. Backup and release access is tied to dedicated prefixes. |
| Secrets and telemetry | SSM Parameter Store supplies one SecureString to a root-only, temporary Compose env file. EC2 identity stays on the host through IMDSv2 hop limit 1. Docker sends structured logs to CloudWatch. Sentry captures allowlisted error and trace metadata, and its trace ID is correlated with the server request ID. |

This configuration is a single-host pilot in `us-east-1`. It trades managed database and broker operations for smaller deployment scope. AWS infrastructure, log ingestion, object storage and model calls incur charges. An approved Ops SNS topic is required. Route it to the authorized operational destination without external email subscriptions. [ACM DNS validation](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-certificatemanager-certificate.html) · [Route 53 uptime metrics](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/monitoring-cloudwatch.html) · [Docker CloudWatch log driver](https://docs.docker.com/engine/logging/drivers/awslogs/)

## Deployment

1. Confirm the authorized AWS account, `us-east-1`, an existing VPC, public subnets in different AZs with outbound internet access, a delegated same-account public Route 53 zone, a pilot hostname, an approved monitoring topic and two private ECR repositories. Check quotas, pricing, security advisories and CI for the candidate revision. Reserve the Compose ingress subnet `172.27.221.0/24` from overlap with the host networks.
2. Validate the template and live parameter targets from the approved operator session. These checks do not create stack resources; do not put credentials in shell arguments. Confirm the caller account is the approved non-production account. The subnet results must show two active subnets in the requested VPC and different Availability Zones. Confirm the Route 53 zone is public and authoritative for the pilot hostname, and the SNS topic is the approved operations destination.

   ```bash
   aws sts get-caller-identity
   cfn-lint -r us-east-1 deploy/aws/cloudformation.json
   aws cloudformation validate-template --region us-east-1 \
     --template-body file://deploy/aws/cloudformation.json
   aws ec2 describe-subnets --region us-east-1 \
     --subnet-ids "$PILOT_SUBNET_A" "$PILOT_SUBNET_B" \
     --query 'Subnets[].{SubnetId:SubnetId,VpcId:VpcId,AZ:AvailabilityZone,State:State,MapPublicIp:MapPublicIpOnLaunch}'
   aws route53 get-hosted-zone --id "$PILOT_ZONE" \
     --query '{Zone:HostedZone.Name,Private:HostedZone.Config.PrivateZone,NameServers:DelegationSet.NameServers}'
   aws sns get-topic-attributes --region us-east-1 \
     --topic-arn "$PILOT_OPS_TOPIC" --query 'Attributes.TopicArn'
   ```

   Review EC2/ALB quotas, expected spend, hostname ownership and SNS permissions before proceeding.

3. Create a reviewed change set from the [CloudFormation template](../deploy/aws/cloudformation.json). Pass the actual non-secret account values from the approved operator session. This prepares a change set but does not execute it.

   ```bash
   aws cloudformation deploy --no-execute-changeset --region us-east-1 \
     --template-file deploy/aws/cloudformation.json --stack-name changeguard-pilot \
     --capabilities CAPABILITY_IAM --parameter-overrides \
     VpcId="$PILOT_VPC" PublicSubnetA="$PILOT_SUBNET_A" PublicSubnetB="$PILOT_SUBNET_B" \
     HostedZoneId="$PILOT_ZONE" PilotDomain="$PILOT_DOMAIN" AlarmTopicArn="$PILOT_OPS_TOPIC"
   ```

   Inspect the generated change set for the intended account/region, public resources, IAM, S3, EC2 type/volume and alarms. Execute the exact ARN returned by `deploy` only after the plan matches the approved pilot design, then wait for completion and capture outputs:

   ```bash
   aws cloudformation execute-change-set --region us-east-1 \
     --stack-name changeguard-pilot --change-set-name "$PILOT_CHANGE_SET_ARN"
   aws cloudformation wait stack-create-complete --region us-east-1 \
     --stack-name changeguard-pilot
   aws cloudformation describe-stacks --region us-east-1 \
     --stack-name changeguard-pilot --query 'Stacks[0].Outputs'
   ```

   If applying an update to the pilot stack, use `stack-update-complete` instead of `stack-create-complete`. Record stack event IDs and outputs in the restricted operations record.

### CloudFormation parameters and secrets

Required deployment parameters are `VpcId`, `PublicSubnetA`, `PublicSubnetB`,
`HostedZoneId`, `PilotDomain`, and `AlarmTopicArn`. The two subnets must be in
different Availability Zones in the supplied VPC; the hosted zone must be a
same-account public Route 53 zone authoritative for `PilotDomain`; and the alarm
topic must be approved for operations. Confirm subnet egress, available EC2 and
ALB quotas, hostname ownership, SNS permissions and pilot spend before deploy.

Optional parameters and template defaults are `SecretParameter` (`/changeguard/pilot/runtime`),
`BackendRepository` (`changeguard/backend`), `FrontendRepository`
(`changeguard/frontend`), `InstanceType` (`m7i.xlarge`), `InstanceAmi`
(`/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64`),
`VolumeGiB` (`80`), `LatencySeconds` (`2.5`), and `HighErrorPercent` (`5`).
Use approved values and validate them against the selected region/account before
deployment; do not pass secret values as CloudFormation parameters.

The SecureString named by `SecretParameter` contains JSON string fields
`POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET`,
`OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `LLM_API_KEY`, and
`SENTRY_DSN`. Create distinct random passwords/secrets through the approved
private workflow. The storage IAM credential is scoped to the evidence bucket;
the OpenAI key must be project-scoped and budgeted. Keep secret values out of
shell history, CLI arguments, CI, issue trackers, release artifacts and logs.
The `SENTRY_DSN` is a secret and must be set only in the SecureString.

4. Build the tested candidate artifacts in the release environment and push to the authorized ECR repositories. Build the frontend with `--build-arg NEXT_PUBLIC_API_BASE_URL=https://$PILOT_DOMAIN/api/v1 --build-arg NEXT_PUBLIC_DISABLE_SELF_REGISTRATION=true`. Retain digest references for the API and worker image, frontend, pgvector PostgreSQL 16, Redis 7, and Caddy 2.10 or newer. Record source revision and digests. Publish a checksum-verified private release archive containing `deploy/aws/` and `backend/scripts/staging_pilot_smoke.py` plus the application sources needed for reproducibility to `s3://$RELEASE_BUCKET/releases/$RELEASE/`. For the smoke script itself only the two directories listed above are needed on the EC2 host.
5. Create the scoped evidence IAM user's access key via authorized IAM administration. Populate the stack's one SSM SecureString using an approved private secrets workflow and the AWS-managed SSM key. Its JSON value has string fields `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `LLM_API_KEY`, and `SENTRY_DSN`. Supply four distinct 32-byte random hex values to keep the database and broker DSNs unambiguous. Use a project-scoped OpenAI key and an approved Sentry project with restricted access and retention. Secrets stay out of shell history, issue trackers, CloudFormation parameters, and release artifacts. Stage rotation as a separate operation. Changing the SSM value alone cannot change existing PostgreSQL login credentials.
6. Open an authorized SSM session. Install Docker, the approved checksum-verified Compose v2 plugin, AWS CLI v2, Python 3.12 for the smoke runner, and systemd tooling. Enable Docker. Download `release.tar.gz` and `release.tar.gz.sha256` from the approved `releases/$RELEASE/` key using the instance profile. Verify `sha256sum -c release.tar.gz.sha256` in a private directory before extracting into `/opt/changeguard/releases/$RELEASE`. Install the completed [nonsecret site env template](../deploy/aws/pilot.env.example) as root mode 0600 at `/etc/changeguard/pilot.env`. Use CloudFormation outputs for bucket names, the log group and the metric namespace. Set `RELEASE_ID` to the release identifier used in the recorded manifest.
7. Authenticate the host Docker client to the approved ECR registry using a piped short-lived token. Publish the approved release symlink and activate the installed unit files. The host retrieves SecureString values into `/run/changeguard/secrets.env` using atomic mode-0600 writes. Keep host access and local stdout capture in the restricted operations boundary.

   ```bash
   sudo ln -sfn "/opt/changeguard/releases/$RELEASE" /opt/changeguard/current
   cd /opt/changeguard/current
   sudo install -m 0644 deploy/aws/*.service deploy/aws/*.timer /etc/systemd/system/
   sudo systemctl daemon-reload
   aws ecr get-login-password --region us-east-1 |
     sudo docker login --username AWS --password-stdin "$ECR_REGISTRY"
   sudo bash deploy/aws/pilot.sh pull
   sudo systemctl enable --now changeguard.service
   sudo systemctl enable --now changeguard-monitor.timer changeguard-backup.timer
   sudo bash deploy/aws/pilot.sh compose ps -a
   sudo bash deploy/aws/pilot.sh compose exec -T api alembic current
   ```

8. Verify ACM issued the expected hostname, DNS resolves to the ALB, external HTTP redirects to HTTPS, and the frontend and public API respond. Confirm only the edge maps to the ALB target port and the operator API binds to loopback. Confirm public registration and the private health detail paths return 404. Test both network access and security group paths before handing out credentials.
9. Run the synthetic acceptance below, the real provider checklist, a backup/restore, and the customer readiness checklist. Enable the recurring provider timer after the approved provider budget and notification routing are in place. Keep issuance paused until the operator signs off.

## Monitoring and alerting

| Signal | Source and trigger |
| --- | --- |
| API and frontend downtime | Independent Route 53 HTTPS checks on API liveness and the login page. Two failed one-minute CloudWatch periods out of three alert. ACM expiry has a separate 14-day alarm. Verify browser certificate validity as part of release smoke. |
| Worker and recovery downtime | On-host probes check an active worker reply and a recent successful beat-dispatched recovery task. Missing or unhealthy samples alert. |
| PostgreSQL, Redis, S3 connectivity | Independent loopback API health probes publish numeric availability every minute. Missing and failed samples alert. An unreachable API can affect multiple dependent signals. |
| Provider failure | Gateway error results in CloudWatch raise an alarm after three failures in five minutes. An optional 15-minute synthetic LLM and embedding timer independently checks providers. Budget up to 192 successful calls/day plus retries for the timer. |
| High error rate | ALB metric math monitors application and ALB 5xx responses with a low-volume guard. Initial threshold is 5%, two of three one-minute samples. |
| High latency | ALB target response p95 alerts above 2.5 seconds in two of three one-minute samples by default. Low-sample percentiles are ignored. |
| Host and backup failure | EC2 status checks and a missing checksum-verified restore in CloudWatch. |

During synthetic sign-off, use an approved Ops channel and controlled alarm state changes or isolated failure cases to verify delivery and recovery. Check the structured request route, status, latency, request ID and Sentry trace ID against a sampled transaction. Confirm Sentry payloads omit bodies, headers, task arguments, queries, signed links and local variables. Confirm worker audit events retain the API request ID. Enable `changeguard-provider.timer` only after a successful manual provider probe and cost review. Logs use 30-day CloudWatch retention and bounded non-blocking delivery. Database audit events remain available for durable workflow verification.

## Failure-path checklist

- **Provider timeout, 503 or invalid key:** Stop the scheduled provider probe with `sudo systemctl disable --now changeguard-provider.timer`; inspect gateway status, bounded retry/checkpoint state and sanitized CloudWatch events. Keep originals and failures visible, do not infer risks from incomplete extraction, and do not repeatedly replay paid calls. Verify model access, project budget and SSM secret version through the approved operator path. Resume only with a successful bounded synthetic probe and an observed recovered task. Use the isolated smoke fault endpoint for deliberate timeout testing.
- **Worker unavailable or stalled:** Pause new pilot intake and invitation issuance. Check `changeguard.service`, Compose health, Celery worker ping, queue age, active task and beat recovery timestamp through SSM. Preserve the durable document rows and originals. Restart only the failed worker service after capturing sanitized diagnostics; keep a single beat instance. Compare document, event, risk, change-order and audit identifiers before and after recovery/replay. Do not manually mark a document complete or clear queue state to restore the dashboard.
- **API, host, database, Redis, S3, ALB or DNS outage:** Confirm alarm scope and public liveness from an independent network. Pause intake and grant issuance if integrity or authorization is uncertain. Use SSM Session Manager and the instance role; do not open database, Redis, Docker or operator ports publicly. Check EC2/ALB target status, service readiness, disk headroom, PostgreSQL migration state, Redis authentication and S3 policy/TLS failures. Preserve the database and S3 versions. Restore service using the rollback section; restore a database only from a checksum-verified backup into a compatible target after checking the data-loss window. Recheck tenant access, source visibility, signed URLs and request/worker correlation before reopening intake.
- **After recovery:** Verify strict readiness, one healthy worker and beat, dependency alarms returning to OK, and recent error/latency signals. Re-run a synthetic upload and processing check, inspect audit correlation and duplicate IDs, verify backup status, and record the incident timeline and sanitized evidence reference in the private operations record. Do not put invitation codes, secrets or raw contractor documents in incident notes.

## Security checklist

- [ ] Restrict public ingress to the ALB on 80/443; host application traffic accepts only the ALB security group. Keep SSH, PostgreSQL, Redis, Docker and operator endpoints private. Use SSM with an audited operator role and IMDSv2.
- [ ] Confirm ACM hostname and HTTPS redirect, Route 53 target, private S3 block-public-access, encryption/versioning and TLS-only bucket policies. Verify unsigned S3 requests fail and signed URL responses are no-store.
- [ ] Confirm the host retrieves only the named SecureString through its instance role, the runtime file is root-owned mode 0600 and temporary, and secrets never enter CloudFormation parameters, shell history, Docker build context, logs or reports.
- [ ] Confirm least-privilege storage IAM is scoped to the evidence bucket; database migration and runtime roles remain separate; Redis authentication and PostgreSQL passwords are distinct.
- [ ] Confirm Sentry allowlisting and request/trace correlation without request bodies, headers, task arguments, query strings, signed links, provider output or local variables. Scan restricted synthetic logs for a canary without displaying its value.
- [ ] Verify current tenant, membership and source-evidence authorization on every read; verify revocation takes effect immediately and does not cache authorization. Confirm contractor submission and independent approval remain separate, reasoned human actions.
- [ ] Keep SMTP and external email delivery unconfigured. Transfer invitation codes only through an approved private channel; never place them in URLs, logs, public tickets or CI output.
- [ ] Restrict CloudWatch, S3 backup, ECR, SSM and report access to authorized operators. Confirm retention and deletion expectations with the pilot data agreement.

For the detailed workflow failure cases, use the [staging failure-path checklist](STAGING_CUSTOMER_PILOT.md#failure-path-checklist) on synthetic records only. Do not inject outages into a live contractor session.

## Backup and restore

The daily timer takes a consistent custom-format PostgreSQL dump, records SHA-256, uploads both to the versioned backup bucket and downloads them for verification. It restores into a disposable, network-isolated pgvector container and checks the migration head and pilot tables before publishing `BackupVerified`. The database backup retention is 35 days. Monitor backup disk use and restore duration because the verified restore runs on the pilot host.

```bash
sudo bash deploy/aws/pilot.sh backup
sudo bash deploy/aws/pilot.sh verify postgresql/YYYYMMDDTHHMMSSZ
```

For service recovery, pick an approved verified backup and restore it into a newly provisioned offline instance/database. Verify application reads, sample project/document/audit counts, migration head, pgvector and compatible evidence version IDs. Evidence uses S3 version history. Rehearse recovery of a deleted synthetic object with a privileged restore operator, compare its content hash, and confirm no other object version changes. Reconcile PostgreSQL and evidence cutoffs before routing users to the replacement. Keep the verified backup key, checksum, timings, scope and any lost-write window in the restricted operations record.

## Hosted smoke and real-provider checklist

Install `httpx`, `Pillow`, `pypdf` and `reportlab` in the operator's Python 3.12 environment from the candidate-approved dependency set. Run from the release directory using the approved host config. The reused smoke script validates public HTTPS with normal trust checks and uses the operator loopback listener for seeding and dependency diagnostics. It creates two synthetic tenants and leaves their audit records for review. All non-passing checks make the command exit nonzero.

```bash
PILOT_DOMAIN=$(sudo sed -n 's/^PILOT_DOMAIN=//p' /etc/changeguard/pilot.env)
sudo /opt/changeguard/smoke-env/bin/python backend/scripts/staging_pilot_smoke.py \
  --env-file /etc/changeguard/pilot.env --secrets-file /run/changeguard/secrets.env \
  --compose-file deploy/aws/compose.yml --project changeguard-hosted \
  --api-url "https://$PILOT_DOMAIN/api/v1" --frontend-url "https://$PILOT_DOMAIN" \
  --internal-api-url http://127.0.0.1:18080/api/v1 \
  --storage-url https://s3.us-east-1.amazonaws.com --report /var/tmp/changeguard-hosted-smoke.json
```

The test covers HTTPS, public liveness, frontend load, CORS, protected operator routes, auth, invitation lifecycle, ZIP and quarantine, worker stages, cited risk and Review Queue inspection, draft conversion, explicit cost and schedule, second-person decisions, feedback, exports and audit correlation. Run deliberate outages and worker interruptions in a separately isolated rehearsal.

- [ ] Run `sudo bash deploy/aws/pilot.sh provider` and verify bounded direct OpenAI LLM and 1,536-dimension embedding calls through the gateway using synthetic input. Verify permitted model names, project attribution and provider cost coverage. Check gateway timeouts and 503 behavior using the controlled fault check.
- [ ] Verify the smoke OCR probe reads its synthetic marker with the runtime Tesseract adapter. Check text blocks for an approved representative scanned document.
- [ ] Verify private S3 put, overwrite denial, byte-exact reads, signed browser download, unsigned denial and deletion/version recovery for a synthetic object.
- [ ] Verify a Redis-backed upload runs on the registered worker and beat completes recovery. Check terminal status on each file and confirm the same API request ID appears in processing events.
- [ ] Confirm the live calls and storage events in the approved providers' consoles. Record date, release, metrics, scope and masked references in a restricted report.

## Customer readiness

- [ ] Approve the AWS spend, region, retention, data processing terms, document sample, rollback owner, and measured success criteria. Check candidate CI and dependency advisories, the host’s SSM controls and the AWS alert destination.
- [ ] Complete hosted synthetic smoke, independent readiness, backup restore, TLS monitoring and alarm delivery sign-off. Collect corroborating pre-pilot baseline and clarify which outcomes will be self-reported.
- [ ] In an SSM operator session, provision the authorized tenant owner, contractor and separate reviewer. Run the same provisioning helper with roles `owner`, `project_manager` and `commercial_manager`. Passwords are prompted on a TTY. Record participant authorization in the private operations record and verify the exact tenant and account scopes.

  ```bash
  sudo bash deploy/aws/pilot.sh compose exec api \
    python scripts/hosted_pilot_provision.py --role project_manager
  ```

- [ ] Verify separate sign-in sessions. Owner creates the pilot, issues project invitations and transfers each code privately. Contractor redeems once, uploads the approved ZIP, inspects evidence and submits a reasoned change. The reviewer follows the separate decision path. Access changes take effect for current sessions.
- [ ] Verify weekly feedback and both reports from their appropriate roles. Include denominators, visible sources, pricing coverage and immutable audit evidence. Keep unknown savings unmeasured and identify estimates as self-reported.
- [ ] Record contractor/operator acceptance, escalation contact and offboarding date. Confirm issued credentials, feedback and exports stay in the approved private channels.

## Rollback

1. Pause intake and grant issuance. Stop edge and beat with `pilot.sh maintenance`, take a verified backup and preserve evidence versions, manifests and timestamps. Allow the worker its normal drain window and stop it before changing images. Pause provider probes during the approved maintenance.
2. Set the previous release symlink and its paired immutable image digests in the root-owned site configuration. For an application rollback, keep migration 0019 and its data. Bring up the previous API, frontend, worker and beat without rerunning a different migration on the active schema. Verify previous-image compatibility on a restored database before choosing that release. Restore routing only after checks on data, authorization, liveness and recovery pass.
3. If a schema downgrade or whole database restore is required, rehearse it in an isolated clone, verify migration and evidence cutoffs, and obtain approval for the write-loss window. Downgrading 0019 drops invitations and feedback. Use a validated replacement database and preserve the original snapshot and versions. Restore compatible application images and confirm login, audit history, provider configuration and permissions before resuming.
4. Keep one beat instance. Retain and compare prior request and recovery records, reacquire a valid cert on standby routing if required, and confirm hosted smoke, alerts and backup verification again before issuing further grants.

If the approved previous images need an application-only restart against 0019, the compatible Compose project can start its application services explicitly after the migration and dependency checks have been run on a clone. Keep normal startup tied to a release configuration that accepts that same head.

```bash
sudo bash deploy/aws/pilot.sh compose up -d --no-build --pull never --no-deps --wait api worker frontend
sudo bash deploy/aws/pilot.sh compose up -d --no-build --pull never --no-deps --wait beat edge
```

## Local validation

The CloudFormation template passed `cfn-lint` for `us-east-1`. Compose rendered with synthetic values and verified the startup order, restricted ports and release metadata. A synthetic SecureString round trip preserved special characters and rejected duplicate secrets without printing values. Caddy config validation and loopback routing tests covered hostname filtering, private health and registration routes, HSTS, client address forwarding and trace header removal. Bash syntax checks passed. The focused backend suite passed 64 tests, including an in-memory Sentry SDK transport test for trace correlation and payload removal. All 22 frontend tests, TypeScript checking, lint for the signup UI change and the production frontend build passed with the hosted settings. AWS resource creation, hosted backup, alarm delivery and live provider validation remain pending.

## File map and limitations

| Files | Changes |
| --- | --- |
| `deploy/aws/cloudformation.json`, `compose.yml`, `Caddyfile`, `postgres-roles.sh`, `pilot.env.example` in the AWS directory | AWS infrastructure, domain and ACM, scoped roles, S3 configuration, Compose, ingress and a separate runtime DB role |
| `deploy/aws/pilot.sh`, `host_ops.py`, two systemd service definitions and three timers | Atomic secret materialization, immutable image control, dependency/provider alerts, PostgreSQL backup and isolated restore |
| `backend/scripts/staging_pilot_smoke.py`, `backend/scripts/hosted_pilot_provision.py` | Hosted mode for the existing workflow, restricted loopback setup and authorized account provisioning |
| `backend/app/core/config.py`, `sentry.py`, `logging.py`, `request_logging.py`, `celery_app.py` in the core directory | Trace sampling, strict Sentry payload policy, release and request correlation and worker telemetry |
| `frontend/Dockerfile`, `frontend/src/app/login/page.tsx`, `.gitattributes` | Configurable pilot signup display and deployment file line endings |
| `backend/tests/test_production_readiness.py`, `DEPLOYMENT_CHECKLIST.md`, `docs/CONTROLLED_PILOT.md`, `docs/DOCKER_DESKTOP_RECOVERY.md`, `docs/HOSTED_CUSTOMER_PILOT.md` | Privacy regression coverage and operator, deployment, incident, verification and rollback guidance |

- The application, database and broker currently share an instance and an AZ. Host failure takes the pilot offline. Extra capacity, a managed multi-AZ database/broker, and separate restore capacity are migration options if the pilot requires higher availability.
- The external evidence origin is S3 regional HTTPS. Existing signed links can remain valid for their TTL after membership removal. S3 version recovery requires a separate privileged operator. The evidence bucket has no automatic customer-data deletion schedule.
- EC2 host identity is separate from S3 application credentials. The scoped S3 key must be rotated. Existing PostgreSQL and Redis credentials need an explicit coordinated rotation procedure.
- The release needs an approved AWS account, hostname, provider credentials and operations destination. None was present for this work. AWS resource creation, public TLS, live providers, alarm delivery and actual contractor participation remain release gates. See the [local verification evidence](STAGING_CUSTOMER_PILOT_VERIFICATION.md).
