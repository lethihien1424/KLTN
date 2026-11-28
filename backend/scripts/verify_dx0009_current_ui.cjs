const { chromium, expect } = require('../../frontend/node_modules/@playwright/test');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const out = path.resolve(__dirname, '../../reports/lsdb0011-followup');
const code = "from sqlalchemy import text; from src.core.database import engine; from src.core.security import create_access_token; c=engine.connect(); c.execute(text('SET TRANSACTION READ ONLY')); u=c.execute(text(\"SELECT ma_nguoi_dung,vai_tro FROM users WHERE lower(ma_nguoi_dung)='admin' AND trang_thai='HOAT_DONG' LIMIT 1\")).one(); print(create_access_token(u.ma_nguoi_dung,u.vai_tro)); c.rollback(); c.close()";
const token = execFileSync('docker.exe', ['exec','milano_backend','python','-c',code], {encoding:'utf8'}).trim();
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try {
    const context=await browser.newContext({viewport:{width:1600,height:1100}});
    await context.addInitScript(t=>sessionStorage.setItem('access_token',t),token);
    const page=await context.newPage();
    const errors=[]; page.on('pageerror',e=>errors.push(e.message));
    await page.goto('http://localhost:5173/#/de-xuat/DX0009');
    await expect(page.getByRole('heading',{name:'DX0009',exact:true})).toBeVisible({timeout:30000});
    await expect(page.getByRole('button',{name:'Điều chỉnh số lượng',exact:true})).toBeVisible();
    const result={detail:true,adjustButton:true};
    await page.getByRole('button',{name:'Điều chỉnh số lượng',exact:true}).click();
    const form=page.getByRole('region',{name:'Điều chỉnh số lượng'});
    await expect(form.getByText(/Đã duyệt:/)).toBeVisible();
    await expect(form.getByText(/Tối đa theo nhu cầu hiện tại/)).toBeVisible();
    result.form=true;
    result.text=await form.innerText();
    await page.screenshot({path:path.join(out,'dx0009-adjust-form.png'),fullPage:true});
    result.javascriptErrors=errors;
    if(errors.length) throw new Error(errors.join('; '));
    fs.writeFileSync(path.join(out,'dx0009-ui.json'),JSON.stringify(result,null,2));
    console.log(JSON.stringify({detail:result.detail,adjustButton:result.adjustButton,form:result.form}));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
