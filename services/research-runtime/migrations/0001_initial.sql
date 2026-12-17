-- 0001_initial.sql — U1 walking-skeleton schema (forward-only, idempotent-safe).
-- Every table/column is sourced from functional-design/entities.md; indexes and
-- constraints enforce the entity and NFR-design guards (one active run,
-- idempotency scoping, deletion tombstones, ordered events/checkpoints).

CREATE TABLE IF NOT EXISTS research_run (
    run_id TEXT PRIMARY KEY,
    idea_text TEXT NOT NULL,
    objectives TEXT NOT NULL DEFAULT '',
    constraints TEXT NOT NULL DEFAULT '',
    place TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL DEFAULT 'submitted',
    history_status TEXT NOT NULL DEFAULT 'Planning',
    approved_plan_version INTEGER,
    report_id TEXT,
    outcome TEXT,
    failure_code TEXT,
    failure_stage TEXT,
    failure_reason TEXT,
    retry_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    limitations_notice TEXT,
    deletion_state TEXT NOT NULL DEFAULT 'none',
    completion_duration_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    retry_of_run_id TEXT REFERENCES research_run(run_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_research_run_single_active
    ON research_run ((1))
    WHERE lifecycle_state IN (
        'submitted', 'planning', 'awaiting_approval', 'executing', 'auditing', 'reworking'
    );

CREATE TABLE IF NOT EXISTS approval_decision (
    approval_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE REFERENCES research_run(run_id),
    decision TEXT NOT NULL,
    decided_at TIMESTAMPTZ NOT NULL,
    plan_version INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS workflow_checkpoint (
    checkpoint_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    thread_id TEXT NOT NULL,
    checkpoint_sequence INTEGER NOT NULL,
    step TEXT NOT NULL,
    state_ref TEXT NOT NULL,
    completed_steps TEXT[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE (run_id, checkpoint_sequence)
);

CREATE INDEX IF NOT EXISTS idx_workflow_checkpoint_run_sequence
    ON workflow_checkpoint (run_id, checkpoint_sequence);

CREATE TABLE IF NOT EXISTS run_event (
    event_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    sequence INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    "timestamp" TIMESTAMPTZ NOT NULL,
    payload_summary TEXT NOT NULL,
    tool_invocation_id TEXT,
    UNIQUE (run_id, sequence)
);

CREATE INDEX IF NOT EXISTS idx_run_event_run_sequence
    ON run_event (run_id, sequence);

CREATE TABLE IF NOT EXISTS idempotency_record (
    idempotency_id TEXT PRIMARY KEY,
    operation TEXT NOT NULL,
    run_id TEXT REFERENCES research_run(run_id),
    idempotency_key TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    response_status INTEGER NOT NULL,
    response_body_ref TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_idempotency_scope
    ON idempotency_record (operation, COALESCE(run_id, ''), idempotency_key);

CREATE INDEX IF NOT EXISTS idx_idempotency_lookup
    ON idempotency_record (operation, run_id, idempotency_key);

CREATE TABLE IF NOT EXISTS run_deletion_record (
    deletion_id TEXT PRIMARY KEY,
    capability_digest TEXT NOT NULL UNIQUE,
    run_id TEXT REFERENCES research_run(run_id) ON DELETE SET NULL,
    state TEXT NOT NULL,
    deleted_categories TEXT[] NOT NULL DEFAULT '{}',
    remaining_categories TEXT[] NOT NULL DEFAULT '{}',
    delete_idempotency_key TEXT,
    started_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    purge_after TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_deletion_idempotency_key
    ON run_deletion_record (delete_idempotency_key)
    WHERE delete_idempotency_key IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_run_deletion_record_state
    ON run_deletion_record (state);

CREATE TABLE IF NOT EXISTS research_plan (
    plan_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE REFERENCES research_run(run_id),
    plan_version INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS plan_task (
    plan_task_id TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL REFERENCES research_plan(plan_id),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    capability TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE (plan_id, sequence)
);

CREATE TABLE IF NOT EXISTS market_intelligence_execution (
    execution_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    plan_task_id TEXT NOT NULL REFERENCES plan_task(plan_task_id),
    status TEXT NOT NULL,
    attempt INTEGER NOT NULL DEFAULT 1,
    error TEXT,
    evidence_record_ids TEXT[] NOT NULL DEFAULT '{}',
    retry_state TEXT NOT NULL DEFAULT 'none',
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS competitor_intelligence_execution (
    execution_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    plan_task_id TEXT NOT NULL REFERENCES plan_task(plan_task_id),
    status TEXT NOT NULL,
    attempt INTEGER NOT NULL DEFAULT 1,
    error TEXT,
    evidence_record_ids TEXT[] NOT NULL DEFAULT '{}',
    retry_state TEXT NOT NULL DEFAULT 'none',
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS tool_invocation (
    invocation_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    tool_name TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    summary TEXT,
    error TEXT
);

CREATE TABLE IF NOT EXISTS evidence_record (
    evidence_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    source_url TEXT NOT NULL,
    source_title TEXT NOT NULL,
    source_type TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL,
    excerpt TEXT NOT NULL,
    raw_excerpt TEXT,
    metadata JSONB,
    dedup_key TEXT NOT NULL,
    independence_key TEXT NOT NULL,
    conflict_status TEXT NOT NULL DEFAULT 'none'
);

CREATE TABLE IF NOT EXISTS claim (
    claim_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    text TEXT NOT NULL,
    classification TEXT NOT NULL DEFAULT 'unknown',
    verification_status TEXT NOT NULL DEFAULT 'unsupported'
);

CREATE TABLE IF NOT EXISTS claim_evidence_link (
    link_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    claim_id TEXT NOT NULL REFERENCES claim(claim_id),
    evidence_id TEXT NOT NULL REFERENCES evidence_record(evidence_id),
    relationship_type TEXT NOT NULL,
    independence_assessment TEXT NOT NULL,
    UNIQUE (claim_id, evidence_id, relationship_type)
);

CREATE TABLE IF NOT EXISTS audit_finding (
    finding_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    claim_id TEXT NOT NULL REFERENCES claim(claim_id),
    cycle INTEGER NOT NULL CHECK (cycle >= 0 AND cycle <= 2),
    issue_type TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'material',
    required_evidence TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS rework_cycle (
    rework_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES research_run(run_id),
    cycle_number INTEGER NOT NULL CHECK (cycle_number >= 1 AND cycle_number <= 2),
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    outcome TEXT,
    UNIQUE (run_id, cycle_number)
);

CREATE TABLE IF NOT EXISTS report (
    report_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE REFERENCES research_run(run_id),
    outcome TEXT NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL,
    limitations_notice TEXT
);

CREATE TABLE IF NOT EXISTS report_section (
    section_id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES report(report_id),
    section_type TEXT NOT NULL,
    content TEXT NOT NULL,
    citation_evidence_ids TEXT[] NOT NULL DEFAULT '{}',
    UNIQUE (report_id, section_type)
);

CREATE TABLE IF NOT EXISTS pdf_export (
    export_id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL REFERENCES report(report_id),
    filename TEXT NOT NULL,
    status TEXT NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL
);
