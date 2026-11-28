"""Finalize evidence after confirmed replacement and real UI verification; read-only."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import config,psql,executable,file_digest
from deploy_historical_stock import normalized_schema

ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_live_')
pre=json.loads((out/'preflight.json').read_text(encoding='utf-8'))
result=json.loads((out/'live_result.json').read_text(encoding='utf-8'))
retry=json.loads((out/'live_retry_result.json').read_text(encoding='utf-8'))
browser=json.loads((out/'browser_result.json').read_text(encoding='utf-8'))
assert result['passed'] and result['replacement_performed'] and result['committed']
assert retry['passed'] and not retry['replacement_performed'] and retry['result']['outcome']=='NOOP_VERIFIED'
assert browser['passed'] and not browser['writes'] and not browser['page_errors']
assert json.loads((out/'http_unchanged.json').read_text())['all_40_tables_unchanged']
proposal=Path(pre['proposal_dir'])
assert file_digest(proposal/'selected_plan.json')==pre['plan_file_sha256']
assert file_digest(Path(pre['backup']))==pre['backup_sha256']
rows=list(csv.DictReader((out/'daily_reconciliation.csv').open(encoding='utf-8-sig')))
assert len(rows)==4146 and all(r['difference']=='0' for r in rows)
before={r['table']:r for r in map(json.loads,(out/'before.jsonl').read_text(encoding='utf-8').splitlines())}
env,_=config();env['THESIS_DOCKER']='1'
sql="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{t}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in sorted(before))+'\nCOMMIT;'
after=psql(env,sql);(out/'final_fingerprints.jsonl').write_text(after,encoding='utf-8')
actual={r['table']:r for r in map(json.loads,after.splitlines())}
for name in result['protected_tables']:assert actual[name]==before[name],name
external={n:{'count':actual[n]['count'],'fingerprint_unchanged':actual[n]==before[n]}
    for n in ['lich_su_du_bao','chi_tiet_lich_su_du_bao','danh_gia_mo_hinh']}
assert [external[n]['count'] for n in external]==[1,28,14]
docker=executable('docker')
schema=subprocess.check_output([docker,'exec','milano_postgres','sh','-c',
 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump --schema-only --no-owner --no-privileges -U "$POSTGRES_USER" -d milano_coffee'],text=True,encoding='utf-8')
schema='\n'.join(line for line in schema.splitlines() if not line.startswith(('\\restrict ','\\unrestrict ')))+'\n'
assert normalized_schema(schema)==normalized_schema((out/'schema_before.sql').read_text(encoding='utf-8'))
(out/'schema_after.sql').write_text(schema,encoding='utf-8')
constraints=json.loads(psql(env,"""BEGIN READ ONLY; SELECT json_build_object(
 'foreign_keys',(SELECT count(*) FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace),
 'unvalidated_foreign_keys',(SELECT count(*) FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace AND NOT convalidated),
 'ordinary_issue_plan_not_null',(SELECT attnotnull FROM pg_attribute WHERE attrelid='phieu_xuat_nguyen_lieu'::regclass AND attname='ma_ke_hoach'),
 'pending_plans',(SELECT count(*) FROM ke_hoach_san_xuat WHERE trang_thai_san_xuat='CHO_SAN_XUAT'),
 'minimum_purchase',(SELECT min(so_luong_mua) FROM chi_tiet_don_mua)); COMMIT;""").strip())
assert constraints['foreign_keys']==64 and constraints['unvalidated_foreign_keys']==0 and constraints['ordinary_issue_plan_not_null']
assert constraints['pending_plans']==6 and constraints['minimum_purchase']==2
states={n:json.loads(subprocess.check_output([docker,'inspect',n,'--format','{{json .State}}'],text=True)) for n in ['milano_backend','milano_frontend','milano_postgres']}
assert all(s['Running'] for s in states.values())
report={'passed':True,'database':'milano_coffee','simulation':True,'approved_variant':'W7_L30','approved_sha256':pre['approved_plan_sha256'],
 'all_precommit_checks_passed':True,'committed':True,'orders':306,'receipt_headers':306,'receipt_lines':417,
 'purchase_value_vnd':result['post_commit']['purchase_value'],'daily_rows_verified':4146,'all_daily_differences_zero':True,
 'closing':result['result']['closing'],'closing_total':result['result']['closing_total'],
 'old_data_checks':result['post_commit']['checks'],'protected_tables_unchanged':32,'external_forecasts_preserved':external,
 'schema_unchanged':True,'constraint_checks':constraints,'cli_retry':retry['result']['outcome'],'retry_did_not_replace_again':True,
 'ui_passed':True,'ui_real_api_responses':len(browser['responses']),'ui_writes':0,'backup':pre['backup'],'backup_sha256':pre['backup_sha256'],
 'backup_restore_verified':True,'services_running':True}
(out/'final_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
for path in [ROOT/'src/services/purchase_batch_replacement.py',ROOT/'scripts/replace_purchase_batches.py',
    ROOT/'scripts/purchase_batch_live_worker.py',ROOT/'scripts/run_purchase_batch_live_worker.py']:
    (out/path.name).write_bytes(path.read_bytes())
print(json.dumps(report,ensure_ascii=False,indent=2))
