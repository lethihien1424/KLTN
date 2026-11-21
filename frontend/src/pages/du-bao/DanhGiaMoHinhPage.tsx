///D:\KLTN_511\KLTN\frontend\src\pages\du-bao\DanhGiaMoHinhPage.tsx
// import { useEffect, useMemo, useState } from "react";
// import {
//   layChiTietDuBao,
//   layLichSuDuBao,
//   type DuBaoResponse,
//   type LichSuDuBao,
// } from "../../services/duBaoService";

// // Trang chỉ đọc kết quả đánh giá đã lưu, không chạy lại mô hình.
// const numberFormat = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });
// const fmt = (value: number | null | undefined) =>
//   value == null || !Number.isFinite(value) ? "—" : numberFormat.format(value);
// const fmtDateTime = (value: string) => {
//   const date = new Date(value);
//   return Number.isNaN(date.getTime())
//     ? value
//     : new Intl.DateTimeFormat("vi-VN", {
//         dateStyle: "short",
//         timeStyle: "short",
//         timeZone: "Asia/Ho_Chi_Minh",
//       }).format(date);
// };
// const modelLabel = (value: string) =>
//   value === "PROPHET" ? "Prophet" :
//   value === "SEASONAL_NAIVE" ? "Seasonal Naive" :
//   value === "TUONG_DUONG" ? "Tương đương" : value;

// export default function DanhGiaMoHinhPage() {
//   const [history, setHistory] = useState<LichSuDuBao[]>([]);
//   const [selectedId, setSelectedId] = useState("");
//   const [detail, setDetail] = useState<DuBaoResponse | null>(null);
//   const [loadingHistory, setLoadingHistory] = useState(true);
//   const [loadingDetail, setLoadingDetail] = useState(false);
//   const [error, setError] = useState("");
//   const [query, setQuery] = useState("");

//   useEffect(() => {
//     let active = true;
//     setLoadingHistory(true);
//     layLichSuDuBao()
//       .then(items => {
//         if (!active) return;
//         setHistory(items);
//         if (items.length) setSelectedId(items[0].ma_lich_su_du_bao);
//       })
//       .catch(cause => {
//         if (active) setError(cause instanceof Error ? cause.message : "Không tải được lịch sử dự báo.");
//       })
//       .finally(() => { if (active) setLoadingHistory(false); });
//     return () => { active = false; };
//   }, []);

//   useEffect(() => {
//     if (!selectedId) {
//       setDetail(null);
//       return;
//     }
//     let active = true;
//     setLoadingDetail(true);
//     setError("");
//     setDetail(null);
//     layChiTietDuBao(selectedId)
//       .then(value => { if (active) setDetail(value); })
//       .catch(cause => {
//         if (active) setError(cause instanceof Error ? cause.message : "Không tải được kết quả đánh giá.");
//       })
//       .finally(() => { if (active) setLoadingDetail(false); });
//     return () => { active = false; };
//   }, [selectedId]);

//   const filteredHistory = useMemo(() => history.filter(item =>
//     `${item.ma_lich_su_du_bao} ${item.ho_ten_nguoi_thuc_hien ?? ""} ${item.nguoi_thuc_hien ?? ""}`
//       .toLowerCase().includes(query.trim().toLowerCase()),
//   ), [history, query]);

//   const comparisons = detail?.so_sanh_mo_hinh ?? [];
//   const prophetWins = comparisons.filter(item => item.mo_hinh_tot_hon_theo_mae === "PROPHET").length;
//   const naiveWins = comparisons.filter(item => item.mo_hinh_tot_hon_theo_mae === "SEASONAL_NAIVE").length;

