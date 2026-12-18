import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import ResearchDeskUI from "../../src/v2/ResearchDeskUI";
import { HISTORY_KEY, HistoryIndex, type HistoryEntry } from "../../src/v2/HistoryIndex";
import { PRIVACY_ACK_KEY } from "../../src/v2/privacy";
import { THEME_KEY } from "../../src/v2/theme";

const CAP = "cap_abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG";
const CAP2 = "cap_second_new_run_abcdefghijklmnopqrstuvwxyz0123";
const encoder = new TextEncoder();

interface StreamMock {
  response: Response;
  emit(event: Record<string, unknown>, id?: string): void;
  pushRaw(text: string): void;
  close(): void;
}

function makeStream(): StreamMock {
  let ctrl!: ReadableStreamDefaultController<Uint8Array>;
  const stream = new ReadableStream<Uint8Array>({
    start(c) {
      ctrl = c;
    },
  });
  return {
    response: new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } }),
    emit(event, id) {
      const frame = `${id ? `id: ${id}\n` : ""}event: ${String(event.event_type)}\ndata: ${JSON.stringify(event)}\n\n`;
      try {
        ctrl.enqueue(encoder.encode(frame));
      } catch {
        /* stream aborted */
      }
    },
    pushRaw(text) {
      try {
        ctrl.enqueue(encoder.encode(text));
      } catch {
        /* stream aborted */
      }
    },
    close() {
      try {
        ctrl.close();
      } catch {
        /* already closed */
      }
    },
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

const REPORT = {
  report_id: "rep_1",
  outcome: "COMPLETED",
  generated_at: "2026-12-17T00:00:00Z",
  sections: [
    { section_id: "s1", section_type: "verified_findings", content: "Verified demand exists.", citation_evidence_ids: ["ev1"] },
    { section_id: "s2", section_type: "estimates", content: "Estimate margin 20%.", citation_evidence_ids: [] },
    { section_id: "s3", section_type: "assumptions", content: "Assumes local footfall.", citation_evidence_ids: [] },
    { section_id: "s4", section_type: "unknowns_limitations", content: "Unknown peak-hour demand.", citation_evidence_ids: ["ev1"] },
  ],
};

const EVIDENCE = {
  items: [
    {
      evidence_id: "ev1",
      source_url: "https://example.org/market-report",
      source_title: "Market report",
      retrieved_at: "2026-12-16T00:00:00Z",
      excerpt: "Demand is rising.",
      raw_excerpt: "Full raw excerpt text.",
      metadata: { page: 2 },
      conflict_status: "none",
    },
  ],
  unresolved_gaps: ["Peak-hour demand unknown."],
};

const RUN_STATE_COMPLETED = {
  lifecycle_state: "completed",
  history_status: "Completed",
  outcome: "COMPLETED",
  inputs: { idea: "tiffin service in Mysuru", place: "Mysuru" },
  active: false,
  retry_allowed: false,
  report_available: true,
  pdf_export_eligible: true,
  created_at: "2026-12-16T00:00:00Z",
  updated_at: "2026-12-16T00:05:00Z",
  report_id: "rep_1",
};

type Route = (url: string, init: RequestInit) => Response | Promise<Response>;

interface ApiMock {
  calls: Array<{ url: string; init: RequestInit }>;
  streams: StreamMock[];
  routes: Map<string, Route>;
}

const DEFAULT_ENTRY: HistoryEntry = {
  capability: CAP,
  label: "tiffin service in Mysuru",
  status: "Planning",
  createdAt: "2026-12-17T00:00:00Z",
  updatedAt: "2026-12-17T00:00:00Z",
};

