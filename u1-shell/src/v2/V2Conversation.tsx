// S3-S13 conversation states: planning, plan approval/rejection, streaming
// research with stable tool cards, evidence/citations, Auditor bounded rework,
// reconnect/provider/blocked banners, four-section report, and stopped/failed
// read-only evidence. Text is rendered through React text nodes only (no HTML
// injection); external links are restricted to http(s).
import type { RefObject } from "react";
import { EVENT_TYPES, SECTION_TITLES } from "./contracts";
import type { RunView, ToolCard } from "./ResearchDeskReducer";
import { StatusPill } from "./V2Shell";
import { safeExternalUrl } from "./focus";

const TOOL_STATUS_LABEL: Record<ToolCard["status"], string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  error: "Error",
};

function toolStatusIcon(status: ToolCard["status"]): string {
  return status === "completed" ? "✓" : status === "error" ? "✕" : status === "running" ? "◌" : "○";
}

function EvidenceList({
  items,
  unresolvedGaps,
  readOnly,
}: {
  items: RunView["evidence"];
  unresolvedGaps?: string[];
  readOnly?: boolean;
}): React.ReactElement {
  return (
    <div className="v2-evidence" data-testid={readOnly ? "read-only-evidence" : "evidence-list"}>
      {readOnly && <h3>Collected evidence (read-only)</h3>}
      {unresolvedGaps && unresolvedGaps.length > 0 && (
        <div className="v2-gaps" data-testid="unresolved-gaps">
          <h4>Unresolved evidence gaps</h4>
          <ul>
            {unresolvedGaps.map((gap, i) => (
              <li key={`gap-${i}`}>{gap}</li>
            ))}
          </ul>
        </div>
      )}
      {items.length === 0 ? (
        <p className="v2-muted" data-testid="no-evidence">
          No collected evidence was retained for this run.
        </p>
      ) : (
        <ol className="v2-evidence-list">
          {items.map((item, index) => {
            const safeUrl = safeExternalUrl(item.source_url);
            return (
              <li key={item.evidence_id} id={`v2-evidence-${item.evidence_id}`} data-testid={`evidence-${item.evidence_id}`}>
                <div className="v2-evidence-head">
                  <strong>{item.source_title}</strong>
                  {safeUrl ? (
                    <a
                      href={safeUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`Source ${index + 1}: ${item.source_title} (opens in a new tab)`}
                    >
                      {item.source_title}
                    </a>
                  ) : (
                    <span className="v2-muted" data-testid="unsafe-source-url">
                      Source link unavailable
                    </span>
                  )}
                </div>
                <p className="v2-evidence-meta">
                  Retrieved {item.retrieved_at}
                  {item.conflict_status && item.conflict_status !== "none" && (
                    <span className="v2-conflict" data-testid="evidence-conflict">
                      {" "}
                      · Conflict: {item.conflict_status}
                    </span>
                  )}
                </p>
                <p className="v2-excerpt" data-testid="evidence-excerpt">
                  “{item.excerpt}”
                </p>
                <details className="v2-details">
                  <summary>Full raw excerpt and technical metadata (collapsed by default)</summary>
                  <p>{item.raw_excerpt ?? item.excerpt}</p>
                  <p className="v2-mono">{safeUrl ?? "Unavailable source URL"}</p>
                  {item.metadata && <pre className="v2-mono">{JSON.stringify(item.metadata, null, 2)}</pre>}
                </details>
              </li>
            );
          })}
        </ol>
      )}
      {readOnly && <p className="v2-muted">Read-only evidence view. No report or PDF was generated.</p>}
    </div>
  );
}

