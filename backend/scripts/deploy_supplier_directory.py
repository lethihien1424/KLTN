"""Guarded additive project migration; run only after clone checks pass."""
from pathlib import Path
import subprocess,sys,json,re
from thesis_db_cli import executable,config,psql,file_digest

root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(root/'backend/reports')
pre=json.loads((out/'preflight.json').read_text())
assert json.loads((out/'backend_checks.json').read_text())['passed']
assert json.loads((out/'clone_ui_checks.json').read_text())['passed']
migration=root/'database/migrations/20261123_supplier_contact_details.sql'
assert file_digest(migration)==pre['migration_sha256']
env,_=config();env['THESIS_DOCKER']='1'
identity=json.loads(psql(env,"SELECT json_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system()));"))
assert identity==pre['identity']
baseline=[json.loads(s) for s in (out/'source_before.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
columns=['ma_so_thue','nguoi_lien_he','so_dien_thoai','email','dia_chi','ghi_chu']
def fingerprint(project_old=False):
    statements=[]
    for item in baseline:
        name=item['table'];assert re.fullmatch('[a-z_]+',name)
        value='to_jsonb(x)'
        if name=='nha_cung_cap' and project_old:value+="-ARRAY["+','.join("'"+c+"'" for c in columns)+']'
        statements.append(f"SELECT jsonb_build_object('table','{name}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg({value} ORDER BY ({value})::text),'[]'::jsonb)::text)) FROM {name} x;")
    return "BEGIN READ ONLY; SET LOCAL timezone='UTC';"+'\n'.join(statements)+'COMMIT;'
def run(args):
    r=subprocess.run(args,capture_output=True,timeout=300)
    if r.returncode:
        (out/'deployment_error.log').write_bytes(r.stderr);raise RuntimeError('See deployment_error.log')
    return r.stdout
assert psql(env,fingerprint())==(out/'source_before.jsonl').read_text(encoding='utf-8'),'Project changed since preflight; review before deploying'
docker=executable('docker');compose=[docker,'compose','-f',str(root/'docker-compose.yml'),'-f',str(root/'docker-compose.history-deploy.yml')]
run(compose+['stop','frontend','backend'])
try:
    assert psql(env,fingerprint())==(out/'source_before.jsonl').read_text(encoding='utf-8'),'Concurrent changes detected'
    backup=out/'milano_coffee_before_supplier_directory_deploy.dump'
    assert not backup.exists(),'Do not overwrite deployment backup'
    run([sys.executable,str(root/'backend/scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
    # Every existing row must survive the DDL exactly, checked before COMMIT.
    guards=[]
    for item in baseline:
        name=item['table']
        if name=='schema_migrations':continue
        value='to_jsonb(x)'
        if name=='nha_cung_cap':value+="-ARRAY["+','.join("'"+c+"'" for c in columns)+']'
        digest=item['fingerprint'];assert re.fullmatch('[0-9a-f]{32}',digest)
        guards.append(f"IF (SELECT md5(coalesce(jsonb_agg({value} ORDER BY ({value})::text),'[]'::jsonb)::text) FROM {name} x)<>'{digest}' THEN RAISE EXCEPTION 'Preservation check failed: {name}'; END IF;")
    sql=migration.read_text(encoding='utf-8').removesuffix('\n')
    assert sql.endswith('COMMIT;');sql=sql[:-len('COMMIT;')]
    sql+="SET LOCAL timezone='UTC'; DO $$ BEGIN\n"+'\n'.join(guards)+'\nEND $$; COMMIT;'
    (out/'applied_migration_with_preservation_checks.sql').write_text(sql,encoding='utf-8')
    psql(env,sql)
    after=psql(env,fingerprint(project_old=True));(out/'source_after_projected.jsonl').write_text(after,encoding='utf-8')
    after_rows={r['table']:r for r in map(json.loads,after.splitlines())}
    assert all(after_rows[r['table']]==r for r in baseline if r['table']!='schema_migrations')
    assert after_rows['schema_migrations']['count']==next(r['count'] for r in baseline if r['table']=='schema_migrations')+1
    assert psql(env,'SELECT count(*) FROM nha_cung_cap WHERE '+' OR '.join(c+' IS NOT NULL' for c in columns)+';').strip()=='0'
    record={'passed':True,'identity':identity,'backup':str(backup),'backup_sha256':file_digest(backup),
      'migration':str(migration),'migration_sha256':file_digest(migration),'all_existing_rows_and_supplier_scores_preserved':True,
      'supplier_contact_values_all_null':True,'preserved_tables':len(baseline)-1}
    (out/'deployment.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
finally:
    run(compose+['up','-d','--no-deps','backend','frontend'])
print(json.dumps(record))
