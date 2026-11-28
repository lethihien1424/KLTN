"""Read actual deployed HTTP endpoints and browser UI against milano_coffee.

No response replay, no login POST, and no browser writes. Full data fingerprints
before/after ensure the smoke test did not change project data.
"""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
from thesis_db_cli import config,executable,psql

ROOT=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('historical_stock_live_')
load=json.loads((out/'live_result.json').read_text(encoding='utf-8'))
assert load['passed'] and load['database']=='milano_coffee'
env,_=config();env['THESIS_DOCKER']='1'
tables=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
fingerprint_sql="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{n}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{n} x;" for n in tables)+'\nCOMMIT;'
before=psql(env,fingerprint_sql)
(out/'before_http.jsonl').write_text(before,encoding='utf-8')
token_code=r'''
import json
from sqlalchemy import text,select
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.core.security import create_access_token
from src.models.user_model import User
from src.dependencies.permission_dependency import _get_selected_permissions
with Session(engine) as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 identity=dict(db.execute(text("SELECT current_database() AS database,(SELECT system_identifier::text FROM pg_control_system()) AS cluster_id")).mappings().one())
 assert identity=={'database':'milano_coffee','cluster_id':'7690187069159739426'}
 needed={(f,'XEM') for f in ['ton_kho_nguyen_lieu','don_mua_nguyen_lieu','nha_cung_cap','nguyen_lieu']}
 users=list(db.scalars(select(User).where(User.trang_thai=='HOAT_DONG').order_by(User.ma_nguoi_dung)))
 user=next(u for u in users if needed.issubset(_get_selected_permissions(db,u)))
 print(json.dumps({'token':create_access_token(user.ma_nguoi_dung,user.vai_tro),'identity':identity}))
'''
run=subprocess.run([executable('docker'),'exec','-i','-w','/app','milano_backend','python','-c',token_code],
 capture_output=True,text=True,encoding='utf-8',timeout=60)
if run.returncode:
 (out/'http_token_error.log').write_text(run.stderr,encoding='utf-8')
 raise RuntimeError('Cannot obtain an existing authorized read identity; inspect local log')
identity=json.loads(run.stdout);token=identity.pop('token')

responses={}
def get(path):
 req=urllib.request.Request('http://localhost:8000'+path,headers={'Authorization':'Bearer '+token})
 with urllib.request.urlopen(req,timeout=90) as response:
  assert response.status==200
  body=json.load(response)
 responses[path]=body
 return body