function PlanBlock({
  run,
  onApprove,
  onReject,
  pending,
}: {
  run: RunView;
  onApprove(): void;
  onReject(): void;
  pending: string | null;
}): React.ReactElement | null {
  if (!run.plan) return null;
  const rejected = run.lifecycleState === "rejected" || run.approval?.decision === "rejected";
  const awaiting = run.lifecycleState === "awaiting_approval" && run.plan.status === "awaiting_approval";
  const tasks = run.plan.tasks.slice().sort((a, b) => a.sequence - b.sequence);
  if (rejected) {
    return (
      <section className="v2-plan v2-plan-rejected" data-testid="plan-rejected" aria-label="Rejected research plan">
        <div className="v2-turn-head">
          <StatusPill label="Rejected" tone="danger" testId="plan-status" />
        </div>
        <p>Plan rejected. Nothing was researched.</p>
        <ol className="v2-plan-tasks">
          {tasks.map((t) => (
            <li key={t.plan_task_id}>
              <strong>{t.title}</strong> — {t.description}
            </li>
          ))}
        </ol>
        <div className="v2-actions">
          <button type="button" className="v2-button" data-testid="new-research" onClick={() => onApprove()}>
            New research
          </button>
        </div>
      </section>
    );
  }
  if (!awaiting) return null;
  return (
    <section className="v2-plan" data-testid="plan-approval" aria-labelledby="v2-plan-heading">
      <div className="v2-turn-head">
        <StatusPill label="Plan awaiting approval" tone="active" testId="plan-status" />
      </div>
      <h2 id="v2-plan-heading">Here's the research plan I'd run for this idea.</h2>
      <p>Nothing has been researched yet. Your approval starts the investigation.</p>
      <ol className="v2-plan-tasks">
        {tasks.map((t) => (
          <li key={t.plan_task_id} data-testid={`plan-task-${t.plan_task_id}`}>
            <strong>{t.title}</strong> — {t.description}
            <span className="v2-capability-tag">
              {t.capability === "market_intelligence" ? "Market Intelligence" : "Competitor Intelligence"}
            </span>
          </li>
        ))}
      </ol>
      <p className="v2-muted">
        Tasks are generated for this idea — not a fixed template. Optional P1 areas are not automatic
        tasks.
      </p>
      <div className="v2-actions">
        <button
          type="button"
          className="v2-button v2-button-primary"
          data-testid="approve-plan"
          disabled={pending !== null}
          onClick={onApprove}
        >
          {pending === "approve" ? "Approving…" : "Approve plan"}
        </button>
        <button
          type="button"
          className="v2-button"
          data-testid="reject-plan"
          disabled={pending !== null}
          onClick={onReject}
        >
          Reject plan / Revise idea
        </button>
      </div>
      <p className="v2-muted">Research cannot start until you approve this plan.</p>
    </section>
  );
}

function ToolCards({ tools, onRetry }: { tools: ToolCard[]; onRetry(): void }): React.ReactElement | null {
  if (tools.length === 0) return null;
  return (
    <section className="v2-tools" aria-label="Tool activity" data-testid="tool-cards">
      {tools.map((tool) => (
        <article
          key={tool.invocationId}
          className="v2-tool-card"
          data-testid={`tool-card-${tool.invocationId}`}
          aria-label={`${tool.toolName} tool activity`}
        >
          <div className="v2-tool-head">
            <h3>{tool.toolName}</h3>
            <span
              className={`v2-tool-status v2-tool-${tool.status}`}
              data-testid={`tool-status-${tool.invocationId}`}
            >
              <span aria-hidden="true">{toolStatusIcon(tool.status)}</span> {TOOL_STATUS_LABEL[tool.status]}
            </span>
          </div>
          {tool.summary && <p>{tool.summary}</p>}
          {tool.output && (
            <pre className="v2-tool-output" data-testid={`tool-output-${tool.invocationId}`}>
              {tool.output}
            </pre>
          )}
          {tool.error && (
            <p className="v2-alert v2-alert-error" role="status" data-testid={`tool-error-${tool.invocationId}`}>
              <span aria-hidden="true">⚠ </span>
              {tool.error.message}
            </p>
          )}
          {tool.error?.retryable && (
            <button
              type="button"
              className="v2-button"
              data-testid={`tool-retry-${tool.invocationId}`}
              aria-label={`Retry ${tool.toolName} after error`}
              onClick={onRetry}
            >
              Retry
            </button>
          )}
          <details className="v2-details">
            <summary>Full technical execution details (collapsed by default)</summary>
            <p>
              Invocation {tool.invocationId} · {tool.toolName} · {TOOL_STATUS_LABEL[tool.status]}
            </p>
            {tool.output && <pre className="v2-mono">{tool.output}</pre>}
            {tool.error && (
              <p className="v2-mono">
                {tool.error.code} · {tool.error.message}
                {tool.error.retryable ? " · retryable" : ""}
              </p>
            )}
          </details>
        </article>
      ))}
    </section>
  );
}

