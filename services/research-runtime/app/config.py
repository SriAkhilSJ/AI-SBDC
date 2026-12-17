"""Startup configuration and secret loading with fail-closed diagnostics.

Rationale (NFR1.1, NFR1.6, NFR7.4): required secrets have no defaults and are
validated before serving. Diagnostics name only the configuration key and the
expected form; values, prefixes, and stack traces are never emitted.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

_SCHEMA_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ConfigError(Exception):
    """Fail-closed configuration/readiness error with a safe public message."""

    def __init__(self, key: str, expected_form: str) -> None:
        self.key = key
        self.expected_form = expected_form
        self.safe_message = f"{key} is missing or invalid; expected {expected_form}."
        super().__init__(self.safe_message)


def _secret_field() -> object:
    return field(repr=False, default=None)


@dataclass
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    cursor_secret: str = field(repr=False)
    database_url: str = field(repr=False)
    database_schema: str = "public"
    provider_api_key: str | None = field(repr=False, default=None)
    provider_base_url: str | None = None
    provider_model: str | None = None
    runtime_base_url: str | None = None
    allowed_origin: str | None = None
    web_transport: str = "unavailable"
    pdf_adapter_secret: str | None = field(repr=False, default=None)
    pdf_renderer_url: str | None = None
    provider_configured: bool = False
    host: str = "127.0.0.1"
    port: int = 8000

    @property
    def cursor_secret_bytes(self) -> bytes:
        return self.cursor_secret.encode("utf-8")

    @property
    def has_provider_config(self) -> bool:
        return bool(
            self.provider_configured
            and self.provider_api_key
            and self.provider_base_url
            and self.provider_model
        )


def _validate_url(value: str, key: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ConfigError(key, "an http(s) URL with a host")
    return value.strip()


def load_settings(
    env: Mapping[str, str] | None = None, *, require_database: bool = True
) -> Settings:
    """Load and validate settings from the environment; never echo values."""

    source = os.environ if env is None else env

    secret = source.get("SBDC_CURSOR_SECRET")
    if not secret or len(secret.encode("utf-8")) < 32:
        raise ConfigError(
            "SBDC_CURSOR_SECRET",
            "at least 32 random bytes from environment/secret store",
        )

    database_url = (source.get("SBDC_DATABASE_URL") or "").strip()
    if require_database:
        if not database_url:
            raise ConfigError("SBDC_DATABASE_URL", "a postgresql:// connection URL")
        parsed = urlsplit(database_url)
        if parsed.scheme not in ("postgresql", "postgres") or not parsed.hostname:
            raise ConfigError("SBDC_DATABASE_URL", "a postgresql:// connection URL")

    schema = (source.get("SBDC_DATABASE_SCHEMA") or "public").strip()
    if not _SCHEMA_RE.match(schema):
        raise ConfigError("SBDC_DATABASE_SCHEMA", "a simple SQL schema identifier")

    provider_api_key = (source.get("SBDC_PROVIDER_API_KEY") or "").strip() or None
    provider_base_url = (source.get("SBDC_PROVIDER_BASE_URL") or "").strip() or None
    provider_model = (source.get("SBDC_PROVIDER_MODEL") or "").strip() or None
    provider_values = [provider_api_key, provider_base_url, provider_model]
    provider_configured = False
    if any(provider_values):
        if not provider_api_key:
            raise ConfigError(
                "SBDC_PROVIDER_API_KEY",
                "a server-side provider credential when a provider is configured",
            )
        if not provider_base_url:
            raise ConfigError(
                "SBDC_PROVIDER_BASE_URL",
                "an approved http(s) provider base URL when a provider is configured",
            )
        if not provider_model:
            raise ConfigError(
                "SBDC_PROVIDER_MODEL",
                "an approved model identifier when a provider is configured",
            )
        provider_base_url = _validate_url(provider_base_url, "SBDC_PROVIDER_BASE_URL")
        provider_configured = True

    runtime_base_url = (source.get("SBDC_RUNTIME_BASE_URL") or "").strip() or None
    if runtime_base_url is not None:
        runtime_base_url = _validate_url(runtime_base_url, "SBDC_RUNTIME_BASE_URL")

    allowed_origin = (source.get("SBDC_ALLOWED_ORIGIN") or "").strip() or None
    if allowed_origin is not None:
        if "*" in allowed_origin:
            raise ConfigError(
                "SBDC_ALLOWED_ORIGIN",
                "one explicit frontend origin without wildcards",
            )
        parsed_origin = urlsplit(allowed_origin)
        if (
            parsed_origin.scheme not in ("http", "https")
            or not parsed_origin.netloc
            or parsed_origin.path not in ("", "/")
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise ConfigError(
                "SBDC_ALLOWED_ORIGIN",
                "one explicit frontend origin (scheme://host[:port]) without wildcards",
            )
        allowed_origin = f"{parsed_origin.scheme}://{parsed_origin.netloc}"

    pdf_secret = (source.get("SBDC_PDF_ADAPTER_SECRET") or "").strip() or None
    pdf_renderer_url = (source.get("SBDC_PDF_RENDERER_URL") or "").strip() or None
    if pdf_renderer_url is not None:
        pdf_renderer_url = _validate_url(pdf_renderer_url, "SBDC_PDF_RENDERER_URL")

    web_transport = (source.get("SBDC_WEB_TRANSPORT") or "unavailable").strip().lower()
    if web_transport != "unavailable":
        raise ConfigError(
            "SBDC_WEB_TRANSPORT",
            "unavailable (public-web live transport is deferred to "
            "u3-research-workers-evidence in U1)",
        )

    return Settings(
        cursor_secret=secret,
        database_url=database_url,
        database_schema=schema,
        provider_api_key=provider_api_key,
        provider_base_url=provider_base_url,
        provider_model=provider_model,
        runtime_base_url=runtime_base_url,
        allowed_origin=allowed_origin,
        web_transport=web_transport,
        pdf_adapter_secret=pdf_secret,
        pdf_renderer_url=pdf_renderer_url,
        provider_configured=provider_configured,
    )
