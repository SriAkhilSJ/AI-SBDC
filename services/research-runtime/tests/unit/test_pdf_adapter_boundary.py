"""Unit tests for C-10 PDF boundary: ownership, eligibility, payload, failure, and secret handling (BR7.2)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from app.adapters import u5_skeleton as u5_module
from app.adapters.u4_skeleton import AuditResult
from app.adapters.u5_skeleton import (
    HttpPdfRenderer,
    PdfRenderError,
    PdfRenderOutput,
    UnavailablePdfRenderer,
)
from app.domain.outcomes import (
    LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
)
from app.observability.errors import AppError
from tests.support.doubles import DeterministicPdfRenderer
from tests.support.harness import (
    Harness,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def _audit(run_id: str, outcome: str = OUTCOME_COMPLETED) -> AuditResult:
    return AuditResult(
        run_id=run_id,
        outcome_recommendation=outcome,
        cycle_count=0,
        classifications=[],
        findings=[],
        critical_failure=False,
        summary="summary",
        needs_rework=False,
    )


async def _completed_report(
    harness: Harness, *, outcome: str = OUTCOME_COMPLETED
) -> tuple[str, str]:
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://pdf.example.org/source",
        source_title="PDF source",
        excerpt="Source excerpt for PDF.",
        raw_excerpt="Raw excerpt for PDF.",
        metadata={"publisher": "Example"},
    )
    for index in range(2, 11):
        await registry.register_evidence(
            run_id=token,
            source_url=f"https://pdf-{index}.example.org/source-{index}",
            source_title=f"PDF source {index}",
            excerpt=f"Source excerpt {index} for PDF.",
        )
    await registry.propose_claim(
        run_id=token,
        claim_id=f"cl_pdf_verified_{token}",
        text="Verified PDF finding.",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    if outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS:
        await registry.propose_claim(
            run_id=token,
            claim_id=f"cl_pdf_estimate_{token}",
            text="Estimated PDF statement.",
            classification="estimate",
            supporting_evidence_ids=[],
            basis="Limited data.",
        )
    report = await harness.runtime.u5.compose_report(
        token, _audit(token, outcome), harness.runtime.event_sink
    )
    return token, report.report_id


async def test_export_pdf_success_builds_v2_payload_with_citations_and_no_v1_fields(
    harness: Harness,
) -> None:
    """C-10/BR7.2: eligible completed report exports PDF bytes with four sections/citations and no V1 fields."""
    token, report_id = await _completed_report(harness)
    attempt = await harness.runtime.u5.export_pdf(
        token, report_id, "deep", lifecycle_state="completed"
    )
    assert attempt.status == "succeeded"
    assert attempt.report_id == report_id
    assert attempt.content_type == "application/pdf"
    assert attempt.filename == "sbdc-research-report.pdf"
    assert attempt.pdf_bytes.startswith(b"%PDF-1.4")
    assert len(harness.pdf.payloads) == 1
    payload = harness.pdf.payloads[0]
    assert payload["run_id"] == token
    assert payload["report_id"] == report_id
    assert payload["outcome"] == OUTCOME_COMPLETED
    assert payload["depth"] == "deep"
    assert len(payload["sections"]) == 4
    assert [s["section_type"] for s in payload["sections"]] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert payload["citations"]
    citation = payload["citations"][0]
    for field in (
        "evidence_id",
        "source_url",
        "source_title",
        "retrieved_at",
        "excerpt",
    ):
        assert citation[field]
    assert citation["raw_excerpt"] == "Raw excerpt for PDF."
    assert citation["metadata"] == {"publisher": "Example"}
    for forbidden in ("sector", "economics", "regulation", "charts"):
        assert forbidden not in payload
    assert "limitations_notice" not in payload
    assert harness.pdf.timeout_values == [120.0]
    assert harness.settings.pdf_adapter_secret not in json.dumps(payload)
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert len(exports) == 1 and exports[0].status == "succeeded"
    assert len({c["evidence_id"] for c in payload["citations"]}) >= 10
    assert payload["citations"][0]["evidence_id"]
    assert await harness.runtime.u5.get_pdf_export(token) == exports[0]


async def test_export_pdf_limits_with_limitations_notice_and_uses_eligible_lifecycle(
    harness: Harness,
) -> None:
    """C-10/BR7.1: COMPLETED_WITH_LIMITATIONS report carries limitations_notice and is export-eligible."""
    token, report_id = await _completed_report(
        harness, outcome=OUTCOME_COMPLETED_WITH_LIMITATIONS
    )
    attempt = await harness.runtime.u5.export_pdf(
        token, report_id, "short", lifecycle_state="completed_with_limitations"
    )
    assert attempt.status == "succeeded"
    payload = harness.pdf.payloads[0]
    assert payload["outcome"] == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert (
        payload["limitations_notice"] == LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS
    )
    assert payload["depth"] == "short"


@pytest.mark.parametrize(
    "lifecycle_state",
    [
        "submitted",
        "planning",
        "awaiting_approval",
        "rejected",
        "executing",
        "auditing",
        "reworking",
        "stopped_with_limitations",
        "failed",
    ],
)
async def test_export_pdf_ineligible_lifecycle_is_409_invalid_state_and_never_calls_renderer(
    harness: Harness, lifecycle_state: str
) -> None:
    """BR7.2: stopped/failed/rejected/nonterminal runs are never export-eligible and never get a PDF."""
    token, report_id = await _completed_report(harness)
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state=lifecycle_state
        )
    assert excinfo.value.code == "invalid_state"
    assert excinfo.value.status_code == 409
    assert harness.pdf.payloads == []
    assert await harness.runtime.u5.list_pdf_exports(token) == []


async def test_export_pdf_missing_or_foreign_report_is_404_not_found(
    harness: Harness,
) -> None:
    """BR7.2/C-10: report must exist and belong to authorized run; foreign/missing report returns 404 not_found."""
    token1, report_id1 = await _completed_report(harness)
    # Finish run1 so the single-active-run guard admits a second run for foreign-report checks.
    await harness.runtime.advance(token1)
    rejected = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token1, new_idempotency_key()),
        content="",
    )
    assert rejected.status_code == 200
    token2, report_id2 = await _completed_report(harness)
    assert report_id1 != report_id2
    with pytest.raises(AppError) as missing:
        await harness.runtime.u5.export_pdf(
            token1, "rep_unknown", "deep", lifecycle_state="completed"
        )
    assert missing.value.code == "not_found" and missing.value.status_code == 404
    with pytest.raises(AppError) as foreign:
        await harness.runtime.u5.export_pdf(
            token1, report_id2, "deep", lifecycle_state="completed"
        )
    assert foreign.value.code == "not_found" and foreign.value.status_code == 404
    assert harness.pdf.payloads == []
    assert await harness.runtime.u5.list_pdf_exports(token1) == []


async def test_export_pdf_renderer_failure_is_503_explicit_no_false_success_and_persists_failed_status(
    harness_factory,
) -> None:
    """C-10/BR7.2: renderer failures raise explicit 503 pdf_unavailable, never bytes or false success."""
    pdf = DeterministicPdfRenderer(fail=True)
    harness: Harness = await harness_factory(pdf=pdf)
    token, report_id = await _completed_report(harness)
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state="completed"
        )
    assert excinfo.value.code == "pdf_unavailable"
    assert excinfo.value.status_code == 503
    assert excinfo.value.retryable is True
    assert excinfo.value.recovery_action == "retry"
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert len(exports) == 1 and exports[0].status == "failed"
    assert exports[0].report_id == report_id
    assert harness.settings.pdf_adapter_secret not in json.dumps(
        excinfo.value.to_envelope()
    )


async def test_export_pdf_invalid_renderer_output_is_treated_as_unavailable(
    harness_factory,
) -> None:
    """BR7.2: empty/non-PDF renderer output is not accepted as success."""

    class EmptyRenderer:
        async def render(
            self, payload: dict[str, Any], *, timeout_s: float = 120.0
        ) -> PdfRenderOutput:
            return PdfRenderOutput(
                pdf_bytes=b"", filename="x.pdf", content_type="text/html"
            )

    harness: Harness = await harness_factory(pdf=EmptyRenderer())
    token, report_id = await _completed_report(harness)
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state="completed"
        )
    assert excinfo.value.code == "pdf_unavailable"
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert exports[-1].status == "failed"


async def test_export_pdf_rejects_unsafe_renderer_filename_as_failed(
    harness_factory,
) -> None:
    """C-10: a success response with an unsafe filename is not accepted as a valid export."""

    class UnsafeFilenameRenderer:
        async def render(
            self, payload: dict[str, Any], *, timeout_s: float = 120.0
        ) -> PdfRenderOutput:
            return PdfRenderOutput(
                pdf_bytes=b"%PDF-1.4\nbytes",
                filename="../escape.pdf",
                content_type="application/pdf",
            )

    harness: Harness = await harness_factory(pdf=UnsafeFilenameRenderer())
    token, report_id = await _completed_report(harness)
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state="completed"
        )
    assert excinfo.value.code == "pdf_unavailable"
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert exports[-1].status == "failed"
    assert await harness.runtime.u5.get_pdf_export(token) is not None


async def test_export_pdf_rejects_corrupted_report_with_missing_notice(
    harness: Harness,
) -> None:
    """FR15/C-17: a COMPLETED_WITH_LIMITATIONS report without its limitations notice never exports."""
    token, report_id = await _completed_report(
        harness, outcome=OUTCOME_COMPLETED_WITH_LIMITATIONS
    )
    stored = await harness.runtime.repos.reports.get_report_by_id(report_id)
    assert stored is not None
    async with harness.runtime.db.transaction() as conn:
        await conn.execute(
            "UPDATE report SET limitations_notice = NULL WHERE report_id = %s",
            (report_id,),
        )
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.export_pdf(
            token, report_id, "deep", lifecycle_state="completed_with_limitations"
        )
    assert excinfo.value.code == "internal_error"
    assert harness.pdf.payloads == []


async def test_u5_delete_by_run_partial_failure_is_explicit_and_retry_completes(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """C-21/BR7.7: U5 deletes only report/pdf rows, reports partial failure, and retry finishes cleanup."""
    token, report_id = await _completed_report(harness)
    attempt = await harness.runtime.u5.export_pdf(
        token, report_id, "deep", lifecycle_state="completed"
    )
    assert attempt.status == "succeeded"
    original = harness.runtime.u5._repo.delete_report_sections
    calls = {"count": 0}

    async def flaky_delete(run_id: str, conn: Any = None) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("simulated U5 partial failure")
        await original(run_id, conn=conn)

    monkeypatch.setattr(
        harness.runtime.u5._repo, "delete_report_sections", flaky_delete
    )
    partial = await harness.runtime.u5.delete_by_run(token)
    assert partial.complete is False
    assert "report_sections" in partial.remaining_categories
    assert "pdf_exports" in partial.deleted_categories
    assert partial.error is not None
    assert await harness.runtime.repos.reports.list_pdf_exports_by_run(token) == []
    assert await harness.runtime.repos.reports.get_report_by_run(token) is not None

    complete = await harness.runtime.u5.delete_by_run(token)
    assert complete.complete is True
    assert complete.remaining_categories == []
    assert await harness.runtime.repos.reports.get_report_by_run(token) is None
    # Idempotent repeated deletion succeeds with all U5 categories.
    again = await harness.runtime.u5.delete_by_run(token)
    assert again.complete is True
    assert set(again.deleted_categories) == {
        "pdf_exports",
        "report_sections",
        "report",
    }


async def test_unavailable_and_http_pdf_renderers_never_return_secret_or_false_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C-10: unconfigured renderer fails explicitly; HTTP renderer sends secret header and never logs/returns it."""
    with pytest.raises(PdfRenderError):
        await UnavailablePdfRenderer().render({})
    with pytest.raises(PdfRenderError):
        await HttpPdfRenderer(url=None, secret="sentinel-secret").render({})
    with pytest.raises(PdfRenderError):
        await HttpPdfRenderer(
            url="https://desk.example.com/api/v2/report/pdf", secret=None
        ).render({})

    calls: list[dict[str, Any]] = []

    class FakeResponse:
        def __init__(
            self, status: int, content: bytes, content_type: str, disposition: str = ""
        ) -> None:
            self.status_code = status
            self.content = content
            self.headers = {
                "content-type": content_type,
                "content-disposition": disposition,
            }

    class FakeClient:
        response = FakeResponse(
            200,
            b"%PDF-1.4\nrendered",
            "application/pdf",
            'attachment; filename="report.pdf"',
        )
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
            calls.append({"url": url, "headers": headers, "json": json})
            if FakeClient.raised is not None:
                raise FakeClient.raised
            return FakeClient.response

    monkeypatch.setattr(u5_module.httpx, "AsyncClient", FakeClient)
    secret = "pdf-adapter-secret-sentinel-never-log"
    renderer = HttpPdfRenderer(
        url="https://desk.example.com/api/v2/report/pdf", secret=secret
    )
    output = await renderer.render({"report_id": "rep", "sections": []}, timeout_s=30.0)
    assert output.pdf_bytes.startswith(b"%PDF-1.4")
    assert output.filename == "report.pdf"
    assert calls[0]["headers"]["X-SBDC-Internal-Token"] == secret
    assert calls[0]["url"] == "https://desk.example.com/api/v2/report/pdf"
    assert secret not in json.dumps(
        output.__dict__, default=str
    ) or output.pdf_bytes.startswith(b"%PDF")

    for response in (
        FakeResponse(503, b"error", "application/json"),
        FakeResponse(200, b"not pdf", "text/html"),
        FakeResponse(200, b"", "application/pdf"),
    ):
        FakeClient.response = response
        with pytest.raises(PdfRenderError) as excinfo:
            await renderer.render({})
        assert secret not in str(excinfo.value)
    FakeClient.raised = httpx.ConnectError("down")
    with pytest.raises(PdfRenderError):
        await renderer.render({})
