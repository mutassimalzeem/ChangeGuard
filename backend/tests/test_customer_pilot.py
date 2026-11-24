"""Customer participation, privacy and report contracts through the authenticated API."""

import csv
from datetime import UTC, datetime, timedelta
from io import BytesIO, StringIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError
from pypdf import PdfReader
from sqlalchemy import select

from app.api.v1.routes.customer_pilot import monday
from app.core.security import token_hash
from app.domain.models import AuditEvent, PilotInvitation, ProjectMembership, Tenant, User
from app.domain.schemas.customer_pilot import WeeklySurvey
from app.domain.services.pilot_value import export_report, feedback_rows
from tests.test_documents import bearer

ANSWERS = {
    "upload_ease": "5",
    "processing_status_clarity": "4",
    "extracted_field_trust": "3",
    "evidence_link_trust": "4",
    "risk_usefulness": "2",
    "false_positives": "once",
    "false_negatives": "not_observed",
    "review_minutes": 20,
    "saved_minutes": None,
    "approval_experience": "not_observed",
    "missing_features": "Bulk tagging",
    "blocking_issues": "",
    "weekly_use": "yes",
    "willingness_to_pay": "unsure",
    "renewal_outcome": "Shorter review meetings",
}


def test_pdf_is_repeatable_for_the_same_measurements():
    rows = [{"label": "Pilot report", "value": "Final"}, *feedback_rows([])]
    assert export_report(rows, "pdf") == export_report(rows, "pdf")


def test_survey_units_unknowns_and_counts():
    person = uuid4()
    observed = [
        SimpleNamespace(participant_id=person, answers={**ANSWERS, "saved_minutes": v})
        for v in [None, 0]
    ]
    rows = {r["label"]: r["value"] for r in feedback_rows(observed)}
    assert rows["Distinct respondents"] == "1"
    assert rows["Weekly survey responses"] == "2"
    assert rows["Customer feedback / saved minutes"] == "Mean 0.0 minutes (1/2 responses)"
    assert rows["Customer feedback / false negatives"] == "not_observed: 2"
    assert "Bulk tagging" not in str(rows)
    assert "Unmeasured (0/0 responses)" in str(feedback_rows([]))
    for change in [
        {"saved_minutes": -1},
        {"approval_experience": "maybe"},
        {"tenant_id": "other"},
        {"review_minutes": True},
    ]:
        with pytest.raises(ValidationError):
            WeeklySurvey.model_validate({**ANSWERS, **change})


