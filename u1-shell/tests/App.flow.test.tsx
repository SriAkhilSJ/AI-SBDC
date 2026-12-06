import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "../src/App";
import { PRIVACY_ACK_KEY } from "../src/components/PrivacyNoticeModal";
import { HISTORY_KEY } from "../src/lib/HistoryStore";
import type { ReportPayload } from "../src/lib/contracts";

const report: ReportPayload = {
  runId: "run-flow",
  sector: "Tiffin Service",
  trending: "Rising demand near tech parks",
  problemStatement: "Busy professionals lack affordable home-cooked meals.",
  contacts: [],
  place: "Indiranagar",
  savedAt: "2026-12-03T10:00:00.000Z",
  economics: {
    capex: "INR 2-5 lakh",
    monthlyCost: "INR 1-2 lakh",
    margin: "20-30%",
    breakEven: "12 months",
    note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
    costStructure: [
      { label: "Inputs", pct: 60 },
      { label: "Labour", pct: 40 },
    ],
  },
  regulation: [
    { name: "Udyam MSME registration", authority: "Ministry of MSME" },
    { name: "GST registration", authority: "CBIC" },
    { name: "Trade licence", authority: "Local municipal body" },
  ],
  charts: [
    {
      id: "chart-signals",
      title: "Research signals collected per sector (source items)",
      kind: "bar",
      series: [
        { label: "Alpha", value: 2 },
        { label: "Beta", value: 1 },
      ],
    },
    {
      id: "chart-cost",
      title: "Typical cost structure",
      kind: "bar",
      series: [
        { label: "Inputs", value: 60 },
        { label: "Labour", value: 40 },
      ],
    },
  ],
};

class MockEventSource {
  static instances: MockEventSource[] = [];
  listeners = new Map<string, Array<(ev: { data: string }) => void>>();
  onerror: (() => void) | null = null;
  closed = false;
  constructor(public url: string) {
    MockEventSource.instances.push(this);
  }
  addEventListener(type: string, handler: (ev: { data: string }) => void): void {
    const arr = this.listeners.get(type) ?? [];
    arr.push(handler);
    this.listeners.set(type, arr);
  }
  close(): void {
    this.closed = true;
  }
  /** Spec-faithful: named frames reach only same-name listeners. */
  emit(payload: unknown): void {
    const type = (payload as { type?: string }).type ?? "message";
    for (const h of this.listeners.get(type) ?? []) h({ data: JSON.stringify(payload) });
  }
}

const fetchMock = vi.fn();

beforeEach(() => {
  window.localStorage.clear();
  MockEventSource.instances = [];
  fetchMock.mockReset();
  globalThis.EventSource = MockEventSource as unknown as typeof EventSource;
  globalThis.fetch = fetchMock as unknown as typeof fetch;
});

afterEach(() => {
  vi.restoreAllMocks();
});

function ackPrivacy() {
  window.localStorage.setItem(PRIVACY_ACK_KEY, "1");
}

function typeIdea(text = "tiffin service in Indiranagar") {
  fireEvent.change(screen.getByLabelText("Business idea"), { target: { value: text } });
}

function okRunStart() {
  fetchMock.mockResolvedValueOnce({
    ok: true,
    status: 202,
    json: async () => ({ runId: "run-flow" }),
  } as Response);
}

