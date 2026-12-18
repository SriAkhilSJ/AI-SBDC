// RunGateway (U6 client for U1 C-01/S-01): all V2 HTTP calls go to the
// configured runtime base URL. The opaque run capability is sent ONLY as
// `Authorization: Bearer <runId>` on runtime-origin requests; it is never put
// in a URL, query string, body, cookie, DOM text, or log.
import {
  ApprovalResultSchema,
  CreateRunResponseSchema,
  DeleteResultSchema,
  ErrorEnvelopeSchema,
  EvidenceViewResponseSchema,
  RejectResultSchema,
  ReportViewSchema,
  RetryRunResponseSchema,
  RunStateSchema,
  type ApprovalResult,
  type CreateRunRequest,
  type CreateRunResponse,
  type DeleteResult,
  type EvidenceViewResponse,
  type RejectResult,
  type ReportView,
  type RetryRunResponse,
  type RunState,
} from "./contracts";

export const DEFAULT_RUNTIME_BASE = "/api/v2";

export function runtimeBaseUrl(): string {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env;
  const configured = env?.VITE_SBDC_RUNTIME_BASE_URL;
  const base = configured && configured.trim().length > 0 ? configured.trim() : DEFAULT_RUNTIME_BASE;
  return base.replace(/\/+$/, "");
}

export interface GatewayErrorShape {
  code: string;
  message: string;
  retryable: boolean;
  recoveryAction?: string;
  fields?: Array<{ field: string; code: string; message: string }>;
  status: number;
}

export class GatewayApiError extends Error {
  readonly code: string;
  readonly retryable: boolean;
  readonly recoveryAction?: string;
  readonly fields?: Array<{ field: string; code: string; message: string }>;
  readonly status: number;

  constructor(shape: GatewayErrorShape) {
    super(shape.message);
    this.name = "GatewayApiError";
    this.code = shape.code;
    this.retryable = shape.retryable;
    this.recoveryAction = shape.recoveryAction;
    this.fields = shape.fields;
    this.status = shape.status;
  }
}

export interface RequestOptions {
  idempotencyKey?: string;
}

export interface PdfExportOutcome {
  ok: boolean;
  blob?: Blob;
  filename?: string;
  error?: GatewayErrorShape;
}

export function newIdempotencyKey(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c && typeof c.randomUUID === "function") return c.randomUUID();
  // Deterministic-enough fallback for non-secure test environments only.
  const rnd = () => Math.floor(Math.random() * 0xffffffff).toString(16).padStart(8, "0");
  return `${rnd()}-${rnd()}-4${rnd().slice(1)}-a${rnd().slice(1)}-${rnd()}${rnd()}`;
}

function defaultStatusError(status: number): GatewayErrorShape {
  if (status === 400) return { code: "validation_error", message: "That request wasn't valid.", retryable: false, status };
  if (status === 401) return { code: "unauthorized_run", message: "This research run could not be accessed.", retryable: false, status };
  if (status === 404) return { code: "not_found", message: "This research run was not found.", retryable: false, status };
  if (status === 409) return { code: "invalid_state", message: "That action isn't available right now.", retryable: false, status };
  if (status === 422) return { code: "validation_error", message: "Check the highlighted fields and try again.", retryable: false, status };
  if (status === 503) return { code: "pdf_unavailable", message: "The service is temporarily unavailable. Try again.", retryable: true, status };
  return { code: "internal_error", message: "Something went wrong. Try again.", retryable: true, status };
}

function networkError(): GatewayErrorShape {
  return {
    code: "provider_unavailable",
    message: "Could not reach the research service. Check your connection and try again.",
    retryable: true,
    recoveryAction: "retry",
    status: 0,
  };
}

export class RunGateway {
  private readonly baseUrl: string;
  private readonly fetchImpl: typeof fetch;

