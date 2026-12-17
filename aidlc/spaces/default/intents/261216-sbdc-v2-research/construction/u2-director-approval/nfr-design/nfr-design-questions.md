# NFR Design Questions — u2-director-approval

## Context and Scope

- **Unit:** `u2-director-approval` (U2, embedded module in U1-owned Python runtime; depends on U1).
- **Inputs:** U2 NFR requirements (`performance-requirements.md`, `security-requirements.md`, `scalability-requirements.md`, `reliability-requirements.md` NFR2.6–NFR8.11, `observability-requirements.md`, `tech-stack-decisions.md`), `functional-spec.md`/`rules.md`/`entities.md`, `contract-summary.md` (C-02/C-03/C-13/C-14/C-18), and the U1 NFR Design baseline.
- **Purpose:** choose concrete design patterns for performance, security, scalability, reliability, observability, and logical components. Already settled and not re-asked: embedded in U1 process with no new infrastructure; ProviderGateway owns 30 s/3-attempt retry; psycopg 3 PostgreSQL repositories with simple SQL migrations; in-process metrics + allowlisted JSON logs; no Redis/S3/Celery/OpenTelemetry/SaaS; no browser-storage writes by U2; U6 owns UI/NFR6; ≥80% coverage, BDD, Ruff/Black, mypy strict.
- **Open design point:** how U1/U2 ports compose durable plan/approval writes (NFR2.6–NFR2.8 and the plan-commit/transition crash window).

## Q1. [architect] How should durable plan persistence and approval/rejection decisions span U1 and U2 repository ports so acknowledged state is atomic and crash-safe?

Context: U2 owns `ResearchPlan`/`PlanTask` via `PlanRepository` (C-14), while U1 owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent` via its ports (C-13/C-03) and coordinates orchestration. NFR2.6–NFR2.8 require RPO 0 and no partial plan/decision/state/lifecycle combinations; the plan-commit → run transition → checkpoint → `plan_ready` window and the approval decision → plan status → run transition → checkpoint → event sequence must not leave inconsistent halves on a crash.

A. One U1-managed database transaction (unit-of-work) spans U1's and U2's repository ports: U2 `PlanRepository` operations accept the shared transaction/connection context additively (no new tables, no ownership transfer); the transaction atomically commits (a) plan + all PlanTasks + run transition `planning -> awaiting_approval` + `plan_ready_awaiting_approval` checkpoint + `plan_ready` event, and (b) approve/reject decision + plan status + run transition + checkpoint + event. If the transaction fails/rolls back, no partial state or acknowledged output exists. As defense-in-depth, startup/resume detection also handles any committed plan found for a run still in `planning` (completes transition/checkpoint/event once without re-planning or `plan_failed`). (Recommended)
B. Each repository port commits its own transaction; rely only on resume-time detection/repair to finish the run transition/checkpoint/event after a crash between commits (no shared transaction).
C. Use an async background reconciler/outbox queue to eventually finish transitions after separate commits (adds a new component/queue not present in U1).
D. Let U2 write `ResearchRun`, `WorkflowCheckpoint`, and `RunEvent` directly in its own transaction alongside plan/tasks (violates single ownership; U1 remains sole lifecycle authority).

[Answer]: A. One U1-managed database transaction (unit-of-work) spans U1's and U2's repository ports: U2 PlanRepository operations accept the shared transaction/connection context additively; the transaction atomically commits plan + all PlanTasks + run transition planning -> awaiting_approval + plan_ready_awaiting_approval checkpoint + plan_ready event, and approve/reject decision + plan status + run transition + checkpoint + event; rollback leaves no partial or acknowledged state; startup/resume idempotently completes any committed plan still on a planning run without re-planning or plan_failed. U1 remains sole lifecycle authority/transaction coordinator; no new infrastructure, queue, or ownership transfer. [2026-12-17T22:57:12Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