function AuditorBlock({ run }: { run: RunView }): React.ReactElement | null {
  if (!run.auditor) return null;
  const a = run.auditor;
  const findings = run.auditorFindings.length > 0 ? run.auditorFindings : a.findings ?? [];
  const heading =
    a.state === "rework"
      ? `Auditor checking · Rework cycle ${Math.max(1, a.cycle)} of 2`
      : a.state === "checking"
        ? "Auditor checking"
        : a.state === "resolved"
          ? "Auditor checking complete"
          : "Auditor stopped";
  return (
    <section className="v2-auditor" data-testid="auditor-block" aria-label="Evidence Auditor">
      <div className="v2-turn-head">
        <StatusPill
          label={a.state === "rework" ? `Rework cycle ${a.cycle} of ${a.max_cycles}` : heading}
          tone={a.state === "resolved" ? "success" : a.state === "stopped" ? "warn" : "active"}
          testId="auditor-status"
        />
      </div>
      <h3>{heading}</h3>
      {a.state === "checking" && <p>Evidence Auditor is checking claims.</p>}
      {a.state === "rework" && (
        <p>I found claims that need stronger evidence before they can be reported as verified.</p>
      )}
      {a.state === "resolved" && <p>Auditor found no unresolved unsupported claims.</p>}
      {a.state === "stopped" && <p>Auditor could not continue responsibly within the bounded rework limit.</p>}
      {findings.length > 0 && (
        <ul className="v2-finding-list" data-testid="auditor-findings">
          {findings.map((f) => (
            <li key={f.finding_id}>
              <strong>{f.issue_type}</strong> — claim {f.claim_id}: needs {f.required_evidence}
            </li>
          ))}
        </ul>
      )}
      {a.state === "rework" && (
        <p className="v2-muted">
          I've sent this back for bounded rework. Maximum two rework cycles; if still unsupported after
          two cycles, it becomes an estimate, assumption, or unknown — or the run stops with explicit
          limitations.
        </p>
      )}
      {a.summary && <p data-testid="auditor-summary">{a.summary}</p>}
      <details className="v2-details">
        <summary>Auditor reasoning details (collapsed by default)</summary>
        <p>Cycle {a.cycle} of {a.max_cycles} · state {a.state}</p>
        {findings.map((f) => (
          <p key={`detail-${f.finding_id}`}>
            {f.finding_id}: {f.issue_type} — {f.required_evidence}
          </p>
        ))}
      </details>
    </section>
  );
}

