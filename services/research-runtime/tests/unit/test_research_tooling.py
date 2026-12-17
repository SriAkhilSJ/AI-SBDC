"""Unit tests for safe URL policy, SSRF/redirect guards, extraction, and bounded web retries (C-12, NFR3.2)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from app.adapters.research_tooling import (
    RawFetchResponse,
    ResearchTooling,
    SearchResultItem,
    ToolCallError,
    WebTransportError,
    basic_url_policy,
    canonical_source_url,
    dedup_key_for_url,
    independence_key_for_url,
    is_public_ip,
    validate_public_url,
)
from app.observability.errors import AppError


def PUBLIC_RESOLVER(host: str) -> list[str]:
    return ["93.184.216.34"]


class FakeWebTransport:
    def __init__(
        self,
        *,
        search_outcomes: list[Any] | None = None,
        fetch_outcomes: list[Any] | None = None,
    ) -> None:
        self.search_outcomes = list(search_outcomes or [])
        self.fetch_outcomes = list(fetch_outcomes or [])
        self.search_calls: list[tuple[str, int]] = []
        self.fetch_calls: list[tuple[str, int]] = []

    async def search(self, query: str, *, timeout_ms: int) -> list[SearchResultItem]:
        self.search_calls.append((query, timeout_ms))
        outcome = (
            self.search_outcomes.pop(0)
            if self.search_outcomes
            else [SearchResultItem("https://example.com/a", "A")]
        )
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def fetch(self, url: str, *, timeout_ms: int) -> RawFetchResponse:
        self.fetch_calls.append((url, timeout_ms))
        outcome = (
            self.fetch_outcomes.pop(0)
            if self.fetch_outcomes
            else RawFetchResponse(
                200, "<html><title>T</title><body>Body</body></html>", "text/html"
            )
        )
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class RecordingSleeper:
    def __init__(self) -> None:
        self.seconds: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)


def _tooling(transport: FakeWebTransport, **kwargs: Any) -> ResearchTooling:
    sleeper = kwargs.pop("sleep_fn", RecordingSleeper())
    return ResearchTooling(
        transport=transport,
        resolver=kwargs.pop("resolver", PUBLIC_RESOLVER),
        clock=kwargs.pop("clock", None),
        sleep_fn=sleeper,
        jitter_fn=kwargs.pop("jitter_fn", lambda base: 0.2 * base),
        **kwargs,
    )


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/a",
        "data:text/plain,hi",
        "javascript:alert(1)",
        "gopher://example.com/",
        "ws://example.com/a",
        "wss://example.com/a",
        "mailto:x@example.com",
        "http://localhost/a",
        "http://sub.localhost/a",
        "http://127.0.0.1/a",
        "http://10.0.0.1/a",
        "http://172.16.0.1/a",
        "http://192.168.1.1/a",
        "http://169.254.169.254/latest",
        "http://100.64.0.1/a",
        "http://[::1]/a",
        "http://[fd00:ec2::254]/a",
        "http://metadata.google.internal/a",
        "http://metadata/a",
        "http://internal.corp/a",
        "http://intranet.local/a",
        "https://user:pass@example.com/a",
        "https://example.com/a#frag",
        "https://example.com/a?x=1#",
        "https://example.com:8443/a",
        "not a url",
        "",
    ],
)
async def test_unsafe_schemes_and_private_or_malformed_urls_are_blocked_before_request(
    url: str,
) -> None:
    """NFR1.4/BR4.3: unsafe schemes/private/local/metadata targets are blocked before any request."""
    transport = FakeWebTransport()
    tooling = _tooling(transport, jitter_fn=lambda base: 0.0)
    with pytest.raises(ToolCallError) as excinfo:
        await tooling.fetch(url)
    assert excinfo.value.code == "source_blocked"
    assert excinfo.value.retryable is False
    assert transport.fetch_calls == []
    assert tooling.transport_calls == 0


def test_public_ip_classification_blocks_private_link_local_cgnat_metadata_and_mapped_ips() -> (
    None
):
    """NFR1.4: IP classifier permits global unicast only and blocks private/local/metadata ranges."""
    for address in ("93.184.216.34", "8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"):
        assert is_public_ip(address) is True, address
    for address in (
        "127.0.0.1",
        "10.1.2.3",
        "172.16.0.1",
        "192.168.0.5",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "::1",
        "::",
        "fe80::1",
        "fc00::1",
        "::ffff:127.0.0.1",
        "not-an-ip",
    ):
        assert is_public_ip(address) is False, address


def test_resolver_must_return_only_public_addresses_and_failures_are_blocked() -> None:
    """NFR1.4: every resolved address must be public; mixed private resolution blocks the whole host."""
    assert (
        validate_public_url("https://example.com/a", lambda host: ["93.184.216.34"])
        == "https://example.com/a"
    )
    assert (
        validate_public_url("https://93.184.216.34/a", lambda host: [])
        == "https://93.184.216.34/a"
    )
    for resolver in (
        lambda host: ["10.0.0.5"],
        lambda host: ["93.184.216.34", "192.168.1.2"],
        lambda host: [],
        lambda host: (_ for _ in ()).throw(RuntimeError("dns failure")),
    ):
        with pytest.raises(ToolCallError) as excinfo:
            validate_public_url("https://example.com/a", resolver)
        assert excinfo.value.code == "source_blocked"
    with pytest.raises(ToolCallError):
        validate_public_url("http://127.0.0.1/a", lambda host: ["93.184.216.34"])
    with pytest.raises(ToolCallError):
        basic_url_policy("https://example.com/a#fragment")


async def test_fetch_and_search_use_defaults_and_return_traceable_results() -> None:
    """C-12: default timeout is 15,000 ms, max 3 attempts, with read-only structured results."""
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class Clock:
        def now_utc(self) -> datetime:
            return now

        def monotonic_ns(self) -> int:
            return 1

    transport = FakeWebTransport(
        search_outcomes=[[SearchResultItem("https://example.com/a", "A")]],
        fetch_outcomes=[
            RawFetchResponse(
                200,
                "<html><head><title>Title</title></head><body>Hello</body></html>",
                "text/html",
            )
        ],
    )
    tooling = _tooling(transport, clock=Clock(), jitter_fn=lambda base: 0.0)
    results = await tooling.search("market query")
    assert results == [SearchResultItem("https://example.com/a", "A")]
    assert transport.search_calls == [("market query", 15_000)]
    fetched = await tooling.fetch("https://example.com/a")
    assert fetched.final_url == "https://example.com/a"
    assert fetched.status_code == 200
    assert fetched.retrieved_at == now
    assert transport.fetch_calls == [("https://example.com/a", 15_000)]
    extracted = await tooling.extract(
        "https://example.com/a", fetched.content, fetched.content_type
    )
    assert extracted.title == "Title"
    assert extracted.text == "Hello"


async def test_search_transient_failures_retry_with_250_then_500ms_backoff_plus_jitter() -> (
    None
):
    """NFR3.2: transient search failures retry with 250 ms then 500 ms base + U(0,20%) jitter."""
    transport = FakeWebTransport(
        search_outcomes=[
            WebTransportError("timeout"),
            WebTransportError("connection_reset"),
            [SearchResultItem("https://example.com/a", "A")],
        ]
    )
    sleeper = RecordingSleeper()
    tooling = _tooling(transport, sleep_fn=sleeper, jitter_fn=lambda base: 0.2 * base)
    results = await tooling.search("query")
    assert results and len(transport.search_calls) == 3
    assert tooling.recorded_sleeps_ms == [300.0, 600.0]
    assert sleeper.seconds == [0.3, 0.6]
    assert tooling.recorded_sleeps_ms[0] <= 250 * 1.2
    assert tooling.recorded_sleeps_ms[1] <= 500 * 1.2


@pytest.mark.parametrize(
    "error_kind,expected_code,expected_retryable",
    [
        ("timeout", "source_timeout", True),
        ("connection_reset", "provider_unavailable", True),
        ("rate_limited", "provider_unavailable", True),
        ("server_error", "provider_unavailable", True),
        ("unavailable", "source_blocked", False),
    ],
)
async def test_search_failure_classification_and_no_unbounded_retries(
    error_kind: str, expected_code: str, expected_retryable: bool
) -> None:
    """NFR3.2: transient-only bounded retries; non-transient failures never retry."""
    transport = FakeWebTransport(
        search_outcomes=[
            WebTransportError(error_kind),
            WebTransportError(error_kind),
            WebTransportError(error_kind),
        ]
    )
    sleeper = RecordingSleeper()
    tooling = _tooling(transport, sleep_fn=sleeper, jitter_fn=lambda base: 0.0)
    with pytest.raises(ToolCallError) as excinfo:
        await tooling.search("query", max_attempts=3)
    assert excinfo.value.code == expected_code
    assert excinfo.value.retryable is expected_retryable
    assert len(transport.search_calls) == (1 if error_kind == "unavailable" else 3)
    assert sleeper.seconds == ([] if error_kind == "unavailable" else [0.25, 0.5])


async def test_fetch_retries_transient_statuses_but_not_4xx_and_never_retries_blocked_urls() -> (
    None
):
    """C-12/NFR3.2: 429/5xx/timeouts retry; 404 and blocked targets never retry."""
    transport = FakeWebTransport(
        fetch_outcomes=[
            RawFetchResponse(429, "", "text/plain"),
            RawFetchResponse(503, "", "text/plain"),
            RawFetchResponse(200, "ok", "text/plain"),
        ]
    )
    sleeper = RecordingSleeper()
    tooling = _tooling(transport, sleep_fn=sleeper, jitter_fn=lambda base: 0.0)
    result = await tooling.fetch("https://example.com/a")
    assert result.status_code == 200 and result.content == "ok"
    assert len(transport.fetch_calls) == 3
    assert sleeper.seconds == [0.25, 0.5]

    transport_404 = FakeWebTransport(
        fetch_outcomes=[RawFetchResponse(404, "missing", "text/plain")]
    )
    tooling_404 = _tooling(
        transport_404, sleep_fn=RecordingSleeper(), jitter_fn=lambda base: 0.0
    )
    with pytest.raises(ToolCallError) as excinfo:
        await tooling_404.fetch("https://example.com/missing")
    assert excinfo.value.code == "source_blocked"
    assert len(transport_404.fetch_calls) == 1

    transport_timeout = FakeWebTransport(
        fetch_outcomes=[
            WebTransportError("timeout"),
            WebTransportError("timeout"),
            WebTransportError("timeout"),
        ]
    )
    tooling_timeout = _tooling(
        transport_timeout, sleep_fn=RecordingSleeper(), jitter_fn=lambda base: 0.0
    )
    with pytest.raises(ToolCallError) as excinfo2:
        await tooling_timeout.fetch("https://example.com/slow")
    assert excinfo2.value.code == "source_timeout" and excinfo2.value.retryable is True
    assert len(transport_timeout.fetch_calls) == 3


async def test_redirect_chain_is_revalidated_relative_targets_resolved_and_hop_limit_enforced() -> (
    None
):
    """NFR1.4: every redirect target is revalidated; relative targets resolve; max 5 hops; private redirect blocked."""
    transport = FakeWebTransport(
        fetch_outcomes=[
            RawFetchResponse(302, "", "text/plain", headers={"Location": "/next"}),
            RawFetchResponse(
                301,
                "",
                "text/plain",
                headers={"Location": "https://other.example.com/final"},
            ),
            RawFetchResponse(200, "done", "text/plain"),
        ]
    )
    tooling = _tooling(transport, jitter_fn=lambda base: 0.0)
    result = await tooling.fetch("https://example.com/start")
    assert result.final_url == "https://other.example.com/final"
    assert [call[0] for call in transport.fetch_calls] == [
        "https://example.com/start",
        "https://example.com/next",
        "https://other.example.com/final",
    ]

    private_transport = FakeWebTransport(
        fetch_outcomes=[
            RawFetchResponse(
                302, "", "text/plain", headers={"Location": "http://10.0.0.1/admin"}
            )
        ]
    )
    private_tooling = _tooling(
        private_transport,
        resolver=lambda host: ["10.0.0.1"] if host == "10.0.0.1" else ["93.184.216.34"],
        jitter_fn=lambda base: 0.0,
    )
    with pytest.raises(ToolCallError) as excinfo:
        await private_tooling.fetch("https://example.com/start")
    assert excinfo.value.code == "source_blocked"
    assert len(private_transport.fetch_calls) == 1

    missing_location = FakeWebTransport(
        fetch_outcomes=[RawFetchResponse(302, "", "text/plain")]
    )
    with pytest.raises(ToolCallError) as excinfo2:
        await _tooling(missing_location, jitter_fn=lambda base: 0.0).fetch(
            "https://example.com/a"
        )
    assert excinfo2.value.code == "source_blocked"

    loop_transport = FakeWebTransport(
        fetch_outcomes=[
            RawFetchResponse(
                302, "", "text/plain", headers={"Location": "https://example.com/loop"}
            )
            for _ in range(10)
        ]
    )
    with pytest.raises(ToolCallError) as excinfo3:
        await _tooling(loop_transport, jitter_fn=lambda base: 0.0).fetch(
            "https://example.com/loop"
        )
    assert excinfo3.value.code == "source_blocked"
    assert len(loop_transport.fetch_calls) == 6


async def test_extraction_strips_scripts_and_styles_and_rejects_empty_or_unsafe_inputs() -> (
    None
):
    """BR4.3: fetched content is untrusted data; scripts/styles are stripped, never executed."""
    tooling = _tooling(FakeWebTransport(), jitter_fn=lambda base: 0.0)
    html_content = (
        "<html><head><title>Page &amp; Title</title><style>.x{}</style>"
        "<script>steal()</script></head><body><noscript>no</noscript>"
        "<p>Safe &amp; useful text.</p></body></html>"
    )
    result = await tooling.extract("https://example.com/a", html_content, "text/html")
    assert result.title == "Page & Title"
    assert "Safe & useful text." in result.text
    for forbidden in ("steal", ".x{", "no"):
        assert forbidden not in result.text
    plain = await tooling.extract(
        "https://example.com/b", "  Plain   text\ncontent  ", "text/plain"
    )
    assert plain.title is None and plain.text == "Plain text content"
    with pytest.raises(ToolCallError) as excinfo:
        await tooling.extract(
            "https://example.com/a", "<script>only()</script>", "text/html"
        )
    assert excinfo.value.code == "source_blocked"
    with pytest.raises(ToolCallError):
        await tooling.extract("file:///etc/passwd", "text", "text/plain")
    with pytest.raises(ToolCallError):
        await tooling.extract("https://example.com/a", "", "text/html")


async def test_invalid_retry_params_and_query_are_rejected_before_transport_calls() -> (
    None
):
    """NFR3.2: timeout/attempt caps and query validation reject before any outbound call."""
    transport = FakeWebTransport()
    tooling = _tooling(transport, jitter_fn=lambda base: 0.0)
    for timeout_ms, max_attempts in [
        (0, 3),
        (-1, 3),
        (15_001, 3),
        (15_000, 0),
        (15_000, 4),
        (True, 3),
        (15_000, True),
    ]:
        for call in (
            tooling.search("q", timeout_ms=timeout_ms, max_attempts=max_attempts),
            tooling.fetch(
                "https://example.com/a",
                timeout_ms=timeout_ms,
                max_attempts=max_attempts,
            ),
        ):
            with pytest.raises(AppError) as excinfo:
                await call
            assert excinfo.value.code == "validation_error"
    for query in ("", "   ", "q" * 501, None):
        with pytest.raises(AppError) as excinfo:
            await tooling.search(query)  # type: ignore[arg-type]
        assert excinfo.value.code == "validation_error"
    assert transport.search_calls == [] and transport.fetch_calls == []


def test_canonical_url_dedup_and_independence_helpers_normalize_source_identity() -> (
    None
):
    """BR4.2: dedup key derives from canonical source URL; independence groups publisher domain."""
    canonical = canonical_source_url(
        "HTTPS://Example.COM:443/a/b/?utm_source=x&b=2&a=1#frag"
    )
    assert canonical == "https://example.com/a/b?a=1&b=2"
    assert canonical_source_url("https://example.com/") == "https://example.com/"
    assert dedup_key_for_url(
        "https://example.com/a/b?utm_source=x"
    ) == dedup_key_for_url("https://example.com/a/b/")
    assert dedup_key_for_url("https://example.com/a") != dedup_key_for_url(
        "https://example.com/b"
    )
    assert independence_key_for_url("https://www.example.com/a") == "example.com"
    assert independence_key_for_url("https://news.other.org/x") == "news.other.org"
    assert len(dedup_key_for_url("https://example.com/a")) == 32
