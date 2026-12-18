"""BDD scenarios for U5 report composition, four-section citations, limitations, and PDF export.

Traceability: AC3.4.1, AC3.4.2, AC3.5.1-AC3.5.4, AC3.6.1-AC3.6.3;
FR10, FR11, FR15, FR22; BR7.1-BR7.3; C-06, C-09, C-10, C-17, C-21.
"""

from __future__ import annotations

import json

import pytest

from app.observability.errors import AppError
from tests.support.doubles import DeterministicPdfRenderer, ScriptedProvider
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def _finish(harness: Harness, token: str) -> dict:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200, state.text
    return dict(state.json())


async def test_given_limitations_run_when_completed_then_four_sections_citations_notice_and_pdf_export(
    harness_factory,
) -> None:
    """Given classifiable gaps, When completed with limitations, Then report has four ordered sections, >=10 sources, notice, and PDF export."""
    provider = ScriptedProvider(
        synthesis_mode="classifiable_unsupported", rework_mode="keep"
    )
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed_with_limitations"
    assert state["report_available"] is True and state["pdf_export_eligible"] is True

    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 200
    view = report_resp.json()
    assert view["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert view["limitations_notice"]
    sections = view["sections"]
    assert [s["section_type"] for s in sections] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    evidence_resp = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence_resp.status_code == 200
    evidence_items = evidence_resp.json()["items"]
    cited = {
        evidence_id
        for section in sections
        for evidence_id in section["citation_evidence_ids"]
    }
    assert cited <= {item["evidence_id"] for item in evidence_items}
    distinct_cited_sources = {
        item["source_url"] for item in evidence_items if item["evidence_id"] in cited
    }
    assert len(distinct_cited_sources) >= 10

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [e.event_type for e in events]
    assert event_types.count("report_section_delta") == 4
    assert event_types.count("report_completed") == 1
    assert event_types.index("report_completed") < event_types.index("run_completed")

    pdf_resp = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": view["report_id"], "depth": "deep"}),
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"].startswith("application/pdf")
    assert pdf_resp.content.startswith(b"%PDF-1.4")
    payload = harness.pdf.payloads[0]
    assert payload["limitations_notice"] == view["limitations_notice"]
    assert len(payload["sections"]) == 4
    assert len({c["evidence_id"] for c in payload["citations"]}) >= 10
    for forbidden in ("sector", "economics", "regulation", "charts"):
        assert forbidden not in payload


async def test_given_pdf_renderer_down_when_exported_then_503_explicit_and_failed_status_no_false_success(
    harness_factory,
) -> None:
    """Given renderer failure, When PDF export runs, Then 503 pdf_unavailable, persisted failed status, no bytes success."""
    provider = ScriptedProvider(synthesis_mode="classifiable_unsupported")
    pdf = DeterministicPdfRenderer(fail=True)
    harness: Harness = await harness_factory(provider=provider, pdf=pdf)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed_with_limitations"
    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    report_id = report_resp.json()["report_id"]
    response = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": report_id, "depth": "short"}),
    )
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "pdf_unavailable"
    assert error["retryable"] is True
    assert error["recovery_action"] == "retry"
    assert "application/pdf" not in response.headers.get("content-type", "")
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert len(exports) == 1 and exports[0].status == "failed"
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state="stopped_with_limitations"
        )
    assert excinfo.value.code == "invalid_state"
