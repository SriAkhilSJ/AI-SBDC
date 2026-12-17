"""Unit tests for strict boundary validation and normalization (BR1.1, BR1.2, BR1.6)."""

from __future__ import annotations

import pytest

from app.domain.validation import (
    ensure_body_within_limit,
    normalize_create_run_payload,
    parse_approve_plan_payload,
    parse_pdf_export_payload,
    parse_reject_plan_payload,
)
from app.observability.errors import AppError


def test_valid_create_payload_is_trimmed_and_normalized() -> None:
    """AC1.1.1: valid fields are trimmed once and persisted as normalized values."""
    result = normalize_create_run_payload(
        {
            "idea": "  Solar maintenance  ",
            "objectives": "  Demand  ",
            "constraints": "  Budget  ",
            "place": "  Bristol  ",
        }
    )
    assert result.as_dict() == {
        "idea": "Solar maintenance",
        "objectives": "Demand",
        "constraints": "Budget",
        "place": "Bristol",
    }


def test_optional_fields_default_to_empty_strings() -> None:
    """BR1.1: optional objectives/constraints default to empty strings, place remains required."""
    result = normalize_create_run_payload({"idea": "Idea", "place": "Leeds"})
    assert result.objectives == ""
    assert result.constraints == ""
    assert result.idea == "Idea" and result.place == "Leeds"


@pytest.mark.parametrize(
    "payload,field_name,code",
    [
        ({"idea": "   ", "place": "Bristol"}, "idea", "required"),
        ({"idea": "x" * 4001, "place": "Bristol"}, "idea", "too_long"),
        (
            {"idea": "valid", "objectives": "o" * 1001, "place": "Bristol"},
            "objectives",
            "too_long",
        ),
        (
            {"idea": "valid", "constraints": "c" * 2001, "place": "Bristol"},
            "constraints",
            "too_long",
        ),
        ({"idea": "valid", "place": "p" * 201}, "place", "too_long"),
    ],
)
def test_field_length_and_required_errors_map_to_422(
    payload: dict, field_name: str, code: str
) -> None:
    """BR1.1: each invalid field yields one 422 field error and no normalized result."""
    with pytest.raises(AppError) as excinfo:
        normalize_create_run_payload(payload)
    error = excinfo.value
    assert error.status_code == 422
    assert error.code == "validation_error"
    assert [(f.field, f.code) for f in error.fields] == [(field_name, code)]
    assert error.to_envelope()["error"]["fields"][0]["field"] == field_name


@pytest.mark.parametrize(
    "payload",
    [
        {"idea": "valid"},
        {"idea": "valid", "place": "   "},
        {"idea": "valid", "place": None},
    ],
)
def test_missing_or_blank_place_requires_place_without_default(payload: dict) -> None:
    """BR1.2: blank/missing place yields place place_required and never defaults a market."""
    with pytest.raises(AppError) as excinfo:
        normalize_create_run_payload(payload)
    assert excinfo.value.status_code == 422
    fields = {(f.field, f.code) for f in excinfo.value.fields}
    assert ("place", "place_required") in fields


def test_multiple_field_errors_are_collected_together() -> None:
    """BR1.1: one field-level entry per invalid field."""
    with pytest.raises(AppError) as excinfo:
        normalize_create_run_payload(
            {
                "idea": " ",
                "objectives": "o" * 1001,
                "constraints": "c" * 2001,
                "place": "",
            }
        )
    fields = {(f.field, f.code) for f in excinfo.value.fields}
    assert fields == {
        ("idea", "required"),
        ("objectives", "too_long"),
        ("constraints", "too_long"),
        ("place", "place_required"),
    }