//   return (
//     <div className="db-page">
//       <main className="db-shell">
//         <header className="db-page-header">
//           <div className="db-page-icon">📊</div>
//           <div>
//             <h1>Đánh giá mô hình dự báo</h1>
//             <p>Kiểm chứng kết quả Prophet bằng Backtesting và so sánh với Seasonal Naive.</p>
//           </div>
//         </header>
//         <div className="db-content">
//           <section className="db-config">
//             <div className="db-config-heading">
//               <h3>Chọn lần dự báo đã lưu</h3>
//               <p>Chức năng này chỉ đọc kết quả từ lịch sử, không chạy lại mô hình.</p>
//             </div>
//             <div className="db-config-grid">
//               <div className="db-field">
//                 <label htmlFor="dg-search">Tìm lần dự báo</label>
//                 <input id="dg-search" className="db-select-trigger" value={query}
//                   onChange={event => setQuery(event.target.value)}
//                   placeholder="Mã lần chạy hoặc người thực hiện" />
//               </div>
//               <div className="db-field">
//                 <label htmlFor="dg-run">Lần dự báo</label>
//                 <select id="dg-run" className="db-select-trigger" value={selectedId}
//                   onChange={event => setSelectedId(event.target.value)}
//                   disabled={loadingHistory || history.length === 0}>
//                   {filteredHistory.length === 0 && <option value="">Không có kết quả</option>}
//                   {filteredHistory.map(item => (
//                     <option key={item.ma_lich_su_du_bao} value={item.ma_lich_su_du_bao}>
//                       {item.ma_lich_su_du_bao} — {fmtDateTime(item.thoi_gian_chay)}
//                     </option>
//                   ))}
//                 </select>
//               </div>
//             </div>
//           </section>

//           {error && <p className="db-warning" role="alert">{error}</p>}
//           {(loadingHistory || loadingDetail) && <p className="db-empty-text">Đang tải dữ liệu đánh giá...</p>}
//           {!loadingHistory && history.length === 0 && !error && (
//             <p className="db-empty-text">Chưa có lần dự báo nào được lưu.</p>
//           )}
//           {detail && !loadingDetail && (
//             <section className="db-results">
//               <div className="db-section-heading">
//                 <div>
//                   <h3>Kết quả đánh giá — {detail.ma_lich_su_du_bao}</h3>
//                   <p>Thời gian chạy: {fmtDateTime(detail.thoi_gian_chay)} · Kỳ dự báo: {detail.so_tuan_du_bao} tuần</p>
//                 </div>
//               </div>
//               <div className="db-run-metrics">
//                 <div><small>Sản phẩm được đánh giá</small><strong>{detail.tong_san_pham}</strong></div>
//                 <div><small>Prophet có MAE thấp hơn</small><strong>{prophetWins}/{comparisons.length || "—"}</strong></div>
//                 <div><small>Seasonal Naive có MAE thấp hơn</small><strong>{naiveWins}/{comparisons.length || "—"}</strong></div>
//               </div>
//               <div className="db-inner-card">
//                 <h4>So sánh sai số MAE theo sản phẩm</h4>
//                 <div className="db-history-table-wrap">
//                   <table className="db-history-table">
//                     <thead><tr><th>Sản phẩm</th><th>MAE Prophet</th><th>MAE Seasonal Naive</th><th>Mô hình có MAE thấp hơn</th><th>Cải thiện MAE</th></tr></thead>
//                     <tbody>
//                       {comparisons.map(item => (
//                         <tr key={item.ma_san_pham}>
//                           <td><b>{item.ma_san_pham}</b></td>
//                           <td>{fmt(item.prophet_mae)}</td>
//                           <td>{fmt(item.seasonal_naive_mae)}</td>
//                           <td>{modelLabel(item.mo_hinh_tot_hon_theo_mae)}</td>
//                           <td>{item.ty_le_cai_thien_mae == null ? "—" : `${fmt(item.ty_le_cai_thien_mae)}%`}</td>
//                         </tr>
//                       ))}
//                       {!comparisons.length && <tr><td colSpan={5}>Lần dự báo này chưa có dữ liệu so sánh mô hình.</td></tr>}
//                     </tbody>
//                   </table>
//                 </div>
//               </div>
//               <div className="db-inner-card">
//                 <h4>Chỉ số đánh giá chi tiết</h4>
//                 <div className="db-history-table-wrap">
//                   <table className="db-history-table">
//                     <thead><tr><th>Sản phẩm</th><th>Mô hình</th><th>MAE</th><th>RMSE</th><th>WAPE</th><th>sMAPE</th></tr></thead>
//                     <tbody>
//                       {detail.danh_gia_mo_hinh.map((item, index) => (
//                         <tr key={`${item.ma_san_pham}-${item.mo_hinh}-${index}`}>
//                           <td>{item.ma_san_pham}</td>
//                           <td>{modelLabel(item.mo_hinh)}</td>
//                           <td>{fmt(item.mae)}</td>
//                           <td>{fmt(item.rmse)}</td>
//                           <td>{item.wape == null ? "—" : `${fmt(item.wape)}%`}</td>
//                           <td>{fmt(item.smape)}%</td>
//                         </tr>
//                       ))}
//                       {!detail.danh_gia_mo_hinh.length && <tr><td colSpan={6}>Chưa có kết quả Backtesting cho lần chạy này.</td></tr>}
//                     </tbody>
//                   </table>
//                 </div>
//               </div>
//               {detail.ghi_chu_danh_gia && <p className="db-footer-note">{detail.ghi_chu_danh_gia}</p>}
//               <p className="db-footer-note">
//                 Các chỉ số phản ánh sai số trên dữ liệu kiểm thử lịch sử; chỉ số thấp hơn thể hiện sai số thấp hơn trong phạm vi đánh giá, không bảo đảm mô hình luôn tốt hơn trong tương lai.
//               </p>
//             </section>
//           )}
//         </div>
//       </main>
//     </div>
//   );
// }
import { useEffect, useState } from 'react';
import { layLichSuDuBao, type LichSuDuBao } from '../../services/duBaoService';
import {
  layDanhGiaTheoTuan, layDanhSachTuanQuaKhu, doiChieuLichSuDuBao,
  type KetQuaDanhGiaTuan, type TuanQuaKhu,
} from '../../services/danhGiaTuanService';

