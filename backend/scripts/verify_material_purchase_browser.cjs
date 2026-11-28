/* Real HTTP only: routing only blocks API hosts outside the disposable backend.
 * No response replacement, route.fetch, route.fulfill, or API stubs.
 */
const { chromium, expect: baseExpect } = require('../../frontend/node_modules/@playwright/test');
const expect = baseExpect.configure({ timeout: 15000 });
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const ExcelJS = require('../../frontend/node_modules/exceljs');

const root = path.resolve(__dirname, '../..');
const out = process.env.MILANO_FLOW_OUTPUT;
const token = process.env.MILANO_FLOW_TOKEN;
assert(out && token, 'Use the isolated environment runner');
const apiOrigin = process.env.MILANO_FLOW_API;
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(apiOrigin), 'Expected isolated localhost API');
const api = apiOrigin + '/api';
const origin = 'http://127.0.0.1:5176';
const result = { passed: false, mockedResponses: 0, checkpoints: [], apiResponses: [], javascriptErrors: [], blockedApiRequests: [] };
const viteLog = fs.openSync(path.join(out, 'vite.log'), 'a');
const vite = spawn(process.execPath, [path.join(root, 'frontend/node_modules/vite/bin/vite.js'),
  '--host', '127.0.0.1', '--port', '5176', '--strictPort'], {
  cwd: path.join(root, 'frontend'), env: { ...process.env, VITE_API_URL: apiOrigin },
  windowsHide: true, stdio: ['ignore', viteLog, viteLog],
});
let browser;
let activePage;

