"""Sole LLM provider boundary: credentials, timeout, bounded retries, no fallback (C-11, NFR3.1).

Rationale: provider credentials live only here; errors are safe and explicit;
only transient failures retry with 500 ms then 1,000 ms base backoff plus
U(0, 20%) jitter; callers never add nested retries.
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.observability.errors import AppError, validation_error

DEFAULT_TIMEOUT_MS = 30_000
CAP_TIMEOUT_MS = 30_000
DEFAULT_MAX_ATTEMPTS = 3
CAP_MAX_ATTEMPTS = 3
BACKOFF_BASE_MS: tuple[int, ...] = (500, 1_000)
JITTER_RATIO = 0.2

SAFE_PROVIDER_MESSAGES: dict[str, str] = {
    "provider_unavailable": "The AI provider is currently unavailable.",
    "provider_timeout": "The AI provider did not respond in time.",
    "rate_limited": "The AI provider is rate limiting requests.",
    "validation_error": "The request is invalid.",
}


@dataclass
class ProviderMessage:
    role: str
    content: str


@dataclass
class ProviderRequest:
    model_profile: str
    messages: list[dict[str, str]]
    response_format: dict[str, Any] | None = None


@dataclass
class ProviderRawResult:
    text: str
    usage: dict[str, Any] | None = None
    provider_request_id: str | None = None


@dataclass
class ProviderResponse:
    text: str
    usage: dict[str, Any] | None = None
    provider_request_id: str | None = None
    attempts: int = 1


class ProviderCallError(Exception):
    """Safe provider boundary failure mapped by callers to terminal/error codes."""

    def __init__(
        self,
        code: str,
        *,
        retryable: bool,
        recovery_action: str | None = None,
        attempts: int = 0,
    ) -> None:
        self.code = code if code in SAFE_PROVIDER_MESSAGES else "provider_unavailable"
        self.retryable = retryable
        self.recovery_action = recovery_action
        self.attempts = attempts
        self.safe_message = SAFE_PROVIDER_MESSAGES[self.code]
        super().__init__(self.safe_message)

    def to_app_error(self) -> AppError:
        status = {
            "provider_timeout": 504,
            "rate_limited": 429,
            "provider_unavailable": 502,
            "validation_error": 400,
        }.get(self.code, 502)
        return AppError(
            code=self.code,
            status_code=status,
            message=self.safe_message,
            retryable=self.retryable,
            recovery_action=self.recovery_action,
        )


class ProviderTransportError(Exception):
    """Internal transport exception with static safe code and transient flag."""

    def __init__(
        self,
        code: str,
        *,
        transient: bool,
        recovery_action: str | None = "retry",
    ) -> None:
        self.code = code if code in SAFE_PROVIDER_MESSAGES else "provider_unavailable"
        self.transient = transient
        self.recovery_action = recovery_action
        super().__init__(self.code)


class ProviderTransport(Protocol):
    async def complete(
        self, request: ProviderRequest, *, timeout_ms: int
    ) -> ProviderRawResult: ...


class HttpProviderTransport:
    """OpenAI-compatible HTTP transport; never logs credentials or prompts."""

    def __init__(self, *, api_key: str, base_url: str, model: str) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model

    async def complete(
        self, request: ProviderRequest, *, timeout_ms: int
    ) -> ProviderRawResult:
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": self._model,
            "messages": request.messages,
        }
        if request.response_format is not None:
            body["response_format"] = request.response_format
        try:
            async with httpx.AsyncClient(timeout=timeout_ms / 1000.0) as client:
                response = await client.post(url, headers=headers, json=body)
        except httpx.TimeoutException:
            raise ProviderTransportError("provider_timeout", transient=True) from None
        except (httpx.ConnectError, httpx.ReadError, httpx.NetworkError):
            raise ProviderTransportError(
                "provider_unavailable", transient=True
            ) from None
        except Exception:
            raise ProviderTransportError(
                "provider_unavailable",
                transient=False,
                recovery_action="check_configuration",
            ) from None
        status = response.status_code
        if status == 429:
            raise ProviderTransportError("rate_limited", transient=True)
        if status >= 500:
            raise ProviderTransportError("provider_unavailable", transient=True)
        if status in (400, 401, 403, 404):
            raise ProviderTransportError(
                "provider_unavailable",
                transient=False,
                recovery_action="check_configuration",
            )
        if status >= 400:
            raise ProviderTransportError("provider_unavailable", transient=False)
        try:
            data = response.json()
            text = data["choices"][0]["message"]["content"]
            if not isinstance(text, str):
                raise ValueError("content not string")
        except Exception:
            raise ProviderTransportError(
                "provider_unavailable", transient=False
            ) from None
        usage = data.get("usage") if isinstance(data.get("usage"), dict) else None
        request_id = data.get("id") if isinstance(data.get("id"), str) else None
        return ProviderRawResult(text=text, usage=usage, provider_request_id=request_id)


def validate_provider_retry_params(
    timeout_ms: int | None, max_attempts: int | None
) -> tuple[int, int]:
    if timeout_ms is None:
        timeout = DEFAULT_TIMEOUT_MS
    elif isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int):
        raise validation_error("The request is invalid.", status_code=422)
    elif timeout_ms <= 0 or timeout_ms > CAP_TIMEOUT_MS:
        raise validation_error("The request is invalid.", status_code=422)
    else:
        timeout = timeout_ms

    if max_attempts is None:
        attempts = DEFAULT_MAX_ATTEMPTS
    elif isinstance(max_attempts, bool) or not isinstance(max_attempts, int):
        raise validation_error("The request is invalid.", status_code=422)
    elif max_attempts <= 0 or max_attempts > CAP_MAX_ATTEMPTS:
        raise validation_error("The request is invalid.", status_code=422)
    else:
        attempts = max_attempts
    return timeout, attempts


SleepFn = Callable[[float], Awaitable[None]]
JitterFn = Callable[[int], float]


class ProviderGateway:
    """Provider port with validated bounds, transient retries, and no fallback."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        transport: ProviderTransport | None = None,
        sleep_fn: SleepFn | None = None,
        jitter_fn: JitterFn | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._model = model
        self._transport: ProviderTransport = transport or HttpProviderTransport(
            api_key=api_key, base_url=base_url, model=model
        )
        self._sleep: SleepFn = sleep_fn or asyncio.sleep
        self._jitter: JitterFn = jitter_fn or (
            lambda base: random.uniform(0, JITTER_RATIO * base)
        )
        self._sleeps_ms: list[float] = []
        self._attempts_last = 0

    @property
    def recorded_sleeps_ms(self) -> list[float]:
        return list(self._sleeps_ms)

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model_profile: str = "default",
        response_format: dict[str, Any] | None = None,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> ProviderResponse:
        timeout, attempts_limit = validate_provider_retry_params(
            timeout_ms, max_attempts
        )
        request = ProviderRequest(
            model_profile=model_profile,
            messages=[dict(m) for m in messages],
            response_format=response_format,
        )
        last_error: ProviderTransportError | None = None
        attempts_used = 0
        for attempt in range(1, attempts_limit + 1):
            attempts_used = attempt
            try:
                raw = await self._transport.complete(request, timeout_ms=timeout)
            except ProviderTransportError as exc:
                last_error = exc
                if not exc.transient or attempt == attempts_limit:
                    break
                base = BACKOFF_BASE_MS[min(attempt - 1, len(BACKOFF_BASE_MS) - 1)]
                raw_jitter = float(self._jitter(base))
                jitter = max(0.0, min(raw_jitter, JITTER_RATIO * base))
                wait_ms = base + jitter
                self._sleeps_ms.append(wait_ms)
                await self._sleep(wait_ms / 1000.0)
                continue
            self._attempts_last = attempts_used
            return ProviderResponse(
                text=raw.text,
                usage=raw.usage,
                provider_request_id=raw.provider_request_id,
                attempts=attempts_used,
            )
        self._attempts_last = attempts_used
        if last_error is None:
            raise ProviderCallError(
                "provider_unavailable",
                retryable=True,
                recovery_action="retry",
                attempts=attempts_used,
            )
        raise ProviderCallError(
            last_error.code,
            retryable=last_error.transient,
            recovery_action=last_error.recovery_action,
            attempts=attempts_used,
        )


class UnconfiguredProvider:
    """Explicit no-provider boundary: no silent transmission or fallback (BR6.2)."""

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model_profile: str = "default",
        response_format: dict[str, Any] | None = None,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> ProviderResponse:
        raise ProviderCallError(
            "provider_unavailable",
            retryable=False,
            recovery_action="check_configuration",
            attempts=0,
        )


def provider_from_config_values(
    *,
    api_key: str | None,
    base_url: str | None,
    model: str | None,
    transport: ProviderTransport | None = None,
    sleep_fn: SleepFn | None = None,
    jitter_fn: JitterFn | None = None,
) -> ProviderGateway | UnconfiguredProvider:
    if api_key and base_url and model:
        return ProviderGateway(
            api_key=api_key,
            base_url=base_url,
            model=model,
            transport=transport,
            sleep_fn=sleep_fn,
            jitter_fn=jitter_fn,
        )
    return UnconfiguredProvider()
