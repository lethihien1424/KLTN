"""Run in a one-off container. Read-only inventory and dependency snapshot."""
import json
from pathlib import Path
from sqlalchemy import text
from src.core.database import engine

out=Path('/proposal')
with engine.connect() as c, c.begin():
    c.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY'))
    c.execute(text("SET LOCAL timezone='UTC'"))
    identity=dict(c.execute(text("SELECT current_database() AS database,(SELECT system_identifier::text FROM pg_control_system()) AS cluster_id")).mappings().one())
    assert identity=={'database':'milano_coffee','cluster_id':'7690187069159739426'}
    tables=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
    data={t:list(c.scalars(text(f'SELECT to_jsonb(t) FROM public.{t} t'))) for t in tables}
    fingerprints={t:c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM public.{t} x")) for t in tables}
    fks=[dict(r) for r in c.execute(text("""SELECT conname,conrelid::regclass::text AS child,confrelid::regclass::text AS parent,
      pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace ORDER BY 2,1""")).mappings()]
    views=list(c.scalars(text("SELECT to_jsonb(v) FROM pg_views v WHERE schemaname='public'")))
    matviews=list(c.scalars(text("SELECT to_jsonb(v) FROM pg_matviews v WHERE schemaname='public'")))
    columns=list(c.scalars(text("SELECT to_jsonb(x) FROM (SELECT table_name,column_name,data_type,is_nullable,column_default,is_generated FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position) x")))
(out/'source_snapshot.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
(out/'source_inventory.json').write_text(json.dumps({'identity':identity,'counts':{t:len(v) for t,v in data.items()},
    'fingerprints':fingerprints,'foreign_keys':fks,'views':views,'materialized_views':matviews,'columns':columns},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'identity':identity,'tables':len(tables),'counts':{t:len(v) for t,v in data.items() if v}},ensure_ascii=False))
