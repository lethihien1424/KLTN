"""Execute the approved cleanup in separate, evidence-recorded stages.

prepare: verify project/DB, stop app writers, save backup/baseline.
trial: restore into a new DB, prove restored content matches, clean and verify.
live: require successful trial, unchanged source/scripts, then clean and verify.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys

from thesis_db_cli import PROJECT, ROOT, config, executable, file_digest

SOURCE = 'milano_coffee'
SQLDIR = PROJECT / 'database/maintenance'
CLI = ROOT / 'scripts/thesis_db_cli.py'
ENV, _ = config()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def command(args, *, input=None, binary=False):
    result = subprocess.run(args, input=input, capture_output=True, text=not binary,
                            encoding=None if binary else 'utf-8', env=ENV, timeout=180)
    if result.returncode:
        # Do not expose row values or connection credentials from server errors.
        raise RuntimeError(f'Command failed (exit {result.returncode}); private diagnostics suppressed')
    return result.stdout


def docker(*args, **kwargs):
    return command([executable('docker'), *args], **kwargs)


def query(database, sql):
    return docker('exec','-i','milano_postgres','sh','-c',
                  'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"',
                  'sh',database,input="SET TIME ZONE 'Asia/Ho_Chi_Minh';\n"+sql)


def rows(database, sql):
    return [json.loads(line) for line in query(database,sql).splitlines() if line.strip()]


def identity(database):
    return rows(database,"BEGIN READ ONLY; SELECT jsonb_build_object('database',current_database(),'cluster_id',(SELECT system_identifier::text FROM pg_control_system())); COMMIT;")[0]


def scripts():
    return {str(p.relative_to(PROJECT)):file_digest(p) for p in [CLI,*sorted(SQLDIR.glob('*.sql'))]}


def scope():
    sql = (SQLDIR/'02_clean.sql').read_text(encoding='utf-8')
    groups = {k:re.findall(r"'([^']+)'",re.search(k+r' text\[\] := ARRAY\[(.*?)\];',sql).group(1))
              for k in ['delete_tables','keep_tables','mixed_tables']}
    audit = re.search(r'^  DELETE FROM public.nhat_ky_hoat_dong WHERE (.*);$',sql,re.M).group(1)
    return groups,audit


def snapshot(database):
    groups,audit = scope()
    queries = []
    names = sorted(sum(groups.values(),[]))
    for name in names:
        queries.append(f"SELECT jsonb_build_object('section','full_table','table','{name}','rows',count(*),'digest',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.\"{name}\" x;")
    queries.extend([
        "SELECT jsonb_build_object('section','supplier_master','digest',md5(coalesce(jsonb_agg(to_jsonb(x)-'diem_dieu_kien_thuong_mai'-'ty_le_giao_dung_han_thuc_te'-'ty_le_giao_du_thuc_te' ORDER BY ma_ncc),'[]'::jsonb)::text)) FROM public.nha_cung_cap x;",
        f"SELECT jsonb_build_object('section','retained_audit','rows',count(*),'digest',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY ma_nhat_ky),'[]'::jsonb)::text)) FROM public.nhat_ky_hoat_dong x WHERE NOT ({audit});",
        "SELECT jsonb_build_object('section','schema','rows',coalesce(jsonb_agg(t ORDER BY t.table_name,t.ordinal_position),'[]'::jsonb)) FROM (SELECT table_name,ordinal_position,column_name,data_type,is_nullable,column_default,is_generated FROM information_schema.columns WHERE table_schema='public') t;",
        "SELECT jsonb_build_object('section','constraints','rows',coalesce(jsonb_agg(t ORDER BY t.table_name,t.conname),'[]'::jsonb)) FROM (SELECT c.relname AS table_name,f.conname,pg_get_constraintdef(f.oid) AS definition FROM pg_constraint f JOIN pg_class c ON c.oid=f.conrelid WHERE c.relnamespace='public'::regnamespace) t;",
        "SELECT jsonb_build_object('section','triggers','rows',coalesce(jsonb_agg(t ORDER BY t.table_name,t.tgname),'[]'::jsonb)) FROM (SELECT c.relname AS table_name,g.tgname,pg_get_triggerdef(g.oid) AS definition,pg_get_functiondef(g.tgfoid) AS function FROM pg_trigger g JOIN pg_class c ON c.oid=g.tgrelid WHERE NOT g.tgisinternal AND c.relnamespace='public'::regnamespace) t;",
    ])
    result = rows(database,"BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL statement_timeout='60s';\n"+'\n'.join(queries)+'\nCOMMIT;')
    seq_names = rows(database,"BEGIN READ ONLY; SELECT jsonb_build_object('name',sequencename) FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename; COMMIT;")
    seq_sql = '\n'.join("SELECT jsonb_build_object('name','"+r['name'].replace("'","''")+"','last_value',last_value,'is_called',is_called) FROM public.\""+r['name'].replace('"','""')+'\";' for r in seq_names)
    result.append({'section':'sequences','rows':rows(database,'BEGIN READ ONLY;\n'+seq_sql+'\nCOMMIT;')})
    return result


def canonical_constraints(value):
    """Normalize only varchar[] -> text[] casts expanded by pg_dump/restore.

    Same scalar literal elements and order are retained; no other constraint
    differences are accepted. Raw metadata is retained in evidence files.
    """
    result=json.loads(json.dumps(value))
    for constraint in result:
        def expanded(match):
            items=match.group(1).split(', ')
            if not all(re.fullmatch(r"'(?:[^']|'')*'::character varying",item) for item in items):
                return match.group(0)
            return 'ARRAY['+', '.join('('+item+')::text' for item in items)+']'
        constraint['definition']=re.sub(r'\(ARRAY\[(.*?)\]\)::text\[\]',expanded,constraint['definition'])
    return result


def equivalent(a,b):
    def normalized(items):
        items=json.loads(json.dumps(items))
        for item in items:
            if item['section']=='constraints':
                item['rows']=canonical_constraints(item['rows'])
        return items
    return normalized(a)==normalized(b)


def check_after(database, baseline, before):
    verification = rows(database,(SQLDIR/'03_verify.sql').read_text(encoding='utf-8'))
    if any(r['rows']!=0 for r in verification if r['section'] in ['transaction_remaining','stale_supplier_metrics','transaction_audit_remaining']):
        raise RuntimeError('Post-clean transaction/KPI check failed')
    expected = {r['table']:r['rows'] for r in baseline if r['section']=='retained_fingerprint'}
    actual = {r['table']:r['rows'] for r in verification if r['section']=='retained_fingerprint'}
    if expected!=actual or not expected:
        raise RuntimeError('Retained fingerprints changed')
    after = snapshot(database)
    groups,_ = scope()
    for old in before:
        section=old['section']
        if section=='full_table':
            if old['table'] in groups['delete_tables'] or old['table'] in ['nha_cung_cap','nhat_ky_hoat_dong']:
                continue
            new=next(r for r in after if r['section']==section and r.get('table')==old['table'])
        else:
            new=next(r for r in after if r['section']==section)
        if not equivalent([old],[new]):
            raise RuntimeError(f'Retained data, schema or sequences changed: {section}')
    return {'verification':verification,'after_snapshot':after,'status':'PASS'}


def clean(database):
    literal=database.replace("'","''")
    return query(database,"SELECT set_config('thesis_cleanup.confirm_database','"+literal+"',false);\n"+(SQLDIR/'02_clean.sql').read_text(encoding='utf-8'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['prepare','trial','live'])
    p.add_argument('--run',type=Path,required=True)
    args=p.parse_args()
    run=args.run.resolve()
    if not run.is_relative_to((ROOT/'reports').resolve()):
        raise RuntimeError('Run evidence must remain under backend/reports')
    if args.stage=='prepare':
        run.mkdir(exist_ok=False)
        approved=json.loads((ROOT/'reports/thesis_before_review_final.json').read_text(encoding='utf-8'))
        historical=json.loads((ROOT/'reports/thesis_database_inspection.json').read_text(encoding='utf-8'))
        save(run/'approved_baseline.json',approved)
        save(run/'previous_inspection.json',historical)
        services=[json.loads(line) for line in docker('compose','ps','--format','json').splitlines() if line.strip()]
        for service in ['postgres','backend']:
            info=next(r for r in services if r['Service']==service)
            labels=info['Labels']
            if isinstance(labels,str):
                labels=dict(part.split('=',1) for part in labels.split(',') if '=' in part)
            if Path(labels['com.docker.compose.project.working_dir']).resolve()!=PROJECT.resolve():
                raise RuntimeError('Docker Compose workspace differs')
        (run/'inspect.log').write_text(command([sys.executable,str(CLI),'inspect','--docker']),encoding='utf-8')
        inspected=json.loads((ROOT/'reports/thesis_database_inspection.json').read_text(encoding='utf-8'))
        if inspected['server'][0]['cluster_id']!=historical['server'][0]['cluster_id'] or inspected['server'][0]['database']!=SOURCE:
            raise RuntimeError('Project database identity changed')
        save(run/'inspection.json',inspected)
        # Stop app writers, leaving the DB container running. No automatic restart/seed.
        (run/'stop.log').write_text(docker('compose','stop','backend','frontend'),encoding='utf-8')
        sessions=rows(SOURCE,"BEGIN READ ONLY; SELECT jsonb_build_object('pid',pid,'application',application_name,'state',state) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type='client backend'; COMMIT;")
        save(run/'other_sessions.json',sessions)
        if sessions:
            raise RuntimeError('Other source DB clients remain; do not delete')
        (run/'backup.log').write_text(command([sys.executable,str(CLI),'backup','--docker','--file',str(run/'before.dump')]),encoding='utf-8')
        (run/'counts.log').write_text(command([sys.executable,str(CLI),'counts','--docker','--baseline',str(run/'baseline.json')]),encoding='utf-8')
        baseline=json.loads((run/'baseline.json').read_text(encoding='utf-8'))
        old={r['table']:r['rows'] for r in approved if r['section']=='count'}
        new={r['table']:r['rows'] for r in baseline if r['section']=='count'}
        changes=[{'table':t,'approved':old.get(t),'current':new.get(t)} for t in sorted(old.keys()|new.keys()) if old.get(t)!=new.get(t)]
        audit=next(r['rows'] for r in baseline if r['section']=='audit_to_delete')
        if audit!=77:
            changes.append({'audit_to_delete':audit,'approved':77})
        for key in ['relations','columns','foreign_keys','triggers']:
            if historical[key]!=inspected[key]:
                changes.append({'metadata_changed':key})
        save(run/'differences.json',changes)
        before=snapshot(SOURCE)
        save(run/'before_snapshot.json',before)
        thresholds=next(r['rows'] for r in baseline if r['section']=='stock_configuration')
        save(run/'stock_configuration.json',thresholds)
        state={'prepared_at':datetime.now().isoformat(),'source':SOURCE,'identity':identity(SOURCE),
               'scripts':scripts(),'differences':changes,'trial_database':'milano_coffee_cleanup_trial_'+datetime.now().strftime('%Y%m%d_%H%M%S'),
               'trial_status':'NOT_RUN','live_status':'NOT_RUN','stock_configuration_rows':len(thresholds)}
        save(run/'state.json',state)
        print(json.dumps({'stage':'prepare','differences':changes,'counts':new,'audit_to_delete':audit,'threshold_rows':len(thresholds),'run':str(run)},ensure_ascii=False))
        return
    state=json.loads((run/'state.json').read_text(encoding='utf-8'))
    if state['differences']:
        raise RuntimeError('Scope/count differences require reporting before any cleanup')
    if scripts()!=state['scripts'] or identity(SOURCE)!=state['identity']:
        raise RuntimeError('Scripts or source identity changed since prepare')
    baseline=json.loads((run/'baseline.json').read_text(encoding='utf-8'))
    before=json.loads((run/'before_snapshot.json').read_text(encoding='utf-8'))
    if snapshot(SOURCE)!=before:
        raise RuntimeError('Source changed since backup/baseline')
    backup=run/'before.dump'
    metadata=json.loads(Path(str(backup)+'.json').read_text(encoding='utf-8'))
    if metadata['sha256']!=file_digest(backup) or metadata['identity']!=state['identity']:
        raise RuntimeError('Backup identity/checksum mismatch')
    if args.stage=='trial':
        db=state['trial_database']
        if not re.fullmatch(r'milano_coffee_cleanup_trial_\d{8}_\d{6}',db) or db==SOURCE:
            raise RuntimeError('Invalid trial DB name')
        if not (run/'trial_restored_snapshot.json').exists():
            docker('exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',db)
            (run/'restore.log').write_text(command([sys.executable,str(CLI),'restore','--docker','--database',db,'--confirm-database',db,'--file',str(backup)]),encoding='utf-8')
        restored=snapshot(db)
        save(run/'trial_restored_snapshot.json',restored)
        if not equivalent(restored,before):
            raise RuntimeError('Restored clone differs from backed-up source')
        save(run/'trial_baseline.json',rows(db,(SQLDIR/'01_counts.sql').read_text(encoding='utf-8')))
        (run/'trial_clean.log').write_text(clean(db),encoding='utf-8')
        result=check_after(db,baseline,before)
        save(run/'trial_result.json',result)
        if snapshot(SOURCE)!=before:
            raise RuntimeError('Source changed during trial')
        state['trial_status']='PASS'
        state['trial_completed_at']=datetime.now().isoformat()
    else:
        if state['trial_status']!='PASS' or state['live_status']!='NOT_RUN':
            raise RuntimeError('Successful trial required; live cleanup may run once')
        # Same backup/script/baseline now proven on the restored clone.
        (run/'live_clean.log').write_text(clean(SOURCE),encoding='utf-8')
        state['live_status']='COMMITTED_PENDING_VERIFICATION'
        save(run/'state.json',state)
        result=check_after(SOURCE,baseline,before)
        save(run/'live_result.json',result)
        state['live_status']='PASS'
        state['live_completed_at']=datetime.now().isoformat()
    save(run/'state.json',state)
    print(json.dumps({'stage':args.stage,'trial_status':state['trial_status'],'live_status':state['live_status'],'database':state['trial_database'] if args.stage=='trial' else SOURCE,'run':str(run)},ensure_ascii=False))


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print(f'FAILED: {type(error).__name__}: '+(str(error) if isinstance(error,RuntimeError) else 'details suppressed'),file=sys.stderr)
        sys.exit(1)
