// ///D:\KLTN_511\KLTN\frontend\src\services\danhGiaTuanService.ts
// import { api, queryString } from './apiClient';

// export interface DongDanhGiaTuan {
//   ma_san_pham: string;
//   ten_san_pham: string;
//   tu_ngay: string;
//   den_ngay: string;
//   thuc_te: number | null;
//   prophet: number;
//   seasonal_naive: number | null;
//   sai_lech_prophet: number | null;
//   sai_lech_seasonal_naive: number | null;
// }
// export interface ChiSoDanhGiaTuan {
//   ma_san_pham: string;
//   ten_san_pham: string;
//   mo_hinh: 'PROPHET' | 'SEASONAL_NAIVE';
//   so_diem_danh_gia: number;
//   mae: number;
//   rmse: number;
//   wape: number | null;
//   smape: number;
// }
// export interface KetQuaDanhGiaTuan {
//   tu_ngay: string;
//   so_tuan: number;
//   ngay_ket_thuc_huan_luyen: string;
//   chi_tiet: DongDanhGiaTuan[];
//   chi_so: ChiSoDanhGiaTuan[];
//   canh_bao: string[];
//   ghi_chu: string;
// }
// export function layDanhGiaTheoTuan(tuNgay: string, soTuan: number) {
//   return api<KetQuaDanhGiaTuan>(
//     '/du-bao/danh-gia-theo-tuan' + queryString({tu_ngay: tuNgay, so_tuan: soTuan})
//   );
// }

// export interface TuanQuaKhu {
//   tuan: number;
//   tu_ngay: string;
//   den_ngay: string;
// }
// export function layDanhSachTuanQuaKhu() {
//   return api<TuanQuaKhu[]>('/du-bao/danh-sach-tuan-qua-khu');
// }
// export function doiChieuLichSuDuBao(ma: string) {
//   return api<KetQuaDanhGiaTuan>(
//     '/du-bao/doi-chieu-lich-su/' + encodeURIComponent(ma)
//   );
// }

/// ///D:\KLTN_final1\KLTN\frontend\src\services\danhGiaTuanService.ts
import {api, queryString} from './apiClient';
export interface DongDanhGiaTuan {ma_san_pham:string;ten_san_pham:string;tu_ngay:string;den_ngay:string;thuc_te:number|null;prophet:number;sai_lech_prophet:number|null;trang_thai?:string}
export interface ChiSoDanhGiaTuan {ma_san_pham:string;ten_san_pham:string;mo_hinh:'PROPHET';so_diem_danh_gia:number;mae:number;rmse:number;wape:number|null;smape:number}
export interface KetQuaDanhGiaTuan {tu_ngay:string;so_tuan:number;ngay_ket_thuc_huan_luyen:string;chi_tiet:DongDanhGiaTuan[];chi_so:ChiSoDanhGiaTuan[];canh_bao:string[];ghi_chu:string}
export interface TuanQuaKhu {tuan:number;tu_ngay:string;den_ngay:string}
export function layDanhGiaTheoTuan(tuNgay:string,soTuan:number){return api<KetQuaDanhGiaTuan>('/du-bao/danh-gia-theo-tuan'+queryString({tu_ngay:tuNgay,so_tuan:soTuan}));}
export function layDanhSachTuanQuaKhu(){return api<TuanQuaKhu[]>('/du-bao/danh-sach-tuan-qua-khu');}
export function doiChieuLichSuDuBao(ma:string){return api<KetQuaDanhGiaTuan>('/du-bao/doi-chieu-lich-su/'+encodeURIComponent(ma));}
