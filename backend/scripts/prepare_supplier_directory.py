"""Read project schema/data, back up and migrate an isolated supplier test DB."""
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql,file_digest
ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('supplier_directory_')
docker=executable('docker');env,_=config();env['THESIS_DOCKER']='1'
def run(cmd,**kwargs):
 r=subprocess.run(cmd,capture_output=True,timeout=300,**kwargs)
 if r.returncode:
  (out/'error.log').write_bytes(r.stderr if isinstance(r.stderr,bytes) else r.stderr.encode());raise RuntimeError('Inspect error.log')
 return r.stdout
identity=json.loads(psql(env,"BEGIN READ ONLY; SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;").strip())
assert identity=={'database':'milano_coffee','cluster_id':'7690187069159739426'}
tables=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
fp="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{n}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM {n} x;" for n in tables)+'\nCOMMIT;'
before=psql(env,fp);(out/'source_before.jsonl').write_text(before,encoding='utf-8')
schema=psql(env,"""BEGIN READ ONLY; SELECT jsonb_build_object('columns',
 (SELECT jsonb_agg(t) FROM (SELECT column_name,data_type,is_nullable,column_default FROM information_schema.columns
 WHERE table_schema='public' AND table_name IN ('nha_cung_cap','ly_do','ly_do_chuc_nang') ORDER BY table_name,ordinal_position) t),
 'supplier_rows',(SELECT jsonb_agg(to_jsonb(n)) FROM nha_cung_cap n),
 'reasons',(SELECT jsonb_agg(to_jsonb(l)) FROM ly_do l),
 'reason_functions',(SELECT jsonb_agg(to_jsonb(l)) FROM ly_do_chuc_nang l),
 'foreign_keys',(SELECT jsonb_agg(t) FROM (SELECT conname,conrelid::regclass::text AS child,confrelid::regclass::text AS parent,pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace) t)); COMMIT;""")
(out/'schema_and_suppliers_before.json').write_text(schema,encoding='utf-8')
backup=out/'milano_coffee_before_supplier_directory.dump'
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
clone='milano_supplier_test_'+out.name.removeprefix('supplier_directory_')
run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone])
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,'--confirm-database',clone,'--file',str(backup)])
def clone_sql(sql):return run([docker,'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"','sh',clone],input=sql,text=True,encoding='utf-8')
assert clone_sql(fp)==before
migration=ROOT.parent/'database/migrations/20261123_supplier_contact_details.sql'
clone_sql(migration.read_text(encoding='utf-8'));clone_sql(migration.read_text(encoding='utf-8'))
assert clone_sql("SELECT count(*) FROM nha_cung_cap WHERE ma_so_thue IS NOT NULL OR nguoi_lien_he IS NOT NULL OR so_dien_thoai IS NOT NULL OR email IS NOT NULL OR dia_chi IS NOT NULL OR ghi_chu IS NOT NULL;").strip()=='0'
assert psql(env,fp)==before,'Project changed during preparation'
record={'passed':True,'identity':identity,'clone':clone,'backup':str(backup),'backup_sha256':file_digest(backup),
 'backup_restored_and_verified':True,'migration':str(migration),'migration_sha256':file_digest(migration),
 'migration_applied_twice_on_clone':True,'old_contacts_all_null':True,'source_unchanged':True}
(out/'preflight.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
