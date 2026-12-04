//D:\KLTN_final1\KLTN\frontend\src\services\salesFileService.ts
import { getToken } from "./authService";
import { API_BASE_URL } from "./apiClient";
import type { ImportResult, SalesFilter } from "./duLieuBanHangService";

async function request(path: string, options: RequestInit = {}) {
  const token = getToken();
  if (!token) throw new Error("Vui lòng đăng nhập lại.");
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE_URL}${path}`, {...options, headers, cache: "no-store"});
  if (res.status === 401) window.dispatchEvent(new Event("auth-session-expired"));
  return res;
}
async function download(res: Response, name: string) {
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url; a.download = name;
  document.body.appendChild(a);
  try { a.click(); } finally { a.remove(); window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
}
async function errorMessage(res: Response) {
  const body = await res.json().catch(() => null);
  return typeof body?.detail === "string" ? body.detail : body?.detail?.message || `Yêu cầu thất bại (HTTP ${res.status}).`;
}
export async function importSalesFile(file: File): Promise<ImportResult> {
  const form = new FormData(); form.append("file", file);
  const res = await request("/imports/don-hang", {method: "POST", body: form});
  if (!res.ok) {
    if (res.headers.get("content-type")?.includes("spreadsheetml")) {
      await download(res, `${file.name.replace(/\.xlsx$/i, "")}_loi.xlsx`);
      throw new Error("Upload không thành công. Đã tải file ghi rõ lỗi. Chưa lưu dữ liệu nào.");
    }
    throw new Error(await errorMessage(res));
  }
  return await res.json() as ImportResult;
}
export async function exportSalesTemplate() {
  const res = await request("/imports/don-hang/template");
  if (!res.ok) throw new Error(await errorMessage(res));
  await download(res, "Template_DonHang_Milano.xlsx");
}
export async function exportSalesData(filter: SalesFilter) {
  const params = new URLSearchParams();
  if (filter.search.trim()) params.set("search", filter.search.trim());
  if (filter.trangThai) params.set("trang_thai", filter.trangThai);
  if (filter.tuNgay) params.set("tu_ngay", filter.tuNgay);
  if (filter.denNgay) params.set("den_ngay", filter.denNgay);
  const res = await request(`/imports/don-hang/excel?${params}`);
  if (!res.ok) throw new Error(await errorMessage(res));
  await download(res, "DuLieuBanHang_Milano.xlsx");
}
