"""In-container staging probes, scoped database operations and replay dispatch."""

import asyncio
import json
import math
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from threading import Thread
from time import sleep
from unittest.mock import patch
from uuid import UUID, uuid4

import asyncpg
import httpx
from PIL import Image, ImageDraw, ImageFont

from app.ai.gateway.config import RetryPolicy, TaskPolicy, TaskType
from app.ai.gateway.service import ModelGateway
from app.ai.gateway.types import GatewayUnavailableError
from app.core.config import get_settings
from app.core.security import get_password_hash
from app.document_processing.extraction.ocr import TesseractOCR
from app.domain.services.object_storage import ObjectStorageService, StorageError

SMOKE_PREFIX = "cg-smoke-"


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def ocr():
    engine = get_settings()
    check(engine.ocr_provider == "tesseract", "Tesseract is not configured")
    page = Image.new("RGB", (900, 170), "white")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 52)
    ImageDraw.Draw(page).text((20, 35), "STAGING OCR 123", fill="black", font=font)
    image = BytesIO()
    page.save(image, format="PNG")
    blocks = TesseractOCR(engine.ocr_languages).recognize(image.getvalue())
    check(any("STAGING OCR 123" in block.text.upper() for block in blocks), "OCR text mismatch")
    return "Tesseract recognized the synthetic image"


def storage():
    service = ObjectStorageService()
    bucket = get_settings().object_storage_bucket
    key = f"staging-smoke/{uuid4().hex}"
    content = b"ChangeGuard staging storage probe"
    stored = False
    try:
        service.store_original(key, BytesIO(content), "application/octet-stream")
        stored = True
        try:
            service.store_original(key, BytesIO(b"overwrite"), "application/octet-stream")
        except StorageError:
            pass
        else:
            raise RuntimeError("conditional original write allowed overwrite")
        check(service.download_file(key) == content, "original bytes differ")
        signed = service.client.generate_presigned_url(
            "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=30
        )
        with httpx.Client(timeout=8, follow_redirects=False, trust_env=False) as client:
            check(
                client.get(signed.split("?")[0]).status_code == 403, "bucket is publicly readable"
            )
            response = client.get(signed)
            check(
                response.status_code == 200 and response.content == content, "signed read differs"
            )
    finally:
        if stored:
            service.delete_file(key)
            check(not service.file_exists(key), "probe object remains after delete")
    return "S3 create, overwrite protection, authenticated read, unsigned denial, signed read and delete"


def provider(operation):
    settings = get_settings()
    if settings.llm_provider != "openai" or not settings.llm_api_key:
        return None
    gateway = ModelGateway(settings=settings)
    if operation == "embedding":
        vector = gateway.embed(["ChangeGuard synthetic staging probe"]).value[0]
        check(
            len(vector) == 1536 and all(map(math.isfinite, vector)),
            "embedding dimensions or values",
        )
        return "Live model gateway returned a finite 1536-dimensional vector"
    result = gateway.generate(
        TaskType.CLASSIFICATION,
        [{"role": "user", "content": "Reply with only the word READY."}],
        prompt_version="staging-smoke-v1",
    )
    check(result.value.strip().upper() == "READY", "LLM probe response differs")
    return "Live text generation returned the expected marker"


