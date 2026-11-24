"""Pilot participation and weekly customer feedback."""

import secrets
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import require_permission, require_rate_limit
from app.api.v1.routes.pilot import audit, pilot_project
from app.core.database import get_session
from app.core.security import token_hash
from app.domain.models import PilotFeedback, PilotInvitation, PilotOnboarding, User
from app.domain.schemas.customer_pilot import WeeklySurvey
from app.domain.services.pilot_metrics import PilotMetricsService
from app.domain.services.pilot_value import export_report, feedback_rows, report_rows
from app.policy.permissions import Action
from app.policy.pilot_invitation import REDEEM_PILOT

router = APIRouter(prefix="/pilot", tags=["customer-pilot"])
member = Depends(require_permission(Action.PROJECT_READ))
manage = Depends(require_permission(Action.MEMBERS_MANAGE))
measure = [
    Depends(require_permission(Action.FINANCIAL_READ)),
    Depends(require_permission(Action.AUDIT_READ)),
    Depends(
        require_rate_limit(requests=20, window_seconds=60, endpoint_tag="customer_pilot_reports")
    ),
]
private = {"Cache-Control": "no-store"}


class InvitationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr = Field(max_length=320)


class Redemption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: Annotated[SecretStr, Field(min_length=43, max_length=43)]


async def lock_pilot(session, project_id, user):
    project = await pilot_project(project_id, session, user)
    await session.scalar(
        select(PilotOnboarding.id)
        .where(
            PilotOnboarding.project_id == project_id, PilotOnboarding.tenant_id == user.tenant_id
        )
        .with_for_update()
    )
    return project


@router.post("/projects/{project_id}/invitations", status_code=201)
async def issue(
    project_id: UUID,
    payload: InvitationRequest,
    request: Request,
    response: Response,
    user=manage,
    session=Depends(get_session),
):
    await lock_pilot(session, project_id, user)
    recipient = await session.scalar(
        select(User).where(
            User.tenant_id == user.tenant_id, User.email == payload.email.casefold(), User.is_active
        )
    )
    if recipient is None:
        raise HTTPException(404, "Active tenant account not found")
    invitation = await session.scalar(
        select(PilotInvitation)
        .where(
            PilotInvitation.project_id == project_id, PilotInvitation.recipient_id == recipient.id
        )
        .with_for_update()
    )
    if invitation is None:
        invitation = PilotInvitation(
            id=uuid4(), tenant_id=user.tenant_id, project_id=project_id, recipient_id=recipient.id
        )
        session.add(invitation)
    token = secrets.token_urlsafe(32)
    invitation.token_digest = token_hash(token)
    invitation.expires_at = datetime.now(UTC) + timedelta(hours=48)
    invitation.accepted_at = None
    audit(
        session,
        user,
        project_id,
        "pilot.invitation.issue",
        {
            "record_id": str(invitation.id),
            "recipient_id": str(recipient.id),
            "expires_at": invitation.expires_at.isoformat(),
        },
        request,
    )
    await session.commit()
    response.headers.update(private)
    return {"token": token, "expires_at": invitation.expires_at}


@router.post(
    "/invitations/accept",
    dependencies=[
        Depends(require_rate_limit(requests=12, window_seconds=60, endpoint_tag="pilot_redeem"))
    ],
)
async def accept(
    payload: Redemption,
    request: Request,
    response: Response,
    user=member,
    session=Depends(get_session),
):
    result = (
        await session.execute(
            REDEEM_PILOT, {"digest": token_hash(payload.token.get_secret_value())}
        )
    ).one_or_none()
    if result is None:
        raise HTTPException(
            404,
            "Invitation unavailable for this account. Ask your pilot administrator for a new code.",
        )
    audit(
        session,
        user,
        result.project_id,
        "pilot.invitation.accept",
        {"record_id": str(result.id)},
        request,
    )
    await session.commit()
    response.headers.update(private)
    return {"project_id": str(result.project_id)}


def monday(day):
    return day - timedelta(days=day.weekday())


def validate_week(week, project):
    if week.weekday() != 0 or not monday(project.created_at.date()) <= week <= monday(
        datetime.now(UTC).date()
    ):
        raise HTTPException(422, "Select the Monday of a week during this pilot")


def personal_feedback(project_id, user, week):
    return select(PilotFeedback).where(
        PilotFeedback.project_id == project_id,
        PilotFeedback.tenant_id == user.tenant_id,
        PilotFeedback.participant_id == user.id,
        PilotFeedback.week_start == week,
    )


