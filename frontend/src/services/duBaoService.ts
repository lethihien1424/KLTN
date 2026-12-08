// // // /// D:\KLTN\KLTN\frontend\src\services\duBaoService.ts
// // import { getToken } from './authService';
// // export type SoTuanDuBao = number;
// // export interface SanPhamDuBao { ma: string; ten: string }
// // export interface ChiTietDuBao { tu_ngay: string; den_ngay: string; so_luong_du_bao: number; can_duoi: number; can_tren: number; so_luong_du_bao_kg?: number | null; ngay_le?: string[]; ky_truoc?: number | null; cung_ky?: number | null; loai_ky_truoc?: string | null; ky_truoc_tu_ngay?: string | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; yeu_to?: YeuToDuBao[] }
// // export interface YeuToDuBao { ten: string; so_luong: number; dien_giai: string }
// // export interface DuBaoSanPham { ma_san_pham: string; ten_san_pham?: string | null; ket_qua: ChiTietDuBao[]; tong_du_bao?: number; tong_ky_truoc?: number | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; phan_loai?: string; dien_giai?: string; yeu_to?: YeuToDuBao[]; cau_hinh?: Record<string, unknown>; canh_bao?: string[] }
// // export interface ChiTietBacktest { fold: number; tu_ngay: string; den_ngay: string; thuc_te: number; du_bao: number; sai_so: number; sai_so_tuyet_doi: number }
// // export interface DanhGiaMoHinh { ma_san_pham: string; mo_hinh: string; horizon: number; so_fold: number; so_diem_danh_gia: number; chu_ky: number | null; mae: number; rmse: number; wape: number | null; smape: number; chi_tiet: ChiTietBacktest[] }
// // export interface DuBaoResponse { ma_lich_su_du_bao: string; ngay_chay: string; so_tuan_du_bao: SoTuanDuBao; thoi_gian_chay: string; tong_san_pham: number; ngay_bat_dau_huan_luyen?: string | null; ngay_ket_thuc_huan_luyen?: string | null; ngay_du_lieu_cuoi?: string | null; danh_gia_mo_hinh: DanhGiaMoHinh[]; ket_qua: DuBaoSanPham[]; so_sanh_mo_hinh?: unknown[]; canh_bao?: string[]; ghi_chu_danh_gia?: string }
// // export interface LichSuDuBao { ma_lich_su_du_bao: string; thoi_gian_chay: string; ngay_bat_dau_huan_luyen: string | null; ngay_ket_thuc_huan_luyen: string | null; so_tuan_du_bao: SoTuanDuBao; nguoi_thuc_hien: string | null; ho_ten_nguoi_thuc_hien: string | null; trang_thai: string; tong_san_pham: number; kieu_du_bao: string }
// // export interface YeuCauDuBao { so_tuan_du_bao: SoTuanDuBao; ma_san_pham?: string[] | null }
// // const API_BASE_URL = `${(import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')}/api`;
// // function requireWeeks(n: number): number { if (!Number.isInteger(n) || n < 1 || n > 52) throw new Error('Chỉ hỗ trợ dự báo từ 1 đến 52 tuần.'); return n; }
// // async function requestDuBao<T>(path: string, options: RequestInit = {}): Promise<T> {
// //   const token = getToken(); if (!token) throw new Error('Vui lòng đăng nhập lại.');
// //   const headers = new Headers(options.headers); headers.set('Authorization', `Bearer ${token}`);
// //   if (options.body != null) headers.set('Content-Type', 'application/json');
// //   const response = await fetch(`${API_BASE_URL}${path}`, {...options, headers});
// //   const body = await response.json().catch(() => null);
// //   if (!response.ok) throw new Error(typeof body?.detail === 'string' ? body.detail : `Không thể xử lý yêu cầu (${response.status}).`);
// //   return body as T;
// // }
// // function validateForecast(r: DuBaoResponse): DuBaoResponse {
// //   if (!r || !Array.isArray(r.ket_qua) || !r.ma_lich_su_du_bao) throw new Error('Dữ liệu dự báo không hợp lệ.');
// //   requireWeeks(r.so_tuan_du_bao); return r;
// // }
// // export async function chayDuBaoTheoYeuCau(request: YeuCauDuBao, signal?: AbortSignal): Promise<DuBaoResponse> {
// //   return validateForecast(await requestDuBao<DuBaoResponse>('/du-bao/nhu-cau', {method:'POST', signal, body:JSON.stringify({so_tuan_du_bao:requireWeeks(request.so_tuan_du_bao), ma_san_pham:request.ma_san_pham ?? null})}));
// // }
// // export function duBaoNhuCau(soTuan: SoTuanDuBao, signal?: AbortSignal) { return chayDuBaoTheoYeuCau({so_tuan_du_bao:soTuan}, signal); }
// // export function laySanPhamDuBao(signal?: AbortSignal) { return requestDuBao<SanPhamDuBao[]>('/du-bao/san-pham', {signal}); }
// // export async function layLichSuDuBao(signal?: AbortSignal) { const rows = await requestDuBao<LichSuDuBao[]>('/du-bao/lich-su', {signal}); return rows.sort((a,b)=>Date.parse(b.thoi_gian_chay)-Date.parse(a.thoi_gian_chay)); }
// // export async function layChiTietDuBao(id: string, signal?: AbortSignal) { return validateForecast(await requestDuBao<DuBaoResponse>(`/du-bao/lich-su/${encodeURIComponent(id)}`, {signal})); }
// // export async function layDuBaoMoiNhat(signal?: AbortSignal) { const r = await requestDuBao<DuBaoResponse | null>('/du-bao/moi-nhat', {signal}); return r == null ? null : validateForecast(r); }
// /// D:\KLTN_final1\KLTN\frontend\src\services\duBaoService.ts
// import { getToken } from './authService';
// export type SoTuanDuBao = number;
// export interface SanPhamDuBao { ma: string; ten: string }
// export interface ProphetExplanation {
//   raw:number; trend:number; season:number; holiday:number;
//   explanation_version?:number;
//   previous_trend?:{date:string;value:number;change:number};
//   trend_chart?:{date:string;value:number;actual?:number}[];
//   season_chart?:{date:string;value:number}[];
//   trend_detail:{k:number;m:number;t:number;start:string;time_scale_days:number;y_scale:number;floor:number;k_effective:number;m_effective:number;changes:{date:string;s:number;delta:number;gamma:number;active:boolean}[]};
//   seasonal:{name:string;period:number;order:number;value:number;terms:{n:number;sin:number;cos:number;b_sin:number;a_cos:number;contribution:number}[]}[];
//   holidays:{name:string;offset:string;coefficient:number;indicator:number;contribution:number;observations?:{date:string;actual:number;baseline:number;difference:number;holiday_total?:number;fitted?:number;residual?:number}[]}[];
// }
// export interface ChiTietDuBao { giai_thich?: ProphetExplanation | null; tu_ngay: string; den_ngay: string; so_luong_du_bao: number; so_luong_du_bao_kg?: number | null; ngay_le?: string[]; ky_truoc?: number | null; cung_ky?: number | null; loai_ky_truoc?: string | null; ky_truoc_tu_ngay?: string | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; yeu_to?: YeuToDuBao[] }
// export interface YeuToDuBao { ten: string; so_luong: number; dien_giai: string }
// export interface DuBaoSanPham { ma_san_pham: string; ten_san_pham?: string | null; ket_qua: ChiTietDuBao[]; tong_du_bao?: number; tong_ky_truoc?: number | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; phan_loai?: string; dien_giai?: string; yeu_to?: YeuToDuBao[]; cau_hinh?: Record<string, unknown>; canh_bao?: string[] }
// export interface ChiTietBacktest { fold: number; tu_ngay: string; den_ngay: string; thuc_te: number; du_bao: number; sai_so: number; sai_so_tuyet_doi: number }
// export interface DanhGiaMoHinh { ma_san_pham: string; mo_hinh: string; horizon: number; so_fold: number; so_diem_danh_gia: number; chu_ky: number | null; mae: number; rmse: number; wape: number | null; smape: number; chi_tiet: ChiTietBacktest[] }
// export interface DuBaoResponse { ma_lich_su_du_bao: string; ngay_chay: string; so_tuan_du_bao: SoTuanDuBao; thoi_gian_chay: string; tong_san_pham: number; ngay_bat_dau_huan_luyen?: string | null; ngay_ket_thuc_huan_luyen?: string | null; ngay_du_lieu_cuoi?: string | null; danh_gia_mo_hinh: DanhGiaMoHinh[]; ket_qua: DuBaoSanPham[]; so_sanh_mo_hinh?: unknown[]; canh_bao?: string[]; ghi_chu_danh_gia?: string }
// export interface LichSuDuBao { ma_lich_su_du_bao: string; thoi_gian_chay: string; ngay_bat_dau_huan_luyen: string | null; ngay_ket_thuc_huan_luyen: string | null; so_tuan_du_bao: SoTuanDuBao; nguoi_thuc_hien: string | null; ho_ten_nguoi_thuc_hien: string | null; trang_thai: string; tong_san_pham: number; kieu_du_bao: string }
// export interface YeuCauDuBao { so_tuan_du_bao: SoTuanDuBao; ma_san_pham?: string[] | null }
// const API_BASE_URL = `${(import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')}/api`;
// function requireWeeks(n: number): number { if (!Number.isInteger(n) || n < 1 || n > 52) throw new Error('Chỉ hỗ trợ dự báo từ 1 đến 52 tuần.'); return n; }
// async function requestDuBao<T>(path: string, options: RequestInit = {}): Promise<T> {
//   const token = getToken(); if (!token) throw new Error('Vui lòng đăng nhập lại.');
//   const headers = new Headers(options.headers); headers.set('Authorization', `Bearer ${token}`);
//   if (options.body != null) headers.set('Content-Type', 'application/json');
//   const response = await fetch(`${API_BASE_URL}${path}`, {...options, headers});
//   const body = await response.json().catch(() => null);
//   if (!response.ok) throw new Error(typeof body?.detail === 'string' ? body.detail : `Không thể xử lý yêu cầu (${response.status}).`);
//   return body as T;
// }
// function validateForecast(r: DuBaoResponse): DuBaoResponse {
//   if (!r || !Array.isArray(r.ket_qua) || !r.ma_lich_su_du_bao) throw new Error('Dữ liệu dự báo không hợp lệ.');
//   requireWeeks(r.so_tuan_du_bao); return r;
// }
// export async function chayDuBaoTheoYeuCau(request: YeuCauDuBao, signal?: AbortSignal): Promise<DuBaoResponse> {
//   return validateForecast(await requestDuBao<DuBaoResponse>('/du-bao/nhu-cau', {method:'POST', signal, body:JSON.stringify({so_tuan_du_bao:requireWeeks(request.so_tuan_du_bao), ma_san_pham:request.ma_san_pham ?? null})}));
// }
// export function duBaoNhuCau(soTuan: SoTuanDuBao, signal?: AbortSignal) { return chayDuBaoTheoYeuCau({so_tuan_du_bao:soTuan}, signal); }
// export function laySanPhamDuBao(signal?: AbortSignal) { return requestDuBao<SanPhamDuBao[]>('/du-bao/san-pham', {signal}); }
// export async function layLichSuDuBao(signal?: AbortSignal) { const rows = await requestDuBao<LichSuDuBao[]>('/du-bao/lich-su', {signal}); return rows.sort((a,b)=>Date.parse(b.thoi_gian_chay)-Date.parse(a.thoi_gian_chay)); }
// export async function layChiTietDuBao(id: string, signal?: AbortSignal) { return validateForecast(await requestDuBao<DuBaoResponse>(`/du-bao/lich-su/${encodeURIComponent(id)}`, {signal})); }
// export async function layDuBaoMoiNhat(signal?: AbortSignal) { const r = await requestDuBao<DuBaoResponse | null>('/du-bao/moi-nhat', {signal}); return r == null ? null : validateForecast(r); }

