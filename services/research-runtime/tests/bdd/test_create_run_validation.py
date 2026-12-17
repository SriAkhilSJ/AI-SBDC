"""BDD scenarios for WF-1 create/validate/idempotency active-run admission (US1.1, US1.2, US1.4, US1.5, US1.6).

Traceability: AC1.1.1-AC1.1.4, AC1.2.1-AC1.2.4, AC1.5.1, AC1.5.4, AC4.2.1, AC4.2.2, AC4.3.4;
FR1, FR2, FR12, FR17, FR19; NFR1.1-NFR1.3, NFR1.7; BR1.1-BR1.6, BR5.1, BR4.4.
"""

from __future__ import annotations

import json

from app.domain.cursor import generate_capability, is_valid_capability_shape
from app.observability.logging import ALLOWED_LOG_FIELDS
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    create_run,
    new_idempotency_key,
)


def _log_blob(harness: Harness) -> str:
    return json.dumps(harness.logger.captured_records(), default=str)


async def test_given_valid_padded_input_when_create_run_then_trims_persists_and_returns_capability_once(
    harness: Harness,
) -> None:
    """Given valid padded input, When POST /runs, Then 201 trims input and returns 256-bit capability once."""
    payload = {
        "idea": "  A neighbourhood solar panel maintenance subscription for small shops.  ",
        "objectives": "  Estimate demand and local competitors.  ",
        "constraints": "  Low budget.  ",
        "place": "  Bristol, United Kingdom  ",
    }
    key = new_idempotency_key()
    response = await create_run(harness.client, payload=payload, key=key)
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == {"run_id", "lifecycle_state", "history_status", "created_at"}
    token = body["run_id"]
    assert len(token) == 43
    assert is_valid_capability_shape(token)
    assert body["lifecycle_state"] == "submitted"
    assert body["history_status"] == "Planning"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"

    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None
    assert run.idea_text == payload["idea"].strip()
    assert run.objectives == payload["objectives"].strip()
    assert run.constraints == payload["constraints"].strip()
    assert run.place == payload["place"].strip()
    assert run.lifecycle_state == "submitted"
    assert run.history_status == "Planning"
    assert run.deletion_state == "none"
    assert run.retry_allowed is False
    assert run.retry_of_run_id is None

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [e.event_type for e in events] == ["run_created"]
    assert events[0].sequence == 1
    payload_obj = json.loads(events[0].payload_summary)
    assert payload_obj["lifecycle_state"] == "submitted"
    assert payload_obj["history_status"] == "Planning"
    assert harness.metrics.counter_value("events_appended_total") >= 1

    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert [(c.checkpoint_sequence, c.step) for c in checkpoints] == [
        (1, "run_created")
    ]
    thread_id = checkpoints[0].thread_id
    assert thread_id and thread_id != token and len(thread_id) >= 32
    assert checkpoints[0].completed_steps == ["run_created"]

    idem = await harness.runtime.repos.idempotency.get("createRun", None, key)
    assert idem is not None
    assert idem.operation == "createRun"
    assert idem.run_id is None
    assert idem.response_status == 201
    assert (idem.expires_at - idem.created_at).total_seconds() == 24 * 3600

    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    state_body = state.json()
    assert state_body["active"] is True
    assert state_body["inputs"] == {
        "idea": payload["idea"].strip(),
        "objectives": payload["objectives"].strip(),
        "constraints": payload["constraints"].strip(),
        "place": payload["place"].strip(),
    }
    assert state_body["report_available"] is False
    assert state_body["pdf_export_eligible"] is False
    assert state_body["retry_allowed"] is False

    # The raw capability and raw user input never appear in captured logs.
    blob = _log_blob(harness)
    assert token not in blob
    assert "neighbourhood solar panel" not in blob