function ReportViewBlock({
  run,
  onExportPdf,
  onNewResearch,
  pdfPending,
  pdfError,
  pdfSuccess,
  outcomeHeadingRef,
}: {
  run: RunView;
  onExportPdf(): void;
  onNewResearch(): void;
  pdfPending: boolean;
  pdfError: string | null;
  pdfSuccess: string | null;
  outcomeHeadingRef: RefObject<HTMLHeadingElement>;
}): React.ReactElement {
  const report = run.report;
  const limited = run.lifecycleState === "completed_with_limitations" || run.outcome === "COMPLETED_WITH_LIMITATIONS";
  const heading = limited ? "Completed with limitations" : "Completed";
  const canExport = (run.reportId !== null || report !== null) && run.pdfExportEligible;
  const evidenceById = new Map(run.evidence.map((e, i) => [e.evidence_id, { e, index: i }]));
  return (
    <section className="v2-report" data-testid="report-view" aria-labelledby="v2-report-heading">
      <div className="v2-turn-head">
        <StatusPill label={heading} tone={limited ? "warn" : "success"} testId="outcome-status" />
      </div>
      <h2 id="v2-report-heading" ref={outcomeHeadingRef} tabIndex={-1} data-testid="outcome-heading">
        {limited ? "Completed with limitations" : "Completed"}
      </h2>
      <p className="v2-outcome-line" data-testid="outcome-line">
        Outcome: {limited ? "COMPLETED WITH LIMITATIONS" : "COMPLETED"}
      </p>
      {limited && (
        <>
          <p>
            The report was produced with unresolved claims clearly classified as estimates,
            assumptions, or unknowns. Unresolved items remain disclosed below and in the report.
          </p>
          <div className="v2-limitations-notice" role="note" data-testid="limitations-notice">
            <strong>
              <span aria-hidden="true">⚠ </span> Limitations notice
            </strong>
            <p>
              {run.limitationsNotice ??
                report?.limitations_notice ??
                "Some sources were blocked, unavailable, or insufficient; unresolved gaps are disclosed in Unknowns & limitations."}
            </p>
          </div>
        </>
      )}
      <p>Here's the evidence-backed report. Verified findings, estimates, assumptions, and unknowns are kept separate.</p>

      {report ? (
        <div className="v2-report-sections">
          {report.sections.map((section) => (
            <section
              key={section.section_id}
              className="v2-report-section"
              data-testid={`report-section-${section.section_type}`}
            >
              <h3>{SECTION_TITLES[section.section_type]}</h3>
              <p className="v2-report-content">{section.content}</p>
              {section.citation_evidence_ids.length > 0 && (
                <div className="v2-citations" aria-label={`Citations for ${SECTION_TITLES[section.section_type]}`}>
                  {section.citation_evidence_ids.map((id) => {
                    const found = evidenceById.get(id);
                    const sourceTitle = found ? found.e.source_title : `evidence record ${id}`;
                    const number = found ? found.index + 1 : id;
                    return (
                      <a
                        key={id}
                        className="v2-citation"
                        href={`#v2-evidence-${id}`}
                        data-testid={`citation-${section.section_id}-${id}`}
                        aria-label={`Citation for ${SECTION_TITLES[section.section_type]}: Source ${number}: ${sourceTitle}`}
                      >
                        [{number}]
                      </a>
                    );
                  })}
                </div>
              )}
            </section>
          ))}
        </div>
      ) : (
        <p className="v2-muted" data-testid="report-loading">
          Loading the completed report…
        </p>
      )}

      <details className="v2-details" data-testid="report-evidence-details">
        <summary>Evidence references / sources (expandable with URL, retrieval date, excerpt)</summary>
        <EvidenceList items={run.evidence} />
      </details>
      <details className="v2-details">
        <summary>Technical source metadata (collapsed by default)</summary>
        <p>Report {report?.report_id ?? run.reportId ?? ""} generated {report?.generated_at ?? ""}</p>
        {run.completionDurationMs !== null && <p>Completion duration: {run.completionDurationMs} ms</p>}
      </details>

      {pdfError && (
        <p className="v2-alert v2-alert-error" role="alert" data-testid="pdf-error">
          <span aria-hidden="true">⚠ </span>
          {pdfError}
        </p>
      )}
      {pdfSuccess && (
        <p className="v2-alert v2-alert-success" role="status" data-testid="pdf-success">
          <span aria-hidden="true">✓ </span>
          {pdfSuccess}
        </p>
      )}
      <div className="v2-actions">
        {canExport && (
          <button
            type="button"
            className="v2-button v2-button-primary"
            data-testid="export-pdf"
            disabled={pdfPending}
            onClick={onExportPdf}
          >
            {pdfPending ? "Preparing PDF…" : "Export PDF"}
          </button>
        )}
        <button type="button" className="v2-button" data-testid="new-research" onClick={onNewResearch}>
          New research
        </button>
      </div>
    </section>
  );
}

