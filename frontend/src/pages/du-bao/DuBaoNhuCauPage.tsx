// ///D:\KLTN_final1\KLTN\frontend\src\pages\du-bao\DuBaoNhuCauPage.tsx
// import {
//   Fragment,
//   useEffect,
//   useMemo,
//   useRef,
//   useState,
// } from "react";
// import SharedDataTable from "../../components/common/SharedDataTable";
// import {
//   chayDuBaoTheoYeuCau,
//   layChiTietDuBao,
//   layLichSuDuBao,
//   laySanPhamDuBao,
//   type ChiTietDuBao,
//   type DuBaoResponse,
//   type LichSuDuBao,
//   type SanPhamDuBao,
//   type SoTuanDuBao,
// } from "../../services/duBaoService";

// // import { getMe } from "../../services/authService";
// import { useAuth } from "../../auth/AuthContext";
// import { navigate } from "../../routes/navigation";

// // import "../../../public/DuBaoNhuCau.css";
// type Props = {
//   tenSanPham?: Record<string, string>;
//   mode?: Tab;
// };
// type Tab = "du-bao" | "lich-su";
// const SO_TUAN: SoTuanDuBao[] = Array.from({length: 52}, (_, i) => i + 1);
// /* ---------- định dạng ---------- */
// const nf = new Intl.NumberFormat("vi-VN", {
//   maximumFractionDigits: 2,
// });
// function fmt(value: number | null | undefined): string {
//   return value == null || !Number.isFinite(value)
//     ? "—"
//     : nf.format(value);
// }
// function fmtDate(value?: string | null): string {
//   if (!value) return "—";
//   const [year, month, day] = value.slice(0, 10).split("-");
//   return `${day}/${month}/${year}`;
// }
// function shortDate(value: string): string {
//   const [, month, day] = value.slice(0, 10).split("-");
//   return `${day}/${month}`;
// }
// function dateTime(value: string): string {
//   const parsed = new Date(value);
//   if (Number.isNaN(parsed.getTime())) {
//     return value;
//   }
//   return new Intl.DateTimeFormat("vi-VN", {
//     dateStyle: "short",
//     timeStyle: "short",
//     timeZone: "Asia/Ho_Chi_Minh",
//   }).format(parsed);
// }
// function addDays(value: string, days: number): string {
//   const parsed = new Date(`${value}T00:00:00Z`);
//   parsed.setUTCDate(parsed.getUTCDate() + days);
//   return parsed.toISOString().slice(0, 10);
// }
// // Thứ Hai tuần kế tiếp (giờ Việt Nam) — khớp logic backend.
// function nextMonday(): string {
//   const parts = new Intl.DateTimeFormat("en-CA", {
//     timeZone: "Asia/Ho_Chi_Minh",
//     year: "numeric",
//     month: "2-digit",
//     day: "2-digit",
//   }).formatToParts(new Date());
//   const part = (type: string) => parts.find(p => p.type === type)?.value;
//   const today = `${part("year")}-${part("month")}-${part("day")}`;
//   const date = new Date(`${today}T00:00:00Z`);
//   const weekday = date.getUTCDay();
//   const daysToMonday = ((8 - weekday) % 7) || 7;
//   return addDays(today, daysToMonday);
// }
// /* ---------- icon (SVG nội tuyến, không cần thư viện) ---------- */
// const ICON = {
//   chart: "M3 3v18h18 M7 15l4-5 3 3 5-6",
//   bolt: "M13 2 4 14h7l-1 8 9-12h-7z",
//   clock: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 7v5l3 2",
//   down: "m6 9 6 6 6-6",
//   right: "m9 18 6-6-6-6",
//   left: "m15 18-6-6 6-6",
//   check: "m5 12 5 5 9-10",
//   search: "M4 11a7 7 0 1 0 14 0a7 7 0 1 0-14 0 M20 20l-3.5-3.5",
//   calendar: "M4 6h16v14H4z M4 10h16 M8 3v4 M16 3v4",
//   minus: "M6 12h12",
// } as const;
// function Icon({
//   name,
//   size = 16,
// }: {
//   name: keyof typeof ICON;
//   size?: number;
// }) {
//   return (
//     <svg
//       width={size}
//       height={size}
//       viewBox="0 0 24 24"
//       fill="none"
//       stroke="currentColor"
//       strokeWidth={2}
//       strokeLinecap="round"
//       strokeLinejoin="round"
//       aria-hidden="true"
//     >
//       <path d={ICON[name]} />
//     </svg>
//   );
// }
// function ExplanationChart({points, date, zero = false}: {points: {date:string;value:number;actual?:number}[]; date:string; zero?:boolean}) {
//   if (!points.length) return null;
//   const values = points.flatMap(p=>p.actual===undefined?[p.value]:[p.value,p.actual]);
//   const lo = Math.min(...values, ...(zero?[0]:[]));
//   const hi = Math.max(...values, ...(zero?[0]:[]));
//   const range = Math.max(1,hi-lo);
//   const yTicks = zero ? [...new Set([lo,0,hi])].sort((a,b)=>a-b) : [lo,(lo+hi)/2,hi];
//   const xx = (i:number)=>56+i*610/Math.max(1,points.length-1);
//   const yy = (v:number)=>22+(hi-v)*150/range;
//   const selected=points.findIndex(p=>p.date===date);
//   const ticks=[0,Math.floor((points.length-1)/2),points.length-1];
//   return <div className="db-explain-chart"><svg viewBox="0 0 690 210" role="img" aria-label={zero?'Biểu đồ ảnh hưởng mùa vụ':'Biểu đồ xu hướng và nhu cầu lịch sử'}>
//     {yTicks.map((v,i)=><g key={i}><line x1="56" x2="666" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="49" y={yy(v)+4} textAnchor="end">{Math.round(v)}</text></g>)}
//     {zero && <line x1="56" x2="666" y1={yy(0)} y2={yy(0)} stroke="#64748b" strokeDasharray="5 4"/>}
//     <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={points.map((p,i)=>`${xx(i)},${yy(p.value)}`).join(' ')}/>
//     {points.map((p,i)=>p.actual!==undefined?<circle key={i} cx={xx(i)} cy={yy(p.actual)} r="3" fill="#94a3b8"><title>{fmtDate(p.date)}: {fmt(p.actual)} gói thực tế</title></circle>:null)}
//     {selected>=0&&<g><line x1={xx(selected)} x2={xx(selected)} y1="15" y2="178" stroke="#2563eb" strokeDasharray="4 4"/><circle cx={xx(selected)} cy={yy(points[selected].value)} r="5" fill="#2563eb"><title>{fmtDate(date)}: {fmt(points[selected].value)} gói</title></circle></g>}
//     {[...new Set(ticks)].map(i=><text key={i} x={xx(i)} y="197" textAnchor="middle">{shortDate(points[i].date)}</text>)}
//   </svg><p>{zero?'Đường xanh: số gói tăng hoặc giảm do mùa vụ. Đường đứt ngang: không tác động.':'Đường xanh: xu hướng Prophet. Chấm xám: nhu cầu thực tế trong lịch sử.'} {selected>=0?'Đường đứng đánh dấu tuần đang xem.':''}</p></div>;
// }
// function ForecastExplanation({d}: {d: ChiTietDuBao}) {
//   const x=d.giai_thich;
//   const decimal=(n:number, digits=2)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(Object.is(n,-0)?0:n);
//   const rounded=(n:number)=>Math.sign(n)*Math.floor(Math.abs(n)+0.5);
//   const signed=(n:number)=>{const v=rounded(n);return (v>0?'+':'')+decimal(v,0)};
//   const precise=(n:number)=>decimal(n,6);
//   if(!x) return <div className="db-explain-old">Lần dự báo này chưa lưu thông tin giải thích. Chạy dự báo mới để xem cách tính.</div>;
//   const totalMagnitude=Math.max(1,Math.abs(x.trend)+Math.abs(x.season)+Math.abs(x.holiday));
//   const percent=x.interval.width*100;
//   const active=x.holidays.filter(h=>h.indicator!==0);
//   const tail=(100-percent)/2;
//   return <details className="db-explain"><summary><span>ⓘ Giải thích kết quả dự báo</span><Icon name="down"/></summary>
//   <div className="db-explain-body">
//     <div className="db-explain-intro"><h3>Kết quả này được tính như thế nào?</h3><p>Tuần {fmtDate(d.tu_ngay)} – {fmtDate(d.den_ngay)}. Prophet học từ dữ liệu lịch sử của chính sản phẩm này. Các số gói tóm tắt được làm tròn. Hệ thống lấy các thành phần trực tiếp từ Prophet.</p></div>
//     {(x.explanation_version??0)<2&&<p className="db-explain-note">Kết quả lịch sử theo cấu hình cũ. Chạy dự báo mới để có biểu đồ và cách gộp ngày lễ theo năm.</p>}
//     {([{kind:'trend',name:'Xu hướng',value:x.trend,desc:'Mức nhu cầu theo hướng tăng hoặc giảm dài hạn.'},{kind:'season',name:'Mùa vụ',value:x.season,desc:x.seasonal.length?'Phần nhu cầu tăng hoặc giảm theo quy luật lặp lại.':'Mùa vụ chưa được bật trong lần huấn luyện này.'},{kind:'holiday',name:'Ảnh hưởng ngày lễ',value:x.holiday,desc:active.length?'Mức ảnh hưởng đã học của dịp lễ trong tuần.':'Không có hiệu ứng ngày lễ áp dụng trong tuần này.'}]).map(part=><div key={part.kind} className="db-explain-part">
//       <div className="db-explain-line"><b>{part.name}</b><strong>{part.kind==='trend'?decimal(rounded(part.value),0):signed(part.value)} gói</strong></div>
//       <p className="db-explain-note">{part.desc}</p>
//       <details className="db-explain-detail"><summary><span className="db-explain-track"><span className={'db-explain-fill '+part.kind+(part.value<0?' negative':'')} style={{width:`${Math.abs(part.value)/totalMagnitude*100}%`}}/></span><span className="db-explain-button">Xem <Icon name="down" size={15}/></span></summary>
//       <div className="db-explain-panel">
//       {part.kind==='trend'&&<><h4>Xu hướng được tính từ đâu?</h4><p>Prophet tìm đường xu hướng phù hợp với lịch sử bằng hàm fit(). Đường này có thể đổi tốc độ ở các điểm thay đổi xu hướng. Đến tuần dự báo, mô hình tiếp tục đoạn đường đã học.</p>
//       {x.trend_chart?.length?<ExplanationChart points={x.trend_chart} date={d.tu_ngay}/>:<p>Lần dự báo này chưa lưu biểu đồ xu hướng.</p>}
//       <p>Nguồn kết quả: giá trị xu hướng (trend) do Prophet trả về tại tuần {fmtDate(d.tu_ngay)}. Mô hình tự ước lượng tốc độ và các điểm thay đổi từ toàn bộ lịch sử, không lấy trung bình đơn giản.</p>
//       {x.previous_trend&&<div className="db-explain-evidence"><h4>Vì sao ra số xu hướng này?</h4><div className="db-explain-facts"><div><small>Xu hướng tuần trước ({fmtDate(x.previous_trend.date)})</small><b>{decimal(x.previous_trend.value,4)} gói</b></div><div><small>Mức thay đổi trong 7 ngày</small><b>{x.previous_trend.change>0?'+':''}{decimal(x.previous_trend.change,4)} gói</b></div><div><small>Xu hướng tuần đang xem (chưa làm tròn)</small><b>{decimal(x.trend,4)} gói</b></div></div><div className="db-formula">{decimal(x.previous_trend.value,4)} + ({decimal(x.previous_trend.change,4)}) ≈ {decimal(x.trend,4)} gói</div><p>{rounded(x.previous_trend.value)===rounded(x.trend)?'Hai tuần có cùng số gói sau khi làm tròn. ':''}Mức thay đổi là hiệu giữa hai giá trị xu hướng do Prophet tính, không phải một hệ số tự đặt. Prophet học đường xu hướng từ toàn bộ lịch sử, đồng thời với mùa vụ và ngày lễ.</p></div>}
//       <div className="db-component-result"><span>Nhu cầu theo xu hướng</span><strong>{signed(x.trend)} gói</strong></div></>}
//       {part.kind==='season'&&<><h4>Mùa vụ ảnh hưởng bao nhiêu gói?</h4><p>Prophet học những biến động lặp lại trong lịch sử. Đường biểu đồ trên 0 nghĩa là tăng thêm nhu cầu so với xu hướng; dưới 0 nghĩa là giảm đi.</p>
//       {!x.seasonal.length?<p>Mùa vụ không được kích hoạt trong lần chạy này, nên ảnh hưởng bằng 0.</p>:<>{x.season_chart?.length?<ExplanationChart points={x.season_chart} date={d.tu_ngay} zero/>:<p>Lần dự báo này chưa lưu biểu đồ mùa vụ.</p>}<p>{x.seasonal.map(s=>`${['yearly','nam'].includes(s.name)?'Mùa vụ năm':s.name}: chu kỳ ${decimal(s.period)} ngày`).join('; ')}. Prophet sử dụng các sóng sin và cos để học đường biến động này. Mỗi tuần có một vị trí trên đường cong; giá trị tại tuần đó là mức tăng hoặc giảm được mô hình tính sẵn.</p></>}
//       <div className="db-component-result"><span>Ảnh hưởng mùa vụ tại tuần dự báo</span><strong>{signed(x.season)} gói</strong></div></>}
//       {part.kind==='holiday'&&<><h4>Ngày lễ làm nhu cầu thay đổi như thế nào?</h4><p>Prophet đối chiếu những tuần có lễ trong lịch sử với xu hướng và mùa vụ. Mức ảnh hưởng được học cùng các thành phần khác, không nhất thiết bằng đúng chênh lệch của một tuần.</p>
//       {active.length===0?<p>Không có hiệu ứng lễ áp dụng. Vì vậy h(t) = 0 gói.</p>:active.map((h,i)=><section key={i} className="db-holiday-active"><div className="db-explain-line"><b>{h.name}</b><strong>{signed(h.contribution)} gói</strong></div>{h.observations?.length?<div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Tuần lễ trong lịch sử</th><th>Thực tế</th><th>Xu hướng + mùa vụ</th><th>Chênh lệch</th><th>Ảnh hưởng tất cả lễ</th><th>Mô hình ước lượng</th><th>Sai lệch còn lại</th></tr></thead><tbody>{h.observations.map((o,j)=><tr key={j}><td>{fmtDate(o.date)}</td><td>{decimal(o.actual)}</td><td>{decimal(o.baseline)}</td><td>{decimal(o.difference)}</td><td>{o.holiday_total==null?"—":decimal(o.holiday_total)}</td><td>{o.fitted==null?"—":decimal(o.fitted)}</td><td>{o.residual==null?"—":decimal(o.residual)}</td></tr>)}</tbody></table></div>:<p>{h.observations?'Chưa có tuần lễ cùng tên trong tập huấn luyện.':'Lần chạy cũ chưa lưu dữ liệu so sánh ngày lễ.'}</p>}<p>Mức ảnh hưởng đã học: {signed(h.coefficient)} gói. Ngày lễ này có hiệu ứng áp dụng trong tuần. Prophet học ảnh hưởng lễ cùng xu hướng và mùa vụ, có ràng buộc hạn chế quá khớp. Chênh lệch lịch sử = ảnh hưởng tất cả lễ + sai lệch còn lại; không nhất thiết bằng ảnh hưởng riêng của lễ này.</p></section>)}
//       <div className="db-component-result"><span>Tổng ảnh hưởng ngày lễ trong tuần</span><strong>{signed(x.holiday)} gói</strong></div></>}
//       </div></details></div>)}
//     <div className="db-explain-total"><h4>Cách ra số lượng dự báo</h4><div className="db-formula">ŷ(t) = g(t) + s(t) + h(t)</div><p className="db-formula-legend">g(t): xu hướng · s(t): mùa vụ · h(t): ngày lễ</p><div className="db-formula">{decimal(x.trend,2)} + ({decimal(x.season,2)}) + ({decimal(x.holiday,2)}) ≈ {decimal(x.raw,2)} gói</div><div className="db-explain-line"><b>Số lượng dự báo sau làm tròn</b><strong className="db-blue-value">{fmt(d.so_luong_du_bao)} gói</strong></div><p>Hệ thống cộng số gốc rồi giới hạn không âm và làm tròn: phần lẻ dưới 0,5 làm tròn xuống, từ 0,5 làm tròn lên. Phép tính trên hiển thị gần đúng đến 2 chữ số thập phân; số gói chính thức được tính từ giá trị gốc.</p></div>
//     <div className="db-explain-range"><h4>Khoảng dự báo {decimal(percent)}%</h4><div className="db-explain-interval"><div><b>{fmt(d.can_duoi)}</b><small>Cận dưới</small></div><div><b className="db-blue-value">{fmt(d.so_luong_du_bao)}</b><small>Dự báo</small></div><div><b>{fmt(d.can_tren)}</b><small>Cận trên</small></div></div>
//     <details className="db-technical"><summary>Xem cách tính hai cận <Icon name="down"/></summary><p>Prophet mô phỏng {fmt(x.interval.count)} mức nhu cầu dựa trên sai lệch lịch sử và khả năng thay đổi xu hướng, rồi sắp xếp từ thấp đến cao.</p><div className="db-explain-evidence"><h4>Các mẫu nhu cầu từ đâu mà có?</h4><p>Trong khi huấn luyện, Prophet ước lượng độ biến động ngẫu nhiên từ phần nhu cầu lịch sử mà mô hình chưa giải thích được. Khi dự báo, thư viện sinh biến động ngẫu nhiên theo phân bố chuẩn có trung tâm 0, đồng thời mô phỏng các thay đổi xu hướng trong tương lai.</p><div className="db-explain-facts"><div><small>Dự báo gốc</small><b>{decimal(x.raw,4)} gói</b></div><div><small>Độ lệch chuẩn của phần sai số đã học</small><b>{decimal(x.interval.sigma_g,4)} gói</b></div><div><small>Số mẫu thực tế</small><b>{fmt(x.interval.count)}</b></div></div><p>Độ lệch chuẩn không phải mức tăng giảm cố định hoặc sai số tối đa. Mỗi mẫu kết hợp xu hướng mô phỏng, mùa vụ, ngày lễ và biến động ngẫu nhiên. Hệ thống lấy mẫu bằng predictive_samples() của Prophet.</p>{x.interval.sample_excerpt?.length?<><h4>Một số mẫu thực tế sau khi sắp xếp</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Vị trí mẫu</th><th>Xu hướng mô phỏng</th><th>Mùa vụ</th><th>Ngày lễ</th><th>Biến động ngẫu nhiên</th><th>Nhu cầu mô phỏng (gói)</th></tr></thead><tbody>{x.interval.sample_excerpt.map(m=><tr key={m.rank} className={x.interval.quantiles.some(q=>q.left_rank===m.rank||q.right_rank===m.rank)?'db-sample-boundary':''}><td>{fmt(m.rank)}</td><td>{m.simulated_trend==null?"—":decimal(m.simulated_trend,4)}</td><td>{decimal(x.season,4)}</td><td>{decimal(x.holiday,4)}</td><td>{m.noise==null?"—":decimal(m.noise,4)}</td><td>{decimal(m.value,4)}</td></tr>)}</tbody></table></div><p>Trong cấu hình mô hình cộng hiện tại, mỗi hàng bằng xu hướng mô phỏng + mùa vụ + ngày lễ + biến động ngẫu nhiên. Phần biến động được suy ra bằng cách trừ ba thành phần khỏi mẫu nhu cầu gốc. Chỉ hiển thị một số mẫu đại diện và các mẫu dùng xác định hai cận. Tất cả lấy từ cùng tập mẫu của lần dự báo, không sinh lại mẫu để giải thích.</p></>:<p>Lần chạy cũ chưa lưu danh sách mẫu trích xuất; chạy dự báo mới để xem.</p>}</div><div className="db-range-strip"><span style={{flex:tail}}>{decimal(tail)}%</span><b style={{flex:percent}}>{decimal(percent)}% ở giữa</b><span style={{flex:tail}}>{decimal(tail)}%</span></div><p>Hai mốc bao quanh {decimal(percent)}% kết quả ở giữa: khoảng {decimal(tail)}% số mẫu nằm phía thấp và {decimal(tail)}% phía cao. Đây là tỷ lệ số mẫu, không phải tỷ lệ cộng/trừ số gói dự báo. Nếu vị trí nằm giữa hai mẫu, NumPy nội suy tuyến tính giữa chúng.</p>{x.interval.quantiles.map((q,i)=><section key={i}><h4>{i===0?'Cận dưới':'Cận trên'}</h4><p>Vị trí = 1 + ({x.interval.count} − 1) × {precise(q.percent/100)} = {decimal(q.position,4)}. Nằm giữa mẫu thứ {q.left_rank} ({decimal(q.left_value,4)} gói) và mẫu thứ {q.right_rank} ({decimal(q.right_value,4)} gói).</p><div className="db-formula">{decimal(q.left_value,4)} + {precise(q.fraction)} × ({decimal(q.right_value,4)} − {decimal(q.left_value,4)}) ≈ {decimal(q.value,4)} gói</div></section>)}<p>Kết quả được làm tròn, giới hạn không âm và điều chỉnh nếu cần để hai cận bao quanh dự báo. Khoảng {decimal(percent)}% không phải độ chính xác của mô hình.</p></details></div>
//   </div></details>;
// }