def provider_faults():
    requests = []

    class FaultHandler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - http.server handler interface
            requests.append(self.path)
            if self.path.startswith("/timeout/"):
                sleep(0.7)
                return
            self.send_response(503)
            self.end_headers()

        def log_message(self, format, *args):
            pass

    task = TaskType.CLASSIFICATION
    policy = TaskPolicy(
        model="synthetic",
        timeout=0.2,
        retry_policy=RetryPolicy(
            max_retries=1,
            backoff_seconds=0,
        ),
    )
    settings = get_settings().model_copy(
        update={
            "model_gateway_tasks": {task: policy},
            "llm_provider": "openai",
            "llm_api_key": "synthetic-fault-probe",
        }
    )
    with ThreadingHTTPServer(("127.0.0.1", 0), FaultHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for fault in ("timeout", "unavailable"):
                endpoint = f"http://127.0.0.1:{server.server_port}/{fault}/v1"
                with patch.dict(os.environ, {"OPENAI_BASE_URL": endpoint}):
                    gateway = ModelGateway(settings=settings)
                    try:
                        gateway.generate(
                            task,
                            [{"role": "user", "content": "Synthetic probe"}],
                            prompt_version="staging-fault-v1",
                        )
                    except GatewayUnavailableError as error:
                        check(
                            str(error) == "Model provider request failed",
                            "gateway error is exposed",
                        )
                    else:
                        raise RuntimeError("fault provider returned a successful response")
                check(
                    sum(path.startswith(f"/{fault}/") for path in requests) == 2,
                    "gateway did not make exactly one configured retry",
                )
        finally:
            server.shutdown()
            thread.join()
    return "The gateway retried the SDK timeout and HTTP 503 once each and sanitized the errors"


def worker():
    from app.core.celery_app import celery_app

    with celery_app.connection_for_read(connect_timeout=5) as connection:
        connection.connect()
    inspect = celery_app.control.inspect(timeout=5)
    pings = inspect.ping() or {}
    tasks = inspect.registered() or {}
    for name in pings:
        names = {task.split()[0] for task in tasks.get(name, [])}
        if {
            "app.ingestion.tasks.process_uploaded_file",
            "app.ingestion.tasks.recover_document_queue",
        } <= names:
            return "Broker connected and an active worker registered ingestion and recovery"
    raise RuntimeError("an active worker must register ingestion and recovery")


async def database(operation, payload):
    dsn = str(get_settings().database_url).replace("postgresql+asyncpg:", "postgresql:", 1)
    connection = await asyncpg.connect(dsn, timeout=8, command_timeout=12)
    try:
        if operation == "schema":
            revisions = await connection.fetch("SELECT version_num FROM alembic_version")
            vector = await connection.fetchval(
                "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
            )
            check(
                [row["version_num"] for row in revisions] == ["0019_customer_pilot"], "schema head"
            )
            check(vector is not None, "pgvector is missing")
            return f"0019_customer_pilot and pgvector {vector}"
        return await pilot_database(connection, operation, payload)
    finally:
        await connection.close()


async def pilot_database(db, operation, payload):
    slug = payload["slug"]
    check(slug.startswith(SMOKE_PREFIX), "operator writes require a synthetic smoke tenant")
    tenant = await db.fetchval("SELECT id FROM tenants WHERE slug = $1", slug)
    check(tenant is not None, "smoke tenant does not exist")
    if operation == "seed":
        roles = {"contractor": "project_manager", "approver": "commercial_manager"}
        async with db.transaction():
            for account, role in roles.items():
                await db.execute(
                    """INSERT INTO users (tenant_id,email,full_name,password_hash,role)
                       VALUES ($1,$2,$3,$4,$5)""",
                    tenant,
                    f"{account}@example.com",
                    f"Synthetic {account}",
                    get_password_hash(payload["passwords"][account]),
                    role,
                )
        return "Synthetic contractor and independent reviewer provisioned"
    project = UUID(payload["project"])
    check(
        await db.fetchval(
            "SELECT name FROM projects WHERE tenant_id = $1 AND id = $2", tenant, project
        )
        == slug,
        "operator probe requires the matching synthetic project",
    )
    recipient = await db.fetchval(
        "SELECT id FROM users WHERE tenant_id = $1 AND email = 'contractor@example.com'", tenant
    )
    if operation == "expire":
        status = await db.execute(
            """UPDATE pilot_invitations SET expires_at = clock_timestamp() - interval '1 second'
               WHERE tenant_id = $1 AND project_id = $2 AND recipient_id = $3 AND accepted_at IS NULL""",
            tenant,
            project,
            recipient,
        )
        check(status == "UPDATE 1", "pending invitation missing")
        return "One synthetic grant backdated"
    if operation == "revoke":
        status = await db.execute(
            """UPDATE project_memberships SET is_active=false
               WHERE tenant_id = $1 AND project_id = $2 AND user_id = $3 AND is_active""",
            tenant,
            project,
            recipient,
        )
        check(status == "UPDATE 1", "active membership missing")
        return "One synthetic membership revoked"
    if operation == "snapshot":
        return await snapshot(db, tenant, project, recipient)
    document = UUID(payload["document"])
    check(
        await db.fetchval(
            "SELECT EXISTS(SELECT 1 FROM documents WHERE tenant_id = $1 AND project_id = $2 AND id = $3)",
            tenant,
            project,
            document,
        ),
        "replay document is outside the synthetic project",
    )
    check(operation == "replay", "unknown database probe")
    from app.ingestion.tasks import process_uploaded_file

    return process_uploaded_file.apply_async(args=[str(document), str(tenant)]).id


async def snapshot(db, tenant, project, recipient):
    counts = {}
    for table in ("documents", "project_events", "risks", "audit_events", "change_orders"):
        ids = await db.fetch(
            f"SELECT id FROM {table} WHERE tenant_id = $1 AND project_id = $2 ORDER BY id",
            tenant,
            project,
        )
        counts[table] = [str(row["id"]) for row in ids]
    counts["audit"] = [
        dict(row)
        for row in await db.fetch(
            """SELECT action, entity_id::text, request_id, actor_id::text, details->>'stage' AS stage,
                  details->>'outcome' AS outcome, details->>'attempt' AS attempt
           FROM audit_events WHERE tenant_id = $1 AND project_id = $2 ORDER BY id""",
            tenant,
            project,
        )
    ]
    counts["recipient"] = str(recipient)
    return counts


def main():
    try:
        check(get_settings().environment == "staging", "probe requires a staging runtime")
        operation = sys.argv[1]
        probes = {
            "ocr": ocr,
            "storage": storage,
            "worker": worker,
            "provider-faults": provider_faults,
        }
        if operation in probes:
            result = probes[operation]()
        elif operation in ("embedding", "llm"):
            result = provider(operation)
        else:
            result = asyncio.run(database(operation, json.load(sys.stdin)))
        print(json.dumps(result))  # noqa: T201
        return 0
    except Exception as error:
        # SDK exceptions can contain URLs, headers and request content.
        print(json.dumps({"error_type": type(error).__name__}))  # noqa: T201
        return 1


if __name__ == "__main__":
    sys.exit(main())