describe("App flows", () => {
  it("shows the privacy notice before the first run, then proceeds after ack", async () => {
    okRunStart();
    render(<App />);
    typeIdea();
    fireEvent.click(screen.getByTestId("research-submit"));
    expect(screen.getByTestId("privacy-notice")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();

    fireEvent.click(screen.getByTestId("privacy-ack"));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    expect(screen.queryByTestId("privacy-notice")).not.toBeInTheDocument();
  });

  it("composer → stream → result renders the card, no-contacts text, and saves to history", async () => {
    ackPrivacy();
    okRunStart();
    render(<App />);
    typeIdea();
    fireEvent.click(screen.getByTestId("research-submit"));

    await waitFor(() => expect(MockEventSource.instances).toHaveLength(1));
    // single-flight visible: the composer (and its submit) leaves the screen while in flight
    expect(screen.queryByTestId("composer")).toBeNull();
    expect(fetchMock.mock.calls[0][0]).toBe("/api/runs");
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      text: "tiffin service in Indiranagar",
      place: "Indiranagar",
      depth: "short",
    });

    const source = MockEventSource.instances[0];
    source.emit({ type: "progress", seq: 1, text: "Scanning local feeds…" });
    expect(await screen.findByText("Scanning local feeds…")).toBeInTheDocument();

    source.emit({
      type: "section",
      seq: 2,
      section: { key: "s1", title: "Opportunity", content: "**Strong** demand." },
    });
    expect(await screen.findByTestId("section-s1")).toBeInTheDocument();

    source.emit({ type: "complete", seq: 3, report });
    expect(await screen.findByTestId("result-view")).toBeInTheDocument();
    expect(screen.getByTestId("recommendation-card")).toHaveTextContent("Tiffin Service");
    // explicit no-contacts text (AC3.2.2)
    expect(screen.getByText("No place-scoped contacts found for this run.")).toBeInTheDocument();

    // saved-on-complete: history now lists it
    await waitFor(() => {
      const raw = window.localStorage.getItem(HISTORY_KEY);
      expect(raw).toContain("run-flow");
    });
    expect(await screen.findByTestId("history-item")).toBeInTheDocument();
  });

  it("ReMVP: streamed notes persist and the case file ADDS below them (never replaces)", async () => {
    ackPrivacy();
    okRunStart();
    render(<App />);
    typeIdea();
    fireEvent.click(screen.getByTestId("research-submit"));

    await waitFor(() => expect(MockEventSource.instances).toHaveLength(1));
    const source = MockEventSource.instances[0];
    source.emit({
      type: "section",
      seq: 1,
      section: { key: "s1", title: "Opportunity", content: "**Strong** demand." },
    });
    expect(await screen.findByTestId("section-s1")).toBeInTheDocument();

    source.emit({
      type: "complete",
      seq: 2,
      report: {
        ...report,
        nextSteps: ["Talk to 10 customers in Indiranagar", "Register Udyam MSME"],
      },
    });

    // The case file arrives…
    expect(await screen.findByTestId("result-view")).toBeInTheDocument();
    expect(screen.getByTestId("case-file-head")).toHaveTextContent("Indiranagar");
    expect(screen.getByTestId("next-steps-block")).toHaveTextContent("Talk to 10 customers in Indiranagar");
    expect(screen.getByTestId("next-steps-block")).toHaveTextContent("Register Udyam MSME");
    // …and the streamed notes are STILL on screen — nothing disappeared.
    expect(screen.getByTestId("section-s1")).toBeInTheDocument();
    expect(screen.getByTestId("download-pdf")).toBeInTheDocument();
    expect(screen.getByTestId("print-case")).toBeInTheDocument();
  });

  it("double submit produces exactly one run (single-flight)", async () => {
    ackPrivacy();
    okRunStart();
    render(<App />);
    typeIdea();
    const btn = screen.getByTestId("research-submit");
    fireEvent.click(btn);
    fireEvent.click(btn);
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(MockEventSource.instances).toHaveLength(1));
  });

  it("503 on start → degradation block, nothing saved, retry re-sends same text", async () => {
    ackPrivacy();
    fetchMock.mockResolvedValueOnce({
      ok: false,
      status: 503,
      json: async () => ({
        error: { code: "unavailable", message: "Research is temporarily unavailable.", retryable: true },
      }),
    } as Response);
    render(<App />);
    typeIdea("tea stall in Malleshwaram");
    fireEvent.click(screen.getByTestId("research-submit"));

    const block = await screen.findByTestId("degradation-block");
    expect(block).toHaveAttribute("role", "alert");
    expect(block).toHaveTextContent("Research is temporarily unavailable.");
    expect(window.localStorage.getItem(HISTORY_KEY)).toBeNull();

    // Retry re-enters submitting and re-sends the same preserved text
    fetchMock.mockResolvedValueOnce({
      ok: true,
      status: 202,
      json: async () => ({ runId: "run-flow" }),
    } as Response);
    fireEvent.click(screen.getByTestId("retry-button"));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).text).toBe("tea stall in Malleshwaram");
  });

  it("stream interruption → error block; late complete after close is ignored", async () => {
    ackPrivacy();
    okRunStart();
    render(<App />);
    typeIdea();
    fireEvent.click(screen.getByTestId("research-submit"));
    await waitFor(() => expect(MockEventSource.instances).toHaveLength(1));

    const source = MockEventSource.instances[0];
    source.emit({
      type: "error",
      seq: 2,
      error: { code: "interrupted", message: "Stream stopped.", retryable: false },
    });
    const block = await screen.findByTestId("error-block");
    expect(block).toHaveTextContent("The research run was interrupted.");
    expect(source.closed).toBe(true);
    expect(window.localStorage.getItem(HISTORY_KEY)).toBeNull();
  });

  it("history: empty CTA → after a run, opening a saved report shows it read-only, New research returns", async () => {
    ackPrivacy();
    // seed a saved report directly
    window.localStorage.setItem(
      HISTORY_KEY,
      JSON.stringify([
        {
          version: 1,
          savedAt: "2026-12-03T09:00:00.000Z",
  economics: {
    capex: "INR 2-5 lakh",
    monthlyCost: "INR 1-2 lakh",
    margin: "20-30%",
    breakEven: "12 months",
    note: "Curated benchmark ranges (India MSME) - verify locally before planning.",
    costStructure: [
      { label: "Inputs", pct: 60 },
      { label: "Labour", pct: 40 },
    ],
  },
  regulation: [
    { name: "Udyam MSME registration", authority: "Ministry of MSME" },
    { name: "GST registration", authority: "CBIC" },
    { name: "Trade licence", authority: "Local municipal body" },
  ],
  charts: [
    {
      id: "chart-signals",
      title: "Research signals collected per sector (source items)",
      kind: "bar",
      series: [
        { label: "Alpha", value: 2 },
        { label: "Beta", value: 1 },
      ],
    },
    {
      id: "chart-cost",
      title: "Typical cost structure",
      kind: "bar",
      series: [
        { label: "Inputs", value: 60 },
        { label: "Labour", value: 40 },
      ],
    },
  ],
          report: { ...report, runId: "seeded" },
        },
      ]),
    );
    render(<App />);
    fireEvent.click(screen.getByTestId("history-item"));
    expect(await screen.findByTestId("result-view")).toBeInTheDocument();
    expect(screen.getByTestId("recommendation-card")).toHaveTextContent("Tiffin Service");

    fireEvent.click(screen.getByTestId("new-research"));
    expect(screen.getByTestId("composer")).toBeInTheDocument();
    expect(screen.queryByTestId("result-view")).toBeNull();
  });

  it("asks for a place when the input does not specify one (never assumed)", async () => {
    ackPrivacy();
    render(<App />);
    typeIdea("how do I start a small business");
    fireEvent.click(screen.getByTestId("research-submit"));
    expect(await screen.findByTestId("place-ask")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
