"""Executed from an isolated copy by run_material_purchase_flow_checks.ps1."""
import json
from pathlib import Path
import sys
import tempfile
import unittest


def snapshot(engine):
    from sqlalchemy import text
    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))
        tables = connection.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")).scalars().all()
        result = {}
        for table in tables:
            quoted = connection.dialect.identifier_preparer.quote(table)
            result[table] = list(connection.execute(text(
                "SELECT count(*), md5(coalesce(string_agg(row_to_json(t)::text, chr(10) ORDER BY row_to_json(t)::text), '')) FROM public."
                + quoted + " t")).one())
        sequences = connection.execute(text("SELECT sequencename FROM pg_sequences WHERE schemaname='public'")).scalars().all()
        for sequence in sequences:
            quoted = connection.dialect.identifier_preparer.quote(sequence)
            result["sequence:" + sequence] = list(connection.execute(text("SELECT last_value, is_called FROM public." + quoted)).one())
        return result


def run(files):
    with tempfile.TemporaryDirectory(prefix="material-purchase-flow-") as folder:
        for name, source in files.items():
            path = Path(folder, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source, encoding="utf-8")
        sys.path.insert(0, str(Path(folder, "backend")))
        sys.path.insert(0, str(Path(folder, "backend/tests")))
        from src.core.database import engine
        from sqlalchemy import text
        before = snapshot(engine)
        with engine.connect() as connection:
            schemas_before = set(connection.execute(text("SELECT nspname FROM pg_namespace")).scalars())
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromNames(["test_material_purchase_flow", "test_sales_delivery_date"]))
        after = snapshot(engine)
        with engine.connect() as connection:
            schemas_after = set(connection.execute(text("SELECT nspname FROM pg_namespace")).scalars())
        report = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
            skipped=len(result.skipped), changed_public_objects=[name for name in before if before[name] != after.get(name)],
            leftover_test_schemas=sorted((schemas_after - schemas_before)), before=before, after=after)
        print(json.dumps(report), flush=True)
        engine.dispose()
        return 0 if result.wasSuccessful() and not report["changed_public_objects"] and not report["leftover_test_schemas"] else 1


if __name__ == "__main__":
    sys.exit(run(json.load(sys.stdin)))
