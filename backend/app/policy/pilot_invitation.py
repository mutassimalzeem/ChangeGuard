"""One fixed command can consume a grant before the recipient has project access."""

from sqlalchemy import text

REDEEM_PILOT = text("""
    WITH accepted AS (
        UPDATE pilot_invitations i SET accepted_at = clock_timestamp()
        WHERE i.token_digest = :digest AND i.tenant_id = :tenant_id
          AND i.recipient_id = :actor_id AND i.accepted_at IS NULL
          AND i.expires_at > clock_timestamp()
          AND EXISTS (SELECT 1 FROM pilot_onboarding p
                      WHERE p.project_id = i.project_id AND p.tenant_id = i.tenant_id)
        RETURNING i.id, i.tenant_id, i.project_id, i.recipient_id
    ), membership AS (
        INSERT INTO project_memberships (tenant_id, project_id, user_id, is_active)
        SELECT tenant_id, project_id, recipient_id, true FROM accepted
        ON CONFLICT (tenant_id, project_id, user_id) DO UPDATE SET is_active = true
        RETURNING project_id
    )
    SELECT a.id, a.project_id FROM accepted a JOIN membership USING (project_id)
""")
