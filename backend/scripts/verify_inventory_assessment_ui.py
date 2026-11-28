"""Read-only browser check; blocks all API mutations and keeps token in memory."""
import json
import os
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable, config, psql

ROOT=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve()
assert out.is_dir() and out.is_relative_to(ROOT/'backend/reports')
code='''
from sqlalchemy import select,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.core.security import create_access_token
from src.models.user_model import User
from src.services.phan_quyen_service import PhanQuyenService
with Session(engine) as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 for user in db.scalars(select(User).where(User.trang_thai=='HOAT_DONG').order_by(User.ma_nguoi_dung)):
  rights={(p.chuc_nang,p.thao_tac) for p in PhanQuyenService().get_my_permissions(db=db,current_user=user).chi_tiet}
  if all((name,'XEM') in rights for name in ['ton_kho_nguyen_lieu','don_mua_nguyen_lieu','du_lieu_ban_hang']):
   print(create_access_token(user.ma_nguoi_dung,user.vai_tro)); break
 else: raise RuntimeError('No authorized read-only verification account')
'''
env,_=config();env['THESIS_DOCKER']='1'
counts=(ROOT/'database/maintenance/01_counts.sql').read_text(encoding='utf-8')
before=psql(env,counts)
token_result=subprocess.run([executable('docker'),'exec','-i','-w','/app','milano_backend','python','-c',code],capture_output=True,text=True,encoding='utf-8',timeout=60)
if token_result.returncode: raise RuntimeError('Cannot obtain authorized verification session; credentials suppressed')
env['MILANO_LIVE_TEST_TOKEN']=token_result.stdout.strip()
env['INVENTORY_ASSESSMENT_OUTPUT']=str(out)
browser=r'''
const {chromium}=require('@playwright/test');
const fs=require('fs');const path=require('path');
(async()=>{
 const out=process.env.INVENTORY_ASSESSMENT_OUTPUT;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const writes=[];const checks=[];const responses=[];
 page.on('response',r=>{if(new URL(r.url()).pathname.startsWith('/api/'))responses.push({path:new URL(r.url()).pathname,status:r.status()});});
 await page.addInitScript(token=>sessionStorage.setItem('access_token',token),process.env.MILANO_LIVE_TEST_TOKEN);
 await page.route('**/api/**',route=>{
   if(!['GET','HEAD','OPTIONS'].includes(route.request().method())){
    writes.push(route.request().method()+' '+new URL(route.request().url()).pathname);return route.abort();
   }return route.continue();
 });
 try{
 for(const [route,api,title,file] of [
   ['/lich-su-nhap-nguyen-lieu','/api/giao-nguyen-lieu/lich-su','Lịch sử nhập nguyên liệu','ui_receipt_history.png'],
   ['/ton-kho','/api/ton-kho-nguyen-lieu','Tồn kho nguyên liệu','ui_inventory.png']]){
   const pending=page.waitForResponse(r=>new URL(r.url()).pathname===api,{timeout:30000}).then(r=>({response:r}),e=>({error:e.message}));
   await page.goto('http://localhost:5173/#'+route);
   const result=await pending;
   if(result.error){await page.screenshot({path:path.join(out,'ui_diagnostic.png'),fullPage:true});
      fs.writeFileSync(path.join(out,'ui_diagnostic.json'),JSON.stringify({route,responses,text:(await page.locator('body').innerText()).slice(0,2200)},null,2));
      throw Error('No expected API response; inspect ui_diagnostic.json');}
   const response=result.response;if(!response.ok())throw Error('API failure: '+api+' '+response.status());
   const data=await response.json();if(!Array.isArray(data)||data.length!==0)throw Error('Expected empty live warehouse');
   await page.getByRole('heading',{name:title,exact:true}).waitFor();
   await page.screenshot({path:path.join(out,file),fullPage:true});
   checks.push({route,api,status:response.status(),rows:data.length,screenshot:file});
 }
 if(writes.length)throw Error('Unexpected API mutation attempted');
 fs.writeFileSync(path.join(out,'ui_verification.json'),JSON.stringify({passed:true,checks,blocked_writes:writes},null,2));
 console.log(JSON.stringify({passed:true,checks,blocked_writes:writes}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
'''
try:
    result=subprocess.run([executable('node'),'-e',browser],cwd=ROOT/'frontend',env=env,capture_output=True,text=True,encoding='utf-8',timeout=120)
    (out/'ui_run.log').write_text(result.stdout+result.stderr,encoding='utf-8')
finally:
    env.pop('MILANO_LIVE_TEST_TOKEN',None)
    after=psql(env,counts)
    (out/'ui_database_unchanged.json').write_text(json.dumps({'counts_and_master_fingerprints_unchanged':before==after}),encoding='utf-8')
    assert before==after
if result.returncode: raise RuntimeError('Browser verification failed; see ui_run.log')
print(result.stdout)
