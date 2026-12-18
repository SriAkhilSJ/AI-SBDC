"""BDD scenarios for U3 deepened workers, tooling reuse, provenance quality, and deletion.

Traceability: AC2.1.1-AC2.1.2, AC2.1.6, AC2.2.1, AC2.2.4, AC2.3.1-AC2.3.5,
AC3.1.1, AC3.1.4, AC3.2.1-AC3.2.4, AC4.1.2, AC4.1.4, AC4.3.1-AC4.3.3, AC4.4.2-AC4.4.3,
AC4.6.2; FR6-FR10, FR13-FR14, FR16-FR19; NFR1.13-NFR1.16, NFR2.11-NFR2.15,
NFR3.8-NFR3.10, NFR4.15-NFR4.23, NFR5.8-NFR5.10, NFR7.9-NFR7.13; BR1.1-BR1.5,
BR2.1-BR2.5, BR3.1-BR3.3.
"""

from __future__ import annotations

import json

from app.adapters.research_tooling import RawFetchResponse, WebTransportError
from app.adapters.u3_skeleton import WorkerAborted
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    drive_until_awaiting_approval,
    json_headers,
    new_idempotency_key,
)
from tests.support.doubles import ScriptedWebTransport


async def _approve_and_finish(harness: Harness, token: str) -> dict:
    await harness.runtime.advance(token)
    response = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert response.status_code == 200, response.text
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200, state.text
    return dict(state.json())


async def _plan_tasks(harness: Harness, token: str) -> list:
    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None
    return list(plan_data[1])


async def test_given_errored_tool_invocation_when_dispatch_repeated_then_error_stays_terminal_and_cached_limitation_reused(
    harness: Harness,
) -> None:
    """Given a market search invocation ended in error, When dispatch repeats, Then the error invocation stays terminal and its cached safe limitation is reused without a new search/tool_started.

    AC2.3.2, AC2.3.5, AC4.1.2; BR1.4, BR1.5, BR3.2; NFR2.12, NFR3.8, NFR3.10.
    """
    harness.web.search_failures["market"] = [
        WebTransportError("timeout"),
        WebTransportError("timeout"),
        WebTransportError("timeout"),
    ]
    token = await create_run_token(harness.client)
    await _approve_and_finish(harness, token)
    search_calls_before = len(harness.web.search_calls)
    invocations_before = await harness.runtime.repos.tools.list_invocations_by_run(
        token
    )
    market_search = next(
        inv
        for inv in invocations_before
        if inv.tool_name == "web_search" and inv.status == "error"
    )
    events_before = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    search_started_before = [
        e
        for e in events_before
        if e.event_type == "tool_started"
        and e.tool_invocation_id == market_search.invocation_id
    ]

    tasks = await _plan_tasks(harness, token)
    await harness.runtime.u3.dispatch_approved_tasks(
        token, tasks, event_sink=harness.runtime.event_sink
    )

    assert len(harness.web.search_calls) == search_calls_before
    invocations_after = await harness.runtime.repos.tools.list_invocations_by_run(token)
    market_search_after = next(
        inv
        for inv in invocations_after
        if inv.invocation_id == market_search.invocation_id
    )
    assert market_search_after.status == "error"
    assert market_search_after.error == market_search.error
    assert market_search_after.error
    events_after = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    search_started_after = [
        e
        for e in events_after
        if e.event_type == "tool_started"
        and e.tool_invocation_id == market_search.invocation_id
    ]
    assert len(search_started_after) == len(search_started_before) == 1
    assert "traceback" not in (market_search_after.error or "").lower()


