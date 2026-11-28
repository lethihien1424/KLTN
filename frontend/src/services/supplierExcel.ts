import type { Workbook, Cell } from 'exceljs';
import type { Supplier } from './purchaseTypes';

const columns = [
  { header: 'Mã NCC', key: 'ma_ncc', width: 18 },
  { header: 'Tên nhà cung cấp', key: 'ten_ncc', width: 36 },
  { header: 'Mã số thuế', key: 'ma_so_thue', width: 20 },
  { header: 'Người liên hệ', key: 'nguoi_lien_he', width: 26 },
  { header: 'Số điện thoại', key: 'so_dien_thoai', width: 20 },
  { header: 'Địa chỉ', key: 'dia_chi', width: 48 },
] as const;
export type SupplierExcelRow = { ma_ncc: string; ten_ncc: string; ma_so_thue: string; nguoi_lien_he: string; so_dien_thoai: string; dia_chi: string };

async function download(workbook: Workbook, filename: string) {
  const bytes = await workbook.xlsx.writeBuffer();
  const url = URL.createObjectURL(new Blob([bytes], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = filename; anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export async function downloadSupplierTemplate() {
  const { Workbook } = await import('exceljs'); const workbook = new Workbook();
  const sheet = workbook.addWorksheet('NhaCungCap'); sheet.columns = columns.map(({header,key,width}) => ({header,key,width}));
  sheet.views = [{state:'frozen',ySplit:1}]; sheet.autoFilter = 'A1:F1'; sheet.getRow(1).font = {bold:true};
  for (let row=2; row<=1001; row++) { sheet.getCell(`C${row}`).numFmt='@'; sheet.getCell(`E${row}`).numFmt='@'; }
  sheet.getCell('A1').note = 'Mã NCC hiện có trong hệ thống. Nhập Excel chỉ cập nhật NCC này, không tạo mã mới.';
  sheet.getCell('C1').note = 'Văn bản; 10 hoặc 13 chữ số. Ô trống được bỏ qua.';
  sheet.getCell('E1').note = 'Văn bản để giữ số 0 đầu. Ô trống được bỏ qua.';
  await download(workbook,'template_nha_cung_cap.xlsx');
}
function valueText(cell: Cell, row: number, column: string): string {
  const value=cell.value; if(value==null)return '';
  if(typeof value==='string'||typeof value==='number')return String(value).trim();
  if(typeof value==='object'&&'richText' in value)return value.richText.map(part=>part.text).join('').trim();
  throw new Error(`Dòng ${row}, cột ${column}: không chấp nhận công thức hoặc kiểu dữ liệu này.`);
}
export async function readSupplierExcel(file: File): Promise<(SupplierExcelRow & {row:number})[]> {
  if(!/\.xlsx$/i.test(file.name))throw new Error('Chỉ chấp nhận file Excel .xlsx.');
  if(file.size>10*1024*1024)throw new Error('Dung lượng file tối đa 10 MB.');
  const {Workbook}=await import('exceljs');const workbook=new Workbook();
  try{await workbook.xlsx.load(await file.arrayBuffer());}catch{throw new Error('Không đọc được file Excel. Vui lòng dùng template .xlsx.');}
  const sheet=workbook.getWorksheet('NhaCungCap')??workbook.worksheets[0];if(!sheet)throw new Error('File không có trang dữ liệu.');
  const headers=new Map<string,number>();const labels=new Map<string,string>(columns.map(column=>[column.header,column.key]));
  sheet.getRow(1).eachCell((cell,index)=>{const name=valueText(cell,1,'Tiêu đề');if(!name)return;
    const key=labels.get(name)??(columns.some(c=>c.key===name)?name:undefined);
    if(!key)throw new Error(`Dòng 1, cột ${index}: tiêu đề "${name}" không hợp lệ.`);
    if(headers.has(key))throw new Error(`Dòng 1, cột ${name}: tiêu đề bị trùng.`);headers.set(key,index);
  });
  for(const key of ['ma_ncc','ten_ncc'])if(!headers.has(key))throw new Error(`Dòng 1: thiếu cột ${columns.find(c=>c.key===key)!.header}.`);
  const result:(SupplierExcelRow&{row:number})[]=[];const seen=new Set<string>();const errors:string[]=[];
  sheet.eachRow((row,index)=>{if(index===1)return;
    try{
      const data=Object.fromEntries(columns.map(c=>[c.key,headers.has(c.key)?valueText(row.getCell(headers.get(c.key)!),index,c.header):''])) as SupplierExcelRow;
      if(Object.values(data).every(value=>!value))return;
      if(!data.ma_ncc)throw new Error(`Dòng ${index}, cột Mã NCC: bắt buộc.`);
      if(data.ma_ncc.length>20)throw new Error(`Dòng ${index}, cột Mã NCC: tối đa 20 ký tự.`);
      if(data.ten_ncc&&data.ten_ncc.length>150)throw new Error(`Dòng ${index}, cột Tên nhà cung cấp: tối đa 150 ký tự.`);
      if(data.ma_so_thue&&!/^(\d{10}|\d{13}|\d{10}-\d{3})$/.test(data.ma_so_thue))throw new Error(`Dòng ${index}, cột Mã số thuế: cần 10 hoặc 13 chữ số.`);
      if(data.so_dien_thoai&&data.so_dien_thoai.length>30)throw new Error(`Dòng ${index}, cột Số điện thoại: tối đa 30 ký tự.`);
      if(data.nguoi_lien_he&&data.nguoi_lien_he.length>150)throw new Error(`Dòng ${index}, cột Người liên hệ: tối đa 150 ký tự.`);
      if(data.dia_chi&&data.dia_chi.length>500)throw new Error(`Dòng ${index}, cột Địa chỉ: tối đa 500 ký tự.`);
      if(seen.has(data.ma_ncc))throw new Error(`Dòng ${index}, cột Mã NCC: mã bị lặp trong file.`);seen.add(data.ma_ncc);result.push({...data,row:index});
    }catch(error){errors.push(error instanceof Error?error.message:`Dòng ${index}: dữ liệu không hợp lệ.`);}
  });
  if(errors.length)throw new Error(errors.join('\n'));
  if(!result.length)throw new Error('File không có dữ liệu từ dòng 2.');return result;
}
export async function exportSuppliers(rows: Supplier[]) {
  const {Workbook}=await import('exceljs');const workbook=new Workbook();const sheet=workbook.addWorksheet('NhaCungCap');
  sheet.columns=columns.map(({header,key,width})=>({header,key,width}));sheet.views=[{state:'frozen',ySplit:1}];sheet.autoFilter='A1:F1';sheet.getRow(1).font={bold:true};
  for(const supplier of rows)sheet.addRow(Object.fromEntries(columns.map(c=>[c.key,supplier[c.key]??''])));
  for(let row=2;row<=sheet.rowCount;row++){sheet.getCell(`C${row}`).numFmt='@';sheet.getCell(`E${row}`).numFmt='@';}
  await download(workbook,'danh_sach_nha_cung_cap.xlsx');
}