// function ForecastResults({result,names}: {result:DuBaoResponse; names:Record<string,string>}) {
//   const [expanded,setExpanded] = useState<string[]>([]);
//   const sum = (items: ChiTietDuBao[]) => items.reduce((a,w)=>({qty:a.qty+w.so_luong_du_bao,lo:a.lo+w.can_duoi,hi:a.hi+w.can_tren}), {qty:0,lo:0,hi:0});
//   const all = result.ket_qua.flatMap(p=>p.ket_qua);
//   const total = sum(all);
//   const weeks = [...new Set(all.map(w=>w.tu_ngay))].sort().map(start=>{
//     const rows = result.ket_qua.flatMap(p=>p.ket_qua.filter(w=>w.tu_ngay===start).map(w=>({p,w})));
//     return {start,end:rows[0].w.den_ngay,rows,...sum(rows.map(r=>r.w)),holidays:[...new Set(rows.flatMap(r=>r.w.ngay_le??[]))]};
//   });
//   const max = Math.max(1,...weeks.map(w=>w.qty));
//   return <div className="db-results">
//     <div className="db-section-heading"><div><h3>Kết quả dự báo</h3><p>{result.so_tuan_du_bao} tuần · {fmtDate(weeks[0]?.start)} – {fmtDate(weeks[weeks.length-1]?.end)}</p></div><span className="db-status-success">Thành công</span></div>
//     <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
//     <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(total.qty)}</strong><span>gói</span></div><p>Cận dưới: {fmt(total.lo)} · Cận trên: {fmt(total.hi)} gói</p></div>
//     <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo tuần (gói)</h4><div className="db-chart-columns db-chart-scroll">{weeks.map((w,i)=><div key={w.start} className="db-chart-column" title={`Tuần ${i+1}: ${fmt(w.qty)} gói; cận dưới ${fmt(w.lo)}; cận trên ${fmt(w.hi)}`}><div className="db-chart-plot"><div className="db-chart-area"><b className="db-chart-value" style={{bottom:`${w.qty/max*100}%`}}>{fmt(w.qty)}</b><div className={`db-chart-bar ${w.holidays.length?'holiday':''}`} style={{height:`${w.qty/max*100}%`}}/></div></div><strong>Tuần {i+1}</strong><small>{shortDate(w.start)}</small></div>)}</div></div>
//     <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo sản phẩm trong cả kỳ</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th></tr></thead><tbody>{[...result.ket_qua].sort((a,b)=>sum(b.ket_qua).qty-sum(a.ket_qua).qty).map(p=>{const t=sum(p.ket_qua);return <tr key={p.ma_san_pham}><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]??p.ma_san_pham}</td><td>{fmt(t.lo)}</td><td><b className="db-blue-value">{fmt(t.qty)}</b></td><td>{fmt(t.hi)}</td></tr>})}</tbody></table></div></div>
//     <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo theo tuần</h3><p>Nhấn vào tuần để xem từng sản phẩm.</p></div><button className="db-outline-button" onClick={()=>setExpanded(expanded.length===weeks.length?[]:weeks.map(w=>w.start))}>{expanded.length===weeks.length?'Thu gọn tất cả':'Mở rộng tất cả'}</button></div>
//     <div className="db-week-table"><div className="db-week-header db-bounds-grid"><span>Tuần</span><span>Dịp lễ</span><span>Cận dưới</span><span>Tổng dự báo</span><span>Cận trên</span><span/></div>{weeks.map((w,i)=><div key={w.start}><button type="button" className="db-week-row db-bounds-grid" aria-expanded={expanded.includes(w.start)} onClick={()=>setExpanded(old=>old.includes(w.start)?old.filter(x=>x!==w.start):[...old,w.start])}><span className="db-week-name"><b>Tuần {i+1}</b><small>{fmtDate(w.start)} – {fmtDate(w.end)}</small></span><span>{w.holidays.join(', ')||'—'}</span><strong>{fmt(w.lo)}</strong><strong className="db-blue-value">{fmt(w.qty)}</strong><strong>{fmt(w.hi)}</strong><Icon name={expanded.includes(w.start)?'down':'right'}/></button>{expanded.includes(w.start)&&<div className="db-week-expanded"><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th><th>Khối lượng (kg)</th></tr></thead><tbody>{w.rows.map(({p,w:d})=><Fragment key={p.ma_san_pham}><tr><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]}</td><td>{fmt(d.can_duoi)}</td><td className="db-blue-value">{fmt(d.so_luong_du_bao)}</td><td>{fmt(d.can_tren)}</td><td>{fmt(d.so_luong_du_bao_kg)}</td></tr><tr><td colSpan={5}><ForecastExplanation d={d}/></td></tr></Fragment>)}</tbody></table></div></div>}</div>)}</div></div>
//     {result.canh_bao?.map((warning,i)=><p key={i} className="db-warning">{warning}</p>)}
//     <p className="db-footer-note">Cận dưới và cận trên tổng hợp là phép cộng các cận riêng lẻ, không phải khoảng dự báo 80% của tổng. Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}.</p>
//   </div>;
// }
// /* ---------- trang ---------- */
// export default function DuBaoNhuCauPage({
//   tenSanPham = {},
//   mode = "du-bao",
// }: Props) {
//   const { can } = useAuth();
//   const tab = mode;
//   const [soTuan, setSoTuan] = useState<SoTuanDuBao>(4);
//   const [products, setProducts] = useState<SanPhamDuBao[]>([]);
//   const [selectedIds, setSelectedIds] = useState<string[]>([]);
//   const [productDropdown, setProductDropdown] = useState(false);
//   const [weekDropdown, setWeekDropdown] = useState(false);
//   const [result, setResult] = useState<DuBaoResponse | null>(null);