async def test_given_event_sink_failure_during_execution_finalize_when_dispatch_runs_then_row_update_and_event_roll_back_together(
    harness: Harness,
) -> None:
    """Given EventSink fails on the research_activity append, When worker finalizes an execution, Then the execution status update rolls back and a retry completes with exactly one event per task.

    AC2.1.1, AC4.1.4; BR1.1, BR3.2; NFR2.11, NFR2.12, NFR7.12.
    """
    token = await create_run_token(harness.client)
    await drive_until_awaiting_approval(harness, token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    tasks = await _plan_tasks(harness, token)
    real_sink = harness.runtime.event_sink

    class FailingActivitySink:
        async def append(
            self, run_id, event_type, payload, tool_invocation_id=None, conn=None
        ):
            if event_type == "research_activity":
                raise RuntimeError("injected activity save failure")
            return await real_sink.append(
                run_id,
                event_type,
                payload,
                tool_invocation_id=tool_invocation_id,
                conn=conn,
            )

    failed = False
    try:
        await harness.runtime.u3.dispatch_approved_tasks(
            token, tasks, event_sink=FailingActivitySink()
        )
        failed = True
    except RuntimeError:
        failed = False
    assert failed is False
    market_rows = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert market_rows and market_rows[0].status == "running"
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert [e for e in events if e.event_type == "research_activity"] == []

    await harness.runtime.u3.dispatch_approved_tasks(token, tasks, event_sink=real_sink)
    market_after = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert market_after[0].status == "completed"
    events_after = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    activities = [e for e in events_after if e.event_type == "research_activity"]
    assert len(activities) == 2
    assert all(
        json.loads(e.payload_summary)["status"] == "completed" for e in activities
    )


async def test_given_quality_sources_and_redirect_copies_when_research_runs_then_primary_preferred_ranked_and_duplicate_final_url_emits_once(
    harness: Harness,
) -> None:
    """Given `.gov`/`/pricing` sources and two search results redirecting to one final URL, When workers run, Then source_type is classified/ranked and duplicate final-URL evidence is registered/emitted once.

    AC3.1.1, AC3.2.1, AC3.2.2; BR2.1, BR2.2; NFR1.14, NFR2.11, NFR4.16.
    """
    web = ScriptedWebTransport()
    web.pages["https://market-1.example.org/article-1"] = RawFetchResponse(
        status_code=302,
        headers={"Location": "https://final.example.org/report"},
        content_type="text/plain",
    )
    web.pages["https://market-2.example.org/article-2"] = RawFetchResponse(
        status_code=302,
        headers={"Location": "https://final.example.org/report"},
        content_type="text/plain",
    )
    web.pages["https://final.example.org/report"] = RawFetchResponse(
        status_code=200,
        content="<html><title>Final market report</title><body>Final market evidence.</body></html>",
        content_type="text/html",
    )
    from tests.support.harness import build_harness

    custom: Harness = await build_harness(
        harness.settings, provider=harness.provider, web=web
    )
    try:
        token = await create_run_token(custom.client)
        await _approve_and_finish(custom, token)
        evidence = await custom.runtime.repos.evidence.get_evidence_by_run(token)
        final_rows = [
            row
            for row in evidence
            if row.source_url == "https://final.example.org/report"
        ]
        assert len(final_rows) == 1
        events = await custom.runtime.repos.runs.list_run_events_after(
            token, 0, limit=500
        )
        discovered_final = [
            e
            for e in events
            if e.event_type == "evidence_discovered"
            and json.loads(e.payload_summary)["source_url"]
            == "https://final.example.org/report"
        ]
        assert len(discovered_final) == 1

        registry = custom.runtime.u3.registry
        gov = await registry.register_evidence(
            run_id=token,
            source_url="https://agency.gov/market-report",
            source_title="Government report",
            excerpt="Authoritative government market data.",
        )
        primary = await registry.register_evidence(
            run_id=token,
            source_url="https://vendor.example.org/pricing",
            source_title="Vendor pricing",
            excerpt="Primary pricing page.",
        )
        web_row = await registry.register_evidence(
            run_id=token,
            source_url="https://vendor.example.org/article",
            source_title="Vendor article",
            excerpt="Secondary web article.",
        )
        assert gov.source_type == "authoritative"
        assert primary.source_type == "primary"
        assert web_row.source_type == "web"
        items = await custom.runtime.u3.get_evidence_items(token)
        ordered_ids = [item["evidence_id"] for item in items]
        assert ordered_ids.index(primary.evidence_id) < ordered_ids.index(
            web_row.evidence_id
        )
        assert ordered_ids.index(gov.evidence_id) < ordered_ids.index(
            web_row.evidence_id
        )
        claim = await registry.propose_claim(
            run_id=token,
            claim_id="cl_quality_rank",
            text="Vendor pricing and article support a verified claim.",
            classification="verified",
            supporting_evidence_ids=[
                web_row.evidence_id,
                primary.evidence_id,
                gov.evidence_id,
            ],
        )
        assert claim.verification_status == "verified"
        links = await custom.runtime.repos.evidence.get_links_for_claim(
            "cl_quality_rank"
        )
        assessments = {link.evidence_id: link.independence_assessment for link in links}
        assert assessments[primary.evidence_id] == "independent"
        assert assessments[web_row.evidence_id] == "corroborating_copy"
    finally:
        await custom.aclose()


async def test_given_canonical_link_page_when_extracted_and_linked_then_canonical_url_groups_cross_host_copy(
    harness: Harness,
) -> None:
    """Given an HTML page declares a canonical original URL, When extracted/registered, Then canonical_url is captured and a cross-host copy is corroborating_copy not independent.

    AC3.2.1, AC3.2.2, AC4.3.1; BR2.1, BR2.2, BR2.5; NFR1.13, NFR1.14, NFR2.14.
    """
    token = await create_run_token(harness.client)
    tooling = harness.runtime.tooling
    html = (
        "<html><head><title>Syndicated copy</title>"
        '<link rel="canonical" href="https://origin.example.org/report"></head>'
        "<body><p>Report excerpt with canonical origin.</p></body></html>"
    )
    extracted = await tooling.extract(
        "https://copy-a.example.org/report", html, "text/html"
    )
    assert extracted.canonical_url == "https://origin.example.org/report"
    registry = harness.runtime.u3.registry
    first = await registry.register_evidence(
        run_id=token,
        source_url="https://origin.example.org/report",
        source_title="Origin report",
        excerpt="Original report excerpt.",
        metadata={"canonical_source_url": extracted.canonical_url},
    )
    copy = await registry.register_evidence(
        run_id=token,
        source_url="https://copy-b.example.org/report",
        source_title="Syndicated copy",
        excerpt="Copied report excerpt.",
        metadata={"canonical_source_url": extracted.canonical_url},
    )
    assert first.independence_key == "origin.example.org"
    assert copy.independence_key == "origin.example.org"
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_syndicated",
        text="Syndicated claim supported by original and copy.",
        classification="verified",
        supporting_evidence_ids=[first.evidence_id, copy.evidence_id],
    )
    assert claim.verification_status == "verified"
    links = await harness.runtime.repos.evidence.get_links_for_claim("cl_syndicated")
    assessments = {link.evidence_id: link.independence_assessment for link in links}
    assert sorted(assessments.values()) == ["corroborating_copy", "independent"]
    assert assessments[first.evidence_id] == "independent"


