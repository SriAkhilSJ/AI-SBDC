"""Unit tests for idempotency scoping, fingerprints, response serialization, and repository retention (BR5.1)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from app.domain.clock import SystemClock
from app.domain.cursor import generate_capability
from app.domain.entities import IdempotencyRecord, ResearchRun
from app.domain.idempotency import (
    OPERATION_APPROVE_PLAN,
    OPERATION_CREATE_RUN,
    admission_lock_key,
    decode_pdf_response,
    decode_stored_response,
    encode_json_response,
    encode_pdf_response,
    ensure_aware_utc,
    evaluate_idempotency,
    is_expired,
    request_fingerprint,
    scope_lock_key,
    validate_idempotency_key,
)
from app.observability.errors import AppError
from tests.support.harness import Harness


def test_validate_idempotency_key_requires_canonical_uuid() -> None:
    """C-01/BR5.1: missing/malformed Idempotency-Key is 400 validation_error; valid UUID canonicalized."""
    for raw, code in [
        (None, "required"),
        ("", "required"),
        ("not-a-uuid", "invalid"),
        ("12345678-1234-1234-1234-123456789012-extra", "invalid"),
    ]:
        with pytest.raises(AppError) as excinfo:
            validate_idempotency_key(raw)
        assert excinfo.value.status_code == 400
        assert excinfo.value.code == "validation_error"
        assert [(f.field, f.code) for f in excinfo.value.fields] == [
            ("Idempotency-Key", code)
        ]
    valid = "11111111-1111-4111-8111-111111111111"
    assert validate_idempotency_key(valid) == valid
    assert validate_idempotency_key(valid.upper()) == valid
    assert validate_idempotency_key(f"  {valid}  ") == valid


def test_request_fingerprint_is_canonical_and_payload_sensitive() -> None:
    """BR5.1: fingerprint is canonical SHA-256 over request payload regardless of key order."""
    assert request_fingerprint({"a": 1, "b": [2, 3]}) == request_fingerprint(
        {"b": [2, 3], "a": 1}
    )
    assert request_fingerprint({"a": 1}) != request_fingerprint({"a": 2})
    assert request_fingerprint({"a": [1, 2]}) != request_fingerprint({"a": [2, 1]})
    fingerprint = request_fingerprint({"idea": "x", "place": "Bristol"})
    assert len(fingerprint) == 64
    assert fingerprint == fingerprint.lower()


def test_evaluate_idempotency_returns_absent_replay_conflict_expired() -> None:
    """BR5.1: same key/fingerprint replays; different fingerprint conflicts; expired treated absent."""
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    record = IdempotencyRecord(
        idempotency_id="idem_1",
        operation=OPERATION_CREATE_RUN,
        run_id=None,
        idempotency_key="key",
        request_fingerprint="fp1",
        response_status=201,
        response_body_ref="{}",
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    assert evaluate_idempotency(None, "fp1", now) == "absent"
    assert evaluate_idempotency(record, "fp1", now) == "replay"
    assert evaluate_idempotency(record, "fp2", now) == "conflict"
    assert evaluate_idempotency(record, "fp1", now + timedelta(hours=24)) == "expired"
    assert is_expired(now, now) is True
    assert is_expired(now + timedelta(seconds=1), now) is False
    assert ensure_aware_utc(datetime(2026, 1, 1)).tzinfo is timezone.utc


def test_lock_keys_are_deterministic_and_scoped() -> None:
    """NFR2.3: advisory lock keys are deterministic per scope; admission lock is fixed."""
    key = "11111111-1111-4111-8111-111111111111"
    assert scope_lock_key(OPERATION_CREATE_RUN, None, key) == scope_lock_key(
        OPERATION_CREATE_RUN, None, key
    )
    assert scope_lock_key(OPERATION_CREATE_RUN, None, key) != scope_lock_key(
        OPERATION_CREATE_RUN, None, "x"
    )
    assert scope_lock_key(OPERATION_APPROVE_PLAN, "run_a", key) != scope_lock_key(
        OPERATION_APPROVE_PLAN, "run_b", key
    )
    assert scope_lock_key(OPERATION_APPROVE_PLAN, "run_a", key) != scope_lock_key(
        OPERATION_CREATE_RUN, "run_a", key
    )
    value = scope_lock_key(OPERATION_CREATE_RUN, None, key)
    assert -(2**63) <= value < 2**63
    assert admission_lock_key() == admission_lock_key()
    assert admission_lock_key() != value


def test_response_serialization_round_trips_json_and_pdf() -> None:
    """BR5.1: stored response refs replay exact JSON bodies and PDF bytes without logging secrets."""
    body = {
        "run_id": "capability",
        "lifecycle_state": "submitted",
        "nested": {"a": [1, 2]},
    }
    encoded = encode_json_response(body)
    decoded = decode_stored_response(encoded)
    assert decoded == {"kind": "json", "body": body}
    pdf_ref = encode_pdf_response(pdf_bytes=b"%PDF-1.4\nbytes", filename="report.pdf")
    pdf_bytes, filename, content_type = decode_pdf_response(pdf_ref)
    assert pdf_bytes == b"%PDF-1.4\nbytes"
    assert filename == "report.pdf" and content_type == "application/pdf"
    for bad in ("not json", json.dumps([1, 2])):
        with pytest.raises(AppError) as excinfo:
            decode_stored_response(bad)
        assert excinfo.value.code == "internal_error"
        assert excinfo.value.status_code == 500
    with pytest.raises(AppError):
        decode_pdf_response(json.dumps({"kind": "json", "body": {}}))
    with pytest.raises(AppError):
        decode_pdf_response(json.dumps({"kind": "pdf", "body_b64": 5}))


def _make_run(
    run_id: str, state: str, now: datetime, *, retry_of: str | None = None
) -> ResearchRun:
    return ResearchRun(
        run_id=run_id,
        idea_text="idea",
        objectives="",
        constraints="",
        place="Bristol",
        lifecycle_state=state,
        history_status="Planning" if state == "submitted" else "Rejected",
        created_at=now,
        updated_at=now,
        retry_of_run_id=retry_of,
    )


async def test_repository_scopes_keys_by_operation_and_run_and_enforces_uniqueness(
    harness: Harness,
) -> None:
    """BR5.1/C-13: unique scoped key `(operation, COALESCE(run_id,''), key)` keeps createRun and run-scoped records distinct."""
    repos = harness.runtime.repos
    now = SystemClock().now_utc()
    run_a = generate_capability()
    run_b = generate_capability()
    await repos.runs.create_run(_make_run(run_a, "rejected", now))
    await repos.runs.create_run(_make_run(run_b, "submitted", now))
    create_record = IdempotencyRecord(
        idempotency_id="idem_c",
        operation=OPERATION_CREATE_RUN,
        run_id=None,
        idempotency_key="same-key",
        request_fingerprint="fp",
        response_status=201,
        response_body_ref=encode_json_response({"ok": True}),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    await repos.idempotency.save(create_record)
    assert (await repos.idempotency.get(OPERATION_CREATE_RUN, None, "same-key")).idempotency_id == "idem_c"  # type: ignore[union-attr]
    # Same key in run-scoped operation and other run are distinct records.
    rec_a = IdempotencyRecord(
        idempotency_id="idem_a",
        operation=OPERATION_APPROVE_PLAN,
        run_id=run_a,
        idempotency_key="same-key",
        request_fingerprint="fp",
        response_status=200,
        response_body_ref=encode_json_response({"ok": "a"}),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    rec_b = IdempotencyRecord(
        idempotency_id="idem_b",
        operation=OPERATION_APPROVE_PLAN,
        run_id=run_b,
        idempotency_key="same-key",
        request_fingerprint="fp",
        response_status=200,
        response_body_ref=encode_json_response({"ok": "b"}),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    await repos.idempotency.save(rec_a)
    await repos.idempotency.save(rec_b)
    assert (await repos.idempotency.get(OPERATION_APPROVE_PLAN, run_a, "same-key")).idempotency_id == "idem_a"  # type: ignore[union-attr]
    assert (await repos.idempotency.get(OPERATION_APPROVE_PLAN, run_b, "same-key")).idempotency_id == "idem_b"  # type: ignore[union-attr]
    assert await repos.idempotency.get(OPERATION_APPROVE_PLAN, None, "same-key") is None
    with pytest.raises(Exception):
        await repos.idempotency.save(rec_a)


async def test_repository_retention_deletes_run_scoped_only_and_purges_expired(
    harness: Harness,
) -> None:
    """BR5.1/NFR2.3: run-scoped records are removed on deletion, createRun retained until 24h expiry."""
    repos = harness.runtime.repos
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    token = generate_capability()
    await repos.runs.create_run(_make_run(token, "submitted", now))
    records = [
        IdempotencyRecord(
            "i_create",
            OPERATION_CREATE_RUN,
            None,
            "k1",
            "fp",
            201,
            "{}",
            now,
            now + timedelta(hours=24),
        ),
        IdempotencyRecord(
            "i_run",
            OPERATION_APPROVE_PLAN,
            token,
            "k1",
            "fp",
            200,
            "{}",
            now,
            now + timedelta(hours=24),
        ),
        IdempotencyRecord(
            "i_expired",
            OPERATION_CREATE_RUN,
            None,
            "k_old",
            "fp",
            201,
            "{}",
            now - timedelta(hours=25),
            now - timedelta(hours=1),
        ),
    ]
    for record in records:
        await repos.idempotency.save(record)
    removed = await repos.idempotency.delete_run_scoped(token)
    assert removed == 1
    remaining_ids = {r.idempotency_id for r in await repos.idempotency.list_all()}
    assert remaining_ids == {"i_create", "i_expired"}
    purged = await repos.idempotency.delete_expired(now)
    assert purged == 1
    assert {r.idempotency_id for r in await repos.idempotency.list_all()} == {
        "i_create"
    }
