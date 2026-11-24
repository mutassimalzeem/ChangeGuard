"""Recipient-bound pilot invitations and immutable weekly feedback."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0019_customer_pilot"
down_revision = "0018_review_workspace"
branch_labels = None
depends_on = None


def create_record(table, user_column, *fields):
    op.create_table(
        table,
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column(user_column, sa.Uuid(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "tenant_id"], ["projects.id", "projects.tenant_id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            [user_column, "tenant_id"], ["users.id", "users.tenant_id"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint("id", "tenant_id"),
        sa.UniqueConstraint("id", "project_id", "tenant_id"),
        *fields,
    )
    for column in ("tenant_id", "project_id", "created_at"):
        op.create_index(f"ix_{table}_{column}", table, [column])
    op.execute(
        f"CREATE TRIGGER trg_{table}_updated_at BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION changeguard_set_updated_at()"
    )


def upgrade():
    create_record(
        "pilot_invitations",
        "recipient_id",
        sa.Column("token_digest", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("token_digest"),
        sa.UniqueConstraint("project_id", "recipient_id"),
    )
    create_record(
        "pilot_feedback",
        "participant_id",
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("answers", JSONB(), nullable=False),
        sa.UniqueConstraint("project_id", "participant_id", "week_start"),
    )
    op.execute(
        "CREATE TRIGGER pilot_feedback_immutable BEFORE UPDATE OR DELETE ON pilot_feedback FOR EACH ROW EXECUTE FUNCTION changeguard_review_audit_immutable()"
    )
    op.execute(
        "CREATE TRIGGER pilot_audit_immutable BEFORE UPDATE OR DELETE ON audit_events FOR EACH ROW WHEN (OLD.entity_type = 'pilot') EXECUTE FUNCTION changeguard_review_audit_immutable()"
    )

    op.execute("""
        CREATE FUNCTION changeguard_expire_pilot_grant() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE member project_memberships%ROWTYPE;
        BEGIN
            IF TG_OP = 'DELETE' THEN member := OLD; ELSE member := NEW; END IF;
            UPDATE pilot_invitations SET expires_at = LEAST(expires_at, clock_timestamp())
            WHERE project_id = member.project_id AND tenant_id = member.tenant_id
              AND recipient_id = member.user_id AND accepted_at IS NULL;
            RETURN NULL;
        END $$""")
    op.execute("""CREATE TRIGGER pilot_member_deactivated AFTER INSERT OR UPDATE OF is_active ON project_memberships
        FOR EACH ROW WHEN (NOT NEW.is_active)
        EXECUTE FUNCTION changeguard_expire_pilot_grant()""")
    op.execute("""CREATE TRIGGER pilot_member_removed AFTER DELETE ON project_memberships
        FOR EACH ROW EXECUTE FUNCTION changeguard_expire_pilot_grant()""")


def downgrade():
    op.execute("DROP TRIGGER pilot_member_deactivated ON project_memberships")
    op.execute("DROP TRIGGER pilot_member_removed ON project_memberships")
    op.execute("DROP FUNCTION changeguard_expire_pilot_grant()")
    op.execute("DROP TRIGGER pilot_audit_immutable ON audit_events")
    op.drop_table("pilot_feedback")
    op.drop_table("pilot_invitations")
