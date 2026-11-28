"""Read-only inventory of technical source markers in persisted text/JSON."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.core.database import engine

PATTERN = r'MO_PHONG|PURCHASE_BATCH_[A-Z0-9_]+|SHA256\s*[=:]|THESIS_SIM_[A-Z0-9_]+|MO_PHONG_KIEM_THU|TEST_ONLY|TEST_FIXTURE'


def run():
    result = []
    with Session(engine) as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        columns = db.execute(text("""SELECT table_name,column_name,data_type FROM information_schema.columns
            WHERE table_schema='public' AND data_type IN ('text','character varying','json','jsonb')
            AND table_name NOT IN ('users','note_provenance') ORDER BY table_name,column_name""")).all()
        quote = db.bind.dialect.identifier_preparer.quote
        for table, column, kind in columns:
            if any(word in column.lower() for word in ('password', 'mat_khau', 'secret', 'token')):
                continue
            target = f'public.{quote(table)}'
            expr = f'CAST({quote(column)} AS TEXT)'
            count = db.scalar(text(f'SELECT count(*) FROM {target} WHERE {expr} ~* :pattern'), {'pattern': PATTERN})
            if count:
                samples = []
                if column in ('ghi_chu', 'ly_do', 'ly_do_khong_nhan', 'ma_tham_chieu', 'tham_chieu', 'bo_du_lieu', 'mo_ta'):
                    values = db.scalars(text(f'SELECT DISTINCT left({expr}, 600) FROM {target} WHERE {expr} ~* :pattern LIMIT 4'), {'pattern': PATTERN})
                    # Audit JSON may contain unrelated user information: report only markers there.
                    samples = list(values) if kind not in ('json', 'jsonb') and column != 'mo_ta' else []
                result.append(dict(table=table, column=column, count=count, samples=samples))
        db.rollback()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    run()