function StoppedOutcome({
  run,
  onReviewEvidence,
  onNewResearch,
  outcomeHeadingRef,
}: {
  run: RunView;
  onReviewEvidence(): void;
  onNewResearch(): void;
  outcomeHeadingRef: RefObject<HTMLHeadingElement>;
}): React.ReactElement {
  return (
    <section className="v2-outcome v2-outcome-stopped" data-testid="outcome-stopped" aria-labelledby="v2-stopped-heading">
      <div className="v2-turn-head">
        <StatusPill label="Stopped with limitations" tone="warn" testId="outcome-status" />
      </div>
      <h2 id="v2-stopped-heading" ref={outcomeHeadingRef} tabIndex={-1} data-testid="outcome-heading">
        Stopped with limitations
      </h2>
      <p className="v2-outcome-line" data-testid="outcome-line">
        Outcome: STOPPED WITH LIMITATIONS
      </p>
      <p data-testid="stopped-reason">
        The research run stopped because {run.reasonMessage ?? "usable evidence was insufficient for a defensible report"}.
      </p>
      {run.unresolvedGaps.length > 0 && (
        <div className="v2-gaps">
          <h3>Unresolved evidence gaps</h3>
          <ul>
            {run.unresolvedGaps.map((gap, i) => (
              <li key={`stopped-gap-${i}`}>{gap}</li>
            ))}
          </ul>
        </div>
      )}
      <p className="v2-muted">No final report or PDF export is produced.</p>
      <div className="v2-actions">
        <button
          type="button"
          className="v2-button"
          data-testid="review-evidence"
          onClick={onReviewEvidence}
        >
          Review collected evidence
        </button>
        <button type="button" className="v2-button" data-testid="new-research" onClick={onNewResearch}>
          New research
        </button>
      </div>
    </section>
  );
}

function FailedOutcome({
  run,
  onReviewEvidence,
  onNewResearch,
  outcomeHeadingRef,
}: {
  run: RunView;
  onReviewEvidence(): void;
  onNewResearch(): void;
  outcomeHeadingRef: RefObject<HTMLHeadingElement>;
}): React.ReactElement {
  return (
    <section className="v2-outcome v2-outcome-failed" data-testid="outcome-failed" aria-labelledby="v2-failed-heading">
      <div className="v2-turn-head">
        <StatusPill label="Failed" tone="danger" testId="outcome-status" />
      </div>
      <h2 id="v2-failed-heading" ref={outcomeHeadingRef} tabIndex={-1} data-testid="outcome-heading">
        Failed
      </h2>
      <p className="v2-outcome-line" data-testid="outcome-line">
        Outcome: FAILED
      </p>
      <p data-testid="failed-reason">
        {run.reasonMessage ?? "The research run could not continue because of a technical failure."}
      </p>
      <p className="v2-muted">No report or PDF export was generated.</p>
      <div className="v2-actions">
        {run.evidence.length > 0 && (
          <button type="button" className="v2-button" data-testid="review-evidence" onClick={onReviewEvidence}>
            Review collected evidence
          </button>
        )}
        <button type="button" className="v2-button" data-testid="new-research" onClick={onNewResearch}>
          New research
        </button>
      </div>
    </section>
  );
}