browser=r'''
const {chromium}=require('@playwright/test');const fs=require('fs');const path=require('path');
(async()=>{
 const out=process.env.HISTORY_LIVE_OUTPUT;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const writes=[],responses=[],errors=[];
 page.on('response',r=>{if(new URL(r.url()).pathname.startsWith('/api/'))responses.push({path:new URL(r.url()).pathname,status:r.status()});});
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(token=>sessionStorage.setItem('access_token',token),process.env.MILANO_LIVE_TEST_TOKEN);
 await page.route('**/api/**',route=>{
  if(!['GET','HEAD','OPTIONS'].includes(route.request().method())){
   writes.push(route.request().method()+' '+new URL(route.request().url()).pathname);return route.abort();
  }
  return route.continue();
 });
 try {
  await page.goto('http://localhost:5173/#/ton-kho');
  await page.getByText(/^NL0001 ·/).first().waitFor();
  const stockRow=page.getByRole('row').filter({has:page.getByText(/^NL0001 ·/)});
  await stockRow.getByText('120,01 kg',{exact:true}).first().waitFor();
  await page.screenshot({path:path.join(out,'ui_live_inventory.png'),fullPage:true});
  await stockRow.getByRole('button',{name:'Chi tiết tồn kho',exact:true}).click();
  await page.getByRole('heading',{name:'Chi tiết tồn kho · Robusta',exact:true}).waitFor();
  await page.getByRole('tabpanel').getByText('120,01 kg',{exact:true}).first().waitFor();
  await page.getByRole('tab',{name:'Lịch sử nhập–xuất',exact:true}).click();
  await page.getByRole('tabpanel').getByRole('cell',{name:'Xuất',exact:true}).first().waitFor();
  await page.screenshot({path:path.join(out,'ui_live_stock_movements.png'),fullPage:true});
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.getByRole('button',{name:'Phiếu xuất lịch sử',exact:true}).click();
  await page.getByText('5099 phiếu xuất lịch sử',{exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_live_historical_issues.png'),fullPage:true});
  await page.getByLabel('Tìm phiếu xuất lịch sử').fill('MP50000000002');
  await page.getByText('1 phiếu xuất lịch sử',{exact:true}).waitFor();
  await page.getByRole('heading',{name:'SIMSX000002 · MP50000000002',exact:true}).waitFor();
  await page.getByRole('cell',{name:'0,88 kg',exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_live_issue_sample.png'),fullPage:true});
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.goto('http://localhost:5173/#/lich-su-nhap-nguyen-lieu');
  await page.getByRole('heading',{name:'Lịch sử nhập nguyên liệu',exact:true}).waitFor();
  await page.getByRole('cell').filter({hasText:/PN[0-9]+/}).first().waitFor();
  await page.screenshot({path:path.join(out,'ui_live_receipt_history.png'),fullPage:true});
  await page.getByRole('button',{name:'Chi tiết lần nhập',exact:true}).first().click();
  await page.getByRole('heading',{name:/^Chi tiết lần nhập · PN/}).waitFor();
  await page.getByText(/MO_PHONG SIMPN/).waitFor();
  await page.screenshot({path:path.join(out,'ui_live_receipt_detail.png'),fullPage:true});
  if(writes.length||errors.length||responses.some(r=>r.status>=400))throw Error(JSON.stringify({writes,errors,bad:responses.filter(r=>r.status>=400)}));
  const report={passed:true,mode:'DEPLOYED_FRONTEND_AND_BACKEND_REAL_PROJECT_DATABASE',simulation:true,blocked_writes:writes,page_errors:errors,responses};
  fs.writeFileSync(path.join(out,'browser_live_result.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({passed:true,api_responses:responses.length,writes:0}));
 }catch(error){await page.screenshot({path:path.join(out,'ui_live_test_failure.png'),fullPage:true});throw error;
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
'''
try:
 stocks=get('/api/ton-kho-nguyen-lieu?latest_only=true')
 expected={r['material']:Decimal(r['closing']) for r in load['result']['totals']}
 assert len(stocks)==6
 assert {r['ma_nguyen_lieu']:Decimal(r['ton_kho_thuc_te']) for r in stocks}==expected
 assert all(r['ngay_ghi_nhan']=='2026-11-22' and Decimal(r['so_luong_book'])==0 for r in stocks)
 receipts=get('/api/giao-nguyen-lieu/lich-su')
 assert len(receipts)==2445 and sum(len(r['chi_tiet']) for r in receipts)==2835
 assert all('MO_PHONG' in r['ghi_chu'] and r['nguon']=='THUC_TE' for r in receipts)
 receipt=get('/api/giao-nguyen-lieu/lich-su/phieu/'+receipts[0]['ma_phieu_nhan'])
 assert all(line['ma_giao_dich_kho'] and line['ton_truoc'] is not None and line['ton_sau'] is not None for line in receipt['chi_tiet'])
 issues=get('/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=0&limit=50&search=')
 assert issues['total']==5099 and len(issues['items'])==50
 sample=get('/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=0&limit=50&search=MP50000000002')
 assert sample['total']==1 and sample['items'][0]['ma_lo']=='SIMSX000002'
 assert {r['ma_nguyen_lieu']:Decimal(r['so_luong']) for r in sample['items'][0]['chi_tiet']}=={'NL0001':Decimal('5.00'),'NL0003':Decimal('0.88')}
 assert len(get('/api/ton-kho-nguyen-lieu/san-xuat/ke-hoach'))==6
 for material,closing in expected.items():
  detail=get('/api/ton-kho-nguyen-lieu/'+material+'/chi-tiet')
  assert Decimal(detail['ton_kho']['ton_kho_thuc_te'])==closing
  assert Decimal(detail['da_giu_chua_co_nguon'])==0 and not detail['giu_theo_ke_hoach']
  assert all(Decimal(r['ton_sau'])>=0 for r in detail['giao_dich'])
 (out/'http_live_responses.json').write_text(json.dumps({'passed':True,**identity,'simulation':True,'responses':responses},ensure_ascii=False),encoding='utf-8')
 env['MILANO_LIVE_TEST_TOKEN']=token;env['HISTORY_LIVE_OUTPUT']=str(out)
 ui=subprocess.run([executable('node'),'-e',browser],cwd=ROOT.parent/'frontend',env=env,
    capture_output=True,text=True,encoding='utf-8',timeout=240)
 (out/'browser_live_run.log').write_text(ui.stdout+ui.stderr,encoding='utf-8')
 assert ui.returncode==0,'Live browser verification failed; inspect browser_live_run.log'
 print(json.dumps({'http_passed':True,'browser_passed':True,'database':'milano_coffee','simulation':True}))
finally:
 env.pop('MILANO_LIVE_TEST_TOKEN',None)
 after=psql(env,fingerprint_sql)
 (out/'after_http.jsonl').write_text(after,encoding='utf-8')
 (out/'http_database_unchanged.json').write_text(json.dumps({'all_40_tables_unchanged':before==after}),encoding='utf-8')
 assert before==after,'Project data changed during read-only smoke tests'
