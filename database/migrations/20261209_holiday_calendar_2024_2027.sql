-- Calendar synchronized from the authorized local dataset, 2024 through 2027.
-- Existing unrelated holidays are preserved. Conflicting identities abort.
BEGIN;
SET LOCAL lock_timeout = '10s';
SELECT pg_advisory_xact_lock(20261209, 34);
LOCK TABLE public.ngay_le IN SHARE ROW EXCLUSIVE MODE;

CREATE TEMP TABLE expected_forecast_holidays (
    ma_ngay_le VARCHAR(20) PRIMARY KEY,
    ten_ngay_le VARCHAR(150) NOT NULL,
    ngay_bat_dau DATE NOT NULL,
    ngay_ket_thuc DATE NOT NULL,
    loai_ngay_le VARCHAR(50) NOT NULL
) ON COMMIT DROP;
INSERT INTO expected_forecast_holidays VALUES
    ('NGLE0001', 'Tết Dương lịch', DATE '2026-01-01', DATE '2026-01-04', 'TET'),
    ('NGLE0002', 'Tết Nguyên đán Bính Ngọ', DATE '2026-02-14', DATE '2026-02-22', 'TET'),
    ('NGLE0003', 'Giỗ Tổ Hùng Vương', DATE '2026-04-25', DATE '2026-04-27', 'NGAY_LE'),
    ('NGLE0004', 'Ngày Chiến thắng 30/4', DATE '2026-04-30', DATE '2026-05-03', 'NGAY_LE'),
    ('NGLE0005', 'Ngày Quốc tế Lao động 1/5', DATE '2026-05-01', DATE '2026-05-03', 'NGAY_LE'),
    ('NGLE0006', 'Quốc khánh', DATE '2026-08-29', DATE '2026-09-02', 'NGAY_LE'),
    ('NGLE0007', 'Tết Dương lịch', DATE '2025-01-01', DATE '2025-01-01', 'TET'),
    ('NGLE0008', 'Tết Nguyên đán Ất Tỵ', DATE '2025-01-25', DATE '2025-02-02', 'TET'),
    ('NGLE0009', 'Giỗ Tổ Hùng Vương', DATE '2025-04-05', DATE '2025-04-07', 'NGAY_LE'),
    ('NGLE0010', 'Ngày Chiến thắng 30/4', DATE '2025-04-30', DATE '2025-05-04', 'NGAY_LE'),
    ('NGLE0011', 'Ngày Quốc tế Lao động 1/5', DATE '2025-05-01', DATE '2025-05-04', 'NGAY_LE'),
    ('NGLE0012', 'Quốc khánh', DATE '2025-08-30', DATE '2025-09-02', 'NGAY_LE'),
    ('NGLE0013', 'Tết Trung thu 2025', DATE '2025-10-06', DATE '2025-10-06', 'SU_KIEN'),
    ('NGLE0014', 'Tết Trung thu 2026', DATE '2026-09-25', DATE '2026-09-25', 'SU_KIEN'),
    ('NGLE0015', 'Giáng sinh 2025', DATE '2025-12-25', DATE '2025-12-25', 'SU_KIEN'),
    ('NGLE0016', 'Giáng sinh 2026', DATE '2026-12-25', DATE '2026-12-25', 'SU_KIEN'),
    ('NGLE0017', 'Tết Dương lịch', DATE '2027-01-01', DATE '2027-01-03', 'TET'),
    ('NGLE0018', 'Tết Nguyên đán Đinh Mùi', DATE '2027-02-04', DATE '2027-02-10', 'TET'),
    ('NGLE0019', 'Giỗ Tổ Hùng Vương', DATE '2027-04-16', DATE '2027-04-18', 'NGAY_LE'),
    ('NGLE0020', 'Ngày Chiến thắng 30/4', DATE '2027-04-30', DATE '2027-04-30', 'NGAY_LE'),
    ('NGLE0021', 'Ngày Quốc tế Lao động 1/5', DATE '2027-05-01', DATE '2027-05-03', 'NGAY_LE'),
    ('NGLE0022', 'Quốc khánh', DATE '2027-09-02', DATE '2027-09-05', 'NGAY_LE'),
    ('NGLE0023', 'Tết Trung thu 2027', DATE '2027-09-15', DATE '2027-09-15', 'SU_KIEN'),
    ('NGLE0024', 'Giáng sinh 2027', DATE '2027-12-25', DATE '2027-12-25', 'SU_KIEN'),
    ('NGLE0025', 'Ngày Tổ quốc tri ân', DATE '2027-07-27', DATE '2027-07-27', 'NGAY_LE'),
    ('NGLE0026', 'Ngày Văn hóa Việt Nam', DATE '2027-11-24', DATE '2027-11-24', 'NGAY_LE'),
    ('NGLE0027', 'Tết Dương lịch', DATE '2024-01-01', DATE '2024-01-01', 'TET'),
    ('NGLE0028', 'Tết Nguyên đán Giáp Thìn', DATE '2024-02-08', DATE '2024-02-14', 'TET'),
    ('NGLE0029', 'Giỗ Tổ Hùng Vương', DATE '2024-04-18', DATE '2024-04-18', 'NGAY_LE'),
    ('NGLE0030', 'Ngày Chiến thắng 30/4', DATE '2024-04-30', DATE '2024-04-30', 'NGAY_LE'),
    ('NGLE0031', 'Ngày Quốc tế Lao động 1/5', DATE '2024-05-01', DATE '2024-05-01', 'NGAY_LE'),
    ('NGLE0032', 'Quốc khánh', DATE '2024-08-31', DATE '2024-09-03', 'NGAY_LE'),
    ('NGLE0033', 'Tết Trung thu 2024', DATE '2024-09-17', DATE '2024-09-17', 'SU_KIEN'),
    ('NGLE0034', 'Giáng sinh 2024', DATE '2024-12-25', DATE '2024-12-25', 'SU_KIEN');

