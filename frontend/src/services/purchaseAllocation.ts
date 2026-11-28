import type { Suggestion } from "./purchaseTypes";

export type SupplierAllocation = { ma_ncc: string; quantity: string };
// Quantities have two decimal places in the API. Compare integer hundredths.
export function quantityCents(value: string): number | null {
  if (!/^\d+(?:\.\d{0,2})?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return Number.isSafeInteger(cents) && cents <= 99999999999999 ? cents : null;
}
export const quantityText = (cents: number) => (cents / 100).toFixed(2);
export function confirmedAvailable(supplier?: Suggestion): string | null {
  if (!supplier) return null;
  if (supplier.xac_nhan && !(Date.parse(supplier.xac_nhan.ngay_xac_nhan) <= Date.now() && Date.now() < Date.parse(supplier.xac_nhan.hieu_luc_den))) return null;
  if (supplier.so_luong_cung_ung_con_lai !== undefined) return supplier.so_luong_cung_ung_con_lai;
  const evidence = supplier.giai_thich_xep_hang?.cung_ung;
  return evidence?.xac_nhan_con_hieu_luc ? evidence.so_luong_con_lai : null;
}
export const canAllocateSupplier = (supplier: Suggestion) => {
  const available = confirmedAvailable(supplier);
  return available === null || (quantityCents(available) ?? 0) > 0;
};
export function allocatedCents(lines: SupplierAllocation[]) {
  return lines.reduce((total, line) => total + (quantityCents(line.quantity) ?? 0), 0);
}
export function allocationErrors(lines: SupplierAllocation[], suppliers: Suggestion[], required: string): string[] {
  const errors: string[] = [];
  const seen = new Set<string>();
  lines.forEach((line, index) => {
    const supplier = suppliers.find(item => item.ma_ncc === line.ma_ncc);
    if (!supplier) errors.push(`Dòng ${index + 1}: chọn nhà cung cấp còn hoạt động và cung cấp nguyên liệu.`);
    if (line.ma_ncc && seen.has(line.ma_ncc)) errors.push(`Dòng ${index + 1}: không được chọn trùng NCC cho cùng nguyên liệu.`);
    seen.add(line.ma_ncc);
    const quantity = quantityCents(line.quantity);
    if (quantity === null || quantity <= 0) errors.push(`Dòng ${index + 1}: số lượng chọn mua phải lớn hơn 0, tối đa hai chữ số thập phân.`);
    const available = confirmedAvailable(supplier);
    if (quantity !== null && available !== null && quantity > (quantityCents(available) ?? 0))
      errors.push(`Dòng ${index + 1}: số lượng chọn mua vượt lượng cung ứng đã xác nhận còn khả dụng.`);
  });
  if (!lines.length) errors.push("Thêm ít nhất một dòng nhà cung cấp.");
  if (allocatedCents(lines) > (quantityCents(required) ?? 0)) errors.push("Tổng phân bổ vượt số lượng cần mua thêm.");
  return errors;
}
