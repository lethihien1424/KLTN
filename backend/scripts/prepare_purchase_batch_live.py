"""Fresh backup, drift/dependency/schema checks, and verified restoration before live replacement."""
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql,file_digest
from deploy_historical_stock import normalized_schema

ROOT=Path(__file__).resolve().parents[1]
PROPOSAL=ROOT/'reports/purchase_batch_proposal_20261123_142426'
APPROVED_SHA='7d1c9070fc533f4056ca3926d236b71bae49ee66c43fc6555ae3fd4f8c687745'
out=ROOT/'reports'/('purchase_batch_live_'+datetime.now().strftime('%Y%m%d_%H%M%S'));out.mkdir()
docker=executable('docker');env,_=config();env['THESIS_DOCKER']='1'
def run(cmd,**kwargs):
    r=subprocess.run(cmd,capture_output=True,timeout=300,**kwargs)
    if r.returncode:
        (out/'command_error.log').write_bytes(r.stderr if isinstance(r.stderr,bytes) else r.stderr.encode())
        raise RuntimeError('Command failed; inspect '+str(out/'command_error.log'))
    return r.stdout
def dbsql(database,sql):
    return run([docker,'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"','sh',database],input=sql,text=True,encoding='utf-8')
def schema(database):
    sql=run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" pg_dump --schema-only --no-owner --no-privileges -U "$POSTGRES_USER" -d "$1"','sh',database],text=True,encoding='utf-8')
    return '\n'.join(line for line in sql.splitlines() if not line.startswith(('\\restrict ','\\unrestrict ')))+'\n'

trial=json.loads((PROPOSAL/'W7_L30_trial_result.json').read_text(encoding='utf-8'))
final=json.loads((PROPOSAL/'final_verification.json').read_text())
assert trial['passed'] and final['passed'] and trial['result']['plan_sha256']==APPROVED_SHA
plan=json.loads((PROPOSAL/'selected_plan.json').read_text(encoding='utf-8'))
assert plan['name']=='W7_L30' and plan['plan_sha256']==APPROVED_SHA
identity=json.loads(psql(env,"BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
assert identity=={'database':'milano_coffee','cluster_id':'7690187069159739426'}
inventory=json.loads((PROPOSAL/'source_inventory.json').read_text(encoding='utf-8'))
names=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
assert names==sorted(inventory['counts']),'Project table set differs from trial'
fingerprints="BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{t}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in names)+'\nCOMMIT;'
before=psql(env,fingerprints);(out/'before.jsonl').write_text(before,encoding='utf-8')
current={r['table']:r for r in map(json.loads,before.splitlines())}
drift=[{'table':t,'before_count':inventory['counts'][t],'now_count':current[t]['count']}
 for t in names if current[t]['fingerprint']!=inventory['fingerprints'][t]]
critical={'don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import','phieu_nhan_nguyen_lieu',
 'chi_tiet_phieu_nhan_nguyen_lieu','giao_dich_ton_kho','ton_kho_nguyen_lieu','phieu_xuat_lich_su',
 'chi_tiet_phieu_xuat_lich_su','lich_su_tieu_thu','ke_hoach_san_xuat','san_pham','nguyen_lieu',
 'cong_thuc','chi_tiet_cong_thuc','nguyen_lieu_nha_cung_cap','nha_cung_cap','giu_nguyen_lieu_san_xuat','phieu_xuat_nguyen_lieu'}
conflicts=[d for d in drift if d['table'] in critical]
backup=out/'milano_coffee_before_W7_L30.dump'
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
assert file_digest(backup)==json.loads(Path(str(backup)+'.json').read_text())['sha256']
(out/'drift.json').write_text(json.dumps({'changes':drift,'conflicts':conflicts,'live_replacement_performed':False},indent=2),encoding='utf-8')
print(json.dumps({'directory':str(out),'backup':str(backup),'changes_since_trial':drift,'conflicts':conflicts}),flush=True)
assert not conflicts,'Conflicting or external business changes detected; no replacement performed'
schema_before=schema('milano_coffee');schema_trial=schema(trial['clone'])
(out/'schema_before.sql').write_text(schema_before,encoding='utf-8')
assert normalized_schema(schema_before)==normalized_schema(schema_trial),'Schema differs from successful trial'
restored='milano_purchase_batch_trial_backup_'+out.name.removeprefix('purchase_batch_live_')
run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',restored])
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',restored,'--confirm-database',restored,'--file',str(backup)])
restored_data=dbsql(restored,fingerprints);assert restored_data==before,'Restored backup differs from fresh baseline'
assert normalized_schema(schema(restored))==normalized_schema(schema_before)
(out/'backup_restored.jsonl').write_text(restored_data,encoding='utf-8')
code=r'''
import json
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.core.database import engine
from src.services.purchase_batch_replacement import PurchaseBatchReplacement
p=Path('/proposal');plan=json.loads((p/'selected_plan.json').read_text(encoding='utf-8'))
r=PurchaseBatchReplacement(plan,json.loads((p/'source_snapshot.json').read_text(encoding='utf-8')))
with Session(engine) as db:
 db.execute(text('SET TRANSACTION READ ONLY'));db.execute(text("SET LOCAL timezone='UTC'"))
 assert db.scalar(text('SELECT current_database()'))=='milano_coffee'
 scope=r.audit_scope(db)
print(json.dumps(scope))
'''
scope=json.loads(run([docker,'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
 '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly','--mount',f'type=bind,source={PROPOSAL},target=/proposal,readonly',
 '--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],text=True,encoding='utf-8'))
assert psql(env,fingerprints)==before,'Project changed during backup/preflight; prepare a fresh backup'
record={'passed':True,'identity':identity,'proposal_dir':str(PROPOSAL),'approved_variant':'W7_L30','approved_plan_sha256':APPROVED_SHA,
 'plan_file_sha256':file_digest(PROPOSAL/'selected_plan.json'),'source_file_sha256':file_digest(PROPOSAL/'source_snapshot.json'),
 'loader_sha256':file_digest(ROOT/'src/services/purchase_batch_replacement.py'),'backup':str(backup),'backup_sha256':file_digest(backup),
 'backup_restore_database':restored,'backup_restoration_verified':True,'schema_matches_trial':True,'scope':scope,
 'changes_since_trial':drift,'conflicts':conflicts,'live_replacement_performed':False}
(out/'preflight.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps({'preflight_passed':True,'directory':str(out),'backup_restore_verified':True,'scope':scope}),flush=True)
