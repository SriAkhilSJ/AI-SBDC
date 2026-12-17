"""Unit tests for fail-closed config, safe error envelopes, allowlisted logging, and metrics (NFR1, NFR7)."""

from __future__ import annotations

import io
import json
import logging

import pytest

from app import config as config_module
from app.config import ConfigError, Settings, load_settings
from app.domain.cursor import generate_capability, make_cursor, run_ref_for
from app.observability.errors import (
    ALLOWED_ERROR_CODES,
    AppError,
    FieldError,
    conflict,
    deletion_incomplete,
    invalid_state,
    not_found,
    pdf_unavailable,
    plan_version_conflict,
    safe_message_for,
    unauthorized_run,
    validation_error,
)
from app.observability.logging import (
    ALLOWED_LOG_FIELDS,
    SafeLogger,
    configure_stdlib_logging,
)
from app.observability.metrics import MetricsRegistry
from app.persistence.db import Database
from tests.support.doubles import FakeClock
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)

VALID_SECRET = "x" * 40
VALID_DB = "postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test"


def _env(**overrides: str | None) -> dict[str, str]:
    env = {"SBDC_CURSOR_SECRET": VALID_SECRET, "SBDC_DATABASE_URL": VALID_DB}
    for key, value in overrides.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    return env


def test_load_settings_valid_minimal_and_updates() -> None:
    """NFR7.4: valid environment loads defaults, explicit origin, and approved provider config."""
    settings = load_settings(_env())
    assert settings.cursor_secret == VALID_SECRET
    assert settings.database_schema == "public"
    assert settings.provider_configured is False
    assert settings.has_provider_config is False
    assert settings.allowed_origin is None
    assert settings.web_transport == "unavailable"

    full = load_settings(
        _env(
            SBDC_DATABASE_SCHEMA="custom_schema",
            SBDC_PROVIDER_API_KEY="key-value",
            SBDC_PROVIDER_BASE_URL="https://provider.example/v1",
            SBDC_PROVIDER_MODEL="model-a",
            SBDC_RUNTIME_BASE_URL="http://127.0.0.1:8000/api/v2",
            SBDC_ALLOWED_ORIGIN="https://desk.example.com/",
            SBDC_PDF_ADAPTER_SECRET="pdf-secret",
            SBDC_PDF_RENDERER_URL="https://desk.example.com/api/v2/report/pdf",
        )
    )
    assert full.database_schema == "custom_schema"
    assert full.provider_configured is True and full.has_provider_config is True
    assert full.allowed_origin == "https://desk.example.com"
    assert full.runtime_base_url == "http://127.0.0.1:8000/api/v2"
    assert full.pdf_renderer_url == "https://desk.example.com/api/v2/report/pdf"
    # repr hides secrets.
    assert "key-value" not in repr(full) and "pdf-secret" not in repr(full)


def test_load_settings_fails_closed_for_missing_or_weak_secret_without_echoing_value() -> (
    None
):
    """NFR1.1/NFR7.4: missing/weak SBDC_CURSOR_SECRET fails closed naming key/expected form only."""
    for secret in (None, "", "short-secret-value"):
        with pytest.raises(ConfigError) as excinfo:
            load_settings(_env(SBDC_CURSOR_SECRET=secret))
        message = str(excinfo.value)
        assert "SBDC_CURSOR_SECRET" in message
        assert "32" in message
        assert "short-secret-value" not in message
        assert excinfo.value.key == "SBDC_CURSOR_SECRET"


def test_load_settings_validates_database_schema_origins_urls_and_provider_pairs() -> (
    None
):
    """NFR7.4/C-11: malformed config values fail closed safely; no wildcard CORS."""
    cases = [
        (_env(SBDC_DATABASE_URL=None), "SBDC_DATABASE_URL"),
        (_env(SBDC_DATABASE_URL="mysql://user:pass@host/db"), "SBDC_DATABASE_URL"),
        (_env(SBDC_DATABASE_SCHEMA="bad-schema"), "SBDC_DATABASE_SCHEMA"),
        (_env(SBDC_PROVIDER_API_KEY="key"), "SBDC_PROVIDER_BASE_URL"),
        (
            _env(SBDC_PROVIDER_BASE_URL="https://provider.example/v1"),
            "SBDC_PROVIDER_API_KEY",
        ),
        (
            _env(
                SBDC_PROVIDER_API_KEY="k", SBDC_PROVIDER_BASE_URL="https://p.example/v1"
            ),
            "SBDC_PROVIDER_MODEL",
        ),
        (
            _env(
                SBDC_PROVIDER_API_KEY="k",
                SBDC_PROVIDER_BASE_URL="ftp://p.example",
                SBDC_PROVIDER_MODEL="m",
            ),
            "SBDC_PROVIDER_BASE_URL",
        ),
        (_env(SBDC_ALLOWED_ORIGIN="*"), "SBDC_ALLOWED_ORIGIN"),
        (
            _env(SBDC_ALLOWED_ORIGIN="https://desk.example.com/path"),
            "SBDC_ALLOWED_ORIGIN",
        ),
        (_env(SBDC_RUNTIME_BASE_URL="not-a-url"), "SBDC_RUNTIME_BASE_URL"),
        (_env(SBDC_PDF_RENDERER_URL="ftp://x"), "SBDC_PDF_RENDERER_URL"),
        (_env(SBDC_WEB_TRANSPORT="live"), "SBDC_WEB_TRANSPORT"),
    ]
    for env, key in cases:
        with pytest.raises(ConfigError) as excinfo:
            load_settings(env)
        assert excinfo.value.key == key
        assert key in str(excinfo.value)
        assert "sbdc_v2_test" not in str(excinfo.value)
        assert "password" not in str(excinfo.value).lower()

    settings = load_settings(_env(SBDC_DATABASE_URL=None), require_database=False)
    assert settings.database_url == ""

    settings_with_schema = Settings(
        cursor_secret=VALID_SECRET,
        database_url=VALID_DB,
        database_schema="bad-schema",
    )
    with pytest.raises(ConfigError) as excinfo:
        Database(
            settings_with_schema.database_url,
            schema=settings_with_schema.database_schema,
        )
    assert excinfo.value.key == "SBDC_DATABASE_SCHEMA"