async def test_given_conflict_limitation_statuses_when_registered_then_allowed_values_visible_and_summary_reports_limitations(
    harness: Harness,
) -> None:
    """Given evidence registered with outdated/inaccessible/metadata flags or unknown status, When read, Then allowed values persist, unknown coerces none, and summary surfaces limitations.

    AC3.2.3, AC3.2.4, AC3.1.4; BR2.1, BR2.3, BR2.4; NFR1.14, NFR2.14, NFR7.13.
    """
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    outdated = await registry.register_evidence(
        run_id=token,
        source_url="https://old.example.org/report",
        source_title="Old report",
        excerpt="Outdated observation.",
        conflict_status="outdated",
    )
    inaccessible = await registry.register_evidence(
        run_id=token,
        source_url="https://blocked.example.org/report",
        source_title="Blocked report",
        excerpt="Inaccessible observation.",
        metadata={"inaccessible": True},
    )
    unknown = await registry.register_evidence(
        run_id=token,
        source_url="https://unknown.example.org/report",
        source_title="Unknown status",
        excerpt="Unknown status observation.",
        conflict_status="made_up_status",
    )
    assert outdated.conflict_status == "outdated"
    assert inaccessible.conflict_status == "inaccessible"
    assert unknown.conflict_status == "none"
    items = await harness.runtime.u3.get_evidence_items(token)
    by_id = {item["evidence_id"]: item for item in items}
    assert by_id[outdated.evidence_id]["conflict_status"] == "outdated"
    assert by_id[inaccessible.evidence_id]["conflict_status"] == "inaccessible"
    summary = await harness.runtime.u3.get_evidence_summary(token)
    joined = " ".join(summary["limitations"]).lower()
    assert "inaccessible" in joined or "conflict" in joined
    contradiction = await registry.register_evidence(
        run_id=token,
        source_url="https://other.example.org/report",
        source_title="Other report",
        excerpt="Contradicting observation.",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_outdated_conflict",
        text="Claim with outdated supporting and contradicting evidence.",
        classification="verified",
        supporting_evidence_ids=[outdated.evidence_id],
        contradicting_evidence_ids=[contradiction.evidence_id],
    )
    assert claim.verification_status != "verified"


