/**
 * ModelGateway — the sole custodian of the OpenAI-compatible key (AUTHZ1,
 * BR5.1–5.4, NFR3.1). The key is read from the environment at call time,
 * attached only to outbound provider requests, and never logged, returned, or
 * embedded in errors. Provider failures are mapped to typed errors here;
 * everything else upstream sees is envelope-safe.
 *
 * Provider chain (resilience):
 *   1. PRIMARY — the configured OpenAI-compatible endpoint
 *      (`MODEL_BASE_URL` + `MODEL_NAME` + `VELONA_API_KEY`). On a stale model
 *      name (400/404/422) it probes `/models` once and retries with a valid
 *      chat model.
 *   2. FALLBACK — a keyless, open, OpenAI-compatible endpoint (Pollinations)
 *      used only when the primary fails. Keeps the research desk working even
 *      when the configured key/model is down. Disabled under tests (`VITEST`)
 *      so unit tests stay deterministic and never touch the network.
 *
 * Retries: up to 3 jittered in-run attempts per provider on retryable
 * conditions (Q2 A, SCALE3/4 — pipeline-owned, no cross-run breaker).
 */

export const MAX_MODEL_RETRIES = 3;

export type ModelFailure = "unavailable" | "retryable";

export class ModelError extends Error {
  readonly failure: ModelFailure;
  constructor(failure: ModelFailure) {
    super(failure);
    this.name = "ModelError";
    this.failure = failure;
  }
}

export interface ModelCall {
  messages: Array<{ role: "system" | "user" | "assistant"; content: string }>;
  usage?: { prompt_tokens?: number; completion_tokens?: number };
  /** Streaming hook: called per content delta as the provider emits it. */
  onDelta?: (text: string) => void;
}

export interface ModelResult {
  text: string;
  usage: { prompt_tokens: number; completion_tokens: number };
  retries: number;
}

interface Provider {
  url: string;
  model: string;
  apiKey: string | undefined;
  /** Whether a 400/404/422 may be a stale model name worth re-probing. */
  probeModels: boolean;
}

function key(): string | undefined {
  // Runtime-only read; the value never leaves this module.
  return process.env.VELONA_API_KEY;
}

function primaryProvider(): Provider {
  const baseUrl = process.env.MODEL_BASE_URL ?? "https://api.openai.com/v1";
  return {
    url: `${baseUrl}/chat/completions`,
    model: resolvedModel ?? process.env.MODEL_NAME ?? "gpt-4o-mini",
    apiKey: key(),
    probeModels: true,
  };
}

/**
 * Keyless open fallback. Off under tests so the suite never hits the network;
 * override with MODEL_FALLBACK_URL / MODEL_FALLBACK_NAME if a team wants a
 * different free endpoint (or to point at a self-hosted Ollama/vLLM).
 */
function fallbackProvider(): Provider | null {
  if (process.env.VITEST) return null;
  const url = process.env.MODEL_FALLBACK_URL ?? "https://text.pollinations.ai/openai";
  const model = process.env.MODEL_FALLBACK_NAME ?? "openai";
  return { url, model, apiKey: process.env.MODEL_FALLBACK_KEY, probeModels: false };
}

/** Resolved-model cache for the primary provider (per process). */
let resolvedModel: string | null = null;
let probedModels = false;

const CHAT_MODEL_HINTS = ["glm", "gpt", "claude", "llama", "qwen", "deepseek", "mistral", "sonnet", "haiku", "flash"];

/**
 * Ask the provider for its model catalogue and pick a sensible chat model.
 * Returns null when the catalogue is unavailable/unreadable — the caller then
 * keeps the configured name.
 */