def test_app_error_envelope_allowlists_codes_fields_and_recovery_actions() -> None:
    """NFR7.2: errors map to safe allowlisted envelope with static messages and no internals."""
    error = AppError(
        code="not_a_real_code",
        status_code=500,
        message=None,
        recovery_action="not_real",
        fields=[
            FieldError("idea", "bogus", "bad"),
            FieldError("place", "place_required", "required"),
        ],
        extra={"remaining_categories": ["plan"], "ignored": {"nested": 1}},
    )
    envelope = error.to_envelope()["error"]
    assert error.code == "internal_error"
    assert envelope["code"] == "internal_error"
    assert envelope["retryable"] is False
    assert "recovery_action" not in envelope
    assert envelope["fields"][0]["code"] == "invalid"
    assert envelope["fields"][1]["code"] == "place_required"
    assert envelope["remaining_categories"] == ["plan"]
    assert "ignored" not in envelope
    assert set(envelope) <= {
        "code",
        "message",
        "retryable",
        "recovery_action",
        "fields",
        "remaining_categories",
    }
    for code in ALLOWED_ERROR_CODES:
        assert safe_message_for(code)


def test_error_helper_constructors_map_status_codes_and_recovery_actions() -> None:
    """C-01 error table: helpers return documented statuses/codes/retryability."""
    assert validation_error().status_code == 400
    assert (
        validation_error(
            "bad", status_code=422, fields=[FieldError("place", "place_required", "x")]
        ).status_code
        == 422
    )
    assert unauthorized_run().status_code == 401
    assert not_found().status_code == 404
    conflict_error = conflict("busy", retryable=True, recovery_action="retry")
    assert conflict_error.status_code == 409 and conflict_error.retryable is True
    assert (
        invalid_state().code == "invalid_state" and invalid_state().status_code == 409
    )
    assert plan_version_conflict().code == "plan_version_conflict"
    incomplete = deletion_incomplete(["plan", "evidence"])
    assert incomplete.status_code == 503 and incomplete.retryable is True
    assert incomplete.recovery_action == "retry_delete"
    assert incomplete.to_envelope()["error"]["remaining_categories"] == [
        "plan",
        "evidence",
    ]
    unavailable = pdf_unavailable()
    assert unavailable.status_code == 503 and unavailable.recovery_action == "retry"


def test_safe_logger_emits_only_allowlisted_fields_and_keyed_run_ref() -> None:
    """NFR7.1/BR4.4: logs strip unknown/raw fields and replace run_id with a keyed run_ref."""
    secret = "unit-log-secret-that-is-at-least-32-bytes-long"
    logger = SafeLogger(secret=secret, stream=io.StringIO())
    token = generate_capability()
    logger.log(
        "state_transition",
        run_id=token,
        stage="execution",
        step="audit",
        transition_from="executing",
        transition_to="auditing",
        error_code="internal_error",
        duration_ms=12,
        raw_idea="SENTINEL-IDEA",
        authorization="Bearer abc",
        body={"x": 1},
    )
    records = logger.captured_records()
    assert len(records) == 1
    record = records[0]
    assert set(record) <= ALLOWED_LOG_FIELDS
    assert record["run_ref"] == run_ref_for(secret, token)
    assert token not in json.dumps(record)
    assert "SENTINEL" not in json.dumps(record)
    assert (
        "raw_idea" not in record
        and "authorization" not in record
        and "body" not in record
    )
    logger.log("not_an_event", status="x")
    assert logger.captured_records()[-1]["event"] == "error_raised"
    explicit = logger.log("request_completed", run_ref="hashed_ref", status=200)
    assert explicit["run_ref"] == "hashed_ref"
    logger.clear()
    assert logger.captured_records() == []