function installApi(overrides: Record<string, Route> = {}): ApiMock {
  const api: ApiMock = { calls: [], streams: [], routes: new Map(Object.entries(overrides)) };
  const handler = async (input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> => {
    const url = String(input);
    api.calls.push({ url, init });
    const path = url.split("?")[0];
    const method = (init.method ?? "GET").toUpperCase();
    const key = `${method} ${path}`;
    const route = api.routes.get(key);
    if (route) return route(url, init);
    if (key === "GET /api/v2/runs/events") {
      const s = makeStream();
      api.streams.push(s);
      return s.response;
    }
    switch (key) {
      case "POST /api/v2/runs":
        return json(
          {
            run_id: CAP,
            lifecycle_state: "planning",
            history_status: "Planning",
            created_at: "2026-12-17T00:00:00Z",
          },
          201,
        );
      case "POST /api/v2/runs/plan/approve":
        return json({
          lifecycle_state: "executing",
          history_status: "In progress",
          approval: { decision: "approved", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
        });
      case "POST /api/v2/runs/plan/reject":
        return json({
          lifecycle_state: "rejected",
          history_status: "Rejected",
          approval: { decision: "rejected", decided_at: "2026-12-17T00:00:00Z", plan_version: 1 },
        });
      case "POST /api/v2/runs/retry":
        return json(
          {
            run_id: CAP2,
            lifecycle_state: "planning",
            history_status: "Planning",
            created_at: "2026-12-17T00:01:00Z",
            retry_of_failed_attempt: true,
          },
          201,
        );
      case "POST /api/v2/runs/delete":
        return json({ status: "deleted", deleted_categories: ["run"], deleted_at: "2026-12-17T00:00:00Z" });
      case "POST /api/v2/runs/pdf-export":
        return new Response(new Blob(["%PDF-1.7"], { type: "application/pdf" }), {
          status: 200,
          headers: { "content-type": "application/pdf", "content-disposition": 'attachment; filename="sbdc-research-report.pdf"' },
        });
      case "GET /api/v2/runs/state":
        return json(RUN_STATE_COMPLETED);
      case "GET /api/v2/runs/report":
        return json(REPORT);
      case "GET /api/v2/runs/evidence":
        return json(EVIDENCE);
      default:
        return json({ error: { code: "not_found", message: "Not found", retryable: false } }, 404);
    }
  };
  globalThis.fetch = vi.fn(handler) as unknown as typeof fetch;
  return api;
}

function ev(
  sequence: number,
  event_type: string,
  payload: Record<string, unknown>,
  run_id = CAP,
): Record<string, unknown> {
  return {
    run_id,
    sequence,
    event_type,
    timestamp: "2026-12-17T00:00:00Z",
    payload,
  };
}

async function emit(stream: StreamMock, event: Record<string, unknown>, id?: string): Promise<void> {
  await act(async () => {
    stream.emit(event, id ?? `v1.${String(event.sequence)}.hmac`);
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

async function startRun(api: ApiMock, idea = "tiffin service in Mysuru"): Promise<StreamMock> {
  fireEvent.change(screen.getByTestId("idea-input"), { target: { value: idea } });
  fireEvent.click(screen.getByTestId("research-submit"));
  await waitFor(() => expect(api.streams.length).toBe(1));
  return api.streams[0];
}

function authOf(call: { url: string; init: RequestInit }): string | undefined {
  return (call.init.headers as Record<string, string> | undefined)?.Authorization;
}

beforeEach(() => {
  window.localStorage.clear();
  window.localStorage.setItem(PRIVACY_ACK_KEY, "1");
  document.documentElement.removeAttribute("data-theme");
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("V2 ResearchDeskUI S1-S17 integration", () => {
  it("S1/S2: hero, validation errors, preserved input, focus first invalid field, no run created", () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    expect(screen.getByTestId("hero")).toHaveTextContent("Let's build your next business.");
    expect(screen.getByTestId("history-empty")).toHaveTextContent("No research yet. Start with an idea above.");

    fireEvent.click(screen.getByTestId("research-submit"));
    expect(screen.getByTestId("idea-error")).toHaveTextContent("Please enter a business idea before sending.");
    expect(document.activeElement).toBe(screen.getByTestId("idea-input"));
    expect(api.calls).toHaveLength(0);
    expect(screen.getByTestId("hero")).toBeInTheDocument();

    fireEvent.change(screen.getByTestId("idea-input"), { target: { value: "tiffin service in Mysuru" } });
    fireEvent.change(screen.getByTestId("objectives-input"), { target: { value: "o".repeat(1001) } });
    fireEvent.change(screen.getByTestId("constraints-input"), { target: { value: "c".repeat(2001) } });
    fireEvent.change(screen.getByTestId("place-input"), { target: { value: "p".repeat(201) } });
    fireEvent.click(screen.getByTestId("research-submit"));
    expect(screen.getByTestId("objectives-error")).toHaveTextContent("Objectives must be 1,000 characters or fewer.");
    expect(screen.getByTestId("constraints-error")).toHaveTextContent("Constraints must be 2,000 characters or fewer.");
    expect(screen.getByTestId("place-error")).toHaveTextContent("Place must be 200 characters or fewer.");
    expect((screen.getByTestId("idea-input") as HTMLTextAreaElement).value).toBe("tiffin service in Mysuru");
    expect(api.calls).toHaveLength(0);
  });

  it("S2A: place prompt without default market, preserves inputs, uses extracted or typed place", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    fireEvent.change(screen.getByTestId("idea-input"), { target: { value: "how do I start a small business" } });
    fireEvent.change(screen.getByTestId("objectives-input"), { target: { value: "learn demand" } });
    fireEvent.click(screen.getByTestId("research-submit"));
    expect(screen.getByTestId("place-prompt")).toHaveTextContent(
      "Which place is this idea for? Add a place so no default market is assumed.",
    );
    expect(document.activeElement).toBe(screen.getByTestId("place-input"));
    expect(api.calls).toHaveLength(0);
    expect((screen.getByTestId("idea-input") as HTMLTextAreaElement).value).toBe("how do I start a small business");
    expect((screen.getByTestId("objectives-input") as HTMLTextAreaElement).value).toBe("learn demand");

    fireEvent.change(screen.getByTestId("place-input"), { target: { value: "Pune" } });
    expect(screen.queryByTestId("place-prompt")).toBeNull();
    fireEvent.click(screen.getByTestId("research-submit"));
    await waitFor(() => expect(api.streams).toHaveLength(1));
    const createCall = api.calls.find((c) => c.url === "/api/v2/runs" && c.init.method === "POST")!;
    expect(JSON.parse(String(createCall.init.body))).toMatchObject({ idea: "how do I start a small business", place: "Pune" });
  });

  it("S2A: extracts an explicit place from idea text (no default market)", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    fireEvent.change(screen.getByTestId("idea-input"), {
      target: { value: "Organic tiffin delivery for working professionals in Mysuru" },
    });
    fireEvent.click(screen.getByTestId("research-submit"));
    await waitFor(() => expect(api.streams.length).toBe(1));
    const createCall = api.calls.find((c) => c.url === "/api/v2/runs")!;
    expect(JSON.parse(String(createCall.init.body)).place).toBe("Mysuru");
  });

  it("S16: first-run privacy notice cannot be bypassed; Escape closes unacknowledged; I understand starts", async () => {
    window.localStorage.removeItem(PRIVACY_ACK_KEY);
    const api = installApi();
    render(<ResearchDeskUI />);
    fireEvent.change(screen.getByTestId("idea-input"), { target: { value: "tiffin service in Mysuru" } });
    fireEvent.click(screen.getByTestId("research-submit"));
    const notice = screen.getByTestId("privacy-notice");
    expect(notice).toHaveAttribute("role", "dialog");
    expect(notice).toHaveAttribute("aria-modal", "true");
    expect(screen.getByTestId("privacy-disclosure")).toHaveTextContent("PostgreSQL");
    expect(screen.getByTestId("privacy-disclosure")).toHaveTextContent("external AI and public-web providers");
    expect(screen.getByTestId("privacy-ack")).toHaveFocus();
    expect(api.calls).toHaveLength(0);
    expect(window.localStorage.getItem(PRIVACY_ACK_KEY)).toBeNull();
    fireEvent.keyDown(window, { key: "Tab" });
    expect(notice.contains(document.activeElement)).toBe(true);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("privacy-notice")).toBeNull();
    expect(document.activeElement).toBe(screen.getByTestId("idea-input"));
    expect(window.localStorage.getItem(PRIVACY_ACK_KEY)).toBeNull();
    expect(api.calls).toHaveLength(0);

    fireEvent.click(screen.getByTestId("research-submit"));
    expect(screen.getByTestId("privacy-notice")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("privacy-ack"));
    await waitFor(() => expect(api.streams).toHaveLength(1));
    expect(window.localStorage.getItem(PRIVACY_ACK_KEY)).toBe("1");
    expect(screen.queryByTestId("privacy-notice")).toBeNull();
  });

  it("S3: Director planning, one active run disables composer, duplicate Send creates one run", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    fireEvent.change(screen.getByTestId("idea-input"), { target: { value: "tiffin service in Mysuru" } });
    const send = screen.getByTestId("research-submit");
    fireEvent.click(send);
    fireEvent.click(send);
    await waitFor(() => expect(api.streams).toHaveLength(1));
    expect(api.calls.filter((c) => c.url === "/api/v2/runs" && c.init.method === "POST")).toHaveLength(1);
    expect(screen.queryByTestId("hero")).not.toBeInTheDocument();
    expect(screen.getByTestId("planning-loading")).toHaveTextContent("Building your research plan");
    expect(screen.getByTestId("composer-disabled-reason")).toHaveTextContent("Building your research plan…");
    expect(screen.getByTestId("idea-input")).toBeDisabled();
    expect(screen.getByTestId("research-submit")).toBeDisabled();
    expect(screen.getByTestId("conversation-status")).toHaveTextContent("Building your research plan");
    expect(screen.getByTestId("history-status")).toHaveTextContent("Planning");

    // capability stored in same-origin history index but never rendered in DOM
    expect(window.localStorage.getItem(HISTORY_KEY)).toContain(CAP);
    expect(document.body.textContent).not.toContain(CAP);
    // create request carries no capability/Auth; no capability in URL/body
    const createCall = api.calls.find((c) => c.url === "/api/v2/runs")!;
    expect(createCall.url).not.toContain(CAP);
    expect(String(createCall.init.body)).not.toContain(CAP);
    expect(authOf(createCall)).toBeUndefined();
    // SSE uses Authorization Bearer only and never URL
    const sseCall = api.calls.find((c) => c.url.startsWith("/api/v2/runs/events"))!;
    expect(authOf(sseCall)).toBe(`Bearer ${CAP}`);
    expect(sseCall.url).not.toContain(CAP);
  });

  it("S5 -> S7: plan awaiting approval, approve single-flight with Bearer + plan_version, history updates", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(
      stream,
      ev(1, "plan_ready", {
        lifecycle_state: "awaiting_approval",
        history_status: "Awaiting approval",
        plan_version: 1,
        tasks: [
          { plan_task_id: "t1", title: "Market demand", description: "Demand signals for tiffin in Mysuru", capability: "market_intelligence", sequence: 1 },
          { plan_task_id: "t2", title: "Competitor landscape", description: "Local tiffin competitors", capability: "competitor_intelligence", sequence: 2 },
        ],
      }),
    );
    expect(screen.getByTestId("plan-approval")).toHaveTextContent("Here's the research plan I'd run for this idea.");
    expect(screen.getByTestId("plan-status")).toHaveTextContent("Plan awaiting approval");
    expect(screen.getByTestId("plan-approval")).toHaveTextContent("Nothing has been researched yet.");
    expect(screen.getByTestId("plan-task-t1")).toHaveTextContent("Market demand");
    expect(screen.getByTestId("history-status")).toHaveTextContent("Awaiting approval");
    expect(screen.getByTestId("composer-disabled-reason")).toHaveTextContent(
      "Plan awaiting your approval. Approve or reject the plan to continue.",
    );

    const approve = screen.getByTestId("approve-plan");
    fireEvent.click(approve);
    fireEvent.click(approve);
    await waitFor(() =>
      expect(api.calls.filter((c) => c.url === "/api/v2/runs/plan/approve")).toHaveLength(1),
    );
    const approveCall = api.calls.find((c) => c.url === "/api/v2/runs/plan/approve")!;
    expect(authOf(approveCall)).toBe(`Bearer ${CAP}`);
    expect(String(approveCall.url)).not.toContain(CAP);
    expect((approveCall.init.headers as Record<string, string>)["Idempotency-Key"]).toBeTruthy();
    expect(JSON.parse(String(approveCall.init.body))).toEqual({ plan_version: 1 });
    await waitFor(() => expect(screen.getByTestId("turn-status")).toHaveTextContent("Researching"));
    expect(screen.getByTestId("history-status")).toHaveTextContent("In progress");
    expect(screen.queryByTestId("approve-plan")).toBeNull();

    await emit(stream, ev(2, "research_started", { lifecycle_state: "executing", history_status: "In progress" }));
    expect(screen.getByTestId("research-stream")).toHaveTextContent("Plan approved.");
  });

  it("S5/S6: reject plan with Bearer, focus returns to composer, Rejected never Completed, no research starts", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(
      stream,
      ev(1, "plan_ready", {
        lifecycle_state: "awaiting_approval",
        history_status: "Awaiting approval",
        plan_version: 1,
        tasks: [{ plan_task_id: "t1", title: "Market demand", description: "Demand", capability: "market_intelligence", sequence: 1 }],
      }),
    );
    fireEvent.click(screen.getByTestId("reject-plan"));
    await waitFor(() => expect(api.calls.some((c) => c.url === "/api/v2/runs/plan/reject")).toBe(true));
    const rejectCall = api.calls.find((c) => c.url === "/api/v2/runs/plan/reject")!;
    expect(authOf(rejectCall)).toBe(`Bearer ${CAP}`);
    await waitFor(() => expect(screen.getByTestId("plan-rejected")).toHaveTextContent("Plan rejected. Nothing was researched."));
    expect(screen.getByTestId("turn-status")).toHaveTextContent("Rejected");
    expect(screen.getByTestId("history-status")).toHaveTextContent("Rejected");
    expect(screen.queryByTestId("export-pdf")).toBeNull();
    expect(screen.queryByTestId("result-view")).toBeNull();
    expect(document.activeElement).toBe(screen.getByTestId("idea-input"));
    expect((screen.getByTestId("idea-input") as HTMLTextAreaElement).value).toBe("tiffin service in Mysuru");
    expect(screen.getByTestId("research-submit")).not.toBeDisabled();
  });

  it("S4/S13: planning failure alert + Try again creates linked retry, failed row keeps Try again", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(
      stream,
      ev(1, "plan_failed", {
        lifecycle_state: "failed",
        history_status: "Failed",
        failure_code: "plan_failed",
        message: "The planning provider was unavailable.",
        retryable: true,
        retry_allowed: true,
      }),
    );
    expect(screen.getByTestId("plan-failed")).toHaveAttribute("role", "alert");
    expect(screen.getByTestId("plan-failed")).toHaveTextContent("Could not generate a research plan - provider unavailable.");
    expect(screen.queryByTestId("plan-approval")).toBeNull();
    expect(screen.getByTestId("turn-status")).toHaveTextContent("Failed");
    expect(screen.getByTestId("history-status")).toHaveTextContent("Failed");
    expect(screen.getByTestId("research-submit")).not.toBeDisabled();

    fireEvent.click(screen.getByTestId("plan-retry"));
    await waitFor(() => expect(api.streams.length).toBe(2));
    const retryCall = api.calls.find((c) => c.url === "/api/v2/runs/retry")!;
    expect(authOf(retryCall)).toBe(`Bearer ${CAP}`);
    expect(retryCall.url).not.toContain(CAP);
    expect((retryCall.init.headers as Record<string, string>)["Idempotency-Key"]).toBeTruthy();
    const sse2 = api.calls.filter((c) => c.url.startsWith("/api/v2/runs/events"))[1];
    expect(authOf(sse2)).toBe(`Bearer ${CAP2}`);
    expect(screen.getAllByTestId("history-item-row")).toHaveLength(2);
    const retryHistoryButton = screen.getByTestId("history-retry");
    expect(retryHistoryButton).toHaveAttribute("aria-label", "Try again for failed planning run: tiffin service in Mysuru");
    expect(screen.queryByTestId("hero")).toBeNull();
  });

  it("S7/S9: tool cards update in place by invocation_id, no fake percentages, XSS-safe text/links, evidence, blocked sources, auditor cycles", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(stream, ev(1, "plan_ready", { lifecycle_state: "awaiting_approval", history_status: "Awaiting approval", plan_version: 1, tasks: [{ plan_task_id: "t1", title: "T", description: "D", capability: "market_intelligence", sequence: 1 }] }));
    fireEvent.click(screen.getByTestId("approve-plan"));
    await waitFor(() => expect(api.calls.some((c) => c.url === "/api/v2/runs/plan/approve")).toBe(true));
    await emit(stream, ev(2, "research_started", { lifecycle_state: "executing", history_status: "In progress" }));
    await emit(stream, ev(3, "research_activity", { stage: "Market Intelligence", summary: "Searching sources", status: "running" }));

    await emit(stream, ev(4, "tool_queued", { invocation_id: "inv-1", tool_name: "Web Search", status: "queued", summary: "Preparing" }));
    expect(screen.getByTestId("tool-status-inv-1")).toHaveTextContent("Queued");
    await emit(stream, ev(5, "tool_started", { invocation_id: "inv-1", tool_name: "Web Search", status: "running", summary: "Retrieving results" }));
    await emit(stream, ev(6, "tool_output_delta", { invocation_id: "inv-1", tool_name: "Web Search", status: "running", output_delta: "partial output" }));
    await emit(stream, ev(7, "tool_completed", { invocation_id: "inv-1", tool_name: "Web Search", status: "completed", summary: "Found 3 sources" }));
    expect(screen.getAllByTestId("tool-card-inv-1")).toHaveLength(1);
    expect(screen.getByTestId("tool-status-inv-1")).toHaveTextContent("Completed");
    expect(screen.getByTestId("tool-output-inv-1")).toHaveTextContent("partial output");
    expect(screen.getByTestId("tool-card-inv-1").textContent).not.toContain("%");
    const details = screen.getByTestId("tool-card-inv-1").querySelector("details");
    expect(details).not.toBeNull();
    expect(details!.open).toBe(false);

    await emit(stream, ev(8, "tool_failed", {
      invocation_id: "inv-2",
      tool_name: "Web Fetch",
      status: "error",
      summary: "Blocked page",
      error: { code: "source_blocked", message: "That source blocked access.", retryable: true },
    }));
    expect(screen.getByTestId("tool-error-inv-2")).toHaveTextContent("That source blocked access.");
    expect(screen.getByTestId("blocked-sources")).toHaveTextContent("1 source unavailable - reported as limitations.");
    expect(screen.getByTestId("tool-retry-inv-2")).toBeInTheDocument();

    await emit(stream, ev(9, "message_start", { message_id: "m1", done: false }));
    await emit(stream, ev(10, "message_delta", { message_id: "m1", delta: "Demand looks ", done: false }));
    await emit(stream, ev(11, "message_complete", { message_id: "m1", text: "Demand looks promising. <script>alert(1)</script>", done: true }));
    expect(screen.getByTestId("assistant-message").textContent).toContain("<script>alert(1)</script>");
    expect(document.querySelector("script")).toBeNull();

    await emit(stream, ev(12, "evidence_discovered", {
      evidence_id: "ev-xss",
      source_url: "javascript:alert(1)",
      source_title: "<img src=x onerror=alert(1)>",
      retrieved_at: "2026-12-16T00:00:00Z",
      excerpt: "<b>Unsafe</b> excerpt",
      conflict_status: "conflicting",
    }));
    await emit(stream, ev(13, "evidence_discovered", {
      evidence_id: "ev-safe",
      source_url: "https://example.org/source",
      source_title: "Safe source",
      retrieved_at: "2026-12-16T00:00:00Z",
      excerpt: "Safe excerpt",
      conflict_status: "none",
    }));
    expect(screen.getByTestId("evidence-ev-xss").querySelector("a")).toBeNull();
    expect(screen.getByTestId("unsafe-source-url")).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
    expect(screen.getByTestId("evidence-ev-xss").textContent).toContain("<img src=x onerror=alert(1)>");
    const safeLink = screen.getByTestId("evidence-ev-safe").querySelector("a")!;
    expect(safeLink).toHaveAttribute("href", "https://example.org/source");
    expect(safeLink).toHaveAttribute("rel", "noopener noreferrer");
    expect(safeLink.getAttribute("aria-label")).toContain("Safe source");

    await emit(stream, ev(14, "auditor_started", { cycle: 0, max_cycles: 2, state: "checking" }));
    await emit(stream, ev(15, "auditor_rework", {
      cycle: 1,
      max_cycles: 2,
      state: "rework",
      summary: "Two claims need stronger evidence",
      findings: [{ finding_id: "f1", claim_id: "c1", issue_type: "No traceable source", required_evidence: "Traceable source attached" }],
    }));
    expect(screen.getByTestId("auditor-status")).toHaveTextContent("Rework cycle 1 of 2");
    expect(screen.getByTestId("auditor-block")).toHaveTextContent("Auditor checking · Rework cycle 1 of 2");
    expect(screen.getByTestId("auditor-findings")).toHaveTextContent("No traceable source");
    expect(screen.getByTestId("auditor-block")).toHaveTextContent("Maximum two rework cycles");
    expect(screen.getByTestId("auditor-block").querySelector("details")!.open).toBe(false);
  });

  it("S8: connection lost shows Reconnecting banner and Resume research reconnects same run without duplicate run", async () => {
    const api = installApi();
    let eventAttempt = 0;
    api.routes.set("GET /api/v2/runs/events", () => {
      eventAttempt += 1;
      if (eventAttempt === 1) return Promise.reject(new Error("network down"));
      const s = makeStream();
      api.streams.push(s);
      return s.response;
    });
    render(<ResearchDeskUI />);
    fireEvent.change(screen.getByTestId("idea-input"), { target: { value: "tiffin service in Mysuru" } });
    fireEvent.click(screen.getByTestId("research-submit"));
    await waitFor(() => expect(screen.getByTestId("reconnect-banner")).toBeInTheDocument());
    expect(screen.getByTestId("reconnect-banner")).toHaveTextContent(
      "Connection lost. Reconnecting to your research run… No duplicate run will be created.",
    );
    expect(screen.getByTestId("turn-status")).toHaveTextContent("Reconnecting");
    expect(screen.getByTestId("composer-disabled-reason")).toHaveTextContent("Building your research plan…");
    expect(api.calls.filter((c) => c.url === "/api/v2/runs")).toHaveLength(1);

    fireEvent.click(screen.getByTestId("resume-research"));
    await waitFor(() => expect(api.streams.length).toBe(1));
    expect(screen.getAllByTestId("reconnect-banner").length).toBeGreaterThan(0);
    const stream = api.streams[0];
    await emit(stream, ev(1, "research_activity", { stage: "Market", summary: "Working", status: "running" }));
    expect(screen.queryByTestId("reconnect-banner")).toBeNull();
    expect(screen.getByTestId("turn-status")).toHaveTextContent("Building your research plan");
    expect(api.calls.filter((c) => c.url === "/api/v2/runs")).toHaveLength(1);
    const sseCalls = api.calls.filter((c) => c.url.startsWith("/api/v2/runs/events"));
    for (const c of sseCalls) {
      expect(authOf(c)).toBe(`Bearer ${CAP}`);
      expect(c.url).not.toContain(CAP);
    }
  });

  it("S8: provider error banner with safe Try again and blocked sources limitation", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(stream, ev(1, "plan_ready", { lifecycle_state: "awaiting_approval", history_status: "Awaiting approval", plan_version: 1, tasks: [{ plan_task_id: "t1", title: "T", description: "D", capability: "market_intelligence", sequence: 1 }] }));
    fireEvent.click(screen.getByTestId("approve-plan"));
    await waitFor(() => expect(api.calls.some((c) => c.url === "/api/v2/runs/plan/approve")).toBe(true));
    await emit(stream, ev(2, "tool_failed", {
      invocation_id: "inv-p",
      tool_name: "Web Search",
      status: "error",
      error: { code: "provider_unavailable", message: "Provider unavailable", retryable: true },
    }));
    expect(screen.getByTestId("provider-error")).toHaveAttribute("role", "alert");
    expect(screen.getByTestId("provider-error")).toHaveTextContent("Research paused - could not reach the AI provider.");
    expect(screen.getByTestId("provider-retry")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("provider-retry"));
    await waitFor(() => expect(api.calls.filter((c) => c.url.startsWith("/api/v2/runs/events")).length).toBe(2));
    expect(api.calls.filter((c) => c.url === "/api/v2/runs")).toHaveLength(1);
  });

  it("S10: completed report renders four sections/citations/evidence and Export PDF works; failure is explicit", async () => {
    const api = installApi();
    const origCreate = URL.createObjectURL;
    const origRevoke = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => "blob:pdf") as unknown as typeof URL.createObjectURL;
    URL.revokeObjectURL = vi.fn() as unknown as typeof URL.revokeObjectURL;
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    try {
      const first = render(<ResearchDeskUI />);
      const stream = await startRun(api);
      await emit(stream, ev(1, "plan_ready", { lifecycle_state: "awaiting_approval", history_status: "Awaiting approval", plan_version: 1, tasks: [{ plan_task_id: "t1", title: "T", description: "D", capability: "market_intelligence", sequence: 1 }] }));
      await emit(stream, ev(2, "research_started", { lifecycle_state: "executing", history_status: "In progress" }));
      await emit(stream, ev(3, "evidence_discovered", EVIDENCE.items[0]));
      await emit(stream, ev(4, "report_section_delta", { report_id: "rep_1", section_id: "s1", section_type: "verified_findings", content_delta: "Verified demand exists." }));
      await emit(stream, ev(5, "report_completed", { ...REPORT }));
      await emit(stream, ev(6, "run_completed", { outcome: "COMPLETED", lifecycle_state: "completed", history_status: "Completed", report_id: "rep_1", completion_duration_ms: 1000 }));
      expect(screen.getByTestId("outcome-status")).toHaveTextContent("Completed");
      expect(screen.getByTestId("outcome-line")).toHaveTextContent("Outcome: COMPLETED");
      expect(screen.getByTestId("report-section-verified_findings")).toHaveTextContent("Verified findings");
      expect(screen.getByTestId("report-section-estimates")).toHaveTextContent("Estimates");
      expect(screen.getByTestId("report-section-assumptions")).toHaveTextContent("Assumptions");
      expect(screen.getByTestId("report-section-unknowns_limitations")).toHaveTextContent("Unknowns & limitations");
      expect(screen.getByTestId("citation-s1-ev1")).toBeInTheDocument();
      expect(screen.getByTestId("citation-s4-ev1")).toBeInTheDocument();
      expect(screen.getByTestId("report-evidence-details")).toBeInTheDocument();
      expect(screen.getByTestId("history-status")).toHaveTextContent("Completed");
      expect(screen.getByTestId("research-submit")).not.toBeDisabled();
      expect(document.activeElement).toBe(screen.getByTestId("outcome-heading"));

      fireEvent.click(screen.getByTestId("export-pdf"));
      await waitFor(() => expect(screen.getByTestId("pdf-success")).toBeInTheDocument());
      const pdfCall = api.calls.find((c) => c.url === "/api/v2/runs/pdf-export")!;
      expect(authOf(pdfCall)).toBe(`Bearer ${CAP}`);
      expect(JSON.parse(String(pdfCall.init.body))).toMatchObject({ report_id: "rep_1" });
      expect(clickSpy).toHaveBeenCalled();
      expect(screen.getByTestId("pdf-success")).toHaveTextContent("sbdc-research-report.pdf");
      expect(String(pdfCall.url)).not.toContain(CAP);
      first.unmount();
    } finally {
      URL.createObjectURL = origCreate;
      URL.revokeObjectURL = origRevoke;
      clickSpy.mockRestore();
    }

    // explicit PDF failure path
    const api2 = installApi({
      "POST /api/v2/runs/pdf-export": () =>
        json({ error: { code: "pdf_unavailable", message: "PDF unavailable", retryable: true } }, 503),
    });
    render(<ResearchDeskUI />);
    const stream2 = await startRun(api2);
    await emit(stream2, ev(1, "report_completed", { ...REPORT }));
    await emit(stream2, ev(2, "run_completed", { outcome: "COMPLETED", lifecycle_state: "completed", history_status: "Completed", report_id: "rep_1" }));
    fireEvent.click(screen.getByTestId("export-pdf"));
    await waitFor(() => expect(screen.getByTestId("pdf-error")).toBeInTheDocument());
    expect(screen.getByTestId("pdf-error")).toHaveTextContent("Could not export the PDF. Nothing was downloaded. Try again.");
    expect(screen.queryByTestId("pdf-success")).toBeNull();
  });

  it("S11: completed with limitations shows prominent limitations notice and allows PDF export", async () => {
    const api = installApi();
    render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(stream, ev(1, "report_completed", {
      ...REPORT,
      outcome: "COMPLETED_WITH_LIMITATIONS",
      limitations_notice: "Two sources were blocked; gaps are disclosed.",
      sections: REPORT.sections,
    }));
    await emit(stream, ev(2, "run_completed", {
      outcome: "COMPLETED_WITH_LIMITATIONS",
      lifecycle_state: "completed_with_limitations",
      history_status: "Completed with limitations",
      report_id: "rep_1",
      limitations_notice: "Two sources were blocked; gaps are disclosed.",
    }));
    expect(screen.getByTestId("outcome-status")).toHaveTextContent("Completed with limitations");
    expect(screen.getByTestId("outcome-line")).toHaveTextContent("Outcome: COMPLETED WITH LIMITATIONS");
    expect(screen.getByTestId("limitations-notice")).toHaveTextContent("Two sources were blocked; gaps are disclosed.");
    expect(screen.getByTestId("export-pdf")).toBeInTheDocument();
    expect(screen.getByTestId("history-status")).toHaveTextContent("Completed with limitations");
  });

  it("S12/S13: stopped with limitations and failed never show report/PDF; read-only evidence + New research", async () => {
    const api = installApi();
    const firstRender = render(<ResearchDeskUI />);
    const stream = await startRun(api);
    await emit(stream, ev(1, "evidence_discovered", EVIDENCE.items[0]));
    await emit(stream, ev(2, "run_stopped", {
      outcome: "STOPPED_WITH_LIMITATIONS",
      lifecycle_state: "stopped_with_limitations",
      history_status: "Stopped with limitations",
      reason_code: "source_blocked",
      message: "one mandatory capability could not produce usable evidence",
      limitations_notice: "Sources blocked.",
    }));
    expect(screen.getByTestId("outcome-stopped")).toBeInTheDocument();
    expect(screen.getByTestId("outcome-line")).toHaveTextContent("Outcome: STOPPED WITH LIMITATIONS");
    expect(screen.getByTestId("stopped-reason")).toHaveTextContent("The research run stopped because one mandatory capability could not produce usable evidence.");
    expect(screen.queryByTestId("export-pdf")).toBeNull();
    expect(screen.queryByTestId("result-view")).toBeNull();
    expect(screen.getByTestId("history-status")).toHaveTextContent("Stopped with limitations");
    fireEvent.click(screen.getByTestId("review-evidence"));
    await waitFor(() => expect(screen.getByTestId("read-only-evidence")).toBeInTheDocument());
    const evCall = api.calls.find((c) => c.url === "/api/v2/runs/evidence")!;
    expect(authOf(evCall)).toBe(`Bearer ${CAP}`);
    expect(screen.getByTestId("read-only-evidence")).toHaveTextContent("Collected evidence (read-only)");
    expect(screen.getByTestId("read-only-evidence")).toHaveTextContent("Peak-hour demand unknown.");
    expect(screen.getByTestId("read-only-evidence")).toHaveTextContent("Market report");
    expect(screen.queryByTestId("export-pdf")).toBeNull();
    fireEvent.click(screen.getAllByTestId("new-research")[0]);
    expect(screen.getByTestId("hero")).toBeInTheDocument();
    expect(screen.queryByTestId("outcome-stopped")).toBeNull();
    firstRender.unmount();

    // Failed with safely persisted evidence
    const api2 = installApi();
    render(<ResearchDeskUI />);
    const stream2 = await startRun(api2);
    await emit(stream2, ev(1, "evidence_discovered", EVIDENCE.items[0]));
    await emit(stream2, ev(2, "run_failed", {
      outcome: "FAILED",
      lifecycle_state: "failed",
      history_status: "Failed",
      reason_code: "internal_error",
      message: "Unrecoverable orchestration error.",
    }));
    expect(screen.getByTestId("outcome-failed")).toBeInTheDocument();
    expect(screen.getByTestId("outcome-line")).toHaveTextContent("Outcome: FAILED");
    expect(screen.getByTestId("failed-reason")).toHaveTextContent("Unrecoverable orchestration error.");
    expect(screen.queryByTestId("export-pdf")).toBeNull();
    expect(screen.getByTestId("review-evidence")).toBeInTheDocument();
    expect(screen.getByTestId("history-status")).toHaveTextContent("Failed");
  });

  it("S14: history statuses, safe reopen with Bearer, no raw ID rendered, drawer focus/Escape", async () => {
    const statuses: HistoryEntry["status"][] = [
      "Planning",
      "Awaiting approval",
      "In progress",
      "Completed",
      "Completed with limitations",
      "Stopped with limitations",
      "Failed",
      "Rejected",
    ];
    const entries: HistoryEntry[] = statuses.map((status, i) => ({
      capability: i === 0 ? CAP : `cap_${i}_abcdefghijklmnopqrstuvwxyz0123456789`,
      label: `Idea ${i}`,
      status,
      createdAt: `2026-12-1${i}T00:00:00Z`,
      updatedAt: `2026-12-1${i}T00:00:00Z`,
      ...(status === "Failed" ? { retryAllowed: true } : {}),
    }));
    HistoryIndex.saveAll(entries);
    const api = installApi();
    render(<ResearchDeskUI />);
    for (const status of statuses) {
      expect(screen.getAllByTestId("history-status").map((el) => el.textContent).join(" ")).toContain(status);
    }
    expect(screen.queryAllByTestId("history-retry").length).toBe(1);
    expect(document.body.textContent).not.toContain(CAP);

    // open completed entry (Idea 3 — Completed)
    fireEvent.click(screen.getByLabelText("Open research run: Idea 3 — Completed"));
    await waitFor(() => expect(screen.getByTestId("report-view")).toBeInTheDocument());
    const completedCap = entries[3].capability;
    expect(document.body.textContent).not.toContain(completedCap);
    const stateCall = api.calls.find((c) => c.url === "/api/v2/runs/state")!;
    expect(authOf(stateCall)).toBe(`Bearer ${completedCap}`);
    expect(stateCall.url).not.toContain(completedCap);
    const reportCall = api.calls.find((c) => c.url === "/api/v2/runs/report")!;
    expect(authOf(reportCall)).toBe(`Bearer ${completedCap}`);
    expect(screen.getByTestId("conversation-status")).toHaveTextContent("Completed");
    expect(
      within(screen.getByLabelText("Open research run: Idea 3 — Completed")).getByTestId("history-status"),
    ).toHaveTextContent("Completed");

    // mobile drawer: focus enters, Escape returns focus to Menu trigger
    const menu = screen.getByTestId("menu-button");
    menu.focus();
    fireEvent.click(menu);
    const drawer = screen.getByTestId("history-drawer");
    expect(drawer).toBeInTheDocument();
    expect(drawer.contains(document.activeElement)).toBe(true);
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("history-drawer")).toBeNull();
    expect(document.activeElement).toBe(menu);
  });

  it("S15: delete dialog focus, Escape return, failure keeps row/dialog and retries same key, 200 removes capability", async () => {
    HistoryIndex.saveAll([DEFAULT_ENTRY]);
    let attempt = 0;
    const api = installApi({
      "POST /api/v2/runs/delete": () => {
        attempt += 1;
        if (attempt === 1) {
          return json(
            { error: { code: "deletion_incomplete", message: "Deletion incomplete.", retryable: true, recovery_action: "retry_delete" } },
            503,
          );
        }
        return json({ status: "deleted", deleted_categories: ["run", "plan"], deleted_at: "2026-12-17T00:00:00Z" });
      },
    });
    render(<ResearchDeskUI />);
    const del = screen.getByTestId("history-delete");
    expect(del).toHaveAttribute("aria-label", "Delete research run: tiffin service in Mysuru");
    del.focus();
    fireEvent.click(del);
    const dialog = screen.getByTestId("delete-dialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(within(dialog).getByText("Delete this research run?")).toBeInTheDocument();
    expect(dialog).toHaveTextContent("cannot be undone");
    expect(screen.getByTestId("delete-cancel")).toHaveFocus();
    expect(screen.getByTestId("delete-run-label")).toHaveTextContent("tiffin service in Mysuru");
    screen.getByTestId("delete-confirm").focus();
    fireEvent.keyDown(window, { key: "Tab" });
    expect(dialog.contains(document.activeElement)).toBe(true);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("delete-dialog")).toBeNull();
    expect(document.activeElement).toBe(screen.getByTestId("history-delete"));
    expect(window.localStorage.getItem(HISTORY_KEY)).toContain(CAP);

    fireEvent.click(screen.getByTestId("history-delete"));
    fireEvent.click(screen.getByTestId("delete-confirm"));
    await waitFor(() => expect(screen.getByTestId("delete-error")).toBeInTheDocument());
    expect(screen.getByTestId("delete-error")).toHaveTextContent(
      "Could not delete this run. Nothing was removed. Try again.",
    );
    expect(screen.getByTestId("delete-dialog")).toBeInTheDocument();
    expect(screen.getAllByTestId("history-item-row")).toHaveLength(1);
    expect(window.localStorage.getItem(HISTORY_KEY)).toContain(CAP);
    const firstDelete = api.calls.find((c) => c.url === "/api/v2/runs/delete")!;
    expect(authOf(firstDelete)).toBe(`Bearer ${CAP}`);
    expect(firstDelete.url).not.toContain(CAP);
    const key1 = (firstDelete.init.headers as Record<string, string>)["Idempotency-Key"];

    fireEvent.click(screen.getByTestId("delete-confirm"));
    await waitFor(() => expect(screen.queryByTestId("delete-dialog")).toBeNull());
    const deleteCalls = api.calls.filter((c) => c.url === "/api/v2/runs/delete");
    expect(deleteCalls).toHaveLength(2);
    expect((deleteCalls[1].init.headers as Record<string, string>)["Idempotency-Key"]).toBe(key1);
    expect(screen.queryAllByTestId("history-item-row")).toHaveLength(0);
    expect(screen.getByTestId("history-empty")).toBeInTheDocument();
    expect(window.localStorage.getItem(HISTORY_KEY)).not.toContain(CAP);
    expect(screen.getByTestId("live-region")).toHaveTextContent("Research run deleted.");
  });

  it("S17: theme toggle labels/persistence/resolution, skip link focuses composer", () => {
    render(<ResearchDeskUI />);
    const root = screen.getByTestId("research-desk-shell");
    const toggle = screen.getByTestId("theme-toggle");
    // default fallback is dark
    expect(root).toHaveAttribute("data-theme", "dark");
    expect(toggle).toHaveAttribute("aria-label", "Switch to light theme");
    fireEvent.click(toggle);
    expect(root).toHaveAttribute("data-theme", "light");
    expect(toggle).toHaveAttribute("aria-label", "Switch to dark theme");
    expect(window.localStorage.getItem(THEME_KEY)).toBe("light");
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");

    fireEvent.click(screen.getByTestId("skip-link"));
    expect(document.activeElement).toBe(screen.getByTestId("idea-input"));
  });

  it("S17: saved theme preference wins over system and persists across remount", () => {
    window.localStorage.setItem(THEME_KEY, "light");
    const { unmount } = render(<ResearchDeskUI />);
    expect(screen.getByTestId("research-desk-shell")).toHaveAttribute("data-theme", "light");
    expect(screen.getByTestId("theme-toggle")).toHaveAttribute("aria-label", "Switch to dark theme");
    unmount();
    render(<ResearchDeskUI />);
    expect(screen.getByTestId("research-desk-shell")).toHaveAttribute("data-theme", "light");
  });
});
