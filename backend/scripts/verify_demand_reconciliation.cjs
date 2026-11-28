/* Real HTTP/API/PostgreSQL only. Requests to non-test API hosts are blocked. */
const { chromium, expect: baseExpect } = require('../../frontend/node_modules/@playwright/test');
const expect = baseExpect.configure({ timeout: 20000 });
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const root = path.resolve(__dirname, '../..');
const out = process.env.MILANO_FLOW_OUTPUT;
const token = process.env.MILANO_FLOW_TOKEN;
const apiOrigin = process.env.MILANO_FLOW_API;
assert(out && token && /^http:\/\/127\.0\.0\.1:\d+$/.test(apiOrigin), 'Use isolated runner');
const api = apiOrigin + '/api';
const origin = 'http://127.0.0.1:5176';
const result = { passed: false, mockedResponses: 0, checkpoints: [], javascriptErrors: [], blockedApiRequests: [] };
const log = fs.openSync(path.join(out, 'vite.log'), 'a');
const vite = spawn(process.execPath, [path.join(root, 'frontend/node_modules/vite/bin/vite.js'), '--host', '127.0.0.1', '--port', '5176', '--strictPort'], {
  cwd: path.join(root, 'frontend'), env: { ...process.env, VITE_API_URL: apiOrigin }, windowsHide: true, stdio: ['ignore', log, log],
});
let browser, page;
async function main() {
  let ready = false;
  for (let i = 0; i < 100; i++) {
    if (vite.exitCode !== null) throw new Error('Test frontend stopped');
    try { if ((await fetch(origin)).ok) { ready = true; break; } } catch {}
    await new Promise(resolve => setTimeout(resolve, 300));
  }
  assert(ready, 'Test frontend ready');
  browser = await chromium.launch({ channel: process.platform === 'win32' ? 'msedge' : undefined, headless: true });
  const context = await browser.newContext({ viewport: { width: 1600, height: 1100 } });
  await context.route('**/api/**', route => {
    if (route.request().url().startsWith(api + '/')) return route.continue();
    result.blockedApiRequests.push(route.request().url()); return route.abort();
  });
  await context.addInitScript(value => sessionStorage.setItem('access_token', value), token);
  page = await context.newPage();
  page.on('pageerror', error => result.javascriptErrors.push(error.message));
  async function request(method, endpoint, body, status = 200) {
    const response = await page.evaluate(async ({ api, method, endpoint, body }) => {
      const response = await fetch(api + endpoint, { method, headers: { Authorization: 'Bearer ' + sessionStorage.getItem('access_token'), 'Content-Type': 'application/json' }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
      return { status: response.status, body: await response.json() };
    }, { api, method, endpoint, body });
    assert.equal(response.status, status, JSON.stringify({ endpoint, response })); return response.body;
  }
  const read = endpoint => request('GET', endpoint);
  const row = name => page.getByRole('row').filter({ has: page.getByRole('button', { name: `Chi tiết mua ${name}`, exact: true }) });
  async function showDemand() {
    await page.goto(origin + '/#/nhu-cau?forecast=DB_BROWSER');
    await expect(row('Đủ kho chưa giữ')).toBeVisible();
  }
  const data = async () => (await read('/nhu-cau-nguyen-lieu/DB_BROWSER')).chi_tiet;
  await showDemand();
  const headers = (await page.getByRole('columnheader').allTextContents()).map(text => text.trim());
  assert.deepEqual(headers, ['Chọn', 'Nguyên liệu', 'Còn cần cấp cho sản xuất (kg)', 'Có thể sử dụng (kg)', 'Cần mua thêm (kg)', 'Trạng thái mua', 'Nhà cung cấp']);
  await expect(page.getByRole('combobox', { name: 'Trạng thái mua', exact: true })).toHaveValue('ALL');
  for (const [name, state] of [['Đủ kho chưa giữ', 'Đã đáp ứng'], ['Nguyên liệu đã nhận', 'Đã đáp ứng'], ['Nguyên liệu đối soát làm tròn', 'Đã đáp ứng'], ['Nguyên liệu cần mua', 'Cần mua thêm'], ['Đề xuất đang xử lý', 'Đang xử lý mua'], ['Nguyên liệu chờ nhận', 'Chờ nhận hàng']]) {
    await expect(row(name).getByRole('cell').nth(5)).toHaveText(state);
    for (const index of [2, 3, 4]) assert.match((await row(name).getByRole('cell').nth(index).innerText()).trim(), /^[\d.,]+$/);
  }
  await expect(page.getByLabel('Chọn Đủ kho chưa giữ', { exact: true })).toBeDisabled();
  await expect(page.getByLabel('Chọn Nguyên liệu đã nhận', { exact: true })).toBeDisabled();
  assert.equal(await row('Nguyên liệu cần mua').getByRole('button').count(), 1, 'Only expand button in main row');
  result.checkpoints.push({ stage: 'initial-six-materials-four-states', rows: await data() });
  await page.screenshot({ path: path.join(out, '01-demand-table.png'), fullPage: true });
  for (const [code, label] of [['DA_DAP_UNG', 'Đã đáp ứng'], ['CAN_MUA_THEM', 'Cần mua thêm'], ['DANG_XU_LY_MUA', 'Đang xử lý mua'], ['CHO_NHAN_HANG', 'Chờ nhận hàng']]) {
    await page.getByRole('combobox', { name: 'Trạng thái mua', exact: true }).selectOption(code);
    const states = await page.locator('.demand-state').allTextContents();
    assert(states.length > 0 && states.every(state => state === label));
  }
  await page.getByRole('combobox', { name: 'Trạng thái mua', exact: true }).selectOption('ALL');
  await page.getByLabel('Chọn tất cả dòng đủ điều kiện', { exact: true }).check();
  await expect(page.getByLabel('Chọn Nguyên liệu cần mua', { exact: true })).toBeChecked();
  await page.getByLabel('Lần dự báo', { exact: true }).selectOption('DB_SECOND');
  await expect(page.getByLabel('Chọn Nguyên liệu cần mua', { exact: true })).not.toBeChecked();
  await expect(page.getByRole('status').filter({ hasText: 'Đã chọn 0 nguyên liệu' })).toBeVisible();
  await page.getByLabel('Lần dự báo', { exact: true }).selectOption('DB_BROWSER');
  await expect(row('Nguyên liệu đã nhận')).toBeVisible();
  result.checkpoints.push({ stage: 'filters-and-forecast-switch', passed: true });

  await page.getByRole('button', { name: 'Chi tiết mua Nguyên liệu đã nhận', exact: true }).click();
  const receivedDetail = page.getByRole('region', { name: 'Chi tiết mua Nguyên liệu đã nhận', exact: true });
  await expect(receivedDetail).toContainText('Đã mua và nhận đủ theo chứng từ liên kết');
  await expect(receivedDetail.getByText('Chưa có NCC phù hợp', { exact: true })).toHaveCount(0);
  await expect(receivedDetail.getByRole('button', { name: /Xác nhận cung ứng/ })).toHaveCount(0);
  const receiptButtons = receivedDetail.getByRole('button', { name: /^PN[0-9]+$/ });
  await expect(receiptButtons).toHaveCount(2);
  await page.screenshot({ path: path.join(out, '02-receipts-progress.png'), fullPage: true });
  await receiptButtons.first().click();
  await expect(page.getByText('Chi tiết lần nhập', { exact: false }).first()).toBeVisible();
  await page.screenshot({ path: path.join(out, '03-receipt-detail.png'), fullPage: true });
  await page.getByRole('button', { name: 'Đóng', exact: true }).click();

  await page.getByRole('button', { name: 'Lập kế hoạch sản xuất từ dự báo', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Nguyên liệu cho sản xuất', exact: true })).toBeVisible();
  await expect(page.getByRole('row').filter({ hasText: 'Sản phẩm E' })).toContainText('Kho đủ · Chưa giữ');
  await expect(page.getByRole('row').filter({ hasText: 'Sản phẩm B' })).toContainText('Thiếu thực tế: Nguyên liệu cần mua 80 kg');
  await page.screenshot({ path: path.join(out, '04-production-stock-vs-hold.png'), fullPage: true });
  await page.getByRole('button', { name: 'Đóng', exact: true }).click();
  const plans = await read('/ton-kho-nguyen-lieu/san-xuat/ke-hoach');
  const plan = plans.find(plan => plan.ma_lich_su_du_bao === 'DB_BROWSER' && plan.ten_san_pham === 'Sản phẩm E');
  await request('POST', `/ton-kho-nguyen-lieu/san-xuat/${plan.ma_ke_hoach}/giu`);
  const issue = { request_id: randomUUID(), chi_tiet: [{ ma_nguyen_lieu: 'M_E', so_luong: '40' }] };
  await request('POST', `/ton-kho-nguyen-lieu/san-xuat/${plan.ma_ke_hoach}/xuat`, issue);
  await request('POST', `/ton-kho-nguyen-lieu/san-xuat/${plan.ma_ke_hoach}/xuat`, issue);
  let material = (await data()).find(row => row.ma_nguyen_lieu === 'M_E');
  assert.equal(material.trang_thai_mua_hang, 'DA_DAP_UNG');
  assert.equal(Number(material.so_luong_da_xuat_san_xuat_kg), 40);
  await request('POST', `/ton-kho-nguyen-lieu/san-xuat/${plan.ma_ke_hoach}/huy`);
  material = (await data()).find(row => row.ma_nguyen_lieu === 'M_E');
  assert.equal(material.trang_thai_mua_hang, 'DA_DAP_UNG');
  result.checkpoints.push({ stage: 'hold-issue-idempotency-cancel', row: material });

  await showDemand();
  await page.getByRole('button', { name: 'Chi tiết mua Nguyên liệu cần mua', exact: true }).click();
  await page.getByRole('button', { name: 'Chia cho nhiều NCC', exact: true }).click();
  const allocation = page.getByRole('region', { name: 'Phân bổ NCC cho Nguyên liệu cần mua', exact: true });
  await allocation.getByLabel('Số lượng phân bổ 1 cho Nguyên liệu cần mua', { exact: true }).fill('30');
  await allocation.getByRole('button', { name: '+ Thêm NCC', exact: true }).click();
  await allocation.getByLabel('NCC phân bổ 2 cho Nguyên liệu cần mua', { exact: true }).selectOption('SUP2');
  await allocation.getByLabel('Số lượng phân bổ 2 cho Nguyên liệu cần mua', { exact: true }).fill('50');
  await page.getByLabel('Chọn Nguyên liệu cần mua', { exact: true }).check();
  await page.getByRole('button', { name: 'Lập đề xuất nhập hàng', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('NCC kiểm thử 1');
  await expect(dialog).toContainText('NCC kiểm thử 2');
  const created = page.waitForResponse(response => response.url() === api + '/de-xuat-nhap-hang' && response.request().method() === 'POST');
  await dialog.getByRole('button', { name: 'Xác nhận lập đề xuất', exact: true }).click();
  const createResponse = await created;
  assert.equal(createResponse.status(), 201, await createResponse.text());
  const proposal = await createResponse.json();
  assert.equal(proposal.chi_tiet.length, 2);
  assert.equal((await data()).find(row => row.ma_nguyen_lieu === 'M_B').trang_thai_mua_hang, 'DANG_XU_LY_MUA');
  await request('PATCH', `/de-xuat-nhap-hang/${proposal.ma_de_xuat}/duyet`);
  const generated = await request('POST', `/de-xuat-nhap-hang/${proposal.ma_de_xuat}/tao-don-mua`, { ngay_du_kien_giao: process.env.MILANO_FLOW_TODAY }, 201);
  assert.equal(generated.don_mua.length, 2);
  for (const order of generated.don_mua) await request('PATCH', `/don-mua-nguyen-lieu/${order.ma_don_mua}/duyet`);
  assert.equal((await data()).find(row => row.ma_nguyen_lieu === 'M_B').trang_thai_mua_hang, 'CHO_NHAN_HANG');
  for (const order of generated.don_mua) {
    const detail = await read(`/don-mua-nguyen-lieu/${order.ma_don_mua}`);
    const quantity = Number(detail.chi_tiet[0].so_luong_mua);
    for (const [amount, complete] of quantity === 30 ? [[10, false], [20, true]] : [[50, true]]) {
      const receipt = { ngay_giao_thuc_te: process.env.MILANO_FLOW_TODAY, request_id: randomUUID(), hoan_tat: complete,
        chi_tiet: [{ ma_chi_tiet_don_mua: detail.chi_tiet[0].ma_chi_tiet_don_mua, so_luong_thuc_nhan: String(amount) }] };
      await request('PATCH', `/don-mua-nguyen-lieu/${order.ma_don_mua}/nhan-hang`, receipt);
      await request('PATCH', `/don-mua-nguyen-lieu/${order.ma_don_mua}/nhan-hang`, receipt);
    }
  }
  await showDemand();
  await expect(row('Nguyên liệu cần mua').getByRole('cell').nth(5)).toHaveText('Đã đáp ứng');
  await expect(row('Nguyên liệu cần mua').getByRole('cell').nth(6)).toHaveText('2 NCC');
  await expect(page.getByLabel('Chọn Nguyên liệu cần mua', { exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Chi tiết mua Nguyên liệu cần mua', exact: true }).click();
  await page.screenshot({ path: path.join(out, '05-multi-supplier-received.png'), fullPage: true });
  result.checkpoints.push({ stage: 'two-suppliers-three-receipts-no-duplicate', row: (await data()).find(row => row.ma_nguyen_lieu === 'M_B') });
  await request('POST', '/de-xuat-nhap-hang', { ma_lich_su_du_bao: 'DB_BROWSER', chi_tiet: [{ ma_nguyen_lieu: 'M_B', ma_ncc: 'SUP1', so_luong_de_xuat_kg: '0.01' }] }, 409);
  assert.equal(result.javascriptErrors.length, 0);
  assert.equal(result.blockedApiRequests.length, 0);
  result.passed = true;
}
main().catch(async error => {
  result.error = error.stack || String(error);
  if (page && !page.isClosed()) await page.screenshot({ path: path.join(out, 'failure.png'), fullPage: true }).catch(() => {});
  process.exitCode = 1;
}).finally(async () => {
  if (browser) await browser.close();
  vite.kill(); fs.closeSync(log);
  fs.writeFileSync(path.join(out, 'browser-result.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ passed: result.passed, checkpoints: result.checkpoints.length, error: result.error, output: out }));
});