import { getToken } from './authService';
export type SoTuanDuBao = number;
export type HinhThucDuBao = 'TUAN' | 'THANG' | 'NAM';
export interface PhanBoKy { thang:string;tu_ngay:string;den_ngay:string;so_ngay:number;so_luong_du_bao:number;so_luong_du_bao_kg:number }
export interface KyDuBaoInfo { hinh_thuc?:HinhThucDuBao; ky_tu_ngay?:string|null; ky_den_ngay?:string|null }
export interface TrainingExample { date:string; y:number; t:number; y_scaled:number; trend?:number; fitted?:number; season?:number; holiday?:number; residual?:number; floor?:number }
export interface OptimizerState { kind:'initial'|'stan'|'final';record:number|null;k:number;m:number;delta:number[];beta:number[];sigma:number;lp:number|null;sse:number;weighted_error:number;gradient_k:number;objective:number;parts:number[] }
export interface OptimizerProgress { iteration:number;lp:number;dx:number;grad_norm:number;alpha:number;alpha0:number;evaluations:number }
export interface OptimizerTrace { status:'ok'|'partial'|'unsupported'|'unavailable';message?:string|null;total_records?:number;skipped?:number[];initial?:OptimizerState;final?:OptimizerState;records?:OptimizerState[];features?:number[][];feature_names?:string[];holiday_mask?:boolean[];beta_priors?:number[];changepoints?:number[];tau?:number;meta?:{algorithm:string|null;termination:string|null;initial_alpha:number|null;history_size:number|null;progress:OptimizerProgress[]} }
export interface TrainingSummary { optimizer_trace?:OptimizerTrace; count:number; zero_weeks:number; start:string; end:string; examples:TrainingExample[]; history?:TrainingExample[]; changepoint_range:number; n_changepoints:number; changepoint_prior_scale:number; seasonality_prior_scale:number; holidays_prior_scale:number; mcmc_samples:number; scaling:string }
export interface SanPhamDuBao { ma: string; ten: string }
export interface ProphetExplanation {
  raw:number; trend:number; season:number; holiday:number;
  explanation_version?:number;
  training?:TrainingSummary;
  previous_trend?:{date:string;value:number;change:number};
  trend_chart?:{date:string;value:number;actual?:number}[];
  season_chart?:{date:string;value:number}[];
  trend_detail:{k:number;m:number;t:number;start:string;time_scale_days:number;y_scale:number;floor:number;k_effective:number;m_effective:number;changes:{date:string;s:number;delta:number;gamma:number;active:boolean}[]};
  seasonal:{name:string;period:number;order:number;value:number;fourier_days?:number;terms:{n:number;sin:number;cos:number;b_sin:number;a_cos:number;beta_sin?:number;beta_cos?:number;contribution:number}[]}[];
  holidays:{name:string;offset:string;coefficient:number;beta?:number;y_scale?:number;indicator:number;contribution:number;observations?:{date:string;actual:number;baseline:number;difference:number;holiday_total?:number;fitted?:number;residual?:number}[]}[];
}
export interface ChiTietDuBao { giai_thich?: ProphetExplanation | null; tu_ngay: string; den_ngay: string; so_luong_du_bao: number; phan_bo_ky?: PhanBoKy[]; so_luong_du_bao_kg?: number | null; ngay_le?: string[]; ky_truoc?: number | null; cung_ky?: number | null; loai_ky_truoc?: string | null; ky_truoc_tu_ngay?: string | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; yeu_to?: YeuToDuBao[] }
export interface YeuToDuBao { ten: string; so_luong: number; dien_giai: string }
export interface DuBaoSanPham { ma_san_pham: string; ten_san_pham?: string | null; ket_qua: ChiTietDuBao[]; tong_du_bao?: number; tong_du_bao_trong_ky?:number|null; tong_ky_truoc?: number | null; chenh_lech?: number | null; ty_le_thay_doi?: number | null; phan_loai?: string; dien_giai?: string; yeu_to?: YeuToDuBao[]; cau_hinh?: Record<string, unknown>; canh_bao?: string[] }
export interface ChiTietBacktest { fold: number; tu_ngay: string; den_ngay: string; thuc_te: number; du_bao: number; sai_so: number; sai_so_tuyet_doi: number }
export interface DanhGiaMoHinh { ma_san_pham: string; mo_hinh: string; horizon: number; so_fold: number; so_diem_danh_gia: number; chu_ky: number | null; mae: number; rmse: number; wape: number | null; smape: number; chi_tiet: ChiTietBacktest[] }
export interface DuBaoResponse extends KyDuBaoInfo { ma_lich_su_du_bao: string; ngay_chay: string; so_tuan_du_bao: SoTuanDuBao; thoi_gian_chay: string; tong_san_pham: number; ngay_bat_dau_huan_luyen?: string | null; ngay_ket_thuc_huan_luyen?: string | null; ngay_du_lieu_cuoi?: string | null; danh_gia_mo_hinh: DanhGiaMoHinh[]; ket_qua: DuBaoSanPham[]; so_sanh_mo_hinh?: unknown[]; canh_bao?: string[]; ghi_chu_danh_gia?: string }
export interface LichSuDuBao extends KyDuBaoInfo { ma_lich_su_du_bao: string; thoi_gian_chay: string; ngay_bat_dau_huan_luyen: string | null; ngay_ket_thuc_huan_luyen: string | null; so_tuan_du_bao: SoTuanDuBao; nguoi_thuc_hien: string | null; ho_ten_nguoi_thuc_hien: string | null; trang_thai: string; tong_san_pham: number; kieu_du_bao: string }
export interface YeuCauDuBao { so_tuan_du_bao: SoTuanDuBao; ma_san_pham?: string[] | null; hinh_thuc?:HinhThucDuBao; thang?:string; thang_den?:string; nam?:number }
const API_BASE_URL = `${(import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')}/api`;
function requireWeeks(n: number, max = 52): number { if (!Number.isInteger(n) || n < 1 || n > max) throw new Error(`Số tuần phải từ 1 đến ${max}.`); return n; }
async function requestDuBao<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken(); if (!token) throw new Error('Vui lòng đăng nhập lại.');
  const headers = new Headers(options.headers); headers.set('Authorization', `Bearer ${token}`);
  if (options.body != null) headers.set('Content-Type', 'application/json');
  const response = await fetch(`${API_BASE_URL}${path}`, {...options, headers});
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(typeof body?.detail === 'string' ? body.detail : `Không thể xử lý yêu cầu (${response.status}).`);
  return body as T;
}
function validateForecast(r: DuBaoResponse): DuBaoResponse {
  if (!r || !Array.isArray(r.ket_qua) || !r.ma_lich_su_du_bao) throw new Error('Dữ liệu dự báo không hợp lệ.');
  requireWeeks(r.so_tuan_du_bao, 54); return r;
}
export async function chayDuBaoTheoYeuCau(request: YeuCauDuBao, signal?: AbortSignal): Promise<DuBaoResponse> {
  return validateForecast(await requestDuBao<DuBaoResponse>('/du-bao/nhu-cau', {method:'POST', signal, body:JSON.stringify({...request, so_tuan_du_bao:requireWeeks(request.so_tuan_du_bao), ma_san_pham:request.ma_san_pham ?? null})}));
}
export function duBaoNhuCau(soTuan: SoTuanDuBao, signal?: AbortSignal) { return chayDuBaoTheoYeuCau({so_tuan_du_bao:soTuan}, signal); }
export function laySanPhamDuBao(signal?: AbortSignal) { return requestDuBao<SanPhamDuBao[]>('/du-bao/san-pham', {signal}); }
export async function layLichSuDuBao(signal?: AbortSignal) { const rows = await requestDuBao<LichSuDuBao[]>('/du-bao/lich-su', {signal}); return rows.sort((a,b)=>Date.parse(b.thoi_gian_chay)-Date.parse(a.thoi_gian_chay)); }
export async function layChiTietDuBao(id: string, signal?: AbortSignal) { return validateForecast(await requestDuBao<DuBaoResponse>(`/du-bao/lich-su/${encodeURIComponent(id)}`, {signal})); }
export async function layDuBaoMoiNhat(signal?: AbortSignal) { const r = await requestDuBao<DuBaoResponse | null>('/du-bao/moi-nhat', {signal}); return r == null ? null : validateForecast(r); }
