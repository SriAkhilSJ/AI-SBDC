/**
 * ModelGateway — the sole custodian of the OpenAI-compatible key (AUTHZ1,
 * BR5.1–5.4, NFR3.1). The key is read from the environment at call time,
 * attached only to outbound provider requests, and never logged, returned, or
 * embedded in errors. Provider failures are mapped to typed errors here;
 * everything else upstream sees is envelope-safe.
 *
 * Provider-stream retries: up to 3 jittered in-run attempts on retryable
 * conditions (Q2 A, SCALE3/4 — pipeline-owned, no cross-run breaker).
 */

export const MAX_MODEL_RETRIES = 3;

export type ModelFailure = "unavailable" | "retryable";

export class ModelError extends Error {
  readonly failure: ModelFailure;
  readonly detail?: string;
  constructor(failure: ModelFailure, detail?: string) {
    super(failure);
    this.name = "ModelError";
    this.failure = failure;
    this.detail = detail;
  }
}

export interface ModelCall {
  messages: Array<{ role: "system" | "user" | "assistant"; content: string }>;
  usage?: { prompt_tokens?: number; completion_tokens?: number };
}

export interface ModelResult {
  text: string;
  usage: { prompt_tokens: number; completion_tokens: number };
  retries: number;
}

function key(): string | undefined {
  // Runtime-only read; the value never leaves this module.
  return process.env.VELONA_API_KEY;
}

function providerConfig(): { baseUrl: string; model: string } {
  return {
    baseUrl: process.env.MODEL_BASE_URL ?? "https://api.openai.com/v1",
    model: process.env.MODEL_NAME ?? "gpt-4o-mini",
  };
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * One streamed chat-completions call, accumulated into text. Throws
 * `ModelError("unavailable")` when the key is missing/exhausted (before any
 * provider call for the missing case), `ModelError("retryable")` after the
 * retry budget is spent on retryable conditions.
 */
export async function callModel(call: ModelCall): Promise<ModelResult> {
  const apiKey = key();
  if (!apiKey) throw new ModelError("unavailable", "VELONA_API_KEY missing");

  const { baseUrl, model } = providerConfig();
  let retries = 0;

  for (let attempt = 0; ; attempt++) {
    const startedAt = Date.now();
    try {
      const response = await fetch(`${baseUrl}/chat/completions`, {
        method: "POST",
        headers: {
          "content-type": "application/json",
          authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify({
          model,
          messages: call.messages,
          stream: true,
        }),
      });

      if (response.status === 401 || response.status === 403) throw new ModelError("unavailable", `model ${response.status}`);
      if (response.status === 429 || response.status >= 500) {
        if (attempt < MAX_MODEL_RETRIES) {
          retries += 1;
          await sleep(200 * (attempt + 1) + Math.floor(Math.random() * 150)); // jittered backoff ≤ 3
          continue;
        }
        throw new ModelError("retryable", `model ${response.status} retries exhausted`);
      }
      if (!response.ok || response.body === null) {
        const snippet = await response.text().catch(() => "");
        let models = "";
        if (response.status === 404) {
          try {
            const mres = await fetch(`${baseUrl}/models`, { headers: { authorization: `Bearer ${apiKey}` } });
            const mjson = (await mres.json().catch(() => null)) as { data?: { id?: string }[] } | null;
            const ids = (mjson?.data ?? []).map((d) => d.id ?? "").filter(Boolean);
            const hits = ids.filter((id) => /glm|batch|cheap/i.test(id));
            models = ` | catalog ${ids.length}; glm/batch matches(${hits.length}): ${hits.slice(0, 80).join(",")}`;
          } catch {
            models = " | models: fetch failed";
          }
        }
        throw new ModelError("retryable", `model ${response.status}: ${snippet.slice(0, 180)}${models}`);
      }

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
            text += json.choices?.[0]?.delta?.content ?? "";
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
      return {
        text,
        usage: { prompt_tokens: promptTokens, completion_tokens: completionTokens },
        retries,
      };
    } catch (error) {
      if (error instanceof ModelError) throw error;
      // Network drop / abort: retryable within budget (W5 mid-run provider drop).
      if (attempt < MAX_MODEL_RETRIES) {
        retries += 1;
        await sleep(200 * (attempt + 1) + Math.floor(Math.random() * 150));
        continue;
      }
      throw new ModelError("retryable", `transport ${String(error).slice(0, 140)}`);
    }
  }
}