// //   const [accountId, setAccountId] = useState("");
// //   const { can } = useAuth();
// //   const canRun = can('DU_BAO_RUN');

// //   const [result, setResult] =
// //     useState<DuBaoResponse | null>(null);
//   const [history, setHistory] = useState<LichSuDuBao[]>([]);
//   const [historyQuery, setHistoryQuery] = useState("");
//   const [historyPage, setHistoryPage] = useState(1);
//   const [historyPageSize, setHistoryPageSize] = useState(7);
//   const [historyDetail, setHistoryDetail] =
//     useState<DuBaoResponse | null>(null);
//   const [loading, setLoading] = useState(true);
//   const [productsLoading, setProductsLoading] = useState(true);
//   const [running, setRunning] = useState(false);
//   const [elapsed, setElapsed] = useState(0);
//   const [historyLoading, setHistoryLoading] = useState(false);
//   const [detailLoading, setDetailLoading] = useState(false);
//   const [error, setError] = useState("");
//   const [historyError, setHistoryError] = useState("");
//   const productDropdownRef = useRef<HTMLDivElement>(null);
//   const weekDropdownRef = useRef<HTMLDivElement>(null);
//   const resultAnchorRef = useRef<HTMLDivElement>(null);
//   // Tính lại mỗi lần render để luôn đúng khi qua tuần mới.
//   const startDate = nextMonday();
//   const endDate = addDays(startDate, soTuan * 7 - 1);
//   const allSelected =
//     products.length > 0 && selectedIds.length === products.length;
//   const someSelected = selectedIds.length > 0 && !allSelected;
//   const names = useMemo(() => {
//     const output = { ...tenSanPham };
//     for (const product of products) {
//       output[product.ma] = product.ten;
//     }
//     return output;
//   }, [products, tenSanPham]);
//   useEffect(() => {
//     let active = true;
//     async function load() {
//       const [catalogResult, historyResult] =
//         await Promise.allSettled([
//           laySanPhamDuBao(),
//           layLichSuDuBao(),
//         ]);
//       if (!active) return;
//       if (catalogResult.status === "fulfilled") {
//         const catalog = catalogResult.value;
//         setProducts(catalog);
//         setSelectedIds(catalog.map(product => product.ma));
//       } else {
//         setError(
//           catalogResult.reason instanceof Error
//             ? catalogResult.reason.message
//             : "Không tải được danh sách sản phẩm.",
//         );
//       }
//       if (historyResult.status === "fulfilled") {
//         setHistory(historyResult.value);
//       } else {
//         setHistoryError(historyResult.reason instanceof Error
//           ? historyResult.reason.message : "Không tải được lịch sử dự báo.");
//       }
//       setProductsLoading(false);
//       setLoading(false);
//     }
//     void load();
//     return () => {
//       active = false;
//     };
//   }, []);
//   useEffect(() => {
//     function handleOutside(event: MouseEvent) {
//       const target = event.target as Node;
//       if (!productDropdownRef.current?.contains(target)) {
//         setProductDropdown(false);
//       }
//       if (!weekDropdownRef.current?.contains(target)) {
//         setWeekDropdown(false);
//       }
//     }
//     document.addEventListener("mousedown", handleOutside);
//     return () => {
//       document.removeEventListener("mousedown", handleOutside);
//     };
//   }, []);
//   useEffect(() => {
//     if (!running) {
//       setElapsed(0);
//       return;
//     }
//     const timer = window.setInterval(() => {
//       setElapsed(value => value + 1);
//     }, 1000);
//     return () => window.clearInterval(timer);
//   }, [running]);
//   function toggleProduct(id: string) {
//     setSelectedIds(current =>
//       current.includes(id)
//         ? current.filter(item => item !== id)
//         : [...current, id],
//     );
//   }
//   async function reloadHistory() {
//     setHistoryLoading(true);
//     setHistoryError("");
//     try {
//       setHistory(await layLichSuDuBao());
//     } catch (cause) {
//       setHistoryError(
//         cause instanceof Error
//           ? cause.message
//           : "Không tải được lịch sử dự báo.",
//       );
//     } finally {
//       setHistoryLoading(false);
//     }
//   }
//   async function runForecast() {
//     if (running) return;
//     if (selectedIds.length === 0) {
//       setError("Vui lòng chọn ít nhất một sản phẩm.");
//       return;
//     }
//     setRunning(true);
//     setError("");
//     setProductDropdown(false);
//     setWeekDropdown(false);
//     try {
//       const response = await chayDuBaoTheoYeuCau({
//         so_tuan_du_bao: soTuan,
//         ma_san_pham: selectedIds,
//       });
//       setResult(response);
//       void reloadHistory();
//       window.setTimeout(() => {
//         resultAnchorRef.current?.scrollIntoView({
//           behavior: "smooth",
//           block: "start",
//         });
//       }, 120);
//     } catch (cause) {
//       setError(
//         cause instanceof Error
//           ? cause.message
//           : "Không thể chạy dự báo.",
//       );
//     } finally {
//       setRunning(false);
//     }
//   }
//   async function viewHistory(id: string) {
//     setDetailLoading(true);
//     setHistoryError("");
//     try {
//       setHistoryDetail(await layChiTietDuBao(id));
//     } catch (cause) {
//       setHistoryError(
//         cause instanceof Error
//           ? cause.message
//           : "Không tải được chi tiết dự báo.",
//       );
//     } finally {
//       setDetailLoading(false);
//     }
//   }
//   const filteredHistory = useMemo(() => {
//     const query = historyQuery.trim().toLowerCase();
//     if (!query) return history;
//     return history.filter(item =>
//       [
//         item.ma_lich_su_du_bao,
//         item.ho_ten_nguoi_thuc_hien,
//         item.nguoi_thuc_hien,
//         item.trang_thai,
//       ]
//         .filter(Boolean)
//         .some(value => String(value).toLowerCase().includes(query)),
//     );
//   }, [history, historyQuery]);
//   const pickerLabel = productsLoading
//     ? "Đang tải sản phẩm..."
//     : selectedIds.length === 0
//       ? "Chưa chọn sản phẩm"
//       : allSelected
//         ? `Tất cả sản phẩm (${products.length})`
//         : `Đã chọn ${selectedIds.length}/${products.length} sản phẩm`;
//   return (
//     <div className="db-page">
//       <main className="db-shell">
//         <header className="db-page-header">
//           <div className="db-page-icon">
//             <Icon name={mode === "du-bao" ? "chart" : "clock"} size={22} />
//           </div>
//           <div>
//             <h1>
//               {mode === "du-bao"
//                 ? "Dự báo nhu cầu sản phẩm"
//                 : "Lịch sử dự báo"}
//             </h1>
//             <p>
//               {mode === "du-bao"
//                 ? "Thiết lập, chạy dự báo và xem kết quả nhu cầu sản phẩm."
//                 : "Tra cứu và xem lại chi tiết các lần dự báo đã thực hiện."}
//             </p>
//           </div>
//         </header>
//         <div className="db-content">
//           {tab === "du-bao" ? (
//             <>
//               <section className="db-config">
//                 <div className="db-config-heading">
//                   <h3>Thiết lập dự báo</h3>
//                   <p>
//                     Chọn số tuần cần dự báo và các sản phẩm. Kỳ dự báo
//                     bắt đầu từ tuần kế tiếp ({fmtDate(startDate)}).
//                   </p>
//                 </div>
//                 <div className="db-config-grid">
//                   <div className="db-field">
//                     <label id="db-label-weeks">Số tuần dự báo</label>
//                     <div
//                       className="db-dropdown-wrapper"
//                       ref={weekDropdownRef}
//                     >
//                       <button
//                         type="button"
//                         className="db-select-trigger"
//                         aria-haspopup="listbox"
//                         aria-expanded={weekDropdown}
//                         aria-labelledby="db-label-weeks"
//                         onClick={() => {
//                           setWeekDropdown(value => !value);
//                           setProductDropdown(false);
//                         }}
//                       >
//                         <span>
//                           {soTuan} tuần · {shortDate(startDate)} –{" "}
//                           {shortDate(endDate)}
//                         </span>
//                         <Icon name="down" />
//                       </button>
//                       {weekDropdown && (
//                         <div
//                           className="db-dropdown-panel"
//                           role="listbox"
//                           aria-labelledby="db-label-weeks"
//                         >
//                           {SO_TUAN.map(weeks => (
//                             <button
//                               type="button"
//                               role="option"
//                               aria-selected={weeks === soTuan}
//                               key={weeks}
//                               className={`db-week-option ${
//                                 weeks === soTuan ? "selected" : ""
//                               }`}
//                               onClick={() => {
//                                 setSoTuan(weeks);
//                                 setWeekDropdown(false);
//                               }}
//                             >
//                               <span>
//                                 {weeks === soTuan ? (
//                                   <Icon name="check" />
//                                 ) : (
//                                   <i className="db-option-gap" />
//                                 )}
//                                 {weeks} tuần
//                               </span>
//                               <small>
//                                 {shortDate(startDate)} –{" "}
//                                 {shortDate(
//                                   addDays(startDate, weeks * 7 - 1),
//                                 )}
//                               </small>
//                             </button>
//                           ))}
//                         </div>
//                       )}
//                     </div>
//                   </div>
//                   <div className="db-field">
//                     <label id="db-label-products">
//                       Sản phẩm cần dự báo
//                     </label>
//                     <div
//                       className="db-dropdown-wrapper"
//                       ref={productDropdownRef}
//                     >
//                       <button
//                         type="button"
//                         className="db-select-trigger"
//                         aria-haspopup="true"
//                         aria-expanded={productDropdown}
//                         aria-labelledby="db-label-products"
//                         disabled={productsLoading}
//                         onClick={() => {
//                           setProductDropdown(value => !value);
//                           setWeekDropdown(false);
//                         }}
//                       >
//                         <span>{pickerLabel}</span>
//                         <Icon name="down" />
//                       </button>
//                       {productDropdown && (
//                         <div className="db-dropdown-panel db-product-dropdown">
//                           <label className="db-checkbox-row db-all-products">
//                             <input
//                               type="checkbox"
//                               checked={allSelected}
//                               ref={element => {
//                                 if (element) {
//                                   element.indeterminate = someSelected;
//                                 }
//                               }}
//                               onChange={() => {
//                                 setSelectedIds(
//                                   allSelected
//                                     ? []
//                                     : products.map(
//                                         product => product.ma,
//                                       ),
//                                 );
//                               }}
//                             />
//                             <b>Tất cả sản phẩm</b>
//                             <small>
//                               {selectedIds.length}/{products.length}
//                             </small>
//                           </label>
//                           <div className="db-product-options">
//                             {products.map(product => (
//                               <label
//                                 className="db-checkbox-row"
//                                 key={product.ma}
//                               >
//                                 <input
//                                   type="checkbox"
//                                   checked={selectedIds.includes(
//                                     product.ma,
//                                   )}
//                                   onChange={() =>
//                                     toggleProduct(product.ma)
//                                   }
//                                 />
//                                 <span>
//                                   <b>{product.ma}</b> · {product.ten}
//                                 </span>
//                               </label>
//                             ))}
//                           </div>
//                           <div className="db-dropdown-footer">
//                             <button
//                               type="button"
//                               onClick={() =>
//                                 setSelectedIds(
//                                   products.map(item => item.ma),
//                                 )
//                               }
//                             >
//                               Chọn tất cả
//                             </button>
//                             <button
//                               type="button"
//                               onClick={() => setSelectedIds([])}
//                             >
//                               Bỏ chọn
//                             </button>
//                             <button
//                               type="button"
//                               className="db-done-button"
//                               onClick={() => setProductDropdown(false)}
//                             >
//                               Xong
//                             </button>
//                           </div>
//                         </div>
//                       )}
//                     </div>
//                   </div>
//                 </div>
//                 <div className="db-config-footer">
//                   <span>
//                     <Icon name="calendar" />
//                     Dự báo {soTuan} tuần ({fmtDate(startDate)} –{" "}
//                     {fmtDate(endDate)}) cho {selectedIds.length} sản
//                     phẩm.
//                   </span>
//                   <button
//                     type="button"
//                     className="db-primary-button"
//                     disabled={
//                       !can("du_bao_nhu_cau:CHAY_DU_BAO") ||
//                       running ||
//                       productsLoading ||
//                       selectedIds.length === 0
//                     }
//                     onClick={() => void runForecast()}
//                   >
//                     <Icon name="bolt" />
//                     {running ? "Đang chạy..." : "Chạy dự báo"}
//                   </button>
//                 </div>
//               </section>
//               {error && (
//                 <div className="db-error" role="alert">
//                   {error}
//                 </div>
//               )}
//               <div ref={resultAnchorRef} />
//               {running && (
//                 <section className="db-progress-panel" aria-live="polite">
//                   <h3>Đang chạy dự báo...</h3>
//                   <p>
//                     Đang huấn luyện và đánh giá Prophet
//                     cho {selectedIds.length} sản phẩm. Đã chạy {elapsed}{" "}
//                     giây.
//                   </p>
//                   <div className="db-progress-track">
//                     <div className="db-progress-indeterminate" />
//                   </div>
//                 </section>
//               )}
//               {!running && loading && (
//                 <p className="db-loading-text">
//                   Đang tải kết quả dự báo...
//                 </p>
//               )}
//               {!running && !loading && result && (
//                 <>
//                   <ForecastResults
//                     key={result.ma_lich_su_du_bao}
//                     result={result}
//                     names={names}
//                   />
//                   {can("nhu_cau_nguyen_lieu:XEM") &&
//                     result.ma_lich_su_du_bao && (
//                       <div className="db-demand-floating-action">
//                         <button
//                           type="button"
//                           className="db-button db-primary"
//                           onClick={() =>
//                             navigate("/nhu-cau", {
//                               forecast: result.ma_lich_su_du_bao,
//                             })
//                           }
//                         >
//                           Xem nhu cầu nguyên liệu →
//                         </button>
//                       </div>
//                     )}
//                 </>
//               )}

