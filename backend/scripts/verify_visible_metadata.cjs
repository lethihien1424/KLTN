/* Browser + real test API, no mocked responses. */
const { chromium, expect: baseExpect } = require('../../frontend/node_modules/@playwright/test');
const expect = baseExpect.configure({ timeout: 20000 });
const ExcelJS = require('../../frontend/node_modules/exceljs');
const { spawn } = require('node:child_process');
const fs = require('node:fs'); const path = require('node:path'); const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const out = process.env.MILANO_FLOW_OUTPUT, token = process.env.MILANO_FLOW_TOKEN, apiOrigin = process.env.MILANO_FLOW_API;
assert(out && token && /^http:\/\/127\.0\.0\.1:\d+$/.test(apiOrigin), 'Use disposable runner');
const api = apiOrigin + '/api', origin = 'http://127.0.0.1:5176';
const marker = /\bMO_PHONG\b|\bPURCHASE_BATCH_V\d+\b|\bSHA256\s*[=:]|\bTHESIS_SIM_/i;
const result = { passed:false, mockedResponses:0, pages:[], exports:[], javascriptErrors:[] };
const log = fs.openSync(path.join(out, 'vite.log'), 'a');
const vite = spawn(process.execPath, [path.join(root,'frontend/node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port','5176','--strictPort'], {
  cwd:path.join(root,'frontend'), env:{...process.env,VITE_API_URL:apiOrigin}, windowsHide:true, stdio:['ignore',log,log],
});
let browser, page;
async function main() {
  let ready = false;
  for(let i=0;i<100;i++) {
    if(vite.exitCode !== null) throw new Error('Frontend stopped');
    try { if((await fetch(origin)).ok) {ready=true;break;} } catch {}
    await new Promise(resolve=>setTimeout(resolve,300));
  }
  assert(ready);
  browser = await chromium.launch({channel:process.platform==='win32'?'msedge':undefined,headless:true});
  const context = await browser.newContext({viewport:{width:1600,height:1100}});
  await context.route('**/api/**', route=>route.request().url().startsWith(api+'/') ? route.continue() : route.abort());
  await context.addInitScript(value=>sessionStorage.setItem('access_token',value),token);
  page = await context.newPage(); page.on('pageerror',error=>result.javascriptErrors.push(error.message));
  async function read(endpoint) {
    const response = await fetch(api+endpoint,{headers:{Authorization:'Bearer '+token}});
    assert.equal(response.status,200,endpoint+': '+await response.clone().text()); return response.json();
  }
  async function check(name) {
    await page.waitForLoadState('networkidle');
    const body = await page.locator('body').innerText(); assert(!marker.test(body),name+': technical text visible');
    result.pages.push({name,passed:true}); await page.screenshot({path:path.join(out,name+'.png'),fullPage:true});
  }
  const orders = await read('/don-mua-nguyen-lieu');
  const simulated = orders.filter(order=>order.du_lieu_mo_phong);
  assert.equal(simulated.length,2);
  const details = await Promise.all(simulated.map(order=>read('/don-mua-nguyen-lieu/'+order.ma_don_mua)));
  const only = details.find(order=>order.ma_tham_chieu==='B2PO_ONLY');
  const mixed = details.find(order=>order.ma_tham_chieu==='B2PO_MIXED'); assert(only && mixed);
  assert.equal(only.ghi_chu,null); assert.equal(mixed.ghi_chu,'Giao kho số 2, giữ nguyên PN0123');
  await page.goto(origin+'/#/don-mua');
  await expect(page.getByText('Dữ liệu mô phỏng',{exact:true}).first()).toBeVisible(); await check('01-order-list');
  await page.goto(origin+'/#/don-mua/'+only.ma_don_mua);
  await expect(page.locator('.pm-info > div').filter({has:page.getByText('Ghi chú',{exact:true})}).locator('dd')).toHaveText('—');
  await expect(page.getByText('B2PO_ONLY',{exact:true})).toBeVisible(); await check('02-order-metadata-only');
  await page.goto(origin+'/#/don-mua/'+mixed.ma_don_mua);
  await expect(page.getByText('Giao kho số 2, giữ nguyên PN0123',{exact:true})).toBeVisible(); await check('03-order-business-note');
  await page.getByRole('tab',{name:'Lịch sử nhận hàng',exact:true}).click();
  await expect(page.getByText('Giao đủ một kg',{exact:true})).toBeVisible(); await check('04-order-receipt-history');
  await page.goto(origin+'/#/lich-su-nhap-nguyen-lieu');
  const receipts = await read('/giao-nguyen-lieu/lich-su?ma_don_mua='+mixed.ma_don_mua);
  assert.equal(receipts.length,1); const receipt = receipts[0];
  const receiptCell = page.getByRole('cell',{name:new RegExp('^'+receipt.ma_phieu_nhap+'\\b')});
  await expect(receiptCell).toBeVisible();
  const receiptRow = page.getByRole('row').filter({has:receiptCell});
  await receiptRow.getByRole('button',{name:'Chi tiết lần nhập',exact:true}).click();
  await expect(page.getByRole('dialog')).toContainText('Giao đủ một kg');
  await expect(page.getByRole('dialog')).toContainText('B2PN_META'); await check('05-receipt-popup');
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.goto(origin+'/#/ton-kho');
  const stockRow = page.getByRole('row').filter({has:page.getByRole('cell',{name:/Nguyên liệu cần mua/})});
  await stockRow.getByRole('button',{name:'Chi tiết tồn kho',exact:true}).click();
  await page.getByRole('tab',{name:'Lịch sử nhập–xuất',exact:true}).click();
  await expect(page.getByRole('dialog')).toContainText('Dữ liệu mô phỏng'); await check('06-stock-history-popup');
  await page.getByRole('button',{name:'Đóng',exact:true}).click();
  await page.goto(origin+'/#/de-xuat');
  await expect(page.getByRole('heading',{name:/Đề xuất/}).first()).toBeVisible(); await check('07-proposal-list');
  const proposals = await read('/de-xuat-nhap-hang');
  if(proposals.length) { await page.goto(origin+'/#/de-xuat/'+proposals[0].ma_de_xuat); await expect(page.getByText('Ghi chú:',{exact:false}).first()).toBeVisible(); await check('08-proposal-detail'); }
  await page.goto(origin+'/#/dashboard-mua-hang');
  await expect(page.getByRole('heading').first()).toBeVisible(); await check('09-dashboard');
  await page.goto(origin+'/#/cau-hinh/nhat-ky');
  await expect(page.getByRole('heading').first()).toBeVisible(); await check('10-audit-history');
  for(const [name,endpoint] of [['orders','/don-mua-nguyen-lieu/excel/export'],['receipts','/giao-nguyen-lieu/lich-su/excel/export'],['stock','/ton-kho-nguyen-lieu/excel/export']]) {
    const response = await fetch(api+endpoint,{headers:{Authorization:'Bearer '+token}}); assert.equal(response.status,200);
    const bytes = Buffer.from(await response.arrayBuffer()); fs.writeFileSync(path.join(out,name+'.xlsx'),bytes);
    const book = new ExcelJS.Workbook(); await book.xlsx.load(bytes); let cells=0;
    book.eachSheet(sheet=>sheet.eachRow(row=>row.eachCell(cell=>{cells++;assert(!marker.test(String(cell.text)),name+': '+cell.address);}))); result.exports.push({name,cells,passed:true});
  }
  assert.equal(result.javascriptErrors.length,0); result.passed=true;
}
main().catch(async error=>{result.error=error.stack||String(error);process.exitCode=1;if(page&&!page.isClosed())await page.screenshot({path:path.join(out,'failure.png'),fullPage:true}).catch(()=>{});})
.finally(async()=>{if(browser)await browser.close();vite.kill();fs.closeSync(log);fs.writeFileSync(path.join(out,'browser-result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({passed:result.passed,pages:result.pages.length,exports:result.exports.length,error:result.error,output:out}));});
