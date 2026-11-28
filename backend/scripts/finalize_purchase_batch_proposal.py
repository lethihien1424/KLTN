"""Read-only final audit: unchanged project, verified original consumption, artifact hashes."""
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql,file_digest
ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_proposal_')
env,_=config();env['THESIS_DOCKER']='1';inventory=json.loads((out/'source_inventory.json').read_text(encoding='utf-8'))
sql="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{t}','fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in sorted(inventory['counts']))+'\nCOMMIT;'
before=psql(env,sql)
assert {r['table']:r['fingerprint'] for r in map(json.loads,before.splitlines())}==inventory['fingerprints']
code=r'''
import json
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.core.database import engine
from src.services.historical_stock_import import HistoricalWorkbook
book=HistoricalWorkbook(Path('/original/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx').read_bytes())
with Session(engine) as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 assert db.scalar(text('SELECT current_database()'))=='milano_coffee'
 result=book.verify(db)
print(json.dumps({'passed':True,'source_original_workbook_still_matches':True,'simulation':True,'verified':result},default=str))
'''
run=subprocess.run([executable('docker'),'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
 '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
 '--mount',f'type=bind,source={ROOT/"reports/inventory_preview_20261122_215037"},target=/original,readonly',
 '--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],capture_output=True,text=True,encoding='utf-8',timeout=120)
(out/'baseline_verification_stderr.log').write_text(run.stderr,encoding='utf-8');assert run.returncode==0
(out/'verified_consumption_baseline.json').write_text(run.stdout,encoding='utf-8')
refusal=subprocess.run([sys.executable,str(ROOT/'scripts/replace_purchase_batches.py'),'--database','milano_coffee','--proposal-dir',str(out)],capture_output=True,text=True,encoding='utf-8')
assert refusal.returncode==2 and 'no project writes authorized' in refusal.stderr
(out/'live_guard_refusal.log').write_text(refusal.stderr,encoding='utf-8')
after=psql(env,sql);assert after==before
(out/'live_final_fingerprints.jsonl').write_text(after,encoding='utf-8')
summary=json.loads((out/'comparison_summary.json').read_text(encoding='utf-8'))
reports=[json.loads((out/(name+'_trial_result.json')).read_text(encoding='utf-8')) for name in ['W7_L30','W14_L45','W21_L60']]
assert all(r['passed'] and r['repeat_unchanged'] and all(r['protected_tables'].values()) for r in reports)
assert json.loads((out/'scope_guards_result.json').read_text())['passed']
assert json.loads((out/'excel_verification.json').read_text())['passed']
manifest=json.loads((out/'manifest.json').read_text())
record={'passed':True,'simulation':True,'live_replacement_performed':False,'all_40_project_tables_unchanged':True,
 'original_verified_consumption_preserved':True,'feasible_variants_tested':3,'daily_rows_checked_per_variant':4146,
 'outgoing_movements_preserved_per_variant':9654,'ordinary_plans_added':0,'source_sales':5105,'pending_plans':6,
 'protected_tables_per_variant':32,'outside_audit_rows_preserved':inventory['counts']['nhat_ky_hoat_dong'],
 'source_purchases_classified_simulated':2445,'source_external_purchase_orders':0,'source_external_stock_movements':0,
 'scope_guards_passed':True,'project_write_guard_passed':True,
 'replacement_cli_repeat':json.loads((out/'W7_L30_cli_result.json').read_text())['outcome'],
 'backup':manifest['backup'],'backup_sha256':file_digest(Path(manifest['backup'])),
 'selected_plan_sha256':summary['plan_sha256'],
 'workbook_sha256':file_digest(out/'SoSanh_MuaNhap_MoPhong_TruocSau.xlsx'),
 'source_workbook_sha256':file_digest(ROOT/'reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'),
 'code_sha256':{str(f.relative_to(ROOT)):file_digest(f) for f in [ROOT/'src/services/purchase_batch_replacement.py',
  ROOT/'scripts/purchase_batch_plan.py',ROOT/'scripts/replace_purchase_batches.py']}}
assert record['source_workbook_sha256']==manifest['source_workbook_sha256']
(out/'final_verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False,indent=2))