  constructor(baseUrl: string = runtimeBaseUrl(), fetchImpl?: typeof fetch) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.fetchImpl = fetchImpl ?? ((input, init) => globalThis.fetch(input, init));
  }

  private url(path: string): string {
    return `${this.baseUrl}${path}`;
  }

  private authHeaders(capability: string, extra: Record<string, string> = {}): Record<string, string> {
    // The ONLY place the run capability is attached: Authorization Bearer.
    return { ...extra, Authorization: `Bearer ${capability}` };
  }

  private async parseError(res: Response): Promise<GatewayApiError> {
    try {
      const body: unknown = await res.json();
      const parsed = ErrorEnvelopeSchema.safeParse(body);
      if (parsed.success) {
        const e = parsed.data.error;
        return new GatewayApiError({
          code: e.code,
          message: e.message,
          retryable: e.retryable,
          recoveryAction: e.recovery_action,
          fields: e.fields,
          status: res.status,
        });
      }
    } catch {
      /* fall back to status-derived safe copy */
    }
    return new GatewayApiError(defaultStatusError(res.status));
  }

  private async request(
    path: string,
    init: RequestInit,
    _capability: string | null = null,
    parseErrorOnFailure = true,
  ): Promise<Response> {
    try {
      const res = await this.fetchImpl(this.url(path), init);
      if (!res.ok && parseErrorOnFailure) throw await this.parseError(res);
      return res;
    } catch (err) {
      if (err instanceof GatewayApiError) throw err;
      throw new GatewayApiError(networkError());
    }
  }

  private postInit(capability: string | null, body: unknown, idempotencyKey: string): RequestInit {
    const headers: Record<string, string> = {
      "content-type": "application/json",
      "Idempotency-Key": idempotencyKey,
    };
    if (capability) Object.assign(headers, this.authHeaders(capability));
    return { method: "POST", headers, body: JSON.stringify(body) };
  }

  private getInit(capability: string): RequestInit {
    return { method: "GET", headers: this.authHeaders(capability, { accept: "application/json" }) };
  }

  async createRun(input: CreateRunRequest, opts: RequestOptions = {}): Promise<CreateRunResponse> {
    const body: Record<string, string> = { idea: input.idea };
    if (input.objectives && input.objectives.trim().length > 0) body.objectives = input.objectives;
    if (input.constraints && input.constraints.trim().length > 0) body.constraints = input.constraints;
    if (input.place && input.place.trim().length > 0) body.place = input.place;
    const res = await this.request(
      "/runs",
      this.postInit(null, body, opts.idempotencyKey ?? newIdempotencyKey()),
      null,
    );
    return CreateRunResponseSchema.parse(await res.json());
  }

  async getState(capability: string): Promise<RunState> {
    const res = await this.request("/runs/state", this.getInit(capability), capability);
    return RunStateSchema.parse(await res.json());
  }

  async getReport(capability: string): Promise<ReportView> {
    const res = await this.request("/runs/report", this.getInit(capability), capability);
    return ReportViewSchema.parse(await res.json());
  }

  async getEvidence(capability: string): Promise<EvidenceViewResponse> {
    const res = await this.request("/runs/evidence", this.getInit(capability), capability);
    return EvidenceViewResponseSchema.parse(await res.json());
  }

  async approvePlan(capability: string, planVersion?: number, opts: RequestOptions = {}): Promise<ApprovalResult> {
    const body = typeof planVersion === "number" ? { plan_version: planVersion } : {};
    const res = await this.request(
      "/runs/plan/approve",
      this.postInit(capability, body, opts.idempotencyKey ?? newIdempotencyKey()),
      capability,
    );
    return ApprovalResultSchema.parse(await res.json());
  }

  async rejectPlan(capability: string, opts: RequestOptions = {}): Promise<RejectResult> {
    const res = await this.request(
      "/runs/plan/reject",
      this.postInit(capability, {}, opts.idempotencyKey ?? newIdempotencyKey()),
      capability,
    );
    return RejectResultSchema.parse(await res.json());
  }

  async retryRun(capability: string, opts: RequestOptions = {}): Promise<RetryRunResponse> {
    const res = await this.request(
      "/runs/retry",
      this.postInit(capability, {}, opts.idempotencyKey ?? newIdempotencyKey()),
      capability,
    );
    return RetryRunResponseSchema.parse(await res.json());
  }

  async deleteRun(capability: string, opts: RequestOptions = {}): Promise<DeleteResult> {
    const res = await this.request(
      "/runs/delete",
      this.postInit(capability, {}, opts.idempotencyKey ?? newIdempotencyKey()),
      capability,
    );
    return DeleteResultSchema.parse(await res.json());
  }

  async exportPdf(
    capability: string,
    reportId: string,
    opts: RequestOptions & { depth?: "short" | "deep" } = {},
  ): Promise<PdfExportOutcome> {
    const body = { report_id: reportId, depth: opts.depth ?? "deep" };
    try {
      const res = await this.fetchImpl(
        this.url("/runs/pdf-export"),
        this.postInit(capability, body, opts.idempotencyKey ?? newIdempotencyKey()),
      );
      if (!res.ok) {
        const err = await this.parseError(res);
        return { ok: false, error: { code: err.code, message: err.message, retryable: err.retryable, status: err.status } };
      }
      const type = res.headers.get("content-type") ?? "";
      if (!type.toLowerCase().includes("application/pdf")) {
        return {
          ok: false,
          error: { code: "pdf_unavailable", message: "The PDF couldn't be prepared. Try again.", retryable: true, status: res.status },
        };
      }
      const blob = await res.blob();
      const disposition = res.headers.get("content-disposition") ?? "";
      const match = /filename="?([^";]+)"?/i.exec(disposition);
      let filename = match?.[1] ? sanitizeFilename(match[1]) : "sbdc-research-report.pdf";
      // Never let a server-supplied filename leak the run capability.
      if (filename.includes(capability) || capability.length > 0 && filename.includes(capability.slice(0, 12))) {
        filename = "sbdc-research-report.pdf";
      }
      return { ok: true, blob, filename };
    } catch {
      return { ok: false, error: networkError() };
    }
  }
}

function sanitizeFilename(name: string): string {
  const base = name.replace(/[\\/:*?"<>|]/g, "").trim();
  if (!base || !base.toLowerCase().endsWith(".pdf")) return "sbdc-research-report.pdf";
  return base;
}

/** Save PDF bytes with an explicit user-visible download; never uses run ID in filename. */
export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
