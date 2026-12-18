"""Safe read-only public-web tooling boundary (C-12, BR4.3, NFR3.2).

Rationale: only http/https public targets are allowed; unsafe schemes,
private/loopback/link-local/metadata/CGNAT targets, non-public resolved
addresses, userinfo, fragments, non-80/443 ports, and every redirect hop are
rejected before a request. Fetched content is treated as untrusted data and
never executed. Transient failures retry with 250 ms then 500 ms base backoff
plus jitter; blocked URLs and 4xx (except 429) never retry.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import ipaddress
import random
import re
import socket
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from html.parser import HTMLParser
from typing import Protocol
from urllib.parse import urljoin, urlsplit, urlunsplit

from app.domain.clock import Clock, SystemClock
from app.observability.errors import validation_error

DEFAULT_TIMEOUT_MS = 15_000
CAP_TIMEOUT_MS = 15_000
DEFAULT_MAX_ATTEMPTS = 3
CAP_MAX_ATTEMPTS = 3
MAX_REDIRECTS = 5
BACKOFF_BASE_MS: tuple[int, ...] = (250, 500)
JITTER_RATIO = 0.2
MAX_URL_LENGTH = 2048
MAX_QUERY_LENGTH = 500
MAX_EXTRACTED_TEXT = 20_000

ALLOWED_SCHEMES = frozenset({"http", "https"})
BLOCKED_HOST_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".lan",
    ".home",
    ".corp",
    ".home.arpa",
)
BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "metadata",
        "metadata.google.internal",
        "metadata.azure.internal",
        "instance-data",
    }
)
ALLOWED_PORTS = frozenset({80, 443})
BLOCKED_NETWORKS_V4 = tuple(
    ipaddress.ip_network(cidr)
    for cidr in (
        "0.0.0.0/8",
        "10.0.0.0/8",
        "100.64.0.0/10",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
        "192.0.0.0/24",
        "192.168.0.0/16",
        "198.18.0.0/15",
        "224.0.0.0/4",
        "240.0.0.0/4",
    )
)
BLOCKED_NETWORKS_V6 = tuple(
    ipaddress.ip_network(cidr)
    for cidr in (
        "::/128",
        "::1/128",
        "fc00::/7",
        "fe80::/10",
        "ff00::/8",
    )
)

SAFE_TOOL_MESSAGES: dict[str, str] = {
    "source_blocked": "A source could not be accessed safely.",
    "source_timeout": "A source did not respond in time.",
    "provider_unavailable": "The source is temporarily unavailable.",
    "validation_error": "The request is invalid.",
}


@dataclass
class SearchResultItem:
    url: str
    title: str


@dataclass
class RawFetchResponse:
    status_code: int
    content: str = ""
    content_type: str = "text/html"
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class FetchResult:
    final_url: str
    status_code: int
    content_type: str
    content: str
    retrieved_at: datetime
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class ExtractResult:
    title: str | None
    text: str
    canonical_url: str | None = None


class WebTransportError(Exception):
    """Transport exception with a kind and transient classification."""

    TRANSIENT_KINDS = frozenset(
        {"timeout", "connection_reset", "rate_limited", "server_error"}
    )

    def __init__(self, kind: str, message: str = "") -> None:
        self.kind = kind
        self.transient = kind in self.TRANSIENT_KINDS
        self.safe_message = message or "The source request failed."
        super().__init__(self.safe_message)


class ToolCallError(Exception):
    """Safe tooling boundary failure mapped to limitation/error reasons."""

    def __init__(
        self,
        code: str,
        *,
        retryable: bool = False,
        attempts: int = 0,
        recovery_action: str | None = None,
    ) -> None:
        self.code = code if code in SAFE_TOOL_MESSAGES else "source_blocked"
        self.retryable = retryable
        self.attempts = attempts
        self.recovery_action = recovery_action
        self.safe_message = SAFE_TOOL_MESSAGES[self.code]
        super().__init__(self.safe_message)


class WebTransport(Protocol):
    async def search(
        self, query: str, *, timeout_ms: int
    ) -> list[SearchResultItem]: ...

    async def fetch(
        self,
        url: str,
        *,
        timeout_ms: int,
        resolved_addresses: list[str] | None = None,
    ) -> RawFetchResponse: ...


class UnavailableWebTransport:
    """Explicit web boundary placeholder when no approved transport is configured."""

    async def search(self, query: str, *, timeout_ms: int) -> list[SearchResultItem]:
        raise WebTransportError(
            "unavailable", "No approved web data source is configured."
        )

    async def fetch(
        self,
        url: str,
        *,
        timeout_ms: int,
        resolved_addresses: list[str] | None = None,
    ) -> RawFetchResponse:
        raise WebTransportError(
            "unavailable", "No approved web data source is configured."
        )


Resolver = Callable[[str], list[str]]
SleepFn = Callable[[float], Awaitable[None]]
JitterFn = Callable[[int], float]


def _default_resolver(hostname: str) -> list[str]:
    infos = socket.getaddrinfo(hostname, None)
    addresses: list[str] = []
    for info in infos:
        sockaddr = info[4]
        addr = sockaddr[0]
        if isinstance(addr, str) and addr not in addresses:
            addresses.append(addr)
    return addresses


def is_public_ip(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    ):
        return False
    networks = (
        BLOCKED_NETWORKS_V4
        if isinstance(ip, ipaddress.IPv4Address)
        else BLOCKED_NETWORKS_V6
    )
    return not any(ip in network for network in networks)


def basic_url_policy(url: str) -> str:
    """Validate URL syntax/scheme/host/port/userinfo/fragment without DNS."""

    if not isinstance(url, str):
        raise ToolCallError("source_blocked")
    candidate = url.strip()
    if not candidate or len(candidate) > MAX_URL_LENGTH:
        raise ToolCallError("source_blocked")
    if any(ord(ch) < 32 for ch in candidate) or " " in candidate or "#" in candidate:
        raise ToolCallError("source_blocked")
    parsed = urlsplit(candidate)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise ToolCallError("source_blocked")
    if parsed.username is not None or parsed.password is not None:
        raise ToolCallError("source_blocked")
    if parsed.fragment:
        raise ToolCallError("source_blocked")
    hostname = parsed.hostname
    if not hostname:
        raise ToolCallError("source_blocked")
    try:
        port = parsed.port
    except ValueError:
        raise ToolCallError("source_blocked") from None
    if port is not None and port not in ALLOWED_PORTS:
        raise ToolCallError("source_blocked")
    host = hostname.lower().rstrip(".")
    if (
        host in BLOCKED_HOSTNAMES
        or any(host.endswith(suffix) for suffix in BLOCKED_HOST_SUFFIXES)
        or host.endswith(".localhost")
    ):
        raise ToolCallError("source_blocked")
    return candidate


def validate_public_url(url: str, resolver: Resolver) -> str:
    """Validate syntax plus every resolved address is public (SSRF guard)."""

    candidate = basic_url_policy(url)
    parsed = urlsplit(candidate)
    hostname = (parsed.hostname or "").lower().rstrip(".")
    try:
        literal_ip = ipaddress.ip_address(hostname)
    except ValueError:
        literal_ip = None
    if literal_ip is not None:
        if not is_public_ip(str(literal_ip)):
            raise ToolCallError("source_blocked")
        return candidate
    try:
        addresses = resolver(hostname)
    except Exception:
        raise ToolCallError("source_blocked") from None
    if not addresses:
        raise ToolCallError("source_blocked")
    for address in addresses:
        if not is_public_ip(address):
            raise ToolCallError("source_blocked")
    return candidate


def resolve_vetted_addresses(url: str, resolver: Resolver) -> list[str]:
    """Return the vetted public IP addresses for a validated URL host.

    Raises ToolCallError source_blocked when any resolved address is non-public,
    empty, or resolution fails, preventing DNS-rebinding before transport.
    """

    candidate = validate_public_url(url, resolver)
    parsed = urlsplit(candidate)
    hostname = (parsed.hostname or "").lower().rstrip(".")
    try:
        literal_ip = ipaddress.ip_address(hostname)
    except ValueError:
        literal_ip = None
    if literal_ip is not None:
        if not is_public_ip(str(literal_ip)):
            raise ToolCallError("source_blocked")
        return [str(literal_ip)]
    try:
        addresses = resolver(hostname)
    except Exception:
        raise ToolCallError("source_blocked") from None
    if not addresses or any(not is_public_ip(str(address)) for address in addresses):
        raise ToolCallError("source_blocked")
    return [str(address) for address in addresses]


def canonical_source_url(url: str) -> str:
    parsed = urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    port = parsed.port
    if port is not None and not (
        (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    ):
        netloc = f"{host}:{port}"
    else:
        netloc = host
    path = parsed.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    query_pairs = []
    if parsed.query:
        for pair in parsed.query.split("&"):
            key = pair.split("=", 1)[0].lower()
            if key.startswith("utm_") or key in ("fbclid", "gclid"):
                continue
            query_pairs.append(pair)
    query = "&".join(sorted(query_pairs))
    return urlunsplit((scheme, netloc, path, query, ""))


def dedup_key_for_url(url: str) -> str:
    canonical = canonical_source_url(url)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def independence_key_for_url(url: str) -> str:
    parsed = urlsplit(url.strip())
    host = (parsed.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host or "unknown"


def _validate_retry_params(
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


def _header_value(headers: dict[str, str], name: str) -> str | None:
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self._title_parts: list[str] = []
        self._text_parts: list[str] = []
        self._canonical_url: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.lower()
        if lowered == "link" and self._canonical_url is None:
            attr_map = {key.lower(): (value or "") for key, value in attrs}
            rel = attr_map.get("rel", "").lower().split()
            href = attr_map.get("href", "").strip()
            if "canonical" in rel and href:
                self._canonical_url = href
        if lowered in ("script", "style", "noscript", "head", "svg"):
            self._skip_depth += 1
        elif lowered == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if (
            lowered in ("script", "style", "noscript", "head", "svg")
            and self._skip_depth > 0
        ):
            self._skip_depth -= 1
        elif lowered == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        elif self._skip_depth == 0:
            self._text_parts.append(data)

    @property
    def title(self) -> str | None:
        title = " ".join("".join(self._title_parts).split()).strip()
        return title or None

    @property
    def text(self) -> str:
        return " ".join("".join(self._text_parts).split()).strip()

    @property
    def canonical_url(self) -> str | None:
        if self._canonical_url is None:
            return None
        return html.unescape(self._canonical_url).strip() or None


_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(value: str) -> str:
    cleaned = _CONTROL_RE.sub(" ", value)
    return " ".join(cleaned.split())[:MAX_EXTRACTED_TEXT]


class ResearchTooling:
    """Read-only public-web search/fetch/extract with bounded retries and URL policy."""

    def __init__(
        self,
        *,
        transport: WebTransport | None = None,
        resolver: Resolver | None = None,
        clock: Clock | None = None,
        sleep_fn: SleepFn | None = None,
        jitter_fn: JitterFn | None = None,
    ) -> None:
        self._transport: WebTransport = transport or UnavailableWebTransport()
        self._resolver: Resolver = resolver or _default_resolver
        self._clock: Clock = clock or SystemClock()
        self._sleep: SleepFn = sleep_fn or asyncio.sleep
        self._jitter: JitterFn = jitter_fn or (
            lambda base: random.uniform(0, JITTER_RATIO * base)
        )
        self._sleeps_ms: list[float] = []
        self._transport_calls = 0

    @property
    def recorded_sleeps_ms(self) -> list[float]:
        return list(self._sleeps_ms)

    @property
    def transport_calls(self) -> int:
        return self._transport_calls

    def _wait_ms(self, attempt_index: int) -> float:
        base = BACKOFF_BASE_MS[min(attempt_index, len(BACKOFF_BASE_MS) - 1)]
        raw_jitter = float(self._jitter(base))
        jitter = max(0.0, min(raw_jitter, JITTER_RATIO * base))
        return base + jitter

    async def _sleep_before_retry(self, attempt_index: int) -> None:
        wait_ms = self._wait_ms(attempt_index)
        self._sleeps_ms.append(wait_ms)
        await self._sleep(wait_ms / 1000.0)

    async def search(
        self,
        query: str,
        *,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> list[SearchResultItem]:
        if (
            not isinstance(query, str)
            or not query.strip()
            or len(query.strip()) > MAX_QUERY_LENGTH
        ):
            raise validation_error("The request is invalid.", status_code=422)
        timeout, attempts = _validate_retry_params(timeout_ms, max_attempts)
        last_kind = "unavailable"
        for attempt in range(1, attempts + 1):
            self._transport_calls += 1
            try:
                results = await self._transport.search(
                    query.strip(), timeout_ms=timeout
                )
                return [
                    SearchResultItem(url=item.url, title=item.title) for item in results
                ]
            except WebTransportError as exc:
                last_kind = exc.kind
                if not exc.transient or attempt == attempts:
                    break
                await self._sleep_before_retry(attempt - 1)
            except Exception:
                last_kind = "unavailable"
                break
        raise self._map_search_error(last_kind, attempts)

    def _map_search_error(self, kind: str, attempts: int) -> ToolCallError:
        if kind == "timeout":
            return ToolCallError(
                "source_timeout",
                retryable=True,
                attempts=attempts,
                recovery_action="retry",
            )
        if kind in ("rate_limited", "server_error", "connection_reset"):
            return ToolCallError(
                "provider_unavailable",
                retryable=True,
                attempts=attempts,
                recovery_action="retry",
            )
        return ToolCallError("source_blocked", retryable=False, attempts=attempts)

    async def _transport_fetch(
        self, url: str, *, timeout_ms: int, resolved_addresses: list[str]
    ) -> RawFetchResponse:
        import inspect

        try:
            accepts_addresses = (
                "resolved_addresses"
                in inspect.signature(self._transport.fetch).parameters
            )
        except (TypeError, ValueError):  # pragma: no cover - defensive
            accepts_addresses = False
        if accepts_addresses:
            return await self._transport.fetch(
                url, timeout_ms=timeout_ms, resolved_addresses=resolved_addresses
            )
        return await self._transport.fetch(url, timeout_ms=timeout_ms)

    async def fetch(
        self,
        url: str,
        *,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> FetchResult:
        timeout, attempts = _validate_retry_params(timeout_ms, max_attempts)
        current = validate_public_url(url, self._resolver)
        vetted_addresses = resolve_vetted_addresses(current, self._resolver)
        redirects = 0
        last_kind = "unavailable"
        for attempt in range(1, attempts + 1):
            transient_kind: str | None = None
            while True:
                self._transport_calls += 1
                try:
                    raw = await self._transport_fetch(
                        current,
                        timeout_ms=timeout,
                        resolved_addresses=vetted_addresses,
                    )
                except WebTransportError as exc:
                    if exc.transient:
                        transient_kind = exc.kind
                        break
                    raise ToolCallError(
                        "source_blocked", retryable=False, attempts=attempt
                    ) from None
                except Exception:
                    raise ToolCallError(
                        "source_blocked", retryable=False, attempts=attempt
                    ) from None
                status = raw.status_code
                if 300 <= status < 400:
                    location = _header_value(raw.headers, "location")
                    if not location:
                        raise ToolCallError(
                            "source_blocked", retryable=False, attempts=attempt
                        )
                    redirects += 1
                    if redirects > MAX_REDIRECTS:
                        raise ToolCallError(
                            "source_blocked", retryable=False, attempts=attempt
                        )
                    next_url = urljoin(current, location)
                    current = validate_public_url(next_url, self._resolver)
                    vetted_addresses = resolve_vetted_addresses(current, self._resolver)
                    continue
                if status == 429:
                    transient_kind = "rate_limited"
                    break
                if 500 <= status < 600:
                    transient_kind = "server_error"
                    break
                if 400 <= status < 500:
                    raise ToolCallError(
                        "source_blocked", retryable=False, attempts=attempt
                    )
                if 200 <= status < 300:
                    content_type = raw.content_type or "application/octet-stream"
                    return FetchResult(
                        final_url=current,
                        status_code=status,
                        content_type=content_type,
                        content=raw.content,
                        retrieved_at=self._clock.now_utc(),
                        headers=dict(raw.headers),
                    )
                raise ToolCallError("source_blocked", retryable=False, attempts=attempt)
            if transient_kind is not None:
                last_kind = transient_kind
                if attempt == attempts:
                    break
                await self._sleep_before_retry(attempt - 1)
                continue
        raise self._map_search_error(last_kind, attempts)

    async def extract(
        self,
        url: str,
        raw_content: str,
        content_type: str,
        *,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> ExtractResult:
        _validate_retry_params(timeout_ms, max_attempts)
        basic_url_policy(url)
        if not isinstance(raw_content, str):
            raise ToolCallError("source_blocked", retryable=False)
        lowered_type = (content_type or "").lower()
        if (
            "html" in lowered_type
            or "<html" in raw_content[:2000].lower()
            or "<body" in raw_content[:2000].lower()
        ):
            parser = _TextExtractor()
            try:
                parser.feed(raw_content)
                parser.close()
            except Exception:
                raise ToolCallError("source_blocked", retryable=False) from None
            title = html.unescape(parser.title) if parser.title else None
            text = _sanitize_text(html.unescape(parser.text))
            if not text:
                raise ToolCallError("source_blocked", retryable=False)
            return ExtractResult(
                title=title, text=text, canonical_url=parser.canonical_url
            )
        text = _sanitize_text(html.unescape(raw_content))
        if not text:
            raise ToolCallError("source_blocked", retryable=False)
        return ExtractResult(title=None, text=text)
