"""Privileged operator provisioning for a hosted staging pilot."""

import argparse
import asyncio
import sys
import warnings
from getpass import GetPassWarning, getpass

import asyncpg
import httpx

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.domain.schemas.auth import Register


async def provision(role, identity):
    settings = get_settings()
    if settings.environment != "staging" or settings.debug:
        raise RuntimeError("Operator provisioning requires hosted staging with debug disabled")
    dsn = str(settings.database_url).replace("postgresql+asyncpg:", "postgresql:", 1)
    connection = await asyncpg.connect(dsn, timeout=8, command_timeout=12)
    try:
        row = await connection.fetchrow(
            "SELECT id,status FROM tenants WHERE slug = $1", identity.tenant_slug
        )
        if role != "owner":
            if row is None or row["status"] != "active":
                raise RuntimeError("An active tenant must exist before adding its participants")
            await connection.execute(
                """INSERT INTO users (tenant_id,email,full_name,password_hash,role)
                   VALUES ($1,$2,$3,$4,$5)""",
                row["id"],
                str(identity.email),
                identity.full_name,
                get_password_hash(identity.password.get_secret_value()),
                role,
            )
            return
        if row is not None:
            raise RuntimeError("The tenant already exists")
        async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
            response = await client.post(
                "http://127.0.0.1:8000/api/v1/auth/register",
                json={
                    **identity.model_dump(mode="json", exclude={"password"}),
                    "password": identity.password.get_secret_value(),
                },
            )
            if response.status_code != 202:
                raise RuntimeError("The registration request failed")
        match = await connection.fetchval(
            """SELECT EXISTS(SELECT 1 FROM users JOIN tenants ON tenants.id=users.tenant_id
               WHERE tenants.slug=$1 AND users.email=$2 AND users.role='owner')""",
            identity.tenant_slug,
            str(identity.email),
        )
        if not match:
            raise RuntimeError("Tenant owner provisioning could not be confirmed")
    finally:
        await connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--role", choices=("owner", "project_manager", "commercial_manager"), required=True
    )
    args = parser.parse_args()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            slug = input("Tenant slug: ").strip()
            tenant_name = input("Tenant name: ").strip() if args.role == "owner" else slug
            email = input("Account email: ").strip()
            full_name = input("Account name: ").strip()
            password = getpass("Account password: ")
            if password != getpass("Repeat password: "):
                raise RuntimeError("Password confirmation differs")
        identity = Register(
            tenant_slug=slug,
            tenant_name=tenant_name,
            email=email,
            full_name=full_name,
            password=password,
        )
        asyncio.run(provision(args.role, identity))
    except Exception as error:
        sys.stderr.write(f"Provisioning failed ({type(error).__name__})\n")
        return 1
    sys.stdout.write("Account provisioned. Verify sign-in in a separate session.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