async function main() {
  for (let i = 0; i < 100; i++) {
    if (vite.exitCode !== null) throw new Error('Isolated frontend stopped; inspect vite.log');
    try { if ((await fetch(origin)).ok) break; } catch {}
    await new Promise(resolve => setTimeout(resolve, 300));
  }
  browser = await chromium.launch({ channel: process.platform === 'win32' ? 'msedge' : undefined, headless: true });
  const context = await browser.newContext({ viewport: { width: 1600, height: 1100 } });
  await context.route('**/api/**', route => {
    if (route.request().url().startsWith(api + '/')) return route.continue();
    result.blockedApiRequests.push(route.request().url());
    return route.abort();
  });
  await context.addInitScript(value => sessionStorage.setItem('access_token', value), token);
  const page = await context.newPage();
  activePage = page;
  page.on('pageerror', error => result.javascriptErrors.push(error.message));
  page.on('response', response => {
    if (response.url().startsWith(api)) result.apiResponses.push({
      path: response.url().slice(api.length), method: response.request().method(), status: response.status(),
    });
  });
  async function request(method, endpoint, body) {
    return page.evaluate(async ({ api, method, endpoint, body }) => {
      const response = await fetch(api + endpoint, { method, headers: {
        Authorization: 'Bearer ' + sessionStorage.getItem('access_token'), 'Content-Type': 'application/json',
      }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
      return { status: response.status, body: await response.json() };
    }, { api, method, endpoint, body });
  }
  async function read(endpoint) {
    const response = await request('GET', endpoint);
    assert.equal(response.status, 200, JSON.stringify(response));
    return response.body;
  }
  const row = code => page.getByRole('row').filter({ has: page.getByText(new RegExp('^' + code + '(?: · [^ ]+)?$')) });
  async function demand(stage, available, incoming, processing, purchase, label) {
    await page.goto(origin + '/#/nhu-cau?forecast=DB_BROWSER');
    await expect(row('NL_BUY').getByText(label, { exact: true })).toBeVisible();
    await expect(page.getByText(/Chưa có ngày cần sản xuất để đối chiếu/)).toBeVisible();
    const data = await read('/nhu-cau-nguyen-lieu/DB_BROWSER');
    const material = data.chi_tiet.find(r => r.ma_nguyen_lieu === 'NL_BUY');
    assert(!('ton_kho_an_toan' in material) && !('ton_kho_toi_da' in material));
    assert.deepEqual((await page.getByRole('columnheader').allTextContents()).map(s => s.trim()),
      ['Nguyên liệu', 'Còn cần cho sản xuất', 'Có thể sử dụng', 'Cần mua thêm', 'Trạng thái', 'Thao tác']);
    assert.equal(data.da_doi_chieu_ngay_san_xuat, false);
    const remainingProduction = data.chi_tiet.reduce((sum, r) => sum + Number(r.nhu_cau_con_lai_kg), 0);
    await expect(page.locator('.pm-summary').filter({ hasText: 'Còn cần cho sản xuất (kg)' }).locator('strong')).toHaveText(String(remainingProduction));
    for (const [key, value] of Object.entries({ ton_kho_kha_dung: available, so_luong_dang_ve: incoming,
      so_luong_dang_xu_ly: processing, so_luong_can_mua_kg: purchase })) {
      assert.equal(Number(material[key]), value, `${stage}: ${key}`);
    }
    result.checkpoints.push({ stage, ...material, display: label });
    await page.screenshot({ path: path.join(out, stage + '.png'), fullPage: true });
    return data;
  }
  function responseFor(method, endpoint) {
    return page.waitForResponse(r => r.url() === api + endpoint && r.request().method() === method);
  }
  async function approve(label, endpoint) {
    await page.getByRole('button', { name: label, exact: true }).click();
    const pending = responseFor('PATCH', endpoint + '/duyet');
    await page.getByRole('button', { name: 'Xác nhận duyệt', exact: true }).click();
    const response = await pending;
    assert.equal(response.status(), 200, await response.text());
    return response.json();
  }

  const initial = await demand('01-initial', 20, 0, 0, 80, 'Cần mua');
  await expect(row('NL_ENOUGH').getByText('Đủ trong kho', { exact: true })).toBeVisible();
  await expect(row('NL_LATE').getByText('Chờ hàng', { exact: true })).toBeVisible();
  await expect(row('NL_FULL').getByText('Cần mua', { exact: true })).toBeVisible();
  await expect(page.getByText('Hết sức chứa', { exact: true })).toHaveCount(0);
  await page.getByLabel('Nhu cầu mua').selectOption('DU_KHO');
  await expect(row('NL_ENOUGH')).toBeVisible();
  await expect(row('NL_LATE')).toHaveCount(0);
  await page.getByLabel('Nhu cầu mua').selectOption('');
  // Check the real inventory UI, forms, details and downloaded spreadsheets.
  await page.goto(origin + '/#/ton-kho');
  await expect(row('NL_ZERO').getByText('Hết tồn', { exact: true })).toBeVisible();
  await expect(row('NL_BUY').getByText('Còn tồn', { exact: true })).toBeVisible();
  assert.deepEqual((await page.getByRole('columnheader').allTextContents()).map(s => s.trim()),
    ['Nguyên liệu', 'Tồn hiện tại', 'Có thể sử dụng', 'Tình trạng', 'Thao tác']);
  await row('NL_BUY').getByRole('button', { name: 'Chi tiết tồn kho', exact: true }).click();
  let dialog = page.getByRole('dialog');
  await expect(dialog.getByText('Hàng đang về', { exact: true })).toBeVisible();
  await expect(dialog.getByText(/Tồn an toàn|Tồn tối đa|Mức an toàn|Mức tối đa/i)).toHaveCount(0);
  await dialog.getByRole('button', { name: /Đóng/ }).click();
  await page.getByRole('button', { name: '+ Ghi nhận tồn kho', exact: true }).click();
  dialog = page.getByRole('dialog');
  await expect(dialog.locator('option[value="NL_NEW"]')).toHaveCount(1);
  await expect(dialog.getByText(/Tồn an toàn|Tồn tối đa/i)).toHaveCount(0);
  await dialog.getByLabel('Nguyên liệu', { exact: true }).selectOption('NL_NEW');
  await dialog.getByLabel('Tồn hiện tại', { exact: true }).fill('5');
  await dialog.getByLabel('Lý do *', { exact: true }).selectOption('FLOW_REASON');
  let savedResponse = responseFor('POST', '/ton-kho-nguyen-lieu');
  await dialog.getByRole('button', { name: 'Lưu tồn kho', exact: true }).click();
  let saved = await savedResponse;
  assert.equal(saved.status(), 201, await saved.text());
  const stockPayload = saved.request().postDataJSON();
  assert(!('ton_kho_an_toan' in stockPayload) && !('ton_kho_toi_da' in stockPayload));
  assert.equal((await request('POST', '/ton-kho-nguyen-lieu', stockPayload)).status, 409);
  await row('NL_NEW').getByRole('button', { name: 'Chỉnh sửa', exact: true }).click();
  dialog = page.getByRole('dialog');
  await expect(dialog.getByText(/Tồn an toàn|Tồn tối đa/i)).toHaveCount(0);
  await dialog.getByLabel('Tồn hiện tại', { exact: true }).fill('6');
  await dialog.getByLabel('Lý do *', { exact: true }).selectOption('FLOW_REASON');
  savedResponse = responseFor('PUT', '/ton-kho-nguyen-lieu/NL_NEW/' + process.env.MILANO_FLOW_TODAY);
  await dialog.getByRole('button', { name: 'Lưu tồn kho', exact: true }).click();
  saved = await savedResponse;
  assert.equal(saved.status(), 200, await saved.text());
  let downloadEvent = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải template', exact: true }).click();
  let download = await downloadEvent;
  await download.saveAs(path.join(out, 'inventory-template.xlsx'));
  const template = new ExcelJS.Workbook();
  await template.xlsx.readFile(await download.path());
  assert.deepEqual(template.getWorksheet('TonKho').getRow(1).values.slice(1),
    ['Mã nguyên liệu', 'Tồn hiện tại', 'Ngày kiểm kê', 'Lý do', 'Ghi chú']);
  template.getWorksheet('TonKho').addRow(['NL_NEW', 7, process.env.MILANO_FLOW_TODAY, 'FLOW_REASON', 'Kiểm thử Excel']);
  const importBuffer = Buffer.from(await template.xlsx.writeBuffer());
  await page.getByLabel('Chọn file Excel tồn kho', { exact: true }).setInputFiles({ name: 'inventory-test.xlsx',
    mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', buffer: importBuffer });
  dialog = page.getByRole('dialog', { name: 'Xem trước nhập tồn kho', exact: true });
  await expect(dialog.getByText('Dữ liệu hợp lệ, có thể xác nhận nhập.', { exact: true })).toBeVisible();
  savedResponse = responseFor('POST', '/ton-kho-nguyen-lieu/excel/import');
  await dialog.getByRole('button', { name: 'Xác nhận nhập', exact: true }).click();
  saved = await savedResponse;
  assert.equal(saved.status(), 200, await saved.text());
  assert.equal((await saved.json()).imported, 1);
  downloadEvent = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Xuất Excel', exact: true }).click();
  download = await downloadEvent;
  await download.saveAs(path.join(out, 'inventory-export.xlsx'));
  const exported = new ExcelJS.Workbook();
  await exported.xlsx.readFile(await download.path());
  const exportHeaders = exported.worksheets[0].getRow(1).values.slice(1);
  assert(!exportHeaders.some(s => /an toàn|tối đa/i.test(s)));
  result.inventory = { listColumns: 5, noThresholdFields: true, created: 5, edited: 6, imported: 7,
    templateHeaders: template.getWorksheet('TonKho').getRow(1).values.slice(1), exportHeaders };
  await page.screenshot({ path: path.join(out, '00-inventory.png'), fullPage: true });
  await page.goto(origin + '/#/nhu-cau?forecast=DB_BROWSER');
  await row('NL_BUY').getByRole('button', { name: 'Xem nhà cung cấp', exact: true }).click();
  await page.getByRole('button', { name: 'Chọn NCC', exact: true }).click();
  await page.getByRole('button', { name: /Tạo đề xuất nhập hàng/ }).click();
  const createdResponse = responseFor('POST', '/de-xuat-nhap-hang');
  await page.getByRole('button', { name: 'Gửi đề xuất chờ duyệt', exact: true }).click();
  const created = await createdResponse;
  assert.equal(created.status(), 201, await created.text());
  const proposalPayload = created.request().postDataJSON();
  const proposal = await created.json();
  const proposalEndpoint = '/de-xuat-nhap-hang/' + proposal.ma_de_xuat;
  result.proposal = proposal.ma_de_xuat;
  await expect(page.getByRole('heading', { name: proposal.ma_de_xuat, exact: true })).toBeVisible();
  assert.equal((await request('POST', '/de-xuat-nhap-hang', proposalPayload)).status, 409);
  await approve('Duyệt đề xuất', proposalEndpoint);
  await page.getByRole('button', { name: 'Tạo đơn mua', exact: true }).click();
  const generatedResponse = responseFor('POST', proposalEndpoint + '/tao-don-mua');
  await page.getByRole('dialog').getByRole('button', { name: 'Tạo đơn mua', exact: true }).click();
  const generated = await generatedResponse;
  assert.equal(generated.status(), 201, await generated.text());
  const order = (await generated.json()).don_mua[0];
  result.order = order.ma_don_mua;
  const orderEndpoint = '/don-mua-nguyen-lieu/' + order.ma_don_mua;
  await page.reload();
  await expect(page.getByRole('button', { name: 'Tạo đơn mua', exact: true })).toHaveCount(0);
  await page.getByRole('link', { name: new RegExp(order.ma_don_mua + ' ·') }).click();
  await approve('Duyệt đơn mua', orderEndpoint);
  await demand('02-approved-incoming', 20, 80, 0, 0, 'Chờ hàng');

  await page.goto(origin + '/#/don-mua/' + order.ma_don_mua);
  await page.getByRole('button', { name: 'Nhận hàng', exact: true }).click();
  await page.getByLabel('Chốt nhận hàng của đơn', { exact: true }).uncheck();
  await page.getByLabel('Số lượng giao đợt này', { exact: true }).fill('30');
  const partialResponse = responseFor('PATCH', orderEndpoint + '/nhan-hang');
  await page.getByRole('button', { name: 'Xác nhận nhận hàng', exact: true }).click();
  const partial = await partialResponse;
  assert.equal(partial.status(), 200, await partial.text());
  const partialPayload = partial.request().postDataJSON();
  assert.equal((await partial.json()).trang_thai, 'DA_DUYET');
  await demand('03-partial-receipt', 50, 50, 0, 0, 'Chờ hàng');
  const replay = await request('PATCH', orderEndpoint + '/nhan-hang', partialPayload);
  assert.equal(replay.status, 200);
  const conflictPayload = { ...partialPayload, ghi_chu: 'Nội dung khác nhưng cùng mã yêu cầu' };
  assert.equal((await request('PATCH', orderEndpoint + '/nhan-hang', conflictPayload)).status, 409);
  await demand('04-replayed-receipt', 50, 50, 0, 0, 'Chờ hàng');
  const stock = (await read('/ton-kho-nguyen-lieu?latest_only=true')).find(r => r.ma_nguyen_lieu === 'NL_BUY');
  assert.equal(Number(stock.ton_kho_thuc_te), 50);

  await page.goto(origin + '/#/don-mua/' + order.ma_don_mua);
  await page.getByRole('button', { name: 'Nhận hàng', exact: true }).click();
  await expect(page.getByLabel('Số lượng thực nhận', { exact: true })).toHaveValue('50');
  const finalResponse = responseFor('PATCH', orderEndpoint + '/nhan-hang');
  await page.getByRole('button', { name: 'Xác nhận nhận hàng', exact: true }).click();
  const final = await finalResponse;
  assert.equal(final.status(), 200, await final.text());
  const finalPayload = final.request().postDataJSON();
  assert.equal((await final.json()).trang_thai, 'DA_NHAN_HANG');
  assert.equal((await request('PATCH', orderEndpoint + '/nhan-hang', finalPayload)).status, 200);
  await expect(page.getByRole('button', { name: 'Nhận hàng', exact: true })).toHaveCount(0);
  const finalDemand = await demand('05-complete-receipt', 100, 0, 0, 0, 'Đủ trong kho');
  await expect(row('NL_LATE').getByText('Chờ hàng', { exact: true })).toBeVisible();
  const late = finalDemand.chi_tiet.find(r => r.ma_nguyen_lieu === 'NL_LATE');
  assert.equal(Number(late.so_luong_dang_ve), 80);
  const orders = await read('/don-mua-nguyen-lieu');
  const laterOrder = orders.find(r => !r.ma_de_xuat);
  const forecastDetail = await read('/nhu-cau-nguyen-lieu/DB_BROWSER/chi-tiet');
  assert(laterOrder.ngay_du_kien_giao > forecastDetail.den_ngay);
  result.timing = { production_need_date_available: false, late_order_counted_in_aggregate: true,
    expected_delivery: laterOrder.ngay_du_kien_giao, forecast_end: forecastDetail.den_ngay,
    display: 'Chờ hàng', conclusion: 'Chưa thể đối chiếu đủ nguyên liệu đúng ngày sản xuất', initial: initial.chi_tiet.find(r => r.ma_nguyen_lieu === 'NL_LATE') };
  await page.goto(origin + '/#/don-mua/' + order.ma_don_mua);
  await page.getByRole('tab', { name: 'Lịch sử nhận hàng', exact: true }).click();
  await expect(page.getByText('30', { exact: true }).first()).toBeVisible();
  await page.screenshot({ path: path.join(out, '06-receipt-history.png'), fullPage: true });
  // Real UI reserve -> issue -> retry -> release; these must not reopen purchasing demand.
  await page.goto(origin + '/#/ton-kho');
  await page.getByRole('button', { name: 'Nguyên liệu cho sản xuất', exact: true }).click();
  await row('KH_BUY').getByRole('button', { name: 'Giữ theo BOM', exact: true }).click();
  let productionResponse = responseFor('POST', '/ton-kho-nguyen-lieu/san-xuat/KH_BUY/giu');
  await page.getByRole('dialog', { name: 'Xác nhận giữ nguyên liệu', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click();
  let production = await productionResponse;
  assert.equal(production.status(), 200, await production.text());
  assert.equal((await request('POST', '/ton-kho-nguyen-lieu/san-xuat/KH_BUY/giu')).status, 409);
  let productionDemand = (await read('/nhu-cau-nguyen-lieu/DB_BROWSER')).chi_tiet.find(r => r.ma_nguyen_lieu === 'NL_BUY');
  assert.equal(Number(productionDemand.so_luong_can_mua_kg), 0);
  assert.equal(Number(productionDemand.nhu_cau_con_lai_kg), 0);
  await row('KH_BUY').getByRole('button', { name: 'Xuất nguyên liệu', exact: true }).click();
  await page.getByRole('dialog', { name: 'Xuất nguyên liệu · KH_BUY', exact: true }).getByLabel(/^Nguyên liệu cần mua · còn giữ/).fill('40');
  productionResponse = responseFor('POST', '/ton-kho-nguyen-lieu/san-xuat/KH_BUY/xuat');
  await page.getByRole('button', { name: 'Xác nhận xuất kho', exact: true }).click();
  production = await productionResponse;
  assert.equal(production.status(), 200, await production.text());
  assert.equal((await request('POST', '/ton-kho-nguyen-lieu/san-xuat/KH_BUY/xuat', production.request().postDataJSON())).status, 200);
  productionDemand = (await read('/nhu-cau-nguyen-lieu/DB_BROWSER')).chi_tiet.find(r => r.ma_nguyen_lieu === 'NL_BUY');
  assert.equal(Number(productionDemand.so_luong_can_mua_kg), 0);
  assert.equal(Number(productionDemand.nhu_cau_con_lai_kg), 0);
  await row('KH_BUY').getByRole('button', { name: 'Hủy giữ còn lại', exact: true }).click();
  productionResponse = responseFor('POST', '/ton-kho-nguyen-lieu/san-xuat/KH_BUY/huy');
  await page.getByRole('dialog', { name: 'Xác nhận hủy phần giữ', exact: true }).getByRole('button', { name: 'Xác nhận', exact: true }).click();
  production = await productionResponse;
  assert.equal(production.status(), 200, await production.text());
  await demand('07-after-production', 60, 0, 0, 0, 'Đủ trong kho');
  result.production = { reserved: 100, issued: 40, released: 60, purchaseAfterEachStep: 0 };
  const overview = await read('/dashboard/tong-quan');
  const alerts = await read('/dashboard/canh-bao-ton-kho');
  const summary = await read('/dashboard/canh-bao-ton-kho-chi-tiet');
  assert(!('duoi_ton_an_toan' in overview.nguyen_lieu));
  assert.equal(overview.nguyen_lieu.het_ton, 1);
  assert.equal(summary.het_ton, 1);
  assert.deepEqual(alerts.map(r => r.ma_nguyen_lieu), ['NL_ZERO']);
  assert(alerts.every(r => !('ton_kho_an_toan' in r) && !('so_luong_thieu_an_toan' in r)));
  const inventoryStats = await read('/dashboard/ton-kho-book');
  assert(inventoryStats.top_actual_stock.every(r => !('ton_kho_an_toan' in r) && !('so_luong_thieu_an_toan' in r)));
  const stats = await read('/dashboard/nhu-cau-nguyen-lieu');
  assert.equal(stats.co_du_lieu_du_bao, true);
  const canonical = await read('/nhu-cau-nguyen-lieu/DB_BROWSER');
  const expectedPurchase = canonical.chi_tiet.reduce((total, r) => total + Number(r.so_luong_can_mua_kg), 0);
  assert.equal(stats.tong_can_mua, expectedPurchase);
  assert(stats.all_demand.every(r => !('ton_kho_an_toan' in r)));
  assert.deepEqual(result.javascriptErrors, []);
  assert.deepEqual(result.blockedApiRequests, []);
  const unexpected = result.apiResponses.filter(r => r.status >= 400 && r.status !== 409);
  assert.deepEqual(unexpected, []);
  result.passed = true;
  console.log(JSON.stringify({ passed: true, checkpoints: result.checkpoints.length,
    httpResponses: result.apiResponses.length, mockedResponses: 0, proposal: result.proposal, order: result.order }));
}

main().catch(async error => {
    result.error = error.stack;
    if (activePage) {
      result.lastUrl = activePage.url();
      await activePage.screenshot({ path: path.join(out, 'failure.png'), fullPage: true }).catch(() => {});
      fs.writeFileSync(path.join(out, 'failure.html'), await activePage.content().catch(() => ''));
    }
    console.error(error.stack); process.exitCode = 1;
  })
  .finally(async () => {
    fs.writeFileSync(path.join(out, 'browser-result.json'), JSON.stringify(result, null, 2));
    if (browser) await browser.close();
    vite.kill();
    fs.closeSync(viteLog);
  });
