"""Fresh backup -> restore new clone -> explicit migration -> full Excel replay.

Source DB is only read/pg_dump. There is deliberately no option for a live load.
"""
import base64
import csv
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import config,psql,executable,file_digest

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parent
sys.stdout.reconfigure(encoding='utf-8')
stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
clone='milano_history_trial_'+stamp
resume=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if resume:
    assert resume.is_relative_to(ROOT/'reports') and resume.name.startswith('historical_stock_trial_')
    stamp=resume.name.removeprefix('historical_stock_trial_');clone='milano_history_trial_'+stamp
    out=resume
else:
    out=ROOT/'reports'/('historical_stock_trial_'+stamp);out.mkdir(exist_ok=False)
env,_=config();env['THESIS_DOCKER']='1'
docker=executable('docker')
preview=ROOT/'reports/inventory_preview_20261122_215037'
workbook=preview/'MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'
require=lambda value: (_ for _ in ()).throw(AssertionError()) if not value else None
require(file_digest(workbook)=='507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5')

def run(args,**kwargs):
    r=subprocess.run(args,capture_output=True,timeout=300,**kwargs)
    if r.returncode:
        (out/'error.log').write_bytes(r.stderr if isinstance(r.stderr,bytes) else r.stderr.encode('utf-8'))
        raise RuntimeError('Command failed; inspect local error.log')
    return r.stdout

tables=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
require(len(tables)==38)
sql="BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
  f"SELECT jsonb_build_object('table','{t}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in tables)+'\nCOMMIT;'
before=psql(env,sql)
if resume: require((out/'source_before.jsonl').read_text(encoding='utf-8')==before)
else: (out/'source_before.jsonl').write_text(before,encoding='utf-8')
identity=json.loads(psql(env,"BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
require(identity=={'database':'milano_coffee','cluster_id':'7690187069159739426'})
try:
    # Independent pure-file validation, network disabled, before any clone mutation.
    if not resume:
      verified=run([docker,'run','--rm','-i','--read-only','--network','none','--cap-drop','ALL',
        '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
        '--mount',f'type=bind,source={preview},target=/preview',
        '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-'],
        input=(ROOT/'scripts/verify_inventory_preview.py').read_text(encoding='utf-8'),text=True,encoding='utf-8')
      (out/'source_excel_validation.log').write_text(verified,encoding='utf-8')
    backup=out/'milano_coffee_before_historical_trial.dump'
    if not resume:
      run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
      print(json.dumps({'backup':str(backup),'clone':clone}),flush=True)
      run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone])
      run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,'--confirm-database',clone,'--file',str(backup)])
    else:
      require(file_digest(backup)==json.loads(Path(str(backup)+'.json').read_text())['sha256'])
    def clone_sql(query):
        return run([docker,'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"','sh',clone],input=query,text=True,encoding='utf-8')
    if not resume:
      require(clone_sql(sql)==before)
      (out/'design_before_migration.md').write_text((PROJECT/'docs/historical-stock-import-design.md').read_text(encoding='utf-8'),encoding='utf-8')
    else:
      require(clone_sql('BEGIN READ ONLY; SELECT count(*) FROM giao_dich_ton_kho; COMMIT;').strip()=='0')
    migration=PROJECT/'database/migrations/20261122_historical_stock_issues.sql'
    (out/'migration_applied_to_clone.sql').write_text(migration.read_text(encoding='utf-8'),encoding='utf-8')
    if not resume:
      clone_sql(migration.read_text(encoding='utf-8'))
      print('Migration applied ONLY to '+clone,flush=True)
    else: print('Resuming empty migrated clone '+clone,flush=True)
    payload=json.dumps({'clone':clone,'workbook':base64.b64encode(workbook.read_bytes()).decode(),
          'source':base64.b64encode((preview/'source_snapshot.json').read_bytes()).decode()})
    worker=(ROOT/'scripts/historical_stock_trial_worker.py').read_text(encoding='utf-8')
    with (out/'worker_stderr.log').open('w',encoding='utf-8') as err:
        # Run only the worker, never application startup (which may mutate live schema).
        proc=subprocess.Popen([docker,'run','--rm','-i','--network','kltn_milano_network',
             '--env-file',str(ROOT/'.env'),'--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
             '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app',
             'kltn-backend:latest','-c',worker],stdin=subprocess.PIPE,
             stdout=subprocess.PIPE,stderr=err,text=True,encoding='utf-8')
        proc.stdin.write(payload);proc.stdin.close()
        lines=[]
        for line in proc.stdout:
            lines.append(line);message=json.loads(line)
            if message.get('artifact')=='daily_reconciliation':
                with (out/'daily_reconciliation.csv').open('w',encoding='utf-8-sig',newline='') as report:
                    writer=csv.DictWriter(report,fieldnames=list(message['rows'][0]))
                    writer.writeheader();writer.writerows(message['rows'])
            elif 'result' in message:
                (out/'trial_result.json').write_text(json.dumps(message,ensure_ascii=False,indent=2),encoding='utf-8')
                print(json.dumps({'trial_passed':True,'result_file':str(out/'trial_result.json')},ensure_ascii=False),flush=True)
            else: print(line.strip(),flush=True)
        proc.wait();(out/'worker_stdout.jsonl').write_text(''.join(lines),encoding='utf-8')
        if proc.returncode: raise RuntimeError('Trial failed; inspect worker_stderr.log; live DB was not written')
finally:
    after=psql(env,sql);(out/'source_after.jsonl').write_text(after,encoding='utf-8')
    source_tables_after=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
    check={'source_38_tables_unchanged':before==after and source_tables_after==tables,'live_migration_applied':False,'live_data_loaded':False,
           'clone':clone,'source_identity':identity,'source_workbook_sha256':file_digest(workbook)}
    (out/'source_verification.json').write_text(json.dumps(check,indent=2),encoding='utf-8')
    require(before==after and source_tables_after==tables)
print(str(out),flush=True)