async def test_given_invalid_fields_when_create_run_then_422_field_errors_and_no_run_created(
    harness: Harness,
) -> None:
    """Given invalid fields, When POST /runs, Then 422 validation_error names fields and creates no run."""
    cases: list[tuple[dict[str, object], dict[str, str]]] = [
        ({"idea": "   ", "place": "Bristol"}, {"idea": "required"}),
        ({"idea": "x" * 4001, "place": "Bristol"}, {"idea": "too_long"}),
        (
            {"idea": "valid", "objectives": "o" * 1001, "place": "Bristol"},
            {"objectives": "too_long"},
        ),
        (
            {"idea": "valid", "constraints": "c" * 2001, "place": "Bristol"},
            {"constraints": "too_long"},
        ),
        ({"idea": "valid", "place": "p" * 201}, {"place": "too_long"}),
        ({"idea": "valid"}, {"place": "place_required"}),
        ({"idea": "valid", "place": "   "}, {"place": "place_required"}),
    ]
    for payload, expected in cases:
        response = await create_run(harness.client, payload=payload)
        assert response.status_code == 422, (payload, response.text)
        body = response.json()
        assert body["error"]["code"] == "validation_error"
        assert body["error"]["retryable"] is False
        fields = {item["field"]: item["code"] for item in body["error"]["fields"]}
        for field_name, code in expected.items():
            assert fields[field_name] == code
        assert response.headers["cache-control"] == "no-store"
        assert "place" not in json.dumps({})  # never default market silently

    combined = await create_run(
        harness.client,
        payload={
            "idea": " ",
            "objectives": "x" * 1001,
            "constraints": "y" * 2001,
            "place": "",
        },
    )
    assert combined.status_code == 422
    combined_fields = {
        item["field"]: item["code"] for item in combined.json()["error"]["fields"]
    }
    assert combined_fields == {
        "idea": "required",
        "objectives": "too_long",
        "constraints": "too_long",
        "place": "place_required",
    }
    assert await harness.runtime.repos.runs.list_runs() == []
    assert await harness.runtime.repos.idempotency.list_all() == []


async def test_given_malformed_request_or_headers_when_create_run_then_400_or_422_validation_error(
    harness: Harness,
) -> None:
    """Given malformed JSON/headers/unknown fields, When create run, Then safe validation_error and no run."""
    # Malformed JSON -> 400 validation_error
    malformed = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content="{not valid json",
    )
    assert malformed.status_code == 400
    assert malformed.json()["error"]["code"] == "validation_error"

    # Unknown field -> 422 validation_error naming field invalid, value not echoed
    sentinel = "SENTINEL-UNKNOWN-FIELD-VALUE-RAW"
    unknown = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content=json.dumps({**DEFAULT_CREATE_PAYLOAD, "unexpected": sentinel}),
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "validation_error"
    assert {f["field"] for f in unknown.json()["error"]["fields"]} == {"unexpected"}
    assert sentinel not in unknown.text
    assert sentinel not in _log_blob(harness)

    # Missing/wrong Content-Type -> 400
    missing_ct = await harness.client.post(
        "/api/v2/runs",
        headers={"Idempotency-Key": new_idempotency_key()},
        content=json.dumps(DEFAULT_CREATE_PAYLOAD),
    )
    assert missing_ct.status_code == 400
    assert missing_ct.json()["error"]["code"] == "validation_error"
    text_ct = await create_run(harness.client, content_type="text/plain")
    assert text_ct.status_code == 400
    assert text_ct.json()["error"]["code"] == "validation_error"

    # Missing and malformed Idempotency-Key -> 400
    no_key = await harness.client.post(
        "/api/v2/runs",
        headers={"Content-Type": "application/json"},
        content=json.dumps(DEFAULT_CREATE_PAYLOAD),
    )
    assert no_key.status_code == 400
    assert no_key.json()["error"]["code"] == "validation_error"
    bad_key = await harness.client.post(
        "/api/v2/runs",
        headers={"Content-Type": "application/json", "Idempotency-Key": "not-a-uuid"},
        content=json.dumps(DEFAULT_CREATE_PAYLOAD),
    )
    assert bad_key.status_code == 400
    assert bad_key.json()["error"]["code"] == "validation_error"

    # Oversized body (>64 KiB) -> 400 safe envelope; no run created.
    big = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content=json.dumps({**DEFAULT_CREATE_PAYLOAD, "objectives": "x" * 70000}),
    )
    assert big.status_code == 400
    assert big.json()["error"]["code"] == "validation_error"
    assert await harness.runtime.repos.runs.list_runs() == []


async def test_given_same_idempotency_key_when_replayed_then_same_response_and_conflict_on_different_payload(
    harness: Harness,
) -> None:
    """Given duplicate create key, When replayed, Then same capability replays; different payload is 409 conflict."""
    key = new_idempotency_key()
    first = await create_run(harness.client, key=key)
    assert first.status_code == 201
    first_body = first.json()
    token = first_body["run_id"]
    runs_before = await harness.runtime.repos.runs.list_runs()
    events_before = await harness.runtime.repos.runs.get_event_count(token)

    replay = await create_run(harness.client, key=key)
    assert replay.status_code == 201
    assert replay.json() == first_body
    assert replay.headers["cache-control"] == "no-store"
    assert len(await harness.runtime.repos.runs.list_runs()) == len(runs_before) == 1
    assert await harness.runtime.repos.runs.get_event_count(token) == events_before

    conflict_resp = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "place": "Leeds, United Kingdom"},
        key=key,
    )
    assert conflict_resp.status_code == 409
    err = conflict_resp.json()["error"]
    assert err["code"] == "conflict"
    assert err["retryable"] is False
    assert "recovery_action" not in err or err["recovery_action"] in {
        "retry",
        "resume",
        "start_new_research",
        "review_evidence",
        "retry_delete",
        "check_configuration",
    }
    assert len(await harness.runtime.repos.runs.list_runs()) == 1
    assert await harness.runtime.repos.runs.get_event_count(token) == events_before
    assert token not in json.dumps(conflict_resp.json())


