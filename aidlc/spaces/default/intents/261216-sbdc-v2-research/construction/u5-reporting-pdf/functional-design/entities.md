# Entities — u5-reporting-pdf

Grounded in `unit-of-work.md` (U5 responsibility/boundaries), `stories.md` (US3.4, US3.5, US3.6 and U5 contributions to US2.1, US3.1, US4.1, US4.4, US4.6), `requirements.md` (FR10, FR11, FR15, FR20, FR22), `components.md`, `contract-summary.md` (C-06, C-09, C-10, C-17, C-21), and the answered `functional-design-questions.md` (Q1–Q3 = A).

This file is the data-shape source of truth for U5. U5 owns exactly three Domain Design entities: `Report`, `ReportSection`, and `PdfExport` (C-17). U5 reads U3 evidence/claims through the read-only `EvidenceReadPort` (C-06), consumes U4 `AuditResult`, emits events only through U1's `EventSink`, and never writes U1/U3/U4 tables.

```yaml
entities:
  Report:
    owner: U5 ReportComposer
    kind: domain
    description: One composed evidence-backed research report for a run with outcome COMPLETED or COMPLETED_WITH_LIMITATIONS.
    attributes:
      - name: report_id
        type: string
        required: true
        unique: true
        constraints:
          - Server-generated opaque identifier `rep_<hex>`; never a run capability or authorization token.
      - name: run_id
        type: reference
        required: true
        unique: true
        references: ResearchRun.run_id
        constraints:
          - Exactly one Report per run (migrations `report.run_id UNIQUE`); readable/exportable only for the authorized run.
      - name: outcome
        type: string
        required: true
        allowed_values: [COMPLETED, COMPLETED_WITH_LIMITATIONS]
        constraints:
          - Never created for STOPPED_WITH_LIMITATIONS, FAILED, rejected, or nonterminal runs (FR10/FR22).
          - COMPLETED requires >=10 distinct traceable evidence sources, non-empty claims, no unresolved findings, and no unsupported verified-classified claim.
      - name: generated_at
        type: datetime
        required: true
        constraints: ["Set once at composition; UTC; preserved on idempotent recomposition."]
      - name: limitations_notice
        type: string
        required: false
        constraints:
          - Required and set to the prominent fixed limitations notice when outcome is COMPLETED_WITH_LIMITATIONS.
          - Null/absent for COMPLETED.
    constraints:
      - Exactly four ReportSection rows are persisted atomically with the Report in one transaction.
      - Recomposing an existing run report returns the persisted Report without duplicate rows or events.
      - Deleted only through U5's ReportRepository/deleteByRun port in coordinated run deletion.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..1"
      - target: ReportSection
        direction: outgoing
        cardinality: "1 -> 4"
      - target: PdfExport
        direction: outgoing
        cardinality: "1 -> 0..*"

  ReportSection:
    owner: U5 ReportComposer
    kind: domain
    description: One of the four fixed ordered sections of a Report with its citation evidence references.
    attributes:
      - name: section_id
        type: string
        required: true
        unique: true
        constraints: ["Server-generated opaque identifier `sec_<hex>`."]
      - name: report_id
        type: reference
        required: true
        references: Report.report_id
        constraints: ["Unique (report_id, section_type); exactly four rows per report."]
      - name: section_type
        type: string
        required: true
        allowed_values: [verified_findings, estimates, assumptions, unknowns_limitations]
        constraints:
          - Fixed order: verified_findings, estimates, assumptions, unknowns_limitations.
          - Display titles fixed as Verified findings, Estimates, Assumptions, Unknowns & limitations.
      - name: content
        type: string
        required: true
        constraints:
          - Non-empty; verified_findings never contains unsupported or unverified claims.
          - unknowns_limitations discloses gaps, conflicts, worker limitations, unresolved claims/findings, and source references for collected evidence.
      - name: citation_evidence_ids
        type: array<string>
        required: true
        constraints:
          - Every ID references a run-scoped evidence record from U3/EvidenceReadPort.
          - Deduplicated compact citation references; across the four sections >=10 distinct traceable sources are referenced.
    constraints:
      - Exactly four required section types per report, enforced by ReportRepository.create_report and DB uniqueness.
      - Deleted only through U5's ReportRepository/deleteByRun port after PdfExport rows.
    relationships:
      - target: Report
        direction: incoming
        cardinality: "1 -> 0..*"
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"

  PdfExport:
    owner: U5 PdfExportAdapter
    kind: domain
    description: One PDF export attempt/lifecycle record for an eligible Report.
    attributes:
      - name: export_id
        type: string
        required: true
        unique: true
        constraints: ["Server-generated opaque identifier `pdf_<20-digit time_ns>_<hex>` (opaque `pdf_<hex>`-prefixed); ordering/identity only."]
      - name: report_id
        type: reference
        required: true
        references: Report.report_id
        constraints:
          - Export exists only for COMPLETED or COMPLETED_WITH_LIMITATIONS reports; report must belong to the authorized run.
      - name: filename
        type: string
        required: true
        constraints: ["Safe attachment filename without path separators; default `sbdc-research-report.pdf`."]
      - name: status
        type: string
        required: true
        allowed_values: [pending, in_progress, succeeded, failed]
        constraints:
          - Persisted pending -> in_progress before calling the renderer; succeeded only after valid application/pdf output; failed on any renderer/HTTP/output failure; never false success.
      - name: generated_at
        type: datetime
        required: true
        constraints: ["UTC timestamp updated on lifecycle status change."]
    constraints:
      - PdfExport rows are never created for stopped, failed, rejected, or nonterminal runs.
      - Deleted only through U5's ReportRepository/deleteByRun port before sections/report.
    relationships:
      - target: Report
        direction: incoming
        cardinality: "1 -> 0..*"
```
