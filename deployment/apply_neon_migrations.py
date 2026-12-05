"""Apply the single verified missing migration to a restored Neon target."""
import argparse
import json
from pathlib import Path
import sys

from audit_database import audit, connection


def snapshot():
    conn = connection(neon=True)
    try:
        return audit(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sql-file", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    before = snapshot()
    version = "20261205_sales_unit_price"
    missing = not any(row[0]=="lich_su_tieu_thu" and row[1]=="don_gia" for row in before["schema"]["columns"])
    if missing:
        if args.sql_file.name != version+".sql" or version in before["migrations"]:
            raise ValueError("Migration file or ledger does not match the missing schema")
        conn = connection(neon=True)
        try:
            conn.autocommit = True
            with conn.cursor() as cursor:
                cursor.execute(args.sql_file.read_text(encoding="utf-8-sig"))
        finally:
            conn.close()
    after = snapshot()
    checks = dict(
        business_counts_preserved=all(after["tables"].get(k)==v for k,v in before["tables"].items() if k!="schema_migrations"),
        sequences_preserved=after["sequences"]==before["sequences"],
        id_sequences_safe=all(row["safe"] for row in after["generated_id_checks"]+after["serial_checks"]),
        price_column_present=any(row[0]=="lich_su_tieu_thu" and row[1]=="don_gia" for row in after["schema"]["columns"]),
        ledger_correct=not missing or (after["migrations"]==sorted(before["migrations"]+[version]) and after["tables"]["schema_migrations"]==before["tables"]["schema_migrations"]+1),
    )
    report = dict(passed=all(checks.values()),migration=version if missing else None,checks=checks,
                  before_counts=before["tables"],after=after)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    print(json.dumps(dict(passed=report["passed"],migration=report["migration"],checks=checks)))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"Target migration failed ({type(exc).__name__}); private database details suppressed",file=sys.stderr)
        sys.exit(1)
