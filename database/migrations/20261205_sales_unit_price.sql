-- Match the current init schema/model: don_gia is the PRE-discount unit price.
-- Legacy databases still call it gia_goc. Preserve every legacy column and row.
-- Apply only to the restored demo database, never implicitly at API startup.
BEGIN;
SELECT pg_advisory_xact_lock(20261205, 1);
SET LOCAL lock_timeout = '10s';
LOCK TABLE public.lich_su_tieu_thu IN SHARE ROW EXCLUSIVE MODE;

CREATE TEMP TABLE sales_before_unit_price_migration ON COMMIT DROP AS
SELECT count(*) AS rows,
       md5(coalesce(jsonb_agg(to_jsonb(s) - 'don_gia' ORDER BY ma_lich_su),'[]'::jsonb)::text) AS fingerprint
FROM public.lich_su_tieu_thu s;

ALTER TABLE public.lich_su_tieu_thu ADD COLUMN IF NOT EXISTS don_gia NUMERIC(15,2);
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema='public' AND table_name='lich_su_tieu_thu' AND column_name='gia_goc') THEN
        UPDATE public.lich_su_tieu_thu SET don_gia=gia_goc WHERE don_gia IS NULL;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint
                   WHERE conrelid='public.lich_su_tieu_thu'::regclass AND conname='ck_lstt_don_gia_nonnegative') THEN
        ALTER TABLE public.lich_su_tieu_thu ADD CONSTRAINT ck_lstt_don_gia_nonnegative
            CHECK (don_gia IS NULL OR don_gia >= 0);
    END IF;
    IF (SELECT rows FROM sales_before_unit_price_migration) <>
       (SELECT count(*) FROM public.lich_su_tieu_thu) OR
       (SELECT fingerprint FROM sales_before_unit_price_migration) <>
       (SELECT md5(coalesce(jsonb_agg(to_jsonb(s) - 'don_gia' ORDER BY ma_lich_su),'[]'::jsonb)::text)
        FROM public.lich_su_tieu_thu s) THEN
        RAISE EXCEPTION 'Legacy sales preservation check failed';
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS public.schema_migrations (
    version VARCHAR(100) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO public.schema_migrations(version)
VALUES ('20261205_sales_unit_price') ON CONFLICT DO NOTHING;
COMMIT;
