"""Read-only database audit. Run inside the backend image; never prints a DSN.

Source: existing app settings. Neon: pass DATABASE_URL via --env-file and --neon.
No application startup, DDL, sequence advancement or business writes are run.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import sys

import psycopg2
from psycopg2 import sql
from sqlalchemy.engine import make_url


BUSINESS_TABLES = (
    "users", "roles", "role_permissions", "san_pham", "nguyen_lieu", "cong_thuc",
    "chi_tiet_cong_thuc", "lich_su_tieu_thu", "lich_su_du_bao", "nhu_cau_nguyen_lieu",
    "nha_cung_cap", "nguyen_lieu_nha_cung_cap", "ton_kho_nguyen_lieu", "giao_dich_ton_kho",
    "de_xuat_nhap_hang", "chi_tiet_de_xuat_nhap_hang", "don_mua_nguyen_lieu", "chi_tiet_don_mua",
)


def canonical_schema(schema):
    """Normalize only varchar-literal ANY arrays reserialized by pg_restore.

    PostgreSQL can move the varchar[] -> text[] cast to each literal on restore.
    All other schema text is compared exactly and raw definitions stay in reports.
    """
    result = json.loads(json.dumps(schema))
    members = {tuple(row) for row in result.pop("extension_memberships", [])}
    # pgcrypto 1.4 on PG18 adds this read-only diagnostic. Accept only its
    # exact upstream C binding and verified pgcrypto extension membership;
    # all application functions and every other extension change remain checked.
    fips_definition = ("CREATE OR REPLACE FUNCTION public.fips_mode()\n RETURNS boolean\n"
                       " LANGUAGE c\n PARALLEL SAFE STRICT\n"
                       "AS '$libdir/pgcrypto', $function$pg_check_fipsmode$function$\n")
    result["functions"] = [row for row in result["functions"] if not (
        (row[0],row[1],"pgcrypto") in members and row[0]=="fips_mode" and row[1]=="" and row[2]==fips_definition)]
    literal = r"'(?:[^']|'')*'"
    source_array = re.compile(r"ANY \(\(ARRAY\[((?:" + literal + r"::character varying)(?:, " + literal + r"::character varying)*)\]\)::text\[\]\)")
    # PostgreSQL 18 adds NOT NULL entries to pg_constraint; PostgreSQL 16 stores
    # only column nullability. Require the matching column to be NOT NULL, then
    # compare it through the columns section that is shared by both versions.
    not_null = {(row[0], row[1]) for row in result["columns"] if row[3] == "NO"}
    constraints = []
    for row in result["constraints"]:
        if row[2].startswith("NOT NULL "):
            name = row[2][len("NOT NULL "):].strip('"')
            if (row[0], name) not in not_null:
                raise ValueError("NOT NULL constraint disagrees with column metadata")
            continue
        value = source_array.sub(lambda m: "ANY (ARRAY[" + m[1].replace("::character varying", "::text") + "])", row[2])
        value = re.sub(r"\((" + literal + r")::character varying\)::text", r"\1::text", value)
        row[2] = value
        constraints.append(row)
    result["constraints"] = constraints
    return result


def connection(neon=False):
    if neon:
        raw = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL", "")
    else:
        from src.core.config import settings
        raw = settings.database_url
    url = make_url(raw)
    options = dict(url.query)
    if neon:
        if not url.host or not url.host.endswith((".neon.tech", ".neon.build")):
            raise ValueError("Expected a Neon endpoint; refusing another target")
        if "-pooler." in url.host:
            raise ValueError("Use the direct Neon endpoint for migration/audit")
        if options.get("sslmode") not in ("require", "verify-ca", "verify-full"):
            raise ValueError("Neon connection must require SSL")
    return psycopg2.connect(host=url.host, port=url.port or 5432,
        dbname=url.database, user=url.username, password=url.password,
        connect_timeout=20, application_name="milano_deployment_audit", **options)


def audit(conn, fingerprint_business_rows=False):
    conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
    with conn.cursor() as c:
        c.execute("SELECT current_database(), current_setting('server_version_num')::int, "
                  "pg_database_size(current_database()), current_user, "
                  "(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid())")
        db, version, size, role, _server_ssl = c.fetchone()
        # A managed endpoint/pooler may terminate TLS before the SQL backend.
        ssl = conn.info.ssl_in_use
        report = dict(database=db, server_version_num=version, database_bytes=size,
                      role=role, ssl=ssl, tables={}, sequences={}, id_suffix_maxima={})
        c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
        tables = [row[0] for row in c.fetchall()]
        for name in tables:
            c.execute(sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(name)))
            report["tables"][name] = c.fetchone()[0]
        if fingerprint_business_rows:
            c.execute("SET LOCAL TIME ZONE 'UTC'")
            fingerprints = {}
            for name in sorted(set(tables).intersection(BUSINESS_TABLES)):
                c.execute(sql.SQL("""
                    SELECT encode(sha256(convert_to(COALESCE(string_agg(row_hash, ''
                        ORDER BY row_hash COLLATE "C"), ''), 'UTF8')), 'hex')
                    FROM (
                        SELECT encode(sha256(convert_to(to_jsonb(t)::text, 'UTF8')), 'hex') AS row_hash
                        FROM public.{} AS t
                    ) AS rows
                """).format(sql.Identifier(name)))
                fingerprints[name] = c.fetchone()[0]
            report["business_row_fingerprints"] = fingerprints
        c.execute("SELECT extname,extversion FROM pg_extension ORDER BY extname")
        report["extensions"] = c.fetchall()
        c.execute("SELECT rolcreatedb,rolsuper FROM pg_roles WHERE rolname=current_user")
        report["role_capabilities"] = c.fetchone()
        c.execute("SELECT has_schema_privilege(current_user,'public','CREATE')")
        report["can_create_in_public"] = c.fetchone()[0]
        c.execute("SELECT has_database_privilege(current_user,current_database(),'CREATE')")
        report["can_create_in_database"] = c.fetchone()[0]
        c.execute("SELECT e.name,e.default_version,e.installed_version,v.trusted "
                  "FROM pg_available_extensions e JOIN pg_available_extension_versions v "
                  "ON v.name=e.name AND v.version=e.default_version "
                  "WHERE e.name IN ('plpgsql','pgcrypto') ORDER BY e.name")
        report["reviewed_available_extensions"] = [dict(name=n,version=v,installed=i,trusted=t)
            for n,v,i,t in c.fetchall()]
        if "schema_migrations" in tables:
            c.execute("SELECT version FROM public.schema_migrations ORDER BY version")
            report["migrations"] = [row[0] for row in c.fetchall()]
        else:
            report["migrations"] = []
        c.execute("SELECT sequencename,start_value,min_value,max_value,increment_by,cycle "
                  "FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename")
        for name, start, minimum, maximum, increment, cycle in c.fetchall():
            c.execute(sql.SQL("SELECT last_value,is_called FROM public.{}").format(sql.Identifier(name)))
            value, called = c.fetchone()
            report["sequences"][name] = dict(last_value=value, is_called=called,
                next_value=value + increment if called else value, start=start,
                minimum=minimum, maximum=maximum, increment=increment, cycle=cycle)
        c.execute("SELECT tc.table_name,kcu.column_name FROM information_schema.table_constraints tc "
                  "JOIN information_schema.key_column_usage kcu USING(constraint_catalog,constraint_schema,constraint_name) "
                  "WHERE tc.table_schema='public' AND tc.constraint_type='PRIMARY KEY' "
                  "ORDER BY tc.table_name,kcu.ordinal_position")
        for table, column in c.fetchall():
            # Inspect ID suffixes without calling nextval or assuming a prefix.
            c.execute(sql.SQL("SELECT max((substring({}::text from '[0-9]+$'))::numeric) FROM public.{}")
                      .format(sql.Identifier(column), sql.Identifier(table)))
            value = c.fetchone()[0]
            report["id_suffix_maxima"][f"{table}.{column}"] = str(value) if value is not None else None
        schema = {}
        queries = {
            "columns": "SELECT table_name,column_name,data_type,is_nullable,column_default,is_identity,is_generated "
                       "FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position",
            "constraints": "SELECT c.conrelid::regclass::text,c.conname,pg_get_constraintdef(c.oid) "
                           "FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace "
                           "WHERE n.nspname='public' ORDER BY 1,2",
            "functions": "SELECT p.proname,pg_get_function_identity_arguments(p.oid),pg_get_functiondef(p.oid) "
                         "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                         "WHERE n.nspname='public' AND p.prokind='f' ORDER BY 1,2",
            "triggers": "SELECT t.tgrelid::regclass::text,t.tgname,pg_get_triggerdef(t.oid) "
                        "FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid "
                        "JOIN pg_namespace n ON n.oid=c.relnamespace "
                        "WHERE n.nspname='public' AND NOT t.tgisinternal ORDER BY 1,2",
            "extension_memberships": "SELECT p.proname,pg_get_function_identity_arguments(p.oid),e.extname "
                         "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                         "JOIN pg_depend d ON d.objid=p.oid AND d.classid='pg_proc'::regclass AND d.deptype='e' "
                         "JOIN pg_extension e ON d.refobjid=e.oid AND d.refclassid='pg_extension'::regclass "
                         "WHERE n.nspname='public' ORDER BY 1,2,3",
        }
        for key, query in queries.items():
            c.execute(query)
            schema[key] = c.fetchall()
        report["schema"] = schema
        report["schema_sha256"] = hashlib.sha256(json.dumps(schema, default=str, sort_keys=True).encode()).hexdigest()
        # Integer/serial IDs: verify next sequence value exceeds existing values.
        c.execute("SELECT table_name,column_name,pg_get_serial_sequence(format('%I.%I',table_schema,table_name),column_name) "
                  "FROM information_schema.columns WHERE table_schema='public' "
                  "AND data_type IN ('smallint','integer','bigint') ORDER BY table_name,column_name")
        checks = []
        for table, column, seq in c.fetchall():
            if not seq:
                continue
            c.execute(sql.SQL("SELECT max({}) FROM public.{}").format(sql.Identifier(column),sql.Identifier(table)))
            highest = c.fetchone()[0]
            name = seq.rsplit('.', 1)[-1].strip('"')
            next_value = report["sequences"][name]["next_value"]
            checks.append(dict(table=table, column=column, sequence=name, maximum=highest,
                               next_value=next_value, safe=highest is None or next_value > highest))
        report["serial_checks"] = checks
        id_checks = []
        for column in schema["columns"]:
            table, name, _, _, default, *_ = column
            if not default or "nextval" not in default:
                continue
            seq_match = re.search(r"nextval\('([^']+)'::regclass\)", default)
            prefix_match = re.match(r"\('([^']*)'::text \|\|", default)
            width_match = re.search(r"::text, (\d+), '0'::text\)", default)
            if not (seq_match and prefix_match and width_match):
                if column[2] not in ("smallint", "integer", "bigint"):
                    id_checks.append(dict(table=table, column=name, safe=False, reason="Unrecognized sequence default; manual review required"))
                continue
            sequence = seq_match[1].rsplit('.',1)[-1]
            prefix, width = prefix_match[1], int(width_match[1])
            next_value = report["sequences"][sequence]["next_value"]
            unbounded = "CASE" in default
            pattern = "^" + re.escape(prefix) + (r"[0-9]+$" if unbounded else r"[0-9]{" + str(width) + r"}$")
            c.execute(sql.SQL("SELECT max(substring({}::text from %s)::numeric) FROM public.{} WHERE {}::text ~ %s")
                .format(sql.Identifier(name), sql.Identifier(table), sql.Identifier(name)), (r"[0-9]+$",pattern))
            maximum = c.fetchone()[0]
            candidate = prefix + str(next_value).zfill(width)
            c.execute(sql.SQL("SELECT EXISTS(SELECT 1 FROM public.{} WHERE {}::text=%s)")
                .format(sql.Identifier(table), sql.Identifier(name)), (candidate,))
            collision = c.fetchone()[0]
            safe = (maximum is None or next_value > maximum) and not collision and (unbounded or next_value < 10**width)
            id_checks.append(dict(table=table,column=name,sequence=sequence,prefix=prefix,width=width,
                maximum=str(maximum) if maximum is not None else None,next_value=next_value,
                candidate=candidate,collision=collision,safe=safe))
        report["generated_id_checks"] = id_checks
        return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--neon", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--compare", type=Path)
    p.add_argument("--fingerprint-business-rows", action="store_true",
                   help="Compare SHA-256 fingerprints of core business tables in the database")
    args = p.parse_args()
    conn = connection(args.neon)
    try:
        report = audit(conn, args.fingerprint_business_rows)
    finally:
        conn.close()
    if args.compare:
        baseline = json.loads(args.compare.read_text(encoding="utf-8-sig"))
        report["comparison"] = {
            "row_counts_match": report["tables"] == baseline["tables"],
            "migrations_match": report["migrations"] == baseline["migrations"],
            "sequences_match": report["sequences"] == baseline["sequences"],
            "id_suffix_maxima_match": report["id_suffix_maxima"] == baseline["id_suffix_maxima"],
            "schema_matches": canonical_schema(report["schema"]) == canonical_schema(baseline["schema"]),
        }
        report["schema_raw_matches"] = json.loads(json.dumps(report["schema"])) == baseline["schema"]
        if args.fingerprint_business_rows:
            report["comparison"]["business_rows_match"] = (
                report["business_row_fingerprints"] == baseline.get("business_row_fingerprints")
            )
        report["schema_comparison_method"] = "Exact except equivalent varchar-literal ANY casts, PG18 NOT NULL entries checked against column nullability, and the exact pgcrypto-owned fips_mode diagnostic"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("database", "database_bytes", "ssl")}
        | {"table_count": len(report["tables"]), "sequence_count": len(report["sequences"]),
           "comparison": report.get("comparison"), "report": str(args.output)}))
    if args.compare and not all(report["comparison"].values()):
        return 2
    if any(not check["safe"] for check in report["serial_checks"] + report["generated_id_checks"]):
        return 3
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # DSNs and server diagnostics are intentionally not logged.
        print(f"Database audit failed ({type(exc).__name__}); connection details suppressed", file=sys.stderr)
        sys.exit(1)
