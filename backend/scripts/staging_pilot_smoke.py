"""Verify a running staging Compose project with a fresh, synthetic contractor tenant."""

import argparse
import csv
import json
import secrets
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from io import BytesIO, StringIO
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
from zipfile import ZipFile

import httpx
from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.pdfgen import canvas

TERMINAL = {"completed", "review_required", "dead_letter", "quarantined"}
LABELS = ("daily-report-a.pdf", "daily-report-b.pdf", "rfi-014.pdf", "drawing-s01.pdf")
PHOTO = "site-photo.png"
BROKEN = "invalid-original.pdf"


class CheckFailed(RuntimeError):
    pass


class Blocked(RuntimeError):
    pass


def check(condition, message):
    if not condition:
        raise CheckFailed(message)


def api(client, method, path, status=200, **kwargs):
    response = client.request(method, path, **kwargs)
    check(
        response.status_code == status,
        f"{method} {urlsplit(path).path} expected HTTP {status}, got {response.status_code}",
    )
    return response


def pdf(lines):
    data = BytesIO()
    document = canvas.Canvas(data, invariant=True)
    for index, line in enumerate(lines):
        document.drawString(54, 780 - index * 19, line)
    document.save()
    return data.getvalue()


def archive(files):
    data = BytesIO()
    with ZipFile(data, "w") as output:
        for name, content in files.items():
            output.writestr(name, content)
    return {"file": ("staging-fixtures.zip", data.getvalue(), "application/zip")}


def log_records(output):
    for line in output.splitlines():
        start = line.find("{")
        if start >= 0:
            try:
                record = json.loads(line[start:])
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def completed_tasks(output, name):
    return {
        row["data"]["id"]
        for row in log_records(output)
        if row.get("logger") == "celery.app.trace"
        and row.get("data", {}).get("name") == name
        and "return_value" in row["data"]
    }


def fixtures():
    def daily(day, cause, activity):
        return pdf(
            [
                "DAILY SITE REPORT",
                f"Report date: {day}",
                "Project: Synthetic Bridge Pilot",
                "Site Engineer: Sample Person",
                f"Work performed: {activity}",
                "Manpower: 12 workers",
                "Weather conditions: Clear",
                f"Delay: Work was delayed by {cause}.",
                "Safety incidents: none",
            ]
        )

    day = datetime.now(UTC).date()
    photo = BytesIO()
    image = Image.new("RGB", (640, 400), "#b5c7d1")
    ImageDraw.Draw(image).rectangle((30, 180, 610, 300), fill="#736154")
    image.save(photo, format="PNG")
    return {
        LABELS[0]: daily(day.isoformat(), "late steel delivery", "West pier reinforcement"),
        LABELS[1]: daily(
            (day - timedelta(days=1)).isoformat(),
            "late concrete delivery",
            "East footing placement",
        ),
        LABELS[2]: pdf(
            [
                "REQUEST FOR INFORMATION",
                "RFI number: RFI-014",
                "Subject: Stair handrail clearance",
                "Question: Confirm the handrail clearance at the north stair.",
                "Status: Open",
            ]
        ),
        LABELS[3]: pdf(
            [
                "STRUCTURAL DRAWING",
                "Drawing number: S-01",
                "Drawing title: North stair section",
                "Revision: A",
                "Scale: 1:50",
                "Issued for construction",
            ]
        ),
        PHOTO: photo.getvalue(),
        BROKEN: b"This invalid PDF is an intentional staging quarantine fixture.",
    }


