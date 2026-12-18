# UI Client Entities — u6-research-desk-ui

Grounded in `unit-of-work.md`, `requirements.md`, `components.md`, `contract-summary.md` (C-01/S-01, C-01/S-02), and answered `functional-design-questions.md`. Describes the UI client-side view/state entities consumed by `ResearchDeskUI`; server-owned Domain Design entities remain owned by U1–U5 and are never mutated directly by the UI. This companion file is descriptive for the `ui` kind; `functional-spec.md` and `frontend-components.md` are the authoritative UI design files.

```yaml
entities:
  DeskState:
    description: Root client view state owned by ResearchDeskReducer.
    attributes:
      - name: view
        type: enum[new, conversation]
      - name: run
        type: RunView | null
      - name: composer
        type: object{idea, objectives, constraints, place}
      - name: fieldErrors
        type: object{idea?, objectives?, constraints?, place?}
      - name: placePrompt
        type: boolean
      - name: submitting
        type: boolean
      - name: commandPending
        type: enum[approve, reject, retry, resume, evidence] | null
      - name: actionError
        type: ActionError | null
      - name: privacyOpen
        type: boolean
      - name: history
        type: HistoryEntry[]
      - name: drawerOpen
        type: boolean
      - name: deleteTarget
        type: HistoryEntry | null
      - name: pdfPending
        type: boolean
      - name: pdfError
        type: string | null
      - name: pdfSuccess
        type: string | null
      - name: live
        type: string
  RunView:
    description: Client projection of one run; capability is held only for Authorization headers and never rendered.
    attributes:
      - name: capability
        type: string
        constraints: ["Secret bearer capability; never rendered/logged/URL-placed"]
      - name: label
        type: string
        constraints: ["Idea summary only, max 60 chars"]
      - name: lifecycleState
        type: LifecycleState
      - name: historyStatus
        type: HistoryStatus
      - name: conversationStatus
        type: ConversationStatus
      - name: inputs
        type: object{idea, objectives?, constraints?, place?}
      - name: plan
        type: PlanView | null
      - name: approval
        type: ApprovalView | null
      - name: failure
        type: object{code?, message, retryAllowed} | null
      - name: outcome
        type: Outcome | null
      - name: limitationsNotice
        type: string | null
      - name: report
        type: ReportView | null
      - name: reportDrafts
        type: DraftSection[]
      - name: evidence
        type: EvidenceItem[]
      - name: unresolvedGaps
        type: string[]
      - name: tools
        type: ToolCard[]
      - name: activity
        type: ActivityItem[]
      - name: messages
        type: MessageView[]
      - name: auditor
        type: AuditorView | null
      - name: auditorFindings
        type: AuditorFinding[]
      - name: blockedSources
        type: number
      - name: providerPaused
        type: boolean
      - name: reconnecting
        type: boolean
      - name: streamExhausted
        type: boolean
      - name: terminal
        type: boolean
      - name: reportId
        type: string | null
      - name: pdfExportEligible
        type: boolean
      - name: reportAvailable
        type: boolean
      - name: completionDurationMs
        type: number | null
  ToolCard:
    description: Inline tool activity card updated in place by stable invocation_id.
    attributes:
      - name: invocationId
        type: string
        required: true
      - name: toolName
        type: string
      - name: status
        type: enum[queued, running, completed, error]
      - name: summary
        type: string
      - name: output
        type: string
      - name: error
        type: object{code, message, retryable} | null
  EvidenceItem:
    description: Evidence record displayed with source link, retrieval date, excerpt and collapsed raw metadata; mirrors U3 EvidencePayload/EvidenceItem contract read-only.
    attributes:
      - name: evidence_id
        type: string
      - name: source_url
        type: string
        constraints: ["Render as link only when http(s)"]
      - name: source_title
        type: string
      - name: retrieved_at
        type: string
      - name: excerpt
        type: string
      - name: raw_excerpt
        type: string | null
      - name: metadata
        type: object | null
      - name: conflict_status
        type: string
  HistoryEntry:
    description: Same-origin local history index entry (capability storage exception).
    attributes:
      - name: capability
        type: string
        constraints: ["Actual opaque bearer capability; stored only in same-origin localStorage for owner reopen/reconcile; never rendered"]
      - name: label
        type: string
      - name: status
        type: enum[Planning, Awaiting approval, In progress, Completed, Completed with limitations, Stopped with limitations, Rejected, Failed]
      - name: createdAt
        type: string
      - name: updatedAt
        type: string
      - name: retryAllowed
        type: boolean
        required: false
```

## Relationships

- `DeskState` has at most one active `RunView` (one active run per conversation); `history` holds up to many terminal/pending `HistoryEntry` records.
- `RunView.tools` is a map/list keyed by stable `invocationId`; `RunView.evidence` keyed by `evidence_id`; `RunView.reportDrafts` keyed by `sectionId`; `RunView.messages` keyed by `messageId`.
- `HistoryEntry.capability` equals `RunView.capability` only for correlation; `HistoryIndex` stores a whitelisted subset and removes an entry only after HTTP 200 from `POST /runs/delete`.
- `ReportView` contains exactly four `ReportSection` entries (`verified_findings`, `estimates`, `assumptions`, `unknowns_limitations`) with `citation_evidence_ids` referencing `EvidenceItem.evidence_id`.