//               {!running && !loading && !result && (
//                 <div className="db-placeholder">
//                   <Icon name="chart" size={28} />
//                   <h3>Chưa có kết quả dự báo</h3>


//               {/* {running && (
//                 <div className="db-loading" role="status">
//                   <span
//                     className="db-spinner"
//                     aria-hidden="true"
//                   />

//                   Đang tính toán dự báo. Kết quả sẽ được cập nhật
//                   khi hoàn tất.
//                 </div>
//               )}

//               {result ? (
//                 <>
//                   {soTuan !== result.so_tuan_du_bao && (
//                     <p className="db-note">
//                       Bạn đang chọn {soTuan} tuần. Kết quả bên dưới
//                       thuộc lần dự báo {result.so_tuan_du_bao} tuần.
//                     </p>
//                   )}

//                   <ForecastResult
//                     key={result.ma_lich_su_du_bao}
//                     result={result}
//                     tenSanPham={tenSanPham}
//                   />
//                   {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: result.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
//                 </>
//               ) : (
//                 <div className="db-empty">
//                   <strong>
//                     {initialLoading
//                       ? "Đang tải kết quả dự báo..."
//                       : running
//                         ? "Đang tính toán dự báo..."
//                         : "Chưa có kết quả dự báo"}
//                   </strong>

//               */}
//                   <p>
//                     Chọn số tuần và sản phẩm ở trên rồi nhấn Chạy dự
//                     báo để xem kết quả.
//                   </p>
//                 </div>
//               )}
//             </>
// //           ) : viewResult ? (
// //             <>
// //               <div className="db-view-toolbar">
// //                 <button
// //                   type="button"
// //                   className="db-button"
// //                   onClick={() => setViewResult(null)}
// //                 >
// //                   ← Quay lại lịch sử
// //                 </button>

// //                 <span>
// //                   Chi tiết lần dự báo{" "}
// //                   <strong>
// //                     {viewResult.ma_lich_su_du_bao}
// //                   </strong>
// //                 </span>
// //               </div>

// //               <ForecastResult
// //                 key={viewResult.ma_lich_su_du_bao}
// //                 result={viewResult}
// //                 tenSanPham={tenSanPham}
// //               />
// //               {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: viewResult.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
// //             </>
//           ) : (
//             <section className="db-history-section">
//               {historyDetail || detailLoading ? (
//                 <>
//                   <div className="db-section-heading">
//                     <div>
//                       <h3>
//                         Chi tiết lần chạy{" "}
//                         {historyDetail?.ma_lich_su_du_bao ?? ""}
//                       </h3>
//                       <p>Xem lại kết quả đã lưu của lần dự báo này.</p>
//                     </div>
//                     <button
//                       type="button"
//                       className="db-outline-button"
//                       onClick={() => setHistoryDetail(null)}
//                     >
//                       <Icon name="left" size={14} />
//                       Quay lại danh sách
//                     </button>
//                   </div>
//                   {historyError && (
//                     <div className="db-error" role="alert">
//                       {historyError}
//                     </div>
//                   )}
//                   {detailLoading && (
//                     <p className="db-loading-text">
//                       Đang tải chi tiết dự báo...
//                     </p>
//                   )}
//                   {!detailLoading && historyDetail && (
//                     <>
//                       <ForecastResults
//                         key={historyDetail.ma_lich_su_du_bao}
//                         result={historyDetail}
//                         names={names}
//                       />
//                       {can("nhu_cau_nguyen_lieu:XEM") &&
//                         historyDetail.ma_lich_su_du_bao && (
//                           <div
//                             style={{
//                               display: "flex",
//                               justifyContent: "flex-end",
//                               marginTop: 20,
//                             }}
//                           >
//                             <button
//                               type="button"
//                               className="db-button db-primary"
//                               onClick={() =>
//                                 navigate("/nhu-cau", {
//                                   forecast: historyDetail.ma_lich_su_du_bao,
//                                 })
//                               }
//                             >
//                               Xem nhu cầu nguyên liệu →
//                             </button>
//                           </div>
//                         )}
//                     </>
//                   )}
//                 </>
//               ) : (
//                 <>
//                   <div className="db-section-heading">
//                     <div>
//                       <h3>Lịch sử các lần dự báo</h3>
//                       <p>
//                         Chọn Xem để mở lại kết quả đã lưu, giao diện
//                         giống hệt lúc vừa chạy.
//                       </p>
//                     </div>
//                   </div>
//                   <input
//                     type="search"
//                     className="db-history-search"
//                     aria-label="Tìm trong lịch sử"
//                     placeholder="Tìm theo mã, người thực hiện..."
//                     value={historyQuery}
//                     onChange={event => {
//                       setHistoryQuery(event.target.value);
//                       setHistoryPage(1);
//                     }}
//                   />
//                   {historyError && (
//                     <div className="db-error" role="alert">
//                       {historyError}
//                     </div>
//                   )}
//                   <SharedDataTable
//                     rows={filteredHistory}
//                     columns={[
//                       { key: "code", title: "Mã lần chạy", render: item => <b>{item.ma_lich_su_du_bao}</b> },
//                       { key: "date", title: "Thời gian chạy", render: item => dateTime(item.thoi_gian_chay) },
//                       { key: "user", title: "Người thực hiện", render: item => item.ho_ten_nguoi_thuc_hien || item.nguoi_thuc_hien || "—" },
//                       { key: "weeks", title: "Số tuần", render: item => `${item.so_tuan_du_bao} tuần` },
//                       { key: "products", title: "Sản phẩm", render: item => fmt(item.tong_san_pham) },
//                       { key: "status", title: "Trạng thái", render: item => <span className="db-status-success">{item.trang_thai}</span> },
//                       { key: "actions", title: "", align: "center", render: item => (
//                         <button type="button" className="db-text-button" onClick={() => void viewHistory(item.ma_lich_su_du_bao)}>Xem</button>
//                       ) },
//                     ]}
//                     rowKey={item => item.ma_lich_su_du_bao}
//                     total={filteredHistory.length}
//                     page={historyPage}
//                     pageSize={historyPageSize}
//                     onPageChange={setHistoryPage}
//                     onPageSizeChange={size => { setHistoryPageSize(size); setHistoryPage(1); }}
//                     loading={historyLoading}
//                     loadingMessage="Đang tải lịch sử..."
//                     emptyMessage={history.length === 0 ? "Chưa có lịch sử dự báo." : "Không có lần chạy nào khớp từ khóa."}
//                   />
//                 </>
//               )}
//             </section>
//           )}
//         </div>
//       </main>
//     </div>
//   );
// }
import {
  Fragment,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import SharedDataTable from "../../components/common/SharedDataTable";
import {
  chayDuBaoTheoYeuCau,
  layChiTietDuBao,
  layLichSuDuBao,
  laySanPhamDuBao,
  type ChiTietDuBao,
  type DuBaoResponse,
  type LichSuDuBao,
  type SanPhamDuBao,
  type SoTuanDuBao,
} from "../../services/duBaoService";

// import { getMe } from "../../services/authService";
import { useAuth } from "../../auth/AuthContext";
import { navigate } from "../../routes/navigation";

// import "../../../public/DuBaoNhuCau.css";
type Props = {
  tenSanPham?: Record<string, string>;
  mode?: Tab;
};
type Tab = "du-bao" | "lich-su";
const SO_TUAN: SoTuanDuBao[] = Array.from({length: 52}, (_, i) => i + 1);
/* ---------- định dạng ---------- */
const nf = new Intl.NumberFormat("vi-VN", {
  maximumFractionDigits: 2,
});
function fmt(value: number | null | undefined): string {
  return value == null || !Number.isFinite(value)
    ? "—"
    : nf.format(value);
}
function fmtDate(value?: string | null): string {
  if (!value) return "—";
  const [year, month, day] = value.slice(0, 10).split("-");
  return `${day}/${month}/${year}`;
}
function shortDate(value: string): string {
  const [, month, day] = value.slice(0, 10).split("-");
  return `${day}/${month}`;
}
function dateTime(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("vi-VN", {
    dateStyle: "short",
    timeStyle: "short",
    timeZone: "Asia/Ho_Chi_Minh",
  }).format(parsed);
}
function addDays(value: string, days: number): string {
  const parsed = new Date(`${value}T00:00:00Z`);
  parsed.setUTCDate(parsed.getUTCDate() + days);
  return parsed.toISOString().slice(0, 10);
}
// Thứ Hai tuần kế tiếp (giờ Việt Nam) — khớp logic backend.
function nextMonday(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: string) => parts.find(p => p.type === type)?.value;
  const today = `${part("year")}-${part("month")}-${part("day")}`;
  const date = new Date(`${today}T00:00:00Z`);
  const weekday = date.getUTCDay();
  const daysToMonday = ((8 - weekday) % 7) || 7;
  return addDays(today, daysToMonday);
}
/* ---------- icon (SVG nội tuyến, không cần thư viện) ---------- */
const ICON = {
  chart: "M3 3v18h18 M7 15l4-5 3 3 5-6",
  bolt: "M13 2 4 14h7l-1 8 9-12h-7z",
  clock: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 7v5l3 2",
  down: "m6 9 6 6 6-6",
  right: "m9 18 6-6-6-6",
  left: "m15 18-6-6 6-6",
  check: "m5 12 5 5 9-10",
  search: "M4 11a7 7 0 1 0 14 0a7 7 0 1 0-14 0 M20 20l-3.5-3.5",
  calendar: "M4 6h16v14H4z M4 10h16 M8 3v4 M16 3v4",
  minus: "M6 12h12",
} as const;
function Icon({
  name,
  size = 16,
}: {
  name: keyof typeof ICON;
  size?: number;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={ICON[name]} />
    </svg>
  );
}
function ExplanationChart({points, date, zero = false}: {points: {date:string;value:number;actual?:number}[]; date:string; zero?:boolean}) {
  if (!points.length) return null;
  const values = points.flatMap(p=>p.actual===undefined?[p.value]:[p.value,p.actual]);
  const lo = Math.min(...values, ...(zero?[0]:[]));
  const hi = Math.max(...values, ...(zero?[0]:[]));
  const range = Math.max(1,hi-lo);
  const yTicks = zero ? [...new Set([lo,0,hi])].sort((a,b)=>a-b) : [lo,(lo+hi)/2,hi];
  const xx = (i:number)=>56+i*610/Math.max(1,points.length-1);
  const yy = (v:number)=>22+(hi-v)*150/range;
  const selected=points.findIndex(p=>p.date===date);
  const ticks=[0,Math.floor((points.length-1)/2),points.length-1];
  return <div className="db-explain-chart"><svg viewBox="0 0 690 210" role="img" aria-label={zero?'Biểu đồ ảnh hưởng mùa vụ':'Biểu đồ xu hướng và nhu cầu lịch sử'}>
    {yTicks.map((v,i)=><g key={i}><line x1="56" x2="666" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="49" y={yy(v)+4} textAnchor="end">{Math.round(v)}</text></g>)}
    {zero && <line x1="56" x2="666" y1={yy(0)} y2={yy(0)} stroke="#64748b" strokeDasharray="5 4"/>}
    <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={points.map((p,i)=>`${xx(i)},${yy(p.value)}`).join(' ')}/>
    {points.map((p,i)=>p.actual!==undefined?<circle key={i} cx={xx(i)} cy={yy(p.actual)} r="3" fill="#94a3b8"><title>{fmtDate(p.date)}: {fmt(p.actual)} gói thực tế</title></circle>:null)}
    {selected>=0&&<g><line x1={xx(selected)} x2={xx(selected)} y1="15" y2="178" stroke="#2563eb" strokeDasharray="4 4"/><circle cx={xx(selected)} cy={yy(points[selected].value)} r="5" fill="#2563eb"><title>{fmtDate(date)}: {fmt(points[selected].value)} gói</title></circle></g>}
    {[...new Set(ticks)].map(i=><text key={i} x={xx(i)} y="197" textAnchor="middle">{shortDate(points[i].date)}</text>)}
  </svg><p>{zero?'Đường xanh: số gói tăng hoặc giảm do mùa vụ. Đường đứt ngang: không tác động.':'Đường xanh: xu hướng Prophet. Chấm xám: nhu cầu thực tế trong lịch sử.'} {selected>=0?'Đường đứng đánh dấu tuần đang xem.':''}</p></div>;
}
// Minh họa độ dốc bằng ba mốc liên tiếp trên đường xu hướng đã học.
function TrendSlopeVisual({detail, index}: {detail: NonNullable<NonNullable<ChiTietDuBao["giai_thich"]>["trend_detail"]>; index: number}) {
  const {k,m,start,time_scale_days:duration,y_scale:scale,floor,changes}=detail;
  const cp=changes[index];
  if(!cp || !Number.isFinite(duration) || duration<=0 || !Number.isFinite(scale) || scale<=0) return null;
  const left=changes[index-1]?.s ?? 0;
  const right=changes[index+1]?.s ?? 1;
  if(!(left<cp.s && cp.s<right)) return <p>Không đủ hai đoạn xu hướng có độ dài dương để minh họa điểm này.</p>;
  // Tái biểu diễn chính đường tuyến tính từng đoạn từ các hệ số đã lưu.
  // Không dùng số lượng bán thực tế, không huấn luyện hoặc thay đổi dự báo.
  const at=(t:number)=> (k*t+m+changes.reduce((sum,p)=>sum+Math.max(0,t-p.s)*p.delta,0))*scale+floor;
  const before=k+changes.slice(0,index).reduce((sum,p)=>sum+p.delta,0);
  const after=before+cp.delta;
  const toWeekly=scale*7/duration;
  const w1=(cp.s-left)*duration/7, w2=(right-cp.s)*duration/7;
  const y0=at(left), y1=at(cp.s), y2=at(right);
  // Dùng độ dốc gốc để bảo toàn độ chính xác khi delta rất nhỏ.
  const r1=before*toWeekly, r2=after*toWeekly, change=cp.delta*toWeekly;
  const n=(v:number,digits=4)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits,useGrouping:false}).format(v===0?0:v);
  const precise=(v:number)=>v===0?'0':Math.abs(v)<1e-8?v.toExponential(9).replace('.',','):new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:15,useGrouping:false}).format(v);
  const dates=[changes[index-1]?.date ?? start, cp.date, changes[index+1]?.date ?? addDays(start,duration)];
  const vals=[y0,y1,y2];
  const lo=Math.min(...vals), hi=Math.max(...vals);
  const padding=Math.max((hi-lo)*0.18,0.01);
  const low=lo-padding, high=hi+padding;
  const xx=[78,78+534*w1/(w1+w2),612];
  const yy=(v:number)=>24+150*(high-v)/(high-low);
  const ticks=Array.from({length:4},(_,i)=>low+(high-low)*i/3);
  const fraction=(a:number,b:number,w:number)=><span className="db-math-fraction"><span>{precise(b)} − {precise(a)}</span><span>{n(w,8)}</span></span>;
  return <div className="db-slope-visual">
    <p>Chọn điểm thay đổi ở trên để xem đoạn xu hướng ngay trước và ngay sau điểm đó. Tốc độ là số gói xu hướng tăng hoặc giảm trung bình mỗi tuần trên từng đoạn.</p>
    <div className="db-explain-chart db-slope-chart"><svg viewBox="0 0 690 245" role="img" aria-label="Hai đoạn đường xu hướng trước và sau điểm thay đổi">
      {ticks.map((v,i)=><g key={i}><line x1="78" x2="612" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="68" y={yy(v)+4} textAnchor="end">{n(v,3)}</text></g>)}
      <line x1="78" x2="612" y1="182" y2="182" stroke="#94a3b8"/>
      <line x1={xx[1]} x2={xx[1]} y1={yy(y1)} y2="182" stroke="#b45309" strokeDasharray="5 4"/>
      <path d={`M${xx[0]} ${yy(y0)} L${xx[1]} ${yy(y1)}`} stroke="#64748b" strokeWidth="3" fill="none"/>
      <path d={`M${xx[1]} ${yy(y1)} L${xx[2]} ${yy(y2)}`} stroke="#2563eb" strokeWidth="3" fill="none"/>
      {vals.map((v,i)=><g key={i}><circle cx={xx[i]} cy={yy(v)} r={i===1?6:4} fill={i===1?'#b45309':i===0?'#64748b':'#2563eb'}><title>{fmtDate(dates[i])}: {precise(v)} gói</title></circle><text x={xx[i]} y={yy(v)-11} textAnchor={i===0?'start':i===2?'end':'middle'}>{n(v,4)}</text><text x={xx[i]} y="202" textAnchor={i===0?'start':i===2?'end':'middle'}>{fmtDate(dates[i])}</text></g>)}
      <text x={xx[1]} y="222" textAnchor="middle" className="db-slope-cp">Điểm thay đổi {index+1}</text>
      <text x="345" y="240" textAnchor="middle">Thời gian</text>
      <text x="10" y="13">Gói</text>
    </svg><div className="db-slope-legend"><span><i/> Trước điểm thay đổi</span><span><i/> Sau điểm thay đổi</span></div><p>Đường biểu diễn được dựng từ hệ số Prophet đã lưu. Trục tung tự điều chỉnh để dễ quan sát; rê chuột vào điểm để xem số gói chi tiết.</p></div>
    <div className="db-history-table-wrap"><table className="db-history-table db-slope-table"><thead><tr><th>Giai đoạn</th><th>Xu hướng đầu (gói)</th><th>Xu hướng cuối (gói)</th><th>Số tuần</th><th>Tốc độ (gói/tuần)</th></tr></thead><tbody>
      <tr><td>{fmtDate(dates[0])} – {fmtDate(dates[1])}</td><td>{precise(y0)}</td><td>{precise(y1)}</td><td>{n(w1,8)}</td><td>{precise(r1)}</td></tr>
      <tr><td>{fmtDate(dates[1])} – {fmtDate(dates[2])}</td><td>{precise(y1)}</td><td>{precise(y2)}</td><td>{n(w2,8)}</td><td>{precise(r2)}</td></tr>
    </tbody></table></div>
    <div className="db-slope-cards">
      <div><h5>Tốc độ trước điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y0,y1,w1)} ≈ {precise(r1)} gói/tuần</div></div>
      <div><h5>Tốc độ sau điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y1,y2,w2)} ≈ {precise(r2)} gói/tuần</div></div>
    </div>
    <h5>Mức thay đổi tốc độ</h5>
    <div className="db-formula db-math-wrap">δ (gói/tuần) = Tốc độ sau − Tốc độ trước<br/>{precise(r2)} − ({precise(r1)}) ≈ {precise(change)} gói/tuần</div>
    <p>Để đưa vào công thức Prophet, đổi tốc độ từ gói/tuần về thang chuẩn hóa của mô hình.</p>
    <div className="db-formula db-math-wrap">δ<sub>{index+1}</sub> ≈ {precise(change)} × <span className="db-math-fraction"><span>{n(duration,8)}</span><span>7 × {precise(scale)}</span></span> ≈ {precise(cp.delta)}</div>
    <p className="db-explain-note">Các phép chia và phép trừ minh họa độ dốc của đường xu hướng đã học, không phải cách tự huấn luyện lại δ. Giá trị đưa vào công thức cuối cùng là δ gốc từ Prophet. Số hiển thị được rút gọn nên có thể có sai số nhỏ khi tính tay.</p>
  </div>;
}

