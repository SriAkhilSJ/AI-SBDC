"""Unit tests for ProviderGateway timeouts, bounded retries, jitter, and no-fallback (C-11, NFR3.1)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from app.adapters import provider_gateway as pg
from app.adapters.provider_gateway import (
    HttpProviderTransport,
    ProviderCallError,
    ProviderGateway,
    ProviderRawResult,
    ProviderRequest,
    ProviderTransportError,
    UnconfiguredProvider,
    provider_from_config_values,
    validate_provider_retry_params,
)
from app.observability.errors import AppError


class FakeTransport:
    def __init__(self, outcomes: list[Any]) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[tuple[ProviderRequest, int]] = []

    async def complete(
        self, request: ProviderRequest, *, timeout_ms: int
    ) -> ProviderRawResult:
        self.calls.append((request, timeout_ms))
        outcome = self.outcomes.pop(0) if self.outcomes else ProviderRawResult("ok")
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class RecordingSleeper:
    def __init__(self) -> None:
        self.seconds: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)


async def test_defaults_and_in_range_overrides_are_applied_and_validated() -> None:
    """NFR3.1: omitted defaults are 30,000 ms / 3 attempts; in-range values are honored."""
    transport = FakeTransport(
        [ProviderRawResult("hello", {"total_tokens": 3}, "req_1")]
    )
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
    )
    response = await gateway.complete(
        [{"role": "user", "content": "hi"}], model_profile="planning"
    )
    assert response.text == "hello"
    assert response.usage == {"total_tokens": 3}
    assert response.provider_request_id == "req_1"
    assert response.attempts == 1
    request, timeout = transport.calls[0]
    assert timeout == 30_000
    assert request.model_profile == "planning"
    assert request.messages == [{"role": "user", "content": "hi"}]

    transport2 = FakeTransport([ProviderRawResult("ok")])
    gateway2 = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport2,
    )
    await gateway2.complete(
        [{"role": "user", "content": "x"}], timeout_ms=2500, max_attempts=2
    )
    assert transport2.calls[0][1] == 2500
    assert validate_provider_retry_params(None, None) == (30_000, 3)
    assert validate_provider_retry_params(1, 1) == (1, 1)


@pytest.mark.parametrize(
    "timeout_ms,max_attempts",
    [
        (0, 3),
        (-5, 3),
        (30_001, 3),
        (True, 3),
        (30_000, 0),
        (30_000, 4),
        (30_000, True),
        ("x", 3),
    ],
)
async def test_out_of_range_or_non_positive_retry_params_rejected_before_external_call(
    timeout_ms: Any, max_attempts: Any
) -> None:
    """NFR3.1: callers can only shorten within caps; invalid values fail before transport call."""
    transport = FakeTransport([ProviderRawResult("ok")])
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
    )
    with pytest.raises(AppError) as excinfo:
        await gateway.complete(
            [{"role": "user", "content": "x"}],
            timeout_ms=timeout_ms,
            max_attempts=max_attempts,
        )
    assert excinfo.value.code == "validation_error"
    assert excinfo.value.status_code == 422
    assert transport.calls == []


async def test_transient_failures_retry_with_bounded_backoff_and_jitter() -> None:
    """NFR3.1: transient failures retry (500 ms then 1,000 ms base + U(0,20%) jitter) and recover."""
    transport = FakeTransport(
        [
            ProviderTransportError("rate_limited", transient=True),
            ProviderTransportError("provider_unavailable", transient=True),
            ProviderRawResult("recovered"),
        ]
    )
    sleeper = RecordingSleeper()
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
        sleep_fn=sleeper,
        jitter_fn=lambda base: base * 0.2,
    )
    response = await gateway.complete([{"role": "user", "content": "x"}])
    assert response.attempts == 3 and response.text == "recovered"
    assert len(transport.calls) == 3
    assert gateway.recorded_sleeps_ms == [600.0, 1200.0]
    assert sleeper.seconds == [0.6, 1.2]
    assert sum(gateway.recorded_sleeps_ms) <= (500 * 1.2 + 1000 * 1.2)


async def test_jitter_is_clamped_and_never_unbounded() -> None:
    """NFR3.1: injected jitter is clamped to at most 20% of the base delay."""
    transport = FakeTransport(
        [
            ProviderTransportError("provider_timeout", transient=True),
            ProviderTransportError("provider_timeout", transient=True),
            ProviderRawResult("ok"),
        ]
    )
    sleeper = RecordingSleeper()
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
        sleep_fn=sleeper,
        jitter_fn=lambda base: base * 100,
    )
    await gateway.complete([{"role": "user", "content": "x"}])
    assert gateway.recorded_sleeps_ms == [600.0, 1200.0]
    assert sleeper.seconds == [0.6, 1.2]


async def test_non_retryable_authentication_and_configuration_errors_do_not_retry() -> (
    None
):
    """C-11: HTTP 4xx/auth/config errors are non-retryable with check_configuration guidance."""
    transport = FakeTransport(
        [
            ProviderTransportError(
                "provider_unavailable",
                transient=False,
                recovery_action="check_configuration",
            )
        ]
    )
    sleeper = RecordingSleeper()
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
        sleep_fn=sleeper,
    )
    with pytest.raises(ProviderCallError) as excinfo:
        await gateway.complete([{"role": "user", "content": "x"}], max_attempts=3)
    error = excinfo.value
    assert error.code == "provider_unavailable"
    assert error.retryable is False
    assert error.recovery_action == "check_configuration"
    assert error.attempts == 1
    assert len(transport.calls) == 1
    assert sleeper.seconds == []
    app_error = error.to_app_error()
    assert app_error.status_code == 502
    assert app_error.recovery_action == "check_configuration"
    assert "test-key" not in str(app_error.to_envelope())


async def test_exhausted_transient_failures_are_explicit_and_bounded() -> None:
    """NFR3.1: after 3 attempts a bounded explicit error is raised (no silent fallback)."""
    transport = FakeTransport(
        [
            ProviderTransportError("provider_timeout", transient=True),
            ProviderTransportError("provider_timeout", transient=True),
            ProviderTransportError("provider_timeout", transient=True),
        ]
    )
    sleeper = RecordingSleeper()
    gateway = ProviderGateway(
        api_key="test-key",
        base_url="https://provider.example/v1",
        model="model-a",
        transport=transport,
        sleep_fn=sleeper,
        jitter_fn=lambda base: 0.0,
    )
    with pytest.raises(ProviderCallError) as excinfo:
        await gateway.complete([{"role": "user", "content": "x"}])
    error = excinfo.value
    assert error.code == "provider_timeout"
    assert error.retryable is True
    assert error.attempts == 3
    assert len(transport.calls) == 3
    assert gateway.recorded_sleeps_ms == [500.0, 1000.0]
    assert sleeper.seconds == [0.5, 1.0]
    assert error.to_app_error().status_code == 504


async def test_unconfigured_provider_fails_explicitly_without_transmission_or_fallback() -> (
    None
):
    """BR6.2/C-11: missing provider config fails explicitly with check_configuration and no fallback."""
    provider = provider_from_config_values(api_key=None, base_url=None, model=None)
    assert isinstance(provider, UnconfiguredProvider)
    with pytest.raises(ProviderCallError) as excinfo:
        await provider.complete([{"role": "user", "content": "x"}])
    assert excinfo.value.code == "provider_unavailable"
    assert excinfo.value.retryable is False
    assert excinfo.value.recovery_action == "check_configuration"
    assert excinfo.value.attempts == 0
    partial = provider_from_config_values(api_key="key", base_url=None, model="m")
    assert isinstance(partial, UnconfiguredProvider)
    configured = provider_from_config_values(
        api_key="key",
        base_url="https://provider.example/v1",
        model="m",
        transport=FakeTransport([]),
    )
    assert isinstance(configured, ProviderGateway)


async def test_http_transport_maps_success_statuses_and_does_not_log_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C-11: HTTP transport maps success/429/5xx/4xx/timeouts without exposing the API key."""
    seen: list[dict[str, Any]] = []

    class FakeResponse:
        def __init__(self, status: int, json_data: Any = None) -> None:
            self.status_code = status
            self._json = json_data or {}
            self.content = b"{}"

        def json(self) -> Any:
            return self._json

    class FakeClient:
        response_status = 200
        raised: Exception | None = None

        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def post(
            self, url: str, headers: dict[str, str], json: dict[str, Any]
        ) -> FakeResponse:
            seen.append({"url": url, "headers": headers, "json": json})
            if FakeClient.raised is not None:
                raise FakeClient.raised
            return FakeResponse(
                FakeClient.response_status,
                {
                    "choices": [{"message": {"content": "done"}}],
                    "usage": {"total": 1},
                    "id": "req",
                },
            )

    monkeypatch.setattr(pg.httpx, "AsyncClient", FakeClient)
    transport = HttpProviderTransport(
        api_key="SENTINEL-PROVIDER-KEY",
        base_url="https://provider.example/v1/",
        model="m",
    )
    request = ProviderRequest(
        model_profile="default",
        messages=[{"role": "user", "content": "hi"}],
        response_format={"type": "json_object"},
    )
    result = await transport.complete(request, timeout_ms=1000)
    assert result.text == "done" and result.provider_request_id == "req"
    assert seen[0]["url"] == "https://provider.example/v1/chat/completions"
    assert seen[0]["headers"]["Authorization"] == "Bearer SENTINEL-PROVIDER-KEY"
    assert seen[0]["json"]["model"] == "m"

    for status, code, transient in [
        (429, "rate_limited", True),
        (503, "provider_unavailable", True),
        (401, "provider_unavailable", False),
        (400, "provider_unavailable", False),
        (404, "provider_unavailable", False),
    ]:
        FakeClient.response_status = status
        with pytest.raises(ProviderTransportError) as excinfo:
            await transport.complete(request, timeout_ms=1000)
        assert excinfo.value.code == code
        assert excinfo.value.transient is transient
        assert "SENTINEL" not in str(excinfo.value)

    FakeClient.raised = httpx.TimeoutException("timeout")
    with pytest.raises(ProviderTransportError) as excinfo:
        await transport.complete(request, timeout_ms=1000)
    assert excinfo.value.code == "provider_timeout" and excinfo.value.transient is True

    FakeClient.raised = httpx.ConnectError("down")
    with pytest.raises(ProviderTransportError) as excinfo:
        await transport.complete(request, timeout_ms=1000)
    assert (
        excinfo.value.code == "provider_unavailable" and excinfo.value.transient is True
    )
