"""Strict Pydantic v2 request validation and normalization (BR1.1, BR1.2, BR1.6).

Rationale: boundary models use `extra="forbid"`, explicit trimming, and
field-level error mapping (`required`, `too_long`, `place_required`, `invalid`)
that never echoes raw input values.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.observability.errors import FieldError, AppError, validation_error

IDEA_MAX = 4000
OBJECTIVES_MAX = 1000
CONSTRAINTS_MAX = 2000
PLACE_MAX = 200
MAX_BODY_BYTES = 64 * 1024


class CreateRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    idea: str = ""
    objectives: str | None = None
    constraints: str | None = None
    place: str | None = None


class ApprovePlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    plan_version: int | None = None


class RejectPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class PdfExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    report_id: str
    depth: str = "deep"


@dataclass(frozen=True)
class NormalizedRunInputs:
    idea: str
    objectives: str
    constraints: str
    place: str

    def as_dict(self) -> dict[str, str]:
        return {
            "idea": self.idea,
            "objectives": self.objectives,
            "constraints": self.constraints,
            "place": self.place,
        }


def _field_error(field_name: str, code: str, message: str) -> FieldError:
    return FieldError(field=field_name, code=code, message=message)


def _map_pydantic_error(exc: ValidationError) -> AppError:
    fields: list[FieldError] = []
    seen: set[str] = set()
    for error in exc.errors():
        loc = error.get("loc", ())
        field_name = str(loc[0]) if loc else "body"
        err_type = str(error.get("type", "value_error"))
        if err_type == "missing":
            entry = _field_error(field_name, "required", "This field is required.")
        elif err_type == "extra_forbidden":
            entry = _field_error(field_name, "invalid", "Unknown field is not allowed.")
        else:
            entry = _field_error(
                field_name, "invalid", "This field has an invalid value."
            )
        key = f"{entry.field}:{entry.code}"
        if key not in seen:
            seen.add(key)
            fields.append(entry)
    return validation_error("The request is invalid.", status_code=422, fields=fields)


def normalize_create_run_payload(payload: Any) -> NormalizedRunInputs:
    """Validate and trim create-run fields, returning normalized inputs or 422."""

    if not isinstance(payload, dict):
        raise validation_error(
            "The request body must be a JSON object.", status_code=400
        )
    try:
        raw = CreateRunRequest.model_validate(payload)
    except ValidationError as exc:
        raise _map_pydantic_error(exc) from None

    fields: list[FieldError] = []

    idea_raw = raw.idea
    idea_trimmed = idea_raw.strip()
    if not idea_trimmed:
        fields.append(_field_error("idea", "required", "Idea is required."))
    elif len(idea_trimmed) > IDEA_MAX:
        fields.append(
            _field_error("idea", "too_long", "Idea must be at most 4000 characters.")
        )

    objectives_trimmed = (raw.objectives or "").strip()
    if len(objectives_trimmed) > OBJECTIVES_MAX:
        fields.append(
            _field_error(
                "objectives", "too_long", "Objectives must be at most 1000 characters."
            )
        )

    constraints_trimmed = (raw.constraints or "").strip()
    if len(constraints_trimmed) > CONSTRAINTS_MAX:
        fields.append(
            _field_error(
                "constraints",
                "too_long",
                "Constraints must be at most 2000 characters.",
            )
        )

    place_raw = raw.place
    if place_raw is None or not place_raw.strip():
        fields.append(_field_error("place", "place_required", "A place is required."))
        place_trimmed = ""
    else:
        place_trimmed = place_raw.strip()
        if len(place_trimmed) > PLACE_MAX:
            fields.append(
                _field_error(
                    "place", "too_long", "Place must be at most 200 characters."
                )
            )

    if fields:
        raise validation_error(
            "The request is invalid.", status_code=422, fields=fields
        )
    return NormalizedRunInputs(
        idea=idea_trimmed,
        objectives=objectives_trimmed,
        constraints=constraints_trimmed,
        place=place_trimmed,
    )


def parse_approve_plan_payload(payload: Any) -> dict[str, Any]:
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise validation_error(
            "The request body must be a JSON object.", status_code=400
        )
    try:
        model = ApprovePlanRequest.model_validate(payload)
    except ValidationError as exc:
        raise _map_pydantic_error(exc) from None
    if model.plan_version is not None:
        if isinstance(model.plan_version, bool) or model.plan_version < 1:
            raise validation_error(
                "The request is invalid.",
                status_code=422,
                fields=[
                    _field_error(
                        "plan_version", "invalid", "Must be a positive integer."
                    )
                ],
            )
    return {"plan_version": model.plan_version}


def parse_reject_plan_payload(payload: Any) -> dict[str, Any]:
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise validation_error(
            "The request body must be a JSON object.", status_code=400
        )
    try:
        RejectPlanRequest.model_validate(payload)
    except ValidationError as exc:
        raise _map_pydantic_error(exc) from None
    return {}


def parse_pdf_export_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise validation_error(
            "The request body must be a JSON object.", status_code=400
        )
    fields: list[FieldError] = []
    report_id = payload.get("report_id")
    if not isinstance(report_id, str) or not report_id.strip():
        if "report_id" not in payload:
            fields.append(
                _field_error("report_id", "required", "report_id is required.")
            )
        else:
            fields.append(
                _field_error(
                    "report_id", "invalid", "report_id must be a non-empty string."
                )
            )
    depth = payload.get("depth", "deep")
    if not isinstance(depth, str) or depth not in ("short", "deep"):
        fields.append(
            _field_error("depth", "invalid", "depth must be 'short' or 'deep'.")
        )
    try:
        model = PdfExportRequest.model_validate(payload)
    except ValidationError as exc:
        mapped = _map_pydantic_error(exc)
        existing = {(f.field, f.code) for f in fields}
        for f in mapped.fields:
            if (f.field, f.code) not in existing:
                fields.append(f)
        model = None
    if fields:
        raise validation_error(
            "The request is invalid.", status_code=422, fields=fields
        )
    assert model is not None
    return {"report_id": model.report_id.strip(), "depth": model.depth}


def ensure_body_within_limit(body: bytes) -> None:
    if len(body) > MAX_BODY_BYTES:
        raise validation_error("The request body is too large.", status_code=400)
