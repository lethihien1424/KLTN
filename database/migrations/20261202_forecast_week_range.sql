-- Existing PostgreSQL volumes retain the old 4/8-week checks even after
-- init SQL changes. Match DuBaoRequest and the current init schema (1..8).
-- Only replace these checks; preserve all forecast/history/evaluation rows.
BEGIN;
SELECT pg_advisory_xact_lock(20261202, 1);
SET LOCAL lock_timeout = '10s';

ALTER TABLE public.lich_su_du_bao
    DROP CONSTRAINT IF EXISTS lich_su_du_bao_so_tuan_du_bao_check,
    ADD CONSTRAINT lich_su_du_bao_so_tuan_du_bao_check
        CHECK (so_tuan_du_bao BETWEEN 1 AND 8);

ALTER TABLE public.danh_gia_mo_hinh
    DROP CONSTRAINT IF EXISTS danh_gia_mo_hinh_horizon_check,
    ADD CONSTRAINT danh_gia_mo_hinh_horizon_check
        CHECK (horizon BETWEEN 1 AND 8);

CREATE TABLE IF NOT EXISTS public.schema_migrations (
    version VARCHAR(100) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO public.schema_migrations(version)
VALUES ('20261202_forecast_week_range') ON CONFLICT DO NOTHING;
COMMIT;
