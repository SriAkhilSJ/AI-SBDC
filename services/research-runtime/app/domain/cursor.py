"""Capability, cursor HMAC, and domain-separated key derivation (NFR1.6, BR3.6).

Rationale: run capabilities are 256-bit CSPRNG values; SSE replay cursors are
run-bound HMAC-SHA256 values (`v1.<sequence>.<hmac>`) verified in constant time
before any stream opens. Derived subkeys are domain-separated from the same
required server secret so a digest cannot be replayed as a cursor or log ref.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from typing import Any

from app.observability.errors import AppError, validation_error

_CAPABILITY_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
_HMAC_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
_SEQUENCE_RE = re.compile(r"^[1-9][0-9]{0,17}$")


def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def generate_capability() -> str:
    """Return a server-generated opaque 256-bit base64url run capability (43 chars)."""

    return secrets.token_urlsafe(32)


def is_valid_capability_shape(value: str) -> bool:
    """Validate exact canonical 43-char base64url encoding of 32 random bytes."""

    if not isinstance(value, str) or not _CAPABILITY_RE.match(value):
        return False
    try:
        decoded = b64url_decode(value)
    except Exception:
        return False
    return len(decoded) == 32 and b64url_encode(decoded) == value


def derive_subkey(secret: str | bytes, label: str) -> bytes:
    key = secret.encode("utf-8") if isinstance(secret, str) else secret
    return hmac.new(key, label.encode("utf-8"), hashlib.sha256).digest()


def capability_digest(secret: str | bytes, capability: str) -> str:
    """Keyed one-way digest stored in deletion tombstones (never raw capability)."""

    digest_key = derive_subkey(secret, "sbdc:v1:capability-digest")
    return b64url_encode(
        hmac.new(digest_key, capability.encode("utf-8"), hashlib.sha256).digest()
    )


def run_ref_for(secret: str | bytes, run_id: str) -> str:
    """Deterministic keyed log correlation reference (never a bearer capability)."""

    log_key = derive_subkey(secret, "sbdc:v1:log-run-ref")
    mac = hmac.new(log_key, run_id.encode("utf-8"), hashlib.sha256).digest()
    return b64url_encode(mac)[:16]


def hash_delete_idempotency_key(secret: str | bytes, idempotency_key: str) -> str:
    """Keyed hash of a delete Idempotency-Key stored on the terminal tombstone."""

    key_material = derive_subkey(secret, "sbdc:v1:delete-idempotency-key")
    return b64url_encode(
        hmac.new(key_material, idempotency_key.encode("utf-8"), hashlib.sha256).digest()
    )


def _cursor_mac(secret: str | bytes, run_id: str, sequence: int) -> str:
    key = secret.encode("utf-8") if isinstance(secret, str) else secret
    message = f"{run_id}:{sequence}".encode("utf-8")
    return b64url_encode(hmac.new(key, message, hashlib.sha256).digest())


def make_cursor(secret: str | bytes, run_id: str, sequence: int) -> str:
    """Create the opaque run-bound cursor for one durable event sequence."""

    if sequence < 1:
        raise ValueError("sequence must be positive")
    return f"v1.{sequence}.{_cursor_mac(secret, run_id, sequence)}"


def parse_cursor(secret: str | bytes, run_id: str, cursor: str) -> int:
    """Validate cursor format, sequence, and run-bound HMAC; return sequence."""

    if not isinstance(cursor, str):
        raise validation_error("The event cursor is invalid.")
    parts = cursor.split(".")
    if len(parts) != 3 or parts[0] != "v1":
        raise validation_error("The event cursor is invalid.")
    seq_text, provided_mac = parts[1], parts[2]
    if not _SEQUENCE_RE.match(seq_text) or not _HMAC_RE.match(provided_mac):
        raise validation_error("The event cursor is invalid.")
    sequence = int(seq_text)
    expected_mac = _cursor_mac(secret, run_id, sequence)
    if not hmac.compare_digest(expected_mac, provided_mac):
        raise validation_error("The event cursor is invalid.")
    return sequence


def resolve_cursor_sequence(
    secret: str | bytes,
    run_id: str,
    query_cursor: str | None,
    last_event_id: str | None,
) -> int:
    """Resolve replay start position; Last-Event-ID takes precedence over cursor."""

    if last_event_id is not None:
        return parse_cursor(secret, run_id, last_event_id)
    if query_cursor is not None:
        return parse_cursor(secret, run_id, query_cursor)
    return 0


def ensure_known_error(error: AppError) -> Any:
    # Small helper kept for typing compatibility in callers that narrow errors.
    return error
