"""Minimal real U5 ReportComposer and PdfExportAdapter boundary (C-09, C-10, C-17, C-21).

Rationale: reports are composed only for completed outcomes into exactly four
fixed sections with citations and limitations notice, never promoting
unsupported claims to verified findings. PDF export re-validates report
ownership/eligibility, calls only the declared renderer boundary with the V2
four-section payload (never V1 template fields), persists explicit export
status, and never returns the internal adapter secret.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx

from app.adapters.u3_skeleton import U3Workers, _provenance_ok
from app.adapters.u4_skeleton import AuditResult
from app.domain.clock import Clock, SystemClock
from app.domain.entities import (
    DeletionResult,
    PdfExport,
    Report,
    ReportSection,
)
from app.domain.outcomes import (
    LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS,
    MIN_DISTINCT_SOURCES,
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
)
from app.domain.payloads import (
    iso,
    report_completed_payload,
    report_section_payload,
)
from app.observability.errors import AppError, invalid_state, not_found, pdf_unavailable
from app.persistence.repositories import ReportRepository

SECTION_ORDER: tuple[str, ...] = (
    "verified_findings",
    "estimates",
    "assumptions",
    "unknowns_limitations",
)

SECTION_TITLES: dict[str, str] = {
    "verified_findings": "Verified findings",
    "estimates": "Estimates",
    "assumptions": "Assumptions",
    "unknowns_limitations": "Unknowns & limitations",
}

PDF_RENDER_TIMEOUT_S = 120.0
PDF_DEFAULT_FILENAME = "sbdc-research-report.pdf"


class PdfRenderError(Exception):
    """Safe renderer boundary failure (mapped to 503 pdf_unavailable)."""

    def __init__(
        self, message: str = "PDF rendering is currently unavailable."
    ) -> None:
        self.safe_message = message
        super().__init__(message)


@dataclass
class PdfRenderOutput:
    pdf_bytes: bytes
    filename: str = "sbdc-research-report.pdf"
    content_type: str = "application/pdf"


class PdfRenderer(Protocol):
    async def render(
        self, payload: dict[str, Any], *, timeout_s: float = 120.0
    ) -> PdfRenderOutput: ...


class HttpPdfRenderer:
    """C-10 boundary placeholder: internal Vercel V2 endpoint with shared secret header."""

    def __init__(self, *, url: str | None, secret: str | None) -> None:
        self._url = url
        self._secret = secret

    async def render(
        self, payload: dict[str, Any], *, timeout_s: float = 120.0
    ) -> PdfRenderOutput:
        if not self._url or not self._secret:
            raise PdfRenderError()
        try:
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                response = await client.post(
                    self._url,
                    headers={
                        "X-SBDC-Internal-Token": self._secret,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
        except Exception:
            raise PdfRenderError() from None
        if response.status_code != 200:
            raise PdfRenderError()
        content_type = (
            response.headers.get("content-type", "").split(";")[0].strip().lower()
        )
        if content_type != "application/pdf" or not response.content:
            raise PdfRenderError()
        filename = "sbdc-research-report.pdf"
        disposition = response.headers.get("content-disposition", "")
        if 'filename="' in disposition:
            candidate = disposition.split('filename="', 1)[1].split('"', 1)[0]
            if candidate and "/" not in candidate and "\\" not in candidate:
                filename = candidate
        return PdfRenderOutput(
            pdf_bytes=response.content,
            filename=filename,
            content_type="application/pdf",
        )


class UnavailablePdfRenderer:
    async def render(
        self, payload: dict[str, Any], *, timeout_s: float = 120.0
    ) -> PdfRenderOutput:
        raise PdfRenderError()


@dataclass
class PdfExportAttempt:
    export_id: str
    report_id: str
    filename: str
    content_type: str
    pdf_bytes: bytes
    status: str = "succeeded"
    error: AppError | None = None


class U5ReportService:
    """U5 ReportComposer + PdfExportService over U3 EvidenceReadPort and U4 outcome read."""

    def __init__(
        self,
        db: Any,
        *,
        evidence_port: U3Workers,
        clock: Clock | None = None,
        event_sink: Any = None,
        pdf_renderer: PdfRenderer | None = None,
        report_repo: ReportRepository | None = None,
    ) -> None:
        self._db = db
        self._evidence_port = evidence_port
        self._clock: Clock = clock or SystemClock()
        self._event_sink = event_sink
        self._renderer: PdfRenderer = pdf_renderer or UnavailablePdfRenderer()
        self._repo = report_repo or ReportRepository(db)

    async def compose_report(
        self, run_id: str, audit_result: AuditResult, event_sink: Any = None
    ) -> Report:
        sink = event_sink or self._event_sink
        if sink is None:
            raise RuntimeError("EventSink is required for report composition")
        existing = await self._repo.get_report_by_run(run_id)
        if existing is not None:
            return cast(Report, existing["report"])
        if audit_result.run_id != run_id:
            raise invalid_state("The audit result does not belong to this run.")
        recommendation = audit_result.outcome_recommendation
        if recommendation not in (
            OUTCOME_COMPLETED,
            OUTCOME_COMPLETED_WITH_LIMITATIONS,
        ):
            raise invalid_state(
                "A report can only be composed for a completed outcome."
            )
        if audit_result.critical_failure:
            raise invalid_state(
                "A critical evidence-integrity failure cannot be presented as a "
                "completed report."
            )
        data = await self._evidence_port.get_report_evidence(run_id)
        claims = [claim for claim in data["claims"] if claim.run_id == run_id]
        evidence = [record for record in data["evidence"] if record.run_id == run_id]
        links = list(data["links"])
        evidence_map = {record.evidence_id: record for record in evidence}
        evidence_summary = await self._evidence_port.get_evidence_summary(run_id)

        traceable_evidence = [record for record in evidence if _provenance_ok(record)]
        traceable_source_keys = {
            record.dedup_key for record in traceable_evidence if record.dedup_key
        }
        if len(traceable_source_keys) < MIN_DISTINCT_SOURCES:
            raise invalid_state(
                "At least 10 distinct traceable sources are required for a "
                "completed report."
            )
        if not claims:
            raise invalid_state(
                "A report cannot be composed without claims from collected evidence."
            )
        unresolved_findings = [
            finding for finding in audit_result.findings if finding.status != "resolved"
        ]
        if recommendation == OUTCOME_COMPLETED:
            # Estimates/assumptions/unknowns explicitly classified with a basis
            # remain allowed in a COMPLETED report; an unsupported claim still
            # labelled verified is a material gap and cannot be COMPLETED.
            has_unresolved_verified_claim = any(
                claim.classification == "verified"
                and claim.verification_status != "verified"
                for claim in claims
            )
            if unresolved_findings or has_unresolved_verified_claim:
                raise invalid_state(
                    "A completed report cannot contain unresolved material "
                    "evidence gaps."
                )

        def claim_links(claim_id: str) -> list[Any]:
            return [
                link
                for link in links
                if link.claim_id == claim_id
                and link.run_id == run_id
                and link.evidence_id in evidence_map
            ]

        def claim_evidence_ids(claim_id: str, relationships: set[str]) -> list[str]:
            ids: list[str] = []
            for link in claim_links(claim_id):
                if (
                    link.relationship_type in relationships
                    and link.evidence_id not in ids
                ):
                    ids.append(link.evidence_id)
            return ids

        verified_lines: list[str] = []
        verified_citations: list[str] = []
        unverified_claim_lines: list[str] = []
        for claim in claims:
            if claim.classification != "verified":
                continue
            support_links = [
                link
                for link in claim_links(claim.claim_id)
                if link.relationship_type == "supports"
            ]
            support_ids = list(
                dict.fromkeys(link.evidence_id for link in support_links)
            )
            contradict_ids = claim_evidence_ids(claim.claim_id, {"contradicts"})
            independent = any(
                link.independence_assessment == "independent" for link in support_links
            )
            if (
                claim.verification_status != "verified"
                or not support_ids
                or contradict_ids
                or not independent
            ):
                linked = claim_evidence_ids(
                    claim.claim_id, {"supports", "contradicts", "related"}
                )
                suffix = f" [Evidence: {', '.join(linked)}]" if linked else ""
                unverified_claim_lines.append(
                    f"Unresolved claim not shown as verified: {claim.text}{suffix}"
                )
                continue
            for evidence_id in support_ids:
                if evidence_id not in verified_citations:
                    verified_citations.append(evidence_id)
            verified_lines.append(f"{claim.text} [Citations: {', '.join(support_ids)}]")
        verified_content = (
            "\n".join(verified_lines)
            if verified_lines
            else "No verified findings were established from the collected evidence."
        )

        def classified_section(
            classification: str, empty_message: str
        ) -> tuple[str, list[str]]:
            lines: list[str] = []
            citations: list[str] = []
            for claim in claims:
                if claim.classification != classification:
                    continue
                linked = claim_evidence_ids(
                    claim.claim_id, {"supports", "contradicts", "related"}
                )
                for evidence_id in linked:
                    if evidence_id not in citations:
                        citations.append(evidence_id)
                suffix = f" [Evidence: {', '.join(linked)}]" if linked else ""
                lines.append(f"{claim.text}{suffix}")
            return ("\n".join(lines) if lines else empty_message), citations

        estimates_content, estimates_citations = classified_section(
            "estimate", "No estimates were recorded."
        )
        assumptions_content, assumptions_citations = classified_section(
            "assumption", "No assumptions were recorded."
        )

        unknown_lines: list[str] = []
        unknown_citations: list[str] = []
        for claim in claims:
            if claim.classification != "unknown":
                continue
            linked = claim_evidence_ids(
                claim.claim_id, {"supports", "contradicts", "related"}
            )
            for evidence_id in linked:
                if evidence_id not in unknown_citations:
                    unknown_citations.append(evidence_id)
            suffix = f" [Evidence: {', '.join(linked)}]" if linked else ""
            unknown_lines.append(f"{claim.text}{suffix}")
        unknown_lines.extend(unverified_claim_lines)
        for record in evidence:
            if record.conflict_status and record.conflict_status != "none":
                if record.evidence_id not in unknown_citations:
                    unknown_citations.append(record.evidence_id)
                unknown_lines.append(
                    f"Limitation: source '{record.source_title[:120]}' has status "
                    f"'{record.conflict_status}'."
                )
        for limitation in evidence_summary.get("limitations", []):
            if isinstance(limitation, str) and limitation.strip():
                unknown_lines.append(f"Limitation: {limitation.strip()[:300]}")
        for finding in unresolved_findings:
            unknown_lines.append(
                f"Unresolved evidence gap: {finding.required_evidence[:300]}"
            )
        already_cited = (
            set(verified_citations)
            | set(estimates_citations)
            | set(assumptions_citations)
            | set(unknown_citations)
        )
        for record in traceable_evidence:
            if record.evidence_id in already_cited:
                continue
            already_cited.add(record.evidence_id)
            if record.evidence_id not in unknown_citations:
                unknown_citations.append(record.evidence_id)
            unknown_lines.append(
                f"Source reference: {record.source_title[:120]} "
                f"({record.source_url}) [Evidence: {record.evidence_id}]"
            )
        outcome = (
            OUTCOME_COMPLETED
            if recommendation == OUTCOME_COMPLETED
            else OUTCOME_COMPLETED_WITH_LIMITATIONS
        )
        limitations_notice = (
            LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS
            if outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS
            else None
        )
        unknowns_content = (
            "\n".join(dict.fromkeys(unknown_lines))
            if unknown_lines
            else "No additional unknowns or limitations were recorded."
        )
        unknown_citations = [
            eid for eid in dict.fromkeys(unknown_citations) if eid in evidence_map
        ]
        estimates_citations = [
            eid for eid in dict.fromkeys(estimates_citations) if eid in evidence_map
        ]
        assumptions_citations = [
            eid for eid in dict.fromkeys(assumptions_citations) if eid in evidence_map
        ]
        verified_citations = [
            eid for eid in dict.fromkeys(verified_citations) if eid in evidence_map
        ]
        cited_ids = set(
            verified_citations
            + estimates_citations
            + assumptions_citations
            + unknown_citations
        )
        cited_source_keys = {
            evidence_map[eid].dedup_key
            for eid in cited_ids
            if eid in evidence_map and _provenance_ok(evidence_map[eid])
        }
        if len(cited_source_keys) < MIN_DISTINCT_SOURCES:
            raise invalid_state(
                "The report must reference at least 10 distinct traceable sources."
            )

        now = self._clock.now_utc()
        report = Report(
            report_id=f"rep_{uuid.uuid4().hex}",
            run_id=run_id,
            outcome=outcome,
            generated_at=now,
            limitations_notice=limitations_notice,
        )
        section_specs = [
            ("verified_findings", verified_content, verified_citations),
            ("estimates", estimates_content, estimates_citations),
            ("assumptions", assumptions_content, assumptions_citations),
            ("unknowns_limitations", unknowns_content, unknown_citations),
        ]
        sections = [
            ReportSection(
                section_id=f"sec_{uuid.uuid4().hex}",
                report_id=report.report_id,
                section_type=section_type,
                content=content,
                citation_evidence_ids=list(citations),
            )
            for section_type, content, citations in section_specs
        ]
        async with self._db.transaction():
            saved = await self._repo.create_report(report, sections)
            for section in sections:
                await sink.append(
                    run_id,
                    "report_section_delta",
                    report_section_payload(
                        report_id=report.report_id,
                        section_id=section.section_id,
                        section_type=section.section_type,
                        content_delta=section.content,
                        citation_evidence_ids=section.citation_evidence_ids,
                    ),
                )
            await sink.append(
                run_id,
                "report_completed",
                report_completed_payload(report, sections),
            )
        return saved

    async def get_report(self, run_id: str) -> dict[str, Any] | None:
        return await self._repo.get_report_by_run(run_id)

    async def export_pdf(
        self,
        run_id: str,
        report_id: str,
        depth: str,
        *,
        lifecycle_state: str,
        event_sink: Any = None,
    ) -> PdfExportAttempt:
        if lifecycle_state not in ("completed", "completed_with_limitations"):
            raise invalid_state("PDF export is only available for completed reports.")
        report_data = await self._repo.get_report_by_id(report_id)
        if report_data is None or report_data["report"].run_id != run_id:
            raise not_found("The report was not found for this run.")
        report: Report = report_data["report"]
        sections: list[ReportSection] = list(report_data["sections"])
        if report.outcome not in (
            OUTCOME_COMPLETED,
            OUTCOME_COMPLETED_WITH_LIMITATIONS,
        ):
            raise invalid_state("PDF export is only available for completed reports.")
        if [section.section_type for section in sections] != list(SECTION_ORDER):
            raise AppError("internal_error", 500)
        if any(
            not isinstance(section.content, str) or not section.content.strip()
            for section in sections
        ):
            raise AppError("internal_error", 500)
        if report.outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS:
            if not report.limitations_notice:
                raise AppError("internal_error", 500)
        elif report.limitations_notice is not None:
            raise AppError("internal_error", 500)
        evidence_data = await self._evidence_port.get_report_evidence(run_id)
        evidence_map = {
            record.evidence_id: record
            for record in evidence_data["evidence"]
            if record.run_id == run_id
        }
        cited_ids: list[str] = []
        for section in sections:
            for evidence_id in section.citation_evidence_ids:
                if evidence_id not in evidence_map:
                    raise AppError("internal_error", 500)
                if evidence_id not in cited_ids:
                    cited_ids.append(evidence_id)
        citations: list[dict[str, Any]] = []
        for evidence_id in cited_ids:
            record = evidence_map[evidence_id]
            citation: dict[str, Any] = {
                "evidence_id": record.evidence_id,
                "source_url": record.source_url,
                "source_title": record.source_title,
                "retrieved_at": iso(record.retrieved_at),
                "excerpt": record.excerpt,
            }
            if record.raw_excerpt is not None:
                citation["raw_excerpt"] = record.raw_excerpt
            if record.metadata is not None:
                citation["metadata"] = record.metadata
            citations.append(citation)
        payload: dict[str, Any] = {
            "run_id": run_id,
            "report_id": report.report_id,
            "outcome": report.outcome,
            "generated_at": iso(report.generated_at),
            "sections": [
                {
                    "section_id": section.section_id,
                    "section_type": section.section_type,
                    "content": section.content,
                    "citation_evidence_ids": list(section.citation_evidence_ids),
                }
                for section in sections
            ],
            "citations": citations,
            "depth": depth if depth in ("short", "deep") else "deep",
        }
        if report.limitations_notice is not None:
            payload["limitations_notice"] = report.limitations_notice
        now = self._clock.now_utc()
        export_id = f"pdf_{time.time_ns():020d}_{uuid.uuid4().hex}"
        filename = PDF_DEFAULT_FILENAME
        export = PdfExport(
            export_id=export_id,
            report_id=report.report_id,
            filename=filename,
            status="pending",
            generated_at=now,
        )
        await self._repo.create_pdf_export(export)
        await self._repo.update_pdf_export_status(export_id, "in_progress", now)
        try:
            output = await self._renderer.render(
                payload, timeout_s=PDF_RENDER_TIMEOUT_S
            )
        except Exception:
            await self._repo.update_pdf_export_status(
                export_id, "failed", self._clock.now_utc()
            )
            raise pdf_unavailable() from None
        if (
            not isinstance(output.pdf_bytes, bytes)
            or not output.pdf_bytes
            or output.content_type != "application/pdf"
            or not output.filename
            or "/" in output.filename
            or "\\" in output.filename
        ):
            await self._repo.update_pdf_export_status(
                export_id, "failed", self._clock.now_utc()
            )
            raise pdf_unavailable()
        await self._repo.update_pdf_export_status(
            export_id, "succeeded", self._clock.now_utc()
        )
        return PdfExportAttempt(
            export_id=export_id,
            report_id=report.report_id,
            filename=output.filename,
            content_type="application/pdf",
            pdf_bytes=output.pdf_bytes,
            status="succeeded",
        )

    async def list_pdf_exports(self, run_id: str) -> list[Any]:
        return await self._repo.list_pdf_exports_by_run(run_id)

    async def get_pdf_export(self, run_id: str) -> PdfExport | None:
        exports = await self._repo.list_pdf_exports_by_run(run_id)
        return exports[-1] if exports else None

    async def delete_by_run(self, run_id: str, conn: Any = None) -> DeletionResult:
        deleted: list[str] = []
        remaining: list[str] = []
        for name, operation in (
            ("pdf_exports", self._repo.delete_pdf_exports),
            ("report_sections", self._repo.delete_report_sections),
            ("report", self._repo.delete_reports),
        ):
            try:
                async with self._db.transaction():
                    await operation(run_id, conn=conn)
                deleted.append(name)
            except Exception:
                remaining.append(name)
        return DeletionResult(
            unit="U5-ReportComposer",
            deleted_categories=deleted,
            remaining_categories=remaining,
            complete=not remaining,
            error="Some U5 categories could not be deleted." if remaining else None,
        )
