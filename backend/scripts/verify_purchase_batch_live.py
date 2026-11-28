"""Real project HTTP/browser checks after W7_L30; all requests read-only."""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import urllib.request,urllib.error
from thesis_db_cli import executable,config,psql

ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_live_')
pre=json.loads((out/'preflight.json').read_text());result=json.loads((out/'live_result.json').read_text(encoding='utf-8'))
assert result['passed'] and result['committed'] and result['database']=='milano_coffee'
proposal=Path(pre['proposal_dir']);source=json.loads((proposal/'source_snapshot.json').read_text(encoding='utf-8'))
expected=result['post_commit']['dependent_reports'];expected_closing=result['result']['closing']
env,_=config();env['THESIS_DOCKER']='1'
names=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
fp="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{n}','count',count(*),'fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{n} x;" for n in names)+'\nCOMMIT;'
before=psql(env,fp);(out/'before_http.jsonl').write_text(before,encoding='utf-8')
code=r'''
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
 assert db.scalar(text('SELECT current_database()'))=='milano_coffee'
 assert db.scalar(text('SELECT system_identifier::text FROM pg_control_system()'))=='7690187069159739426'
 needed={(f,'XEM') for f in ['ton_kho_nguyen_lieu','don_mua_nguyen_lieu','nha_cung_cap','hieu_suat_nha_cung_cap','dashboard_mua_hang','nhu_cau_nguyen_lieu']}
 users=list(db.scalars(select(User).where(User.trang_thai=='HOAT_DONG').order_by(User.ma_nguoi_dung)))
 user=next(u for u in users if needed.issubset(_get_selected_permissions(db,u)))
 print(json.dumps({'token':create_access_token(user.ma_nguoi_dung,user.vai_tro)}))
'''
token_run=subprocess.run([executable('docker'),'exec','-i','-w','/app','milano_backend','python','-c',code],capture_output=True,text=True,encoding='utf-8',timeout=60)
if token_run.returncode:
 (out/'token_error.log').write_text(token_run.stderr,encoding='utf-8');raise RuntimeError('Read identity check failed')
token=json.loads(token_run.stdout)['token'];responses={}
def get(path):
 req=urllib.request.Request('http://localhost:8000'+path,headers={'Authorization':'Bearer '+token})
 with urllib.request.urlopen(req,timeout=90) as response:
  assert response.status==200;body=json.load(response)
 responses[path]=body;return body