// Chỉ diễn giải kết quả đã được Prophet huấn luyện; không fit lại hoặc dự báo lại.
function TrendCalculation({d}: {d: ChiTietDuBao}) {
  const detail = d.giai_thich?.trend_detail;
  const changes = detail?.changes ?? [];
  const [selected, setSelected] = useState<number | null>(null);
  const [onlyChanged, setOnlyChanged] = useState(false);
  const defaultIndex = changes.reduce((best, p, i) =>
    Math.abs(p.delta) > Math.abs(changes[best]?.delta ?? 0) ? i : best, 0);
  const index = selected != null && selected >= 0 && selected < changes.length ? selected : defaultIndex;
  const cp = changes[index];
  if (!detail || !d.giai_thich) return <p>Lần chạy này chưa lưu các hệ số xu hướng. Chạy dự báo mới để xem cách tính.</p>;
  const x = d.giai_thich;
  const {k, m, t, start, time_scale_days: duration, y_scale: scale, floor} = detail;
  // Hiển thị nhiều chữ số có nghĩa để không biến các hệ số rất nhỏ thành 0.
  const f = (v: number) => {
    if (!Number.isFinite(v)) return '—';
    if (v === 0) return '0';
    if (Math.abs(v) < 0.000001) return v.toExponential(7).replace('.', ',');
    return new Intl.NumberFormat('vi-VN', {maximumSignificantDigits: 11, useGrouping: false}).format(v);
  };
  const dsMax = addDays(start, duration);
  const dayDiff = (a: string, b: string) => (Date.parse(a + 'T00:00:00Z') - Date.parse(b + 'T00:00:00Z')) / 86400000;
  const days = dayDiff(d.tu_ngay, start);
  const sumDelta = changes.reduce((sum, p) => sum + (p.active ? p.delta : 0), 0);
  const sumGamma = changes.reduce((sum, p) => sum + (p.active ? p.gamma : 0), 0);
  const normalized = (k + sumDelta)*t + (m + sumGamma);
  const reconstructed = normalized*scale + floor;
  const agrees = Math.abs(reconstructed-x.trend) <= 1e-6 + 1e-8*Math.abs(x.trend);
  const rounded = Math.sign(x.trend)*Math.floor(Math.abs(x.trend)+0.5);
  const formula = <span>g(t) = (k + a(t)<sup>T</sup>δ)t + (m + a(t)<sup>T</sup>γ)</span>;
  return <div className="db-trend-calculation">
    <h4>Cách tính xu hướng</h4>
    <p>Prophet sử dụng xu hướng tuyến tính theo từng đoạn. Các hệ số dưới đây được lấy từ chính mô hình đã huấn luyện, không tính lại bằng hồi quy tuyến tính đơn giản.</p>
    <div className="db-trend-step"><h5>Bước 1. Công thức xu hướng Prophet</h5>
      <div className="db-formula">{formula}</div>
      <p>Trong công thức, k là tốc độ ban đầu, m là mức xu hướng ban đầu, t là thời gian chuẩn hóa, δ là mức điều chỉnh tốc độ, a(t) xác định điểm đã đi qua và γ giữ đường xu hướng nối liền.</p>
    </div>
    <div className="db-trend-step"><h5>Bước 2. Xác định thời gian chuẩn hóa (t)</h5>
      <div className="db-history-table-wrap"><table className="db-history-table"><tbody>
        <tr><td>Tuần đầu huấn luyện (ds<sub>min</sub>)</td><td>{fmtDate(start)}</td></tr>
        <tr><td>Tuần cuối huấn luyện (ds<sub>max</sub>)</td><td>{fmtDate(dsMax)}</td></tr>
        <tr><td>Tuần dự báo (ds)</td><td>{fmtDate(d.tu_ngay)}</td></tr>
        <tr><td>Độ dài thời gian huấn luyện</td><td>{fmt(duration)} ngày</td></tr>
      </tbody></table></div>
      <div className="db-formula">t = <span className="db-math-fraction"><span>ds − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span> = <span className="db-math-fraction"><span>{fmtDate(d.tu_ngay)} − {fmtDate(start)}</span><span>{fmtDate(dsMax)} − {fmtDate(start)}</span></span></div>
      <div className="db-formula">t = <span className="db-math-fraction"><span>{days}</span><span>{duration}</span></span> ≈ {f(t)}</div>
      <p>Ngày được đổi về số để mô hình tính toán. Trong giai đoạn huấn luyện t từ 0 đến 1; tuần dự báo nằm sau lịch sử nên t lớn hơn 1.</p>
    </div>
    <div className="db-trend-step"><h5>Bước 3. Xác định điểm thay đổi xu hướng</h5>
      <p>Prophet mặc định chọn tối đa 25 mốc tiềm năng, phân bố trong 80% đầu các quan sát lịch sử. Khi huấn luyện, mô hình xác định mức thay đổi tốc độ tại từng mốc. Lần chạy này có {changes.length} điểm được lưu.</p>
      {cp ? <><label className="db-trend-label">Chọn điểm để xem cách tính s, δ, a(t), γ</label>
        <select className="db-trend-select" aria-label="Chọn điểm thay đổi xu hướng" value={index} onChange={e=>setSelected(Number(e.target.value))}>{changes.map((p,j)=><option key={j} value={j}>Điểm {j+1} — {fmtDate(p.date)}</option>)}</select>
        <div className="db-formula">s<sub>j</sub> = <span className="db-math-fraction"><span>Ngày changepoint − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span></div>
        <div className="db-formula">s<sub>{index+1}</sub> = <span className="db-math-fraction"><span>{fmtDate(cp.date)} − {fmtDate(start)}</span><span>{duration}</span></span> = <span className="db-math-fraction"><span>{dayDiff(cp.date,start)}</span><span>{duration}</span></span> ≈ {f(cp.s)}</div>
        <p>s<sub>{index+1}</sub> là vị trí chuẩn hóa của ngày {fmtDate(cp.date)}, không phải số gói thay đổi.</p>
      </>:<p>Không có điểm thay đổi được lưu. Xu hướng được tính từ k và m.</p>}
    </div>
    <div className="db-trend-step"><h5>Bước 4. Xác định k, m và δ</h5>
      <div className="db-trend-metrics"><div><small>Tốc độ ban đầu k</small><b>{f(k)}</b></div><div><small>Mức xu hướng ban đầu m</small><b>{f(m)}</b></div></div>
      <p>Mỗi quan sát lịch sử gồm t<sub>i</sub> (thời gian chuẩn hóa của tuần i) và y<sub>i</sub> (lượng tiêu thụ tuần i đã chuẩn hóa). Prophet dùng hàm fit() để tối ưu k, m, δ cùng mùa vụ và ngày lễ sao cho kết quả phù hợp với lịch sử và hạn chế thay đổi quá mức. k và m trên là giá trị sau huấn luyện.</p>
      {cp && <><h5>Mức thay đổi tốc độ tại điểm {index+1} – {fmtDate(cp.date)}</h5>
        <div className="db-formula">δ<sub>j</sub> = k<sub>sau</sub> − k<sub>trước</sub></div>
        <TrendSlopeVisual detail={detail} index={index}/>
      </>}
    </div>
    <div className="db-trend-step"><h5>Bước 5. Xác định biến chỉ báo a(t) và hệ số γ</h5>
      <div className="db-formula">a<sub>j</sub>(t) = <span className="db-math-cases"><span>0, nếu t &lt; s<sub>j</sub></span><span>1, nếu t ≥ s<sub>j</sub></span></span></div>
      {cp && <><div className="db-formula">{f(t)} {cp.active?'≥':'<'} {f(cp.s)} ⇒ a<sub>{index+1}</sub>(t) = {cp.active?1:0}</div>
        <p>Điểm đã đi qua được tính vào công thức; nếu δ bằng 0 thì điểm đó không làm thay đổi tốc độ.</p></>}
      <div className="db-formula">γ<sub>j</sub> = −s<sub>j</sub>δ<sub>j</sub></div>
      {cp && <div className="db-formula">γ<sub>{index+1}</sub> ≈ −{f(cp.s)} × ({f(cp.delta)}) ≈ {f(cp.gamma)}</div>}
      <p>γ giúp hai đoạn xu hướng nối liền tại điểm thay đổi tốc độ.</p>
      <details className="db-technical"><summary>Xem toàn bộ {changes.length} điểm và hệ số <Icon name="down"/></summary>
        <label className="db-trend-check"><input type="checkbox" checked={onlyChanged} onChange={e=>setOnlyChanged(e.target.checked)}/> Chỉ xem điểm có δ khác 0</label>
        <div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Điểm</th><th>Ngày</th><th>s</th><th>δ</th><th>a(t)</th><th>γ</th></tr></thead><tbody>{changes.map((p,j)=>({p,j})).filter(({p})=>!onlyChanged||p.delta!==0).map(({p,j})=><tr key={j}><td><button type="button" className="db-trend-point" onClick={()=>setSelected(j)} aria-pressed={j===index}>{j+1}</button></td><td>{fmtDate(p.date)}</td><td>{f(p.s)}</td><td>{f(p.delta)}</td><td>{p.active?1:0}</td><td>{f(p.gamma)}</td></tr>)}</tbody></table></div>
        <p>Bộ lọc chỉ thay đổi danh sách hiển thị, không loại bỏ hệ số khỏi phép tính.</p>
      </details>
    </div>
    <div className="db-trend-step"><h5>Bước 6. Thay số và tính xu hướng</h5>
      <p>Chữ T là phép chuyển vị vector. Nhân a(t)<sup>T</sup> với δ hoặc γ nghĩa là nhân từng cặp hệ số rồi cộng lại. Hệ thống xét tất cả {changes.length} điểm, trong đó {changes.filter(p=>p.active).length} điểm đã đi qua.</p>
      <div className="db-formula">a(t)<sup>T</sup>δ = ∑ a<sub>j</sub>(t)δ<sub>j</sub> ≈ {f(sumDelta)}</div>
      <div className="db-formula">a(t)<sup>T</sup>γ = ∑ a<sub>j</sub>(t)γ<sub>j</sub> ≈ {f(sumGamma)}</div>
      <details className="db-technical"><summary>Xem phép cộng từng điểm <Icon name="down"/></summary><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.delta)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumDelta)}</div><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.gamma)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumGamma)}</div></details>
      <div className="db-formula">{formula}</div>
      <div className="db-formula db-math-wrap">g(t) ≈ ({f(k)} + ({f(sumDelta)})) × {f(t)} + ({f(m)} + ({f(sumGamma)}))<br/>≈ {f(normalized)}</div>
      <h5>Quy đổi về đơn vị gói</h5>
      <p>Giá trị vừa tính nằm trên thang chuẩn hóa. Prophet lưu hệ số quy đổi y_scale = {f(scale)} gói và mức nền = {f(floor)} gói. Thư viện nhân với hệ số quy đổi rồi cộng mức nền.</p>
      <div className="db-formula">{f(normalized)} × {f(scale)} + ({f(floor)}) ≈ {f(reconstructed)} gói</div>
      {!agrees&&<p className="db-warning">Không đối chiếu được hệ số lưu trong lần chạy này với xu hướng Prophet. Kết quả chính thức bên dưới vẫn lấy từ Prophet; hãy chạy dự báo mới.</p>}
      <div className="db-trend-metrics"><div><small>Xu hướng trước làm tròn (Prophet)</small><b>{f(x.trend)} gói</b></div><div><small>Xu hướng sau làm tròn</small><b className="db-blue-value">{fmt(rounded)} gói</b></div></div>
      <p className="db-explain-note">Các hệ số hiển thị được rút gọn để dễ đọc. Phép tính sử dụng giá trị gốc; số lượng dự báo chính thức được làm tròn sau khi cộng xu hướng, mùa vụ và ngày lễ.</p>
    </div>
  </div>;
}