export function V2Conversation({
  run,
  pending,
  pdfPending,
  pdfError,
  pdfSuccess,
  outcomeHeadingRef,
  onApprove,
  onReject,
  onRetryPlanning,
  onResume,
  onNewResearch,
  onReviewEvidence,
  onExportPdf,
}: {
  run: RunView;
  pending: string | null;
  pdfPending: boolean;
  pdfError: string | null;
  pdfSuccess: string | null;
  outcomeHeadingRef: RefObject<HTMLHeadingElement>;
  onApprove(): void;
  onReject(): void;
  onRetryPlanning(): void;
  onResume(): void;
  onNewResearch(): void;
  onReviewEvidence(): void;
  onExportPdf(): void;
}): React.ReactElement {
  const planFailed = run.lifecycleState === "failed" && (run.failure?.code === "plan_failed" || run.failure?.retryAllowed === true);
  const isCompleted = run.lifecycleState === "completed" || run.lifecycleState === "completed_with_limitations";
  const isStopped = run.lifecycleState === "stopped_with_limitations";
  const isFailed = run.lifecycleState === "failed" && !planFailed;
  const isRejected = run.lifecycleState === "rejected";
  const planningActive =
    !run.terminal &&
    !run.plan &&
    (run.lifecycleState === "submitted" || run.lifecycleState === "planning");
  const streamingVisible =
    run.messages.length > 0 ||
    run.activity.length > 0 ||
    run.tools.length > 0 ||
    run.evidence.length > 0 ||
    run.auditor !== null ||
    run.reportDrafts.length > 0 ||
    run.lifecycleState === "executing" ||
    run.lifecycleState === "auditing" ||
    run.lifecycleState === "reworking";

  return (
    <div className="v2-conversation" data-testid="conversation-turn">
      <div className="v2-turn-head">
        <StatusPill
          label={run.reconnecting && !run.terminal ? "Reconnecting" : run.conversationStatus}
          tone={
            isCompleted ? (run.lifecycleState === "completed" ? "success" : "warn")
              : isStopped ? "warn"
                : isFailed || isRejected ? "danger"
                  : "active"
          }
          testId="turn-status"
        />
      </div>

      <div className="v2-user-bubble" data-testid="user-prompt">
        <p className="v2-user-idea">{run.inputs.idea}</p>
        <div className="v2-meta-chips">
          {run.inputs.place && <span className="v2-meta-chip">Place: {run.inputs.place}</span>}
          {run.inputs.objectives && (
            <span className="v2-meta-chip">Objectives: {run.inputs.objectives}</span>
          )}
          {run.inputs.constraints && (
            <span className="v2-meta-chip">Constraints: {run.inputs.constraints}</span>
          )}
        </div>
      </div>

      {planningActive && (
        <section className="v2-planning" data-testid="planning-loading" aria-label="Building your research plan">
          <h2>Building your research plan</h2>
          <p>Let's understand this opportunity first.</p>
          <p>I'm identifying the relevant research areas before creating your research plan.</p>
          <ul className="v2-steps">
            <li>
              <span aria-hidden="true">✓</span> Understanding your business idea — objectives,
              constraints and place captured
            </li>
            <li>
              <span aria-hidden="true">✓</span> Identifying relevant market research
            </li>
            <li>
              <span aria-hidden="true">◌</span> Preparing research plan ...
            </li>
          </ul>
          <p className="v2-muted">The research plan will appear here for your approval before execution.</p>
          <details className="v2-details">
            <summary>Detailed planning log (collapsed by default)</summary>
            {run.activity.length === 0 ? (
              <p>Planning has started.</p>
            ) : (
              run.activity.map((a, i) => (
                <p key={`plan-log-${i}`}>
                  {a.stage}: {a.summary}
                </p>
              ))
            )}
          </details>
        </section>
      )}

      {planFailed && (
        <div className="v2-alert v2-alert-error" role="alert" data-testid="plan-failed">
          <h2>Could not generate a research plan - provider unavailable.</h2>
          <p>{run.failure?.message ?? "Your inputs are preserved. Try again to create a new linked planning attempt."}</p>
          <p className="v2-muted">No approval card or research work was created for this failed attempt.</p>
          <button
            type="button"
            className="v2-button v2-button-primary"
            data-testid="plan-retry"
            disabled={pending !== null}
            onClick={onRetryPlanning}
          >
            {pending === "retry" ? "Retrying…" : "Try again"}
          </button>
        </div>
      )}

      <PlanBlock
        run={run}
        pending={pending}
        onApprove={run.lifecycleState === "rejected" ? onNewResearch : onApprove}
        onReject={onReject}
      />

      {run.reconnecting && !run.terminal && (
        <div className="v2-banner v2-banner-warn" role="status" data-testid="reconnect-banner">
          <p>
            <span aria-hidden="true">⚠ </span>
            Connection lost. Reconnecting to your research run… No duplicate run will be created.
          </p>
          <button type="button" className="v2-button" data-testid="resume-research" onClick={onResume}>
            Resume research
          </button>
        </div>
      )}

      {run.providerPaused && !run.terminal && (
        <div className="v2-alert v2-alert-error" role="alert" data-testid="provider-error">
          <p>
            <span aria-hidden="true">⚠ </span>
            Research paused - could not reach the AI provider.
          </p>
          <p className="v2-muted">Your idea, collected evidence, and partial output are preserved.</p>
          <button type="button" className="v2-button" data-testid="provider-retry" onClick={onResume}>
            Try again
          </button>
        </div>
      )}

      {run.blockedSources > 0 && (
        <p className="v2-limitation-line" role="status" data-testid="blocked-sources">
          <span aria-hidden="true">⚠ </span>
          {run.blockedSources} source{run.blockedSources === 1 ? "" : "s"} unavailable - reported as
          limitations.
        </p>
      )}

      {streamingVisible && !isCompleted && !isStopped && !isFailed && (
        <section className="v2-research" data-testid="research-stream" aria-label="Research activity">
          {(run.lifecycleState === "executing" || run.approval?.decision === "approved") && (
            <p className="v2-lead">
              Plan approved. I'll start with market demand and competitor evidence, then have the
              Auditor challenge anything unsupported.
            </p>
          )}
          {run.activity.length > 0 && (
            <ul className="v2-activity-list" data-testid="research-activity">
              {run.activity.map((a, i) => (
                <li key={`activity-${i}`}>
                  <span aria-hidden="true">
                    {a.status === "completed" ? "✓" : a.status === "error" ? "✕" : a.status === "queued" ? "○" : "◌"}
                  </span>{" "}
                  <strong>{a.stage}</strong> — {a.summary}
                  {a.status ? ` [${a.status}]` : ""}
                </li>
              ))}
            </ul>
          )}
          <details className="v2-details">
            <summary>Detailed research logs (collapsed by default)</summary>
            {run.activity.length === 0 ? (
              <p>No detailed logs yet.</p>
            ) : (
              run.activity.map((a, i) => (
                <p key={`detail-activity-${i}`}>
                  {a.stage} · {a.status ?? "running"} · {a.summary}
                </p>
              ))
            )}
          </details>

          <ToolCards tools={run.tools} onRetry={onResume} />
          <AuditorBlock run={run} />

          {run.messages.map((m) => (
            <p key={m.messageId} className="v2-assistant-message" data-testid="assistant-message">
              {m.text}
              {!m.done && <span className="v2-typing" aria-hidden="true">▍</span>}
            </p>
          ))}

          {run.reportDrafts.length > 0 && (
            <section className="v2-report-draft" data-testid="report-draft" aria-label="Report draft">
              {run.reportDrafts.map((d) => (
                <div key={d.sectionId}>
                  <h3>{SECTION_TITLES[d.sectionType]}</h3>
                  <p>{d.content}</p>
                </div>
              ))}
            </section>
          )}

          {run.evidence.length > 0 && (
            <section className="v2-evidence-sources" aria-label="Evidence sources" data-testid="evidence-sources">
              <h3>Evidence sources</h3>
              <EvidenceList items={run.evidence} />
            </section>
          )}
        </section>
      )}

      {isCompleted && (
        <ReportViewBlock
          run={run}
          onExportPdf={onExportPdf}
          onNewResearch={onNewResearch}
          pdfPending={pdfPending}
          pdfError={pdfError}
          pdfSuccess={pdfSuccess}
          outcomeHeadingRef={outcomeHeadingRef}
        />
      )}

      {isStopped && (
        <StoppedOutcome
          run={run}
          onReviewEvidence={onReviewEvidence}
          onNewResearch={onNewResearch}
          outcomeHeadingRef={outcomeHeadingRef}
        />
      )}

      {isFailed && (
        <FailedOutcome
          run={run}
          onReviewEvidence={onReviewEvidence}
          onNewResearch={onNewResearch}
          outcomeHeadingRef={outcomeHeadingRef}
        />
      )}

      {(isStopped || isFailed || run.evidenceViewed) && run.evidenceViewed && (
        <section className="v2-read-only-evidence" aria-label="Collected evidence (read-only)">
          {run.evidenceError && (
            <p className="v2-alert v2-alert-error" role="alert" data-testid="evidence-error">
              <span aria-hidden="true">⚠ </span>
              {run.evidenceError}
            </p>
          )}
          <EvidenceList items={run.evidence} unresolvedGaps={run.unresolvedGaps} readOnly />
        </section>
      )}
    </div>
  );
}

// Keep a tiny ordering export used by tests of state-event coverage.
export const V2_EVENT_TYPES_IN_ORDER = EVENT_TYPES;