def test_unknown_fields_and_wrong_types_are_rejected_without_echoing_values() -> None:
    """BR1.6: unknown fields and wrong types are rejected with safe field names."""
    sentinel = "RAW-VALUE-SENTINEL"
    with pytest.raises(AppError) as excinfo:
        normalize_create_run_payload(
            {"idea": "valid", "place": "Bristol", "extra": sentinel}
        )
    assert excinfo.value.status_code == 422
    assert [(f.field, f.code) for f in excinfo.value.fields] == [("extra", "invalid")]
    assert sentinel not in str(excinfo.value.to_envelope())

    with pytest.raises(AppError) as excinfo2:
        normalize_create_run_payload({"idea": 123, "place": "Bristol"})
    assert excinfo2.value.status_code == 422
    assert {(f.field, f.code) for f in excinfo2.value.fields} == {("idea", "invalid")}

    with pytest.raises(AppError) as excinfo3:
        normalize_create_run_payload(["not", "an", "object"])  # type: ignore[arg-type]
    assert excinfo3.value.status_code == 400
    assert excinfo3.value.code == "validation_error"


def test_approve_and_reject_plan_payload_validation() -> None:
    """C-01: approve accepts optional plan_version >= 1 and rejects unknown/invalid fields."""
    assert parse_approve_plan_payload(None) == {"plan_version": None}
    assert parse_approve_plan_payload({}) == {"plan_version": None}
    assert parse_approve_plan_payload({"plan_version": 1}) == {"plan_version": 1}
    with pytest.raises(AppError) as excinfo:
        parse_approve_plan_payload({"plan_version": 0})
    assert excinfo.value.status_code == 422
    assert [(f.field, f.code) for f in excinfo.value.fields] == [
        ("plan_version", "invalid")
    ]
    with pytest.raises(AppError) as excinfo2:
        parse_approve_plan_payload({"plan_version": True})
    assert excinfo2.value.status_code == 422
    with pytest.raises(AppError) as excinfo3:
        parse_approve_plan_payload({"plan_version": 1, "extra": 1})
    assert excinfo3.value.status_code == 422
    assert parse_reject_plan_payload(None) == {}
    assert parse_reject_plan_payload({}) == {}
    with pytest.raises(AppError):
        parse_reject_plan_payload({"unexpected": True})


def test_pdf_export_payload_validation_and_body_bound() -> None:
    """C-01: PDF export maps missing/blank report_id to 404 not_found and validates depth; body bound is 64 KiB."""
    assert parse_pdf_export_payload({"report_id": " rep_1 "}) == {
        "report_id": "rep_1",
        "depth": "deep",
    }
    assert parse_pdf_export_payload({"report_id": "rep_1", "depth": "short"}) == {
        "report_id": "rep_1",
        "depth": "short",
    }
    for payload in (
        {},
        {"report_id": ""},
        {"report_id": "   "},
        {"report_id": None},
    ):
        with pytest.raises(AppError) as excinfo:
            parse_pdf_export_payload(payload)
        assert excinfo.value.status_code == 404
        assert excinfo.value.code == "not_found"
    with pytest.raises(AppError) as excinfo2:
        parse_pdf_export_payload({"report_id": "rep_1", "depth": "medium"})
    assert excinfo2.value.status_code == 422
    assert [(f.field, f.code) for f in excinfo2.value.fields] == [("depth", "invalid")]
    with pytest.raises(AppError) as excinfo3:
        parse_pdf_export_payload({"report_id": "rep_1", "extra": 1})
    assert excinfo3.value.status_code == 422
    with pytest.raises(AppError) as excinfo_non_string:
        parse_pdf_export_payload({"report_id": 123})
    assert excinfo_non_string.value.status_code == 422
    assert [(f.field, f.code) for f in excinfo_non_string.value.fields] == [
        ("report_id", "invalid")
    ]
    with pytest.raises(AppError) as excinfo_body:
        parse_pdf_export_payload(["not", "an", "object"])  # type: ignore[arg-type]
    assert excinfo_body.value.status_code == 400
    assert excinfo_body.value.code == "validation_error"

    ensure_body_within_limit(b"x" * 65536)
    with pytest.raises(AppError) as excinfo4:
        ensure_body_within_limit(b"x" * 65537)
    assert excinfo4.value.status_code == 400
    assert excinfo4.value.code == "validation_error"