function ForecastExplanation({d}: {d: ChiTietDuBao}) {
  const x=d.giai_thich;
  const decimal=(n:number, digits=2)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(Object.is(n,-0)?0:n);
  const rounded=(n:number)=>Math.sign(n)*Math.floor(Math.abs(n)+0.5);
  const signed=(n:number)=>{const v=rounded(n);return (v>0?'+':'')+decimal(v,0)};
  const precise=(n:number)=>decimal(n,6);
  if(!x) return <div className="db-explain-old">Lần dự báo này chưa lưu thông tin giải thích. Chạy dự báo mới để xem cách tính.</div>;
  const totalMagnitude=Math.max(1,Math.abs(x.trend)+Math.abs(x.season)+Math.abs(x.holiday));
  const percent=x.interval.width*100;
  const active=x.holidays.filter(h=>h.indicator!==0);
  const tail=(100-percent)/2;
  return <details className="db-explain"><summary><span>ⓘ Giải thích kết quả dự báo</span><Icon name="down"/></summary>
  <div className="db-explain-body">
    <div className="db-explain-intro"><h3>Kết quả này được tính như thế nào?</h3><p>Tuần {fmtDate(d.tu_ngay)} – {fmtDate(d.den_ngay)}. Prophet học từ dữ liệu lịch sử của chính sản phẩm này. Các số gói tóm tắt được làm tròn. Hệ thống lấy các thành phần trực tiếp từ Prophet.</p></div>
    {(x.explanation_version??0)<2&&<p className="db-explain-note">Kết quả lịch sử theo cấu hình cũ. Chạy dự báo mới để có biểu đồ và cách gộp ngày lễ theo năm.</p>}
    {([{kind:'trend',name:'Xu hướng',value:x.trend,desc:'Mức nhu cầu theo hướng tăng hoặc giảm dài hạn.'},{kind:'season',name:'Mùa vụ',value:x.season,desc:x.seasonal.length?'Phần nhu cầu tăng hoặc giảm theo quy luật lặp lại.':'Mùa vụ chưa được bật trong lần huấn luyện này.'},{kind:'holiday',name:'Ảnh hưởng ngày lễ',value:x.holiday,desc:active.length?'Mức ảnh hưởng đã học của dịp lễ trong tuần.':'Không có hiệu ứng ngày lễ áp dụng trong tuần này.'}]).map(part=><div key={part.kind} className="db-explain-part">
      <div className="db-explain-line"><b>{part.name}</b><strong>{part.kind==='trend'?decimal(rounded(part.value),0):signed(part.value)} gói</strong></div>
      <p className="db-explain-note">{part.desc}</p>
      <details className="db-explain-detail"><summary><span className="db-explain-track"><span className={'db-explain-fill '+part.kind+(part.value<0?' negative':'')} style={{width:`${Math.abs(part.value)/totalMagnitude*100}%`}}/></span><span className="db-explain-button">Xem <Icon name="down" size={15}/></span></summary>
      <div className="db-explain-panel">
      {part.kind==='trend'&&<><h4>Xu hướng được tính từ đâu?</h4><p>Prophet tìm đường xu hướng phù hợp với lịch sử bằng hàm fit(). Đường này có thể đổi tốc độ ở các điểm thay đổi xu hướng. Đến tuần dự báo, mô hình tiếp tục đoạn đường đã học.</p>
      {x.trend_chart?.length?<ExplanationChart points={x.trend_chart} date={d.tu_ngay}/>:<p>Lần dự báo này chưa lưu biểu đồ xu hướng.</p>}
      <TrendCalculation d={d}/>
      <div className="db-component-result"><span>Nhu cầu theo xu hướng</span><strong>{signed(x.trend)} gói</strong></div></>}
      {part.kind==='season'&&<><h4>Mùa vụ ảnh hưởng bao nhiêu gói?</h4><p>Prophet học những biến động lặp lại trong lịch sử. Đường biểu đồ trên 0 nghĩa là tăng thêm nhu cầu so với xu hướng; dưới 0 nghĩa là giảm đi.</p>
      {!x.seasonal.length?<p>Mùa vụ không được kích hoạt trong lần chạy này, nên ảnh hưởng bằng 0.</p>:<>{x.season_chart?.length?<ExplanationChart points={x.season_chart} date={d.tu_ngay} zero/>:<p>Lần dự báo này chưa lưu biểu đồ mùa vụ.</p>}<p>{x.seasonal.map(s=>`${['yearly','nam'].includes(s.name)?'Mùa vụ năm':s.name}: chu kỳ ${decimal(s.period)} ngày`).join('; ')}. Prophet sử dụng các sóng sin và cos để học đường biến động này. Mỗi tuần có một vị trí trên đường cong; giá trị tại tuần đó là mức tăng hoặc giảm được mô hình tính sẵn.</p></>}
      <div className="db-component-result"><span>Ảnh hưởng mùa vụ tại tuần dự báo</span><strong>{signed(x.season)} gói</strong></div></>}
      {part.kind==='holiday'&&<><h4>Ngày lễ ảnh hưởng bao nhiêu gói?</h4><p>Prophet xem những tuần có cùng dịp lễ trong lịch sử. Nhu cầu chưa xét ngày lễ là xu hướng + mùa vụ. Chênh lệch giữa lượng tiêu thụ thực tế và mức này giúp mô hình học ảnh hưởng của ngày lễ.</p>
      {active.length===0?<p>Tuần này không có hiệu ứng lễ được áp dụng, nên ảnh hưởng ngày lễ bằng 0 gói.</p>:active.map((h,i)=><section key={i} className="db-holiday-active"><div className="db-explain-line"><b>{h.name}</b><strong>{signed(h.contribution)} gói</strong></div>
      {h.observations?.length?<><div className="db-history-table-wrap"><table className="db-history-table db-holiday-simple"><thead><tr><th>Tuần lễ trong lịch sử</th><th>Thực tế (gói)</th><th>Chưa xét ngày lễ (gói)</th><th>Chênh lệch (gói)</th></tr></thead><tbody>{h.observations.map((o,j)=><tr key={j}><td>{fmtDate(o.date)}</td><td>{decimal(o.actual)}</td><td>{decimal(o.baseline)}</td><td>{decimal(o.difference)}</td></tr>)}</tbody></table></div><p>Chênh lệch = Thực tế − (Xu hướng + Mùa vụ).</p><div className="db-formula">{decimal(h.observations[0].actual)} − ({decimal(h.observations[0].baseline)}) ≈ {decimal(h.observations[0].difference)} gói</div></>:<p>{h.observations?'Chưa có tuần lễ cùng tên trong dữ liệu huấn luyện; chưa có quan sát lịch sử để ước lượng ảnh hưởng riêng của dịp này.':'Lần chạy cũ chưa lưu dữ liệu đối chiếu ngày lễ.'}</p>}
      <p>Không lấy nguyên chênh lệch của một tuần làm ảnh hưởng ngày lễ. Prophet học mức ảnh hưởng cùng xu hướng, mùa vụ và phần biến động ngẫu nhiên từ toàn bộ lịch sử; một tuần cũng có thể có nhiều dịp lễ.</p>
      <div className="db-explain-line"><span>Mức ảnh hưởng đã học (chưa làm tròn)</span><b>{decimal(h.coefficient,4)} gói</b></div>
      <p>Tuần dự báo có dịp lễ này nên áp dụng hệ số đã học. Nếu không có dịp lễ thì không cộng hệ số này.</p><div className="db-formula">{decimal(h.coefficient,4)} × {decimal(h.indicator,0)} ≈ {decimal(h.contribution,4)} gói</div></section>)}
      <div className="db-component-result"><span>Tổng ảnh hưởng ngày lễ trong tuần</span><strong>{signed(x.holiday)} gói</strong></div></>}
      </div></details></div>)}
    <div className="db-explain-total"><h4>Cách ra số lượng dự báo</h4><div className="db-formula">ŷ(t) = g(t) + s(t) + h(t)</div><p className="db-formula-legend">g(t): xu hướng · s(t): mùa vụ · h(t): ngày lễ</p><div className="db-formula">{decimal(x.trend,2)} + ({decimal(x.season,2)}) + ({decimal(x.holiday,2)}) ≈ {decimal(x.raw,2)} gói</div><div className="db-explain-line"><b>Số lượng dự báo sau làm tròn</b><strong className="db-blue-value">{fmt(d.so_luong_du_bao)} gói</strong></div><p>Hệ thống cộng số gốc rồi giới hạn không âm và làm tròn: phần lẻ dưới 0,5 làm tròn xuống, từ 0,5 làm tròn lên. Phép tính trên hiển thị gần đúng đến 2 chữ số thập phân; số gói chính thức được tính từ giá trị gốc.</p></div>
    <div className="db-explain-range"><h4>Khoảng dự báo {decimal(percent)}%</h4><div className="db-explain-interval"><div><b>{fmt(d.can_duoi)}</b><small>Cận dưới</small></div><div><b className="db-blue-value">{fmt(d.so_luong_du_bao)}</b><small>Dự báo</small></div><div><b>{fmt(d.can_tren)}</b><small>Cận trên</small></div></div>
    <details className="db-technical"><summary>Xem cách tính hai cận <Icon name="down"/></summary><p>Prophet mô phỏng {fmt(x.interval.count)} mức nhu cầu dựa trên sai lệch lịch sử và khả năng thay đổi xu hướng, rồi sắp xếp từ thấp đến cao.</p><div className="db-explain-evidence"><h4>Các mẫu nhu cầu từ đâu mà có?</h4><p>Trong khi huấn luyện, Prophet ước lượng độ biến động ngẫu nhiên từ phần nhu cầu lịch sử mà mô hình chưa giải thích được. Khi dự báo, thư viện sinh biến động ngẫu nhiên theo phân bố chuẩn có trung tâm 0, đồng thời mô phỏng các thay đổi xu hướng trong tương lai.</p><div className="db-explain-facts"><div><small>Dự báo gốc</small><b>{decimal(x.raw,4)} gói</b></div><div><small>Độ lệch chuẩn của phần sai số đã học</small><b>{decimal(x.interval.sigma_g,4)} gói</b></div><div><small>Số mẫu thực tế</small><b>{fmt(x.interval.count)}</b></div></div><p>Độ lệch chuẩn không phải mức tăng giảm cố định hoặc sai số tối đa. Mỗi mẫu kết hợp xu hướng mô phỏng, mùa vụ, ngày lễ và biến động ngẫu nhiên. Hệ thống lấy mẫu bằng predictive_samples() của Prophet.</p>{x.interval.sample_excerpt?.length?<><h4>Một số mẫu thực tế sau khi sắp xếp</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Vị trí mẫu</th><th>Xu hướng mô phỏng</th><th>Mùa vụ</th><th>Ngày lễ</th><th>Biến động ngẫu nhiên</th><th>Nhu cầu mô phỏng (gói)</th></tr></thead><tbody>{x.interval.sample_excerpt.map(m=><tr key={m.rank} className={x.interval.quantiles.some(q=>q.left_rank===m.rank||q.right_rank===m.rank)?'db-sample-boundary':''}><td>{fmt(m.rank)}</td><td>{m.simulated_trend==null?"—":decimal(m.simulated_trend,4)}</td><td>{decimal(x.season,4)}</td><td>{decimal(x.holiday,4)}</td><td>{m.noise==null?"—":decimal(m.noise,4)}</td><td>{decimal(m.value,4)}</td></tr>)}</tbody></table></div><p>Trong cấu hình mô hình cộng hiện tại, mỗi hàng bằng xu hướng mô phỏng + mùa vụ + ngày lễ + biến động ngẫu nhiên. Phần biến động được suy ra bằng cách trừ ba thành phần khỏi mẫu nhu cầu gốc. Chỉ hiển thị một số mẫu đại diện và các mẫu dùng xác định hai cận. Tất cả lấy từ cùng tập mẫu của lần dự báo, không sinh lại mẫu để giải thích.</p></>:<p>Lần chạy cũ chưa lưu danh sách mẫu trích xuất; chạy dự báo mới để xem.</p>}</div><div className="db-range-strip"><span style={{flex:tail}}>{decimal(tail)}%</span><b style={{flex:percent}}>{decimal(percent)}% ở giữa</b><span style={{flex:tail}}>{decimal(tail)}%</span></div><p>Hai mốc bao quanh {decimal(percent)}% kết quả ở giữa: khoảng {decimal(tail)}% số mẫu nằm phía thấp và {decimal(tail)}% phía cao. Đây là tỷ lệ số mẫu, không phải tỷ lệ cộng/trừ số gói dự báo. Nếu vị trí nằm giữa hai mẫu, NumPy nội suy tuyến tính giữa chúng.</p>{x.interval.quantiles.map((q,i)=><section key={i}><h4>{i===0?'Cận dưới':'Cận trên'}</h4><p>Vị trí = 1 + ({x.interval.count} − 1) × {precise(q.percent/100)} = {decimal(q.position,4)}. Nằm giữa mẫu thứ {q.left_rank} ({decimal(q.left_value,4)} gói) và mẫu thứ {q.right_rank} ({decimal(q.right_value,4)} gói).</p><div className="db-formula">{decimal(q.left_value,4)} + {precise(q.fraction)} × ({decimal(q.right_value,4)} − {decimal(q.left_value,4)}) ≈ {decimal(q.value,4)} gói</div></section>)}<p>Kết quả được làm tròn, giới hạn không âm và điều chỉnh nếu cần để hai cận bao quanh dự báo. Khoảng {decimal(percent)}% không phải độ chính xác của mô hình.</p></details></div>
  </div></details>;
}

