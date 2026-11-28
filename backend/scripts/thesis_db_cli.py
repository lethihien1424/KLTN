"""PostgreSQL CLI using backend/.env, with credentials passed only via child env.

No application imports/startup, no dependency installation, no seed execution.
"""
import argparse
from datetime import datetime
import json
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')


def config():
    values = {}
    for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[7:]
        key, sep, value = line.partition('=')
        if sep:
            value = value.strip()
            if value.startswith(('"', "'")):
                if len(value) < 2 or value[-1] != value[0]:
                    raise ValueError('Unsupported dotenv quoting')
                value = value[1:-1]
            else:
                value = re.split(r'\s+#', value, maxsplit=1)[0]
            if '${' in value:
                raise ValueError('Dotenv interpolation requires application environment; refusing to guess')
            values[key.strip()] = value
    values.update(os.environ)
    env = dict(os.environ)
    url = values.get('DATABASE_URL')
    if url:
        parsed = urlsplit(url)
        if parsed.scheme not in ('postgresql', 'postgres', 'postgresql+psycopg', 'postgresql+psycopg2') or parsed.query:
            raise ValueError('Unsupported URL scheme/options; refusing a different connection')
        host, port, db, user, password = parsed.hostname, parsed.port or 5432, unquote(parsed.path.lstrip('/')), unquote(parsed.username or ''), unquote(parsed.password or '')
    else:
        host, port, db, user, password = (values.get(k, d) for k, d in [('DB_HOST','localhost'),('DB_PORT','5432'),('DB_NAME','milano_coffee'),('DB_USER','postgres'),('DB_PASSWORD','')])
    env.update(PGHOST=str(host), PGPORT=str(port), PGDATABASE=db, PGUSER=user, PGPASSWORD=password, PGCONNECT_TIMEOUT='8', PGAPPNAME='thesis_data_review')
    env['PGCLIENTENCODING'] = 'UTF8'
    return env, {'host': host, 'port': int(port), 'database': db}