async def test_recipient_activation_feedback_and_exports(client, test_session, tenant, user):
    user.role = "owner"
    foreign = Tenant(name="Other", slug=uuid4().hex)
    test_session.add(foreign)
    await test_session.flush()

    def account(t, role):
        return User(
            tenant_id=t.id,
            email=f"{uuid4().hex}@example.com",
            full_name="Pilot participant",
            password_hash="test",
            role=role,
        )

    recipient, outsider = account(tenant, "site_engineer"), account(foreign, "owner")
    test_session.add_all([recipient, outsider])
    await test_session.flush()
    owner_headers, recipient_headers, foreign_headers = map(bearer, [user, recipient, outsider])
    recipient_email = recipient.email

    async def call(method, path, headers, **kwargs):
        # A real HTTP request receives a fresh session and immutable principal.
        test_session.info.clear()
        return await client.request(method, "/api/v1/pilot" + path, headers=headers, **kwargs)

    created = await call("POST", "/projects", owner_headers, json={"name": "Weekly pilot"})
    project = "/projects/" + created.json()["project_id"]
    week = monday(datetime.now(UTC).date()).isoformat()
    feedback = f"{project}/feedback/{week}"
    invites = f"{project}/invitations"
    accept = "/invitations/accept"

    async def issue():
        result = await call("POST", invites, owner_headers, json={"email": recipient_email})
        assert result.status_code == 201, result.text
        assert result.headers["Cache-Control"] == "no-store"
        return result.json()["token"]

    assert (
        await call("POST", invites, recipient_headers, json={"email": recipient_email})
    ).status_code == 403
    assert (
        await call("POST", invites, foreign_headers, json={"email": recipient_email})
    ).status_code == 404
    first = await issue()
    assert (await call("GET", feedback, recipient_headers)).status_code == 404
    # Expire without sleeping, using the trusted fixture session.
    test_session.info.clear()
    stored = await test_session.scalar(
        select(PilotInvitation).where(PilotInvitation.token_digest == token_hash(first))
    )
    assert stored is not None
    stored.expires_at = datetime.now(UTC) - timedelta(seconds=10)
    await test_session.flush()
    assert (await call("POST", accept, recipient_headers, json={"token": first})).status_code == 404
    replaced = await issue()
    token = await issue()
    for headers, code in [
        (owner_headers, token),
        (foreign_headers, token),
        (recipient_headers, replaced),
    ]:
        assert (await call("POST", accept, headers, json={"token": code})).status_code == 404
    accepted = await call("POST", accept, recipient_headers, json={"token": token})
    assert accepted.status_code == 200, accepted.text
    assert (await call("POST", accept, recipient_headers, json={"token": token})).status_code == 404
    assert (await call("GET", feedback, recipient_headers)).json() == {"submitted": False}
    assert (await call("PUT", feedback, foreign_headers, json=ANSWERS)).status_code == 404
    assert (
        await call("PUT", feedback, recipient_headers, json={"review_minutes": -1})
    ).status_code == 422
    for _ in range(2):
        result = await call("PUT", feedback, recipient_headers, json=ANSWERS)
        assert result.status_code == 200, result.text
    assert (
        await call("PUT", feedback, recipient_headers, json={**ANSWERS, "weekly_use": "no"})
    ).status_code == 409
    assert (await call("GET", feedback, recipient_headers)).json() == {"submitted": True}
    notes = f"{project}/feedback-notes?week={week}"
    assert (await call("GET", notes, recipient_headers)).status_code == 403
    assert (await call("GET", notes, owner_headers)).json()[0]["missing_features"] == "Bulk tagging"
    for kind in ("progress", "final"):
        path = f"{project}/reports/{kind}/"
        assert (await call("GET", path + "csv", recipient_headers)).status_code == 403
        assert (await call("GET", path + "pdf", foreign_headers)).status_code == 404
        report = (await call("GET", path + "json", owner_headers)).json()
        assert {"label": "Weekly survey responses", "value": "1"} in report["rows"]
        assert "Bulk tagging" not in str(report)
        params = {"end": report["end"]}
        export = await call("GET", path + "csv", owner_headers, params=params)
        assert export.headers["Cache-Control"] == "no-store"
        assert list(csv.reader(StringIO(export.text)))[1:] == [
            list(r.values()) for r in report["rows"]
        ]
        pdf = await call("GET", path + "pdf", owner_headers, params=params)
        assert "Weekly survey responses" in "".join(
            p.extract_text() for p in PdfReader(BytesIO(pdf.content)).pages
        )
    test_session.info.clear()
    pending = await issue()
    test_session.info.clear()
    membership = await test_session.scalar(
        select(ProjectMembership).where(ProjectMembership.user_id == recipient.id)
    )
    membership.is_active = False
    await test_session.flush()
    assert (
        await call("POST", accept, recipient_headers, json={"token": pending})
    ).status_code == 404
    assert (await call("GET", feedback, recipient_headers)).status_code == 404
    test_session.info.clear()
    events = list(
        await test_session.scalars(select(AuditEvent).where(AuditEvent.entity_type == "pilot"))
    )
    actions = [e.action for e in events]
    for name, n in [
        ("pilot.invitation.issue", 4),
        ("pilot.invitation.accept", 1),
        ("pilot.feedback.submit", 1),
        ("pilot.report.export", 4),
    ]:
        assert actions.count(name) == n
    assert all(
        e.actor_id and e.request_id and e.project_id and e.tenant_id == tenant.id for e in events
    )
    assert all(token not in str(e.details) and "Bulk tagging" not in str(e.details) for e in events)


async def test_progress_window_and_final_cutoff(client, test_session, project, user):
    from app.domain.models import PilotFeedback, PilotOnboarding

    now = datetime.now(UTC)
    this_week = datetime.combine(monday(now.date()), datetime.min.time(), tzinfo=UTC)
    last_week = this_week - timedelta(days=7)
    project.created_at = last_week - timedelta(days=1)
    user.role = "owner"
    test_session.add(
        PilotOnboarding(project_id=project.id, tenant_id=user.tenant_id, template="construction-v1")
    )
    for week, received in [(last_week, last_week + timedelta(hours=1)), (this_week, this_week)]:
        test_session.add(
            PilotFeedback(
                project_id=project.id,
                tenant_id=user.tenant_id,
                participant_id=user.id,
                week_start=week.date(),
                created_at=received,
                answers=ANSWERS,
            )
        )
    await test_session.flush()
    endpoint = f"/api/v1/pilot/projects/{project.id}/reports"
    headers = bearer(user)
    for kind, end, n in [
        ("progress", now, 1),
        ("final", now, 2),
        ("progress", this_week, 1),
        ("final", this_week, 1),
    ]:
        report = await client.get(
            f"{endpoint}/{kind}/json", headers=headers, params={"end": end.isoformat()}
        )
        assert report.status_code == 200, report.text
        assert {"label": "Weekly survey responses", "value": str(n)} in report.json()["rows"]
    for invalid in [
        now.replace(tzinfo=None),
        now + timedelta(days=1),
        last_week - timedelta(days=10),
    ]:
        rejected = await client.get(
            f"{endpoint}/progress/json", headers=headers, params={"end": invalid.isoformat()}
        )
        assert rejected.status_code == 422
