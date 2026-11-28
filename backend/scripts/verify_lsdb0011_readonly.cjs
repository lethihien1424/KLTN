/* Inspect the running frontend/API. Only GET and the verified read-only preview
 * are permitted; credentials stay in this process and are never reported. */
const { chromium, expect } = require('../../frontend/node_modules/@playwright/test');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const out = path.resolve(__dirname, '../../reports/lsdb0011-followup');
const tokenCode = `from sqlalchemy import text
from src.core.database import engine
from src.core.security import create_access_token
with engine.connect() as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 user=db.execute(text("SELECT ma_nguoi_dung,vai_tro FROM users WHERE lower(ma_nguoi_dung)='admin' AND trang_thai='HOAT_DONG'")).one()
 print(create_access_token(user.ma_nguoi_dung,user.vai_tro))`;
const token = execFileSync('C:/Program Files/Docker/Docker/resources/bin/docker.exe',
  ['exec', 'milano_backend', 'python', '-c', tokenCode], { encoding: 'utf8', windowsHide: true }).trim();
const report = { passed: false, readOnly: true, requests: [], blocked: [], javascriptErrors: [], checkpoints: [] };
let browser;
async function run() {
  browser = await chromium.launch({ channel: 'msedge', headless: true });
  const context = await browser.newContext({ viewport: { width: 1600, height: 1100 } });
  await context.addInitScript(value => sessionStorage.setItem('access_token', value), token);
  await context.route('**/api/**', route => {
    const request = route.request(), url = new URL(request.url());
    const safePreview = request.method() === 'POST' && url.pathname === '/api/de-xuat-nhap-hang/xem-truoc';
    if (['localhost', '127.0.0.1'].includes(url.hostname) && url.port === '8000' && (request.method() === 'GET' || safePreview)) {
      report.requests.push({ method: request.method(), path: url.pathname });
      return route.continue();
    }
    report.blocked.push({ method: request.method(), path: url.pathname });
    return route.abort();
  });
  const page = await context.newPage();
  page.on('pageerror', e => report.javascriptErrors.push(e.message));
  const row = name => page.getByRole('row').filter({ has: page.getByRole('button', { name: `Chi tiết mua ${name}`, exact: true }) });
  const previewResponse = () => page.waitForResponse(r => r.url().endsWith('/api/de-xuat-nhap-hang/xem-truoc') && r.status() === 200);
  async function verify(label, response) {
    const payload = await response.json();
    assert.equal(payload.nhu_cau.ma_lich_su_du_bao, 'LSDB0011');
    for (const [name, code, processing] of [['Robusta', 'DX0009', 611.55], ['Excelsa', 'DX0010', 82.43], ['Arabica', 'DX0014', 4.81]]) {
      await expect(row(name).getByRole('cell').nth(5)).toHaveText('Đang xử lý mua');
      const line = payload.nhu_cau.chi_tiet.find(r => r.ten_nguyen_lieu === name);
      assert.equal(Number(line.so_luong_dang_xu_ly), processing);
      assert.equal(Number(line.so_luong_dang_ve), 0);
      assert.equal(Number(line.so_luong_can_mua_kg), 0);
      assert(line.chung_tu_mua_hang.some(doc => doc.ma_chung_tu === code && Number(doc.dang_xu_ly_kg) === processing));
      for (const doc of line.chung_tu_mua_hang) {
        if (doc.loai === 'DON_MUA') {
          assert.equal(Number(doc.dang_xu_ly_kg), 0);
          assert.equal(Number(doc.cho_nhan_kg), 0);
          assert.equal(Number(doc.so_luong_dat_kg), Number(doc.so_luong_nhan_kg));
        }
        if (doc.loai === 'DE_XUAT' && doc.da_chuyen_don) assert.equal(Number(doc.dang_xu_ly_kg), 0);
      }
    }
    report.checkpoints.push(label);
    report.latestPreview = payload.nhu_cau;
  }
  let response = previewResponse();
  await page.goto('http://localhost:5173/#/nhu-cau?forecast=LSDB0011');
  await verify('initial-load', await response);
  await page.screenshot({ path: path.join(out, '01-demand-current.png'), fullPage: true });
  response = previewResponse();
  await page.getByRole('button', { name: 'Tính lại', exact: true }).click();
  await verify('calculate-again', await response);
  response = previewResponse();
  await page.reload();
  await verify('full-browser-reload', await response);
  response = previewResponse();
  await page.evaluate(() => window.dispatchEvent(new Event('focus')));
  await verify('focus-refetch', await response);
  for (const [name, proposal] of [['Robusta', 'DX0009'], ['Excelsa', 'DX0010'], ['Arabica', 'DX0014']]) {
    await page.getByRole('button', { name: `Chi tiết mua ${name}`, exact: true }).click();
    const detail = page.getByRole('region', { name: `Chi tiết mua ${name}`, exact: true });
    await expect(detail.getByRole('link', { name: proposal, exact: true })).toBeVisible();
    await expect(detail).toContainText('Đang xử lý');
    await detail.screenshot({ path: path.join(out, `detail-${proposal}.png`) });
  }
  await page.screenshot({ path: path.join(out, '02-proposals-and-receipts.png'), fullPage: true });
  const data = await page.evaluate(async () => {
    const response = await fetch('http://localhost:8000/api/don-mua-nguyen-lieu', {
      headers: { Authorization: 'Bearer ' + sessionStorage.getItem('access_token') },
    });
    return { status: response.status, rows: await response.json() };
  });
  assert.equal(data.status, 200);
  assert(data.rows.length > 0 && data.rows.every(r => r.trang_thai === 'DA_NHAN_HANG'));
  report.orderCounts = data.rows.reduce((counts, row) => ({ ...counts, [row.trang_thai]: (counts[row.trang_thai] || 0) + 1 }), {});
  await page.goto('http://localhost:5173/#/don-mua');
  await expect(page.getByRole('heading', { name: 'Đơn mua nguyên liệu', exact: true })).toBeVisible();
  await page.waitForLoadState('networkidle');
  await page.screenshot({ path: path.join(out, '03-order-list.png'), fullPage: true });
  assert.deepEqual(report.blocked, []);
  assert.deepEqual(report.javascriptErrors, []);
  report.passed = true;
}
run().catch(error => { report.error = error.message; process.exitCode = 1; }).finally(async () => {
  if (browser) await browser.close();
  fs.writeFileSync(path.join(out, 'browser-result.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ passed: report.passed, checkpoints: report.checkpoints, error: report.error }));
});