browser=r'''
const {chromium}=require('@playwright/test');const fs=require('fs');const path=require('path');
(async()=>{
 const out=process.env.W7_OUTPUT;const fixture=JSON.parse(process.env.W7_FIXTURE);
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});const writes=[],errors=[],responses=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(new URL(r.url()).pathname.startsWith('/api/'))responses.push({path:new URL(r.url()).pathname,status:r.status()});});
 await page.addInitScript(token=>sessionStorage.setItem('access_token',token),process.env.MILANO_LIVE_TEST_TOKEN);
 await page.route('**/api/**',route=>{
  if(!['GET','HEAD','OPTIONS'].includes(route.request().method())){writes.push(route.request().method()+' '+new URL(route.request().url()).pathname);return route.abort();}
  return route.continue();
 });
 try{
  await page.goto('http://localhost:5173/#/don-mua');
  await page.getByRole('heading',{name:'Đơn mua nguyên liệu',exact:true}).waitFor();
  await page.getByText('306',{exact:true}).first().waitFor();
  await page.getByRole('cell',{name:fixture.orderCode,exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_W7_orders.png'),fullPage:true});
  await page.goto('http://localhost:5173/#/don-mua/'+fixture.orderCode);
  await page.getByRole('heading',{name:fixture.orderCode,exact:true}).waitFor();
  await page.getByText(/MO_PHONG PURCHASE_BATCH_V2 SHA256=/).waitFor();
  await page.screenshot({path:path.join(out,'ui_W7_order_detail.png'),fullPage:true});
  await page.goto('http://localhost:5173/#/lich-su-nhap-nguyen-lieu');
  await page.getByRole('heading',{name:'Lịch sử nhập nguyên liệu',exact:true}).waitFor();
  await page.getByRole('cell').filter({hasText:fixture.receiptNumber}).waitFor();
  await page.screenshot({path:path.join(out,'ui_W7_receipts.png'),fullPage:true});
  await page.getByRole('button',{name:'Chi tiết lần nhập',exact:true}).first().click();
  await page.getByRole('heading',{name:'Chi tiết lần nhập · '+fixture.receiptNumber,exact:true}).waitFor();
  await page.getByText(/MO_PHONG B2PN/).waitFor();
  await page.screenshot({path:path.join(out,'ui_W7_receipt_detail.png'),fullPage:true});
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.goto('http://localhost:5173/#/ton-kho');
  for(const [material,quantity] of Object.entries(fixture.closing)){
   const row=page.getByRole('row').filter({has:page.getByText(new RegExp('^'+material+' ·'))});
   const label=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:2}).format(Number(quantity))+' kg';
   await row.getByText(label,{exact:true}).first().waitFor();
  }
  await page.screenshot({path:path.join(out,'ui_W7_inventory.png'),fullPage:true});
  await page.getByRole('button',{name:'Phiếu xuất lịch sử',exact:true}).click();
  await page.getByText('5099 phiếu xuất lịch sử',{exact:true}).waitFor();
  await page.getByLabel('Tìm phiếu xuất lịch sử').fill('MP50000000002');
  await page.getByRole('heading',{name:'SIMSX000002 · MP50000000002',exact:true}).waitFor();
  await page.getByRole('cell',{name:'0,88 kg',exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_W7_preserved_issue.png'),fullPage:true});
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.goto('http://localhost:5173/#/hieu-suat');
  await page.getByRole('heading',{name:'Hiệu suất nhà cung cấp',exact:true}).waitFor();
  for(const [supplier,score] of Object.entries(fixture.scores)){
   const row=page.getByRole('row').filter({has:page.getByRole('cell',{name:supplier,exact:true})});
   const label=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:2}).format(Number(score));
   await row.getByRole('cell',{name:label,exact:true}).waitFor();
  }
  await page.screenshot({path:path.join(out,'ui_W7_supplier_scores.png'),fullPage:true});
  if(writes.length||errors.length||responses.some(r=>r.status>=400))throw Error(JSON.stringify({writes,errors,bad:responses.filter(r=>r.status>=400)}));
  const report={passed:true,database:'milano_coffee',simulation:true,real_http:true,writes,page_errors:errors,responses};
  fs.writeFileSync(path.join(out,'browser_result.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:true,responses:responses.length,writes:0}));
 }catch(e){await page.screenshot({path:path.join(out,'ui_W7_failure.png'),fullPage:true});throw e;
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
'''
try:
 orders=get('/api/don-mua-nguyen-lieu');assert len(orders)==306
 assert sum((Decimal(str(r['tong_tien'])) for r in orders),Decimal(0))==Decimal('3292625000')
 old_order_ids={r['ma_don_mua'] for r in source['don_mua_nguyen_lieu']}
 assert not old_order_ids.intersection(r['ma_don_mua'] for r in orders)
 receipts=get('/api/giao-nguyen-lieu/lich-su');assert len(receipts)==306 and sum(len(r['chi_tiet']) for r in receipts)==417
 assert all('MO_PHONG B2PN' in r['ghi_chu'] for r in receipts)
 assert min(Decimal(str(l['so_luong_nhap_kho'])) for r in receipts for l in r['chi_tiet'])==Decimal(2)
 order=get('/api/don-mua-nguyen-lieu/'+orders[0]['ma_don_mua']);assert order['ma_tham_chieu'].startswith('B2PO')
 receipt=get('/api/giao-nguyen-lieu/lich-su/phieu/'+receipts[0]['ma_phieu_nhan']);assert receipt['chi_tiet']
 stocks=get('/api/ton-kho-nguyen-lieu?latest_only=true');assert len(stocks)==6
 assert {r['ma_nguyen_lieu']:Decimal(r['ton_kho_thuc_te']) for r in stocks}=={m:Decimal(q) for m,q in expected_closing.items()}
 performance=get('/api/dashboard/hieu-suat-nha-cung-cap')
 expected_scores={r['supplier']:r['score'] for r in expected['kpis'] if r['score'] is not None}
 assert {r['ma_ncc']:Decimal(str(r['diem_ncc'])) for r in performance if r['diem_ncc'] is not None}=={n:Decimal(q) for n,q in expected_scores.items()}
 purchases=get('/api/dashboard/don-mua-nguyen-lieu')
 assert purchases['tong_so_don_mua']==306 and Decimal(str(purchases['tong_gia_tri_mua']))==Decimal('3292625000')
 assert len(get('/api/ton-kho-nguyen-lieu/san-xuat/ke-hoach'))==6
 for forecast,preview in expected['forecast_demand_previews'].items():
  current=get('/api/nhu-cau-nguyen-lieu/'+forecast)
  assert current['ma_lich_su_du_bao']==forecast
  assert {r['ma_nguyen_lieu']:Decimal(str(r['ton_kho_kha_dung'])) for r in current['chi_tiet']}=={r['ma_nguyen_lieu']:Decimal(r['ton_kho_kha_dung']) for r in preview['chi_tiet']}
 (out/'http_responses.json').write_text(json.dumps({'passed':True,'responses':responses},ensure_ascii=False),encoding='utf-8')
 fixture={'orderCode':orders[0]['ma_don_mua'],'receiptNumber':receipts[0]['ma_phieu_nhap'],'closing':expected_closing,'scores':expected_scores}
 env.update(MILANO_LIVE_TEST_TOKEN=token,W7_OUTPUT=str(out),W7_FIXTURE=json.dumps(fixture))
 ui=subprocess.run([executable('node'),'-e',browser],cwd=ROOT.parent/'frontend',env=env,capture_output=True,text=True,encoding='utf-8',timeout=240)
 (out/'browser_run.log').write_text(ui.stdout+ui.stderr,encoding='utf-8');assert ui.returncode==0,'Browser test failed; inspect browser_run.log'
 print(json.dumps({'http_passed':True,'browser_passed':True,'old_small_orders_replaced':True,'database':'milano_coffee'}))
finally:
 env.pop('MILANO_LIVE_TEST_TOKEN',None)
 after=psql(env,fp);(out/'after_http.jsonl').write_text(after,encoding='utf-8')
 (out/'http_unchanged.json').write_text(json.dumps({'all_40_tables_unchanged':before==after}),encoding='utf-8')
 assert before==after,'Project changed during read-only UI verification'
