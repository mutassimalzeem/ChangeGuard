"""Sentry-compatible error tracking and exception telemetry hook."""

from collections.abc import Mapping
from typing import Any, Literal
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.redaction import redact
from app.core.request_logging import request_context

settings = get_settings()
logger = get_logger(__name__)

SentryLevel = Literal["fatal", "critical", "error", "warning", "info", "debug"]

# State
_sentry_initialized = False


def _select(mapping, keys):
    return {key: mapping[key] for key in keys if key in mapping}


def _scrub_sentry_event(event: Any, _hint: Any) -> Any:
    """Allow only correlation, timing and static stack metadata in exported events."""
    safe = _select(
        event,
        (
            "event_id",
            "timestamp",
            "start_timestamp",
            "type",
            "platform",
            "level",
            "sdk",
        ),
    )
    safe.update(environment=settings.environment, release=f"changeguard@{settings.app_version}")
    context = request_context.get() or {}
    tags = {"service": settings.otel_service_name}
    for key in ("tenant_id", "request_id"):
        value = context.get(key) or event.get("tags", {}).get(key)
        if value:
            try:
                tags[key] = str(UUID(str(value)))
            except ValueError:
                continue
    safe["tags"] = tags
    trace_fields = ("trace_id", "span_id", "parent_span_id", "op", "status")
    trace = event.get("contexts", {}).get("trace")
    if trace:
        safe["contexts"] = {"trace": _select(trace, trace_fields)}
    if event.get("type") == "transaction":
        safe["transaction"] = (
            "HTTP request" if trace and trace.get("op") == "http.server" else "Task"
        )
        safe["spans"] = [
            _select(span, (*trace_fields, "start_timestamp", "timestamp"))
            for span in event.get("spans", [])
        ]
    errors = event.get("exception", {}).get("values", [])
    if errors:
        safe["exception"] = {
            "values": [
                {
                    **_select(error, ("type", "module")),
                    "value": "Application exception",
                    "stacktrace": {
                        "frames": [
                            _select(frame, ("module", "function", "lineno", "in_app"))
                            for frame in error.get("stacktrace", {}).get("frames", [])
                        ]
                    },
                }
                for error in errors
            ]
        }
    elif event.get("type") != "transaction":
        safe["message"] = "Application event"
    return safe


def current_trace_id() -> str | None:
    if not _sentry_initialized:
        return None
    from sentry_sdk import get_current_span

    span = get_current_span()
    return span.trace_id if span else None


def init_sentry() -> bool:
    """Initialize Sentry SDK if SENTRY_DSN is configured.

    Returns True if Sentry was initialized, False otherwise.
    """
    global _sentry_initialized

    if not settings.sentry_dsn:
        logger.info(
            "Sentry DSN not configured; using structured logging fallback for error tracking"
        )
        return False

    try:
        import sentry_sdk
        from sentry_sdk.integrations.celery import CeleryIntegration
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration

        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.environment,
            release=f"changeguard@{settings.app_version}",
            traces_sample_rate=settings.sentry_trace_sample_rate,
            send_default_pii=False,
            max_request_body_size="never",
            include_local_variables=False,
            max_breadcrumbs=0,
            default_integrations=False,
            trace_propagation_targets=[],
            before_send=_scrub_sentry_event,
            before_send_transaction=_scrub_sentry_event,
            integrations=[
                StarletteIntegration(transaction_style="endpoint"),
                FastApiIntegration(transaction_style="endpoint"),
                CeleryIntegration(),
            ],
        )
        _sentry_initialized = True
        logger.info(
            "Sentry error tracking initialized",
            environment=settings.environment,
            release=f"changeguard@{settings.app_version}",
        )
        return True
    except ImportError:
        logger.warning(
            "sentry-sdk package is not installed; error tracking will use structured logging fallback"
        )
        return False
    except Exception as exc:
        logger.error("Failed to initialize Sentry SDK", failure_type=type(exc).__name__)
        return False


def is_sentry_active() -> bool:
    """Check if Sentry SDK is active."""
    return _sentry_initialized


def capture_exception(
    exc: BaseException,
    *,
    tags: Mapping[str, Any] | None = None,
    extra: Mapping[str, Any] | None = None,
) -> str:
    """Capture an exception to Sentry or structured logging fallback.

    Returns the event identifier (UUID string).
    """
    event_id = str(uuid4())
    context = request_context.get() or {}

    merged_tags = {
        "environment": settings.environment,
        "service": settings.otel_service_name,
        **{k: str(v) for k, v in (tags or {}).items()},
    }
    if "tenant_id" in context:
        merged_tags["tenant_id"] = str(context["tenant_id"])
    if "request_id" in context:
        merged_tags["request_id"] = str(context["request_id"])

    safe_extra = redact(dict(extra or {}))

    if _sentry_initialized:
        try:
            import sentry_sdk

            with sentry_sdk.push_scope() as scope:
                for k, v in merged_tags.items():
                    scope.set_tag(k, v)
                for k, v in safe_extra.items():
                    scope.set_extra(k, v)
                sentry_event_id = sentry_sdk.capture_exception(exc)
                if sentry_event_id:
                    event_id = str(sentry_event_id)
        except Exception as sentry_err:
            logger.error(
                "Failed sending exception to Sentry", failure_type=type(sentry_err).__name__
            )

    # Always log structured error event
    logger.error(
        "Application error captured",
        action="sentry_error_captured",
        event_id=event_id,
        exception_type=type(exc).__name__,
        tags=merged_tags,
        extra=safe_extra,
    )

    return event_id


def capture_message(
    message: str,
    *,
    level: SentryLevel = "info",
    tags: Mapping[str, Any] | None = None,
    extra: Mapping[str, Any] | None = None,
) -> str:
    """Capture a message event to Sentry or structured logging fallback."""
    event_id = str(uuid4())
    context = request_context.get() or {}

    merged_tags = {
        "environment": settings.environment,
        "service": settings.otel_service_name,
        **{k: str(v) for k, v in (tags or {}).items()},
    }
    if "tenant_id" in context:
        merged_tags["tenant_id"] = str(context["tenant_id"])

    safe_extra = redact(dict(extra or {}))

    if _sentry_initialized:
        try:
            import sentry_sdk

            with sentry_sdk.push_scope() as scope:
                for k, v in merged_tags.items():
                    scope.set_tag(k, v)
                for k, v in safe_extra.items():
                    scope.set_extra(k, v)
                sentry_event_id = sentry_sdk.capture_message(message, level=level)
                if sentry_event_id:
                    event_id = str(sentry_event_id)
        except Exception as sentry_err:
            logger.error("Failed sending message to Sentry", failure_type=type(sentry_err).__name__)

    logger.info(
        "Application message captured",
        action="sentry_message_captured",
        event_id=event_id,
        level=level,
        tags=merged_tags,
        extra=safe_extra,
    )

    return event_id


def set_user_context(user_id: str | None = None, tenant_id: str | None = None) -> None:
    """Set the authenticated user context for error tracking."""
    if _sentry_initialized:
        try:
            import sentry_sdk

            user_data: dict[str, Any] = {}
            if user_id:
                user_data["id"] = str(user_id)
            if tenant_id:
                user_data["tenant_id"] = str(tenant_id)
            sentry_sdk.set_user(user_data)
        except Exception:
            pass


def flush_sentry(timeout: float = 2.0) -> None:
    """Flush pending Sentry events on application shutdown."""
    if _sentry_initialized:
        try:
            import sentry_sdk

            sentry_sdk.flush(timeout=timeout)
        except Exception as exc:
            logger.error("Error flushing Sentry SDK", failure_type=type(exc).__name__)