const fmt = (n: number | null | undefined) => n == null ? '—' : new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 2}).format(n);
const fmtDate = (s: string) => s.split('-').reverse().join('/');
const label = (s: string) => s === 'PROPHET' ? 'Prophet' : 'Seasonal Naive';

export default function DanhGiaMoHinhPage() {
  const [mode, setMode] = useState<'tuan' | 'lich-su'>('tuan');
  const [weeks, setWeeks] = useState<TuanQuaKhu[]>([]);
  const [selectedWeek, setSelectedWeek] = useState('');
  const [history, setHistory] = useState<LichSuDuBao[]>([]);
  const [selectedRun, setSelectedRun] = useState('');
  const [data, setData] = useState<KetQuaDanhGiaTuan | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([layDanhSachTuanQuaKhu(), layLichSuDuBao()])
      .then(([w, h]) => {
        setWeeks(w);
        setHistory(h);
        if (w.length) setSelectedWeek(w[w.length - 1].tu_ngay);
        if (h.length) setSelectedRun(h[0].ma_lich_su_du_bao);
      })
      .catch(e => setError(e instanceof Error ? e.message : 'Không tải được danh sách.'));
  }, []);

  async function run() {
    setLoading(true); setError(''); setData(null);
    try {
      if (mode === 'tuan') {
        if (!selectedWeek) throw new Error('Chưa có tuần dữ liệu để chọn.');
        setData(await layDanhGiaTheoTuan(selectedWeek, 1));
      } else {
        if (!selectedRun) throw new Error('Chưa có lịch sử dự báo để chọn.');
        setData(await doiChieuLichSuDuBao(selectedRun));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Không thể đánh giá mô hình.');
    } finally { setLoading(false); }
  }

  return <div className="db-page"><main className="db-shell">
    <header className="db-page-header"><div className="db-page-icon">📊</div><div>
      <h1>Đánh giá mô hình dự báo</h1>
      <p>Đối chiếu thực tế, Prophet và Seasonal Naive theo tuần hoặc lịch sử đã lưu.</p>
    </div></header>
    <div className="db-content">
      <section className="db-config">
        <div className="db-config-heading"><h3>Chọn nguồn đánh giá</h3></div>
        <div className="db-config-grid">
          <div className="db-field"><label htmlFor="dg-mode">Cách đánh giá</label>
            <select id="dg-mode" className="db-select-trigger" value={mode} onChange={e => {setMode(e.target.value as 'tuan' | 'lich-su'); setData(null);}}>
              <option value="tuan">Chọn tuần dữ liệu quá khứ</option>
              <option value="lich-su">Chọn lịch sử dự báo đã lưu</option>
            </select></div>
          {mode === 'tuan' ? <>
            <div className="db-field"><label htmlFor="dg-week">Tuần dữ liệu (thứ Hai – Chủ nhật)</label>
              <select id="dg-week" className="db-select-trigger" value={selectedWeek} onChange={e => { setSelectedWeek(e.target.value); setData(null); }}>
                {weeks.map(w => <option key={w.tu_ngay} value={w.tu_ngay}>Tuần {w.tuan}: {fmtDate(w.tu_ngay)} – {fmtDate(w.den_ngay)}</option>)}
              </select></div>
          </> : <div className="db-field"><label htmlFor="dg-history">Lần dự báo đã lưu</label>
            <select id="dg-history" className="db-select-trigger" value={selectedRun} onChange={e => { setSelectedRun(e.target.value); setData(null); }}>
              {history.map(h => <option key={h.ma_lich_su_du_bao} value={h.ma_lich_su_du_bao}>{h.ma_lich_su_du_bao} — {new Date(h.thoi_gian_chay).toLocaleString('vi-VN')}</option>)}
            </select></div>}
        </div>
        <div style={{ display: 'flex', justifyContent: 'center', marginTop: 16 }}>
          <button type="button" onClick={run} disabled={loading}
            style={{ minWidth: 150, padding: '10px 32px', borderRadius: 8,
              border: 'none', background: '#2563eb', color: '#fff',
              fontWeight: 600, cursor: loading ? 'wait' : 'pointer',
              opacity: loading ? 0.75 : 1 }}>
            {loading ? 'Đang đánh giá...' : 'Xem'}
          </button>
        </div>
        {loading && <div role="status" aria-live="polite" style={{ marginTop: 14 }}>
          <div style={{ height: 8, background: '#e2e8f0', borderRadius: 999,
            overflow: 'hidden' }}>
            <div className="dg-progress-bar" />
          </div>
          <p style={{ textAlign: 'center', marginTop: 8, color: '#64748b', fontSize: 13 }}>
            Đang xử lý dữ liệu và tính toán kết quả đánh giá, vui lòng chờ...
          </p>
        </div>}
        <style>{`@keyframes dg-progress-move {
          0% { transform: translateX(-100%); }
          100% { transform: translateX(350%); }
        }
        .dg-progress-bar {
          width: 28%; height: 100%; border-radius: 999px;
          background: #2563eb;
          animation: dg-progress-move 1.5s ease-in-out infinite;
        }`}</style>
      </section>
      {error && <p className="db-warning" role="alert">{error}</p>}
      {data && <section className="db-results">
        <div className="db-section-heading"><div><h3>Kết quả đánh giá</h3>
          <p>Huấn luyện đến {fmtDate(data.ngay_ket_thuc_huan_luyen)}</p></div></div>
        <div className="db-inner-card"><h4>Số lượng thực tế và dự báo theo tuần</h4>
          <div className="db-history-table-wrap"><table className="db-history-table">
            <thead><tr><th>Tuần</th><th>Sản phẩm</th><th>Thực tế</th><th>Prophet</th><th>Seasonal Naive</th><th>Lệch Prophet</th><th>Lệch Naive</th></tr></thead>
            <tbody>{data.chi_tiet.map(r => <tr key={`${r.ma_san_pham}-${r.tu_ngay}`}>
              <td>{fmtDate(r.tu_ngay)} – {fmtDate(r.den_ngay)}</td>
              <td>{r.ma_san_pham} — {r.ten_san_pham}</td>
              <td>{fmt(r.thuc_te)}</td><td>{fmt(r.prophet)}</td><td>{fmt(r.seasonal_naive)}</td>
              <td>{fmt(r.sai_lech_prophet)}</td><td>{fmt(r.sai_lech_seasonal_naive)}</td>
            </tr>)}</tbody></table></div></div>
        <div className="db-inner-card"><h4>MAE, RMSE, WAPE, sMAPE</h4>
          <div className="db-history-table-wrap"><table className="db-history-table">
            <thead><tr><th>Sản phẩm</th><th>Mô hình</th><th>Số điểm</th><th>MAE</th><th>RMSE</th><th>WAPE</th><th>sMAPE</th></tr></thead>
            <tbody>{data.chi_so.map(r => <tr key={`${r.ma_san_pham}-${r.mo_hinh}`}>
              <td>{r.ma_san_pham} — {r.ten_san_pham}</td><td>{label(r.mo_hinh)}</td>
              <td>{r.so_diem_danh_gia}</td><td>{fmt(r.mae)}</td><td>{fmt(r.rmse)}</td>
              <td>{r.wape == null ? '—' : `${fmt(r.wape)}%`}</td><td>{fmt(r.smape)}%</td>
            </tr>)}</tbody></table></div></div>
        <p className="db-footer-note">{data.ghi_chu}</p>
        {data.canh_bao.map((w,i) => <p key={i} className="db-warning">{w}</p>)}
      </section>}
    </div>
  </main></div>;
}