async function pickAvailableModel(baseUrl: string, apiKey: string, exclude: string): Promise<string | null> {
  try {
    const res = await fetch(`${baseUrl}/models`, {
      headers: { authorization: `Bearer ${apiKey}` },
    });
    if (!res.ok) return null;
    const body = (await res.json()) as { data?: Array<{ id?: unknown }> };
    const ids = (body.data ?? [])
      .map((m) => m.id)
      .filter((id): id is string => typeof id === "string" && id.length > 0);
    if (ids.length === 0) return null;
    const preferred = ids.find(
      (id) => id !== exclude && CHAT_MODEL_HINTS.some((h) => id.toLowerCase().includes(h)),
    );
    return preferred ?? ids.find((id) => id !== exclude) ?? null;
  } catch {
    return null;
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/** One streamed call against one provider, with its own retry budget. */
async function streamChat(provider: Provider, call: ModelCall): Promise<ModelResult> {
  let model = provider.model;
  let retries = 0;
  let triedFallback = false;

  for (let attempt = 0; ; attempt++) {
    const startedAt = Date.now();
    try {
      const headers: Record<string, string> = { "content-type": "application/json" };
      if (provider.apiKey) headers.authorization = `Bearer ${provider.apiKey}`;

      const response = await fetch(provider.url, {
        method: "POST",
        headers,
        body: JSON.stringify({ model, messages: call.messages, stream: true }),
      });

      if (response.status === 401 || response.status === 403) throw new ModelError("unavailable");
      // 400/404/422 usually means the configured model name is stale/unknown at
      // this provider. Probe the catalogue once and retry with a valid model.
      if (response.status === 400 || response.status === 404 || response.status === 422) {
        if (provider.probeModels && !triedFallback && !probedModels && provider.apiKey) {
          triedFallback = true;
          probedModels = true;
          const baseUrl = provider.url.replace(/\/chat\/completions$/, "");
          const alt = await pickAvailableModel(baseUrl, provider.apiKey, model);
          if (alt && alt !== model) {
            model = alt;
            resolvedModel = alt;
            continue;
          }
        }
        throw new ModelError("retryable");
      }
      if (response.status === 429 || response.status >= 500) {
        if (attempt < MAX_MODEL_RETRIES) {
          retries += 1;
          await sleep(200 * (attempt + 1) + Math.floor(Math.random() * 150)); // jittered backoff ≤ 3
          continue;
        }
        throw new ModelError("retryable");
      }
      if (!response.ok || response.body === null) throw new ModelError("retryable");

      if (provider.probeModels) resolvedModel = model;

      // Consume the SSE chunk stream per the external standard; accumulate content.
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let text = "";
      let promptTokens = 0;
      let completionTokens = 0;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed.startsWith("data:")) continue;
          const payload = trimmed.slice(5).trim();
          if (payload === "[DONE]") continue;
          try {
            const json = JSON.parse(payload) as {
              choices?: Array<{ delta?: { content?: string } }>;
              usage?: { prompt_tokens?: number; completion_tokens?: number };
            };
            const content = json.choices?.[0]?.delta?.content ?? "";
            if (content) {
              text += content;
              call.onDelta?.(content);
            }
            if (json.usage) {
              promptTokens = json.usage.prompt_tokens ?? promptTokens;
              completionTokens = json.usage.completion_tokens ?? completionTokens;
            }
          } catch {
            // Ignore malformed keep-alive chunks; the stream continues.
          }
        }
      }

      // Durations/usage only — never content (observability-design OBS4/SEC3).
      console.log(
        JSON.stringify({
          family: "model_stream",
          duration_ms: Date.now() - startedAt,
          prompt_tokens: promptTokens,
          completion_tokens: completionTokens,
          model_retry: retries,
        }),
      );
      return { text, usage: { prompt_tokens: promptTokens, completion_tokens: completionTokens }, retries };
    } catch (error) {
      if (error instanceof ModelError) throw error;
      // Network drop / abort: retryable within budget (W5 mid-run provider drop).
      if (attempt < MAX_MODEL_RETRIES) {
        retries += 1;
        await sleep(200 * (attempt + 1) + Math.floor(Math.random() * 150));
        continue;
      }
      throw new ModelError("retryable");
    }
  }
}

/**
 * One streamed chat-completions call, accumulated into text. Tries the primary
 * provider, then a keyless open fallback. Throws `ModelError("unavailable")`
 * when there is neither a usable key nor a fallback (the missing-key case does
 * not call any provider), `ModelError("retryable")` when every provider fails.
 */
export async function callModel(call: ModelCall): Promise<ModelResult> {
  const primary = primaryProvider();
  const fallback = fallbackProvider();

  let primaryError: ModelError | null = null;

  if (primary.apiKey) {
    try {
      return await streamChat(primary, call);
    } catch (error) {
      primaryError = error instanceof ModelError ? error : new ModelError("retryable");
    }
  } else {
    primaryError = new ModelError("unavailable");
  }

  if (fallback) {
    try {
      return await streamChat(fallback, call);
    } catch {
      /* fall through to the primary's error */
    }
  }

  throw primaryError ?? new ModelError("retryable");
}
