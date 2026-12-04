// import { useEffect, useState } from 'react';
// import { layLichSuDuBao, type LichSuDuBao } from '../../services/duBaoService';
// import {
//   layDanhGiaTheoTuan, layDanhSachTuanQuaKhu, doiChieuLichSuDuBao,
//   type KetQuaDanhGiaTuan, type TuanQuaKhu,
// } from '../../services/danhGiaTuanService';

// const fmt = (n: number | null | undefined) => n == null ? '—' : new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 2}).format(n);
// const fmtDate = (s: string) => s.split('-').reverse().join('/');
// const label = (s: string) => s === 'PROPHET' ? 'Prophet' : 'Seasonal Naive';

// export default function DanhGiaMoHinhPage() {
//   const [mode, setMode] = useState<'tuan' | 'lich-su'>('tuan');
//   const [weeks, setWeeks] = useState<TuanQuaKhu[]>([]);
//   const [selectedWeek, setSelectedWeek] = useState('');
//   const [history, setHistory] = useState<LichSuDuBao[]>([]);
//   const [selectedRun, setSelectedRun] = useState('');
//   const [data, setData] = useState<KetQuaDanhGiaTuan | null>(null);
//   const [loading, setLoading] = useState(false);
//   const [error, setError] = useState('');

//   useEffect(() => {
//     Promise.all([layDanhSachTuanQuaKhu(), layLichSuDuBao()])
//       .then(([w, h]) => {
//         setWeeks(w);
//         setHistory(h);
//         if (w.length) setSelectedWeek(w[w.length - 1].tu_ngay);
//         if (h.length) setSelectedRun(h[0].ma_lich_su_du_bao);
//       })
//       .catch(e => setError(e instanceof Error ? e.message : 'Không tải được danh sách.'));
//   }, []);

//   async function run() {
//     setLoading(true); setError(''); setData(null);
//     try {
//       if (mode === 'tuan') {
//         if (!selectedWeek) throw new Error('Chưa có tuần dữ liệu để chọn.');
//         setData(await layDanhGiaTheoTuan(selectedWeek, 1));
//       } else {
//         if (!selectedRun) throw new Error('Chưa có lịch sử dự báo để chọn.');
//         setData(await doiChieuLichSuDuBao(selectedRun));
//       }
//     } catch (e) {
//       setError(e instanceof Error ? e.message : 'Không thể đánh giá mô hình.');
//     } finally { setLoading(false); }
//   }

