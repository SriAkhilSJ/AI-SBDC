"""Unit tests for capability generation, signed cursors, and derived subkeys (BR1.3, BR3.6, NFR1.6)."""

from __future__ import annotations

import pytest

from app.domain.cursor import (
    b64url_decode,
    b64url_encode,
    capability_digest,
    derive_subkey,
    generate_capability,
    hash_delete_idempotency_key,
    is_valid_capability_shape,
    make_cursor,
    parse_cursor,
    resolve_cursor_sequence,
    run_ref_for,
)
from app.observability.errors import AppError

SECRET = "unit-test-cursor-secret-with-enough-entropy-1234567890"


def test_generated_capability_is_256_bit_base64url_without_user_data() -> None:
    """BR1.3: capability is 43-char unpadded base64url of 32 random bytes and unique per call."""
    values = {generate_capability() for _ in range(50)}
    assert len(values) == 50
    for value in values:
        assert len(value) == 43
        assert is_valid_capability_shape(value)
        assert len(b64url_decode(value)) == 32
        assert b64url_encode(b64url_decode(value)) == value
        assert "=" not in value


@pytest.mark.parametrize(
    "value",
    [
        "",
        "short",
        "A" * 44,
        "A" * 42 + "=",
        "A" * 42 + "!",
        "a" * 42 + "B",  # non-canonical trailing bits
    ],
)
def test_capability_shape_rejects_malformed_values(value: str) -> None:
    """BR1.4: malformed capability shapes are rejected uniformly."""
    assert is_valid_capability_shape(value) is False
    assert is_valid_capability_shape(None) is False  # type: ignore[arg-type]


def test_cursor_round_trips_and_has_exact_v1_format() -> None:
    """BR3.6: cursor format is v1.<sequence>.<base64url-HMAC-SHA256(run_id:sequence)>."""
    capability = generate_capability()
    cursor = make_cursor(SECRET, capability, 7)
    parts = cursor.split(".")
    assert len(parts) == 3 and parts[0] == "v1" and parts[1] == "7"
    assert len(parts[2]) == 43
    assert parse_cursor(SECRET, capability, cursor) == 7
    with pytest.raises(ValueError):
        make_cursor(SECRET, capability, 0)


def test_cursor_rejects_tampered_foreign_and_malformed_values() -> None:
    """BR3.6: tampered/foreign/malformed cursors raise 400 validation_error."""
    cap_a = generate_capability()
    cap_b = generate_capability()
    valid = make_cursor(SECRET, cap_a, 3)
    tampered = valid[:-1] + ("A" if valid[-1] != "A" else "B")
    foreign = make_cursor(SECRET, cap_b, 3)
    malformed = [
        "",
        "3",
        "v1.3",
        "v2.3." + valid.split(".")[2],
        "v1.0." + valid.split(".")[2],
        "v1.03." + valid.split(".")[2],
        "v1.-1." + valid.split(".")[2],
        "v1.x." + valid.split(".")[2],
        "v1.3.short",
        "v1.3." + "!" * 43,
    ]
    for cursor in [tampered, foreign, *malformed]:
        with pytest.raises(AppError) as excinfo:
            parse_cursor(SECRET, cap_a, cursor)
        assert excinfo.value.status_code == 400
        assert excinfo.value.code == "validation_error"
        assert excinfo.value.retryable is False


def test_resolve_cursor_precedence_last_event_id_over_query_and_default_zero() -> None:
    """BR3.6: Last-Event-ID overrides cursor query; omitted cursor starts at sequence 1 (after 0)."""
    token = generate_capability()
    query = make_cursor(SECRET, token, 4)
    header = make_cursor(SECRET, token, 9)
    assert resolve_cursor_sequence(SECRET, token, None, None) == 0
    assert resolve_cursor_sequence(SECRET, token, query, None) == 4
    assert resolve_cursor_sequence(SECRET, token, None, header) == 9
    assert resolve_cursor_sequence(SECRET, token, query, header) == 9
    with pytest.raises(AppError):
        resolve_cursor_sequence(SECRET, token, query, "malformed")


def test_derived_keys_are_domain_separated_and_deterministic() -> None:
    """NFR1.6: derived subkeys differ by label; digests/refs are one-way and deterministic."""
    token = generate_capability()
    key_a = derive_subkey(SECRET, "sbdc:v1:capability-digest")
    key_b = derive_subkey(SECRET, "sbdc:v1:log-run-ref")
    key_c = derive_subkey(SECRET, "sbdc:v1:delete-idempotency-key")
    assert len({key_a, key_b, key_c}) == 3
    assert len(key_a) == 32

    digest1 = capability_digest(SECRET, token)
    digest2 = capability_digest(SECRET, token)
    assert digest1 == digest2 and len(digest1) == 43 and token not in digest1
    assert digest1 != capability_digest(
        "another-secret-with-32-plus-bytes-xxxxxxxx", token
    )

    ref = run_ref_for(SECRET, token)
    assert len(ref) == 16 and ref == run_ref_for(SECRET, token) and ref != token
    assert run_ref_for(SECRET, token) != run_ref_for(SECRET, generate_capability())

    key_hash = hash_delete_idempotency_key(
        SECRET, "11111111-1111-4111-8111-111111111111"
    )
    assert len(key_hash) == 43
    assert key_hash == hash_delete_idempotency_key(
        SECRET, "11111111-1111-4111-8111-111111111111"
    )
    assert key_hash not in {
        capability_digest(SECRET, token),
        run_ref_for(SECRET, token),
    }


def test_different_secrets_produce_incompatible_cursors() -> None:
    """BR3.6: cursors verify only under the configured server secret."""
    token = generate_capability()
    cursor = make_cursor(SECRET, token, 1)
    assert parse_cursor(SECRET, token, cursor) == 1
    with pytest.raises(AppError):
        parse_cursor("different-secret-with-at-least-32-bytes-xxxxxxxx", token, cursor)