@router.get("/projects/{project_id}/feedback/{week}")
async def feedback_status(
    project_id: UUID, week: date, response: Response, user=member, session=Depends(get_session)
):
    project = await pilot_project(project_id, session, user)
    validate_week(week, project)
    existing = await session.scalar(personal_feedback(project_id, user, week))
    response.headers.update(private)
    return {"submitted": existing is not None}


@router.put("/projects/{project_id}/feedback/{week}")
async def submit_feedback(
    project_id: UUID,
    week: date,
    payload: WeeklySurvey,
    request: Request,
    response: Response,
    user=member,
    session=Depends(get_session),
):
    project = await lock_pilot(session, project_id, user)
    validate_week(week, project)
    existing = await session.scalar(personal_feedback(project_id, user, week))
    answers = payload.model_dump()
    response.headers.update(private)
    if existing is not None:
        if existing.answers != answers:
            raise HTTPException(409, "Feedback was already submitted for this week")
        return {"submitted": True}
    record = PilotFeedback(
        id=uuid4(),
        tenant_id=user.tenant_id,
        project_id=project_id,
        participant_id=user.id,
        week_start=week,
        answers=answers,
    )
    session.add(record)
    audit(
        session,
        user,
        project_id,
        "pilot.feedback.submit",
        {"record_id": str(record.id), "week_start": week.isoformat()},
        request,
    )
    await session.commit()
    return {"submitted": True}


@router.get("/projects/{project_id}/feedback-notes", dependencies=measure)
async def feedback_notes(
    project_id: UUID, week: date, response: Response, user=member, session=Depends(get_session)
):
    project = await pilot_project(project_id, session, user)
    validate_week(week, project)
    records = await session.scalars(
        select(PilotFeedback)
        .where(
            PilotFeedback.project_id == project_id,
            PilotFeedback.tenant_id == user.tenant_id,
            PilotFeedback.week_start == week,
        )
        .order_by(PilotFeedback.id)
    )
    response.headers.update(private)
    return [
        {key: r.answers[key] for key in ("missing_features", "blocking_issues", "renewal_outcome")}
        for r in records
    ]


@router.get("/projects/{project_id}/reports/{kind}/{format}", dependencies=measure)
async def customer_report(
    project_id: UUID,
    kind: Literal["progress", "final"],
    format: Literal["json", "csv", "pdf"],
    request: Request,
    end: datetime | None = None,
    user=member,
    session=Depends(get_session),
):
    project = await pilot_project(project_id, session, user)
    now = datetime.now(UTC)
    if end is not None and (end.tzinfo is None or end > now):
        raise HTTPException(422, "Choose a past or current timezone-aware cutoff")
    if end is not None and end < project.created_at:
        raise HTTPException(422, "Report cutoff precedes pilot creation")
    cutoff = end.astimezone(UTC) if end is not None else now
    # At midnight Monday a completed week can be requested using its exclusive end.
    start = None
    if kind == "progress":
        start_day = monday((cutoff - timedelta(microseconds=1)).date())
        start = datetime.combine(start_day, datetime.min.time(), tzinfo=UTC)
    report = await PilotMetricsService(session, user).report(project_id, start, cutoff)
    query = select(PilotFeedback).where(
        PilotFeedback.project_id == project_id,
        PilotFeedback.tenant_id == user.tenant_id,
        PilotFeedback.created_at < cutoff,
    )
    if start is not None:
        query = query.where(PilotFeedback.week_start == start.date())
    responses = list(
        await session.scalars(query.order_by(PilotFeedback.week_start, PilotFeedback.id))
    )
    rows = [
        {"label": "Pilot report", "value": kind.capitalize()},
        *report_rows(report),
        *feedback_rows(responses),
    ]
    headers = dict(private)
    if format == "json":
        return JSONResponse({"end": report.end.isoformat(), "rows": rows}, headers=headers)
    content = await run_in_threadpool(export_report, rows, format)
    audit(
        session,
        user,
        project_id,
        "pilot.report.export",
        {"kind": kind, "format": format, "end": report.end.isoformat()},
        request,
    )
    await session.commit()
    headers["Content-Disposition"] = f'attachment; filename="pilot-{kind}-{project_id}.{format}"'
    return Response(
        content, headers=headers, media_type={"csv": "text/csv", "pdf": "application/pdf"}[format]
    )
