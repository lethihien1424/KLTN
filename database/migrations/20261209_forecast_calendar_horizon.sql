-- Weekly requests allow up to 52 weeks. Calendar periods use the API's
-- 54-week storage bound. Backtesting retains its separate 8-week limit.
BEGIN;
SET LOCAL lock_timeout = '10s';
SELECT pg_advisory_xact_lock(20261202, 1);

ALTER TABLE public.lich_su_du_bao
    DROP CONSTRAINT IF EXISTS lich_su_du_bao_so_tuan_du_bao_check,
    ADD CONSTRAINT lich_su_du_bao_so_tuan_du_bao_check
        CHECK (so_tuan_du_bao BETWEEN 1 AND 54);

CREATE TABLE IF NOT EXISTS public.schema_migrations (
    version VARCHAR(100) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO public.schema_migrations (version)
VALUES ('20261209_forecast_calendar_horizon') ON CONFLICT DO NOTHING;
COMMIT;
