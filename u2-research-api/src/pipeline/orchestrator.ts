/**
 * ResearchOrchestrator — the run pipeline (W1–W5, BR2–BR4): shortlist →
 * per-sector sources (parallel, 5 s hard timeouts) → synthesis → assembly →
 * terminal event. Sequence numbers are assigned by the run store (BR2.1);
 * `complete` fires only with a validated ReportPayload (BR2.3); failures map
 * to the fixed envelopes (W5 table). The idle-window watchdog is the RES2
 * safety valve: a run that stops producing events surfaces `error interrupted`,
 * never a hung socket.
 */
import { appendEvent, setState, type RunRecord } from "@/pipeline/run-store";
import { collectSectorFeeds, type SectorFeedOutcome } from "@/feeds/client";
import { planSectors } from "@/pipeline/planner";
import { callModel, ModelError, MAX_MODEL_RETRIES } from "@/model/gateway";
import {
  chunkSection,
  fallbackRecommendation,
  fallbackSectionText,
  parseRecommendation,
  recommendationPrompt,
  ReportValidationError,
  sectionPrompt,
  sectionTitle,
} from "@/report/builder";
import { logLine } from "@/log/logger";
import { unexpectedProblem } from "@/lib/envelope";
import type { ProblemCode, ProblemEnvelope } from "@/lib/schemas";
import { localize } from "@/feeds/catalogue";

const IDLE_WINDOW_MS = Number(process.env.IDLE_WINDOW_MS ?? 60_000);

/** RES2 keepalive tick while a model call is in flight (see withKeepalive). */
const KEEPALIVE_MS = 15_000;

/**
 * RES2 keepalive: a model call can stay silent past the idle window on a slow
 * provider, and intermediaries cut idle SSE pipes. Emitting a presence tick
 * keeps both alive without inventing run content.
 */
async function withKeepalive<T>(tick: () => void, work: () => Promise<T>): Promise<T> {
  const timer = setInterval(tick, KEEPALIVE_MS);
  try {
    return await work();
  } finally {
    clearInterval(timer);
  }
}

function progress(text: string): string {
  // Safe-copy narration only (BR4.3): fixed phrasing, catalogue names, no raw errors.
  return text.slice(0, 500);
}

