import type { Suggestion, SupplyCandidate } from "./purchaseTypes";

export const SUPPLY_CONFIRMATION_REQUIRED = "Cần xác nhận số lượng từ nhà cung cấp";
export const PENDING_SUPPLY_REASON = "Đề xuất chờ xác nhận số lượng từ nhà cung cấp.";
export function confirmationFor(supplier: SupplyCandidate, forecast: string) {
  const evidence = supplier.xac_nhan;
  if (!evidence || (evidence.ma_nguyen_lieu_ncc !== undefined && evidence.ma_nguyen_lieu_ncc !== supplier.ma_nguyen_lieu_ncc)
    || (evidence.ma_lich_su_du_bao !== undefined && (evidence.ma_lich_su_du_bao ?? "") !== forecast)) return null;
  return evidence;
}
export function confirmationAction(supplier: SupplyCandidate, qty: string, forecast: string, now = Date.now()) {
  const evidence = confirmationFor(supplier, forecast);
  if (!evidence) return { label: "Xác nhận cung ứng", reason: "", view: false };
  const reasons: string[] = [];
  if (Date.parse(evidence.hieu_luc_den) <= now) reasons.push("Xác nhận đã hết hiệu lực.");
  if (Date.parse(evidence.ngay_xac_nhan) > now) reasons.push("Xác nhận chưa có hiệu lực.");
  const remaining = supplier.so_luong_cung_ung_con_lai
    ?? supplier.giai_thich_xep_hang?.cung_ung?.so_luong_con_lai;
  if ((remaining != null && Number(remaining) < Number(qty))
    || (remaining == null && (Number(evidence.so_luong_xac_nhan) < Number(qty)
      || supplier.trang_thai_cung_ung === "DA_XAC_NHAN_KHONG_DU")))
    reasons.push("Số lượng xác nhận còn khả dụng không đủ lượng cần mua.");
  if (reasons.length) return { label: "Xác nhận lại", reason: reasons.join(" "), view: false };
  return { label: "Xem xác nhận", reason: "", view: true };
}
export function withSavedConfirmation<T extends SupplyCandidate>(supplier: T, evidence: NonNullable<Suggestion["xac_nhan"]>, qty: string): T {
  const previous = supplier.xac_nhan;
  const allocated = Number(supplier.so_luong_da_phan_bo_khac ?? supplier.giai_thich_xep_hang?.cung_ung?.so_luong_da_phan_bo
    ?? (previous && supplier.so_luong_cung_ung_con_lai != null
      ? Math.max(0, Number(previous.so_luong_xac_nhan) - Number(supplier.so_luong_cung_ung_con_lai)) : 0));
  const remaining = Math.max(0, Number(evidence.so_luong_xac_nhan) - allocated).toFixed(2);
  const enough = Number(remaining) >= Number(qty);
  return { ...supplier, xac_nhan: evidence, so_luong_cung_ung_con_lai: remaining,
    trang_thai_cung_ung: enough ? "DA_XAC_NHAN_DU" : "DA_XAC_NHAN_KHONG_DU", du_kha_nang_cung_cap: enough };
}
export const supplierSupplyStatus = (supplier: Suggestion) => {
  const evidence = supplier.xac_nhan;
  if (evidence && !(Date.parse(evidence.ngay_xac_nhan) <= Date.now() && Date.now() < Date.parse(evidence.hieu_luc_den))) return "CHUA_XAC_NHAN";
  return supplier.trang_thai_cung_ung ?? (supplier.du_kha_nang_cung_cap ? "DA_XAC_NHAN_DU" : "CHUA_XAC_NHAN");
};
export const canDraftWithSupplier = (supplier: Suggestion | undefined) =>
  !!supplier && supplierSupplyStatus(supplier) !== "DA_XAC_NHAN_KHONG_DU";
export const supplyStatusText = (status?: Suggestion["trang_thai_cung_ung"]) =>
  status === "DA_XAC_NHAN_DU" ? "Đã xác nhận đủ số lượng"
    : status === "DA_XAC_NHAN_KHONG_DU" ? "Đã xác nhận không đủ số lượng" : SUPPLY_CONFIRMATION_REQUIRED;
export function draftSupplyConsent(suppliers: (Suggestion | undefined)[]) {
  return suppliers.some(supplier => supplier && supplierSupplyStatus(supplier) === "CHUA_XAC_NHAN")
    ? { chap_nhan_chua_xac_nhan: true, ly_do_chua_xac_nhan: PENDING_SUPPLY_REASON } : {};
}
