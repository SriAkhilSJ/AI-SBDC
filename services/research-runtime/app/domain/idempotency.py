"""Idempotency scope, fingerprinting, and replay helpers (BR5.1, NFR2.3).

Rationale: mutating commands are keyed by client Idempotency-Key + operation
+ run scope. Pure helpers keep request fingerprints, advisory-lock keys, and
stored response serialization deterministic and testable; responses are never
logged.
"""

from __future__ import annotations

import base64
import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.domain.entities import IdempotencyRecord
from app.observability.errors import AppError, FieldError, validation_error

OPERATION_CREATE_RUN = "createRun"
OPERATION_APPROVE_PLAN = "approvePlan"
OPERATION_REJECT_PLAN = "rejectPlan"
OPERATION_RETRY_FAILED_PLANNING = "retryFailedPlanning"
OPERATION_DELETE_RUN = "deleteRun"
OPERATION_EXPORT_REPORT_PDF = "exportReportPdf"

ALLOWED_OPERATIONS: frozenset[str] = frozenset(
    {
        OPERATION_CREATE_RUN,
        OPERATION_APPROVE_PLAN,
        OPERATION_REJECT_PLAN,
        OPERATION_RETRY_FAILED_PLANNING,
        OPERATION_DELETE_RUN,
        OPERATION_EXPORT_REPORT_PDF,
    }
)

_ADMISSION_LOCK_KEY = 718281828459045


def canonical_json(payload: Any) -> str:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def request_fingerprint(payload: Any) -> str:
    """Canonical SHA-256 hash of the operation-relevant request payload."""

    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _bigint_from_text(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big", signed=True)


def scope_lock_key(operation: str, run_id: str | None, idempotency_key: str) -> int:
    """Transaction-scoped advisory lock key serializing duplicate requests."""

    return _bigint_from_text(f"idem:{operation}:{run_id or ''}:{idempotency_key}")


def admission_lock_key() -> int:
    """Fixed global admission lock key shared by create/retry and deletion revocation."""

    return _ADMISSION_LOCK_KEY


def validate_idempotency_key(raw_key: str | None) -> str:
    """Require a UUID Idempotency-Key; return canonical lowercase string."""

    if raw_key is None or not raw_key.strip():
        raise validation_error(
            "Idempotency-Key header is required.",
            status_code=400,
            fields=[
                FieldError(
                    field="Idempotency-Key",
                    code="required",
                    message="Idempotency-Key header is required.",
                )
            ],
        )
    try:
        parsed = uuid.UUID(raw_key.strip())
    except (ValueError, AttributeError, TypeError):
        raise validation_error(
            "Idempotency-Key header is invalid.",
            status_code=400,
            fields=[
                FieldError(
                    field="Idempotency-Key",
                    code="invalid",
                    message="Idempotency-Key must be a valid UUID.",
                )
            ],
        ) from None
    if len(raw_key.strip()) != 36:
        raise validation_error(
            "Idempotency-Key header is invalid.",
            status_code=400,
            fields=[
                FieldError(
                    field="Idempotency-Key",
                    code="invalid",
                    message="Idempotency-Key must be a valid UUID.",
                )
            ],
        )
    return str(parsed)


def encode_json_response(body: dict[str, Any]) -> str:
    return canonical_json({"kind": "json", "body": body})


def encode_pdf_response(
    *, pdf_bytes: bytes, filename: str, content_type: str = "application/pdf"
) -> str:
    return canonical_json(
        {
            "kind": "pdf",
            "body_b64": base64.b64encode(pdf_bytes).decode("ascii"),
            "filename": filename,
            "content_type": content_type,
        }
    )


def decode_stored_response(response_body_ref: str) -> dict[str, Any]:
    try:
        value = json.loads(response_body_ref)
    except (ValueError, TypeError):
        raise AppError("internal_error", 500) from None
    if not isinstance(value, dict):
        raise AppError("internal_error", 500)
    return value


def decode_pdf_response(response_body_ref: str) -> tuple[bytes, str, str]:
    value = decode_stored_response(response_body_ref)
    if value.get("kind") != "pdf" or not isinstance(value.get("body_b64"), str):
        raise AppError("internal_error", 500)
    try:
        pdf_bytes = base64.b64decode(value["body_b64"].encode("ascii"))
    except Exception:
        raise AppError("internal_error", 500) from None
    filename = str(value.get("filename") or "sbdc-research-report.pdf")
    content_type = str(value.get("content_type") or "application/pdf")
    return pdf_bytes, filename, content_type


def ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def is_expired(expires_at: datetime, now: datetime) -> bool:
    return ensure_aware_utc(expires_at) <= ensure_aware_utc(now)


def evaluate_idempotency(
    record: IdempotencyRecord | None, fingerprint: str, now: datetime
) -> str:
    """Return 'absent', 'expired', 'replay', or 'conflict'."""

    if record is None:
        return "absent"
    if is_expired(record.expires_at, now):
        return "expired"
    if record.request_fingerprint != fingerprint:
        return "conflict"
    return "replay"
