"""Render private Compose secrets and publish bounded dependency probes."""

import concurrent.futures
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

SECRET_FIELDS = {
    "POSTGRES_PASSWORD",
    "APP_DB_PASSWORD",
    "REDIS_PASSWORD",
    "JWT_SECRET",
    "OBJECT_STORAGE_ACCESS_KEY",
    "OBJECT_STORAGE_SECRET_KEY",
    "LLM_API_KEY",
    "SENTRY_DSN",
}
RANDOM_FIELDS = {"POSTGRES_PASSWORD", "APP_DB_PASSWORD", "REDIS_PASSWORD", "JWT_SECRET"}
RECOVERY_TASK = "app.ingestion.tasks.recover_document_queue"
HTTP = build_opener(ProxyHandler({}))


def write_secrets(destination):
    values = json.load(sys.stdin)
    if not isinstance(values, dict) or set(values) != SECRET_FIELDS:
        raise ValueError(
            "SecureString must contain exactly the deployment secret fields"
        )
    if any(
        not isinstance(value, str)
        or not value
        or "'" in value
        or any(ord(c) < 32 for c in value)
        for value in values.values()
    ):
        raise ValueError(
            "Each deployment secret must be a nonempty single-line string without apostrophes"
        )
    if any(re.fullmatch(r"[0-9a-f]{64}", values[key]) is None for key in RANDOM_FIELDS):
        raise ValueError(
            "Database, Redis and JWT secrets must be 32 random bytes in lowercase hex"
        )
    if len({values[key] for key in RANDOM_FIELDS}) != len(RANDOM_FIELDS):
        raise ValueError("Supply distinct credentials")
    if not values["SENTRY_DSN"].startswith("https://"):
        raise ValueError("Sentry DSN must use HTTPS")
    path = Path(destination)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as output:
        for key, value in sorted(values.items()):
            output.write(f"{key}='{value}'\n")
        temp = Path(output.name)
    try:
        temp.chmod(0o600)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def check_endpoint(name, key, expected):
    try:
        with HTTP.open(
            f"http://127.0.0.1:18080/api/v1/health/{name}", timeout=7
        ) as response:
            return int(json.load(response).get(key) == expected)
    except (OSError, ValueError):
        return 0


def scheduler_alive(compose):
    try:
        result = subprocess.run(
            [
                *compose,
                "logs",
                "--no-color",
                "--no-log-prefix",
                "--since",
                "210s",
                "worker",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=12,
        )
    except (OSError, subprocess.SubprocessError):
        return 0
    for line in result.stdout.splitlines():
        try:
            record = json.loads(line)
            data = record.get("data", {})
            if (
                record.get("logger") == "celery.app.trace"
                and data.get("name") == RECOVERY_TASK
                and "return_value" in data
            ):
                return 1
        except (ValueError, AttributeError, TypeError):
            continue
    return 0


def metrics(compose):
    checks = {
        "DatabaseReady": ("db", "status", "healthy"),
        "RedisReady": ("redis", "status", "healthy"),
        "ObjectStorageReady": ("storage", "status", "healthy"),
        "WorkerReady": ("worker", "worker", "active"),
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results = {
            metric: pool.submit(check_endpoint, *args)
            for metric, args in checks.items()
        }
        results["RecoveryReady"] = pool.submit(scheduler_alive, compose)
        readiness = {metric: future.result() for metric, future in results.items()}
    print(
        json.dumps(
            [{"MetricName": key, "Value": value} for key, value in readiness.items()]
        )
    )


if __name__ == "__main__":
    try:
        if sys.argv[1] == "secrets":
            write_secrets(sys.argv[2])
        elif sys.argv[1] == "monitor":
            metrics(sys.argv[2:])
        else:
            raise ValueError("Unknown host operation")
    except (OSError, ValueError) as error:
        # Errors from secret parsing can contain input values.
        sys.stderr.write(f"Host operation failed ({type(error).__name__})\n")
        sys.exit(1)
