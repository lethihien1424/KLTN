const path=require('path');
const {chromium,expect}=require(path.resolve('frontend/node_modules/@playwright/test'));
const fs=require('fs');
(async()=>{
 const out=process.env.SUPPLIER_UI_OUTPUT,live=process.env.SUPPLIER_UI_LIVE==='1';
 const origin=live?'http://localhost:5173':'http://localhost:5174';
 const api=live?'http://localhost:8000/api':'http://localhost:18081/api';
 const token=process.env.SUPPLIER_UI_TOKEN;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const errors=[],writes=[],checks=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(t=>sessionStorage.setItem('access_token',t),token);
 if(live)await page.route('**/api/**',route=>{
  if(!['GET','OPTIONS','HEAD'].includes(route.request().method())){writes.push(route.request().method());return route.abort();}return route.continue();
 });
 const headers={Authorization:'Bearer '+token};
 const request=async(method,url,data)=>{
  if(live&&method!=='GET')throw Error('Live mutation forbidden');
  const r=await page.request.fetch(api+url,{method,data,headers});
  if(!r.ok())throw Error(method+' '+url+' '+r.status()+' '+await r.text());return r.json();
 };
 const list=async()=>{await page.goto(origin+'/#/nha-cung-cap');await expect(page.getByRole('heading',{name:'Nhà cung cấp',exact:true})).toBeVisible();await expect(page.locator('tbody tr').first()).toBeVisible();};
 try{
 await list();
 await expect(page.locator('thead th')).toHaveText(['Mã NCC','Tên nhà cung cấp','Mã số thuế','Người liên hệ','Số điện thoại','Địa chỉ','Trạng thái','Thao tác']);
 await expect(page.getByRole('button',{name:/Tính.*điểm/})).toHaveCount(0);
 await page.screenshot({path:path.join(out,(live?'live_':'clone_')+'directory.png'),fullPage:true});checks.push('8 columns; no scoring actions');
 await page.getByRole('button',{name:'+ Thêm nhà cung cấp',exact:true}).click();
 let dialog=page.getByRole('dialog');await expect(dialog.getByLabel('Mã NCC',{exact:true})).toHaveAttribute('readonly','');
 const tax=await dialog.getByLabel('Mã số thuế',{exact:true}).boundingBox(),contact=await dialog.getByLabel('Người liên hệ',{exact:true}).boundingBox();
 expect(Math.abs(tax.y-contact.y)).toBeLessThan(2);expect(contact.x).toBeGreaterThan(tax.x);
 await page.screenshot({path:path.join(out,(live?'live_':'clone_')+'form.png'),fullPage:true});
 await dialog.getByRole('button',{name:'Hủy',exact:true}).click();checks.push('two-column form; generated read-only code; cancel');
 if(live){
  const row=page.getByRole('row').filter({hasText:'NCC0001'});
  await row.getByRole('button',{name:'Chỉnh sửa',exact:true}).click();dialog=page.getByRole('dialog');
  for(const label of ['Mã số thuế','Người liên hệ','Số điện thoại','Email','Địa chỉ','Ghi chú'])await expect(dialog.getByLabel(label,{exact:true})).toHaveValue('');
  await dialog.getByRole('button',{name:'Hủy',exact:true}).click();
  await row.getByRole('button',{name:'Đổi trạng thái',exact:true}).click();dialog=page.getByRole('dialog');
  await expect(dialog.getByRole('heading',{name:'Ngừng hoạt động nhà cung cấp',exact:true})).toBeVisible();
  await expect(dialog.getByLabel('Lý do ngừng hoạt động *',{exact:true})).toBeVisible();
  await page.screenshot({path:path.join(out,'live_stop_confirmation.png'),fullPage:true});
  await dialog.getByRole('button',{name:'Hủy',exact:true}).click();checks.push('existing contacts blank; live status popup canceled without writes');
 }
 await page.goto(origin+'/#/nha-cung-cap/NCC0001');
 await page.getByRole('button',{name:'Nguyên liệu cung cấp',exact:true}).click();
 await expect(page.getByRole('columnheader',{name:'Giá mua tham khảo',exact:true})).toBeVisible();
 await expect(page.locator('tbody tr').first()).toContainText('NL');
 await page.screenshot({path:path.join(out,(live?'live_':'clone_')+'materials.png'),fullPage:true});
 await page.getByRole('button',{name:'Đơn mua liên quan',exact:true}).click();
 const order=page.locator('tbody a').first();await expect(order).toBeVisible();await order.click();
 await expect(page).toHaveURL(/#\/don-mua\//);await expect(page.getByRole('heading').last()).toBeVisible();checks.push('existing mappings/orders; linked order details');
 if(!live){
  const reason=await request('POST','/ly-do',{ten_ly_do:'UI supplier stop '+Date.now(),trang_thai:'DANG_SU_DUNG',chuc_nang_ap_dung:['DOI_TRANG_THAI_NHA_CUNG_CAP']});
  const name='UI supplier '+Date.now(),taxNumber=String(Date.now()).slice(-10);
  await list();await page.getByRole('button',{name:'+ Thêm nhà cung cấp',exact:true}).click();dialog=page.getByRole('dialog');
  await dialog.getByLabel('Tên NCC *',{exact:true}).fill(name);
  await dialog.getByLabel('Mã số thuế',{exact:true}).fill(taxNumber);
  await dialog.getByLabel('Người liên hệ',{exact:true}).fill('UI fixture contact');
  await dialog.getByLabel('Số điện thoại',{exact:true}).fill('0909999988');
  await dialog.getByLabel('Email',{exact:true}).fill('fixture@example.test');
  await dialog.getByRole('button',{name:'Lưu nhà cung cấp',exact:true}).click();await expect(dialog).toHaveCount(0);
  const suppliers=await request('GET','/nha-cung-cap');const supplier=suppliers.find(s=>s.ten_ncc===name);expect(supplier).toBeTruthy();
  const row=()=>page.getByRole('row').filter({hasText:name});
  await page.getByPlaceholder('Tìm mã, tên, mã số thuế hoặc số điện thoại').fill('0909999988');await expect(row()).toHaveCount(1);
  await row().getByRole('button',{name:'Chỉnh sửa',exact:true}).click();dialog=page.getByRole('dialog');
  await expect(dialog.getByLabel('Mã số thuế',{exact:true})).toHaveValue(taxNumber);
  await dialog.getByLabel('Ghi chú',{exact:true}).fill('Updated in isolated preview');
  await dialog.getByRole('button',{name:'Lưu nhà cung cấp',exact:true}).click();await expect(dialog).toHaveCount(0);
  checks.push('create/edit contacts and phone search');
  await row().getByRole('button',{name:'Đổi trạng thái',exact:true}).click();dialog=page.getByRole('dialog');
  await expect(dialog.getByLabel('Lý do ngừng hoạt động *',{exact:true})).toBeVisible();
  await dialog.getByRole('button',{name:'Xác nhận',exact:true}).click();await expect(dialog.getByText('Vui lòng chọn lý do.',{exact:true})).toBeVisible();
  await dialog.getByLabel('Lý do ngừng hoạt động *',{exact:true}).selectOption(reason.id);
  await dialog.getByRole('button',{name:'Hủy',exact:true}).click();
  let detail=await request('GET','/nha-cung-cap/'+supplier.ma_ncc);expect(detail.trang_thai).toBe('DANG_HOAT_DONG');expect(detail.lich_su_trang_thai).toHaveLength(0);
  await row().getByRole('button',{name:'Đổi trạng thái',exact:true}).click();dialog=page.getByRole('dialog');
  await dialog.getByLabel('Lý do ngừng hoạt động *',{exact:true}).selectOption(reason.id);
  await dialog.getByRole('button',{name:'Xác nhận',exact:true}).click();await expect(dialog).toHaveCount(0);await expect(row()).toContainText('Ngừng hoạt động');
  detail=await request('GET','/nha-cung-cap/'+supplier.ma_ncc);expect(detail.lan_ngung_gan_nhat.ly_do).toBe(reason.ten_ly_do);expect(detail.lich_su_trang_thai).toHaveLength(1);
  const stop=detail.lan_ngung_gan_nhat;
  await request('PUT','/ly-do/'+reason.id,{ten_ly_do:'Renamed UI reason',trang_thai:'NGUNG_SU_DUNG',chuc_nang_ap_dung:['DOI_TRANG_THAI_NHA_CUNG_CAP']});
  await row().getByRole('button',{name:'Đổi trạng thái',exact:true}).click();dialog=page.getByRole('dialog');
  await expect(dialog.getByRole('heading',{name:'Kích hoạt lại nhà cung cấp',exact:true})).toBeVisible();await expect(dialog.locator('select')).toHaveCount(0);
  await dialog.getByRole('button',{name:'Hủy',exact:true}).click();expect((await request('GET','/nha-cung-cap/'+supplier.ma_ncc)).trang_thai).toBe('NGUNG_HOAT_DONG');
  await row().getByRole('button',{name:'Đổi trạng thái',exact:true}).click();await page.getByRole('dialog').getByRole('button',{name:'Xác nhận',exact:true}).click();await expect(page.getByRole('dialog')).toHaveCount(0);
  detail=await request('GET','/nha-cung-cap/'+supplier.ma_ncc);expect(detail.lan_ngung_gan_nhat).toEqual(stop);expect(detail.lich_su_trang_thai).toHaveLength(2);
  await page.goto(origin+'/#/nha-cung-cap/'+supplier.ma_ncc);await expect(page.getByText(reason.ten_ly_do,{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Lịch sử trạng thái',exact:true}).click();await expect(page.locator('tbody tr')).toHaveCount(2);
  await page.screenshot({path:path.join(out,'clone_status_history.png'),fullPage:true});checks.push('missing reason; cancel stop/reactivate; audit snapshot after rename/disable; confirmed reactivation');
  await list();await page.getByPlaceholder('Tìm mã, tên, mã số thuế hoặc số điện thoại').fill(name);
  await page.route('**/ly-do/ap-dung?**',route=>route.fulfill({json:[]}));
  await row().getByRole('button',{name:'Đổi trạng thái',exact:true}).click();dialog=page.getByRole('dialog');
  await expect(dialog.getByText(/Chưa có lý do đang sử dụng/)).toBeVisible();await expect(dialog.getByRole('button',{name:'Xác nhận',exact:true})).toBeDisabled();
  await expect(dialog.getByRole('link',{name:'Mở Quản lý lý do',exact:true})).toBeVisible();await dialog.getByRole('button',{name:'Hủy',exact:true}).click();checks.push('empty reason catalog guidance (response interception)');
 }
 await page.goto(origin+'/#/cau-hinh/ly-do');await expect(page.locator('body')).toContainText('Ngừng hoạt động nhà cung cấp');
 await page.screenshot({path:path.join(out,(live?'live_':'clone_')+'reason_config.png'),fullPage:true});checks.push('existing reason configuration group');
 await page.goto(origin+'/#/hieu-suat');await expect(page.locator('body')).toContainText('Hiệu suất');checks.push('supplier performance retained');
 if(!live){
  const context=await browser.newContext();await context.addInitScript(t=>sessionStorage.setItem('access_token',t),process.env.SUPPLIER_UI_READ_TOKEN);
  const readPage=await context.newPage();await readPage.goto(origin+'/#/nha-cung-cap');
  await expect(readPage.getByRole('heading',{name:'Nhà cung cấp',exact:true})).toBeVisible();
  await expect(readPage.locator('tbody tr').first()).toBeVisible();
  await expect(readPage.getByRole('button',{name:'+ Thêm nhà cung cấp',exact:true})).toHaveCount(0);
  for(const action of ['Chỉnh sửa','Đổi trạng thái'])await expect(readPage.getByRole('button',{name:action,exact:true})).toHaveCount(0);
  await readPage.goto(origin+'/#/nha-cung-cap/NCC0001');await expect(readPage.getByRole('button',{name:'Thông tin chung',exact:true})).toBeVisible();
  for(const tab of ['Nguyên liệu cung cấp','Đơn mua liên quan','Hiệu suất'])await expect(readPage.getByRole('button',{name:tab,exact:true})).toHaveCount(0);
  await context.close();checks.push('read-only UI permissions and dependent sections');
 }
 expect(errors).toEqual([]);expect(writes).toEqual([]);
 fs.writeFileSync(path.join(out,(live?'live_':'clone_')+'ui_checks.json'),JSON.stringify({passed:true,checks,errors,blocked_writes:writes},null,2));console.log(JSON.stringify({passed:true,checks}));
 }catch(e){await page.screenshot({path:path.join(out,(live?'live_':'clone_')+'ui_failure.png'),fullPage:true});fs.writeFileSync(path.join(out,'ui_failure.txt'),e.stack+'\n'+await page.locator('body').innerText());throw e;}finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exit(1)});
