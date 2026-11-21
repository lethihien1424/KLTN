// D:\KLTN_511\KLTN\frontend\src\services\productConsumptionDashboardService.ts
import { api } from "./apiClient";
export type Period = "ngay" | "tuan" | "thang" | "nam";
export type Product = { ma_san_pham: string; ten_san_pham: string; don_vi_tinh: string };
export type Consumption = {
  period_type: Period; start_date: string; end_date: string;
  products: (Product & { so_luong_ban: number })[];
  totals_by_unit: Record<string, number>; sold_product_count: number;
};
export type Week = { start_date: string; end_date: string; label: string };
export type Catalog = { products: Product[]; total_products: number };
export function getConsumption(params: Record<string, string | number | undefined>, signal?: AbortSignal) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => { if (value !== undefined) query.set(key, String(value)); });
  return api<Consumption>(`/dashboard-tieu-thu/san-pham?${query}`, { signal });
}
export const getWeeks = (signal?: AbortSignal) => api<Week[]>("/dashboard-tieu-thu/tuan", { signal });
export const getCatalog = (signal?: AbortSignal) => api<Catalog>("/dashboard-tieu-thu/danh-muc-san-pham", { signal });