function ForecastResults({result,names}: {result:DuBaoResponse; names:Record<string,string>}) {
  const [expanded,setExpanded] = useState<string[]>([]);
  const sum = (items: ChiTietDuBao[]) => items.reduce((a,w)=>({qty:a.qty+w.so_luong_du_bao,lo:a.lo+w.can_duoi,hi:a.hi+w.can_tren}), {qty:0,lo:0,hi:0});
  const all = result.ket_qua.flatMap(p=>p.ket_qua);
  const total = sum(all);
  const weeks = [...new Set(all.map(w=>w.tu_ngay))].sort().map(start=>{
    const rows = result.ket_qua.flatMap(p=>p.ket_qua.filter(w=>w.tu_ngay===start).map(w=>({p,w})));
    return {start,end:rows[0].w.den_ngay,rows,...sum(rows.map(r=>r.w)),holidays:[...new Set(rows.flatMap(r=>r.w.ngay_le??[]))]};
  });
  const max = Math.max(1,...weeks.map(w=>w.qty));
  return <div className="db-results">
    <div className="db-section-heading"><div><h3>Kết quả dự báo</h3><p>{result.so_tuan_du_bao} tuần · {fmtDate(weeks[0]?.start)} – {fmtDate(weeks[weeks.length-1]?.end)}</p></div><span className="db-status-success">Thành công</span></div>
    <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
    <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(total.qty)}</strong><span>gói</span></div><p>Cận dưới: {fmt(total.lo)} · Cận trên: {fmt(total.hi)} gói</p></div>
    <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo tuần (gói)</h4><div className="db-chart-columns db-chart-scroll">{weeks.map((w,i)=><div key={w.start} className="db-chart-column" title={`Tuần ${i+1}: ${fmt(w.qty)} gói; cận dưới ${fmt(w.lo)}; cận trên ${fmt(w.hi)}`}><div className="db-chart-plot"><div className="db-chart-area"><b className="db-chart-value" style={{bottom:`${w.qty/max*100}%`}}>{fmt(w.qty)}</b><div className={`db-chart-bar ${w.holidays.length?'holiday':''}`} style={{height:`${w.qty/max*100}%`}}/></div></div><strong>Tuần {i+1}</strong><small>{shortDate(w.start)}</small></div>)}</div></div>
    <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo sản phẩm trong cả kỳ</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th></tr></thead><tbody>{[...result.ket_qua].sort((a,b)=>sum(b.ket_qua).qty-sum(a.ket_qua).qty).map(p=>{const t=sum(p.ket_qua);return <tr key={p.ma_san_pham}><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]??p.ma_san_pham}</td><td>{fmt(t.lo)}</td><td><b className="db-blue-value">{fmt(t.qty)}</b></td><td>{fmt(t.hi)}</td></tr>})}</tbody></table></div></div>
    <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo theo tuần</h3><p>Nhấn vào tuần để xem từng sản phẩm.</p></div><button className="db-outline-button" onClick={()=>setExpanded(expanded.length===weeks.length?[]:weeks.map(w=>w.start))}>{expanded.length===weeks.length?'Thu gọn tất cả':'Mở rộng tất cả'}</button></div>
    <div className="db-week-table"><div className="db-week-header db-bounds-grid"><span>Tuần</span><span>Dịp lễ</span><span>Cận dưới</span><span>Tổng dự báo</span><span>Cận trên</span><span/></div>{weeks.map((w,i)=><div key={w.start}><button type="button" className="db-week-row db-bounds-grid" aria-expanded={expanded.includes(w.start)} onClick={()=>setExpanded(old=>old.includes(w.start)?old.filter(x=>x!==w.start):[...old,w.start])}><span className="db-week-name"><b>Tuần {i+1}</b><small>{fmtDate(w.start)} – {fmtDate(w.end)}</small></span><span>{w.holidays.join(', ')||'—'}</span><strong>{fmt(w.lo)}</strong><strong className="db-blue-value">{fmt(w.qty)}</strong><strong>{fmt(w.hi)}</strong><Icon name={expanded.includes(w.start)?'down':'right'}/></button>{expanded.includes(w.start)&&<div className="db-week-expanded"><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th><th>Khối lượng (kg)</th></tr></thead><tbody>{w.rows.map(({p,w:d})=><Fragment key={p.ma_san_pham}><tr><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]}</td><td>{fmt(d.can_duoi)}</td><td className="db-blue-value">{fmt(d.so_luong_du_bao)}</td><td>{fmt(d.can_tren)}</td><td>{fmt(d.so_luong_du_bao_kg)}</td></tr><tr><td colSpan={5}><ForecastExplanation d={d}/></td></tr></Fragment>)}</tbody></table></div></div>}</div>)}</div></div>
    {result.canh_bao?.map((warning,i)=><p key={i} className="db-warning">{warning}</p>)}
    <p className="db-footer-note">Cận dưới và cận trên tổng hợp là phép cộng các cận riêng lẻ, không phải khoảng dự báo 80% của tổng. Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}.</p>
  </div>;
}
/* ---------- trang ---------- */
export default function DuBaoNhuCauPage({
  tenSanPham = {},
  mode = "du-bao",
}: Props) {
  const { can } = useAuth();
  const tab = mode;
  const [soTuan, setSoTuan] = useState<SoTuanDuBao>(4);
  const [products, setProducts] = useState<SanPhamDuBao[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [productDropdown, setProductDropdown] = useState(false);
  const [weekDropdown, setWeekDropdown] = useState(false);
  const [result, setResult] = useState<DuBaoResponse | null>(null);

//   const [accountId, setAccountId] = useState("");
//   const { can } = useAuth();
//   const canRun = can('DU_BAO_RUN');

//   const [result, setResult] =
//     useState<DuBaoResponse | null>(null);
  const [history, setHistory] = useState<LichSuDuBao[]>([]);
  const [historyQuery, setHistoryQuery] = useState("");
  const [historyPage, setHistoryPage] = useState(1);
  const [historyPageSize, setHistoryPageSize] = useState(7);
  const [historyDetail, setHistoryDetail] =
    useState<DuBaoResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [productsLoading, setProductsLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const productDropdownRef = useRef<HTMLDivElement>(null);
  const weekDropdownRef = useRef<HTMLDivElement>(null);
  const resultAnchorRef = useRef<HTMLDivElement>(null);
  // Tính lại mỗi lần render để luôn đúng khi qua tuần mới.
  const startDate = nextMonday();
  const endDate = addDays(startDate, soTuan * 7 - 1);
  const allSelected =
    products.length > 0 && selectedIds.length === products.length;
  const someSelected = selectedIds.length > 0 && !allSelected;
  const names = useMemo(() => {
    const output = { ...tenSanPham };
    for (const product of products) {
      output[product.ma] = product.ten;
    }
    return output;
  }, [products, tenSanPham]);
  useEffect(() => {
    let active = true;
    async function load() {
      const [catalogResult, historyResult] =
        await Promise.allSettled([
          laySanPhamDuBao(),
          layLichSuDuBao(),
        ]);
      if (!active) return;
      if (catalogResult.status === "fulfilled") {
        const catalog = catalogResult.value;
        setProducts(catalog);
        setSelectedIds(catalog.map(product => product.ma));
      } else {
        setError(
          catalogResult.reason instanceof Error
            ? catalogResult.reason.message
            : "Không tải được danh sách sản phẩm.",
        );
      }
      if (historyResult.status === "fulfilled") {
        setHistory(historyResult.value);
      } else {
        setHistoryError(historyResult.reason instanceof Error
          ? historyResult.reason.message : "Không tải được lịch sử dự báo.");
      }
      setProductsLoading(false);
      setLoading(false);
    }
    void load();
    return () => {
      active = false;
    };
  }, []);
  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      const target = event.target as Node;
      if (!productDropdownRef.current?.contains(target)) {
        setProductDropdown(false);
      }
      if (!weekDropdownRef.current?.contains(target)) {
        setWeekDropdown(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
    };
  }, []);
  useEffect(() => {
    if (!running) {
      setElapsed(0);
      return;
    }
    const timer = window.setInterval(() => {
      setElapsed(value => value + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [running]);
  function toggleProduct(id: string) {
    setSelectedIds(current =>
      current.includes(id)
        ? current.filter(item => item !== id)
        : [...current, id],
    );
  }
  async function reloadHistory() {
    setHistoryLoading(true);
    setHistoryError("");
    try {
      setHistory(await layLichSuDuBao());
    } catch (cause) {
      setHistoryError(
        cause instanceof Error
          ? cause.message
          : "Không tải được lịch sử dự báo.",
      );
    } finally {
      setHistoryLoading(false);
    }
  }
  async function runForecast() {
    if (running) return;
    if (selectedIds.length === 0) {
      setError("Vui lòng chọn ít nhất một sản phẩm.");
      return;
    }
    setRunning(true);
    setError("");
    setProductDropdown(false);
    setWeekDropdown(false);
    try {
      const response = await chayDuBaoTheoYeuCau({
        so_tuan_du_bao: soTuan,
        ma_san_pham: selectedIds,
      });
      setResult(response);
      void reloadHistory();
      window.setTimeout(() => {
        resultAnchorRef.current?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 120);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Không thể chạy dự báo.",
      );
    } finally {
      setRunning(false);
    }
  }
  async function viewHistory(id: string) {
    setDetailLoading(true);
    setHistoryError("");
    try {
      setHistoryDetail(await layChiTietDuBao(id));
    } catch (cause) {
      setHistoryError(
        cause instanceof Error
          ? cause.message
          : "Không tải được chi tiết dự báo.",
      );
    } finally {
      setDetailLoading(false);
    }
  }
  const filteredHistory = useMemo(() => {
    const query = historyQuery.trim().toLowerCase();
    if (!query) return history;
    return history.filter(item =>
      [
        item.ma_lich_su_du_bao,
        item.ho_ten_nguoi_thuc_hien,
        item.nguoi_thuc_hien,
        item.trang_thai,
      ]
        .filter(Boolean)
        .some(value => String(value).toLowerCase().includes(query)),
    );
  }, [history, historyQuery]);
  const pickerLabel = productsLoading
    ? "Đang tải sản phẩm..."
    : selectedIds.length === 0
      ? "Chưa chọn sản phẩm"
      : allSelected
        ? `Tất cả sản phẩm (${products.length})`
        : `Đã chọn ${selectedIds.length}/${products.length} sản phẩm`;
  return (
    <div className="db-page">
      <main className="db-shell">
        <header className="db-page-header">
          <div className="db-page-icon">
            <Icon name={mode === "du-bao" ? "chart" : "clock"} size={22} />
          </div>
          <div>
            <h1>
              {mode === "du-bao"
                ? "Dự báo nhu cầu sản phẩm"
                : "Lịch sử dự báo"}
            </h1>
            <p>
              {mode === "du-bao"
                ? "Thiết lập, chạy dự báo và xem kết quả nhu cầu sản phẩm."
                : "Tra cứu và xem lại chi tiết các lần dự báo đã thực hiện."}
            </p>
          </div>
        </header>
        <div className="db-content">
          {tab === "du-bao" ? (
            <>
              <section className="db-config">
                <div className="db-config-heading">
                  <h3>Thiết lập dự báo</h3>
                  <p>
                    Chọn số tuần cần dự báo và các sản phẩm. Kỳ dự báo
                    bắt đầu từ tuần kế tiếp ({fmtDate(startDate)}).
                  </p>
                </div>
                <div className="db-config-grid">
                  <div className="db-field">
                    <label id="db-label-weeks">Số tuần dự báo</label>
                    <div
                      className="db-dropdown-wrapper"
                      ref={weekDropdownRef}
                    >
                      <button
                        type="button"
                        className="db-select-trigger"
                        aria-haspopup="listbox"
                        aria-expanded={weekDropdown}
                        aria-labelledby="db-label-weeks"
                        onClick={() => {
                          setWeekDropdown(value => !value);
                          setProductDropdown(false);
                        }}
                      >
                        <span>
                          {soTuan} tuần · {shortDate(startDate)} –{" "}
                          {shortDate(endDate)}
                        </span>
                        <Icon name="down" />
                      </button>
                      {weekDropdown && (
                        <div
                          className="db-dropdown-panel"
                          role="listbox"
                          aria-labelledby="db-label-weeks"
                        >
                          {SO_TUAN.map(weeks => (
                            <button
                              type="button"
                              role="option"
                              aria-selected={weeks === soTuan}
                              key={weeks}
                              className={`db-week-option ${
                                weeks === soTuan ? "selected" : ""
                              }`}
                              onClick={() => {
                                setSoTuan(weeks);
                                setWeekDropdown(false);
                              }}
                            >
                              <span>
                                {weeks === soTuan ? (
                                  <Icon name="check" />
                                ) : (
                                  <i className="db-option-gap" />
                                )}
                                {weeks} tuần
                              </span>
                              <small>
                                {shortDate(startDate)} –{" "}
                                {shortDate(
                                  addDays(startDate, weeks * 7 - 1),
                                )}
                              </small>
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                  <div className="db-field">
                    <label id="db-label-products">
                      Sản phẩm cần dự báo
                    </label>
                    <div
                      className="db-dropdown-wrapper"
                      ref={productDropdownRef}
                    >
                      <button
                        type="button"
                        className="db-select-trigger"
                        aria-haspopup="true"
                        aria-expanded={productDropdown}
                        aria-labelledby="db-label-products"
                        disabled={productsLoading}
                        onClick={() => {
                          setProductDropdown(value => !value);
                          setWeekDropdown(false);
                        }}
                      >
                        <span>{pickerLabel}</span>
                        <Icon name="down" />
                      </button>
                      {productDropdown && (
                        <div className="db-dropdown-panel db-product-dropdown">
                          <label className="db-checkbox-row db-all-products">
                            <input
                              type="checkbox"
                              checked={allSelected}
                              ref={element => {
                                if (element) {
                                  element.indeterminate = someSelected;
                                }
                              }}
                              onChange={() => {
                                setSelectedIds(
                                  allSelected
                                    ? []
                                    : products.map(
                                        product => product.ma,
                                      ),
                                );
                              }}
                            />
                            <b>Tất cả sản phẩm</b>
                            <small>
                              {selectedIds.length}/{products.length}
                            </small>
                          </label>
                          <div className="db-product-options">
                            {products.map(product => (
                              <label
                                className="db-checkbox-row"
                                key={product.ma}
                              >
                                <input
                                  type="checkbox"
                                  checked={selectedIds.includes(
                                    product.ma,
                                  )}
                                  onChange={() =>
                                    toggleProduct(product.ma)
                                  }
                                />
                                <span>
                                  <b>{product.ma}</b> · {product.ten}
                                </span>
                              </label>
                            ))}
                          </div>
                          <div className="db-dropdown-footer">
                            <button
                              type="button"
                              onClick={() =>
                                setSelectedIds(
                                  products.map(item => item.ma),
                                )
                              }
                            >
                              Chọn tất cả
                            </button>
                            <button
                              type="button"
                              onClick={() => setSelectedIds([])}
                            >
                              Bỏ chọn
                            </button>
                            <button
                              type="button"
                              className="db-done-button"
                              onClick={() => setProductDropdown(false)}
                            >
                              Xong
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
                <div className="db-config-footer">
                  <span>
                    <Icon name="calendar" />
                    Dự báo {soTuan} tuần ({fmtDate(startDate)} –{" "}
                    {fmtDate(endDate)}) cho {selectedIds.length} sản
                    phẩm.
                  </span>
                  <button
                    type="button"
                    className="db-primary-button"
                    disabled={
                      !can("du_bao_nhu_cau:CHAY_DU_BAO") ||
                      running ||
                      productsLoading ||
                      selectedIds.length === 0
                    }
                    onClick={() => void runForecast()}
                  >
                    <Icon name="bolt" />
                    {running ? "Đang chạy..." : "Chạy dự báo"}
                  </button>
                </div>
              </section>
              {error && (
                <div className="db-error" role="alert">
                  {error}
                </div>
              )}
              <div ref={resultAnchorRef} />
              {running && (
                <section className="db-progress-panel" aria-live="polite">
                  <h3>Đang chạy dự báo...</h3>
                  <p>
                    Đang huấn luyện và đánh giá Prophet
                    cho {selectedIds.length} sản phẩm. Đã chạy {elapsed}{" "}
                    giây.
                  </p>
                  <div className="db-progress-track">
                    <div className="db-progress-indeterminate" />
                  </div>
                </section>
              )}
              {!running && loading && (
                <p className="db-loading-text">
                  Đang tải kết quả dự báo...
                </p>
              )}
              {!running && !loading && result && (
                <>
                  <ForecastResults
                    key={result.ma_lich_su_du_bao}
                    result={result}
                    names={names}
                  />
                  {can("nhu_cau_nguyen_lieu:XEM") &&
                    result.ma_lich_su_du_bao && (
                      <div className="db-demand-floating-action">
                        <button
                          type="button"
                          className="db-button db-primary"
                          onClick={() =>
                            navigate("/nhu-cau", {
                              forecast: result.ma_lich_su_du_bao,
                            })
                          }
                        >
                          Xem nhu cầu nguyên liệu →
                        </button>
                      </div>
                    )}
                </>
              )}

              {!running && !loading && !result && (
                <div className="db-placeholder">
                  <Icon name="chart" size={28} />
                  <h3>Chưa có kết quả dự báo</h3>


              {/* {running && (
                <div className="db-loading" role="status">
                  <span
                    className="db-spinner"
                    aria-hidden="true"
                  />

                  Đang tính toán dự báo. Kết quả sẽ được cập nhật
                  khi hoàn tất.
                </div>
              )}

              {result ? (
                <>
                  {soTuan !== result.so_tuan_du_bao && (
                    <p className="db-note">
                      Bạn đang chọn {soTuan} tuần. Kết quả bên dưới
                      thuộc lần dự báo {result.so_tuan_du_bao} tuần.
                    </p>
                  )}

                  <ForecastResult
                    key={result.ma_lich_su_du_bao}
                    result={result}
                    tenSanPham={tenSanPham}
                  />
                  {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: result.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
                </>
              ) : (
                <div className="db-empty">
                  <strong>
                    {initialLoading
                      ? "Đang tải kết quả dự báo..."
                      : running
                        ? "Đang tính toán dự báo..."
                        : "Chưa có kết quả dự báo"}
                  </strong>

              */}
                  <p>
                    Chọn số tuần và sản phẩm ở trên rồi nhấn Chạy dự
                    báo để xem kết quả.
                  </p>
                </div>
              )}
            </>
//           ) : viewResult ? (
//             <>
//               <div className="db-view-toolbar">
//                 <button
//                   type="button"
//                   className="db-button"
//                   onClick={() => setViewResult(null)}
//                 >
//                   ← Quay lại lịch sử
//                 </button>

//                 <span>
//                   Chi tiết lần dự báo{" "}
//                   <strong>
//                     {viewResult.ma_lich_su_du_bao}
//                   </strong>
//                 </span>
//               </div>

//               <ForecastResult
//                 key={viewResult.ma_lich_su_du_bao}
//                 result={viewResult}
//                 tenSanPham={tenSanPham}
//               />
//               {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: viewResult.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
//             </>
          ) : (
            <section className="db-history-section">
              {historyDetail || detailLoading ? (
                <>
                  <div className="db-section-heading">
                    <div>
                      <h3>
                        Chi tiết lần chạy{" "}
                        {historyDetail?.ma_lich_su_du_bao ?? ""}
                      </h3>
                      <p>Xem lại kết quả đã lưu của lần dự báo này.</p>
                    </div>
                    <button
                      type="button"
                      className="db-outline-button"
                      onClick={() => setHistoryDetail(null)}
                    >
                      <Icon name="left" size={14} />
                      Quay lại danh sách
                    </button>
                  </div>
                  {historyError && (
                    <div className="db-error" role="alert">
                      {historyError}
                    </div>
                  )}
                  {detailLoading && (
                    <p className="db-loading-text">
                      Đang tải chi tiết dự báo...
                    </p>
                  )}
                  {!detailLoading && historyDetail && (
                    <>
                      <ForecastResults
                        key={historyDetail.ma_lich_su_du_bao}
                        result={historyDetail}
                        names={names}
                      />
                      {can("nhu_cau_nguyen_lieu:XEM") &&
                        historyDetail.ma_lich_su_du_bao && (
                          <div
                            style={{
                              display: "flex",
                              justifyContent: "flex-end",
                              marginTop: 20,
                            }}
                          >
                            <button
                              type="button"
                              className="db-button db-primary"
                              onClick={() =>
                                navigate("/nhu-cau", {
                                  forecast: historyDetail.ma_lich_su_du_bao,
                                })
                              }
                            >
                              Xem nhu cầu nguyên liệu →
                            </button>
                          </div>
                        )}
                    </>
                  )}
                </>
              ) : (
                <>
                  <div className="db-section-heading">
                    <div>
                      <h3>Lịch sử các lần dự báo</h3>
                      <p>
                        Chọn Xem để mở lại kết quả đã lưu, giao diện
                        giống hệt lúc vừa chạy.
                      </p>
                    </div>
                  </div>
                  <input
                    type="search"
                    className="db-history-search"
                    aria-label="Tìm trong lịch sử"
                    placeholder="Tìm theo mã, người thực hiện..."
                    value={historyQuery}
                    onChange={event => {
                      setHistoryQuery(event.target.value);
                      setHistoryPage(1);
                    }}
                  />
                  {historyError && (
                    <div className="db-error" role="alert">
                      {historyError}
                    </div>
                  )}
                  <SharedDataTable
                    rows={filteredHistory}
                    columns={[
                      { key: "code", title: "Mã lần chạy", render: item => <b>{item.ma_lich_su_du_bao}</b> },
                      { key: "date", title: "Thời gian chạy", render: item => dateTime(item.thoi_gian_chay) },
                      { key: "user", title: "Người thực hiện", render: item => item.ho_ten_nguoi_thuc_hien || item.nguoi_thuc_hien || "—" },
                      { key: "weeks", title: "Số tuần", render: item => `${item.so_tuan_du_bao} tuần` },
                      { key: "products", title: "Sản phẩm", render: item => fmt(item.tong_san_pham) },
                      { key: "status", title: "Trạng thái", render: item => <span className="db-status-success">{item.trang_thai}</span> },
                      { key: "actions", title: "", align: "center", render: item => (
                        <button type="button" className="db-text-button" onClick={() => void viewHistory(item.ma_lich_su_du_bao)}>Xem</button>
                      ) },
                    ]}
                    rowKey={item => item.ma_lich_su_du_bao}
                    total={filteredHistory.length}
                    page={historyPage}
                    pageSize={historyPageSize}
                    onPageChange={setHistoryPage}
                    onPageSizeChange={size => { setHistoryPageSize(size); setHistoryPage(1); }}
                    loading={historyLoading}
                    loadingMessage="Đang tải lịch sử..."
                    emptyMessage={history.length === 0 ? "Chưa có lịch sử dự báo." : "Không có lần chạy nào khớp từ khóa."}
                  />
                </>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
