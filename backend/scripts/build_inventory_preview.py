"""Export a READ ONLY snapshot and build a simulated XLSX with no DB access.

Run from repository root: python backend/scripts/build_inventory_preview.py
No business services that write, startup hooks, or holdout files are invoked.
"""
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys

from thesis_db_cli import config,psql,executable,file_digest

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parent
sys.stdout.reconfigure(encoding='utf-8')
env,_=config()
env['THESIS_DOCKER']='1'
out=ROOT/'reports'/('inventory_preview_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
out.mkdir(exist_ok=False)
tables=['san_pham','nguyen_lieu','cong_thuc','chi_tiet_cong_thuc','nha_cung_cap','nguyen_lieu_nha_cung_cap',
        'lich_su_tieu_thu','ke_hoach_san_xuat','giao_dich_ton_kho','ton_kho_nguyen_lieu',
        'giu_nguyen_lieu_san_xuat','phieu_xuat_nguyen_lieu','don_mua_nguyen_lieu','chi_tiet_don_mua',
        'phieu_nhan_nguyen_lieu','chi_tiet_phieu_nhan_nguyen_lieu']


def snapshot():
    queries=[f"SELECT jsonb_build_object('table','{t}','rows',coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)) FROM public.{t} x;" for t in tables]
    queries.extend([
        "SELECT jsonb_build_object('table','plan_constraints','rows',coalesce(jsonb_agg(t),'[]'::jsonb)) FROM (SELECT conname,pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE conrelid='public.ke_hoach_san_xuat'::regclass ORDER BY conname) t;",
        "SELECT jsonb_build_object('table','sales_plan_indexes','rows',coalesce(jsonb_agg(t),'[]'::jsonb)) FROM (SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public' AND tablename IN ('lich_su_tieu_thu','ke_hoach_san_xuat') ORDER BY indexname) t;",
        "SELECT jsonb_build_object('table','identity','rows',jsonb_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())));",
    ])
    raw=psql(env,"BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL timezone='Asia/Ho_Chi_Minh';\n"+'\n'.join(queries)+'\nCOMMIT;')
    return {r['table']:r['rows'] for r in map(json.loads,raw.splitlines())}


before=snapshot()
assert before['identity']=={'database':'milano_coffee','cluster_id':'7690187069159739426'}
assert len(before['lich_su_tieu_thu'])==5105 and len(before['ke_hoach_san_xuat'])==6
assert all(not before[t] for t in tables[8:]),'Existing warehouse/purchase data found; review before creating preview'
counts_sql=(PROJECT/'database/maintenance/01_counts.sql').read_text(encoding='utf-8')
master_before=psql(env,counts_sql)
threshold_file=ROOT/'reports/thesis_cleanup_20261122_run01/stock_configuration.json'
data={**before,'saved_thresholds':json.loads(threshold_file.read_text(encoding='utf-8'))}
source_file=out/'source_snapshot.json'
source_file.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
generator=ROOT/'scripts/inventory_preview_generator.py'
manifest={'run_id':out.name,'source_sha256':file_digest(source_file),'threshold_sha256':file_digest(threshold_file),
          'generator_sha256':file_digest(generator),'database':before['identity'],
          'excluded_holdout':'23-30/11/2026 file is not opened or used',
          'code_sources':{str(p.relative_to(PROJECT)):file_digest(p) for p in [ROOT/'src/services/stock_production_service.py',ROOT/'src/services/quy_doi_bom_service.py',ROOT/'src/schemas/ton_kho_schema.py']}}
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
command=[executable('docker'),'run','--rm','-i','--read-only','--tmpfs','/tmp:rw,size=256m','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges',
         '-e','PYTHONDONTWRITEBYTECODE=1','--mount',f'type=bind,source={ROOT / "src"},target=/app/src,readonly',
         '--mount',f'type=bind,source={out},target=/preview',
         '--entrypoint','python','-w','/app','kltn-backend:latest','-']
result=subprocess.run(command,input=generator.read_text(encoding='utf-8'),capture_output=True,text=True,encoding='utf-8',timeout=240)
if result.returncode:
    (out/'error.log').write_text(result.stderr,encoding='utf-8')
    raise RuntimeError('Offline preview failed; no DB writes are possible in the generator; inspect error.log')
report=json.loads(result.stdout)
after=snapshot()
master_after=psql(env,counts_sql)
check={t:before[t]==after[t] for t in before}
check['counts_and_master_fingerprints']=master_before==master_after
check['exported_source_unchanged']=file_digest(source_file)==manifest['source_sha256']
(out/'database_unchanged.json').write_text(json.dumps(check,indent=2),encoding='utf-8')
assert all(check.values()),'External DB/source changes occurred during preview; inspect evidence'
report['output_directory']=str(out)
report['workbook']=str(out/report['workbook'])
report['workbook_sha256']=file_digest(Path(report['workbook']))
report['database_unchanged']=True
(out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