DO $calendar$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.ngay_le actual
        JOIN expected_forecast_holidays expected USING (ma_ngay_le)
        WHERE ROW(actual.ten_ngay_le,actual.ngay_bat_dau,actual.ngay_ket_thuc,actual.loai_ngay_le)
            IS DISTINCT FROM ROW(expected.ten_ngay_le,expected.ngay_bat_dau,expected.ngay_ket_thuc,expected.loai_ngay_le)
    ) THEN
        RAISE EXCEPTION 'Holiday identity conflict; reconcile before applying this migration';
    END IF;
    IF EXISTS (
        SELECT 1 FROM public.ngay_le actual JOIN expected_forecast_holidays expected
        ON actual.ten_ngay_le=expected.ten_ngay_le
        AND actual.ngay_bat_dau=expected.ngay_bat_dau
        AND actual.ngay_ket_thuc=expected.ngay_ket_thuc
        AND actual.loai_ngay_le=expected.loai_ngay_le
        WHERE actual.ma_ngay_le<>expected.ma_ngay_le
    ) THEN
        RAISE EXCEPTION 'Holiday exists under another ID; reconcile foreign keys first';
    END IF;
END
$calendar$;

INSERT INTO public.ngay_le
    (ma_ngay_le,ten_ngay_le,ngay_bat_dau,ngay_ket_thuc,loai_ngay_le)
SELECT ma_ngay_le,ten_ngay_le,ngay_bat_dau,ngay_ket_thuc,loai_ngay_le
FROM expected_forecast_holidays
ON CONFLICT (ma_ngay_le) DO NOTHING;

-- ALTER SEQUENCE RESTART is transactional. Preserve an already advanced next ID.
DO $sequence$
DECLARE
    previous_value BIGINT;
    previous_called BOOLEAN;
    required_next BIGINT;
BEGIN
    SELECT last_value,is_called INTO previous_value,previous_called
    FROM public.ngay_le_seq;
    SELECT GREATEST(
        COALESCE(MAX(substring(ma_ngay_le FROM 5)::BIGINT),0)+1,
        previous_value + CASE WHEN previous_called THEN 1 ELSE 0 END
    ) INTO required_next
    FROM public.ngay_le WHERE ma_ngay_le ~ '^NGLE[0-9]+$';
    EXECUTE format('ALTER SEQUENCE public.ngay_le_seq RESTART WITH %s',required_next);
END
$sequence$;

CREATE TABLE IF NOT EXISTS public.schema_migrations (
    version VARCHAR(100) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO public.schema_migrations (version)
VALUES ('20261209_holiday_calendar_2024_2027') ON CONFLICT DO NOTHING;
COMMIT;
