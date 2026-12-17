"""V2 safe error envelope and allowlisted error codes (NFR7.2, BR4.4).

Rationale: every failure crossing the HTTP boundary maps to a static safe
message with an allowlisted code; internal exception text, stack traces, SQL,
secrets, raw run capabilities, and user input never reach clients or logs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ALLOWED_ERROR_CODES: frozenset[str] = frozenset(
    {
        "validation_error",
        "unauthorized_run",
        "not_found",
        "conflict",
        "invalid_state",
        "plan_version_conflict",
        "deletion_incomplete",
        "plan_failed",
        "provider_unavailable",
        "provider_timeout",
        "rate_limited",
        "source_blocked",
        "source_timeout",
        "pdf_unavailable",
        "internal_error",
        "unauthorized_caller",
    }
)

ALLOWED_RECOVERY_ACTIONS: frozenset[str] = frozenset(
    {
        "retry",
        "resume",
        "start_new_research",
        "review_evidence",
        "retry_delete",
        "check_configuration",
    }
)

ALLOWED_FIELD_CODES: frozenset[str] = frozenset(
    {"required", "too_long", "place_required", "invalid"}
)


def safe_message_for(code: str) -> str:
    """Return a static plain-language message for an allowlisted code."""

    messages: dict[str, str] = {
        "validation_error": "The request is invalid.",
        "unauthorized_run": "The research run could not be authorized.",
        "not_found": "The requested resource was not found.",
        "conflict": "The request conflicts with an existing request or active run.",
        "invalid_state": "This action is not valid for the run's current state.",
        "plan_version_conflict": "The plan has changed since it was reviewed.",
        "deletion_incomplete": "The research run could not be fully deleted yet.",
        "plan_failed": "The research plan could not be generated.",
        "provider_unavailable": "The AI provider is currently unavailable.",
        "provider_timeout": "The AI provider did not respond in time.",
        "rate_limited": "The AI provider is rate limiting requests.",
        "source_blocked": "A source could not be accessed safely.",
        "source_timeout": "A source did not respond in time.",
        "pdf_unavailable": "PDF rendering is currently unavailable.",
        "internal_error": "The server could not complete the request safely.",
        "unauthorized_caller": "The internal caller could not be authorized.",
    }
    return messages.get(code, messages["internal_error"])


@dataclass
class FieldError:
    field: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        code = self.code if self.code in ALLOWED_FIELD_CODES else "invalid"
        return {"field": self.field, "code": code, "message": self.message}


@dataclass
class AppError(Exception):
    """Domain/application error mapped to the V2 error envelope."""

    code: str
    status_code: int
    message: str | None = None
    retryable: bool = False
    recovery_action: str | None = None
    fields: list[FieldError] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.code not in ALLOWED_ERROR_CODES:
            self.code = "internal_error"
        if self.recovery_action is not None and (
            self.recovery_action not in ALLOWED_RECOVERY_ACTIONS
        ):
            self.recovery_action = None
        if not self.message:
            self.message = safe_message_for(self.code)
        super().__init__(self.message)

    def to_envelope(self) -> dict[str, Any]:
        detail: dict[str, Any] = {
            "code": self.code,
            "message": self.message or safe_message_for(self.code),
            "retryable": bool(self.retryable),
        }
        if self.recovery_action:
            detail["recovery_action"] = self.recovery_action
        if self.fields:
            detail["fields"] = [item.to_dict() for item in self.fields]
        for key, value in self.extra.items():
            if key not in detail and isinstance(value, (list, str, int, bool)):
                detail[key] = value
        return {"error": detail}


def validation_error(
    message: str = "The request is invalid.",
    *,
    status_code: int = 400,
    fields: list[FieldError] | None = None,
) -> AppError:
    return AppError(
        code="validation_error",
        status_code=status_code,
        message=message,
        retryable=False,
        fields=fields or [],
    )


def unauthorized_run() -> AppError:
    return AppError(
        code="unauthorized_run",
        status_code=401,
        message=safe_message_for("unauthorized_run"),
        retryable=False,
    )


def not_found(message: str | None = None) -> AppError:
    return AppError(
        code="not_found",
        status_code=404,
        message=message or safe_message_for("not_found"),
        retryable=False,
    )


def conflict(
    message: str | None = None,
    *,
    retryable: bool = False,
    recovery_action: str | None = None,
) -> AppError:
    return AppError(
        code="conflict",
        status_code=409,
        message=message or safe_message_for("conflict"),
        retryable=retryable,
        recovery_action=recovery_action,
    )


def invalid_state(
    message: str | None = None, *, recovery_action: str | None = None
) -> AppError:
    return AppError(
        code="invalid_state",
        status_code=409,
        message=message or safe_message_for("invalid_state"),
        retryable=False,
        recovery_action=recovery_action,
    )


def plan_version_conflict() -> AppError:
    return AppError(
        code="plan_version_conflict",
        status_code=409,
        message=safe_message_for("plan_version_conflict"),
        retryable=False,
    )


def deletion_incomplete(remaining_categories: list[str]) -> AppError:
    return AppError(
        code="deletion_incomplete",
        status_code=503,
        message=safe_message_for("deletion_incomplete"),
        retryable=True,
        recovery_action="retry_delete",
        extra={"remaining_categories": list(remaining_categories)},
    )


def pdf_unavailable() -> AppError:
    return AppError(
        code="pdf_unavailable",
        status_code=503,
        message=safe_message_for("pdf_unavailable"),
        retryable=True,
        recovery_action="retry",
    )