def test_stdlib_logging_formatter_strips_exc_info_and_unknown_content() -> None:
    """NFR7.1: stdlib logging path emits allowlisted JSON only and never tracebacks."""
    stream = io.StringIO()
    std_logger = configure_stdlib_logging(stream)
    try:
        raise RuntimeError("SENTINEL-STACK-TRACE")
    except RuntimeError:
        std_logger.exception("Some raw message SENTINEL")
    std_logger.info("startup_ready")
    output = stream.getvalue().strip().splitlines()
    assert len(output) >= 2
    for line in output:
        parsed = json.loads(line)
        assert set(parsed) == {"timestamp", "level", "event"}
        assert "SENTINEL" not in line
        assert "Traceback" not in line
    std_logger.handlers.clear()


def test_stdlib_logging_disables_uvicorn_access_logger_and_never_emits_query_cursors() -> (
    None
):
    """BR4.4/NFR1.7: uvicorn access logging is disabled so SSE cursor query strings never leak."""
    stream = io.StringIO()
    configure_stdlib_logging(stream)
    access_logger = logging.getLogger("uvicorn.access")
    assert access_logger.disabled is True
    assert access_logger.isEnabledFor(logging.INFO) is False
    cursor_sentinel = "v1.1.SENTINEL-CURSOR-QUERY-VALUE"
    access_logger.info(
        '127.0.0.1 - "GET /api/v2/runs/events?cursor=%s HTTP/1.1" 200',
        cursor_sentinel,
    )
    assert cursor_sentinel not in stream.getvalue()
    logging.getLogger("sbdc.runtime").handlers.clear()


async def test_sse_request_with_cursor_leaves_no_cursor_in_captured_logs(
    harness: Harness,
) -> None:
    """BR4.4: an authenticated SSE request with ?cursor= logs only route template, never the cursor."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    rejected = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert rejected.status_code == 200
    cursor = make_cursor(harness.settings.cursor_secret, token, 1)
    stream_response = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": cursor},
        headers=bearer_headers(token),
    )
    assert stream_response.status_code == 200
    records = harness.logger.captured_records()
    assert any(
        record.get("event") == "request_completed"
        and record.get("route_template") == "/api/v2/runs/events"
        and record.get("status") == 200
        for record in records
    )
    blob = json.dumps(records, default=str)
    assert cursor not in blob
    assert token not in blob
    assert "cursor=" not in blob
    access_logger = logging.getLogger("uvicorn.access")
    assert access_logger.disabled is True
    assert not access_logger.isEnabledFor(logging.CRITICAL)


def test_metrics_registry_bounds_labels_and_histogram_samples() -> None:
    """NFR7.3: counters/histograms accept allowlisted labels only and reset cleanly."""
    metrics = MetricsRegistry()
    metrics.increment(
        "custom_total", 2, stage="planning", run_id="raw-should-be-dropped", secret="x"
    )
    assert metrics.counter_value("custom_total", stage="planning") == 2
    # Disallowed labels are ignored, so raw ids never enter metric label cardinality.
    assert "raw-should-be-dropped" not in json.dumps(metrics.snapshot())
    assert "secret" not in json.dumps(metrics.snapshot())
    metrics.record_error("source_blocked")
    metrics.record_transition("planning", "awaiting_approval")
    metrics.record_tool_status("completed")
    metrics.record_outcome("COMPLETED")
    metrics.record_event(run_id=generate_capability())
    assert metrics.counter_value("errors_total", error_code="source_blocked") == 1
    assert (
        metrics.counter_value(
            "state_transitions_total",
            transition="planning->awaiting_approval",
            from_state="planning",
            to_state="awaiting_approval",
        )
        == 1
    )
    assert metrics.counter_value("tool_invocations_total", status="completed") == 1
    assert metrics.counter_value("run_outcomes_total", outcome="COMPLETED") == 1
    assert metrics.counter_value("events_appended_total") == 1
    for index in range(1005):
        metrics.observe_duration_ms("latency_ms", index, route_template="/api/v2/runs")
    samples = metrics.histogram_samples("latency_ms", route_template="/api/v2/runs")
    assert len(samples) == 1000 and samples[0] == 0 and samples[-1] == 999
    metrics.observe_duration_ms("latency_ms", -5, route_template="/api/v2/runs")
    assert (
        min(metrics.histogram_samples("latency_ms", route_template="/api/v2/runs")) == 0
    )
    snapshot = metrics.snapshot()
    assert "counters" in snapshot and "histograms" in snapshot
    metrics.reset()
    assert metrics.counter_value("errors_total", error_code="source_blocked") == 0
    assert metrics.histogram_samples("latency_ms", route_template="/api/v2/runs") == []
    assert isinstance(FakeClock(), FakeClock)
    assert config_module  # module import used
    assert ALLOWED_LOG_FIELDS
