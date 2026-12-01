"""Security tests for the host-side secret materializer."""

import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

_HOST_OPS_PATH = Path(__file__).resolve().parents[2] / "deploy" / "aws" / "host_ops.py"
_SPEC = importlib.util.spec_from_file_location("changeguard_host_ops", _HOST_OPS_PATH)
assert _SPEC is not None and _SPEC.loader is not None
host_ops = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(host_ops)


def _secrets():
    return {
        "POSTGRES_PASSWORD": "1" * 64,
        "APP_DB_PASSWORD": "2" * 64,
        "REDIS_PASSWORD": "3" * 64,
        "JWT_SECRET": "4" * 64,
        "OBJECT_STORAGE_ACCESS_KEY": "ASIAexample/+=",
        "OBJECT_STORAGE_SECRET_KEY": "example/+=",
        "LLM_API_KEY": "sk-project-example",
        "SENTRY_DSN": "https://example@sentry.example/1",
    }


def test_secret_materializer_writes_compose_and_shell_compatible_values(tmp_path, monkeypatch):
    destination = tmp_path / "secrets.env"
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_secrets())))

    host_ops.write_secrets(str(destination))

    content = destination.read_text(encoding="utf-8")
    assert "OBJECT_STORAGE_SECRET_KEY='example/+='" in content
    assert "LLM_API_KEY='sk-project-example'" in content


@pytest.mark.parametrize("unsafe", ["value'$(touch /tmp/should-not-exist)", "line\nnext"])
def test_secret_materializer_rejects_shell_unsafe_values(tmp_path, monkeypatch, unsafe):
    values = _secrets()
    values["LLM_API_KEY"] = unsafe
    destination = tmp_path / "secrets.env"
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(values)))

    with pytest.raises(ValueError):
        host_ops.write_secrets(str(destination))

    assert not destination.exists()
