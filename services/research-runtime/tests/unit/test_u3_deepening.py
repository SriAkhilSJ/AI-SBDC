"""Unit tests for U3 deepening: source quality, independence, conflicts, tooling, deletion, rework, local p95 benchmarks."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from app.adapters.research_tooling import (
    ExtractResult,
    RawFetchResponse,
    ResearchTooling,
    SearchResultItem,
    ToolCallError,
    WebTransportError,
    dedup_key_for_url,
)
from app.adapters.u3_skeleton import (
    WorkerAborted,
    _deferred_transaction,
    classify_source_type,
    evidence_quality_rank,
    ordered_evidence_records,
    resolve_conflict_status,
    resolve_independence_key,
    stable_id,
)
from app.adapters.research_tooling import resolve_vetted_addresses
from app.domain.entities import (
    AuditFinding,
    EvidenceRecord,
    ToolInvocation,
    WorkerExecution,
)
from app.observability.errors import AppError
from tests.support.doubles import FakeClock
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    drive_until_awaiting_approval,
    json_headers,
    new_idempotency_key,
)


async def _no_sleep(_seconds: float) -> None:
    return None


def _tooling(transport: Any, resolver: Any, **kwargs: Any) -> ResearchTooling:
    return ResearchTooling(
        transport=transport,
        resolver=resolver,
        sleep_fn=kwargs.pop("sleep_fn", _no_sleep),
        jitter_fn=kwargs.pop("jitter_fn", lambda base: 0.0),
        **kwargs,
    )


class _AddressAwareTransport:
    def __init__(self) -> None:
        self.fetch_calls: list[tuple[str, list[str] | None]] = []

    async def search(self, query: str, *, timeout_ms: int) -> list[SearchResultItem]:
        return [SearchResultItem("https://example.org/a", "A")]

    async def fetch(
        self,
        url: str,
        *,
        timeout_ms: int,
        resolved_addresses: list[str] | None = None,
    ) -> RawFetchResponse:
        self.fetch_calls.append((url, resolved_addresses))
        return RawFetchResponse(200, "plain text", "text/plain")


def test_classify_source_type_matrix_ranking_and_conflict_resolution() -> None:
    """BR2.1/BR2.2: source_type classification, quality rank ordering, conflict status coercion."""

    assert classify_source_type("https://agency.gov/report") == "authoritative"
    assert classify_source_type("https://lab.edu/data") == "authoritative"
    assert classify_source_type("https://vendor.example.org/pricing") == "primary"
    assert classify_source_type("https://vendor.example.org/about") == "primary"
    assert (
        classify_source_type(
            "https://vendor.example.org/file", content_type="application/pdf"
        )
        == "primary"
    )
    assert classify_source_type("https://news.example.org/story") == "web"
    assert (
        classify_source_type("https://x.org/a", source_type="secondary") == "secondary"
    )
    assert classify_source_type("https://x.org/a", source_type="bogus") == "web"
    assert evidence_quality_rank("primary") == 0
    assert evidence_quality_rank("authoritative") == 1
    assert evidence_quality_rank("reference") == 2
    assert evidence_quality_rank(None) == 3
    assert resolve_conflict_status("outdated") == "outdated"
    assert resolve_conflict_status("none", {"inaccessible": True}) == "inaccessible"
    assert resolve_conflict_status("unknown-value") == "none"
    assert resolve_conflict_status("none", {"incomplete": True}) == "incomplete"
    assert resolve_conflict_status("conflicting") == "none"
    assert resolve_conflict_status("none", {"conflicting": True}) == "none"

    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    web = EvidenceRecord(
        evidence_id="ev_web",
        run_id="run",
        source_url="https://a.example.org/x",
        source_title="Web",
        retrieved_at=now,
        excerpt="Web",
        dedup_key="d1",
        independence_key="a.example.org",
        source_type="web",
    )
    primary = EvidenceRecord(
        evidence_id="ev_primary",
        run_id="run",
        source_url="https://b.example.org/pricing",
        source_title="Primary",
        retrieved_at=now,
        excerpt="Primary",
        dedup_key="d2",
        independence_key="b.example.org",
        source_type="primary",
    )
    ordered = ordered_evidence_records([web, primary])
    assert [record.evidence_id for record in ordered] == ["ev_primary", "ev_web"]


def test_classify_source_type_metadata_content_type_and_academic_hosts() -> None:
    """BR2.1/BR2.2: metadata content_type/pdf and academic/ac hosts classify deterministically."""

    assert (
        classify_source_type(
            "https://docs.example.org/download",
            metadata={"content_type": "application/pdf; charset=binary"},
        )
        == "primary"
    )
    assert classify_source_type("https://www.ox.ac.uk/research") == "authoritative"
    assert classify_source_type("https://data.gov.uk/dataset") == "authoritative"
    assert classify_source_type("file:///local/path") == "web"
    assert classify_source_type("https://gov.attacker.com/report") == "web"
    assert classify_source_type("https://evil.gov.attacker.com/report") == "web"
    assert classify_source_type("https://evil.ac.attacker.com/report") == "web"
    assert (
        classify_source_type("https://x.org/report", source_type="REFERENCE")
        == "reference"
    )
    assert evidence_quality_rank("authoritative") < evidence_quality_rank("reference")


def test_resolve_independence_key_precedence() -> None:
    """BR2.2: explicit/group/original/canonical metadata then normalized publisher host."""

    url = "https://www.publisher.example.org/report"
    assert resolve_independence_key(url) == "publisher.example.org"
    assert resolve_independence_key(url, "explicit-group") == "explicit-group"
    assert (
        resolve_independence_key(url, None, {"independence_group": "group-x"})
        == "group-x"
    )
    assert (
        resolve_independence_key(
            url, None, {"original_source_url": "https://www.origin.example.com/r"}
        )
        == "origin.example.com"
    )
    assert (
        resolve_independence_key(
            url, None, {"canonical_source_url": "https://canonical.example.net/r"}
        )
        == "canonical.example.net"
    )


async def test_extract_captures_canonical_url_and_validates_bounds_before_parsing() -> (
    None
):
    """C-12/NFR1.13: canonical_url parsed from HTML; invalid timeout/attempt rejected 422 before parsing."""

    tooling = _tooling(_AddressAwareTransport(), lambda host: ["93.184.216.34"])
    html = (
        "<html><head><title>Copy</title>"
        '<link rel="canonical" href="https://origin.example.org/report">'
        "</head><body><p>Body text.</p></body></html>"
    )
    result = await tooling.extract("https://copy.example.org/report", html, "text/html")
    assert isinstance(result, ExtractResult)
    assert result.canonical_url == "https://origin.example.org/report"
    assert result.title == "Copy"
    assert "Body text." in result.text
    for timeout_ms, max_attempts in [(0, 3), (15_001, 3), (15_000, 0), (15_000, 4)]:
        with pytest.raises(AppError) as excinfo:
            await tooling.extract(
                "https://copy.example.org/report",
                html,
                "text/html",
                timeout_ms=timeout_ms,
                max_attempts=max_attempts,
            )
        assert excinfo.value.code == "validation_error"
        assert excinfo.value.status_code == 422


async def test_fetch_pins_vetted_addresses_and_blocks_dns_rebinding_before_transport() -> (
    None
):
    """NFR1.13: resolved public addresses passed to transport; changed/private DNS blocks before request."""

    transport = _AddressAwareTransport()
    tooling = _tooling(transport, lambda host: ["93.184.216.34"])
    result = await tooling.fetch("https://example.org/a")
    assert result.status_code == 200
    assert transport.fetch_calls == [("https://example.org/a", ["93.184.216.34"])]
    assert resolve_vetted_addresses(
        "https://example.org/a", lambda host: ["93.184.216.34"]
    ) == ["93.184.216.34"]

    answers = iter([["93.184.216.34"], ["127.0.0.1"]])
    rebinding_transport = _AddressAwareTransport()

    def rebinding_resolver(host: str) -> list[str]:
        return next(answers)

    rebinding_tooling = _tooling(rebinding_transport, rebinding_resolver)
    with pytest.raises(ToolCallError) as excinfo:
        await rebinding_tooling.fetch("https://rebind.example.org/a")
    assert excinfo.value.code == "source_blocked"
    assert rebinding_transport.fetch_calls == []


async def test_registry_quality_ranking_conflict_flags_and_rework_aliases(
    harness: Harness,
) -> None:
    """BR2.1-BR2.4: ordered reads, conflict flags/summary, camelCase rework aliases idempotent same claim."""

    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    web_row = await registry.register_evidence(
        run_id=token,
        source_url="https://vendor.example.org/article",
        source_title="Web article",
        excerpt="Web article excerpt.",
    )
    primary = await registry.register_evidence(
        run_id=token,
        source_url="https://vendor.example.org/pricing",
        source_title="Vendor pricing",
        excerpt="Pricing excerpt.",
    )
    gov = await registry.register_evidence(
        run_id=token,
        source_url="https://agency.gov/report",
        source_title="Agency report",
        excerpt="Agency excerpt.",
        conflict_status="outdated",
    )
    inaccessible = await registry.register_evidence(
        run_id=token,
        source_url="https://blocked.example.org/report",
        source_title="Blocked",
        excerpt="Blocked excerpt.",
        metadata={"inaccessible": True},
    )
    assert primary.source_type == "primary"
    assert gov.source_type == "authoritative"
    assert web_row.source_type == "web"
    assert inaccessible.conflict_status == "inaccessible"
    items = await harness.runtime.u3.get_evidence_items(token)
    ids = [item["evidence_id"] for item in items]
    assert (
        ids.index(primary.evidence_id)
        < ids.index(gov.evidence_id)
        < ids.index(web_row.evidence_id)
    )
    summary = await harness.runtime.u3.get_evidence_summary(token)
    assert any("Inaccessible evidence" in item for item in summary["limitations"])

    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_alias",
        text="Claim needing support.",
        classification="verified",
        supporting_evidence_ids=[
            web_row.evidence_id,
            primary.evidence_id,
            gov.evidence_id,
        ],
    )
    links = await harness.runtime.repos.evidence.get_links_for_claim("cl_alias")
    assessments = {link.evidence_id: link.independence_assessment for link in links}
    assert assessments[primary.evidence_id] == "independent"
    assert assessments[web_row.evidence_id] == "corroborating_copy"
    assert assessments[gov.evidence_id] == "independent"
    assert claim.verification_status == "verified"

    updated = await registry.applyReworkDecision(
        run_id=token,
        claim_id="cl_alias",
        action="classify",
        classification="estimate",
        basis="Single-source estimate.",
    )
    assert updated is not None and updated.classification == "estimate"
    assert updated.claim_id == "cl_alias"
    again = await registry.applyReworkDecision(
        run_id=token,
        claim_id="cl_alias",
        action="classify",
        classification="estimate",
        basis="Single-source estimate.",
    )
    assert again is not None and again.claim_id == "cl_alias"
    unchanged_links = await harness.runtime.repos.evidence.get_links_for_claim(
        "cl_alias"
    )
    assert len(unchanged_links) == 3
    linked = await registry.applyLinksExisting(
        run_id=token,
        claim_id="cl_alias",
        supporting_evidence_ids=[primary.evidence_id],
        contradicting_evidence_ids=[],
    )
    assert linked is not None and linked.claim_id == "cl_alias"
    assert (
        await registry.applyReworkDecision(
            run_id="other-run", claim_id="cl_alias", action="keep"
        )
        is None
    )
    assert (
        harness.metrics.counter_value(
            "u3_evidence_registered", stage="evidence_registry"
        )
        >= 4
    )
    assert (
        harness.metrics.counter_value("u3_claims_proposed", stage="claim_rework") >= 1
    )
    assert (
        harness.metrics.counter_value("u3_claims_verified", stage="claim_rework") >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_rework_decisions_applied",
            stage="claim_rework",
            status="partially_supported",
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_claims_partially_supported", stage="claim_rework"
        )
        >= 1
    )
    assert (
        len(
            harness.metrics.histogram_samples(
                "u3_evidence_register_ms", stage="evidence_registry"
            )
        )
        >= 4
    )
    assert (
        len(harness.metrics.histogram_samples("u3_claim_link_ms", stage="claim_rework"))
        >= 2
    )
    assert (
        len(
            harness.metrics.histogram_samples(
                "u3_rework_update_ms", stage="claim_rework"
            )
        )
        >= 1
    )


async def test_delete_by_run_explicit_conn_partial_failure_retry_and_empty_idempotence(
    harness: Harness, monkeypatch
) -> None:
    """BR3.1/NFR2.13: explicit conn savepoints, honest remaining categories/retry convergence, empty idempotent success."""

    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    await registry.register_evidence(
        run_id=token,
        source_url="https://delete.example.org/a",
        source_title="Delete me",
        excerpt="Delete me.",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_delete",
        text="Delete claim.",
        classification="unknown",
    )
    real_delete = harness.runtime.u3._tools.delete_by_run
    calls = {"count": 0}

    async def failing_once(run_id: str, conn: Any = None) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("injected failure")
        await real_delete(run_id, conn=conn)

    monkeypatch.setattr(harness.runtime.u3._tools, "delete_by_run", failing_once)
    async with harness.runtime.db.transaction() as conn:
        first = await harness.runtime.u3.delete_by_run(token, conn=conn)
    assert first.complete is False
    assert first.remaining_categories == ["tool_invocations"]
    assert first.unit == "U3-Workers/Tooling/Evidence"
    assert first.error and "traceback" not in first.error.lower()
    second = await harness.runtime.u3.delete_by_run(token)
    assert second.complete is True
    assert second.remaining_categories == []
    assert set(second.deleted_categories) == {
        "worker_executions",
        "tool_invocations",
        "claims",
        "evidence",
    }
    empty = await harness.runtime.u3.delete_by_run(token)
    assert empty.complete is True
    assert set(empty.deleted_categories) == {
        "worker_executions",
        "tool_invocations",
        "claims",
        "evidence",
    }
    assert (
        harness.metrics.counter_value("u3_deletion_partial_failed", stage="u3_deletion")
        >= 1
    )
    assert (
        harness.metrics.counter_value("u3_deletion_completed", stage="u3_deletion") >= 2
    )
    assert (
        harness.metrics.counter_value(
            "u3_error", stage="u3_deletion", error_code="deletion_incomplete"
        )
        >= 1
    )
    deletion_samples = sum(
        len(
            harness.metrics.histogram_samples(
                "u3_deletion_category_ms",
                stage="u3_deletion",
                operation=operation,
            )
        )
        for operation in (
            "worker_executions",
            "tool_invocations",
            "claims",
            "evidence",
        )
    )
    assert deletion_samples >= 4


def _p95_ms(samples_ms: list[float]) -> float:
    ordered = sorted(samples_ms)
    index = max(0, int((0.95 * len(ordered) + 0.999999)) - 1)
    return ordered[min(index, len(ordered) - 1)]


async def test_local_demo_p95_targets_for_mixed_persistence_and_claim_link_workload(
    harness: Harness,
) -> None:
    """NFR4.15/NFR4.16: mixed local ops incl. updates/reads p95 <=500ms; end-to-end 12 evidence/60 claim rounds incl. commit/read-back p95 <=200ms."""

    token = await create_run_token(harness.client)
    await drive_until_awaiting_approval(harness, token)
    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None
    plan_task_id = plan_data[1][0].plan_task_id
    registry = harness.runtime.u3.registry
    mixed_samples: list[float] = []
    for iteration in range(20):
        started = time.monotonic()
        valid = await registry.register_evidence(
            run_id=token,
            source_url=f"https://valid-{iteration}.example.org/report",
            source_title="Valid",
            excerpt="Valid excerpt.",
        )
        duplicate = await registry.register_evidence(
            run_id=token,
            source_url=f"https://valid-{iteration}.example.org/report?utm_source=copy",
            source_title="Duplicate",
            excerpt="Duplicate excerpt.",
        )
        assert duplicate.evidence_id == valid.evidence_id
        with pytest.raises(AppError):
            await registry.register_evidence(
                run_id=token,
                source_url="file:///tmp/not-allowed",
                source_title="Invalid",
                excerpt="Invalid.",
            )
        other = await registry.register_evidence(
            run_id=token,
            source_url=f"https://conflict-{iteration}.example.org/report",
            source_title="Conflict",
            excerpt="Conflict excerpt.",
        )
        await registry.propose_claim(
            run_id=token,
            claim_id=f"cl_mixed_{iteration}",
            text="Mixed conflict claim.",
            classification="verified",
            supporting_evidence_ids=[valid.evidence_id],
            contradicting_evidence_ids=[other.evidence_id],
        )
        execution = WorkerExecution(
            execution_id=f"exec_mixed_{iteration}",
            run_id=token,
            plan_task_id=plan_task_id,
            status="running",
            attempt=1,
            error=None,
            evidence_record_ids=[],
            retry_state="none",
            started_at=harness.runtime.clock.now_utc(),
            finished_at=None,
        )
        await harness.runtime.repos.market_executions.save_execution(execution)
        await harness.runtime.repos.market_executions.update_execution(
            execution.execution_id,
            "completed",
            1,
            None,
            [valid.evidence_id],
            "none",
            harness.runtime.clock.now_utc(),
        )
        invocation = ToolInvocation(
            invocation_id=f"ti_mixed_{iteration}",
            run_id=token,
            tool_name="web_search",
            status="queued",
        )
        await harness.runtime.repos.tools.record_invocation(invocation)
        await harness.runtime.repos.tools.update_invocation(
            invocation.invocation_id,
            "completed",
            "results=[]",
            None,
            harness.runtime.clock.now_utc(),
        )
        await harness.runtime.u3.get_evidence_summary(token)
        await harness.runtime.u3.get_claims_with_evidence(token)
        await harness.runtime.u3.get_report_evidence(token)
        await harness.runtime.u3.get_evidence_items(token)
        mixed_samples.append((time.monotonic() - started) * 1000.0)
    assert _p95_ms(mixed_samples) <= 500.0
    await harness.runtime.u3.delete_by_run(token)

    # NFR4.16 end-to-end workload: per round register 12 evidence records
    # (with a canonical duplicate check), propose/link 60 claims in the
    # worker's durable transaction, commit, and assert durable read-back.
    round_samples: list[float] = []
    for round_index in range(20):
        urls = [
            f"https://bench-{round_index}-{index}.example.org/report"
            for index in range(12)
        ]
        expected_ids = [stable_id("ev", token, dedup_key_for_url(url)) for url in urls]
        last_claim_id = f"cl_bench_{round_index}_59"
        payloads = [
            {
                "run_id": token,
                "claim_id": f"cl_bench_{round_index}_{claim_index}",
                "text": f"Benchmark claim {round_index}-{claim_index}.",
                "classification": "verified",
                "supporting_evidence_ids": [
                    expected_ids[(claim_index + offset) % 12] for offset in range(2)
                ],
                "contradicting_evidence_ids": [expected_ids[(claim_index + 3) % 12]],
                "basis": None,
            }
            for claim_index in range(60)
        ]
        started = time.monotonic()
        evidence_ids: list[str] = []
        async with _deferred_transaction(harness.runtime.db):
            await registry._guard(token)
            for index, url in enumerate(urls):
                record = await registry.register_evidence(
                    run_id=token,
                    source_url=url,
                    source_title=f"Bench {round_index}-{index}",
                    excerpt=f"Bench excerpt {round_index}-{index}.",
                )
                evidence_ids.append(record.evidence_id)
            duplicate = await registry.register_evidence(
                run_id=token,
                source_url=(
                    f"https://bench-{round_index}-0.example.org/report"
                    "?utm_source=duplicate"
                ),
                source_title="Duplicate round source",
                excerpt="Duplicate round source.",
            )
            assert duplicate.evidence_id == evidence_ids[0]
            await registry._guard(token)
        assert evidence_ids == expected_ids
        async with _deferred_transaction(harness.runtime.db):
            await registry._guard(token)
            saved_claims = await registry.propose_claims(payloads)
            assert len(saved_claims) == 60
            assert saved_claims[-1].claim_id == last_claim_id
            await registry._guard(token)
        assert await harness.runtime.repos.evidence.verify_claim_evidence_readback(
            token, last_claim_id, evidence_ids[-1]
        )
        round_samples.append((time.monotonic() - started) * 1000.0)
        # Reset U3 rows outside the timed round so each round sees a fixed
        # 12-evidence/60-claim fixture rather than an accumulated history.
        await harness.runtime.u3.delete_by_run(token)
    assert len(round_samples) == 20
    assert _p95_ms(round_samples) <= 200.0


async def test_deletion_revocation_interleaving_serializes_claim_transaction_and_aborts_revoked_write(
    harness: Harness, monkeypatch
) -> None:
    """BR3.2/NFR2.11: deletion waits for an in-flight guarded U3 tx, then removes its rows; a revoked run aborts before writes."""

    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://interleave.example.org/report",
        source_title="Interleave source",
        excerpt="Interleave evidence.",
    )
    worker_entered = asyncio.Event()
    release_worker = asyncio.Event()
    real_upsert = harness.runtime.u3._evidence_repo.upsert_claim_with_new_links

    async def paused_upsert(claim: Any, links: Any, conn: Any = None) -> Any:
        worker_entered.set()
        await release_worker.wait()
        return await real_upsert(claim, links, conn=conn)

    monkeypatch.setattr(
        harness.runtime.u3._evidence_repo,
        "upsert_claim_with_new_links",
        paused_upsert,
    )
    worker_task = asyncio.create_task(
        registry.propose_claim(
            run_id=token,
            claim_id="cl_interleave",
            text="Claim held inside a guarded transaction.",
            classification="verified",
            supporting_evidence_ids=[evidence.evidence_id],
        )
    )
    await asyncio.wait_for(worker_entered.wait(), timeout=5.0)
    delete_task = asyncio.create_task(
        harness.runtime.gateway.delete_run(token, new_idempotency_key())
    )
    await asyncio.sleep(0.05)
    assert not delete_task.done()
    release_worker.set()
    saved = await asyncio.wait_for(worker_task, timeout=5.0)
    assert saved.claim_id == "cl_interleave"
    deleted = await asyncio.wait_for(delete_task, timeout=5.0)
    assert deleted["status"] == "deleted"
    assert await harness.runtime.repos.evidence.get_claims_by_run(token) == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []

    # If revocation is already durable, a new claim tx aborts before any row write.
    revoked_token = await create_run_token(harness.client)
    monkeypatch.setattr(
        harness.runtime.u3._evidence_repo,
        "upsert_claim_with_new_links",
        real_upsert,
    )
    await harness.runtime.repos.runs.update_run_fields(
        revoked_token,
        {
            "deletion_state": "in_progress",
            "updated_at": harness.runtime.clock.now_utc(),
        },
    )
    with pytest.raises(WorkerAborted):
        await registry.propose_claim(
            run_id=revoked_token,
            claim_id="cl_revoked",
            text="Must not persist after revocation.",
            classification="unknown",
        )
    assert await harness.runtime.repos.evidence.get_claims_by_run(revoked_token) == []


async def test_metrics_success_dedup_conflict_and_rollback_emitted_only_after_commit(
    harness: Harness, monkeypatch
) -> None:
    """NFR7.11/BR2.4: dedup/conflict counters and durations record after commit; rolled-back claim counts remain unchanged."""

    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    first = await registry.register_evidence(
        run_id=token,
        source_url="https://metrics.example.org/report",
        source_title="Metrics source",
        excerpt="Metrics evidence.",
    )
    duplicate = await registry.register_evidence(
        run_id=token,
        source_url="https://metrics.example.org/report?utm_source=again",
        source_title="Metrics duplicate",
        excerpt="Metrics evidence duplicate.",
    )
    assert duplicate.evidence_id == first.evidence_id
    other = await registry.register_evidence(
        run_id=token,
        source_url="https://metrics-other.example.org/report",
        source_title="Other metrics source",
        excerpt="Other metrics evidence.",
        conflict_status="conflicting",
        metadata={"conflicting": True},
    )
    assert other.conflict_status == "none"
    assert (
        harness.metrics.counter_value(
            "u3_evidence_registered", stage="evidence_registry"
        )
        >= 3
    )
    assert (
        harness.metrics.counter_value(
            "u3_evidence_deduplicated", stage="evidence_registry"
        )
        >= 1
    )
    before_claims = harness.metrics.counter_value(
        "u3_claims_proposed", stage="claim_rework"
    )
    before_conflicts = harness.metrics.counter_value(
        "u3_evidence_conflicting", stage="evidence_registry"
    )
    before_durations = len(
        harness.metrics.histogram_samples("u3_claim_link_ms", stage="claim_rework")
    )
    real_upsert = harness.runtime.u3._evidence_repo.upsert_claim_with_new_links

    async def failing_upsert(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("injected claim/link batch failure")

    monkeypatch.setattr(
        harness.runtime.u3._evidence_repo,
        "upsert_claim_with_new_links",
        failing_upsert,
    )
    with pytest.raises(RuntimeError):
        await registry.propose_claim(
            run_id=token,
            claim_id="cl_metrics_rollback",
            text="Rolled-back claim.",
            classification="verified",
            supporting_evidence_ids=[first.evidence_id],
            contradicting_evidence_ids=[other.evidence_id],
        )
    assert (
        harness.metrics.counter_value("u3_claims_proposed", stage="claim_rework")
        == before_claims
    )
    assert (
        harness.metrics.counter_value(
            "u3_evidence_conflicting", stage="evidence_registry"
        )
        == before_conflicts
    )
    assert (
        len(harness.metrics.histogram_samples("u3_claim_link_ms", stage="claim_rework"))
        == before_durations
    )
    monkeypatch.setattr(
        harness.runtime.u3._evidence_repo,
        "upsert_claim_with_new_links",
        real_upsert,
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_metrics_success",
        text="Committed conflict claim.",
        classification="verified",
        supporting_evidence_ids=[first.evidence_id],
        contradicting_evidence_ids=[other.evidence_id],
    )
    assert claim.verification_status == "partially_supported"
    assert (
        harness.metrics.counter_value("u3_claims_proposed", stage="claim_rework")
        == before_claims + 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_claims_partially_supported", stage="claim_rework"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_evidence_conflicting", stage="evidence_registry"
        )
        > before_conflicts
    )
    assert (
        len(harness.metrics.histogram_samples("u3_claim_link_ms", stage="claim_rework"))
        >= before_durations + 1
    )


async def test_metrics_record_worker_tool_provider_error_and_duration_transitions(
    harness: Harness,
) -> None:
    """NFR7.11/NFR3.8-NFR3.10: worker/tool/provider success/error counters and durations emit on durable transitions."""

    harness.web.fetch_failures["https://market-1.example.org/article-1"] = [
        WebTransportError("timeout"),
        WebTransportError("timeout"),
        WebTransportError("timeout"),
    ]
    harness.provider.fail_synthesis_for.add("competitor_intelligence")
    token = await create_run_token(harness.client)
    await drive_until_awaiting_approval(harness, token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await harness.runtime.advance(token)

    assert (
        harness.metrics.counter_value(
            "u3_worker_tasks_started", stage="market_intelligence"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_worker_tasks_started", stage="competitor_intelligence"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_worker_tasks_partial", stage="market_intelligence"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_worker_tasks_error", stage="competitor_intelligence"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_tool_invocations_queued", stage="web_tool", tool_name="web_fetch"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_tool_invocations_completed", stage="web_tool", tool_name="web_fetch"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_tool_invocations_error",
            stage="web_tool",
            tool_name="web_fetch",
            error_code="source_timeout",
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_web_retries_exhausted",
            stage="web_tool",
            tool_name="web_fetch",
            error_code="source_timeout",
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_source_limitations", stage="web_tool", error_code="source_timeout"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_provider_calls_succeeded", stage="worker_dispatch"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_provider_calls_failed",
            stage="worker_dispatch",
            error_code="provider_unavailable",
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_error",
            stage="web_tool",
            tool_name="web_fetch",
            error_code="source_timeout",
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_error", stage="worker_dispatch", error_code="provider_unavailable"
        )
        >= 1
    )
    assert (
        len(
            harness.metrics.histogram_samples(
                "u3_tool_update_ms", stage="web_tool", tool_name="web_fetch"
            )
        )
        >= 1
    )
    assert (
        len(
            harness.metrics.histogram_samples(
                "u3_execution_update_ms", stage="market_intelligence"
            )
        )
        >= 1
    )


async def test_rework_prompt_marks_sources_untrusted_and_records_rework_metrics(
    harness: Harness,
) -> None:
    """NFR7.11/BR2.5/WF-7: rework prompt marks sources untrusted and records provider/rework counters and duration."""

    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://rework-marker.example.org/report",
        source_title="Rework source",
        excerpt="Rework marker evidence.",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_rework_marker",
        text="Claim needing rework.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    harness.provider.rework_mode = "classify"
    captured: list[dict[str, Any]] = []
    real_provider = harness.runtime.u3._provider

    class CapturingProvider:
        async def complete(self, messages: Any, **kwargs: Any) -> Any:
            payload = json.loads(messages[-1]["content"])
            captured.append(payload)
            return await real_provider.complete(messages, **kwargs)

    harness.runtime.u3._provider = CapturingProvider()
    try:
        finding = AuditFinding(
            finding_id="fnd_rework_marker",
            run_id=token,
            claim_id="cl_rework_marker",
            cycle=1,
            issue_type="unsupported",
            required_evidence="Traceable supporting evidence.",
            created_at=harness.runtime.clock.now_utc(),
        )
        await harness.runtime.u3.reworkFindings(
            token, [finding], 1, event_sink=harness.runtime.event_sink
        )
    finally:
        harness.runtime.u3._provider = real_provider
    assert captured
    assert captured[0]["task"] == "rework"
    assert captured[0]["sources"]
    assert all(
        item.get("untrusted_source_content") is True for item in captured[0]["sources"]
    )
    assert (
        harness.metrics.counter_value(
            "u3_provider_calls_succeeded", stage="claim_rework"
        )
        >= 1
    )
    assert (
        harness.metrics.counter_value(
            "u3_rework_decisions_applied",
            stage="claim_rework",
            status="unsupported",
        )
        >= 1
    )
    assert (
        len(
            harness.metrics.histogram_samples(
                "u3_rework_update_ms", stage="claim_rework"
            )
        )
        >= 1
    )
    assert evidence.evidence_id


async def test_timed_restart_recovery_within_rto_and_no_duplicate_u3_work(
    harness_factory: Any, fake_clock: FakeClock
) -> None:
    """NFR2.15/BR3.2: restart at execution/tool boundary recovers within 30s with no repeated U3 calls, duplicates, or summary drift."""

    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await drive_until_awaiting_approval(first, token)
    approve = await first.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await first.runtime.orchestrator.perform_execution(token)
    summary_before = await first.runtime.u3.read_worker_summary(token)
    assert summary_before.market.status == "completed"
    assert summary_before.competitor.status == "completed"
    search_calls_before = len(first.web.search_calls)
    fetch_calls_before = len(first.web.fetch_calls)
    synthesis_calls_before = first.provider.synthesis_calls
    invocations_before = [
        item.invocation_id
        for item in await first.runtime.repos.tools.list_invocations_by_run(token)
    ]
    evidence_ids_before = [
        item.evidence_id
        for item in await first.runtime.repos.evidence.get_evidence_by_run(token)
    ]
    assert invocations_before and evidence_ids_before
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=2), mono_ns=100),
    )
    started = time.monotonic()
    recovery = await second.runtime.recover_startup()
    elapsed = time.monotonic() - started
    assert token in recovery["resumed_runs"]
    assert elapsed < 30.0
    summary_after = await second.runtime.u3.read_worker_summary(token)
    assert summary_after.market.status == summary_before.market.status
    assert summary_after.competitor.status == summary_before.competitor.status
    assert (
        summary_after.market.evidence_record_ids
        == summary_before.market.evidence_record_ids
    )
    assert (
        summary_after.competitor.evidence_record_ids
        == summary_before.competitor.evidence_record_ids
    )
    assert len(first.web.search_calls) == search_calls_before
    assert len(first.web.fetch_calls) == fetch_calls_before
    assert first.provider.synthesis_calls == synthesis_calls_before
    assert [
        item.invocation_id
        for item in await second.runtime.repos.tools.list_invocations_by_run(token)
    ] == invocations_before
    assert [
        item.evidence_id
        for item in await second.runtime.repos.evidence.get_evidence_by_run(token)
    ] == evidence_ids_before
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "completed"
