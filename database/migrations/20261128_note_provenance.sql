-- Additive only: no rewrite/backfill/delete of existing business notes/history.
BEGIN;
CREATE TABLE IF NOT EXISTS note_provenance (
    id VARCHAR(32) PRIMARY KEY,
    source_table VARCHAR(80) NOT NULL,
    source_key TEXT NOT NULL,
    field_name VARCHAR(80) NOT NULL,
    raw_value TEXT NOT NULL,
    technical_metadata JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_note_provenance_source ON note_provenance(source_table, source_key);
COMMIT;
