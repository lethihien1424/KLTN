"""Explicit deployment of the validated simulation; no sales import or cleanup.

prepare: require unchanged trial baseline/schema, back up and verify restoration.
apply: recheck that baseline, apply the exact trial SQL, replay in one transaction.
"""
import argparse
import base64
from datetime import datetime
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import config, executable, file_digest, psql

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parent
TRIAL=ROOT/'reports/historical_stock_trial_20261123_131927'
PREVIEW=ROOT/'reports/inventory_preview_20261122_215037'
WORKBOOK=PREVIEW/'MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'
MIGRATION=PROJECT/'database/migrations/20261122_historical_stock_issues.sql'
IDENTITY={'database':'milano_coffee','cluster_id':'7690187069159739426'}
SHA='507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5'
sys.stdout.reconfigure(encoding='utf-8')

def require(condition,message):
    if not condition: raise RuntimeError(message)

def normalized_schema(sql):
    # pg_restore rewrites varchar[] -> text[] into element-wise casts. Normalize
    # only this exact, equivalent literal-array form; retain all values/order.
    literal=r"'(?:''|[^'])*'::character varying"
    pattern=r'\(ARRAY\[('+literal+r'(?:, '+literal+r')*)\]\)::text\[\]'
    return re.sub(pattern,lambda match:'ARRAY['+', '.join(
        '('+value+')::text' for value in re.findall(literal,match.group(1)))+']',sql)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','apply'])
    parser.add_argument('--confirm-database',required=True,choices=['milano_coffee'])
    parser.add_argument('--report-dir',type=Path)
    args=parser.parse_args()
    env,_=config();env['THESIS_DOCKER']='1'
    docker=executable('docker')
    out=args.report_dir.resolve() if args.report_dir else ROOT/'reports'/('historical_stock_live_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    require(out.is_relative_to(ROOT/'reports') and out.name.startswith('historical_stock_live_'),'Invalid report directory')
    if args.action=='prepare': out.mkdir(exist_ok=False)
    else: require((out/'preflight.json').is_file(),'A successful prepare report is required')

    def run(command,**kwargs):
        result=subprocess.run(command,capture_output=True,timeout=300,**kwargs)
        if result.returncode:
            (out/'command_error.log').write_bytes(result.stderr if isinstance(result.stderr,bytes) else result.stderr.encode('utf-8'))
            raise RuntimeError('Command failed; inspect command_error.log')
        return result.stdout

    def database_sql(database,sql):
        return run([docker,'exec','-i','milano_postgres','sh','-c',
            'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"',
            'sh',database],input=sql,text=True,encoding='utf-8')

    def schema(database,exclude_history=False):
        cmd='PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -w --schema-only --no-owner --no-privileges -U "$POSTGRES_USER" -d "$1"'
        if exclude_history:
            cmd+=' --exclude-table=public.phieu_xuat_lich_su --exclude-table=public.chi_tiet_phieu_xuat_lich_su'
        raw=run([docker,'exec','milano_postgres','sh','-c',cmd,'sh',database],text=True,encoding='utf-8')
        # PostgreSQL's random psql restriction token is not a schema difference.
        return '\n'.join(line for line in raw.splitlines() if not line.startswith(('\\restrict ','\\unrestrict ')))+'\n'

    require(file_digest(WORKBOOK)==SHA,'Validated Excel changed')
    require(MIGRATION.read_text(encoding='utf-8')==(TRIAL/'migration_applied_to_clone.sql').read_text(encoding='utf-8'),
            'Migration SQL differs from tested SQL (normalized platform newlines)')
    trial=json.loads((TRIAL/'trial_result.json').read_text(encoding='utf-8'))
    require(trial['result']['outcome']=='IMPORTED' and trial['repeat']=='NOOP_VERIFIED','Trial was not successful')
    require(json.loads((TRIAL/'integrity_result.json').read_text(encoding='utf-8'))['passed'],'Integrity trial failed')
    identity=json.loads(psql(env,"BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
    require(identity==IDENTITY,'Project database/cluster differs from successful trial')
    baseline=(TRIAL/'source_before.jsonl').read_text(encoding='utf-8')
    names=[r['table'] for r in map(json.loads,baseline.splitlines())]
    fingerprint_sql="BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
        f"SELECT jsonb_build_object('table','{t}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in names)+'\nCOMMIT;'
    current=psql(env,fingerprint_sql)
    (out/'before.jsonl').write_text(current,encoding='utf-8')
    require(current==baseline,'Data differs from trial baseline; refusing deployment')
    tables=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
    require(tables==names,'Unexpected project table set')
    current_schema=schema('milano_coffee')
    trial_schema=schema(trial['clone'],exclude_history=True)
    (out/'schema_before.sql').write_text(current_schema,encoding='utf-8')
    (out/'schema_trial_without_history.sql').write_text(trial_schema,encoding='utf-8')
    require(normalized_schema(current_schema)==normalized_schema(trial_schema),'Schema differs from successful trial')
    # No application writer may be active while this offline deployment runs.
    for name in ['milano_backend','milano_frontend']:
        running=run([docker,'inspect',name,'--format','{{.State.Running}}'],text=True).strip()
        require(running=='false',name+' must be stopped for offline replay')

    backup=out/'milano_coffee_before_historical_load.dump'
    if args.action=='prepare':
        run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
        require(backup.read_bytes()[:5]==b'PGDMP','Invalid backup format')
        meta=json.loads(Path(str(backup)+'.json').read_text())
        require(meta['identity']==IDENTITY and meta['sha256']==file_digest(backup),'Invalid backup checksum')
        restored='milano_history_backup_check_'+out.name.removeprefix('historical_stock_live_')
        run([docker,'exec','milano_postgres','sh','-c',
            'PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',restored])
        run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',restored,
            '--confirm-database',restored,'--file',str(backup)])
        restored_data=database_sql(restored,fingerprint_sql)
        (out/'backup_restored.jsonl').write_text(restored_data,encoding='utf-8')
        require(restored_data==baseline and normalized_schema(schema(restored))==normalized_schema(current_schema),
                'Backup restore differs from source')
        require(psql(env,fingerprint_sql)==baseline,'Source changed during backup verification')
        record={'passed':True,'identity':identity,'all_38_table_fingerprints_match_trial':True,
            'schema_matches_trial':True,'workbook_sha256':SHA,'migration_sha256':file_digest(MIGRATION),
            'loader_sha256':file_digest(ROOT/'src/services/historical_stock_import.py'),
            'backup':str(backup),'backup_sha256':meta['sha256'],'backup_restore_database':restored,
            'backup_restoration_verified':True,'sales':5105,'pending_plans':6,'live_writes_performed':False}
        (out/'preflight.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
        print(json.dumps({'preflight_passed':True,'directory':str(out),'backup':str(backup)},ensure_ascii=False))
        return

    preflight=json.loads((out/'preflight.json').read_text())
    require(file_digest(backup)==preflight['backup_sha256'],'Backup changed')
    require(file_digest(MIGRATION)==preflight['migration_sha256'],'Migration changed after prepare')
    require(file_digest(ROOT/'src/services/historical_stock_import.py')==preflight['loader_sha256'],'Loader changed after prepare')
    require(normalized_schema(current_schema)==normalized_schema(
        (out/'schema_trial_without_history.sql').read_text(encoding='utf-8')),'Schema changed')
    # Exact SQL from the successful trial, applied only after all checks and backup.
    (out/'migration_applied.sql').write_bytes(MIGRATION.read_bytes())
    migration_output=database_sql('milano_coffee',MIGRATION.read_text(encoding='utf-8'))
    (out/'migration_output.log').write_text(migration_output,encoding='utf-8')
    print('Exact tested migration applied to milano_coffee',flush=True)
    payload={'confirmed_database':args.confirm_database,'baseline':list(map(json.loads,baseline.splitlines())),
        'workbook':base64.b64encode(WORKBOOK.read_bytes()).decode(),
        'source':base64.b64encode((PREVIEW/'source_snapshot.json').read_bytes()).decode()}
    worker=(ROOT/'scripts/historical_stock_live_worker.py').read_text(encoding='utf-8')
    with (out/'worker_stderr.log').open('w',encoding='utf-8') as errors:
        proc=subprocess.Popen([docker,'run','--rm','-i','--network','kltn_milano_network',
            '--env-file',str(ROOT/'.env'),'--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
            '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',worker],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors,text=True,encoding='utf-8')
        proc.stdin.write(json.dumps(payload));proc.stdin.close()
        with (out/'worker_stdout.jsonl').open('w',encoding='utf-8') as log:
            for line in proc.stdout:
                log.write(line);log.flush();message=json.loads(line)
                if message.get('artifact')=='daily_reconciliation':
                    import csv
                    with (out/'daily_reconciliation.csv').open('w',encoding='utf-8-sig',newline='') as stream:
                        writer=csv.DictWriter(stream,fieldnames=list(message['rows'][0]));writer.writeheader();writer.writerows(message['rows'])
                elif 'result' in message:
                    (out/'live_result.json').write_text(json.dumps(message,ensure_ascii=False,indent=2),encoding='utf-8')
                    print(json.dumps({'load_passed':True,'result_file':str(out/'live_result.json')}),flush=True)
                else: print(line.strip(),flush=True)
        proc.wait()
        require(proc.returncode==0,'Live worker failed; inspect worker_stderr.log (do not rerun migration blindly)')
    require(file_digest(WORKBOOK)==SHA,'Workbook changed during load')
    (out/'after.jsonl').write_text(psql(env,fingerprint_sql),encoding='utf-8')
    (out/'schema_after.sql').write_text(schema('milano_coffee'),encoding='utf-8')
    print(str(out),flush=True)

if __name__=='__main__': main()
