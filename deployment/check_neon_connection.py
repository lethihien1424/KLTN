"""Check saved Neon URLs read-only, without logging URLs or database contents."""
import argparse
import json
from pathlib import Path
import sys

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--direct-output", type=Path)
    args = parser.parse_args()
    values = dotenv_values(args.env_file)
    report = {"passed": False, "connections": {}}
    direct = None
    try:
        for name in ("DATABASE_URL", "DATABASE_URL_UNPOOLED"):
            raw = values.get(name)
            if not raw:
                raise ValueError("Required connection variable is missing")
            url = make_url(raw)
            if not url.host or not url.host.endswith((".neon.tech", ".neon.build")):
                raise ValueError("Expected a Neon endpoint")
            if url.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
                raise ValueError("SSL must be required")
            pooled = "-pooler." in url.host
            if name == "DATABASE_URL_UNPOOLED":
                if pooled:
                    raise ValueError("Migration connection must be direct")
                direct = raw
            engine = create_engine(url.set(drivername="postgresql+psycopg2"),
                                   poolclass=NullPool, connect_args={"connect_timeout":20})
            try:
                with engine.connect() as conn:
                    conn.execute(text("SET TRANSACTION READ ONLY"))
                    # On pooled connections pg_stat_ssl describes PgBouncer's
                    # upstream link, not the client's TLS session. Check libpq.
                    ssl = conn.connection.driver_connection.info.ssl_in_use
                    count = conn.execute(text("SELECT count(*) FROM pg_tables WHERE schemaname='public'")).scalar_one()
                    if not ssl:
                        raise ValueError("Database connection did not negotiate SSL")
                    report["connections"][name] = dict(connected=True, ssl=True, pooled=pooled,
                                                       public_table_count=count)
            finally:
                engine.dispose()
        if args.direct_output and direct:
            args.direct_output.parent.mkdir(parents=True, exist_ok=True)
            args.direct_output.write_text("DATABASE_URL=" + direct + "\n", encoding="utf-8")
            args.direct_output.chmod(0o600)
        report["passed"] = True
    except Exception as exc:
        report["error_type"] = type(exc).__name__
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