def executable(name):
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f'{name} is unavailable')
    return found


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def psql(env, sql):
    command = [executable('psql'), '-X', '-w', '-q', '-A', '-t', '-v', 'ON_ERROR_STOP=1']
    if env.get('THESIS_DOCKER') == '1':
        command = [executable('docker'), 'exec', '-i', 'milano_postgres', 'sh', '-c', 'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"']
    result = subprocess.run(command, input=sql, text=True, encoding='utf-8', capture_output=True, env=env, timeout=180)
    if result.returncode:
        # Server messages may include row data. Do not print raw stderr.
        raise RuntimeError('psql failed; server details suppressed')
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['inspect', 'backup', 'restore', 'counts', 'verify', 'clean'])
    parser.add_argument('--file', type=Path)
    parser.add_argument('--database')
    parser.add_argument('--confirm-database')
    parser.add_argument('--baseline', type=Path, help='Saved counts JSON, required for clean and verify')
    parser.add_argument('--host', help='Explicit host override for Docker published port')
    parser.add_argument('--port', type=int)
    parser.add_argument('--docker', action='store_true', help='Use the running milano_postgres container and its effective environment')
    args = parser.parse_args()
    env, target = config()
    if args.docker:
        env['THESIS_DOCKER'] = '1'
        target = json.loads(psql(env, "BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'host','milano_postgres','port',inet_server_port()); COMMIT;").strip())
    if args.host:
        env['PGHOST'] = target['host'] = args.host
    if args.port:
        env['PGPORT'] = str(args.port)
        target['port'] = args.port
    print('Configured target (no environment tier established):', json.dumps(target), flush=True)
    if args.action == 'inspect':
        if args.docker:
            code = '''import json
from sqlalchemy import text
from src.core.database import engine
u=engine.url
with engine.connect() as c, c.begin():
 c.execute(text("SET TRANSACTION READ ONLY"))
 print(json.dumps({"host":u.host,"port":u.port,"database":u.database,"server":dict(c.execute(text("SELECT current_database() AS database,inet_server_addr()::text AS address,inet_server_port() AS port,(SELECT system_identifier::text FROM pg_control_system()) AS cluster_id")).mappings().one())}))
'''
            effective = subprocess.run([executable('docker'),'exec','-i','-w','/app','milano_backend','python','-'], input=code, text=True, encoding='utf-8', capture_output=True, timeout=30)
            if effective.returncode:
                raise RuntimeError('Cannot verify effective backend connection; no startup or migrations were invoked')
            backend_target = json.loads(effective.stdout)
            print('Effective backend target:', json.dumps(backend_target))
        queries = {
            'server': "SELECT current_database() AS database,inet_server_addr()::text AS address,inet_server_port() AS port,version(),pg_is_in_recovery() AS replica,(SELECT system_identifier::text FROM pg_control_system()) AS cluster_id",
            'relations': "SELECT n.nspname AS schema,c.relname AS name,c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_toast%' AND c.relkind IN ('r','p','v','m') ORDER BY 1,2",
            'columns': "SELECT table_name,column_name,data_type,is_nullable,column_default,is_generated FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position",
            'foreign_keys': "SELECT conname,conrelid::regclass::text AS child,confrelid::regclass::text AS parent,pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE contype='f' ORDER BY 2,1",
            'triggers': "SELECT c.relname,t.tgname,pg_get_triggerdef(t.oid) AS definition,pg_get_functiondef(t.tgfoid) AS function FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE NOT t.tgisinternal AND n.nspname='public'",
            'audit_groups': 'SELECT module,chuc_nang,hanh_dong,count(*) FROM public.nhat_ky_hoat_dong GROUP BY 1,2,3 ORDER BY 1,2,3',
        }
        sql = 'BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL statement_timeout=\'20s\';\n'
        sql += '\n'.join(f"SELECT jsonb_build_object('section','{key}','rows',coalesce(jsonb_agg(t),'[]'::jsonb)) FROM ({query}) t;" for key, query in queries.items())
        sql += '\nCOMMIT;'
        report = {item['section']: item['rows'] for item in map(json.loads, psql(env, sql).splitlines())}
        if args.docker:
            report['effective_backend'] = backend_target
            server = report['server'][0]
            if any(server[k] != backend_target['server'][k] for k in ('database','cluster_id')):
                raise RuntimeError('Backend and PostgreSQL inspection targets differ')
        names = [r['name'] for r in report['relations'] if r['schema']=='public' and r['relkind'] in ('r','p')]
        sql = 'BEGIN READ ONLY;\n' + '\n'.join("SELECT json_build_object('table', '" + n.replace("'","''") + "', 'count', count(*)) FROM public.\"" + n.replace('"','""') + '\";' for n in names) + '\nCOMMIT;'
        report['counts'] = list(map(json.loads, psql(env, sql).splitlines()))
        out = ROOT / 'reports/thesis_database_inspection.json'
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'server': report['server'], 'counts': report['counts'], 'report': str(out)}, ensure_ascii=False))
    elif args.action in ('counts', 'verify', 'clean'):
        if args.action == 'clean' and args.confirm_database != target['database']:
            raise ValueError('clean requires --confirm-database matching the configured database')
        path = PROJECT / 'database/maintenance' / {'counts':'01_counts.sql','verify':'03_verify.sql','clean':'02_clean.sql'}[args.action]
        sql = path.read_text(encoding='utf-8')
        if args.action == 'counts':
            rows = list(map(json.loads, psql(env, sql).splitlines()))
            out = args.baseline or ROOT / ('reports/thesis_before_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.json')
            with out.open('x', encoding='utf-8') as output:
                json.dump(rows, output, ensure_ascii=False, indent=2)
            print('Counts, retained fingerprints, stock configuration and audit groups saved:', out.resolve())
            for row in rows:
                if row['section'] in ('count','audit_to_delete'):
                    print(json.dumps(row,ensure_ascii=False))
        else:
            if not args.baseline or not args.baseline.is_file():
                raise ValueError('Requires --baseline from counts (includes stock configuration)')
            baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
            if args.action == 'clean':
                if not args.file or not args.file.is_file():
                    raise ValueError('clean requires --file pointing to an existing pg_dump custom backup')
                with args.file.open('rb') as backup:
                    if backup.read(5) != b'PGDMP':
                        raise ValueError('Backup is not PostgreSQL custom format')
                metadata = json.loads(Path(str(args.file)+'.json').read_text(encoding='utf-8'))
                identity = json.loads(psql(env,"BEGIN READ ONLY; SELECT jsonb_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
                if metadata['identity'] != identity or metadata['sha256'] != file_digest(args.file):
                    raise ValueError('Backup identity or checksum does not match')
                current = list(map(json.loads, psql(env, (PROJECT/'database/maintenance/01_counts.sql').read_text(encoding='utf-8')).splitlines()))
                if baseline != current:
                    raise ValueError('Database changed since baseline; capture/review fresh counts and backup')
                # Database value is not a shell argument; escape SQL literal explicitly.
                literal = target['database'].replace("'", "''")
                sql = "SELECT set_config('thesis_cleanup.confirm_database','" + literal + "',false);\n" + sql
                print(psql(env, sql))
                print('Committed. Run verify with the SAME baseline.')
            else:
                rows = list(map(json.loads, psql(env,sql).splitlines()))
                before = {r['table']:r['rows'] for r in baseline if r['section']=='retained_fingerprint'}
                after = {r['table']:r['rows'] for r in rows if r['section']=='retained_fingerprint'}
                if not before or before != after:
                    raise RuntimeError('Retained content differs from baseline')
                if any(r['rows'] != 0 for r in rows if r['section'] in ('transaction_remaining','stale_supplier_metrics','transaction_audit_remaining')):
                    raise RuntimeError('Transaction data/derived supplier metrics remain')
                print('PASS: transactions empty, supplier metrics NULL, retained content unchanged, all FK links valid')
    elif args.action == 'backup':
        if not args.file or args.file.exists():
            raise ValueError('backup requires --file with a new path')
        if args.docker:
            command = [executable('docker'), 'exec', 'milano_postgres', 'sh', '-c', 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -w -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"']
            with args.file.open('xb') as output:
                result = subprocess.run(command, env=env, stdout=output, stderr=subprocess.PIPE)
        else:
            result = subprocess.run([executable('pg_dump'), '-w', '--format=custom', '--file', str(args.file.resolve())], env=env, capture_output=True)
        if result.returncode:
            raise RuntimeError('pg_dump failed; details suppressed; discard incomplete backup file')
        identity = json.loads(psql(env,"BEGIN READ ONLY; SELECT jsonb_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
        Path(str(args.file)+'.json').write_text(json.dumps({'identity':identity,'sha256':file_digest(args.file)},indent=2),encoding='utf-8')
        print('Backup created:', args.file.resolve())
    else:
        if not args.file or not args.file.is_file() or not args.database or args.database == target['database'] or args.confirm_database != args.database:
            raise ValueError('restore requires an existing backup and an explicitly confirmed, DIFFERENT empty database')
        env['PGDATABASE'] = args.database
        # No --clean, --create, DROP, or replacement of the source DB.
        if args.docker:
            command = [executable('docker'),'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" pg_restore -w --exit-on-error --single-transaction --no-owner --no-privileges -U "$POSTGRES_USER" --dbname "$1"','sh',args.database]
            with args.file.open('rb') as source:
                result = subprocess.run(command, stdin=source, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        else:
            result = subprocess.run([executable('pg_restore'), '-w', '--exit-on-error', '--single-transaction', '--no-owner', '--no-privileges', '--dbname', args.database, str(args.file.resolve())], env=env, capture_output=True)
        if result.returncode:
            raise RuntimeError('pg_restore failed; details suppressed')
        print('Restored into:', args.database)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Failed ({type(error).__name__}): ' + (str(error) if isinstance(error, (ValueError, RuntimeError)) else 'details suppressed'), file=sys.stderr)
        sys.exit(1)