async def test_given_rework_aliases_guard_revocation_and_partial_delete_when_operations_run_then_same_claim_updated_no_post_revocation_claims_and_honest_deletion(
    harness: Harness, monkeypatch
) -> None:
    """Given rework aliases, revocation during provider synthesis, and a failing deletion category, When invoked, Then same-claim rework is idempotent, no claims persist after revocation, and deletion reports remaining categories then converges.

    AC3.3.1, AC4.1.2, AC4.4.3; BR2.3, BR2.5, BR3.1, BR3.2; NFR2.11, NFR2.13, NFR2.14.
    """
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://rework.example.org/a",
        source_title="Rework source",
        excerpt="Rework evidence.",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_alias",
        text="Alias claim needing support.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    assert claim.verification_status == "unsupported"
    apply_rework = getattr(registry, "applyReworkDecision")
    apply_links = getattr(registry, "applyLinksExisting")
    updated = await apply_rework(
        run_id=token,
        claim_id="cl_alias",
        action="support",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    assert updated is not None and updated.verification_status == "verified"
    updated_again = await apply_links(
        run_id=token,
        claim_id="cl_alias",
        supporting_evidence_ids=[evidence.evidence_id],
        contradicting_evidence_ids=[],
    )
    assert updated_again is not None and updated_again.claim_id == "cl_alias"
    assert (
        len(await harness.runtime.repos.evidence.get_links_for_claim("cl_alias")) == 1
    )

    # Guard revocation during provider synthesis must prevent any claim writes.
    await drive_until_awaiting_approval(harness, token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    tasks = await _plan_tasks(harness, token)
    claims_before = await harness.runtime.repos.evidence.get_claims_by_run(token)
    state = {"revoked": False}
    real_provider = harness.runtime.u3._provider

    class RevokingProvider:
        async def complete(self, messages, **kwargs):
            text = messages[-1].get("content", "")
            try:
                if json.loads(text).get("task") == "synthesize":
                    state["revoked"] = True
            except Exception:
                pass
            return await real_provider.complete(messages, **kwargs)

    async def guard(_run_id: str) -> bool:
        return not state["revoked"]

    harness.runtime.u3.set_continue_guard(guard)
    harness.runtime.u3._provider = RevokingProvider()
    try:
        aborted = False
        try:
            await harness.runtime.u3.dispatch_approved_tasks(
                token, tasks, event_sink=harness.runtime.event_sink
            )
        except WorkerAborted:
            aborted = True
        assert aborted is True
        assert (
            await harness.runtime.repos.evidence.get_claims_by_run(token)
            == claims_before
        )
    finally:
        harness.runtime.u3.set_continue_guard(None)
        harness.runtime.u3._provider = real_provider

    # Deletion partial failure and retry convergence.
    class FailingDelete:
        def __init__(self, real):
            self.real = real
            self.failed_once = False

        async def __call__(self, run_id: str, conn=None):
            if not self.failed_once:
                self.failed_once = True
                raise RuntimeError("injected tool delete failure")
            return await self.real(run_id, conn=conn)

    real_delete = harness.runtime.u3._tools.delete_by_run
    failing = FailingDelete(real_delete)
    monkeypatch.setattr(harness.runtime.u3._tools, "delete_by_run", failing)
    first = await harness.runtime.u3.delete_by_run(token)
    assert first.complete is False
    assert first.remaining_categories == ["tool_invocations"]
    assert first.error and "traceback" not in first.error.lower()
    assert first.unit == "U3-Workers/Tooling/Evidence"
    second = await harness.runtime.u3.delete_by_run(token)
    assert second.complete is True
    assert second.remaining_categories == []
    assert set(second.deleted_categories) == {
        "worker_executions",
        "tool_invocations",
        "claims",
        "evidence",
    }
