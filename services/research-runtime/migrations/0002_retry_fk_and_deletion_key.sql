-- 0002_retry_fk_and_deletion_key.sql — forward migration for retry links and deletion keys.
-- Rationale: deleting a failed planning run that has a linked retry child must not
-- fail on the self-referencing foreign key, so retry_of_run_id becomes ON DELETE
-- SET NULL. Deletion Idempotency-Key uniqueness is scoped per tombstone
-- (capability_digest), matching the per-run (operation, run) idempotency scope so
-- the same client key value can delete a different run.

ALTER TABLE research_run
    DROP CONSTRAINT IF EXISTS research_run_retry_of_run_id_fkey;

ALTER TABLE research_run
    ADD CONSTRAINT research_run_retry_of_run_id_fkey
    FOREIGN KEY (retry_of_run_id) REFERENCES research_run(run_id)
    ON DELETE SET NULL;

DROP INDEX IF EXISTS uq_deletion_idempotency_key;

CREATE UNIQUE INDEX IF NOT EXISTS uq_deletion_idempotency_scope
    ON run_deletion_record (capability_digest, delete_idempotency_key)
    WHERE delete_idempotency_key IS NOT NULL;
