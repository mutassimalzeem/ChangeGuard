"""Durable pilot template and checklist, scoped like other project records."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, DateTime, String, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.domain.models.foundation import ProjectRecord, project_constraints, user_reference


class PilotOnboarding(ProjectRecord, Base):
    __tablename__ = "pilot_onboarding"
    __table_args__ = project_constraints(UniqueConstraint("project_id"))
    template: Mapped[str] = mapped_column(String(64))
    completed: Mapped[list] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))


class PilotInvitation(ProjectRecord, Base):
    __tablename__ = "pilot_invitations"
    __table_args__ = project_constraints(
        user_reference("recipient_id"),
        UniqueConstraint("token_digest"),
        UniqueConstraint("project_id", "recipient_id"),
    )
    recipient_id: Mapped[UUID] = mapped_column(Uuid)
    token_digest: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PilotFeedback(ProjectRecord, Base):
    __tablename__ = "pilot_feedback"
    __table_args__ = project_constraints(
        user_reference("participant_id"),
        UniqueConstraint("project_id", "participant_id", "week_start"),
    )
    participant_id: Mapped[UUID] = mapped_column(Uuid)
    week_start: Mapped[date] = mapped_column(Date)
    answers: Mapped[dict] = mapped_column(JSONB)