class Staging:
    def __init__(self, args):
        self.args = args
        self.compose = [
            "docker",
            "compose",
            "--env-file",
            args.env_file,
            "-f",
            args.compose_file,
            "-p",
            args.project,
        ]
        if args.secrets_file:
            self.compose += ["--env-file", args.secrets_file]
        self.slug = "cg-smoke-" + uuid4().hex[:12]
        self.project = None
        self.results = {}
        self.details = {}
        self.tokens = []
        self.clients = []

    def run(self, label, operation):
        try:
            detail = operation()
        except Blocked as error:
            outcome, detail = "BLOCKED", str(error)
        except CheckFailed as error:
            outcome, detail = "FAIL", str(error)
        except Exception as error:
            # Exceptions from HTTP, SDK and Docker can contain credentials and signed queries.
            outcome, detail = "FAIL", type(error).__name__
        else:
            outcome = "PASS"
        detail = detail or "verified"
        self.results[label] = outcome
        self.details[label] = detail
        sys.stdout.write(f"{outcome:7} {label} | {detail}\n")
        sys.stdout.flush()
        return outcome == "PASS"

    def docker(self, *args, payload=None, timeout=100):
        result = subprocess.run(
            [*self.compose, *args],
            input=json.dumps(payload or {}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        check(result.returncode == 0, f"Compose {args[0]} failed (exit {result.returncode})")
        return result.stdout

    def ops(self, name, **kwargs):
        output = self.docker(
            "exec",
            "-T",
            "api",
            "python",
            "scripts/staging_pilot_ops.py",
            name,
            payload={"slug": self.slug, "project": self.project, **kwargs},
            timeout=300,
        )
        return json.loads(output.splitlines()[-1])

    def client(self, base_url=None):
        client = httpx.Client(
            base_url=base_url or self.args.api_url,
            follow_redirects=False,
            timeout=75,
            trust_env=False,
        )
        self.clients.append(client)
        return client

    def services(self, public):
        ready = api(self.operator, "GET", "/health/ready?strict=true").json()
        check(ready["environment"] == "staging" and ready["status"] == "ready", "strict readiness")
        check(
            set(ready["checks"]) == {"database", "redis", "object_storage", "worker"}
            and set(ready["checks"].values()) == {"ok"},
            "strict dependency readiness",
        )
        api(public, "GET", "/health/live")
        for service in ("db", "redis", "storage", "worker"):
            data = api(self.operator, "GET", "/health/" + service).json()
            check(data["status"] == "healthy", "dependency endpoint " + service)
            if service == "worker":
                check(data["worker"] == "active", "worker ping did not respond")
        rows = self.docker("ps", "-a", "--format", "json")
        state = {row["Service"]: row for row in map(json.loads, rows.splitlines())}
        extra = ("edge",) if self.args.internal_api_url else ("minio",)
        for service in ("postgres", "redis", "api", "worker", "beat", "frontend", *extra):
            check(state[service]["Health"] == "healthy", f"Compose health for {service}")
        jobs = ("migrate",) if self.args.internal_api_url else ("storage-init", "migrate")
        for job in jobs:
            check(state[job]["State"] == "exited" and state[job]["ExitCode"] == 0, job)
        front = self.client(self.args.frontend_url)
        login = api(front, "GET", "/login")
        check("text/html" in login.headers["Content-Type"], "frontend login returned HTML")
        if self.args.internal_api_url:
            api(front, "GET", "/register", 404)
            api(public, "GET", "/health/worker", 404)
            api(public, "POST", "/auth/register", 404, json={})
            insecure = self.client(self.args.frontend_url.replace("https://", "http://", 1))
            redirect = insecure.get("/login")
            location = urlsplit(redirect.headers.get("Location", ""))
            check(
                redirect.status_code in {301, 308}
                and location.scheme == "https"
                and location.port in {None, 443}
                and location.hostname == urlsplit(self.args.frontend_url).hostname
                and location.path == "/login",
                "HTTP did not redirect to the expected HTTPS origin",
            )
        preflight = api(
            public,
            "OPTIONS",
            "/auth/login",
            headers={"Origin": self.args.frontend_url, "Access-Control-Request-Method": "POST"},
        )
        check(
            preflight.headers.get("Access-Control-Allow-Origin") == self.args.frontend_url,
            "frontend origin does not match API CORS",
        )

    def wait_for(self, callback, seconds, failure):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            result = callback()
            if result:
                return result
            time.sleep(4)
        raise CheckFailed(failure)

    def trace(self, public):
        request_id = api(public, "GET", "/health/live").headers["X-Request-ID"]

        def captured():
            logs = self.docker("logs", "--no-color", "--tail", "200", "api")
            return any(
                row.get("request_id") == request_id and row.get("trace_id")
                for row in log_records(logs)
            )

        self.wait_for(captured, 25, "API request trace not correlated with its structured log")

    def beat(self):
        def ran():
            beat = self.docker("logs", "--no-color", "--tail", "100", "beat")
            worker = self.docker("logs", "--no-color", "--tail", "300", "worker")
            running = any(row.get("logger") == "celery.beat" for row in log_records(beat))
            return running and completed_tasks(worker, "app.ingestion.tasks.recover_document_queue")

        self.wait_for(ran, 85, "beat recovery did not run on the worker")
        return "Beat published recovery and the worker completed it"

    def create_accounts(self):
        def identity(account):
            return {
                "tenant_slug": self.slug,
                "email": f"{account}@example.com",
                "password": passwords[account],
            }

        passwords = {key: secrets.token_urlsafe(30) for key in ("owner", "contractor", "approver")}
        api(
            self.operator,
            "POST",
            "/auth/register",
            202,
            json={
                **identity("owner"),
                "full_name": "Synthetic operator",
                "tenant_name": self.slug,
            },
        )
        self.ops("seed", passwords={key: passwords[key] for key in ("contractor", "approver")})
        for account in passwords:
            client = self.client()
            session = api(client, "POST", "/auth/login", json=identity(account)).json()
            client.headers["Authorization"] = "Bearer " + session["access_token"]
            setattr(self, account, client)
        foreign = {
            "tenant_slug": self.slug + "-foreign",
            "email": "outsider@example.com",
            "password": secrets.token_urlsafe(30),
        }
        api(
            self.operator,
            "POST",
            "/auth/register",
            202,
            json={
                **foreign,
                "full_name": "Synthetic outsider",
                "tenant_name": foreign["tenant_slug"],
            },
        )
        self.outsider = self.client()
        session = api(self.outsider, "POST", "/auth/login", json=foreign).json()
        self.outsider.headers["Authorization"] = "Bearer " + session["access_token"]
        result = api(self.owner, "POST", "/pilot/projects", 201, json={"name": self.slug})
        self.project = result.json()["project_id"]
        self.pilot = "/pilot/projects/" + self.project
        self.project_path = "/projects/" + self.project
        return f"Synthetic project {self.project}, contractor and separate reviewer authenticated"

    def issue(self, account):
        before = datetime.now(UTC)
        response = api(
            self.owner,
            "POST",
            self.pilot + "/invitations",
            201,
            json={"email": f"{account}@example.com"},
        )
        check(
            response.headers.get("Cache-Control") == "no-store", "invitation response is cacheable"
        )
        issued = response.json()
        expiry = datetime.fromisoformat(issued["expires_at"])
        check(
            before + timedelta(hours=48) <= expiry <= datetime.now(UTC) + timedelta(hours=48),
            "invitation TTL differs from 48 hours",
        )
        self.tokens.append(issued["token"])
        return issued["token"]

    def redeem(self, user, code, status=200):
        response = api(user, "POST", "/pilot/invitations/accept", status, json={"token": code})
        if status == 200:
            check(response.headers.get("Cache-Control") == "no-store", "redemption is cacheable")
            check(response.json()["project_id"] == self.project, "wrong project grant")

    def invitations(self):
        api(self.contractor, "GET", self.project_path, 404)
        api(self.outsider, "GET", self.project_path, 404)
        expired = self.issue("contractor")
        self.ops("expire")
        self.redeem(self.contractor, expired, 404)
        replaced = self.issue("contractor")
        active = self.issue("contractor")
        self.redeem(self.contractor, replaced, 404)
        self.redeem(self.approver, active, 404)
        self.redeem(self.outsider, active, 404)
        self.redeem(self.contractor, active)
        self.redeem(self.contractor, active, 404)
        api(self.contractor, "GET", self.project_path)
        self.redeem(self.approver, self.issue("approver"))
        api(self.approver, "GET", self.project_path)
        return (
            "48-hour TTL, expiry predicate, replacement, recipient binding, one use and membership"
        )

    def upload(self):
        self.files = fixtures()
        result = api(self.contractor, "POST", self.pilot + "/zip", files=archive(self.files)).json()
        rows = {row["file_name"]: row for row in result["items"]}
        check(rows.keys() == self.files.keys(), "missing per-file receipt")
        self.documents = {name: row["document_id"] for name, row in rows.items()}
        check(
            all(rows[name]["status"] == 201 for name in (*LABELS, PHOTO)), "valid member rejected"
        )
        check(rows[BROKEN]["status"] == 422, "invalid original was accepted")
        duplicate = api(
            self.contractor, "POST", self.pilot + "/zip", files=archive(self.files)
        ).json()["items"]
        check(
            len(duplicate) == len(rows) and all(row["status"] == 409 for row in duplicate),
            "duplicate ZIP did not return per-file 409",
        )
        api(
            self.contractor,
            "POST",
            self.pilot + "/zip",
            422,
            files=archive({"../outside.pdf": self.files[LABELS[0]]}),
        )

    def signed(self):
        endpoint = "/documents/" + self.documents[LABELS[0]] + "/download-url"
        api(self.outsider, "GET", endpoint, 404)
        response = api(self.contractor, "GET", endpoint)
        check(response.headers.get("Cache-Control") == "no-store", "signed response is cacheable")
        url = response.json()["url"]
        parsed, origin = urlsplit(url), urlsplit(self.args.storage_url)
        check(
            (parsed.scheme, parsed.netloc) == (origin.scheme, origin.netloc),
            "signer origin differs",
        )
        with httpx.Client(follow_redirects=False, timeout=12, trust_env=False) as client:
            check(client.get(url.split("?")[0]).status_code == 403, "unsigned original is readable")
            reply = client.get(url)
        check(
            reply.status_code == 200 and reply.content == self.files[LABELS[0]],
            "signed original differs",
        )
        api(self.contractor, "GET", "/documents/" + self.documents[BROKEN] + "/download-url", 409)

    def processing(self):
        def documents():
            rows = api(self.contractor, "GET", self.pilot + "/documents").json()
            return rows if all(row["processing_status"] in TERMINAL for row in rows) else None

        self.terminal = self.wait_for(
            documents, self.args.processing_timeout, "documents did not reach terminal processing"
        )
        states = {row["file_name"]: row["processing_status"] for row in self.terminal}
        check(states[BROKEN] == "quarantined", "broken fixture was not quarantined")
        outcome = ", ".join(f"{name}={status}" for name, status in sorted(states.items()))
        failures = [row for row in self.terminal if row["processing_status"] == "dead_letter"]
        if failures:
            if self.results.get("provider LLM") == "BLOCKED" and all(
                "ProviderUnavailable" in (row["error"] or "") for row in failures
            ):
                raise Blocked(outcome)
            raise CheckFailed(outcome)
        return outcome

    def commercial(self):
        if self.results.get("document processing") != "PASS":
            raise Blocked("Cited daily report processing is required")
        page = self.project_path + "/review-queue/workspace"
        api(self.outsider, "GET", page, 404)
        items = api(self.contractor, "GET", page).json()["items"]
        risks = [row for row in items if row.get("risk_type") == "daily_report_delay_without_link"]
        check(len(risks) == 2, "expected two distinct sourced daily report risks")
        timeline = api(self.contractor, "GET", self.project_path + "/timeline").json()["items"]
        check(
            sum(row["event_type"] == "daily_report_delay_without_link" for row in timeline) == 2,
            "timeline lacks the expected delay findings",
        )
        expected = {
            self.documents[LABELS[0]]: "late steel delivery",
            self.documents[LABELS[1]]: "late concrete delivery",
        }
        for risk, decision in zip(risks, ("approve", "reject"), strict=True):
            evidence = api(self.contractor, "GET", f"{page}/risk/{risk['id']}").json()
            citations = evidence["evidence_details"]
            check(
                evidence["evidence_supported"]
                and any(
                    citation["document_id"] in expected
                    and citation["source_page"] == 1
                    and expected[citation["document_id"]] in (citation["source_text_snippet"] or "")
                    for citation in citations
                ),
                "risk lacks the expected page and source quotation",
            )
            draft = api(
                self.contractor,
                "POST",
                f"{self.project_path}/risks/{risk['id']}/change-order-draft",
                201,
                json={"reason": "Checked the synthetic daily report evidence"},
            ).json()
            check(
                draft["amount"] is None and draft["time_impact_days"] is None,
                "draft has automatic cost or schedule values",
            )
            order = "/change-orders/" + draft["id"]
            submit = {"cost_confirmed": True, "reason": "Reviewed synthetic labour and schedule"}
            api(self.contractor, "POST", order + "/submit", 422, json=submit)
            api(
                self.contractor,
                "PATCH",
                order,
                json={
                    "cost_items": [{"description": "Labour", "quantity": "1", "unit_rate": "12"}]
                },
            )
            api(self.contractor, "POST", order + "/submit", 422, json=submit)
            api(self.contractor, "PATCH", order, json={"time_impact_days": 0})
            api(self.contractor, "POST", order + "/submit", json=submit)
            reason = {"reason": "Independent check of the synthetic submission"}
            api(self.contractor, "POST", order + "/" + decision, 403, json=reason)
            result = api(self.approver, "POST", order + "/" + decision, json=reason).json()
            check(
                result["status"] == {"approve": "approved", "reject": "rejected"}[decision],
                "independent outcome differs",
            )

    def reports(self):
        today = datetime.now(UTC).date()
        feedback = self.pilot + "/feedback/" + (today - timedelta(days=today.weekday())).isoformat()
        answers = dict.fromkeys(
            (
                "upload_ease",
                "processing_status_clarity",
                "extracted_field_trust",
                "evidence_link_trust",
                "risk_usefulness",
                "approval_experience",
                "false_positives",
                "false_negatives",
            ),
            "not_observed",
        )
        answers.update(
            review_minutes=0,
            saved_minutes=None,
            missing_features="Synthetic rehearsal",
            blocking_issues="",
            weekly_use="unsure",
            willingness_to_pay="unsure",
            renewal_outcome="",
        )
        api(self.contractor, "PUT", feedback, json=answers)
        api(self.contractor, "PUT", feedback, json=answers)
        api(self.contractor, "PUT", feedback, 409, json={**answers, "weekly_use": "no"})
        check(
            api(self.contractor, "GET", feedback).json() == {"submitted": True}, "feedback receipt"
        )
        for period in ("progress", "final"):
            url = self.pilot + f"/reports/{period}/"
            api(self.contractor, "GET", url + "csv", 403)
            api(self.outsider, "GET", url + "csv", 404)
            report = api(self.owner, "GET", url + "json").json()
            check(
                {"label": "Weekly survey responses", "value": "1"} in report["rows"], "survey count"
            )
            params = {"end": report["end"]}
            export = api(self.owner, "GET", url + "csv", params=params)
            check(export.headers.get("Cache-Control") == "no-store", "CSV cache policy")
            check(
                list(csv.reader(StringIO(export.text)))[1:]
                == [[row["label"], row["value"]] for row in report["rows"]],
                "CSV rows differ",
            )
            output = api(self.owner, "GET", url + "pdf", params=params)
            check(output.headers.get("Cache-Control") == "no-store", "PDF cache policy")
            content = " ".join(
                page.extract_text() for page in PdfReader(BytesIO(output.content)).pages
            )
            check("Weekly survey responses" in content, "PDF text missing")

    def revocation(self):
        pending = self.issue("contractor")
        self.ops("revoke")
        self.redeem(self.contractor, pending, 404)
        api(self.contractor, "GET", self.project_path, 404)
        api(self.contractor, "GET", self.pilot + "/documents", 404)
        if hasattr(self, "documents"):
            path = "/documents/" + self.documents[LABELS[0]] + "/download-url"
            api(self.contractor, "GET", path, 404)

    def audit(self):
        snapshot = self.ops("snapshot")
        rows = snapshot["audit"]
        for action in (
            "pilot.invitation.issue",
            "pilot.invitation.accept",
            "pilot.feedback.submit",
            "pilot.report.export",
            "document.upload",
            "document.processing",
        ):
            check(
                any(row["action"] == action and row["request_id"] for row in rows),
                f"missing request-correlated {action}",
            )
        originals = {
            (row["entity_id"], row["request_id"])
            for row in rows
            if row["action"] == "document.upload" and row["actor_id"] == snapshot["recipient"]
        }
        processing = [row for row in rows if row["action"] == "document.processing"]
        check(
            all((row["entity_id"], row["request_id"]) in originals for row in processing),
            "worker audit is not correlated with contractor upload",
        )
        if self.results.get("commercial workflow") == "PASS":
            for action in ("change_order.submit", "change_order.approved", "change_order.rejected"):
                check(
                    any(
                        row["action"] == action and row["request_id"] and row["actor_id"]
                        for row in rows
                    ),
                    f"missing commercial audit {action}",
                )
        logs = self.docker("logs", "--no-color", "api", "worker", "beat")
        check(all(code not in logs for code in self.tokens), "invitation code found in logs")
        return f"{len(processing)} worker audits correlated with API uploads, code scan clean"

    def restart(self):
        if not hasattr(self, "terminal"):
            raise Blocked("terminal records are required before restart and replay")
        before = self.ops("snapshot")
        self.docker("restart", "worker", timeout=380)

        def healthy():
            rows = self.docker("ps", "--format", "json", "worker")
            return any(json.loads(row)["Health"] == "healthy" for row in rows.splitlines())

        self.wait_for(
            healthy,
            100,
            "worker did not become healthy after restart",
        )
        tasks = [self.ops("replay", document=row["document_id"]) for row in self.terminal]

        def replayed():
            logs = self.docker("logs", "--no-color", "--tail", "200", "worker")
            return set(tasks) <= completed_tasks(logs, "app.ingestion.tasks.process_uploaded_file")

        self.wait_for(replayed, 45, "worker did not acknowledge all replayed documents")
        check(self.ops("snapshot") == before, "replay changed project record or audit identifiers")
        return "Restarted worker consumed replay messages without new scoped record IDs"

    def outage(self, public, service):
        redis_failure = service == "redis"
        name = f"daily-report-{service}-outage.pdf"
        content = pdf(["DAILY SITE REPORT", f"Synthetic {service} dependency rehearsal"])
        expected = 201 if redis_failure else 503
        self.docker("stop", "--timeout", "10", service)
        try:
            ready = api(public, "GET", "/health/ready?strict=true", 503).json()
            dependency = "redis" if redis_failure else "object_storage"
            check(ready["checks"][dependency] == "error", "readiness did not name dependency")
            api(public, "GET", "/health/live")
            response = api(
                self.contractor, "POST", self.pilot + "/zip", files=archive({name: content})
            ).json()["items"][0]
            check(response["status"] == expected, f"unexpected {service} upload receipt")
            rows = api(self.contractor, "GET", self.pilot + "/documents").json()
            found = [row for row in rows if row["file_name"] == name]
            state = "queued" if redis_failure else "failed"
            check(
                len(found) == 1 and found[0]["processing_status"] == state, "durable outage state"
            )
        finally:
            self.docker("start", service)
        self.wait_for(
            lambda: public.get("/health/ready?strict=true").status_code == 200,
            50,
            f"API readiness did not recover after {service} restart",
        )
        if redis_failure:
            self.redis_outage_filename = name
            return "Liveness retained and broker outage left one durable queued row"
        api(self.contractor, "GET", f"/documents/{found[0]['document_id']}/download-url", 409)
        return "Liveness retained, per-file 503 and one failed registry row, no download"

    def redis_recovery(self):
        if not hasattr(self, "redis_outage_filename"):
            raise Blocked("Redis outage did not leave a durable queued row")

        def recovered():
            rows = api(self.contractor, "GET", self.pilot + "/documents").json()
            matches = [row for row in rows if row["file_name"] == self.redis_outage_filename]
            return len(matches) == 1 and matches[0]["processing_status"] in TERMINAL

        self.wait_for(
            recovered, 410, "Beat failed to recover the queued row after the age threshold"
        )
        return "Beat recovered the persisted Redis outage upload"


def validate_origin(url, api_base=False):
    origin = urlsplit(url)
    check(
        origin.hostname is not None
        and not (origin.username or origin.password or origin.query or origin.fragment),
        "invalid staging endpoint",
    )
    check(
        origin.scheme == "https"
        or (origin.scheme == "http" and origin.hostname in {"localhost", "127.0.0.1", "::1"}),
        "use HTTPS for non-loopback staging endpoints",
    )
    check(origin.path == ("/api/v1" if api_base else ""), "unexpected staging endpoint path")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", required=True)
    parser.add_argument("--secrets-file")
    parser.add_argument("--compose-file", default="docker-compose.staging.yml")
    parser.add_argument("--internal-api-url", help="Loopback-only operator API for hosted staging")
    parser.add_argument(
        "--project", required=True, help="Name of the isolated staging Compose project"
    )
    parser.add_argument("--api-url", required=True, help="Absolute staging root including /api/v1")
    parser.add_argument("--frontend-url", required=True)
    parser.add_argument("--storage-url", required=True)
    parser.add_argument("--processing-timeout", type=int, default=420)
    parser.add_argument("--exercise-restart", action="store_true")
    parser.add_argument(
        "--exercise-outages",
        action="store_true",
        help="Stop and restore dependencies on an isolated synthetic stack",
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.internal_api_url:
        internal = urlsplit(args.internal_api_url)
        if internal.scheme != "http" or internal.hostname not in {"127.0.0.1", "::1"}:
            parser.error("The operator API must be an HTTP loopback endpoint")
        if args.api_url != args.frontend_url + "/api/v1" or not all(
            url.startswith("https://")
            for url in (args.api_url, args.frontend_url, args.storage_url)
        ):
            parser.error("Hosted mode requires HTTPS and the same API and frontend origin")
        if args.exercise_outages or args.exercise_restart:
            parser.error("Dependency and worker interruptions require the isolated rehearsal")
        try:
            validate_origin(args.internal_api_url, True)
        except CheckFailed as error:
            parser.error(str(error))
    for url, is_api in (
        (args.api_url, True),
        (args.frontend_url, False),
        (args.storage_url, False),
    ):
        try:
            validate_origin(url, is_api)
        except CheckFailed as error:
            parser.error(str(error))
    stage = Staging(args)
    try:
        public = stage.client()
        stage.operator = stage.client(args.internal_api_url) if args.internal_api_url else public

        def staging_identity():
            identity = api(stage.operator, "GET", "/health").json()
            check(identity.get("environment") == "staging", "API is not running as staging")

        if not stage.run("staging identity", staging_identity):
            return 1
        if (
            not stage.run("service health", lambda: stage.services(public))
            and args.internal_api_url
        ):
            return 1
        if args.internal_api_url:
            stage.run("request trace correlation", lambda: stage.trace(public))
        for label, probe in (
            ("migration status", "schema"),
            ("S3 object lifecycle", "storage"),
            ("broker and worker registration", "worker"),
            ("OCR", "ocr"),
            ("controlled provider timeout and 503", "provider-faults"),
        ):
            stage.run(label, lambda probe=probe: stage.ops(probe))
        stage.run("beat recovery", stage.beat)
        for name in ("embedding", "llm"):

            def provider(name=name):
                detail = stage.ops(name)
                if detail is None:
                    raise Blocked("No approved OpenAI credential configured")
                return detail

            stage.run("provider " + ("LLM" if name == "llm" else name), provider)
        if stage.run("account provisioning", stage.create_accounts) and stage.run(
            "invitations and membership", stage.invitations
        ):
            if stage.run("ZIP receipts and quarantine", stage.upload):
                stage.run("public signed download", stage.signed)
                stage.run("document processing", stage.processing)
                stage.run("commercial workflow", stage.commercial)
            stage.run("feedback and report exports", stage.reports)
            if args.exercise_restart:
                stage.run("worker restart and replay", stage.restart)
            if args.exercise_outages:
                for service in ("redis", "minio"):
                    stage.run(
                        service + " outage", lambda service=service: stage.outage(public, service)
                    )
                stage.run("Redis beat recovery", stage.redis_recovery)
            stage.run("membership revocation", stage.revocation)
            stage.run("API and worker audit correlation", stage.audit)
    finally:
        for client in stage.clients:
            client.close()
        if args.report:
            args.report.write_text(
                json.dumps(
                    {
                        "executed_at_utc": datetime.now(UTC).isoformat(),
                        "synthetic_project": stage.project,
                        "results": stage.results,
                        "details": stage.details,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
    return 0 if stage.results and set(stage.results.values()) == {"PASS"} else 1


if __name__ == "__main__":
    sys.exit(main())