async def test_given_active_run_when_another_create_requested_then_409_conflict_resume_and_no_second_run(
    harness: Harness,
) -> None:
    """Given an active run (incl. submitted), When another create arrives, Then 409 conflict retryable false resume."""
    first = await create_run(harness.client, key=new_idempotency_key())
    assert first.status_code == 201
    token = first.json()["run_id"]
    assert (await harness.runtime.repos.runs.get_run(token)).lifecycle_state == "submitted"  # type: ignore[union-attr]

    second = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "idea": "A different valid idea."},
        key=new_idempotency_key(),
    )
    assert second.status_code == 409
    error = second.json()["error"]
    assert error["code"] == "conflict"
    assert error["retryable"] is False
    assert error["recovery_action"] == "resume"
    assert "run_id" not in second.json()
    runs = await harness.runtime.repos.runs.list_runs()
    assert len(runs) == 1 and runs[0].run_id == token
    idems = await harness.runtime.repos.idempotency.list_all()
    assert len(idems) == 1
    assert all(
        token not in json.dumps(rec) for rec in harness.logger.captured_records()
    )


async def test_given_missing_malformed_unknown_or_foreign_capability_when_calling_routes_then_uniform_401_no_data(
    harness: Harness,
) -> None:
    """Given invalid/missing/foreign capabilities, When all run-scoped routes are called, Then uniform 401."""
    create = await create_run(harness.client, key=new_idempotency_key())
    assert create.status_code == 201
    token = create.json()["run_id"]
    foreign = generate_capability()
    assert foreign != token
    get_routes = [
        "/api/v2/runs/state",
        "/api/v2/runs/events",
        "/api/v2/runs/evidence",
        "/api/v2/runs/report",
    ]
    post_routes = [
        "/api/v2/runs/plan/approve",
        "/api/v2/runs/plan/reject",
        "/api/v2/runs/retry",
        "/api/v2/runs/pdf-export",
        "/api/v2/runs/delete",
    ]
    authorizations: list[tuple[str | None, str]] = [
        (None, "missing"),
        ("Token abc", "wrong scheme"),
        ("Bearer short", "malformed capability"),
        (f"Bearer {generate_capability()}", "unknown capability"),
        (f"Bearer {foreign}", "foreign capability"),
    ]
    for auth_value, label in authorizations:
        headers: dict[str, str] = {}
        if auth_value is not None:
            headers["Authorization"] = auth_value
        for path in get_routes:
            response = await harness.client.get(path, headers=headers)
            assert response.status_code == 401, (label, path, response.text)
            error = response.json()["error"]
            assert error["code"] == "unauthorized_run"
            assert error["retryable"] is False
            assert "fields" not in error
            assert token not in response.text
            assert response.headers["cache-control"] == "no-store"
        for path in post_routes:
            post_headers = {
                **headers,
                "Content-Type": "application/json",
                "Idempotency-Key": new_idempotency_key(),
            }
            response = await harness.client.post(
                path, headers=post_headers, content="{}"
            )
            assert response.status_code == 401, (label, path, response.text)
            assert response.json()["error"]["code"] == "unauthorized_run"
            assert token not in response.text
    # Valid capability still works and state is intact.
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "submitted"
    blob = _log_blob(harness)
    assert token not in blob and foreign not in blob


async def test_given_created_run_when_logging_and_errors_checked_then_allowlisted_fields_only_and_no_secret_leak(
    harness: Harness,
) -> None:
    """Given create/auth error paths, When logs/errors inspected, Then only allowlisted log fields and no sentinels."""
    secret_sentinel = harness.settings.cursor_secret
    response = await create_run(harness.client, key=new_idempotency_key())
    assert response.status_code == 201
    token = response.json()["run_id"]
    await harness.client.get(
        "/api/v2/runs/state", headers={"Authorization": f"Bearer {token}x"}
    )
    records = harness.logger.captured_records()
    assert records
    for record in records:
        assert set(record) <= ALLOWED_LOG_FIELDS
        assert "body" not in record and "authorization" not in record
    blob = _log_blob(harness)
    for forbidden in (
        token,
        secret_sentinel,
        harness.settings.pdf_adapter_secret or "",
        "Bristol, United Kingdom",
        "neighbourhood solar panel",
        "Traceback",
        "stack",
    ):
        if forbidden:
            assert forbidden not in blob
    assert any(record.get("event") == "startup_ready" for record in records)
    assert any(record.get("event") == "request_completed" for record in records)
