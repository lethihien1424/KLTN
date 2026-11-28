"""Backup live DB, restore NEW clone, probe existing services on clone only.

Never loads live data, alters schemas, starts application, or runs seeds.
"""
from datetime import datetime
import base64
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import config, psql, executable, file_digest

ROOT = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding='utf-8')
env, _ = config()
env['THESIS_DOCKER'] = '1'
stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
out = ROOT / 'reports' / ('inventory_import_assessment_' + stamp)
out.mkdir(exist_ok=False)
clone = 'milano_inventory_probe_' + stamp
docker = executable('docker')

def run(args, **kwargs):
    result = subprocess.run(args, capture_output=True, timeout=240, **kwargs)
    if result.returncode:
        (out / 'command_error.txt').write_bytes(result.stderr if isinstance(result.stderr, bytes) else result.stderr.encode())
        raise RuntimeError('Command failed; inspect local command_error.txt (not printed to avoid secrets)')
    return result.stdout

tables = psql(env, "BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename; COMMIT;").split()
assert len(tables) == 38
assert all(t.replace('_','').isalnum() for t in tables)
sql = "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL timezone='UTC';\n" + '\n'.join(
    f"SELECT jsonb_build_object('table','{t}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.\"{t}\" x;" for t in tables
) + '\nCOMMIT;'
before = psql(env, sql)
(out / 'source_before.jsonl').write_text(before, encoding='utf-8')
counts = {r['table']: r['count'] for r in map(json.loads, before.splitlines())}
assert counts['lich_su_tieu_thu'] == 5105 and counts['ke_hoach_san_xuat'] == 6
assert all(counts[t] == 0 for t in ['ton_kho_nguyen_lieu','giao_dich_ton_kho','giu_nguyen_lieu_san_xuat','phieu_xuat_nguyen_lieu','phieu_nhan_nguyen_lieu','don_mua_nguyen_lieu'])
identity = json.loads(psql(env,"BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
assert identity == {'database':'milano_coffee','cluster_id':'7690187069159739426'}
backup = out / 'milano_coffee_before_inventory_probe.dump'
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
print('Backup saved; restoring new clone ' + clone, flush=True)
run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone])
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,'--confirm-database',clone,'--file',str(backup)])
def clone_read():
    return run([docker,'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"','sh',clone], input=sql,text=True,encoding='utf-8')
clone_before = clone_read()
assert clone_before == before, 'Restored data differs from backup source'
(out/'clone_before.jsonl').write_text(clone_before,encoding='utf-8')
preview = ROOT/'reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'
assert file_digest(preview)=='507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5'
payload = json.dumps({'clone':clone,'preview':base64.b64encode(preview.read_bytes()).decode()})
probe_code=(ROOT/'scripts/inventory_import_clone_probe.py').read_text(encoding='utf-8')
try:
    raw=run([docker,'exec','-i','-w','/app','milano_backend','python','-c',probe_code],input=payload,text=True,encoding='utf-8')
    report=json.loads(raw)
    for key, content in report.pop('files',{}).items():
        (out/key).write_bytes(base64.b64decode(content))
    (out/'clone_probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
finally:
    after=psql(env,sql)
    (out/'source_after.jsonl').write_text(after,encoding='utf-8')
    clone_after=clone_read()
    (out/'clone_after.jsonl').write_text(clone_after,encoding='utf-8')
    checks={'source_38_tables_unchanged':before==after,'clone_business_rows_rolled_back':clone_before==clone_after,
            'backup_sha256':file_digest(backup),'restored_clone_matched_source':True,'source_identity':identity,
            'clone_database':clone,'full_import_performed':False,'live_import_performed':False,
            'preview_sha256':file_digest(preview),'note':'Clone sequences may advance; clone rows are rolled back. No sequence reset.'}
    (out/'verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    assert checks['source_38_tables_unchanged'] and checks['clone_business_rows_rolled_back']
print(json.dumps({'directory':str(out),'verification':checks,'probe':report},ensure_ascii=False,indent=2))