//   return <div className="db-page"><main className="db-shell">
//     <header className="db-page-header"><div className="db-page-icon">📊</div><div>
//       <h1>Đánh giá mô hình dự báo</h1>
//       <p>Đối chiếu thực tế, Prophet và Seasonal Naive theo tuần hoặc lịch sử đã lưu.</p>
//     </div></header>
//     <div className="db-content">
//       <section className="db-config">
//         <div className="db-config-heading"><h3>Chọn nguồn đánh giá</h3></div>
//         <div className="db-config-grid">
//           <div className="db-field"><label htmlFor="dg-mode">Cách đánh giá</label>
//             <select id="dg-mode" className="db-select-trigger" value={mode} onChange={e => {setMode(e.target.value as 'tuan' | 'lich-su'); setData(null);}}>
//               <option value="tuan">Chọn tuần dữ liệu quá khứ</option>
//               <option value="lich-su">Chọn lịch sử dự báo đã lưu</option>
//             </select></div>
//           {mode === 'tuan' ? <>
//             <div className="db-field"><label htmlFor="dg-week">Tuần dữ liệu (thứ Hai – Chủ nhật)</label>
//               <select id="dg-week" className="db-select-trigger" value={selectedWeek} onChange={e => { setSelectedWeek(e.target.value); setData(null); }}>
//                 {weeks.map(w => <option key={w.tu_ngay} value={w.tu_ngay}>Tuần {w.tuan}: {fmtDate(w.tu_ngay)} – {fmtDate(w.den_ngay)}</option>)}
//               </select></div>
//           </> : <div className="db-field"><label htmlFor="dg-history">Lần dự báo đã lưu</label>
//             <select id="dg-history" className="db-select-trigger" value={selectedRun} onChange={e => { setSelectedRun(e.target.value); setData(null); }}>
//               {history.map(h => <option key={h.ma_lich_su_du_bao} value={h.ma_lich_su_du_bao}>{h.ma_lich_su_du_bao} — {new Date(h.thoi_gian_chay).toLocaleString('vi-VN')}</option>)}
//             </select></div>}
//         </div>
//         <div style={{ display: 'flex', justifyContent: 'center', marginTop: 16 }}>
//           <button type="button" onClick={run} disabled={loading}
//             style={{ minWidth: 150, padding: '10px 32px', borderRadius: 8,
//               border: 'none', background: '#2563eb', color: '#fff',
//               fontWeight: 600, cursor: loading ? 'wait' : 'pointer',
//               opacity: loading ? 0.75 : 1 }}>
//             {loading ? 'Đang đánh giá...' : 'Xem'}
//           </button>
//         </div>
//         {loading && <div role="status" aria-live="polite" style={{ marginTop: 14 }}>
//           <div style={{ height: 8, background: '#e2e8f0', borderRadius: 999,
//             overflow: 'hidden' }}>
//             <div className="dg-progress-bar" />
//           </div>
//           <p style={{ textAlign: 'center', marginTop: 8, color: '#64748b', fontSize: 13 }}>
//             Đang xử lý dữ liệu và tính toán kết quả đánh giá, vui lòng chờ...
//           </p>
//         </div>}
//         <style>{`@keyframes dg-progress-move {
//           0% { transform: translateX(-100%); }
//           100% { transform: translateX(350%); }
//         }
//         .dg-progress-bar {
//           width: 28%; height: 100%; border-radius: 999px;
//           background: #2563eb;
//           animation: dg-progress-move 1.5s ease-in-out infinite;
//         }`}</style>
//       </section>
//       {error && <p className="db-warning" role="alert">{error}</p>}
//       {data && <section className="db-results">
//         <div className="db-section-heading"><div><h3>Kết quả đánh giá</h3>
//           <p>Huấn luyện đến {fmtDate(data.ngay_ket_thuc_huan_luyen)}</p></div></div>
//         <div className="db-inner-card"><h4>Số lượng thực tế và dự báo theo tuần</h4>
//           <div className="db-history-table-wrap"><table className="db-history-table">
//             <thead><tr><th>Tuần</th><th>Sản phẩm</th><th>Thực tế</th><th>Prophet</th><th>Seasonal Naive</th><th>Lệch Prophet</th><th>Lệch Naive</th></tr></thead>
//             <tbody>{data.chi_tiet.map(r => <tr key={`${r.ma_san_pham}-${r.tu_ngay}`}>
//               <td>{fmtDate(r.tu_ngay)} – {fmtDate(r.den_ngay)}</td>
//               <td>{r.ma_san_pham} — {r.ten_san_pham}</td>
//               <td>{fmt(r.thuc_te)}</td><td>{fmt(r.prophet)}</td><td>{fmt(r.seasonal_naive)}</td>
//               <td>{fmt(r.sai_lech_prophet)}</td><td>{fmt(r.sai_lech_seasonal_naive)}</td>
//             </tr>)}</tbody></table></div></div>
//         <div className="db-inner-card"><h4>MAE, RMSE, WAPE, sMAPE</h4>
//           <div className="db-history-table-wrap"><table className="db-history-table">
//             <thead><tr><th>Sản phẩm</th><th>Mô hình</th><th>Số điểm</th><th>MAE</th><th>RMSE</th><th>WAPE</th><th>sMAPE</th></tr></thead>
//             <tbody>{data.chi_so.map(r => <tr key={`${r.ma_san_pham}-${r.mo_hinh}`}>
//               <td>{r.ma_san_pham} — {r.ten_san_pham}</td><td>{label(r.mo_hinh)}</td>
//               <td>{r.so_diem_danh_gia}</td><td>{fmt(r.mae)}</td><td>{fmt(r.rmse)}</td>
//               <td>{r.wape == null ? '—' : `${fmt(r.wape)}%`}</td><td>{fmt(r.smape)}%</td>
//             </tr>)}</tbody></table></div></div>
//         <p className="db-footer-note">{data.ghi_chu}</p>
//         {data.canh_bao.map((w,i) => <p key={i} className="db-warning">{w}</p>)}
//       </section>}
//     </div>
//   </main></div>;
// }