export async function runPipeline(record: RunRecord): Promise<void> {
  const t0 = Date.now();
  let feedsMs = 0;
  let modelMs = 0;
  let assemblyMs = 0;
  let partialCount = 0;

  // Generation token: a reconnected stream may restart a stalled pipeline on
  // the same record. Any stale runner from an earlier generation stops
  // emitting so two pipelines never interleave events.
  const gen = (record.pipelineGen = (record.pipelineGen ?? 0) + 1);
  const alive = (): boolean => (record.pipelineGen ?? 0) === gen;
  record.lastBeat = Date.now();

  // RES2 watchdog: any silent stretch beyond the idle window ends the run
  // as `interrupted` with the stream closed.
  let lastActivity = Date.now();
  const watchdog = setInterval(() => {
    if (!alive()) {
      clearInterval(watchdog);
      return;
    }
    if (Date.now() - lastActivity > IDLE_WINDOW_MS && record.state !== "complete") {
      clearInterval(watchdog);
      if (record.state !== "failed" && record.state !== "interrupted") {
        emitError(record, "interrupted");
      }
    }
  }, 1_000);
  const touch = (): void => {
    lastActivity = Date.now();
    record.lastBeat = lastActivity;
  };

  const emit = (event: Parameters<typeof appendEvent>[1]): void => {
    if (!alive()) return;
    touch();
    appendEvent(record, event);
  };

  try {
    setState(record, "streaming");
    logLine("run_start", { run_id: record.runId, count: record.shortlist.length });

    emit({ type: "progress", text: progress("framing candidate sectors around your idea") });
    const plan = await withKeepalive(
      () => emit({ type: "progress", text: progress("still framing — the model is taking a moment") }),
      () => planSectors(record.request.text, record.request.place),
    );
    if (!alive()) return;
    if (plan.planned) record.shortlist = plan.sectors;
    emit({ type: "progress", text: progress(`shortlisted ${record.shortlist.length} candidate sectors`) });

    // Sources phase: parallel across sectors, 5 s hard timeout per feed (NFR1.2, Q1 A).
    const feedsStart = Date.now();
    const outcomes: SectorFeedOutcome[] = [];
    for (const spec of record.shortlist) {
      emit({ type: "progress", text: progress(`checking sources for ${spec.sector}`) });
    }
    const collected = await withKeepalive(
      () => emit({ type: "progress", text: progress("sources are slow — still checking") }),
      () => collectSectorFeeds(record.shortlist, record.request.place),
    );
    if (!alive()) return;
    outcomes.push(...collected);
    feedsMs = Date.now() - feedsStart;
    record.feedDead = outcomes.reduce((n, o) => n + o.results.filter((r) => !r.ok).length, 0);

    // AC2.4.2: when EVERY source in the run failed, this is a failed run (US2.3
    // path) — never a complete result with empty sections. Per-section failures
    // still degrade to `partial` below (BR4.2).
    if (outcomes.length > 0 && outcomes.every((o) => o.allFailed)) {
      emitError(record, "retryable");
      return;
    }

    // Synthesis phase: per sector, in catalogue order.
    for (const [index, outcome] of outcomes.entries()) {
      const spec = record.shortlist[index];
      if (!spec) continue;
      const title = sectionTitle(spec, record.request.place);
      const key = `sector-${index + 1}`;
      emit({ type: "progress", text: progress(`drafting section ${spec.sector}`) });

      const snippets = outcome.results
        .filter((r) => r.ok && r.payload)
        .map((r) => `- ${r.payload}`)
        .join("\n")
        .slice(0, 6000);

      // Chat-style streaming: forward the model's deltas as `delta` events,
      // throttled to ~150ms so the wire stays light but the client types.
      let deltaBuf = "";
      let deltaFlushed = 0;
      const flushDelta = (): void => {
        if (!deltaBuf) return;
        const text = deltaBuf;
        deltaBuf = "";
        deltaFlushed = Date.now();
        emit({ type: "delta", key, title, text });
      };

      const modelStart = Date.now();
      let answer: { text: string; retries: number } | null = null;
      try {
        answer = await withKeepalive(
          () => {
            flushDelta();
            emit({ type: "progress", text: progress("still generating — the model is taking a moment") });
          },
          () =>
            callModel({
              messages: sectionPrompt(spec, record.request.place, record.request.text, record.request.depth, snippets),
              onDelta: (chunk) => {
                deltaBuf += chunk;
                if (Date.now() - deltaFlushed >= 150) flushDelta();
              },
            }),
        );
      } catch (error) {
        // Model failure on ONE section must not kill the run: emit a
        // deterministic, honestly-labelled section and carry on.
        answer = null;
        emit({ type: "progress", text: progress(`model slow for ${spec.sector} — continuing`) });
      }
      if (!alive()) return;
      flushDelta();
      modelMs += Date.now() - modelStart;
      if (answer) record.modelRetries += answer.retries;

      const partial = outcome.allFailed;
      // FR8: the source URLs actually used for this section.
      const citations = outcome.results
        .filter((r) => r.ok && r.payload)
        .map((r) => r.url)
        .slice(0, 8);
      if (partial) {
        partialCount += 1;
        record.partialKeys.add(spec.sector);
        emit({ type: "progress", text: progress("sources slow — continuing with what we have") });
      }

      let sectionBody: string;
      if (answer && answer.text.trim()) {
        sectionBody = answer.text;
      } else {
        const sourceCount = outcome.results.filter((r) => r.ok).length;
        sectionBody = fallbackSectionText(spec, record.request.place, sourceCount);
      }

      const chunks = chunkSection(
        key,
        title,
        sectionBody,
        partial,
        citations,
      );
      record.sections.push(...chunks);
      for (const chunk of chunks) {
        emit(partial ? { type: "partial", section: chunk } : { type: "section", section: chunk });
      }
    }

    // Assembly phase: recommendation + contacts → validated ReportPayload → `complete`.
    const assemblyStart = Date.now();
    emit({ type: "progress", text: progress("putting your recommendation together") });
    const summaries = record.shortlist
      .map((spec, i) => {
        const outcome = outcomes[i];
        const snippet = outcome?.results.filter((r) => r.ok).map((r) => r.payload).join(" | ") ?? "";
        return `## ${spec.sector}\n${snippet.slice(0, 1500)}`;
      })
      .join("\n")
      .slice(0, 12000);
    const seeds = record.shortlist
      .map((spec) => spec.contactsSeeds.map((s) => localize(s, record.request.place)).join(", "))
      .join("; ")
      .slice(0, 500);

    const recommendation = await withKeepalive(
      () => emit({ type: "progress", text: progress("still generating — the model is taking a moment") }),
      () =>
        callModel({
          messages: recommendationPrompt(record.request.place, record.request.text, summaries, seeds),
        }),
    ).catch(() => null);
    if (!alive()) return;
    if (recommendation) record.modelRetries += recommendation.retries;

    let payload;
    if (recommendation && recommendation.text.trim()) {
      try {
        payload = parseRecommendation(
          recommendation.text,
          record.runId,
          record.request.place,
          record.shortlist.map((s) => s.sector),
          outcomes,
        );
      } catch (error) {
        if (error instanceof ReportValidationError) {
          // Model answer was unparseable → fall back to the curated template
          // report rather than failing the run (a report always arrives).
          payload = fallbackRecommendation(
            record.runId,
            record.request.place,
            record.shortlist.map((s) => s.sector),
            outcomes,
          );
        } else {
          throw error;
        }
      }
    } else {
      // Model unavailable for the recommendation → curated template report.
      payload = fallbackRecommendation(
        record.runId,
        record.request.place,
        record.shortlist.map((s) => s.sector),
        outcomes,
      );
    }
    assemblyMs = Date.now() - assemblyStart;
    if (!alive()) return;
    record.draft = payload;
    emit({ type: "complete", report: payload });
    setState(record, "complete");
    logLine("run_complete", {
      run_id: record.runId,
      duration_ms: Date.now() - t0,
      feeds_ms: feedsMs,
      model_ms: modelMs,
      assembly_ms: assemblyMs,
      partial_count: partialCount,
      model_retry: record.modelRetries,
      feed_dead: record.feedDead,
    });
  } catch (error) {
    if (!alive()) return;
    if (error instanceof ModelError) {
      emitError(record, error.failure);
      return;
    }
    // Unexpected: generic retryable, never internals (NFR4.2).
    emitError(record, unexpectedProblem().code as ProblemCode);
  } finally {
    clearInterval(watchdog);
  }
}

/** Emit the terminal `error` event and close the run (BR2.3: no `complete` follows). */
export function emitError(record: RunRecord, code: ProblemCode | "unavailable" | "retryable" | "interrupted"): void {
  const envelope: ProblemEnvelope =
    code === "interrupted"
      ? { code: "interrupted", message: "Research was interrupted before it finished.", retryable: true }
      : code === "unavailable"
        ? { code: "unavailable", message: "Research is temporarily unavailable.", retryable: false }
        : { code: "retryable", message: "Research hit a temporary snag. Please retry.", retryable: true };
  appendEvent(record, { type: "error", error: envelope });
  setState(record, code === "interrupted" ? "interrupted" : "failed");
  logLine("error", {
    run_id: record.runId,
    code: envelope.code,
    partial_count: record.partialKeys.size,
    model_retry: record.modelRetries,
    feed_dead: record.feedDead,
  });
}

export { MAX_MODEL_RETRIES };