//// D:\KLTN_final1\KLTN\frontend\src\pages\du-bao\DanhGiaMoHinhPage.tsx
import {useEffect,useState} from 'react';
import {layLichSuDuBao,type LichSuDuBao} from '../../services/duBaoService';
import {layDanhGiaTheoTuan,layDanhSachTuanQuaKhu,doiChieuLichSuDuBao,type KetQuaDanhGiaTuan,type TuanQuaKhu} from '../../services/danhGiaTuanService';
const fmt=(n:number|null|undefined)=>n==null?'—':new Intl.NumberFormat('vi-VN',{maximumFractionDigits:2}).format(n);
const fmtDate=(s:string)=>s.split('-').reverse().join('/');
export default function DanhGiaMoHinhPage(){
 const [mode,setMode]=useState<'tuan'|'lich-su'>('tuan');
 const [weeks,setWeeks]=useState<TuanQuaKhu[]>([]),[history,setHistory]=useState<LichSuDuBao[]>([]);
 const [selectedWeek,setSelectedWeek]=useState(''),[selectedRun,setSelectedRun]=useState('');
 const [data,setData]=useState<KetQuaDanhGiaTuan|null>(null),[loading,setLoading]=useState(false),[error,setError]=useState('');
 useEffect(()=>{let active=true;Promise.all([layDanhSachTuanQuaKhu(),layLichSuDuBao()]).then(([w,h])=>{if(active){setWeeks(w);setHistory(h);setSelectedWeek(w[w.length-1]?.tu_ngay??'');setSelectedRun(h[0]?.ma_lich_su_du_bao??'');}}).catch(e=>{if(active)setError(e instanceof Error?e.message:'Không tải được danh sách.');});return()=>{active=false;};},[]);
 async function run(){setLoading(true);setData(null);setError('');try{setData(mode==='tuan'?await layDanhGiaTheoTuan(selectedWeek,1):await doiChieuLichSuDuBao(selectedRun));}catch(e){setError(e instanceof Error?e.message:'Không thể đánh giá mô hình.');}finally{setLoading(false);}}
 return <div className="db-page"><main className="db-shell"><header className="db-page-header"><div className="db-page-icon">📊</div><div><h1>Đánh giá mô hình dự báo</h1><p>Đối chiếu kết quả Prophet với số lượng thực tế theo tuần.</p></div></header><div className="db-content"><section className="db-config"><div className="db-config-heading"><h3>Chọn nguồn đánh giá</h3></div><div className="db-config-grid"><div className="db-field"><label htmlFor="dg-mode">Cách đánh giá</label><select id="dg-mode" className="db-select-trigger" disabled={loading} value={mode} onChange={e=>{setMode(e.target.value as 'tuan'|'lich-su');setData(null);}}><option value="tuan">Chọn tuần dữ liệu quá khứ</option><option value="lich-su">Chọn lịch sử dự báo đã lưu</option></select></div>{mode==='tuan'?<div className="db-field"><label htmlFor="dg-week">Tuần dữ liệu</label><select id="dg-week" className="db-select-trigger" disabled={loading} value={selectedWeek} onChange={e=>{setSelectedWeek(e.target.value);setData(null);}}>{weeks.map(w=><option key={w.tu_ngay} value={w.tu_ngay}>Tuần {w.tuan}: {fmtDate(w.tu_ngay)} – {fmtDate(w.den_ngay)}</option>)}</select></div>:<div className="db-field"><label htmlFor="dg-history">Lần dự báo đã lưu</label><select id="dg-history" className="db-select-trigger" disabled={loading} value={selectedRun} onChange={e=>{setSelectedRun(e.target.value);setData(null);}}>{history.map(h=><option key={h.ma_lich_su_du_bao} value={h.ma_lich_su_du_bao}>{h.ma_lich_su_du_bao} — {new Date(h.thoi_gian_chay).toLocaleString('vi-VN')}</option>)}</select></div>}</div><div className="db-config-footer"><span>Đánh giá bằng MAE, RMSE, WAPE và sMAPE.</span><button type="button" className="db-primary-button" disabled={loading||!(mode==='tuan'?selectedWeek:selectedRun)} onClick={()=>void run()}>{loading?'Đang đánh giá...':'Xem'}</button></div>{loading&&<div className="db-progress-track" role="status" aria-label="Đang xử lý"><div className="db-progress-indeterminate"/></div>}</section>{error&&<p className="db-error" role="alert">{error}</p>}{data&&<section className="db-results"><div className="db-section-heading"><div><h3>Kết quả đánh giá</h3><p>Huấn luyện đến {fmtDate(data.ngay_ket_thuc_huan_luyen)}</p></div></div><div className="db-inner-card"><h4>Số lượng thực tế và dự báo theo tuần (gói)</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Tuần</th><th>Sản phẩm</th><th>Thực tế</th><th>Prophet</th><th>Chênh lệch</th></tr></thead><tbody>{data.chi_tiet.map(r=><tr key={`${r.ma_san_pham}-${r.tu_ngay}`}><td>{fmtDate(r.tu_ngay)} – {fmtDate(r.den_ngay)}</td><td>{r.ma_san_pham} — {r.ten_san_pham}</td><td>{fmt(r.thuc_te)}</td><td>{fmt(r.prophet)}</td><td>{fmt(r.sai_lech_prophet)}</td></tr>)}</tbody></table></div></div><div className="db-inner-card db-overview-title"><h4>Chỉ số đánh giá Prophet</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Số điểm</th><th>MAE</th><th>RMSE</th><th>WAPE</th><th>sMAPE</th></tr></thead><tbody>{data.chi_so.map(r=><tr key={r.ma_san_pham}><td>{r.ma_san_pham} — {r.ten_san_pham}</td><td>{r.so_diem_danh_gia}</td><td>{fmt(r.mae)}</td><td>{fmt(r.rmse)}</td><td>{r.wape==null?'—':fmt(r.wape)+'%'}</td><td>{fmt(r.smape)}%</td></tr>)}</tbody></table></div></div><p className="db-footer-note">{data.ghi_chu}</p>{data.canh_bao.map((w,i)=><p key={i} className="db-warning">{w}</p>)}</section>}</div></main></div>;
}
