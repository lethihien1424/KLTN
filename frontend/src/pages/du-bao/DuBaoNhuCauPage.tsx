// // // ///D:\KLTN_final1\KLTN\frontend\src\pages\du-bao\DuBaoNhuCauPage.tsx

// // import {
// //   Fragment,
// //   useEffect,
// //   useMemo,
// //   useRef,
// //   useState,
// // } from "react";
// // import SharedDataTable from "../../components/common/SharedDataTable";
// // import {
// //   chayDuBaoTheoYeuCau,
// //   layChiTietDuBao,
// //   layLichSuDuBao,
// //   laySanPhamDuBao,
// //   type ChiTietDuBao,
// //   type DuBaoResponse,
// //   type LichSuDuBao,
// //   type SanPhamDuBao,
// //   type SoTuanDuBao,
// // } from "../../services/duBaoService";

// // // import { getMe } from "../../services/authService";
// // import { useAuth } from "../../auth/AuthContext";
// // import { navigate } from "../../routes/navigation";

// // // import "../../../public/DuBaoNhuCau.css";
// // type Props = {
// //   tenSanPham?: Record<string, string>;
// //   mode?: Tab;
// // };
// // type Tab = "du-bao" | "lich-su";
// // const SO_TUAN: SoTuanDuBao[] = Array.from({length: 52}, (_, i) => i + 1);
// // /* ---------- định dạng ---------- */
// // const nf = new Intl.NumberFormat("vi-VN", {
// //   maximumFractionDigits: 2,
// // });
// // function fmt(value: number | null | undefined): string {
// //   return value == null || !Number.isFinite(value)
// //     ? "—"
// //     : nf.format(value);
// // }
// // function fmtDate(value?: string | null): string {
// //   if (!value) return "—";
// //   const [year, month, day] = value.slice(0, 10).split("-");
// //   return `${day}/${month}/${year}`;
// // }
// // function shortDate(value: string): string {
// //   const [, month, day] = value.slice(0, 10).split("-");
// //   return `${day}/${month}`;
// // }
// // function dateTime(value: string): string {
// //   const parsed = new Date(value);
// //   if (Number.isNaN(parsed.getTime())) {
// //     return value;
// //   }
// //   return new Intl.DateTimeFormat("vi-VN", {
// //     dateStyle: "short",
// //     timeStyle: "short",
// //     timeZone: "Asia/Ho_Chi_Minh",
// //   }).format(parsed);
// // }
// // function addDays(value: string, days: number): string {
// //   const parsed = new Date(`${value}T00:00:00Z`);
// //   parsed.setUTCDate(parsed.getUTCDate() + days);
// //   return parsed.toISOString().slice(0, 10);
// // }
// // // Thứ Hai tuần kế tiếp (giờ Việt Nam) — khớp logic backend.
// // function nextMonday(): string {
// //   const parts = new Intl.DateTimeFormat("en-CA", {
// //     timeZone: "Asia/Ho_Chi_Minh",
// //     year: "numeric",
// //     month: "2-digit",
// //     day: "2-digit",
// //   }).formatToParts(new Date());
// //   const part = (type: string) => parts.find(p => p.type === type)?.value;
// //   const today = `${part("year")}-${part("month")}-${part("day")}`;
// //   const date = new Date(`${today}T00:00:00Z`);
// //   const weekday = date.getUTCDay();
// //   const daysToMonday = ((8 - weekday) % 7) || 7;
// //   return addDays(today, daysToMonday);
// // }
// // /* ---------- icon (SVG nội tuyến, không cần thư viện) ---------- */
// // const ICON = {
// //   chart: "M3 3v18h18 M7 15l4-5 3 3 5-6",
// //   bolt: "M13 2 4 14h7l-1 8 9-12h-7z",
// //   clock: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 7v5l3 2",
// //   down: "m6 9 6 6 6-6",
// //   right: "m9 18 6-6-6-6",
// //   left: "m15 18-6-6 6-6",
// //   check: "m5 12 5 5 9-10",
// //   search: "M4 11a7 7 0 1 0 14 0a7 7 0 1 0-14 0 M20 20l-3.5-3.5",
// //   calendar: "M4 6h16v14H4z M4 10h16 M8 3v4 M16 3v4",
// //   minus: "M6 12h12",
// // } as const;
// // function Icon({
// //   name,
// //   size = 16,
// // }: {
// //   name: keyof typeof ICON;
// //   size?: number;
// // }) {
// //   return (
// //     <svg
// //       width={size}
// //       height={size}
// //       viewBox="0 0 24 24"
// //       fill="none"
// //       stroke="currentColor"
// //       strokeWidth={2}
// //       strokeLinecap="round"
// //       strokeLinejoin="round"
// //       aria-hidden="true"
// //     >
// //       <path d={ICON[name]} />
// //     </svg>
// //   );
// // }
// // function ExplanationChart({points, date, zero = false}: {points: {date:string;value:number;actual?:number}[]; date:string; zero?:boolean}) {
// //   if (!points.length) return null;
// //   const values = points.flatMap(p=>p.actual===undefined?[p.value]:[p.value,p.actual]);
// //   const lo = Math.min(...values, ...(zero?[0]:[]));
// //   const hi = Math.max(...values, ...(zero?[0]:[]));
// //   const range = Math.max(1,hi-lo);
// //   const yTicks = zero ? [...new Set([lo,0,hi])].sort((a,b)=>a-b) : [lo,(lo+hi)/2,hi];
// //   const xx = (i:number)=>56+i*610/Math.max(1,points.length-1);
// //   const yy = (v:number)=>22+(hi-v)*150/range;
// //   const selected=points.findIndex(p=>p.date===date);
// //   const ticks=[0,Math.floor((points.length-1)/2),points.length-1];
// //   return <div className="db-explain-chart"><svg viewBox="0 0 690 210" role="img" aria-label={zero?'Biểu đồ ảnh hưởng mùa vụ':'Biểu đồ xu hướng và nhu cầu lịch sử'}>
// //     {yTicks.map((v,i)=><g key={i}><line x1="56" x2="666" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="49" y={yy(v)+4} textAnchor="end">{Math.round(v)}</text></g>)}
// //     {zero && <line x1="56" x2="666" y1={yy(0)} y2={yy(0)} stroke="#64748b" strokeDasharray="5 4"/>}
// //     <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={points.map((p,i)=>`${xx(i)},${yy(p.value)}`).join(' ')}/>
// //     {points.map((p,i)=>p.actual!==undefined?<circle key={i} cx={xx(i)} cy={yy(p.actual)} r="3" fill="#94a3b8"><title>{fmtDate(p.date)}: {fmt(p.actual)} gói thực tế</title></circle>:null)}
// //     {selected>=0&&<g><line x1={xx(selected)} x2={xx(selected)} y1="15" y2="178" stroke="#2563eb" strokeDasharray="4 4"/><circle cx={xx(selected)} cy={yy(points[selected].value)} r="5" fill="#2563eb"><title>{fmtDate(date)}: {fmt(points[selected].value)} gói</title></circle></g>}
// //     {[...new Set(ticks)].map(i=><text key={i} x={xx(i)} y="197" textAnchor="middle">{shortDate(points[i].date)}</text>)}
// //   </svg><p>{zero?'Đường xanh: số gói tăng hoặc giảm do mùa vụ. Đường đứt ngang: không tác động.':'Đường xanh: xu hướng Prophet. Chấm xám: nhu cầu thực tế trong lịch sử.'} {selected>=0?'Đường đứng đánh dấu tuần đang xem.':''}</p></div>;
// // }
// // // Minh họa độ dốc bằng ba mốc liên tiếp trên đường xu hướng đã học.
// // function TrendSlopeVisual({detail, index}: {detail: NonNullable<NonNullable<ChiTietDuBao["giai_thich"]>["trend_detail"]>; index: number}) {
// //   const {k,m,start,time_scale_days:duration,y_scale:scale,floor,changes}=detail;
// //   const cp=changes[index];
// //   if(!cp || !Number.isFinite(duration) || duration<=0 || !Number.isFinite(scale) || scale<=0) return null;
// //   const left=changes[index-1]?.s ?? 0;
// //   const right=changes[index+1]?.s ?? 1;
// //   if(!(left<cp.s && cp.s<right)) return <p>Không đủ hai đoạn xu hướng có độ dài dương để minh họa điểm này.</p>;
// //   // Tái biểu diễn chính đường tuyến tính từng đoạn từ các hệ số đã lưu.
// //   // Không dùng số lượng bán thực tế, không huấn luyện hoặc thay đổi dự báo.
// //   const at=(t:number)=> (k*t+m+changes.reduce((sum,p)=>sum+Math.max(0,t-p.s)*p.delta,0))*scale+floor;
// //   const before=k+changes.slice(0,index).reduce((sum,p)=>sum+p.delta,0);
// //   const after=before+cp.delta;
// //   const toWeekly=scale*7/duration;
// //   const w1=(cp.s-left)*duration/7, w2=(right-cp.s)*duration/7;
// //   const y0=at(left), y1=at(cp.s), y2=at(right);
// //   // Dùng độ dốc gốc để bảo toàn độ chính xác khi delta rất nhỏ.
// //   const r1=before*toWeekly, r2=after*toWeekly, change=cp.delta*toWeekly;
// //   const n=(v:number,digits=4)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits,useGrouping:false}).format(v===0?0:v);
// //   const precise=(v:number)=>v===0?'0':Math.abs(v)<1e-8?v.toExponential(9).replace('.',','):new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:15,useGrouping:false}).format(v);
// //   const dates=[changes[index-1]?.date ?? start, cp.date, changes[index+1]?.date ?? addDays(start,duration)];
// //   const vals=[y0,y1,y2];
// //   const lo=Math.min(...vals), hi=Math.max(...vals);
// //   const padding=Math.max((hi-lo)*0.18,0.01);
// //   const low=lo-padding, high=hi+padding;
// //   const xx=[78,78+534*w1/(w1+w2),612];
// //   const yy=(v:number)=>24+150*(high-v)/(high-low);
// //   const ticks=Array.from({length:4},(_,i)=>low+(high-low)*i/3);
// //   const fraction=(a:number,b:number,w:number)=><span className="db-math-fraction"><span>{precise(b)} − {precise(a)}</span><span>{n(w,8)}</span></span>;
// //   return <div className="db-slope-visual">
// //     <p>Chọn điểm thay đổi ở trên để xem đoạn xu hướng ngay trước và ngay sau điểm đó. Tốc độ là số gói xu hướng tăng hoặc giảm trung bình mỗi tuần trên từng đoạn.</p>
// //     <div className="db-explain-chart db-slope-chart"><svg viewBox="0 0 690 245" role="img" aria-label="Hai đoạn đường xu hướng trước và sau điểm thay đổi">
// //       {ticks.map((v,i)=><g key={i}><line x1="78" x2="612" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="68" y={yy(v)+4} textAnchor="end">{n(v,3)}</text></g>)}
// //       <line x1="78" x2="612" y1="182" y2="182" stroke="#94a3b8"/>
// //       <line x1={xx[1]} x2={xx[1]} y1={yy(y1)} y2="182" stroke="#b45309" strokeDasharray="5 4"/>
// //       <path d={`M${xx[0]} ${yy(y0)} L${xx[1]} ${yy(y1)}`} stroke="#64748b" strokeWidth="3" fill="none"/>
// //       <path d={`M${xx[1]} ${yy(y1)} L${xx[2]} ${yy(y2)}`} stroke="#2563eb" strokeWidth="3" fill="none"/>
// //       {vals.map((v,i)=><g key={i}><circle cx={xx[i]} cy={yy(v)} r={i===1?6:4} fill={i===1?'#b45309':i===0?'#64748b':'#2563eb'}><title>{fmtDate(dates[i])}: {precise(v)} gói</title></circle><text x={xx[i]} y={yy(v)-11} textAnchor={i===0?'start':i===2?'end':'middle'}>{n(v,4)}</text><text x={xx[i]} y="202" textAnchor={i===0?'start':i===2?'end':'middle'}>{fmtDate(dates[i])}</text></g>)}
// //       <text x={xx[1]} y="222" textAnchor="middle" className="db-slope-cp">Điểm thay đổi {index+1}</text>
// //       <text x="345" y="240" textAnchor="middle">Thời gian</text>
// //       <text x="10" y="13">Gói</text>
// //     </svg><div className="db-slope-legend"><span><i/> Trước điểm thay đổi</span><span><i/> Sau điểm thay đổi</span></div><p>Đường biểu diễn được dựng từ hệ số Prophet đã lưu. Trục tung tự điều chỉnh để dễ quan sát; rê chuột vào điểm để xem số gói chi tiết.</p></div>
// //     <div className="db-history-table-wrap"><table className="db-history-table db-slope-table"><thead><tr><th>Giai đoạn</th><th>Xu hướng đầu (gói)</th><th>Xu hướng cuối (gói)</th><th>Số tuần</th><th>Tốc độ (gói/tuần)</th></tr></thead><tbody>
// //       <tr><td>{fmtDate(dates[0])} – {fmtDate(dates[1])}</td><td>{precise(y0)}</td><td>{precise(y1)}</td><td>{n(w1,8)}</td><td>{precise(r1)}</td></tr>
// //       <tr><td>{fmtDate(dates[1])} – {fmtDate(dates[2])}</td><td>{precise(y1)}</td><td>{precise(y2)}</td><td>{n(w2,8)}</td><td>{precise(r2)}</td></tr>
// //     </tbody></table></div>
// //     <div className="db-slope-cards">
// //       <div><h5>Tốc độ trước điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y0,y1,w1)} ≈ {precise(r1)} gói/tuần</div></div>
// //       <div><h5>Tốc độ sau điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y1,y2,w2)} ≈ {precise(r2)} gói/tuần</div></div>
// //     </div>
// //     <h5>Mức thay đổi tốc độ</h5>
// //     <div className="db-formula db-math-wrap">δ (gói/tuần) = Tốc độ sau − Tốc độ trước<br/>{precise(r2)} − ({precise(r1)}) ≈ {precise(change)} gói/tuần</div>
// //     <p>Để đưa vào công thức Prophet, đổi tốc độ từ gói/tuần về thang chuẩn hóa của mô hình.</p>
// //     <div className="db-formula db-math-wrap">δ<sub>{index+1}</sub> ≈ {precise(change)} × <span className="db-math-fraction"><span>{n(duration,8)}</span><span>7 × {precise(scale)}</span></span> ≈ {precise(cp.delta)}</div>
// //     <p className="db-explain-note">Các phép chia và phép trừ minh họa độ dốc của đường xu hướng đã học, không phải cách tự huấn luyện lại δ. Giá trị đưa vào công thức cuối cùng là δ gốc từ Prophet. Số hiển thị được rút gọn nên có thể có sai số nhỏ khi tính tay.</p>
// //   </div>;
// // }

// // // Chỉ diễn giải kết quả đã được Prophet huấn luyện; không fit lại hoặc dự báo lại.
// // function TrendCalculation({d}: {d: ChiTietDuBao}) {
// //   const detail = d.giai_thich?.trend_detail;
// //   const changes = detail?.changes ?? [];
// //   const [selected, setSelected] = useState<number | null>(null);
// //   const [onlyChanged, setOnlyChanged] = useState(false);
// //   const defaultIndex = changes.reduce((best, p, i) =>
// //     Math.abs(p.delta) > Math.abs(changes[best]?.delta ?? 0) ? i : best, 0);
// //   const index = selected != null && selected >= 0 && selected < changes.length ? selected : defaultIndex;
// //   const cp = changes[index];
// //   if (!detail || !d.giai_thich) return <p>Lần chạy này chưa lưu các hệ số xu hướng. Chạy dự báo mới để xem cách tính.</p>;
// //   const x = d.giai_thich;
// //   const {k, m, t, start, time_scale_days: duration, y_scale: scale, floor} = detail;
// //   // Hiển thị nhiều chữ số có nghĩa để không biến các hệ số rất nhỏ thành 0.
// //   const f = (v: number) => {
// //     if (!Number.isFinite(v)) return '—';
// //     if (v === 0) return '0';
// //     if (Math.abs(v) < 0.000001) return v.toExponential(7).replace('.', ',');
// //     return new Intl.NumberFormat('vi-VN', {maximumSignificantDigits: 11, useGrouping: false}).format(v);
// //   };
// //   const dsMax = addDays(start, duration);
// //   const dayDiff = (a: string, b: string) => (Date.parse(a + 'T00:00:00Z') - Date.parse(b + 'T00:00:00Z')) / 86400000;
// //   const days = dayDiff(d.tu_ngay, start);
// //   const sumDelta = changes.reduce((sum, p) => sum + (p.active ? p.delta : 0), 0);
// //   const sumGamma = changes.reduce((sum, p) => sum + (p.active ? p.gamma : 0), 0);
// //   const normalized = (k + sumDelta)*t + (m + sumGamma);
// //   const reconstructed = normalized*scale + floor;
// //   const agrees = Math.abs(reconstructed-x.trend) <= 1e-6 + 1e-8*Math.abs(x.trend);
// //   const rounded = Math.sign(x.trend)*Math.floor(Math.abs(x.trend)+0.5);
// //   const formula = <span>g(t) = (k + a(t)<sup>T</sup>δ)t + (m + a(t)<sup>T</sup>γ)</span>;
// //   return <div className="db-trend-calculation">
// //     <h4>Cách tính xu hướng</h4>
// //     <p>Prophet sử dụng xu hướng tuyến tính theo từng đoạn. Các hệ số dưới đây được lấy từ chính mô hình đã huấn luyện, không tính lại bằng hồi quy tuyến tính đơn giản.</p>
// //     <div className="db-trend-step"><h5>Bước 1. Công thức xu hướng Prophet</h5>
// //       <div className="db-formula">{formula}</div>
// //       <p>Trong công thức, k là tốc độ ban đầu, m là mức xu hướng ban đầu, t là thời gian chuẩn hóa, δ là mức điều chỉnh tốc độ, a(t) xác định điểm đã đi qua và γ giữ đường xu hướng nối liền.</p>
// //     </div>
// //     <div className="db-trend-step"><h5>Bước 2. Xác định thời gian chuẩn hóa (t)</h5>
// //       <div className="db-history-table-wrap"><table className="db-history-table"><tbody>
// //         <tr><td>Tuần đầu huấn luyện (ds<sub>min</sub>)</td><td>{fmtDate(start)}</td></tr>
// //         <tr><td>Tuần cuối huấn luyện (ds<sub>max</sub>)</td><td>{fmtDate(dsMax)}</td></tr>
// //         <tr><td>Tuần dự báo (ds)</td><td>{fmtDate(d.tu_ngay)}</td></tr>
// //         <tr><td>Độ dài thời gian huấn luyện</td><td>{fmt(duration)} ngày</td></tr>
// //       </tbody></table></div>
// //       <div className="db-formula">t = <span className="db-math-fraction"><span>ds − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span> = <span className="db-math-fraction"><span>{fmtDate(d.tu_ngay)} − {fmtDate(start)}</span><span>{fmtDate(dsMax)} − {fmtDate(start)}</span></span></div>
// //       <div className="db-formula">t = <span className="db-math-fraction"><span>{days}</span><span>{duration}</span></span> ≈ {f(t)}</div>
// //       <p>Ngày được đổi về số để mô hình tính toán. Trong giai đoạn huấn luyện t từ 0 đến 1; tuần dự báo nằm sau lịch sử nên t lớn hơn 1.</p>
// //     </div>
// //     <div className="db-trend-step"><h5>Bước 3. Xác định điểm thay đổi xu hướng</h5>
// //       <p>Prophet mặc định chọn tối đa 25 mốc tiềm năng, phân bố trong 80% đầu các quan sát lịch sử. Khi huấn luyện, mô hình xác định mức thay đổi tốc độ tại từng mốc. Lần chạy này có {changes.length} điểm được lưu.</p>
// //       {cp ? <><label className="db-trend-label">Chọn điểm để xem cách tính s, δ, a(t), γ</label>
// //         <select className="db-trend-select" aria-label="Chọn điểm thay đổi xu hướng" value={index} onChange={e=>setSelected(Number(e.target.value))}>{changes.map((p,j)=><option key={j} value={j}>Điểm {j+1} — {fmtDate(p.date)}</option>)}</select>
// //         <div className="db-formula">s<sub>j</sub> = <span className="db-math-fraction"><span>Ngày changepoint − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span></div>
// //         <div className="db-formula">s<sub>{index+1}</sub> = <span className="db-math-fraction"><span>{fmtDate(cp.date)} − {fmtDate(start)}</span><span>{duration}</span></span> = <span className="db-math-fraction"><span>{dayDiff(cp.date,start)}</span><span>{duration}</span></span> ≈ {f(cp.s)}</div>
// //         <p>s<sub>{index+1}</sub> là vị trí chuẩn hóa của ngày {fmtDate(cp.date)}, không phải số gói thay đổi.</p>
// //       </>:<p>Không có điểm thay đổi được lưu. Xu hướng được tính từ k và m.</p>}
// //     </div>
// //     <div className="db-trend-step"><h5>Bước 4. Xác định k, m và δ</h5>
// //       <div className="db-trend-metrics"><div><small>Tốc độ ban đầu k</small><b>{f(k)}</b></div><div><small>Mức xu hướng ban đầu m</small><b>{f(m)}</b></div></div>
// //       <p>Mỗi quan sát lịch sử gồm t<sub>i</sub> (thời gian chuẩn hóa của tuần i) và y<sub>i</sub> (lượng tiêu thụ tuần i đã chuẩn hóa). Prophet dùng hàm fit() để tối ưu k, m, δ cùng mùa vụ và ngày lễ sao cho kết quả phù hợp với lịch sử và hạn chế thay đổi quá mức. k và m trên là giá trị sau huấn luyện.</p>
// //       {cp && <><h5>Mức thay đổi tốc độ tại điểm {index+1} – {fmtDate(cp.date)}</h5>
// //         <div className="db-formula">δ<sub>j</sub> = k<sub>sau</sub> − k<sub>trước</sub></div>
// //         <TrendSlopeVisual detail={detail} index={index}/>
// //       </>}
// //     </div>
// //     <div className="db-trend-step"><h5>Bước 5. Xác định biến chỉ báo a(t) và hệ số γ</h5>
// //       <div className="db-formula">a<sub>j</sub>(t) = <span className="db-math-cases"><span>0, nếu t &lt; s<sub>j</sub></span><span>1, nếu t ≥ s<sub>j</sub></span></span></div>
// //       {cp && <><div className="db-formula">{f(t)} {cp.active?'≥':'<'} {f(cp.s)} ⇒ a<sub>{index+1}</sub>(t) = {cp.active?1:0}</div>
// //         <p>Điểm đã đi qua được tính vào công thức; nếu δ bằng 0 thì điểm đó không làm thay đổi tốc độ.</p></>}
// //       <div className="db-formula">γ<sub>j</sub> = −s<sub>j</sub>δ<sub>j</sub></div>
// //       {cp && <div className="db-formula">γ<sub>{index+1}</sub> ≈ −{f(cp.s)} × ({f(cp.delta)}) ≈ {f(cp.gamma)}</div>}
// //       <p>γ giúp hai đoạn xu hướng nối liền tại điểm thay đổi tốc độ.</p>
// //       <details className="db-technical"><summary>Xem toàn bộ {changes.length} điểm và hệ số <Icon name="down"/></summary>
// //         <label className="db-trend-check"><input type="checkbox" checked={onlyChanged} onChange={e=>setOnlyChanged(e.target.checked)}/> Chỉ xem điểm có δ khác 0</label>
// //         <div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Điểm</th><th>Ngày</th><th>s</th><th>δ</th><th>a(t)</th><th>γ</th></tr></thead><tbody>{changes.map((p,j)=>({p,j})).filter(({p})=>!onlyChanged||p.delta!==0).map(({p,j})=><tr key={j}><td><button type="button" className="db-trend-point" onClick={()=>setSelected(j)} aria-pressed={j===index}>{j+1}</button></td><td>{fmtDate(p.date)}</td><td>{f(p.s)}</td><td>{f(p.delta)}</td><td>{p.active?1:0}</td><td>{f(p.gamma)}</td></tr>)}</tbody></table></div>
// //         <p>Bộ lọc chỉ thay đổi danh sách hiển thị, không loại bỏ hệ số khỏi phép tính.</p>
// //       </details>
// //     </div>
// //     <div className="db-trend-step"><h5>Bước 6. Thay số và tính xu hướng</h5>
// //       <p>Chữ T là phép chuyển vị vector. Nhân a(t)<sup>T</sup> với δ hoặc γ nghĩa là nhân từng cặp hệ số rồi cộng lại. Hệ thống xét tất cả {changes.length} điểm, trong đó {changes.filter(p=>p.active).length} điểm đã đi qua.</p>
// //       <div className="db-formula">a(t)<sup>T</sup>δ = ∑ a<sub>j</sub>(t)δ<sub>j</sub> ≈ {f(sumDelta)}</div>
// //       <div className="db-formula">a(t)<sup>T</sup>γ = ∑ a<sub>j</sub>(t)γ<sub>j</sub> ≈ {f(sumGamma)}</div>
// //       <details className="db-technical"><summary>Xem phép cộng từng điểm <Icon name="down"/></summary><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.delta)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumDelta)}</div><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.gamma)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumGamma)}</div></details>
// //       <div className="db-formula">{formula}</div>
// //       <div className="db-formula db-math-wrap">g(t) ≈ ({f(k)} + ({f(sumDelta)})) × {f(t)} + ({f(m)} + ({f(sumGamma)}))<br/>≈ {f(normalized)}</div>
// //       <h5>Quy đổi về đơn vị gói</h5>
// //       <p>Giá trị vừa tính nằm trên thang chuẩn hóa. Prophet lưu hệ số quy đổi y_scale = {f(scale)} gói và mức nền = {f(floor)} gói. Thư viện nhân với hệ số quy đổi rồi cộng mức nền.</p>
// //       <div className="db-formula">{f(normalized)} × {f(scale)} + ({f(floor)}) ≈ {f(reconstructed)} gói</div>
// //       {!agrees&&<p className="db-warning">Không đối chiếu được hệ số lưu trong lần chạy này với xu hướng Prophet. Kết quả chính thức bên dưới vẫn lấy từ Prophet; hãy chạy dự báo mới.</p>}
// //       <div className="db-trend-metrics"><div><small>Xu hướng trước làm tròn (Prophet)</small><b>{f(x.trend)} gói</b></div><div><small>Xu hướng sau làm tròn</small><b className="db-blue-value">{fmt(rounded)} gói</b></div></div>
// //       <p className="db-explain-note">Các hệ số hiển thị được rút gọn để dễ đọc. Phép tính sử dụng giá trị gốc; số lượng dự báo chính thức được làm tròn sau khi cộng xu hướng, mùa vụ và ngày lễ.</p>
// //     </div>
// //   </div>;
// // }

// // function ForecastExplanation({d}: {d: ChiTietDuBao}) {
// //   const x=d.giai_thich;
// //   const decimal=(n:number, digits=2)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(Object.is(n,-0)?0:n);
// //   const rounded=(n:number)=>Math.sign(n)*Math.floor(Math.abs(n)+0.5);
// //   const signed=(n:number)=>{const v=rounded(n);return (v>0?'+':'')+decimal(v,0)};
// //   const precise=(n:number)=>decimal(n,6);
// //   if(!x) return <div className="db-explain-old">Lần dự báo này chưa lưu thông tin giải thích. Chạy dự báo mới để xem cách tính.</div>;
// //   const totalMagnitude=Math.max(1,Math.abs(x.trend)+Math.abs(x.season)+Math.abs(x.holiday));
// //   const percent=x.interval.width*100;
// //   const active=x.holidays.filter(h=>h.indicator!==0);
// //   const tail=(100-percent)/2;
// //   return <details className="db-explain"><summary><span>ⓘ Giải thích kết quả dự báo</span><Icon name="down"/></summary>
// //   <div className="db-explain-body">
// //     <div className="db-explain-intro"><h3>Kết quả này được tính như thế nào?</h3><p>Tuần {fmtDate(d.tu_ngay)} – {fmtDate(d.den_ngay)}. Prophet học từ dữ liệu lịch sử của chính sản phẩm này. Các số gói tóm tắt được làm tròn. Hệ thống lấy các thành phần trực tiếp từ Prophet.</p></div>
// //     {(x.explanation_version??0)<2&&<p className="db-explain-note">Kết quả lịch sử theo cấu hình cũ. Chạy dự báo mới để có biểu đồ và cách gộp ngày lễ theo năm.</p>}
// //     {([{kind:'trend',name:'Xu hướng',value:x.trend,desc:'Mức nhu cầu theo hướng tăng hoặc giảm dài hạn.'},{kind:'season',name:'Mùa vụ',value:x.season,desc:x.seasonal.length?'Phần nhu cầu tăng hoặc giảm theo quy luật lặp lại.':'Mùa vụ chưa được bật trong lần huấn luyện này.'},{kind:'holiday',name:'Ảnh hưởng ngày lễ',value:x.holiday,desc:active.length?'Mức ảnh hưởng đã học của dịp lễ trong tuần.':'Không có hiệu ứng ngày lễ áp dụng trong tuần này.'}]).map(part=><div key={part.kind} className="db-explain-part">
// //       <div className="db-explain-line"><b>{part.name}</b><strong>{part.kind==='trend'?decimal(rounded(part.value),0):signed(part.value)} gói</strong></div>
// //       <p className="db-explain-note">{part.desc}</p>
// //       <details className="db-explain-detail"><summary><span className="db-explain-track"><span className={'db-explain-fill '+part.kind+(part.value<0?' negative':'')} style={{width:`${Math.abs(part.value)/totalMagnitude*100}%`}}/></span><span className="db-explain-button">Xem <Icon name="down" size={15}/></span></summary>
// //       <div className="db-explain-panel">
// //       {part.kind==='trend'&&<><h4>Xu hướng được tính từ đâu?</h4><p>Prophet tìm đường xu hướng phù hợp với lịch sử bằng hàm fit(). Đường này có thể đổi tốc độ ở các điểm thay đổi xu hướng. Đến tuần dự báo, mô hình tiếp tục đoạn đường đã học.</p>
// //       {x.trend_chart?.length?<ExplanationChart points={x.trend_chart} date={d.tu_ngay}/>:<p>Lần dự báo này chưa lưu biểu đồ xu hướng.</p>}
// //       <TrendCalculation d={d}/>
// //       <div className="db-component-result"><span>Nhu cầu theo xu hướng</span><strong>{signed(x.trend)} gói</strong></div></>}
// //       {part.kind==='season'&&<><h4>Mùa vụ ảnh hưởng bao nhiêu gói?</h4><p>Prophet học những biến động lặp lại trong lịch sử. Đường biểu đồ trên 0 nghĩa là tăng thêm nhu cầu so với xu hướng; dưới 0 nghĩa là giảm đi.</p>
// //       {!x.seasonal.length?<p>Mùa vụ không được kích hoạt trong lần chạy này, nên ảnh hưởng bằng 0.</p>:<>{x.season_chart?.length?<ExplanationChart points={x.season_chart} date={d.tu_ngay} zero/>:<p>Lần dự báo này chưa lưu biểu đồ mùa vụ.</p>}<p>{x.seasonal.map(s=>`${['yearly','nam'].includes(s.name)?'Mùa vụ năm':s.name}: chu kỳ ${decimal(s.period)} ngày`).join('; ')}. Prophet sử dụng các sóng sin và cos để học đường biến động này. Mỗi tuần có một vị trí trên đường cong; giá trị tại tuần đó là mức tăng hoặc giảm được mô hình tính sẵn.</p></>}
// //       <div className="db-component-result"><span>Ảnh hưởng mùa vụ tại tuần dự báo</span><strong>{signed(x.season)} gói</strong></div></>}
// //       {part.kind==='holiday'&&<><h4>Ngày lễ ảnh hưởng bao nhiêu gói?</h4><p>Prophet xem những tuần có cùng dịp lễ trong lịch sử. Nhu cầu chưa xét ngày lễ là xu hướng + mùa vụ. Chênh lệch giữa lượng tiêu thụ thực tế và mức này giúp mô hình học ảnh hưởng của ngày lễ.</p>
// //       {active.length===0?<p>Tuần này không có hiệu ứng lễ được áp dụng, nên ảnh hưởng ngày lễ bằng 0 gói.</p>:active.map((h,i)=><section key={i} className="db-holiday-active"><div className="db-explain-line"><b>{h.name}</b><strong>{signed(h.contribution)} gói</strong></div>
// //       {h.observations?.length?<><div className="db-history-table-wrap"><table className="db-history-table db-holiday-simple"><thead><tr><th>Tuần lễ trong lịch sử</th><th>Thực tế (gói)</th><th>Chưa xét ngày lễ (gói)</th><th>Chênh lệch (gói)</th></tr></thead><tbody>{h.observations.map((o,j)=><tr key={j}><td>{fmtDate(o.date)}</td><td>{decimal(o.actual)}</td><td>{decimal(o.baseline)}</td><td>{decimal(o.difference)}</td></tr>)}</tbody></table></div><p>Chênh lệch = Thực tế − (Xu hướng + Mùa vụ).</p><div className="db-formula">{decimal(h.observations[0].actual)} − ({decimal(h.observations[0].baseline)}) ≈ {decimal(h.observations[0].difference)} gói</div></>:<p>{h.observations?'Chưa có tuần lễ cùng tên trong dữ liệu huấn luyện; chưa có quan sát lịch sử để ước lượng ảnh hưởng riêng của dịp này.':'Lần chạy cũ chưa lưu dữ liệu đối chiếu ngày lễ.'}</p>}
// //       <p>Không lấy nguyên chênh lệch của một tuần làm ảnh hưởng ngày lễ. Prophet học mức ảnh hưởng cùng xu hướng, mùa vụ và phần biến động ngẫu nhiên từ toàn bộ lịch sử; một tuần cũng có thể có nhiều dịp lễ.</p>
// //       <div className="db-explain-line"><span>Mức ảnh hưởng đã học (chưa làm tròn)</span><b>{decimal(h.coefficient,4)} gói</b></div>
// //       <p>Tuần dự báo có dịp lễ này nên áp dụng hệ số đã học. Nếu không có dịp lễ thì không cộng hệ số này.</p><div className="db-formula">{decimal(h.coefficient,4)} × {decimal(h.indicator,0)} ≈ {decimal(h.contribution,4)} gói</div></section>)}
// //       <div className="db-component-result"><span>Tổng ảnh hưởng ngày lễ trong tuần</span><strong>{signed(x.holiday)} gói</strong></div></>}
// //       </div></details></div>)}
// //     <div className="db-explain-total"><h4>Cách ra số lượng dự báo</h4><div className="db-formula">ŷ(t) = g(t) + s(t) + h(t)</div><p className="db-formula-legend">g(t): xu hướng · s(t): mùa vụ · h(t): ngày lễ</p><div className="db-formula">{decimal(x.trend,2)} + ({decimal(x.season,2)}) + ({decimal(x.holiday,2)}) ≈ {decimal(x.raw,2)} gói</div><div className="db-explain-line"><b>Số lượng dự báo sau làm tròn</b><strong className="db-blue-value">{fmt(d.so_luong_du_bao)} gói</strong></div><p>Hệ thống cộng số gốc rồi giới hạn không âm và làm tròn: phần lẻ dưới 0,5 làm tròn xuống, từ 0,5 làm tròn lên. Phép tính trên hiển thị gần đúng đến 2 chữ số thập phân; số gói chính thức được tính từ giá trị gốc.</p></div>
// //     <div className="db-explain-range"><h4>Khoảng dự báo {decimal(percent)}%</h4><div className="db-explain-interval"><div><b>{fmt(d.can_duoi)}</b><small>Cận dưới</small></div><div><b className="db-blue-value">{fmt(d.so_luong_du_bao)}</b><small>Dự báo</small></div><div><b>{fmt(d.can_tren)}</b><small>Cận trên</small></div></div>
// //     <details className="db-technical"><summary>Xem cách tính hai cận <Icon name="down"/></summary><p>Prophet mô phỏng {fmt(x.interval.count)} mức nhu cầu dựa trên sai lệch lịch sử và khả năng thay đổi xu hướng, rồi sắp xếp từ thấp đến cao.</p><div className="db-explain-evidence"><h4>Các mẫu nhu cầu từ đâu mà có?</h4><p>Trong khi huấn luyện, Prophet ước lượng độ biến động ngẫu nhiên từ phần nhu cầu lịch sử mà mô hình chưa giải thích được. Khi dự báo, thư viện sinh biến động ngẫu nhiên theo phân bố chuẩn có trung tâm 0, đồng thời mô phỏng các thay đổi xu hướng trong tương lai.</p><div className="db-explain-facts"><div><small>Dự báo gốc</small><b>{decimal(x.raw,4)} gói</b></div><div><small>Độ lệch chuẩn của phần sai số đã học</small><b>{decimal(x.interval.sigma_g,4)} gói</b></div><div><small>Số mẫu thực tế</small><b>{fmt(x.interval.count)}</b></div></div><p>Độ lệch chuẩn không phải mức tăng giảm cố định hoặc sai số tối đa. Mỗi mẫu kết hợp xu hướng mô phỏng, mùa vụ, ngày lễ và biến động ngẫu nhiên. Hệ thống lấy mẫu bằng predictive_samples() của Prophet.</p>{x.interval.sample_excerpt?.length?<><h4>Một số mẫu thực tế sau khi sắp xếp</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Vị trí mẫu</th><th>Xu hướng mô phỏng</th><th>Mùa vụ</th><th>Ngày lễ</th><th>Biến động ngẫu nhiên</th><th>Nhu cầu mô phỏng (gói)</th></tr></thead><tbody>{x.interval.sample_excerpt.map(m=><tr key={m.rank} className={x.interval.quantiles.some(q=>q.left_rank===m.rank||q.right_rank===m.rank)?'db-sample-boundary':''}><td>{fmt(m.rank)}</td><td>{m.simulated_trend==null?"—":decimal(m.simulated_trend,4)}</td><td>{decimal(x.season,4)}</td><td>{decimal(x.holiday,4)}</td><td>{m.noise==null?"—":decimal(m.noise,4)}</td><td>{decimal(m.value,4)}</td></tr>)}</tbody></table></div><p>Trong cấu hình mô hình cộng hiện tại, mỗi hàng bằng xu hướng mô phỏng + mùa vụ + ngày lễ + biến động ngẫu nhiên. Phần biến động được suy ra bằng cách trừ ba thành phần khỏi mẫu nhu cầu gốc. Chỉ hiển thị một số mẫu đại diện và các mẫu dùng xác định hai cận. Tất cả lấy từ cùng tập mẫu của lần dự báo, không sinh lại mẫu để giải thích.</p></>:<p>Lần chạy cũ chưa lưu danh sách mẫu trích xuất; chạy dự báo mới để xem.</p>}</div><div className="db-range-strip"><span style={{flex:tail}}>{decimal(tail)}%</span><b style={{flex:percent}}>{decimal(percent)}% ở giữa</b><span style={{flex:tail}}>{decimal(tail)}%</span></div><p>Hai mốc bao quanh {decimal(percent)}% kết quả ở giữa: khoảng {decimal(tail)}% số mẫu nằm phía thấp và {decimal(tail)}% phía cao. Đây là tỷ lệ số mẫu, không phải tỷ lệ cộng/trừ số gói dự báo. Nếu vị trí nằm giữa hai mẫu, NumPy nội suy tuyến tính giữa chúng.</p>{x.interval.quantiles.map((q,i)=><section key={i}><h4>{i===0?'Cận dưới':'Cận trên'}</h4><p>Vị trí = 1 + ({x.interval.count} − 1) × {precise(q.percent/100)} = {decimal(q.position,4)}. Nằm giữa mẫu thứ {q.left_rank} ({decimal(q.left_value,4)} gói) và mẫu thứ {q.right_rank} ({decimal(q.right_value,4)} gói).</p><div className="db-formula">{decimal(q.left_value,4)} + {precise(q.fraction)} × ({decimal(q.right_value,4)} − {decimal(q.left_value,4)}) ≈ {decimal(q.value,4)} gói</div></section>)}<p>Kết quả được làm tròn, giới hạn không âm và điều chỉnh nếu cần để hai cận bao quanh dự báo. Khoảng {decimal(percent)}% không phải độ chính xác của mô hình.</p></details></div>
// //   </div></details>;
// // }

// // function ForecastResults({result,names}: {result:DuBaoResponse; names:Record<string,string>}) {
// //   const [expanded,setExpanded] = useState<string[]>([]);
// //   const sum = (items: ChiTietDuBao[]) => items.reduce((a,w)=>({qty:a.qty+w.so_luong_du_bao,lo:a.lo+w.can_duoi,hi:a.hi+w.can_tren}), {qty:0,lo:0,hi:0});
// //   const all = result.ket_qua.flatMap(p=>p.ket_qua);
// //   const total = sum(all);
// //   const weeks = [...new Set(all.map(w=>w.tu_ngay))].sort().map(start=>{
// //     const rows = result.ket_qua.flatMap(p=>p.ket_qua.filter(w=>w.tu_ngay===start).map(w=>({p,w})));
// //     return {start,end:rows[0].w.den_ngay,rows,...sum(rows.map(r=>r.w)),holidays:[...new Set(rows.flatMap(r=>r.w.ngay_le??[]))]};
// //   });
// //   const max = Math.max(1,...weeks.map(w=>w.qty));
// //   return <div className="db-results">
// //     <div className="db-section-heading"><div><h3>Kết quả dự báo</h3><p>{result.so_tuan_du_bao} tuần · {fmtDate(weeks[0]?.start)} – {fmtDate(weeks[weeks.length-1]?.end)}</p></div><span className="db-status-success">Thành công</span></div>
// //     <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
// //     <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(total.qty)}</strong><span>gói</span></div><p>Cận dưới: {fmt(total.lo)} · Cận trên: {fmt(total.hi)} gói</p></div>
// //     <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo tuần (gói)</h4><div className="db-chart-columns db-chart-scroll">{weeks.map((w,i)=><div key={w.start} className="db-chart-column" title={`Tuần ${i+1}: ${fmt(w.qty)} gói; cận dưới ${fmt(w.lo)}; cận trên ${fmt(w.hi)}`}><div className="db-chart-plot"><div className="db-chart-area"><b className="db-chart-value" style={{bottom:`${w.qty/max*100}%`}}>{fmt(w.qty)}</b><div className={`db-chart-bar ${w.holidays.length?'holiday':''}`} style={{height:`${w.qty/max*100}%`}}/></div></div><strong>Tuần {i+1}</strong><small>{shortDate(w.start)}</small></div>)}</div></div>
// //     <div className="db-inner-card db-overview-title"><h4>Tổng nhu cầu theo sản phẩm trong cả kỳ</h4><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th></tr></thead><tbody>{[...result.ket_qua].sort((a,b)=>sum(b.ket_qua).qty-sum(a.ket_qua).qty).map(p=>{const t=sum(p.ket_qua);return <tr key={p.ma_san_pham}><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]??p.ma_san_pham}</td><td>{fmt(t.lo)}</td><td><b className="db-blue-value">{fmt(t.qty)}</b></td><td>{fmt(t.hi)}</td></tr>})}</tbody></table></div></div>
// //     <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo theo tuần</h3><p>Nhấn vào tuần để xem từng sản phẩm.</p></div><button className="db-outline-button" onClick={()=>setExpanded(expanded.length===weeks.length?[]:weeks.map(w=>w.start))}>{expanded.length===weeks.length?'Thu gọn tất cả':'Mở rộng tất cả'}</button></div>
// //     <div className="db-week-table"><div className="db-week-header db-bounds-grid"><span>Tuần</span><span>Dịp lễ</span><span>Cận dưới</span><span>Tổng dự báo</span><span>Cận trên</span><span/></div>{weeks.map((w,i)=><div key={w.start}><button type="button" className="db-week-row db-bounds-grid" aria-expanded={expanded.includes(w.start)} onClick={()=>setExpanded(old=>old.includes(w.start)?old.filter(x=>x!==w.start):[...old,w.start])}><span className="db-week-name"><b>Tuần {i+1}</b><small>{fmtDate(w.start)} – {fmtDate(w.end)}</small></span><span>{w.holidays.join(', ')||'—'}</span><strong>{fmt(w.lo)}</strong><strong className="db-blue-value">{fmt(w.qty)}</strong><strong>{fmt(w.hi)}</strong><Icon name={expanded.includes(w.start)?'down':'right'}/></button>{expanded.includes(w.start)&&<div className="db-week-expanded"><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Cận dưới</th><th>Dự báo (gói)</th><th>Cận trên</th><th>Khối lượng (kg)</th></tr></thead><tbody>{w.rows.map(({p,w:d})=><Fragment key={p.ma_san_pham}><tr><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]}</td><td>{fmt(d.can_duoi)}</td><td className="db-blue-value">{fmt(d.so_luong_du_bao)}</td><td>{fmt(d.can_tren)}</td><td>{fmt(d.so_luong_du_bao_kg)}</td></tr><tr><td colSpan={5}><ForecastExplanation d={d}/></td></tr></Fragment>)}</tbody></table></div></div>}</div>)}</div></div>
// //     {result.canh_bao?.map((warning,i)=><p key={i} className="db-warning">{warning}</p>)}
// //     <p className="db-footer-note">Cận dưới và cận trên tổng hợp là phép cộng các cận riêng lẻ, không phải khoảng dự báo 80% của tổng. Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}.</p>
// //   </div>;
// // }
// // /* ---------- trang ---------- */
// // export default function DuBaoNhuCauPage({
// //   tenSanPham = {},
// //   mode = "du-bao",
// // }: Props) {
// //   const { can } = useAuth();
// //   const tab = mode;
// //   const [soTuan, setSoTuan] = useState<SoTuanDuBao>(4);
// //   const [products, setProducts] = useState<SanPhamDuBao[]>([]);
// //   const [selectedIds, setSelectedIds] = useState<string[]>([]);
// //   const [productDropdown, setProductDropdown] = useState(false);
// //   const [weekDropdown, setWeekDropdown] = useState(false);
// //   const [result, setResult] = useState<DuBaoResponse | null>(null);

// // //   const [accountId, setAccountId] = useState("");
// // //   const { can } = useAuth();
// // //   const canRun = can('DU_BAO_RUN');

// // //   const [result, setResult] =
// // //     useState<DuBaoResponse | null>(null);
// //   const [history, setHistory] = useState<LichSuDuBao[]>([]);
// //   const [historyQuery, setHistoryQuery] = useState("");
// //   const [historyPage, setHistoryPage] = useState(1);
// //   const [historyPageSize, setHistoryPageSize] = useState(7);
// //   const [historyDetail, setHistoryDetail] =
// //     useState<DuBaoResponse | null>(null);
// //   const [loading, setLoading] = useState(true);
// //   const [productsLoading, setProductsLoading] = useState(true);
// //   const [running, setRunning] = useState(false);
// //   const [elapsed, setElapsed] = useState(0);
// //   const [historyLoading, setHistoryLoading] = useState(false);
// //   const [detailLoading, setDetailLoading] = useState(false);
// //   const [error, setError] = useState("");
// //   const [historyError, setHistoryError] = useState("");
// //   const productDropdownRef = useRef<HTMLDivElement>(null);
// //   const weekDropdownRef = useRef<HTMLDivElement>(null);
// //   const resultAnchorRef = useRef<HTMLDivElement>(null);
// //   // Tính lại mỗi lần render để luôn đúng khi qua tuần mới.
// //   const startDate = nextMonday();
// //   const endDate = addDays(startDate, soTuan * 7 - 1);
// //   const allSelected =
// //     products.length > 0 && selectedIds.length === products.length;
// //   const someSelected = selectedIds.length > 0 && !allSelected;
// //   const names = useMemo(() => {
// //     const output = { ...tenSanPham };
// //     for (const product of products) {
// //       output[product.ma] = product.ten;
// //     }
// //     return output;
// //   }, [products, tenSanPham]);
// //   useEffect(() => {
// //     let active = true;
// //     async function load() {
// //       const [catalogResult, historyResult] =
// //         await Promise.allSettled([
// //           laySanPhamDuBao(),
// //           layLichSuDuBao(),
// //         ]);
// //       if (!active) return;
// //       if (catalogResult.status === "fulfilled") {
// //         const catalog = catalogResult.value;
// //         setProducts(catalog);
// //         setSelectedIds(catalog.map(product => product.ma));
// //       } else {
// //         setError(
// //           catalogResult.reason instanceof Error
// //             ? catalogResult.reason.message
// //             : "Không tải được danh sách sản phẩm.",
// //         );
// //       }
// //       if (historyResult.status === "fulfilled") {
// //         setHistory(historyResult.value);
// //       } else {
// //         setHistoryError(historyResult.reason instanceof Error
// //           ? historyResult.reason.message : "Không tải được lịch sử dự báo.");
// //       }
// //       setProductsLoading(false);
// //       setLoading(false);
// //     }
// //     void load();
// //     return () => {
// //       active = false;
// //     };
// //   }, []);
// //   useEffect(() => {
// //     function handleOutside(event: MouseEvent) {
// //       const target = event.target as Node;
// //       if (!productDropdownRef.current?.contains(target)) {
// //         setProductDropdown(false);
// //       }
// //       if (!weekDropdownRef.current?.contains(target)) {
// //         setWeekDropdown(false);
// //       }
// //     }
// //     document.addEventListener("mousedown", handleOutside);
// //     return () => {
// //       document.removeEventListener("mousedown", handleOutside);
// //     };
// //   }, []);
// //   useEffect(() => {
// //     if (!running) {
// //       setElapsed(0);
// //       return;
// //     }
// //     const timer = window.setInterval(() => {
// //       setElapsed(value => value + 1);
// //     }, 1000);
// //     return () => window.clearInterval(timer);
// //   }, [running]);
// //   function toggleProduct(id: string) {
// //     setSelectedIds(current =>
// //       current.includes(id)
// //         ? current.filter(item => item !== id)
// //         : [...current, id],
// //     );
// //   }
// //   async function reloadHistory() {
// //     setHistoryLoading(true);
// //     setHistoryError("");
// //     try {
// //       setHistory(await layLichSuDuBao());
// //     } catch (cause) {
// //       setHistoryError(
// //         cause instanceof Error
// //           ? cause.message
// //           : "Không tải được lịch sử dự báo.",
// //       );
// //     } finally {
// //       setHistoryLoading(false);
// //     }
// //   }
// //   async function runForecast() {
// //     if (running) return;
// //     if (selectedIds.length === 0) {
// //       setError("Vui lòng chọn ít nhất một sản phẩm.");
// //       return;
// //     }
// //     setRunning(true);
// //     setError("");
// //     setProductDropdown(false);
// //     setWeekDropdown(false);
// //     try {
// //       const response = await chayDuBaoTheoYeuCau({
// //         so_tuan_du_bao: soTuan,
// //         ma_san_pham: selectedIds,
// //       });
// //       setResult(response);
// //       void reloadHistory();
// //       window.setTimeout(() => {
// //         resultAnchorRef.current?.scrollIntoView({
// //           behavior: "smooth",
// //           block: "start",
// //         });
// //       }, 120);
// //     } catch (cause) {
// //       setError(
// //         cause instanceof Error
// //           ? cause.message
// //           : "Không thể chạy dự báo.",
// //       );
// //     } finally {
// //       setRunning(false);
// //     }
// //   }
// //   async function viewHistory(id: string) {
// //     setDetailLoading(true);
// //     setHistoryError("");
// //     try {
// //       setHistoryDetail(await layChiTietDuBao(id));
// //     } catch (cause) {
// //       setHistoryError(
// //         cause instanceof Error
// //           ? cause.message
// //           : "Không tải được chi tiết dự báo.",
// //       );
// //     } finally {
// //       setDetailLoading(false);
// //     }
// //   }
// //   const filteredHistory = useMemo(() => {
// //     const query = historyQuery.trim().toLowerCase();
// //     if (!query) return history;
// //     return history.filter(item =>
// //       [
// //         item.ma_lich_su_du_bao,
// //         item.ho_ten_nguoi_thuc_hien,
// //         item.nguoi_thuc_hien,
// //         item.trang_thai,
// //       ]
// //         .filter(Boolean)
// //         .some(value => String(value).toLowerCase().includes(query)),
// //     );
// //   }, [history, historyQuery]);
// //   const pickerLabel = productsLoading
// //     ? "Đang tải sản phẩm..."
// //     : selectedIds.length === 0
// //       ? "Chưa chọn sản phẩm"
// //       : allSelected
// //         ? `Tất cả sản phẩm (${products.length})`
// //         : `Đã chọn ${selectedIds.length}/${products.length} sản phẩm`;
// //   return (
// //     <div className="db-page">
// //       <main className="db-shell">
// //         <header className="db-page-header">
// //           <div className="db-page-icon">
// //             <Icon name={mode === "du-bao" ? "chart" : "clock"} size={22} />
// //           </div>
// //           <div>
// //             <h1>
// //               {mode === "du-bao"
// //                 ? "Dự báo nhu cầu sản phẩm"
// //                 : "Lịch sử dự báo"}
// //             </h1>
// //             <p>
// //               {mode === "du-bao"
// //                 ? "Thiết lập, chạy dự báo và xem kết quả nhu cầu sản phẩm."
// //                 : "Tra cứu và xem lại chi tiết các lần dự báo đã thực hiện."}
// //             </p>
// //           </div>
// //         </header>
// //         <div className="db-content">
// //           {tab === "du-bao" ? (
// //             <>
// //               <section className="db-config">
// //                 <div className="db-config-heading">
// //                   <h3>Thiết lập dự báo</h3>
// //                   <p>
// //                     Chọn số tuần cần dự báo và các sản phẩm. Kỳ dự báo
// //                     bắt đầu từ tuần kế tiếp ({fmtDate(startDate)}).
// //                   </p>
// //                 </div>
// //                 <div className="db-config-grid">
// //                   <div className="db-field">
// //                     <label id="db-label-weeks">Số tuần dự báo</label>
// //                     <div
// //                       className="db-dropdown-wrapper"
// //                       ref={weekDropdownRef}
// //                     >
// //                       <button
// //                         type="button"
// //                         className="db-select-trigger"
// //                         aria-haspopup="listbox"
// //                         aria-expanded={weekDropdown}
// //                         aria-labelledby="db-label-weeks"
// //                         onClick={() => {
// //                           setWeekDropdown(value => !value);
// //                           setProductDropdown(false);
// //                         }}
// //                       >
// //                         <span>
// //                           {soTuan} tuần · {shortDate(startDate)} –{" "}
// //                           {shortDate(endDate)}
// //                         </span>
// //                         <Icon name="down" />
// //                       </button>
// //                       {weekDropdown && (
// //                         <div
// //                           className="db-dropdown-panel"
// //                           role="listbox"
// //                           aria-labelledby="db-label-weeks"
// //                         >
// //                           {SO_TUAN.map(weeks => (
// //                             <button
// //                               type="button"
// //                               role="option"
// //                               aria-selected={weeks === soTuan}
// //                               key={weeks}
// //                               className={`db-week-option ${
// //                                 weeks === soTuan ? "selected" : ""
// //                               }`}
// //                               onClick={() => {
// //                                 setSoTuan(weeks);
// //                                 setWeekDropdown(false);
// //                               }}
// //                             >
// //                               <span>
// //                                 {weeks === soTuan ? (
// //                                   <Icon name="check" />
// //                                 ) : (
// //                                   <i className="db-option-gap" />
// //                                 )}
// //                                 {weeks} tuần
// //                               </span>
// //                               <small>
// //                                 {shortDate(startDate)} –{" "}
// //                                 {shortDate(
// //                                   addDays(startDate, weeks * 7 - 1),
// //                                 )}
// //                               </small>
// //                             </button>
// //                           ))}
// //                         </div>
// //                       )}
// //                     </div>
// //                   </div>
// //                   <div className="db-field">
// //                     <label id="db-label-products">
// //                       Sản phẩm cần dự báo
// //                     </label>
// //                     <div
// //                       className="db-dropdown-wrapper"
// //                       ref={productDropdownRef}
// //                     >
// //                       <button
// //                         type="button"
// //                         className="db-select-trigger"
// //                         aria-haspopup="true"
// //                         aria-expanded={productDropdown}
// //                         aria-labelledby="db-label-products"
// //                         disabled={productsLoading}
// //                         onClick={() => {
// //                           setProductDropdown(value => !value);
// //                           setWeekDropdown(false);
// //                         }}
// //                       >
// //                         <span>{pickerLabel}</span>
// //                         <Icon name="down" />
// //                       </button>
// //                       {productDropdown && (
// //                         <div className="db-dropdown-panel db-product-dropdown">
// //                           <label className="db-checkbox-row db-all-products">
// //                             <input
// //                               type="checkbox"
// //                               checked={allSelected}
// //                               ref={element => {
// //                                 if (element) {
// //                                   element.indeterminate = someSelected;
// //                                 }
// //                               }}
// //                               onChange={() => {
// //                                 setSelectedIds(
// //                                   allSelected
// //                                     ? []
// //                                     : products.map(
// //                                         product => product.ma,
// //                                       ),
// //                                 );
// //                               }}
// //                             />
// //                             <b>Tất cả sản phẩm</b>
// //                             <small>
// //                               {selectedIds.length}/{products.length}
// //                             </small>
// //                           </label>
// //                           <div className="db-product-options">
// //                             {products.map(product => (
// //                               <label
// //                                 className="db-checkbox-row"
// //                                 key={product.ma}
// //                               >
// //                                 <input
// //                                   type="checkbox"
// //                                   checked={selectedIds.includes(
// //                                     product.ma,
// //                                   )}
// //                                   onChange={() =>
// //                                     toggleProduct(product.ma)
// //                                   }
// //                                 />
// //                                 <span>
// //                                   <b>{product.ma}</b> · {product.ten}
// //                                 </span>
// //                               </label>
// //                             ))}
// //                           </div>
// //                           <div className="db-dropdown-footer">
// //                             <button
// //                               type="button"
// //                               onClick={() =>
// //                                 setSelectedIds(
// //                                   products.map(item => item.ma),
// //                                 )
// //                               }
// //                             >
// //                               Chọn tất cả
// //                             </button>
// //                             <button
// //                               type="button"
// //                               onClick={() => setSelectedIds([])}
// //                             >
// //                               Bỏ chọn
// //                             </button>
// //                             <button
// //                               type="button"
// //                               className="db-done-button"
// //                               onClick={() => setProductDropdown(false)}
// //                             >
// //                               Xong
// //                             </button>
// //                           </div>
// //                         </div>
// //                       )}
// //                     </div>
// //                   </div>
// //                 </div>
// //                 <div className="db-config-footer">
// //                   <span>
// //                     <Icon name="calendar" />
// //                     Dự báo {soTuan} tuần ({fmtDate(startDate)} –{" "}
// //                     {fmtDate(endDate)}) cho {selectedIds.length} sản
// //                     phẩm.
// //                   </span>
// //                   <button
// //                     type="button"
// //                     className="db-primary-button"
// //                     disabled={
// //                       !can("du_bao_nhu_cau:CHAY_DU_BAO") ||
// //                       running ||
// //                       productsLoading ||
// //                       selectedIds.length === 0
// //                     }
// //                     onClick={() => void runForecast()}
// //                   >
// //                     <Icon name="bolt" />
// //                     {running ? "Đang chạy..." : "Chạy dự báo"}
// //                   </button>
// //                 </div>
// //               </section>
// //               {error && (
// //                 <div className="db-error" role="alert">
// //                   {error}
// //                 </div>
// //               )}
// //               <div ref={resultAnchorRef} />
// //               {running && (
// //                 <section className="db-progress-panel" aria-live="polite">
// //                   <h3>Đang chạy dự báo...</h3>
// //                   <p>
// //                     Đang huấn luyện và đánh giá Prophet
// //                     cho {selectedIds.length} sản phẩm. Đã chạy {elapsed}{" "}
// //                     giây.
// //                   </p>
// //                   <div className="db-progress-track">
// //                     <div className="db-progress-indeterminate" />
// //                   </div>
// //                 </section>
// //               )}
// //               {!running && loading && (
// //                 <p className="db-loading-text">
// //                   Đang tải kết quả dự báo...
// //                 </p>
// //               )}
// //               {!running && !loading && result && (
// //                 <>
// //                   <ForecastResults
// //                     key={result.ma_lich_su_du_bao}
// //                     result={result}
// //                     names={names}
// //                   />
// //                   {can("nhu_cau_nguyen_lieu:XEM") &&
// //                     result.ma_lich_su_du_bao && (
// //                       <div className="db-demand-floating-action">
// //                         <button
// //                           type="button"
// //                           className="db-button db-primary"
// //                           onClick={() =>
// //                             navigate("/nhu-cau", {
// //                               forecast: result.ma_lich_su_du_bao,
// //                             })
// //                           }
// //                         >
// //                           Xem nhu cầu nguyên liệu →
// //                         </button>
// //                       </div>
// //                     )}
// //                 </>
// //               )}

// //               {!running && !loading && !result && (
// //                 <div className="db-placeholder">
// //                   <Icon name="chart" size={28} />
// //                   <h3>Chưa có kết quả dự báo</h3>


// //               {/* {running && (
// //                 <div className="db-loading" role="status">
// //                   <span
// //                     className="db-spinner"
// //                     aria-hidden="true"
// //                   />

// //                   Đang tính toán dự báo. Kết quả sẽ được cập nhật
// //                   khi hoàn tất.
// //                 </div>
// //               )}

// //               {result ? (
// //                 <>
// //                   {soTuan !== result.so_tuan_du_bao && (
// //                     <p className="db-note">
// //                       Bạn đang chọn {soTuan} tuần. Kết quả bên dưới
// //                       thuộc lần dự báo {result.so_tuan_du_bao} tuần.
// //                     </p>
// //                   )}

// //                   <ForecastResult
// //                     key={result.ma_lich_su_du_bao}
// //                     result={result}
// //                     tenSanPham={tenSanPham}
// //                   />
// //                   {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: result.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
// //                 </>
// //               ) : (
// //                 <div className="db-empty">
// //                   <strong>
// //                     {initialLoading
// //                       ? "Đang tải kết quả dự báo..."
// //                       : running
// //                         ? "Đang tính toán dự báo..."
// //                         : "Chưa có kết quả dự báo"}
// //                   </strong>

// //               */}
// //                   <p>
// //                     Chọn số tuần và sản phẩm ở trên rồi nhấn Chạy dự
// //                     báo để xem kết quả.
// //                   </p>
// //                 </div>
// //               )}
// //             </>
// // //           ) : viewResult ? (
// // //             <>
// // //               <div className="db-view-toolbar">
// // //                 <button
// // //                   type="button"
// // //                   className="db-button"
// // //                   onClick={() => setViewResult(null)}
// // //                 >
// // //                   ← Quay lại lịch sử
// // //                 </button>

// // //                 <span>
// // //                   Chi tiết lần dự báo{" "}
// // //                   <strong>
// // //                     {viewResult.ma_lich_su_du_bao}
// // //                   </strong>
// // //                 </span>
// // //               </div>

// // //               <ForecastResult
// // //                 key={viewResult.ma_lich_su_du_bao}
// // //                 result={viewResult}
// // //                 tenSanPham={tenSanPham}
// // //               />
// // //               {can('NHU_CAU_NGUYEN_LIEU_VIEW') && <button className="db-button db-primary" onClick={() => navigate('/nhu-cau', { forecast: viewResult.ma_lich_su_du_bao })}>Xem nhu cầu nguyên liệu →</button>}
// // //             </>
// //           ) : (
// //             <section className="db-history-section">
// //               {historyDetail || detailLoading ? (
// //                 <>
// //                   <div className="db-section-heading">
// //                     <div>
// //                       <h3>
// //                         Chi tiết lần chạy{" "}
// //                         {historyDetail?.ma_lich_su_du_bao ?? ""}
// //                       </h3>
// //                       <p>Xem lại kết quả đã lưu của lần dự báo này.</p>
// //                     </div>
// //                     <button
// //                       type="button"
// //                       className="db-outline-button"
// //                       onClick={() => setHistoryDetail(null)}
// //                     >
// //                       <Icon name="left" size={14} />
// //                       Quay lại danh sách
// //                     </button>
// //                   </div>
// //                   {historyError && (
// //                     <div className="db-error" role="alert">
// //                       {historyError}
// //                     </div>
// //                   )}
// //                   {detailLoading && (
// //                     <p className="db-loading-text">
// //                       Đang tải chi tiết dự báo...
// //                     </p>
// //                   )}
// //                   {!detailLoading && historyDetail && (
// //                     <>
// //                       <ForecastResults
// //                         key={historyDetail.ma_lich_su_du_bao}
// //                         result={historyDetail}
// //                         names={names}
// //                       />
// //                       {can("nhu_cau_nguyen_lieu:XEM") &&
// //                         historyDetail.ma_lich_su_du_bao && (
// //                           <div
// //                             style={{
// //                               display: "flex",
// //                               justifyContent: "flex-end",
// //                               marginTop: 20,
// //                             }}
// //                           >
// //                             <button
// //                               type="button"
// //                               className="db-button db-primary"
// //                               onClick={() =>
// //                                 navigate("/nhu-cau", {
// //                                   forecast: historyDetail.ma_lich_su_du_bao,
// //                                 })
// //                               }
// //                             >
// //                               Xem nhu cầu nguyên liệu →
// //                             </button>
// //                           </div>
// //                         )}
// //                     </>
// //                   )}
// //                 </>
// //               ) : (
// //                 <>
// //                   <div className="db-section-heading">
// //                     <div>
// //                       <h3>Lịch sử các lần dự báo</h3>
// //                       <p>
// //                         Chọn Xem để mở lại kết quả đã lưu, giao diện
// //                         giống hệt lúc vừa chạy.
// //                       </p>
// //                     </div>
// //                   </div>
// //                   <input
// //                     type="search"
// //                     className="db-history-search"
// //                     aria-label="Tìm trong lịch sử"
// //                     placeholder="Tìm theo mã, người thực hiện..."
// //                     value={historyQuery}
// //                     onChange={event => {
// //                       setHistoryQuery(event.target.value);
// //                       setHistoryPage(1);
// //                     }}
// //                   />
// //                   {historyError && (
// //                     <div className="db-error" role="alert">
// //                       {historyError}
// //                     </div>
// //                   )}
// //                   <SharedDataTable
// //                     rows={filteredHistory}
// //                     columns={[
// //                       { key: "code", title: "Mã lần chạy", render: item => <b>{item.ma_lich_su_du_bao}</b> },
// //                       { key: "date", title: "Thời gian chạy", render: item => dateTime(item.thoi_gian_chay) },
// //                       { key: "user", title: "Người thực hiện", render: item => item.ho_ten_nguoi_thuc_hien || item.nguoi_thuc_hien || "—" },
// //                       { key: "weeks", title: "Số tuần", render: item => `${item.so_tuan_du_bao} tuần` },
// //                       { key: "products", title: "Sản phẩm", render: item => fmt(item.tong_san_pham) },
// //                       { key: "status", title: "Trạng thái", render: item => <span className="db-status-success">{item.trang_thai}</span> },
// //                       { key: "actions", title: "", align: "center", render: item => (
// //                         <button type="button" className="db-text-button" onClick={() => void viewHistory(item.ma_lich_su_du_bao)}>Xem</button>
// //                       ) },
// //                     ]}
// //                     rowKey={item => item.ma_lich_su_du_bao}
// //                     total={filteredHistory.length}
// //                     page={historyPage}
// //                     pageSize={historyPageSize}
// //                     onPageChange={setHistoryPage}
// //                     onPageSizeChange={size => { setHistoryPageSize(size); setHistoryPage(1); }}
// //                     loading={historyLoading}
// //                     loadingMessage="Đang tải lịch sử..."
// //                     emptyMessage={history.length === 0 ? "Chưa có lịch sử dự báo." : "Không có lần chạy nào khớp từ khóa."}
// //                   />
// //                 </>
// //               )}
// //             </section>
// //           )}
// //         </div>
// //       </main>
// //     </div>
// //   );
// // }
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
// function fmtDifference(value?: number | null): string {
//   return value != null && value > 0 ? `+${fmt(value)}` : fmt(value);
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
//   const weekMs = 7 * 24 * 60 * 60 * 1000;
//   const firstDate = points[0].date;
//   const firstTime = Date.parse(firstDate);
//   const weekOffset = (value: string) => Math.round((Date.parse(value) - firstTime) / weekMs);
//   const lastTick = zero ? points.length - 1 : weekOffset(points[points.length - 1].date);
//   const width = zero ? 690 : Math.max(690, 84 + lastTick * 49);
//   const right = width - 24;
//   const tickX = (index: number) => 56 + index * (right - 56) / Math.max(1, lastTick);
//   const xx = (index: number) => tickX(zero ? index : weekOffset(points[index].date));
//   const yy = (v:number)=>22+(hi-v)*150/range;
//   const selected=points.findIndex(p=>p.date===date);
//   const ticks = zero
//     ? [...new Set([0, Math.floor(lastTick / 2), lastTick])].map(index => ({
//         index, date: points[index].date,
//       }))
//     : Array.from({length: lastTick + 1}, (_, index) => ({
//         index, date: addDays(firstDate, index * 7),
//       }));
//   const chart = <svg viewBox={`0 0 ${width} 210`} style={zero ? undefined : {width: "100%", minWidth: width, height: "auto"}} role="img" aria-label={zero?'Biểu đồ ảnh hưởng mùa vụ':'Biểu đồ xu hướng và nhu cầu lịch sử theo tuần'}>
//     {yTicks.map((v,i)=><g key={i}><line x1="56" x2={right} y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="49" y={yy(v)+4} textAnchor="end">{Math.round(v)}</text></g>)}
//     {zero && <line x1="56" x2="666" y1={yy(0)} y2={yy(0)} stroke="#64748b" strokeDasharray="5 4"/>}
//     <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={points.map((p,i)=>`${xx(i)},${yy(p.value)}`).join(' ')}/>
//     {points.map((p,i)=>p.actual!==undefined?<circle key={i} cx={xx(i)} cy={yy(p.actual)} r="3" fill="#94a3b8"><title>{`${fmtDate(p.date)}: ${fmt(p.actual)} gói thực tế`}</title></circle>:null)}
//     {selected>=0&&<g><line x1={xx(selected)} x2={xx(selected)} y1="15" y2="178" stroke="#2563eb" strokeDasharray="4 4"/><circle cx={xx(selected)} cy={yy(points[selected].value)} r="5" fill="#2563eb"><title>{`${fmtDate(date)}: ${fmt(points[selected].value)} gói`}</title></circle></g>}
//     {ticks.map(tick => (
//       <text key={tick.index} x={tickX(tick.index)} y="197" textAnchor="middle" fontWeight={!zero && tick.date === date ? 700 : undefined}>
//         <title>{`Tuần bắt đầu ${fmtDate(tick.date)}`}</title>{shortDate(tick.date)}
//       </text>
//     ))}
//   </svg>;
//   return <div className="db-explain-chart">
//     {zero ? chart : <div style={{overflowX: "auto"}}>{chart}</div>}
//     <p>{zero?'Đường xanh: số gói tăng hoặc giảm do mùa vụ. Đường đứt ngang: không tác động.':'Trục ngang hiển thị ngày bắt đầu mỗi tuần. Đường xanh là xu hướng Prophet, chấm xám là lượng tiêu thụ thực tế.'} {selected>=0?'Đường đứng đánh dấu tuần đang xem.':''}</p>
//   </div>;
// }
// // Minh họa độ dốc bằng ba mốc liên tiếp trên đường xu hướng đã học.
// function TrendSlopeVisual({detail, index}: {detail: NonNullable<NonNullable<ChiTietDuBao["giai_thich"]>["trend_detail"]>; index: number}) {
//   const {k,m,start,time_scale_days:duration,y_scale:scale,floor,changes}=detail;
//   const cp=changes[index];
//   if(!cp || !Number.isFinite(duration) || duration<=0 || !Number.isFinite(scale) || scale<=0) return null;
//   const left=changes[index-1]?.s ?? 0;
//   const right=changes[index+1]?.s ?? 1;
//   if(!(left<cp.s && cp.s<right)) return <p>Không đủ hai đoạn xu hướng có độ dài dương để minh họa điểm này.</p>;
//   // Tái biểu diễn chính đường tuyến tính từng đoạn từ các hệ số đã lưu.
//   // Không dùng số lượng bán thực tế, không huấn luyện hoặc thay đổi dự báo.
//   const at=(t:number)=> (k*t+m+changes.reduce((sum,p)=>sum+Math.max(0,t-p.s)*p.delta,0))*scale+floor;
//   const before=k+changes.slice(0,index).reduce((sum,p)=>sum+p.delta,0);
//   const after=before+cp.delta;
//   const toWeekly=scale*7/duration;
//   const w1=(cp.s-left)*duration/7, w2=(right-cp.s)*duration/7;
//   const y0=at(left), y1=at(cp.s), y2=at(right);
//   // Dùng độ dốc gốc để bảo toàn độ chính xác khi delta rất nhỏ.
//   const r1=before*toWeekly, r2=after*toWeekly, change=cp.delta*toWeekly;
//   const n=(v:number,digits=4)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits,useGrouping:false}).format(v===0?0:v);
//   const dates=[changes[index-1]?.date ?? start, cp.date, changes[index+1]?.date ?? addDays(start,duration)];
//   const vals=[y0,y1,y2];
//   const lo=Math.min(...vals), hi=Math.max(...vals);
//   const padding=Math.max((hi-lo)*0.18,0.01);
//   const low=lo-padding, high=hi+padding;
//   const xx=[78,78+534*w1/(w1+w2),612];
//   const yy=(v:number)=>24+150*(high-v)/(high-low);
//   const ticks=Array.from({length:4},(_,i)=>low+(high-low)*i/3);
//   const precise=(v:number)=>v===0?'0':Math.abs(v)<1e-8?v.toExponential(9).replace('.',','):new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:15,useGrouping:false}).format(v);
//   const fraction=(a:number,b:number,w:number)=><span className="db-math-fraction"><span>{precise(b)} − {precise(a)}</span><span>{n(w,8)}</span></span>;
//   return <div className="db-slope-visual">
//     <p>Chọn điểm thay đổi ở trên để xem đoạn xu hướng ngay trước và ngay sau điểm đó. Tốc độ là số gói xu hướng tăng hoặc giảm trung bình mỗi tuần trên từng đoạn.</p>
//     <div className="db-explain-chart db-slope-chart"><svg viewBox="0 0 690 245" role="img" aria-label="Hai đoạn đường xu hướng trước và sau điểm thay đổi">
//       {ticks.map((v,i)=><g key={i}><line x1="78" x2="612" y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="68" y={yy(v)+4} textAnchor="end">{n(v,3)}</text></g>)}
//       <line x1="78" x2="612" y1="182" y2="182" stroke="#94a3b8"/>
//       <line x1={xx[1]} x2={xx[1]} y1={yy(y1)} y2="182" stroke="#b45309" strokeDasharray="5 4"/>
//       <path d={`M${xx[0]} ${yy(y0)} L${xx[1]} ${yy(y1)}`} stroke="#64748b" strokeWidth="3" fill="none"/>
//       <path d={`M${xx[1]} ${yy(y1)} L${xx[2]} ${yy(y2)}`} stroke="#2563eb" strokeWidth="3" fill="none"/>
//       {vals.map((v,i)=><g key={i}><circle cx={xx[i]} cy={yy(v)} r={i===1?6:4} fill={i===1?'#b45309':i===0?'#64748b':'#2563eb'}><title>{fmtDate(dates[i])}: {precise(v)} gói</title></circle><text x={xx[i]} y={yy(v)-11} textAnchor={i===0?'start':i===2?'end':'middle'}>{n(v,4)}</text><text x={xx[i]} y="202" textAnchor={i===0?'start':i===2?'end':'middle'}>{fmtDate(dates[i])}</text></g>)}
//       <text x={xx[1]} y="222" textAnchor="middle" className="db-slope-cp">Điểm thay đổi {index+1}</text>
//       <text x="345" y="240" textAnchor="middle">Thời gian</text>
//       <text x="10" y="13">Gói</text>
//     </svg><div className="db-slope-legend"><span><i/> Trước điểm thay đổi</span><span><i/> Sau điểm thay đổi</span></div><p>Đường biểu diễn được dựng từ hệ số Prophet đã lưu. Trục tung tự điều chỉnh để dễ quan sát; rê chuột vào điểm để xem số gói chi tiết.</p></div>
//     <div className="db-history-table-wrap"><table className="db-history-table db-slope-table"><thead><tr><th>Giai đoạn</th><th>Xu hướng đầu (gói)</th><th>Xu hướng cuối (gói)</th><th>Số tuần</th><th>Tốc độ (gói/tuần)</th></tr></thead><tbody>
//       <tr><td>{fmtDate(dates[0])} – {fmtDate(dates[1])}</td><td>{precise(y0)}</td><td>{precise(y1)}</td><td>{n(w1,8)}</td><td>{precise(r1)}</td></tr>
//       <tr><td>{fmtDate(dates[1])} – {fmtDate(dates[2])}</td><td>{precise(y1)}</td><td>{precise(y2)}</td><td>{n(w2,8)}</td><td>{precise(r2)}</td></tr>
//     </tbody></table></div>
//     <div className="db-slope-cards">
//       <div><h5>Tốc độ trước điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y0,y1,w1)} ≈ {precise(r1)} gói/tuần</div></div>
//       <div><h5>Tốc độ sau điểm thay đổi</h5><div className="db-formula db-math-wrap">{fraction(y1,y2,w2)} ≈ {precise(r2)} gói/tuần</div></div>
//     </div>
//     <h5>Mức thay đổi tốc độ</h5>
//     <div className="db-formula db-math-wrap">δ (gói/tuần) = Tốc độ sau − Tốc độ trước<br/>{precise(r2)} − ({precise(r1)}) ≈ {precise(change)} gói/tuần</div>
//     <p>Để đưa vào công thức Prophet, đổi tốc độ từ gói/tuần về thang chuẩn hóa của mô hình.</p>
//     <div className="db-formula db-math-wrap">δ<sub>{index+1}</sub> ≈ {precise(change)} × <span className="db-math-fraction"><span>{n(duration,8)}</span><span>7 × {precise(scale)}</span></span> ≈ {precise(cp.delta)}</div>
//     <p className="db-explain-note">Các phép chia và phép trừ minh họa độ dốc của đường xu hướng đã học, không phải cách tự huấn luyện lại δ. Giá trị đưa vào công thức cuối cùng là δ gốc từ Prophet. Số hiển thị được rút gọn nên có thể có sai số nhỏ khi tính tay.</p>
//   </div>;
// }

// // Chỉ diễn giải kết quả đã được Prophet huấn luyện; không fit lại hoặc dự báo lại.
// function TrendCalculation({d}: {d: ChiTietDuBao}) {
//   const detail = d.giai_thich?.trend_detail;
//   const changes = detail?.changes ?? [];
//   const [selected, setSelected] = useState<number | null>(null);
//   const [onlyChanged, setOnlyChanged] = useState(false);
//   const defaultIndex = changes.reduce((best, p, i) =>
//     Math.abs(p.delta) > Math.abs(changes[best]?.delta ?? 0) ? i : best, 0);
//   const index = selected != null && selected >= 0 && selected < changes.length ? selected : defaultIndex;
//   const cp = changes[index];
//   if (!detail || !d.giai_thich) return <p>Lần chạy này chưa lưu các hệ số xu hướng. Chạy dự báo mới để xem cách tính.</p>;
//   const x = d.giai_thich;
//   const {k, m, t, start, time_scale_days: duration, y_scale: scale, floor} = detail;
//   // Hiển thị nhiều chữ số có nghĩa để không biến các hệ số rất nhỏ thành 0.
//   const f = (v: number) => {
//     if (!Number.isFinite(v)) return '—';
//     if (v === 0) return '0';
//     if (Math.abs(v) < 0.000001) return v.toExponential(7).replace('.', ',');
//     return new Intl.NumberFormat('vi-VN', {maximumSignificantDigits: 11, useGrouping: false}).format(v);
//   };
//   const dsMax = addDays(start, duration);
//   const dayDiff = (a: string, b: string) => (Date.parse(a + 'T00:00:00Z') - Date.parse(b + 'T00:00:00Z')) / 86400000;
//   const days = dayDiff(d.tu_ngay, start);
//   const sumDelta = changes.reduce((sum, p) => sum + (p.active ? p.delta : 0), 0);
//   const sumGamma = changes.reduce((sum, p) => sum + (p.active ? p.gamma : 0), 0);
//   const normalized = (k + sumDelta)*t + (m + sumGamma);
//   const reconstructed = normalized*scale + floor;
//   const agrees = Math.abs(reconstructed-x.trend) <= 1e-6 + 1e-8*Math.abs(x.trend);
//   const rounded = Math.sign(x.trend)*Math.floor(Math.abs(x.trend)+0.5);
//   const formula = <span>g(t) = (k + a(t)<sup>T</sup>δ)t + (m + a(t)<sup>T</sup>γ)</span>;
//   return <div className="db-trend-calculation">
//     <h4>Cách tính xu hướng</h4>
//     <p>Prophet sử dụng xu hướng tuyến tính theo từng đoạn. Các hệ số dưới đây được lấy từ chính mô hình đã huấn luyện, không tính lại bằng hồi quy tuyến tính đơn giản.</p>
//     <div className="db-trend-step"><h5>Bước 1. Công thức xu hướng Prophet</h5>
//       <div className="db-formula">{formula}</div>
//       <p>Trong công thức, k là tốc độ ban đầu, m là mức xu hướng ban đầu, t là thời gian chuẩn hóa, δ là mức điều chỉnh tốc độ, a(t) xác định điểm đã đi qua và γ giữ đường xu hướng nối liền.</p>
//     </div>
//     <div className="db-trend-step"><h5>Bước 2. Xác định thời gian chuẩn hóa (t)</h5>
//       <div className="db-history-table-wrap"><table className="db-history-table"><tbody>
//         <tr><td>Tuần đầu huấn luyện (ds<sub>min</sub>)</td><td>{fmtDate(start)}</td></tr>
//         <tr><td>Tuần cuối huấn luyện (ds<sub>max</sub>)</td><td>{fmtDate(dsMax)}</td></tr>
//         <tr><td>Tuần dự báo (ds)</td><td>{fmtDate(d.tu_ngay)}</td></tr>
//         <tr><td>Độ dài thời gian huấn luyện</td><td>{fmt(duration)} ngày</td></tr>
//       </tbody></table></div>
//       <div className="db-formula">t = <span className="db-math-fraction"><span>ds − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span> = <span className="db-math-fraction"><span>{fmtDate(d.tu_ngay)} − {fmtDate(start)}</span><span>{fmtDate(dsMax)} − {fmtDate(start)}</span></span></div>
//       <div className="db-formula">t = <span className="db-math-fraction"><span>{days}</span><span>{duration}</span></span> ≈ {f(t)}</div>
//       <p>Ngày được đổi về số để mô hình tính toán. Trong giai đoạn huấn luyện t từ 0 đến 1; tuần dự báo nằm sau lịch sử nên t lớn hơn 1.</p>
//     </div>
//     <div className="db-trend-step"><h5>Bước 3. Xác định điểm thay đổi xu hướng</h5>
//       <p>Prophet mặc định chọn tối đa 25 mốc tiềm năng, phân bố trong 80% đầu các quan sát lịch sử. Khi huấn luyện, mô hình xác định mức thay đổi tốc độ tại từng mốc. Lần chạy này có {changes.length} điểm được lưu.</p>
//       {cp ? <><label className="db-trend-label">Chọn điểm để xem cách tính s, δ, a(t), γ</label>
//         <select className="db-trend-select" aria-label="Chọn điểm thay đổi xu hướng" value={index} onChange={e=>setSelected(Number(e.target.value))}>{changes.map((p,j)=><option key={j} value={j}>Điểm {j+1} — {fmtDate(p.date)}</option>)}</select>
//         <div className="db-formula">s<sub>j</sub> = <span className="db-math-fraction"><span>Ngày changepoint − ds<sub>min</sub></span><span>ds<sub>max</sub> − ds<sub>min</sub></span></span></div>
//         <div className="db-formula">s<sub>{index+1}</sub> = <span className="db-math-fraction"><span>{fmtDate(cp.date)} − {fmtDate(start)}</span><span>{duration}</span></span> = <span className="db-math-fraction"><span>{dayDiff(cp.date,start)}</span><span>{duration}</span></span> ≈ {f(cp.s)}</div>
//         <p>s<sub>{index+1}</sub> là vị trí chuẩn hóa của ngày {fmtDate(cp.date)}, không phải số gói thay đổi.</p>
//       </>:<p>Không có điểm thay đổi được lưu. Xu hướng được tính từ k và m.</p>}
//     </div>
//     <div className="db-trend-step"><h5>Bước 4. Xác định k, m và δ</h5>
//       <div className="db-trend-metrics"><div><small>Tốc độ ban đầu k</small><b>{f(k)}</b></div><div><small>Mức xu hướng ban đầu m</small><b>{f(m)}</b></div></div>
//       <p>Mỗi quan sát lịch sử gồm t<sub>i</sub> (thời gian chuẩn hóa của tuần i) và y<sub>i</sub> (lượng tiêu thụ tuần i đã chuẩn hóa). Prophet dùng hàm fit() để tối ưu k, m, δ cùng mùa vụ và ngày lễ sao cho kết quả phù hợp với lịch sử và hạn chế thay đổi quá mức. k và m trên là giá trị sau huấn luyện.</p>
//       {cp && <><h5>Mức thay đổi tốc độ tại điểm {index+1} – {fmtDate(cp.date)}</h5>
//         <div className="db-formula">δ<sub>j</sub> = k<sub>sau</sub> − k<sub>trước</sub></div>
//         <TrendSlopeVisual detail={detail} index={index}/>
//       </>}
//     </div>
//     <div className="db-trend-step"><h5>Bước 5. Xác định biến chỉ báo a(t) và hệ số γ</h5>
//       <div className="db-formula">a<sub>j</sub>(t) = <span className="db-math-cases"><span>0, nếu t &lt; s<sub>j</sub></span><span>1, nếu t ≥ s<sub>j</sub></span></span></div>
//       {cp && <><div className="db-formula">{f(t)} {cp.active?'≥':'<'} {f(cp.s)} ⇒ a<sub>{index+1}</sub>(t) = {cp.active?1:0}</div>
//         <p>Điểm đã đi qua được tính vào công thức; nếu δ bằng 0 thì điểm đó không làm thay đổi tốc độ.</p></>}
//       <div className="db-formula">γ<sub>j</sub> = −s<sub>j</sub>δ<sub>j</sub></div>
//       {cp && <div className="db-formula">γ<sub>{index+1}</sub> ≈ −{f(cp.s)} × ({f(cp.delta)}) ≈ {f(cp.gamma)}</div>}
//       <p>γ giúp hai đoạn xu hướng nối liền tại điểm thay đổi tốc độ.</p>
//       <details className="db-technical"><summary>Xem toàn bộ {changes.length} điểm và hệ số <Icon name="down"/></summary>
//         <label className="db-trend-check"><input type="checkbox" checked={onlyChanged} onChange={e=>setOnlyChanged(e.target.checked)}/> Chỉ xem điểm có δ khác 0</label>
//         <div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Điểm</th><th>Ngày</th><th>s</th><th>δ</th><th>a(t)</th><th>γ</th></tr></thead><tbody>{changes.map((p,j)=>({p,j})).filter(({p})=>!onlyChanged||p.delta!==0).map(({p,j})=><tr key={j}><td><button type="button" className="db-trend-point" onClick={()=>setSelected(j)} aria-pressed={j===index}>{j+1}</button></td><td>{fmtDate(p.date)}</td><td>{f(p.s)}</td><td>{f(p.delta)}</td><td>{p.active?1:0}</td><td>{f(p.gamma)}</td></tr>)}</tbody></table></div>
//         <p>Bộ lọc chỉ thay đổi danh sách hiển thị, không loại bỏ hệ số khỏi phép tính.</p>
//       </details>
//     </div>
//     <div className="db-trend-step"><h5>Bước 6. Thay số và tính xu hướng</h5>
//       <p>Chữ T là phép chuyển vị vector. Nhân a(t)<sup>T</sup> với δ hoặc γ nghĩa là nhân từng cặp hệ số rồi cộng lại. Hệ thống xét tất cả {changes.length} điểm, trong đó {changes.filter(p=>p.active).length} điểm đã đi qua.</p>
//       <div className="db-formula">a(t)<sup>T</sup>δ = ∑ a<sub>j</sub>(t)δ<sub>j</sub> ≈ {f(sumDelta)}</div>
//       <div className="db-formula">a(t)<sup>T</sup>γ = ∑ a<sub>j</sub>(t)γ<sub>j</sub> ≈ {f(sumGamma)}</div>
//       <details className="db-technical"><summary>Xem phép cộng từng điểm <Icon name="down"/></summary><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.delta)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumDelta)}</div><div className="db-formula db-math-wrap">{changes.map((p,j)=><Fragment key={j}>{j>0?' + ':''}{p.active?1:0}×({f(p.gamma)})</Fragment>)}{changes.length?' ≈ ':''}{f(sumGamma)}</div></details>
//       <div className="db-formula">{formula}</div>
//       <div className="db-formula db-math-wrap">g(t) ≈ ({f(k)} + ({f(sumDelta)})) × {f(t)} + ({f(m)} + ({f(sumGamma)}))<br/>≈ {f(normalized)}</div>
//       <h5>Quy đổi về đơn vị gói</h5>
//       <p>Giá trị vừa tính nằm trên thang chuẩn hóa. Prophet lưu hệ số quy đổi y_scale = {f(scale)} gói và mức nền = {f(floor)} gói. Thư viện nhân với hệ số quy đổi rồi cộng mức nền.</p>
//       <div className="db-formula">{f(normalized)} × {f(scale)} + ({f(floor)}) ≈ {f(reconstructed)} gói</div>
//       {!agrees&&<p className="db-warning">Không đối chiếu được hệ số lưu trong lần chạy này với xu hướng Prophet. Kết quả chính thức bên dưới vẫn lấy từ Prophet; hãy chạy dự báo mới.</p>}
//       <div className="db-trend-metrics"><div><small>Xu hướng trước làm tròn (Prophet)</small><b>{f(x.trend)} gói</b></div><div><small>Xu hướng sau làm tròn</small><b className="db-blue-value">{fmt(rounded)} gói</b></div></div>
//       <p className="db-explain-note">Các hệ số hiển thị được rút gọn để dễ đọc. Phép tính sử dụng giá trị gốc; số lượng dự báo chính thức được làm tròn sau khi cộng xu hướng, mùa vụ và ngày lễ.</p>
//     </div>
//   </div>;
// }

// function ForecastExplanation({d}: {d: ChiTietDuBao}) {
//   const x=d.giai_thich;
//   const decimal=(n:number, digits=2)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(Object.is(n,-0)?0:n);
//   const rounded=(n:number)=>Math.sign(n)*Math.floor(Math.abs(n)+0.5);
//   const signed=(n:number)=>{const v=rounded(n);return (v>0?'+':'')+decimal(v,0)};
//   if(!x) return <div className="db-explain-old">Lần dự báo này chưa lưu thông tin giải thích. Chạy dự báo mới để xem cách tính.</div>;
//   const totalMagnitude=Math.max(1,Math.abs(x.trend)+Math.abs(x.season)+Math.abs(x.holiday));
//   const active=x.holidays.filter(h=>h.indicator!==0);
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
//       <TrendCalculation d={d}/>
//       <div className="db-component-result"><span>Nhu cầu theo xu hướng</span><strong>{signed(x.trend)} gói</strong></div></>}
//       {part.kind==='season'&&<><h4>Mùa vụ ảnh hưởng bao nhiêu gói?</h4><p>Prophet học những biến động lặp lại trong lịch sử. Đường biểu đồ trên 0 nghĩa là tăng thêm nhu cầu so với xu hướng; dưới 0 nghĩa là giảm đi.</p>
//       {!x.seasonal.length?<p>Mùa vụ không được kích hoạt trong lần chạy này, nên ảnh hưởng bằng 0.</p>:<>{x.season_chart?.length?<ExplanationChart points={x.season_chart} date={d.tu_ngay} zero/>:<p>Lần dự báo này chưa lưu biểu đồ mùa vụ.</p>}<p>{x.seasonal.map(s=>`${['yearly','nam'].includes(s.name)?'Mùa vụ năm':s.name}: chu kỳ ${decimal(s.period)} ngày`).join('; ')}. Prophet sử dụng các sóng sin và cos để học đường biến động này. Mỗi tuần có một vị trí trên đường cong; giá trị tại tuần đó là mức tăng hoặc giảm được mô hình tính sẵn.</p></>}
//       <div className="db-component-result"><span>Ảnh hưởng mùa vụ tại tuần dự báo</span><strong>{signed(x.season)} gói</strong></div></>}
//       {part.kind==='holiday'&&<><h4>Ngày lễ ảnh hưởng bao nhiêu gói?</h4><p>Prophet xem những tuần có cùng dịp lễ trong lịch sử. Nhu cầu chưa xét ngày lễ là xu hướng + mùa vụ. Chênh lệch giữa lượng tiêu thụ thực tế và mức này giúp mô hình học ảnh hưởng của ngày lễ.</p>
//       {active.length===0?<p>Tuần này không có hiệu ứng lễ được áp dụng, nên ảnh hưởng ngày lễ bằng 0 gói.</p>:active.map((h,i)=><section key={i} className="db-holiday-active"><div className="db-explain-line"><b>{h.name}</b><strong>{signed(h.contribution)} gói</strong></div>
//       {h.observations?.length?<><div className="db-history-table-wrap"><table className="db-history-table db-holiday-simple"><thead><tr><th>Tuần lễ trong lịch sử</th><th>Thực tế (gói)</th><th>Chưa xét ngày lễ (gói)</th><th>Chênh lệch (gói)</th></tr></thead><tbody>{h.observations.map((o,j)=><tr key={j}><td>{fmtDate(o.date)}</td><td>{decimal(o.actual)}</td><td>{decimal(o.baseline)}</td><td>{decimal(o.difference)}</td></tr>)}</tbody></table></div><p>Chênh lệch = Thực tế − (Xu hướng + Mùa vụ).</p><div className="db-formula">{decimal(h.observations[0].actual)} − ({decimal(h.observations[0].baseline)}) ≈ {decimal(h.observations[0].difference)} gói</div></>:<p>{h.observations?'Chưa có tuần lễ cùng tên trong dữ liệu huấn luyện; chưa có quan sát lịch sử để ước lượng ảnh hưởng riêng của dịp này.':'Lần chạy cũ chưa lưu dữ liệu đối chiếu ngày lễ.'}</p>}
//       <p>Không lấy nguyên chênh lệch của một tuần làm ảnh hưởng ngày lễ. Prophet học mức ảnh hưởng cùng xu hướng, mùa vụ và phần biến động ngẫu nhiên từ toàn bộ lịch sử; một tuần cũng có thể có nhiều dịp lễ.</p>
//       <div className="db-explain-line"><span>Mức ảnh hưởng đã học (chưa làm tròn)</span><b>{decimal(h.coefficient,4)} gói</b></div>
//       <p>Tuần dự báo có dịp lễ này nên áp dụng hệ số đã học. Nếu không có dịp lễ thì không cộng hệ số này.</p><div className="db-formula">{decimal(h.coefficient,4)} × {decimal(h.indicator,0)} ≈ {decimal(h.contribution,4)} gói</div></section>)}
//       <div className="db-component-result"><span>Tổng ảnh hưởng ngày lễ trong tuần</span><strong>{signed(x.holiday)} gói</strong></div></>}
//       </div></details></div>)}
//     <div className="db-explain-total"><h4>Cách ra số lượng dự báo</h4><div className="db-formula">ŷ(t) = g(t) + s(t) + h(t)</div><p className="db-formula-legend">g(t): xu hướng · s(t): mùa vụ · h(t): ngày lễ</p><div className="db-formula">{decimal(x.trend,2)} + ({decimal(x.season,2)}) + ({decimal(x.holiday,2)}) ≈ {decimal(x.raw,2)} gói</div><div className="db-explain-line"><b>Số lượng dự báo sau làm tròn</b><strong className="db-blue-value">{fmt(d.so_luong_du_bao)} gói</strong></div><p>Hệ thống cộng số gốc rồi giới hạn không âm và làm tròn: phần lẻ dưới 0,5 làm tròn xuống, từ 0,5 làm tròn lên. Phép tính trên hiển thị gần đúng đến 2 chữ số thập phân; số gói chính thức được tính từ giá trị gốc.</p></div>
//   </div></details>;
// }

// function ForecastResults({result,names}: {result:DuBaoResponse; names:Record<string,string>}) {
//   const [expanded,setExpanded] = useState<string[]>([]);
//   const chartCard = useRef<HTMLDivElement>(null);
//   const [chartTooltip, setChartTooltip] = useState<{ start: string; left: number } | null>(null);
//   const sum = (items: ChiTietDuBao[]) => {
//     const qty = items.reduce((total, week) => total + week.so_luong_du_bao, 0);
//     const previous = items.every(week => week.ky_truoc != null)
//       ? items.reduce((total, week) => total + (week.ky_truoc ?? 0), 0)
//       : null;
//     return {qty, previous, difference: previous == null ? null : qty - previous};
//   };
//   const all = result.ket_qua.flatMap(p=>p.ket_qua);
//   const total = sum(all);
//   const weeks = [...new Set(all.map(w=>w.tu_ngay))].sort().map(start=>{
//     const rows = result.ket_qua.flatMap(p=>p.ket_qua.filter(w=>w.tu_ngay===start).map(w=>({p,w})));
//     return {start,end:rows[0].w.den_ngay,rows,...sum(rows.map(r=>r.w)),holidays:[...new Set(rows.flatMap(r=>r.w.ngay_le??[]))]};
//   });
//   const max = Math.max(1,...weeks.map(w=>w.qty));
//   const tooltipIndex = chartTooltip ? weeks.findIndex(week => week.start === chartTooltip.start) : -1;
//   const tooltipWeek = weeks[tooltipIndex];

//   function showChartTooltip(column: HTMLDivElement, start: string) {
//     const card = chartCard.current;
//     if (!card) return;
//     const rect = column.getBoundingClientRect();
//     setChartTooltip({ start, left: rect.left + rect.width / 2 - card.getBoundingClientRect().left });
//   }

//   return <div className="db-results">
//     <div className="db-section-heading"><div><h3>Kết quả dự báo</h3><p>{result.so_tuan_du_bao} tuần · {fmtDate(weeks[0]?.start)} – {fmtDate(weeks[weeks.length-1]?.end)}</p></div><span className="db-status-success">Thành công</span></div>
//     <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
//     <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(total.qty)}</strong><span>gói</span></div></div>
//     <div ref={chartCard} className="db-inner-card db-overview-title" style={{position: "relative"}}>
//       <h4>Tổng nhu cầu theo tuần (gói)</h4>
//       <div className="db-chart-columns db-chart-scroll" onScroll={() => setChartTooltip(null)}>
//         {weeks.map((week, index) => (
//           <div
//             key={week.start}
//             className="db-chart-column"
//             tabIndex={0}
//             role="img"
//             aria-label={`Tuần ${index + 1}. Dự báo ${fmt(week.qty)} gói. Tiêu thụ kỳ trước ${week.previous === null ? "chưa có dữ liệu" : `${fmt(week.previous)} gói`}. Chênh lệch ${week.difference === null ? "chưa có dữ liệu" : `${fmtDifference(week.difference)} gói`}.`}
//             onMouseEnter={event => showChartTooltip(event.currentTarget, week.start)}
//             onMouseLeave={() => setChartTooltip(null)}
//             onFocus={event => showChartTooltip(event.currentTarget, week.start)}
//             onBlur={() => setChartTooltip(null)}
//             onKeyDown={event => {
//               if (event.key === "Escape") setChartTooltip(null);
//             }}
//           >
//             <div className="db-chart-plot">
//               <div className="db-chart-area">
//                 <b className="db-chart-value" style={{bottom: `${week.qty / max * 100}%`}}>{fmt(week.qty)}</b>
//                 <div
//                   className={`db-chart-bar ${week.holidays.length ? "holiday" : ""}`}
//                   style={{height: `${week.qty / max * 100}%`}}
//                 />
//               </div>
//             </div>
//             <strong>Tuần {index + 1}</strong>
//             <small>{shortDate(week.start)}</small>
//           </div>
//         ))}
//       </div>
//       {chartTooltip && tooltipWeek && (
//         <div
//           aria-hidden="true"
//           style={{
//             position: "absolute",
//             zIndex: 2,
//             top: 56,
//             left: `clamp(min(124px, 50%), ${chartTooltip.left}px, max(50%, calc(100% - 124px)))`,
//             transform: "translateX(-50%)",
//             width: 224,
//             maxWidth: "calc(100% - 24px)",
//             boxSizing: "border-box",
//             padding: "10px 12px",
//             border: "1px solid #dbe4f0",
//             borderRadius: 8,
//             background: "#fff",
//             color: "#172554",
//             boxShadow: "0 4px 16px #0f172a26",
//             pointerEvents: "none",
//             fontSize: 13,
//           }}
//         >
//           <strong>Tuần {tooltipIndex + 1} · {shortDate(tooltipWeek.start)}</strong>
//           <dl style={{display: "grid", gridTemplateColumns: "1fr auto", gap: "4px 8px", margin: "6px 0 0"}}>
//             <dt>Dự báo</dt><dd style={{margin: 0, textAlign: "right"}}>{fmt(tooltipWeek.qty)} gói</dd>
//             <dt>Tiêu thụ kỳ trước</dt><dd style={{margin: 0, textAlign: "right"}}>{tooltipWeek.previous === null ? "—" : `${fmt(tooltipWeek.previous)} gói`}</dd>
//             <dt>Chênh lệch</dt><dd style={{margin: 0, textAlign: "right"}}>{tooltipWeek.difference === null ? "—" : `${fmtDifference(tooltipWeek.difference)} gói`}</dd>
//           </dl>
//         </div>
//       )}
//     </div>
//     <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo theo tuần</h3><p>Kỳ trước dùng các tuần đã kết thúc tương ứng. Chênh lệch bằng dự báo trừ kỳ trước. Nhấn vào tuần để xem từng sản phẩm.</p></div><button className="db-outline-button" onClick={()=>setExpanded(expanded.length===weeks.length?[]:weeks.map(w=>w.start))}>{expanded.length===weeks.length?'Thu gọn tất cả':'Mở rộng tất cả'}</button></div>
//     <div className="db-week-table"><div className="db-week-header db-bounds-grid"><span>Tuần</span><span>Dịp lễ</span><span>Kỳ trước</span><span>Tổng dự báo</span><span>Chênh lệch</span><span/></div>{weeks.map((w,i)=><div key={w.start}><button type="button" className="db-week-row db-bounds-grid" aria-expanded={expanded.includes(w.start)} onClick={()=>setExpanded(old=>old.includes(w.start)?old.filter(x=>x!==w.start):[...old,w.start])}><span className="db-week-name"><b>Tuần {i+1}</b><small>{fmtDate(w.start)} – {fmtDate(w.end)}</small></span><span>{w.holidays.join(', ')||'—'}</span><strong>{fmt(w.previous)}</strong><strong className="db-blue-value">{fmt(w.qty)}</strong><strong>{fmtDifference(w.difference)}</strong><Icon name={expanded.includes(w.start)?'down':'right'}/></button>{expanded.includes(w.start)&&<div className="db-week-expanded"><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Sản phẩm</th><th>Kỳ trước (gói)</th><th>Dự báo (gói)</th><th>Chênh lệch (gói)</th></tr></thead><tbody>{w.rows.map(({p,w:d})=><Fragment key={p.ma_san_pham}><tr><td>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]}</td><td title={d.ky_truoc_tu_ngay ? `Tuần đối chiếu bắt đầu ${fmtDate(d.ky_truoc_tu_ngay)}` : undefined}>{fmt(d.ky_truoc)}</td><td className="db-blue-value">{fmt(d.so_luong_du_bao)}</td><td>{fmtDifference(d.chenh_lech ?? (d.ky_truoc == null ? null : d.so_luong_du_bao - d.ky_truoc))}</td></tr><tr><td colSpan={4}><ForecastExplanation d={d}/></td></tr></Fragment>)}</tbody></table></div></div>}</div>)}</div></div>
//     {result.canh_bao?.map((warning,i)=><p key={i} className="db-warning">{warning}</p>)}
//     <p className="db-footer-note">Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}.</p>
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
  type ReactNode,
  type MouseEvent as ReactMouseEvent,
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
  type HinhThucDuBao,
  type DuBaoSanPham,
  type PhanBoKy,
  type KyDuBaoInfo,
} from "../../services/duBaoService";

// import { getMe } from "../../services/authService";
import { useAuth } from "../../auth/AuthContext";
import { navigate } from "../../routes/navigation";
import "./DuBaoKy.css";
import ProphetOptimizerPanel, { withOptimizerTrace } from "./ProphetOptimizerPanel";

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
// Cùng quy tắc ngày với Backend (Asia/Ho_Chi_Minh). Không sửa ngày chạy thật.
function todayVN(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh", year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: string) => parts.find(p => p.type === type)?.value;
  return `${part("year")}-${part("month")}-${part("day")}`;
}
function mondayOf(day: string): string {
  return addDays(day, -((new Date(day + "T00:00:00Z").getUTCDay() + 6) % 7));
}
function monthEnd(month: string): string {
  const [year, m] = month.split('-').map(Number);
  return new Date(Date.UTC(year, m, 0)).toISOString().slice(0,10);
}
function nextYearDay(day: string): string {
  const [year,m,d] = day.split('-').map(Number);
  const month = `${year+1}-${String(m).padStart(2,'0')}`;
  return `${month}-${String(Math.min(d,Number(monthEnd(month).slice(8)))).padStart(2,'0')}`;
}
function lastSunday(day: string): string {
  return addDays(day, -new Date(day+"T00:00:00Z").getUTCDay());
}
function monthOptions(today: string): string[] {
  const [year,m] = today.slice(0,7).split('-').map(Number);
  return Array.from({length:13},(_,i)=>new Date(Date.UTC(year,m-1+i,1)).toISOString().slice(0,7)).filter(month=>{
    const start = month+"-01" > mondayOf(today) ? month+"-01" : mondayOf(today);
    const end = monthEnd(month) < nextYearDay(today) ? monthEnd(month) : nextYearDay(today);
    return addDays(mondayOf(start),6) <= lastSunday(end);
  });
}
function calendarRange(today: string, mode: HinhThucDuBao, weeks: number, month: string, lastMonth: string) {
  const monday = mondayOf(today);
  if (mode === 'TUAN') return {start:monday, end:addDays(monday,weeks*7-1), first:monday};
  if (mode === 'NAM') {
    const year = Number(today.slice(0,4))+1;
    const first=mondayOf(`${year}-01-01`);
    return {start:first,end:lastSunday(`${year}-12-31`),first};
  }
  const start = month+'-01' > monday ? month+'-01' : monday;
  const limit = nextYearDay(today);
  const end = monthEnd(lastMonth) < limit ? monthEnd(lastMonth) : limit;
  return {start:mondayOf(start),end:lastSunday(end),first:mondayOf(start)};
}
function labelKy(result: KyDuBaoInfo & {so_tuan_du_bao:number}) {
  if (result.hinh_thuc === 'NAM' && result.ky_tu_ngay) return `Năm ${result.ky_tu_ngay.slice(0,4)}`;
  if (result.hinh_thuc === 'THANG' && result.ky_tu_ngay) return `Tháng ${result.ky_tu_ngay.slice(5,7)}/${result.ky_tu_ngay.slice(0,4)}${result.ky_den_ngay && result.ky_den_ngay.slice(0,7)!==result.ky_tu_ngay.slice(0,7)?` – ${result.ky_den_ngay.slice(5,7)}/${result.ky_den_ngay.slice(0,4)}`:""}`;
  return `${result.so_tuan_du_bao} tuần`;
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
function ExplanationChart({points, date, zero = false, residuals = false}: {points: {date:string;value:number;actual?:number}[]; date:string; zero?:boolean; residuals?:boolean}) {
  if (!points.length) return null;
  const values = points.flatMap(p=>p.actual===undefined?[p.value]:[p.value,p.actual]);
  const lo = Math.min(...values, ...(zero?[0]:[]));
  const hi = Math.max(...values, ...(zero?[0]:[]));
  const range = Math.max(1,hi-lo);
  const yTicks = zero ? [...new Set([lo,0,hi])].sort((a,b)=>a-b) : [lo,(lo+hi)/2,hi];
  const weekMs = 7 * 24 * 60 * 60 * 1000;
  const firstDate = points[0].date;
  const firstTime = Date.parse(firstDate);
  const weekOffset = (value: string) => Math.round((Date.parse(value) - firstTime) / weekMs);
  const lastTick = zero ? points.length - 1 : weekOffset(points[points.length - 1].date);
  const width = zero ? 690 : Math.max(690, 84 + lastTick * 49);
  const right = width - 24;
  const tickX = (index: number) => 56 + index * (right - 56) / Math.max(1, lastTick);
  const xx = (index: number) => tickX(zero ? index : weekOffset(points[index].date));
  const yy = (v:number)=>22+(hi-v)*150/range;
  const selected=points.findIndex(p=>p.date===date);
  const ticks = zero
    ? [...new Set([0, Math.floor(lastTick / 2), lastTick])].map(index => ({
        index, date: points[index].date,
      }))
    : Array.from({length: lastTick + 1}, (_, index) => ({
        index, date: addDays(firstDate, index * 7),
      }));
  const chart = <svg viewBox={`0 0 ${width} 210`} style={zero ? undefined : {width: "100%", minWidth: width, height: "auto"}} role="img" aria-label={zero?'Biểu đồ ảnh hưởng mùa vụ':'Biểu đồ xu hướng và nhu cầu lịch sử theo tuần'}>
    {yTicks.map((v,i)=><g key={i}><line x1="56" x2={right} y1={yy(v)} y2={yy(v)} stroke="#dbe5f1"/><text x="49" y={yy(v)+4} textAnchor="end">{Math.round(v)}</text></g>)}
    {zero && <line x1="56" x2="666" y1={yy(0)} y2={yy(0)} stroke="#64748b" strokeDasharray="5 4"/>}
    <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={points.map((p,i)=>`${xx(i)},${yy(p.value)}`).join(' ')}/>
    {residuals&&points.map((p,i)=>p.actual!==undefined?<line key={`residual-${i}`} x1={xx(i)} x2={xx(i)} y1={yy(p.actual)} y2={yy(p.value)} stroke="#dc2626" strokeDasharray="4 3"><title>{`Sai số: ${p.actual-p.value} gói`}</title></line>:null)}
    {points.map((p,i)=>p.actual!==undefined?<circle key={i} cx={xx(i)} cy={yy(p.actual)} r="3" fill="#94a3b8"><title>{`${fmtDate(p.date)}: ${fmt(p.actual)} gói thực tế`}</title></circle>:null)}
    {selected>=0&&<g><line x1={xx(selected)} x2={xx(selected)} y1="15" y2="178" stroke="#2563eb" strokeDasharray="4 4"/><circle cx={xx(selected)} cy={yy(points[selected].value)} r="5" fill="#2563eb"><title>{`${fmtDate(date)}: ${fmt(points[selected].value)} gói`}</title></circle></g>}
    {ticks.map(tick => (
      <text key={tick.index} x={tickX(tick.index)} y="197" textAnchor="middle" fontWeight={!zero && tick.date === date ? 700 : undefined}>
        <title>{`Tuần bắt đầu ${fmtDate(tick.date)}`}</title>{shortDate(tick.date)}
      </text>
    ))}
  </svg>;
  return <div className="db-explain-chart">
    {zero ? chart : <div style={{overflowX: "auto"}}>{chart}</div>}
    <p>{zero?'Đường xanh: số gói tăng hoặc giảm do mùa vụ. Đường đứt ngang: không tác động.':residuals?'Đường xanh: lượng ước lượng sau huấn luyện; chấm xám: thực tế; nét đỏ: sai số.':'Trục ngang hiển thị ngày bắt đầu mỗi tuần. Đường xanh là xu hướng Prophet, chấm xám là lượng tiêu thụ thực tế.'} {selected>=0?'Đường đứng đánh dấu tuần đang xem.':''}</p>
  </div>;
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
  const dates=[changes[index-1]?.date ?? start, cp.date, changes[index+1]?.date ?? addDays(start,duration)];
  const vals=[y0,y1,y2];
  const lo=Math.min(...vals), hi=Math.max(...vals);
  const padding=Math.max((hi-lo)*0.18,0.01);
  const low=lo-padding, high=hi+padding;
  const xx=[78,78+534*w1/(w1+w2),612];
  const yy=(v:number)=>24+150*(high-v)/(high-low);
  const ticks=Array.from({length:4},(_,i)=>low+(high-low)*i/3);
  const precise=(v:number)=>v===0?'0':Math.abs(v)<1e-8?v.toExponential(9).replace('.',','):new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:15,useGrouping:false}).format(v);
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
// Read-only explanation of the fitted Prophet model. No hard-coded product parameters.
function TrendCalculation({d}: {d: ChiTietDuBao}) {
  const x=d.giai_thich, detail=x?.trend_detail;
  const [selected,setSelected]=useState(0);
  const [segment,setSegment]=useState(0);
  const [week,setWeek]=useState('');
  const [rawUnit,setRawUnit]=useState(false);
  const [salesIndex,setSalesIndex]=useState(0);
  const [onlyChanged,setOnlyChanged]=useState(false);
  const [kWeek,setKWeek]=useState('');
  const [optimizerMounted,setOptimizerMounted]=useState(false);
  if(!detail || !x) return <p>Lần chạy này chưa lưu hệ số. Vui lòng chạy dự báo mới.</p>;
  const {k,m,t,start,time_scale_days:duration,y_scale:scale,floor,changes}=detail;
  if(!Number.isFinite(duration)||duration<=0||!Number.isFinite(scale)||scale<=0) return <p>Thông tin chuẩn hóa không hợp lệ. Vui lòng chạy dự báo mới.</p>;
  const f=(v:number)=>!Number.isFinite(v)?'—':v===0?'0':Math.abs(v)<1e-6?v.toExponential(10).replace('.',','):new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:15,useGrouping:false}).format(v);
  const diff=(a:string,b:string)=>(Date.parse(a+'T00:00:00Z')-Date.parse(b+'T00:00:00Z'))/86400000;
  const end=addDays(start,duration), days=diff(d.tu_ngay,start);
  const tr=x.training, history=tr?.history??[], examples=tr?.examples??[];
  const first=history[0]??examples[0], last=history[history.length-1]??examples[examples.length-1];
  const at=(u:number)=>m+k*u+changes.reduce((v,p)=>v+p.delta*Math.max(0,u-p.s),0);
  const raw=(u:number)=>at(u)*scale+floor;
  const firstEnd=changes[0]?.s??1, firstDate=changes[0]?.date??end;
  const kRows=history.filter(h=>h.t>=0 && h.t<=firstEnd && [h.fitted,h.season,h.holiday,h.residual,h.floor].every(v=>typeof v==='number'&&Number.isFinite(v))).map(h=>{
    const fl=h.floor!, actual=h.y_scaled, error=h.residual!/scale, fitted=actual-error;
    const season=h.season!/scale, holiday=h.holiday!/scale, trend=fitted-season-holiday;
    return {...h,fl,actual,error,fittedScaled:fitted,seasonScaled:season,holidayScaled:holiday,trend,kCheck:h.t>0?(trend-m)/h.t:null};
  });
  const validK=kRows.filter(h=>h.kCheck!==null);
  const selectedK=kRows.find(h=>h.date===kWeek)??validK[0]??kRows[0];
  const meanK=validK.length?validK.reduce((a,h)=>a+h.kCheck!,0)/validK.length:null;
  const sumD=changes.reduce((v,p)=>v+(p.active?p.delta:0),0), sumG=changes.reduce((v,p)=>v+(p.active?p.gamma:0),0);
  const normalized=(k+sumD)*t+m+sumG, reconstructed=normalized*scale+floor;
  const cpIndex=Math.min(selected,Math.max(0,changes.length-1)), cp=changes[cpIndex];
  const segIndex=Math.min(segment,changes.length), left=changes[segIndex-1]?.date??start, right=changes[segIndex]?.date??end;
  const dates=Array.from({length:Math.max(1,Math.floor(diff(right,left)/7)+1)},(_,i)=>addDays(left,i*7));
  const picked=dates.includes(week)?week:dates[0];
  const u=diff(picked,start)/duration;
  const active=changes.filter(p=>p.s<=u+1e-12), localD=active.reduce((a,p)=>a+p.delta,0),localG=active.reduce((a,p)=>a+p.gamma,0);
  const fraction=(a:ReactNode,b:ReactNode)=><span className="db-math-fraction"><span>{a}</span><span>{b}</span></span>;
  const formula=(children:ReactNode)=><div className="db-formula db-v4-formula">{children}</div>;
  const section=(id:string,title:string,value:string,children:ReactNode)=><details className="db-v4-step" data-step={id} onToggle={e=>{if(id==='k' && e.currentTarget.open) setOptimizerMounted(true);}}><summary><span>{title}<small>{value}</small></span><Icon name="down"/></summary><div className="db-v4-body">{children}</div></details>;
  // Keep links scoped to this particular forecast row, not duplicate IDs elsewhere.
  const jump=(e:ReactMouseEvent<HTMLButtonElement>,id:string)=>{const root=e.currentTarget.closest('.db-v4-trend');const target=root?.querySelector<HTMLDetailsElement>(`[data-step="${id}"]`);if(target){target.open=true;let parent=target.parentElement?.closest('details');while(parent&&root?.contains(parent)){parent.open=true;parent=parent.parentElement?.closest('details')??null;}target.scrollIntoView({block:'nearest'});}};
  const link=(id:string,label:string)=><button type="button" className="db-v4-link" onClick={e=>jump(e,id)}>{label} →</button>;
  const timeline=(date:string)=>{const n=diff(date,start);const max=Math.max(duration,n,1);const px=(v:number)=>40+620*v/max;return <svg className="db-v4-timeline" viewBox="0 0 700 115" role="img" aria-label="Khoảng cách thời gian tính từ tuần đầu"><line x1="40" x2="660" y1="43" y2="43" stroke="#94a3b8" strokeWidth="2"/><circle cx="40" cy="43" r="5" fill="#2563eb"/><circle cx={px(duration)} cy="43" r="4" fill="#94a3b8"/><circle cx={px(n)} cy="43" r="6" fill="#b45309"/><text x="40" y="20" textAnchor="start">{fmtDate(start)}</text><text x={px(duration)} y="65" textAnchor="end">{fmtDate(end)}</text><text x={px(n)} y="90" textAnchor={n===0?'start':'end'} fill="#b45309">{fmtDate(date)} · {f(n)} ngày</text><text x="350" y="108" textAnchor="middle">Thời gian huấn luyện: {f(duration)} ngày</text></svg>};
  const chart=(ds:string[],selectedDate?:string)=>{const vals=ds.map(a=>rawUnit?raw(diff(a,start)/duration):at(diff(a,start)/duration));const lo=Math.min(...vals),hi=Math.max(...vals),pad=Math.max((hi-lo)*.15,rawUnit ? .001 : 1e-8);const yy=(v:number)=>25+145*(hi+pad-v)/(hi-lo+2*pad);const xx=(i:number)=>95+530*i/Math.max(1,ds.length-1);return <div className="db-v4-chart"><svg viewBox="0 0 700 225" role="img" aria-label="Đường xu hướng theo tuần"><path d="M80 15 V185 H655" fill="none" stroke="#94a3b8"/>{[0,1,2,3].map(i=>{const v=lo+(hi-lo)*i/3;return <g key={i}><line x1="80" x2="655" y1={yy(v)} y2={yy(v)} stroke="#e2e8f0"/><text x="74" y={yy(v)+4} textAnchor="end">{Number(v.toPrecision(8))}</text></g>})}<polyline points={vals.map((v,i)=>`${xx(i)},${yy(v)}`).join(' ')} fill="none" stroke="#2563eb" strokeWidth="3"/>{vals.map((v,i)=><g key={ds[i]}><circle cx={xx(i)} cy={yy(v)} r={ds[i]===selectedDate?6:4} fill={changes.some(p=>p.date===ds[i])?'#b45309':'#2563eb'}><title>{fmtDate(ds[i])}: {f(v)}</title></circle>{(ds.length<=8||i===0||i===ds.length-1||ds[i]===selectedDate)&&<><text x={xx(i)} y={yy(v)-10} textAnchor="middle">{Number(v.toPrecision(9))}</text><text x={xx(i)} y={205+(i%2)*12} textAnchor="middle">{fmtDate(ds[i]).slice(0,5)}</text></>}</g>)}</svg><p>Đường xu hướng đã học ({rawUnit?'gói':'chuẩn hóa'}); trục tung thu hẹp. Rê chuột để xem số đầy đủ.</p></div>};
  const unitControl=<label>Đơn vị biểu đồ <select value={rawUnit?'raw':'scaled'} onChange={e=>setRawUnit(e.target.value==='raw')}><option value="scaled">Chuẩn hóa</option><option value="raw">Số gói</option></select></label>;
  const wrap=section;
  const endpoint=(a:string)=>{const n=diff(a,start), v=n/duration;return <>{timeline(a)}{formula(<>t = {fraction(`${fmtDate(a)} − ${fmtDate(start)}`,duration)} = {fraction(n,duration)} ≈ {f(v)}</>)}{formula(<>g(t) = kt + m = {f(k)} × {fraction(n,duration)} + ({f(m)}) ≈ {f(at(v))}</>)}{formula(<>G(t) = g(t) × y_scale + floor ≈ {f(at(v))} × {f(scale)} + ({f(floor)}) ≈ {f(raw(v))} gói</>)}<p>Đây là đường xu hướng đã học từ hệ số Prophet, không phải lượng bán thực tế.</p></>};
  const sample=history[Math.min(salesIndex,Math.max(0,history.length-1))];
  const maxY=history.length?Math.max(...history.map(h=>Math.abs(h.y))):null;
  return <div className="db-v4-trend db-trend-calculation">
    <h4>Công thức tính xu hướng</h4>{formula(<>g(t) = (k + a(t)<sup>T</sup>δ)t + (m + a(t)<sup>T</sup>γ)</>)}
    <p>k: tốc độ ban đầu; m: mức ban đầu; t: thời gian chuẩn hóa; δ: thay đổi tốc độ; a(t): chỉ báo; γ: điều chỉnh hệ số chặn.</p>
    <div className="db-v4-actions"><button type="button" onClick={e=>e.currentTarget.closest('.db-v4-trend')?.querySelectorAll<HTMLDetailsElement>('.db-v4-step').forEach(v=>v.open=true)}>Mở rộng tất cả</button><button type="button" onClick={e=>e.currentTarget.closest('.db-v4-trend')?.querySelectorAll<HTMLDetailsElement>('details').forEach(v=>v.open=false)}>Thu gọn tất cả</button></div>
    {wrap('t','Bước 1. Thời gian chuẩn hóa (t)',`t = ${f(t)}`,<>{formula(<>t = {fraction('Tuần dự báo − tuần đầu huấn luyện','Tuần cuối huấn luyện − Tuần đầu huấn luyện')}</>)}{formula(<>t = {fraction(`${fmtDate(d.tu_ngay)} − ${fmtDate(start)}`,`${fmtDate(end)} − ${fmtDate(start)}`)} = {fraction(days,duration)} ≈ {f(t)}</>)}{timeline(d.tu_ngay)}</>)}
    {wrap('k','Bước 2. Tốc độ tăng giảm ban đầu (k)',`k = ${f(k)}`,<>
      {optimizerMounted && <ProphetOptimizerPanel d={d}/>}
      <details className="db-v4-step"><summary>Kiểm chứng k sau huấn luyện (phần bổ sung V6)</summary><div className="db-v4-body"><p>Phép kiểm chứng sau huấn luyện, không phải quá trình học k.</p>
      <p>Đoạn đầu: {fmtDate(start)} – {fmtDate(firstDate)}. Tại đúng changepoint đầu tiên, phần điều chỉnh xu hướng của điểm đó bằng 0.</p>
      {kRows.length>0?<>
        <ExplanationChart points={kRows.map(h=>({date:h.date,value:h.fitted!,actual:h.y}))} date={selectedK?.date??start} residuals/>
        <p>Biểu đồ: lượng bán thực tế và lượng ước lượng trên dữ liệu huấn luyện, đơn vị gói.</p>
        <div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Tuần</th><th>Thực tế (gói)</th><th>Ước lượng (gói)</th><th>Sai số (gói)</th><th>Mùa vụ (gói)</th><th>Ngày lễ (gói)</th><th>t</th><th>g(t) chuẩn hóa</th><th>k kiểm chứng</th></tr></thead><tbody>{kRows.map(h=><tr key={h.date}><td><button type="button" className="db-v4-link" onClick={()=>setKWeek(h.date)}>{fmtDate(h.date)}</button></td><td>{f(h.y)}</td><td>{f(h.fitted!)}</td><td>{f(h.residual!)}</td><td>{f(h.season!)}</td><td>{f(h.holiday!)}</td><td>{f(h.t)}</td><td>{f(h.trend)}</td><td>{h.kCheck===null?'Không chia cho 0':f(h.kCheck)}</td></tr>)}</tbody></table></div>
        <label>Chọn tuần để xem phép tính <select value={selectedK?.date??''} onChange={e=>setKWeek(e.target.value)}>{kRows.map(h=><option key={h.date} value={h.date}>{fmtDate(h.date)}</option>)}</select></label>
        {selectedK&&<>
          {section('k1','2.1. Lượng bán thực tế và chuẩn hóa',`${f(selectedK.y)} gói`,<>{formula(<>y′ = {fraction('y − floor','y_scale')} = {fraction(`${f(selectedK.y)} − (${f(selectedK.fl)})`,f(scale))} ≈ {f(selectedK.actual)}</>)}<p>y lấy từ dữ liệu huấn luyện; floor và y_scale lấy từ Prophet.</p></>)}
          {section('k2','2.2. Sai số sau huấn luyện',f(selectedK.error),<>{formula(<>ŷ gốc = {fraction('Ước lượng gốc − floor','y_scale')} = {fraction(`${f(selectedK.fitted!)} − (${f(selectedK.fl)})`,f(scale))} ≈ {f((selectedK.fitted!-selectedK.fl)/scale)}</>)}{formula(<>e = y′ − ŷ gốc = {f(selectedK.actual)} − ({f((selectedK.fitted!-selectedK.fl)/scale)}) ≈ {f(selectedK.error)}</>)}<p>Ước lượng gốc lấy từ mô hình đã fit (trend + additive_terms); sai số có dấu, không phải MAE. Đây không phải dữ liệu có sẵn trước fit.</p></>)}
          {section('k3','2.3. Tính lại lượng bán ước lượng',f(selectedK.fittedScaled),formula(<>ŷ = y′ − e = {f(selectedK.actual)} − ({f(selectedK.error)}) ≈ {f(selectedK.fittedScaled)}</>))}
          {section('k4','2.4. Mùa vụ, ngày lễ và xu hướng',f(selectedK.trend),<>{formula(<>s = {fraction(f(selectedK.season!),f(scale))} ≈ {f(selectedK.seasonScaled)}</>)}{formula(<>h = {fraction(f(selectedK.holiday!),f(scale))} ≈ {f(selectedK.holidayScaled)}</>)}<p>Mùa vụ và ngày lễ lấy từ predict_seasonal_components của chính mô hình đã fit tại tuần được chọn.</p>{formula(<>g(t) = ŷ − s − h = {f(selectedK.fittedScaled)} − ({f(selectedK.seasonScaled)}) − ({f(selectedK.holidayScaled)}) ≈ {f(selectedK.trend)}</>)}{formula(<>G(t) = g(t) × y_scale + floor = {f(selectedK.trend)} × {f(scale)} + ({f(selectedK.fl)}) ≈ {f(selectedK.trend*scale+selectedK.fl)} gói</>)}</>)}
          {section('kt','2.5. Mức nền m và thời gian t',`m = ${f(m)}`,<>{formula(<>m = {f(m)} (model.params["m"])</>)}{timeline(selectedK.date)}{formula(<>t = {fraction(`${fmtDate(selectedK.date)} − ${fmtDate(start)}`,duration)} = {fraction(diff(selectedK.date,start),duration)} ≈ {f(selectedK.t)}</>)}<p>m được học đồng thời với k, không phải lượng bán tuần đầu.</p></>)}
          {section('kcheck','2.6. Thay số kiểm chứng k',selectedK.kCheck===null?'t = 0':f(selectedK.kCheck),<>{formula(<>kᵢ = {fraction('g(tᵢ) − m','tᵢ')}</>)}{selectedK.kCheck===null?<p>Tuần đầu t = 0 nên không xác định k bằng phép chia. Chọn tuần tiếp theo.</p>:formula(<>kᵢ = {fraction(`${f(selectedK.trend)} − (${f(m)})`,f(selectedK.t))} ≈ {f(selectedK.kCheck)}</>)}</>)}
        </>}
        <h5>2.7. Trung bình hệ số k của các tuần hợp lệ</h5>
        {meanK===null?<p>Không có tuần với t khác 0 để kiểm chứng.</p>:<>{formula(<>k TB = {fraction('Σ kᵢ',validK.length)} = {fraction(validK.map(h=>`(${f(h.kCheck!)})`).join(' + '),validK.length)} ≈ {f(meanK)}</>)}{formula(<>k Prophet = {f(k)}; |k TB − k Prophet| = |{f(meanK)} − ({f(k)})| ≈ {f(Math.abs(meanK-k))}</>)}<p>{Math.abs(meanK-k)<=1e-8*Math.max(1,Math.abs(k))?'Đối chiếu khớp trong sai số số học.':'Có chênh lệch; kiểm tra dữ liệu đã lưu. Kết quả chính thức không bị thay đổi.'}</p></>}
      </>:<p>Lần chạy này chưa lưu lượng ước lượng và sai số từng tuần. Chạy dự báo mới để kiểm chứng k; không tự tạo dữ liệu.</p>}
      {section('training','2.8. Nguồn gốc k và m — huấn luyện Prophet','Tham số gốc từ model.params',<>
        <p>2.8a. Lượng bán đầu và cuối của toàn bộ dữ liệu huấn luyện (không phải hai đầu đoạn changepoint).</p>
        {first&&last?<div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Tuần</th><th>Lượng bán</th><th>t</th><th>y chuẩn hóa</th></tr></thead><tbody>{[first,last].map((h,i)=><tr key={i}><td>{fmtDate(h.date)}</td><td>{f(h.y)}</td><td>{f(h.t)}</td><td>{f(h.y_scaled)}</td></tr>)}</tbody></table></div>:<p>Chưa lưu lượng bán đầu/cuối. Chạy dự báo mới.</p>}
        {section('scale','2.8b. Hệ số chuẩn hóa y_scale',`${f(scale)} gói`,<><p>Phương pháp: {tr?.scaling??'chưa lưu'}. Với absmax và floor = 0, y_scale là max |y| (nếu tất cả bằng 0 thì dùng 1).</p>{history.length>0?<><div className="db-v4-chart"><svg viewBox="0 0 700 200" role="img" aria-label="Lượng bán thực tế toàn bộ tuần huấn luyện">{history.map((h,i)=>{const height=Math.abs(h.y)/Math.max(1,maxY??1)*145;return <rect key={h.date} x={35+i*630/history.length} y={170-height} width={Math.max(1,630/history.length-1)} height={height} fill={i===salesIndex?'#2563eb':Math.abs(h.y)===maxY?'#b45309':'#a6bddf'}><title>{fmtDate(h.date)}: {f(h.y)} gói</title></rect>})}<text x="35" y="190">{fmtDate(history[0].date)}</text><text x="665" y="190" textAnchor="end">{fmtDate(history[history.length-1].date)}</text></svg></div><p>Max |y| = {f(maxY??0)} gói, tuần {history.filter(h=>Math.abs(h.y)===maxY).map(h=>fmtDate(h.date)).join(', ')}.</p><label>Chọn tuần <select value={Math.min(salesIndex,history.length-1)} onChange={e=>setSalesIndex(Number(e.target.value))}>{history.map((h,i)=><option key={h.date} value={i}>{fmtDate(h.date)} — {f(h.y)} gói</option>)}</select></label>{sample&&formula(<>y′ = {fraction(`${f(sample.y)} − (${f(floor)})`,f(scale))} ≈ {f(sample.y_scaled)}</>)}</>:<p>Lịch sử cũ chưa lưu đầy đủ các tuần. Không dựng dữ liệu giả; chạy lại để xem biểu đồ.</p>}</>)}
        <h5>2.8c. Tính k₀ và m₀ khởi tạo</h5>{first&&last&&last.t!==first.t?<>{formula(<>k₀ = {fraction('y′ cuối − y′ đầu','t cuối − t đầu')} = {fraction(`${f(last.y_scaled)} − (${f(first.y_scaled)})`,`${f(last.t)} − (${f(first.t)})`)} ≈ {f((last.y_scaled-first.y_scaled)/(last.t-first.t))}</>)}{formula(<>m₀ = y′ đầu − k₀ × t đầu ≈ {f(first.y_scaled-(last.y_scaled-first.y_scaled)/(last.t-first.t)*first.t)}</>)}</>:<p>Không đủ dữ liệu khởi tạo.</p>}
        <h5>2.8d. Tối ưu đồng thời các tham số</h5><p>fit() dùng toàn bộ dữ liệu, mùa vụ, ngày lễ và changepoint để tối ưu hàm mục tiêu (MAP nếu mcmc_samples = 0). Các k, m, δ và beta được học đồng thời. Xem nhật ký thực tế ở bảng phía trên nếu có.</p>{formula(<>k = {f(k)}; m = {f(m)}</>)}<p>Nguồn: model.params["k"], model.params["m"]. Đây là nguồn gốc thực sự, các phép độ dốc chỉ kiểm tra lại.</p>
      </>)}
      <p>Phép tính trên là kiểm chứng sau huấn luyện, không phải cách tìm k lần đầu. Kết quả dự báo luôn sử dụng hệ số gốc từ Prophet.</p></div></details>
    </>)}
    {wrap('m','Bước 3. Mức xu hướng ban đầu (m)',`m = ${f(m)}`,<>{formula(<>m = g(0) = {fraction('Xu hướng tuần đầu (gói) − floor','y_scale')} ≈ {fraction(`${f(raw(0))} − (${f(floor)})`,f(scale))} ≈ {f(m)}</>)}{section('m1','3.1. Xu hướng tại tuần đầu',`${f(raw(0))} gói`,endpoint(start))}{section('m2','3.2. Hệ số chuẩn hóa',f(scale),<>{link('scale','Xem mục 2.8b trong bước 2')}<p>y_scale lấy trực tiếp từ mô hình.</p></>)}{section('m3','3.3. Tại sao g(0) = m?','t = 0',<>{timeline(start)}{formula(<>g(0) = k × 0 + m = m = {f(m)}</>)}</>)}{formula(<>m ≈ {fraction(`${f(raw(0))} − (${f(floor)})`,f(scale))} ≈ <strong>{f(m)}</strong></>)}<p>Kiểm tra m đã học ở mục 2.8d.</p></>)}
    {wrap('cp','Bước 4. Điểm thay đổi xu hướng',`${changes.length} changepoint`,<><p>Quan sát: {tr?.count??'chưa lưu'}; phạm vi lựa chọn: {tr?f(tr.changepoint_range*100)+'%':'chưa lưu'}. Hiển thị ngày thực tế từ model.changepoints, không tự chọn lại.</p>{tr&&formula(<>Số quan sát trong phạm vi = ⌊{tr.count} × {f(tr.changepoint_range)}⌋ = {Math.floor(tr.count*tr.changepoint_range)}</>)}{cp?<><label>Chọn changepoint <select value={cpIndex} onChange={e=>setSelected(Number(e.target.value))}>{changes.map((p,i)=><option key={i} value={i}>Điểm {i+1} — {fmtDate(p.date)}</option>)}</select></label>{timeline(cp.date)}{formula(<>s<sub>{cpIndex+1}</sub> = {fraction(`${fmtDate(cp.date)} − ${fmtDate(start)}`,duration)} = {fraction(diff(cp.date,start),duration)} ≈ {f(cp.s)}</>)}</>:<p>Không có changepoint.</p>}</>)}
    {wrap('delta','Bước 5. Mức thay đổi tốc độ (δ)',`${changes.length} hệ số`,<>{cp?<><label>Chọn điểm <select value={cpIndex} onChange={e=>setSelected(Number(e.target.value))}>{changes.map((p,i)=><option key={i} value={i}>Điểm {i+1} — {fmtDate(p.date)}</option>)}</select></label>{formula(<>δ<sub>{cpIndex+1}</sub> = k sau − k trước = {f(cp.delta)}</>)}<p>Delta lấy từ model.params["delta"]. Hình và phép tính sau dùng để kiểm tra độ dốc.</p><TrendSlopeVisual detail={detail} index={cpIndex}/>{link('weeks','Xem cách tính từng tuần ở bước 8')}</>:<p>Không có hệ số thay đổi.</p>}</>)}
    {wrap('active','Bước 6. Biến chỉ báo a(t)',`${changes.filter(p=>p.active).length}/${changes.length} điểm đã đến`,<>{formula(<>aⱼ(t) = 0 nếu t &lt; sⱼ; = 1 nếu t ≥ sⱼ</>)}{cp&&formula(<>{f(t)} {cp.active?'≥':'<'} {f(cp.s)} ⇒ a<sub>{cpIndex+1}</sub>(t) = {cp.active?1:0}</>)}<p>Nguồn t: bước 1; s: bước 4.</p></>)}
    {wrap('gamma','Bước 7. Hệ số điều chỉnh (γ)',`${changes.length} hệ số`,<>{formula(<>γⱼ = −sⱼ × δⱼ</>)}{cp&&formula(<>γ<sub>{cpIndex+1}</sub> = −({f(cp.s)}) × ({f(cp.delta)}) ≈ {f(cp.gamma)}</>)}<p>Gamma giúp hai đoạn nối liền tại changepoint. Nguồn: bước 4 và 5.</p><svg viewBox="0 0 600 130" className="db-v4-timeline" role="img" aria-label="Minh họa gamma nối liền hai đoạn"><path d="M20 95 L140 75 M140 45 L270 10 M330 95 L450 75 L580 40" fill="none" stroke="#2563eb" strokeWidth="3"/><path d="M140 75 V45" stroke="#b45309" strokeDasharray="4 3"/><text x="140" y="120" textAnchor="middle">Không có gamma</text><text x="450" y="120" textAnchor="middle">Có gamma</text></svg></>)}
    {wrap('weeks','Bước 8. Đường xu hướng theo từng tuần','Chọn đoạn và tuần',<>{formula(<>Trước điểm 1: g(t) = kt + m</>)}{formula(<>Sau điểm 1: g(t) = (k + δ₁)t + (m + γ₁)</>)}{formula(<>Sau điểm 2: g(t) = (k + δ₁ + δ₂)t + (m + γ₁ + γ₂)</>)}<label>Chọn đoạn <select value={segIndex} onChange={e=>{setSegment(Number(e.target.value));setWeek('')}}>{Array.from({length:changes.length+1},(_,i)=><option key={i} value={i}>Đoạn {i+1}: {fmtDate(changes[i-1]?.date??start)} – {fmtDate(changes[i]?.date??end)}</option>)}</select></label>{unitControl}{chart(dates,picked)}<div className="db-v4-weeks">{dates.map(a=><button type="button" key={a} aria-pressed={a===picked} onClick={()=>setWeek(a)}>{fmtDate(a)}</button>)}</div>{timeline(picked)}{formula(<>t = {fraction(`${fmtDate(picked)} − ${fmtDate(start)}`,duration)} = {fraction(diff(picked,start),duration)} ≈ {f(u)}</>)}{formula(<>{active.length===0?'g(t) = kt + m':'g(t) = (k + Σδ)t + (m + Σγ)'} ≈ ({f(k)} + ({f(localD)})) × {f(u)} + ({f(m)} + ({f(localG)})) ≈ {f(at(u))}</>)}{formula(<>G(t) = {f(at(u))} × {f(scale)} + ({f(floor)}) ≈ <strong>{f(raw(u))} gói</strong></>)}<p>k, m: bước 2–3; δ, γ: bước 5–7. Tại đúng changepoint, điều chỉnh riêng của điểm đó triệt tiêu.</p><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Tuần</th><th>t</th><th>g(t)</th><th>G(t), gói</th></tr></thead><tbody>{dates.map(a=>{const v=diff(a,start)/duration;return <tr key={a}><td>{fmtDate(a)}</td><td>{f(v)}</td><td>{f(at(v))}</td><td>{f(raw(v))}</td></tr>})}</tbody></table></div></>)}
    {wrap('sum','Bước 9. Tổng các hệ số điều chỉnh',`Σδ = ${f(sumD)}; Σγ = ${f(sumG)}`,<>{formula(<>a(t)<sup>T</sup>δ = Σ aⱼ(t)δⱼ ≈ {f(sumD)}</>)}{formula(<>a(t)<sup>T</sup>γ = Σ aⱼ(t)γⱼ ≈ {f(sumG)}</>)}<label><input type="checkbox" checked={onlyChanged} onChange={e=>setOnlyChanged(e.target.checked)}/> Chỉ xem δ khác 0 (không thay đổi phép tính)</label><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Điểm</th><th>Ngày</th><th>s</th><th>δ</th><th>a(t)</th><th>γ</th></tr></thead><tbody>{changes.map((p,i)=>({p,i})).filter(({p})=>!onlyChanged||p.delta!==0).map(({p,i})=><tr key={i}><td>{i+1}</td><td>{fmtDate(p.date)}</td><td>{f(p.s)}</td><td>{f(p.delta)}</td><td>{p.active?1:0}</td><td>{f(p.gamma)}</td></tr>)}</tbody></table></div><details className="db-v4-step"><summary>Phép cộng từng điểm <Icon name="down"/></summary>{formula(<>{changes.map(p=>`${p.active?1:0} × (${f(p.delta)})`).join(' + ')||'0'} ≈ {f(sumD)}</>)}{formula(<>{changes.map(p=>`${p.active?1:0} × (${f(p.gamma)})`).join(' + ')||'0'} ≈ {f(sumG)}</>)}</details></>)}
    {wrap('result','Bước 10. Tính kết quả xu hướng',`${Math.sign(x.trend)*Math.floor(Math.abs(x.trend)+.5)} gói`,<><div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Thông số</th><th>Giá trị</th><th>Nguồn</th></tr></thead><tbody>{[['t',f(t),'t','1'],['k',f(k),'k','2'],['m',f(m),'m','3'],['Σδ',f(sumD),'sum','9'],['Σγ',f(sumG),'sum','9'],['y_scale',f(scale),'scale','2.8b']].map(([a,b,c,e])=><tr key={a}><td>{a}</td><td>{b}</td><td>{link(c,`Bước ${e}`)}</td></tr>)}</tbody></table></div>{formula(<>g(t) = (k + a(t)<sup>T</sup>δ)t + (m + a(t)<sup>T</sup>γ) ≈ ({f(k)} + ({f(sumD)})) × {f(t)} + ({f(m)} + ({f(sumG)})) ≈ {f(normalized)}</>)}{formula(<>G(t) = g(t) × y_scale + floor ≈ {f(normalized)} × {f(scale)} + ({f(floor)}) ≈ {f(reconstructed)} gói</>)}{Math.abs(reconstructed-x.trend)>1e-6+1e-8*Math.abs(x.trend)&&<p className="db-warning">Không đối chiếu được hệ số; kết quả chính thức vẫn lấy từ Prophet.</p>}<div className="db-component-result"><span>Xu hướng sau làm tròn</span><strong>{Math.sign(x.trend)*Math.floor(Math.abs(x.trend)+.5)} gói</strong></div><p>Số gói dự báo chính thức được làm tròn sau khi cộng các thành phần. Số hiển thị rút gọn; phép tính dùng số gốc.</p></>)}
  </div>;
}

function TrainingEvidence({d}: {d: ChiTietDuBao}) {
  const x=d.giai_thich;
  const tr=x?.training;
  if (!tr || !x) return null;
  const n=(v:number)=>Number.isFinite(v)?new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:10,useGrouping:false}).format(v):'—';
  return <details className="db-technical db-period-training"><summary>Dữ liệu và cách Prophet huấn luyện <Icon name="down"/></summary>
    <p>Hệ thống cộng lượng bán của từng sản phẩm theo tuần từ thứ Hai đến Chủ nhật. Mỗi dòng ds, y là một tuần; có {tr.count} tuần quan sát, trong đó {tr.zero_weeks} tuần bằng 0. Mỗi sản phẩm được huấn luyện riêng một lần để tạo dự báo chính cho cả kỳ; các lần fit dùng để kiểm thử lịch sử không thay thế mô hình này.</p>
    <p>Tuần đầu: {fmtDate(tr.start)} · Tuần cuối: {fmtDate(tr.end)}. Dữ liệu đầu vào còn gồm danh sách dịp lễ đã quy về thứ Hai. Mùa vụ năm dùng quy luật lặp lại của lịch sử, không cần nhập số lượng tương lai.</p>
    <div className="db-history-table-wrap"><table className="db-history-table"><thead><tr><th>Ngày đầu tuần (ds)</th><th>y (gói)</th><th>tᵢ chuẩn hóa</th><th>yᵢ chuẩn hóa</th></tr></thead><tbody>{tr.examples.map((e,i)=><Fragment key={e.date}>{i===3&&tr.count>6&&<tr><td colSpan={4} className="db-period-muted">… Các tuần ở giữa được lược bớt …</td></tr>}<tr><td>{fmtDate(e.date)}</td><td>{n(e.y)}</td><td>{n(e.t)}</td><td>{n(e.y_scaled)}</td></tr></Fragment>)}</tbody></table></div>
    <p>tᵢ được tính từ khoảng cách ngày đến tuần đầu chia cho độ dài thời gian huấn luyện. yᵢ là số gói đã chuẩn hóa; với cấu hình tuyến tính mặc định, thang absmax và dữ liệu không âm, yᵢ = y / y_scale. y_scale = {n(x.trend_detail.y_scale)} gói. Mô hình sử dụng các giá trị chuẩn hóa thật do Prophet lưu.</p>
    <p>Hàm fit() tìm đồng thời k, m, δ và các hệ số beta của mùa vụ/ngày lễ từ toàn bộ lịch sử. Stan tối ưu mức phù hợp với dữ liệu cùng các ràng buộc tiên nghiệm; không lấy chênh lệch một tuần để tự gán hệ số. {tr.mcmc_samples===0?'Cấu hình này sử dụng ước lượng MAP, không lấy mẫu MCMC.':''}</p>
    <p>Ràng buộc thay đổi xu hướng: {n(tr.changepoint_prior_scale)}; mùa vụ: {n(tr.seasonality_prior_scale)}; ngày lễ: {n(tr.holidays_prior_scale)}. Các thông số này điều chỉnh mức linh hoạt của mô hình, không phải số gói dự báo.</p>
  </details>;
}

function SeasonCalculation({d}: {d:ChiTietDuBao}) {
  const x=d.giai_thich;
  if(!x) return null;
  const n=(v:number)=>new Intl.NumberFormat('vi-VN',{maximumSignificantDigits:9,useGrouping:false}).format(v);
  if(!x.seasonal.length) return <div className="db-formula">s(t) = 0 gói (mùa vụ chưa được bật)</div>;
  return <div className="db-trend-calculation">
    <h4>Cách tính s(t)</h4>
    <p>Prophet dùng các sóng lặp lại để biểu diễn nhu cầu tăng giảm trong năm. Từ dữ liệu ds, y, hàm fit() học hệ số của từng sóng cùng xu hướng và ngày lễ. Khi dự báo, ngày đầu tuần quyết định vị trí trên các sóng; các hệ số đã học không đổi giữa các tuần trong cùng một lần chạy.</p>
    <div className="db-formula db-math-wrap">s(t) = ∑ [aₙ × cos(2πnt / P) + bₙ × sin(2πnt / P)]</div>
    {x.seasonal.map(s=><section className="db-trend-step" key={s.name}>
      <h5>{s.name==='nam'||s.name==='yearly'?'Mùa vụ năm':s.name}</h5>
      <p>P = {n(s.period)} ngày là độ dài chu kỳ; N = {s.order} là số cặp sin/cos; n là thứ tự cặp. t ở công thức Fourier là số ngày từ 01/01/1970, khác t chuẩn hóa của xu hướng.</p>
      <div className="db-formula">t = {fmtDate(d.tu_ngay)} − 01/01/1970 = {n(s.fourier_days??((Date.parse(d.tu_ngay)-Date.parse('1970-01-01'))/86400000))} ngày</div>
      <p>aₙ, bₙ là hệ số cos và sin mà Prophet học; bảng dưới đã quy đổi các hệ số về đơn vị gói (beta × y_scale). Các giá trị sin, cos là đặc trưng thật do Prophet tạo từ ngày dự báo.</p>
      <div className="db-history-table-wrap"><table className="db-history-table db-period-fourier"><thead><tr><th>n</th><th>sin</th><th>cos</th><th>bₙ (gói)</th><th>aₙ (gói)</th><th>Đóng góp (gói)</th></tr></thead><tbody>{s.terms.map(z=><tr key={z.n}><td>{z.n}</td><td>{n(z.sin)}</td><td>{n(z.cos)}</td><td>{n(z.b_sin)}</td><td>{n(z.a_cos)}</td><td>{n(z.contribution)}</td></tr>)}</tbody></table></div>
      {s.terms.length>0&&<details className="db-technical"><summary>Xem phép thay số từng cặp sin/cos <Icon name="down"/></summary>{s.terms.map(z=><div key={z.n} className="db-trend-step"><h5>Cặp số {z.n}</h5><div className="db-formula db-math-wrap">θ = 2π × {z.n} × {n(s.fourier_days??((Date.parse(d.tu_ngay)-Date.parse('1970-01-01'))/86400000))} / {n(s.period)}<br/>sin(θ) ≈ {n(z.sin)}; cos(θ) ≈ {n(z.cos)}</div>{z.beta_sin!=null&&z.beta_cos!=null&&<p>bₙ = {n(z.beta_sin)} × {n(x.trend_detail.y_scale)} ≈ {n(z.b_sin)}; aₙ = {n(z.beta_cos)} × {n(x.trend_detail.y_scale)} ≈ {n(z.a_cos)} gói.</p>}<div className="db-formula db-math-wrap">({n(z.a_cos)}) × ({n(z.cos)}) + ({n(z.b_sin)}) × ({n(z.sin)}) ≈ {n(z.contribution)} gói</div></div>)}</details>}
      <div className="db-formula db-math-wrap">s(t) ≈ {s.terms.map(z=>`(${n(z.contribution)})`).join(' + ')||'0'} ≈ {n(s.value)} gói</div>
    </section>)}
    <p>Giá trị chính thức là tổng các thành phần mùa vụ do Prophet trả về. Các số trong bảng được rút gọn để dễ đọc, không làm tròn từng thành phần trước khi tính kết quả.</p>
  </div>;
}

function ForecastExplanation({d}: {d: ChiTietDuBao}) {
  const x=d.giai_thich;
  const decimal=(n:number, digits=2)=>new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(Object.is(n,-0)?0:n);
  const rounded=(n:number)=>Math.sign(n)*Math.floor(Math.abs(n)+0.5);
  const signed=(n:number)=>{const v=rounded(n);return (v>0?'+':'')+decimal(v,0)};
  if(!x) return <div className="db-explain-old">Lần dự báo này chưa lưu thông tin giải thích. Chạy dự báo mới để xem cách tính.</div>;
  const totalMagnitude=Math.max(1,Math.abs(x.trend)+Math.abs(x.season)+Math.abs(x.holiday));
  const active=x.holidays.filter(h=>h.indicator!==0);
  return <div className="db-explain db-explain-direct">
  <div className="db-explain-body">
    <div className="db-explain-intro"><h3>Kết quả này được tính như thế nào?</h3><p>Tuần {fmtDate(d.tu_ngay)} – {fmtDate(d.den_ngay)}. Prophet học từ dữ liệu lịch sử của chính sản phẩm này. Các số gói tóm tắt được làm tròn. Hệ thống lấy các thành phần trực tiếp từ Prophet.</p></div>
    <TrainingEvidence d={d}/>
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
      <SeasonCalculation d={d}/>
      <div className="db-component-result"><span>Ảnh hưởng mùa vụ tại tuần dự báo</span><strong>{signed(x.season)} gói</strong></div></>}
      {part.kind==='holiday'&&<><h4>Ngày lễ ảnh hưởng bao nhiêu gói?</h4><p>Hệ thống lấy tên, ngày bắt đầu và ngày kết thúc dịp lễ từ cơ sở dữ liệu, quy về thứ Hai của các tuần có lễ. Tên cùng một dịp lễ được chuẩn hóa để dùng chung hệ số qua các năm. Prophet học hệ số beta từ dữ liệu tiêu thụ và các tuần có lễ, đồng thời với xu hướng và mùa vụ.</p><div className="db-formula">h(t) = ∑ Zⱼ(t) × κⱼ; κⱼ = βⱼ × y_scale</div><p>Zⱼ(t) bằng 1 nếu đặc trưng ngày lễ áp dụng cho tuần đang xét, bằng 0 nếu không; βⱼ là hệ số do fit() học; κⱼ là hệ số đã đổi về gói. Tổng các đóng góp là h(t).</p>
      {active.length===0?<><p>Tuần {fmtDate(d.tu_ngay)} không có đặc trưng lễ được áp dụng nên h(t) = 0. {d.ngay_le?.length?'Có lễ trong lịch nhưng không có đặc trưng lễ đang hoạt động trong mô hình đã lưu.':''}</p><div className="db-formula">h(t) = 0 gói</div></>:active.map((h,i)=><section key={i} className="db-holiday-active"><div className="db-explain-line"><b>{h.name}</b><strong>{signed(h.contribution)} gói</strong></div>
      {h.observations?.length?<><div className="db-history-table-wrap"><table className="db-history-table db-holiday-simple"><thead><tr><th>Tuần lễ trong lịch sử</th><th>Thực tế (gói)</th><th>Chưa xét ngày lễ (gói)</th><th>Chênh lệch (gói)</th></tr></thead><tbody>{h.observations.map((o,j)=><tr key={j}><td>{fmtDate(o.date)}</td><td>{decimal(o.actual)}</td><td>{decimal(o.baseline)}</td><td>{decimal(o.difference)}</td></tr>)}</tbody></table></div><p>Chênh lệch = Thực tế − (Xu hướng + Mùa vụ). Đây là phép đối chiếu sau huấn luyện, không phải công thức tính hệ số lễ.</p><div className="db-formula">{decimal(h.observations[0].actual)} − ({decimal(h.observations[0].baseline)}) ≈ {decimal(h.observations[0].difference)} gói</div></>:<p>{h.observations?'Chưa có tuần lễ cùng tên trong dữ liệu huấn luyện; chưa có quan sát lịch sử để ước lượng ảnh hưởng riêng của dịp này.':'Lần chạy cũ chưa lưu dữ liệu đối chiếu ngày lễ.'}</p>}
      <p>Không lấy nguyên chênh lệch của một tuần làm ảnh hưởng ngày lễ. Prophet học mức ảnh hưởng cùng xu hướng, mùa vụ và phần biến động ngẫu nhiên từ toàn bộ lịch sử; một tuần cũng có thể có nhiều dịp lễ.</p>
      {h.beta!=null&&h.y_scale!=null?<><div className="db-explain-line"><span>Hệ số beta gốc của dịp lễ (từ Prophet)</span><b>{decimal(h.beta,10)}</b></div><div className="db-formula db-math-wrap">κ = β × y_scale = {decimal(h.beta,10)} × {decimal(h.y_scale,8)} ≈ {decimal(h.coefficient,6)} gói</div></>:<p>Lần chạy cũ chưa lưu beta gốc. Chạy dự báo mới để xem phép quy đổi.</p>}
      <div className="db-explain-line"><span>Mức ảnh hưởng đã học (chưa làm tròn)</span><b>{decimal(h.coefficient,4)} gói</b></div>
      <p>Tuần dự báo có dịp lễ này nên áp dụng hệ số đã học. Nếu không có dịp lễ thì không cộng hệ số này.</p><div className="db-formula">{decimal(h.coefficient,4)} × {decimal(h.indicator,0)} ≈ {decimal(h.contribution,4)} gói</div></section>)}
      {active.length>0&&<div className="db-formula db-math-wrap">h(t) ≈ {active.map(h=>`(${decimal(h.contribution,6)})`).join(' + ')} ≈ {decimal(x.holiday,6)} gói</div>}
      <div className="db-component-result"><span>Tổng ảnh hưởng ngày lễ trong tuần</span><strong>{signed(x.holiday)} gói</strong></div></>}
      </div></details></div>)}
    <div className="db-explain-total"><h4>Cách ra số lượng dự báo</h4><div className="db-formula">ŷ(t) = g(t) + s(t) + h(t)</div><p className="db-formula-legend">g(t): xu hướng · s(t): mùa vụ · h(t): ngày lễ</p><div className="db-formula">{decimal(x.trend,2)} + ({decimal(x.season,2)}) + ({decimal(x.holiday,2)}) ≈ {decimal(x.raw,2)} gói</div><div className="db-explain-line"><b>Số lượng dự báo sau làm tròn</b><strong className="db-blue-value">{fmt(d.so_luong_du_bao)} gói</strong></div><p>Hệ thống cộng số gốc rồi giới hạn không âm và làm tròn: phần lẻ dưới 0,5 làm tròn xuống, từ 0,5 làm tròn lên. Phép tính trên hiển thị gần đúng đến 2 chữ số thập phân; số gói chính thức được tính từ giá trị gốc.</p></div>
  </div></div>;
}

type ProductPeriod = {key:string; label:string; dates?:string; qty:number|null};
type ProductSummaryRow = {id:string; name:string; periods:ProductPeriod[]};

// Tổng và chi tiết cùng lấy từ một nguồn kết quả đã lưu, không fit lại Prophet.
function ProductForecastSummary({rows,periodCount,unit}: {rows:ProductSummaryRow[];periodCount:number;unit:'tuần'|'tháng'}) {
  const [opened,setOpened]=useState<string[]>([]);
  const expandable=periodCount>1;
  return <div className="db-inner-card db-product-summary-card">
    <h4>Tổng nhu cầu theo sản phẩm</h4>
    {expandable&&<p className="db-period-muted db-summary-hint">Nhấn vào từng sản phẩm để xem dự báo theo {unit}.</p>}
    <div className="db-history-table-wrap"><table className="db-history-table db-product-summary-table">
      <thead><tr><th scope="col">Sản phẩm</th><th scope="col">Dự báo (gói)</th>{expandable&&<th scope="col">Chi tiết</th>}</tr></thead>
      <tbody>{rows.map(p=>{
        const open=expandable&&opened.includes(p.id);
        const toggle=()=>setOpened(old=>old.includes(p.id)?old.filter(id=>id!==p.id):[...old,p.id]);
        const total=p.periods.reduce((n,period)=>n+(period.qty??0),0);
        return <Fragment key={p.id}>
          <tr className={expandable?`db-summary-product-row ${open?'is-open':''}`:''} onClick={expandable?toggle:undefined}>
            <td>{p.id} · {p.name}</td><td className="db-blue-value">{fmt(total)}</td>
            {expandable&&<td><button type="button" className="db-period-icon-button" aria-label={`${open?'Thu gọn':'Xem chi tiết'} ${p.name}`} aria-expanded={open} onClick={e=>{e.stopPropagation();toggle();}}><Icon name={open?'down':'right'}/></button></td>}
          </tr>
          {open&&<tr className="db-summary-expanded"><td colSpan={3}>
            <div className="db-summary-breakdown"><table className="db-history-table"><thead><tr><th scope="col">{unit==='tuần'?'Tuần':'Tháng'}</th><th scope="col">Dự báo (gói)</th></tr></thead><tbody>
              {p.periods.map(period=><tr key={period.key}><td><b>{period.label}</b>{period.dates&&<small>{period.dates}</small>}</td><td className="db-blue-value">{fmt(period.qty)}</td></tr>)}
              <tr className="db-summary-total"><td><b>Tổng cộng</b></td><td className="db-blue-value">{fmt(total)}</td></tr>
            </tbody></table></div>
          </td></tr>}
        </Fragment>;
      })}</tbody>
    </table></div>
  </div>;
}

function WeeklyForecastResults({result,names}: {result:DuBaoResponse; names:Record<string,string>}) {
  const [expanded,setExpanded] = useState<string[]>([]);
  const [openedProducts,setOpenedProducts] = useState<string[]>([]);
  const chartCard = useRef<HTMLDivElement>(null);
  const [chartTooltip, setChartTooltip] = useState<{ start: string; left: number } | null>(null);
  const sum = (items: ChiTietDuBao[]) => ({qty:items.reduce((total,week)=>total+week.so_luong_du_bao,0)});
  const all = result.ket_qua.flatMap(p=>p.ket_qua);
  const total = sum(all);
  const weeks = [...new Set(all.map(w=>w.tu_ngay))].sort().map(start=>{
    const rows = result.ket_qua.flatMap(p=>p.ket_qua.filter(w=>w.tu_ngay===start).map(w=>({p,w})));
    return {start,end:rows[0].w.den_ngay,rows,...sum(rows.map(r=>r.w)),holidays:[...new Set(rows.flatMap(r=>r.w.ngay_le??[]))]};
  });
  const max = Math.max(1,...weeks.map(w=>w.qty));
  const tooltipIndex = chartTooltip ? weeks.findIndex(week => week.start === chartTooltip.start) : -1;
  const tooltipWeek = weeks[tooltipIndex];

  function showChartTooltip(column: HTMLDivElement, start: string) {
    const card = chartCard.current;
    if (!card) return;
    const rect = column.getBoundingClientRect();
    setChartTooltip({ start, left: rect.left + rect.width / 2 - card.getBoundingClientRect().left });
  }

  return <div className="db-results">
    <div className="db-section-heading"><div><h3>Kết quả dự báo</h3><p>{result.so_tuan_du_bao} tuần · {fmtDate(weeks[0]?.start)} – {fmtDate(weeks[weeks.length-1]?.end)}</p></div><span className="db-status-success">Thành công</span></div>
    <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
    <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(total.qty)}</strong><span>gói</span></div></div>
    <div ref={chartCard} className="db-inner-card db-overview-title" style={{position: "relative"}}>
      <h4>Tổng nhu cầu theo tuần (gói)</h4>
      <div className="db-chart-columns db-chart-scroll" onScroll={() => setChartTooltip(null)}>
        {weeks.map((week, index) => (
          <div
            key={week.start}
            className="db-chart-column"
            tabIndex={0}
            role="img"
            aria-label={`Tuần ${index + 1}. Dự báo ${fmt(week.qty)} gói.`}
            onMouseEnter={event => showChartTooltip(event.currentTarget, week.start)}
            onMouseLeave={() => setChartTooltip(null)}
            onFocus={event => showChartTooltip(event.currentTarget, week.start)}
            onBlur={() => setChartTooltip(null)}
            onKeyDown={event => {
              if (event.key === "Escape") setChartTooltip(null);
            }}
          >
            <div className="db-chart-plot">
              <div className="db-chart-area">
                <b className="db-chart-value" style={{bottom: `${week.qty / max * 100}%`}}>{fmt(week.qty)}</b>
                <div
                  className={`db-chart-bar ${week.holidays.length ? "holiday" : ""}`}
                  style={{height: `${week.qty / max * 100}%`}}
                />
              </div>
            </div>
            <strong>Tuần {index + 1}</strong>
            <small>{shortDate(week.start)}</small>
          </div>
        ))}
      </div>
      {chartTooltip && tooltipWeek && (
        <div
          aria-hidden="true"
          style={{
            position: "absolute",
            zIndex: 2,
            top: 56,
            left: `clamp(min(124px, 50%), ${chartTooltip.left}px, max(50%, calc(100% - 124px)))`,
            transform: "translateX(-50%)",
            width: 224,
            maxWidth: "calc(100% - 24px)",
            boxSizing: "border-box",
            padding: "10px 12px",
            border: "1px solid #dbe4f0",
            borderRadius: 8,
            background: "#fff",
            color: "#172554",
            boxShadow: "0 4px 16px #0f172a26",
            pointerEvents: "none",
            fontSize: 13,
          }}
        >
          <strong>Tuần {tooltipIndex + 1} · {shortDate(tooltipWeek.start)}</strong>
          <dl style={{display: "grid", gridTemplateColumns: "1fr auto", gap: "4px 8px", margin: "6px 0 0"}}>
            <dt>Dự báo</dt><dd style={{margin: 0, textAlign: "right"}}>{fmt(tooltipWeek.qty)} gói</dd>
          </dl>
        </div>
      )}
    </div>
    <ProductForecastSummary key={result.ma_lich_su_du_bao} unit="tuần" periodCount={weeks.length} rows={result.ket_qua.map(p=>({id:p.ma_san_pham,name:p.ten_san_pham??names[p.ma_san_pham]??p.ma_san_pham,periods:weeks.map((w,i)=>{const items=p.ket_qua.filter(d=>d.tu_ngay===w.start);return {key:w.start,label:`Tuần ${i+1}`,dates:`${fmtDate(w.start)} – ${fmtDate(w.end)}`,qty:items.length?sum(items).qty:null};})}))}/>
    <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo theo tuần</h3><p>Nhấn vào tuần để xem từng sản phẩm và giải thích kết quả dự báo.</p></div><button type="button" className="db-outline-button" onClick={()=>setExpanded(expanded.length===weeks.length?[]:weeks.map(w=>w.start))}>{expanded.length===weeks.length?'Thu gọn tất cả':'Mở rộng tất cả'}</button></div>
    <div className="db-week-table"><div className="db-week-header db-week-forecast-only"><span>Tuần</span><span>Dịp lễ</span><span>Tổng dự báo (gói)</span><span/></div>{weeks.map((w,i)=><div key={w.start}><button type="button" className="db-week-row db-week-forecast-only" aria-expanded={expanded.includes(w.start)} onClick={()=>setExpanded(old=>old.includes(w.start)?old.filter(x=>x!==w.start):[...old,w.start])}><span className="db-week-name"><b>Tuần {i+1}</b><small>{fmtDate(w.start)} – {fmtDate(w.end)}</small></span><span>{w.holidays.join(', ')||'—'}</span><strong className="db-blue-value">{fmt(w.qty)}</strong><Icon name={expanded.includes(w.start)?'down':'right'}/></button>{expanded.includes(w.start)&&<div className="db-week-expanded"><div className="db-history-table-wrap"><table className="db-history-table db-period-product-table" style={{tableLayout:"fixed",width:"100%"}}><thead><tr><th>Sản phẩm</th><th>Dự báo (gói)</th><th>Chi tiết</th></tr></thead><tbody>{w.rows.map(({p,w:d})=>{const id=p.ma_san_pham;const key=JSON.stringify([w.start,id]);const productOpen=openedProducts.includes(key);return <Fragment key={id}><tr><td>{id} · {p.ten_san_pham??names[id]}</td><td className="db-blue-value">{fmt(d.so_luong_du_bao)}</td><td><button type="button" className="db-period-icon-button" aria-label={`${productOpen?'Thu gọn':'Xem chi tiết'} ${id}`} aria-expanded={productOpen} onClick={()=>setOpenedProducts(old=>old.includes(key)?old.filter(v=>v!==key):[...old,key])}><Icon name={productOpen?'down':'right'}/></button></td></tr>{productOpen&&<tr><td colSpan={3}><div className="db-period-product-detail" style={{minWidth:0,maxWidth:"100%",overflow:"hidden"}}><ForecastExplanation d={withOptimizerTrace(d,p)}/></div></td></tr>}</Fragment>})}</tbody></table></div></div>}</div>)}</div></div>
    {result.canh_bao?.map((warning,i)=><p key={i} className="db-footer-note">{warning}</p>)}
    <p className="db-footer-note">Dự báo tuần là nhu cầu của cả 7 ngày. Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}.</p>
  </div>;
}
type CalendarRow = {p:DuBaoSanPham; w:ChiTietDuBao; a:PhanBoKy};
type CalendarWeek = {key:string; start:string; end:string; partStart:string; partEnd:string; days:number; rows:CalendarRow[]};
const calendarQty = (rows:CalendarRow[])=>rows.reduce((sum,r)=>sum+r.a.so_luong_du_bao,0);


function CalendarWeekDetails({week,names,index}: {week:CalendarWeek;names:Record<string,string>;index:number}) {
  const [open,setOpen]=useState(false);
  const [openedProducts,setOpenedProducts]=useState<string[]>([]);
  const holidays=[...new Set(week.rows.flatMap(r=>r.w.ngay_le??[]))];
  return <div className="db-period-week">
    <button type="button" className="db-period-row db-period-week-row" aria-expanded={open} onClick={()=>setOpen(v=>!v)}>
      <Icon name={open?'down':'right'}/><span><b>Tuần {index+1}</b><small>{fmtDate(week.start)} – {fmtDate(week.end)}</small>{holidays.length>0&&<small>Dịp lễ cả tuần: {holidays.join(', ')}</small>}</span>
      <span className="db-blue-value"><b>{fmt(calendarQty(week.rows))}</b><small>{week.days<7?"gói phân bổ (lịch sử cũ)":"gói"}</small></span>
    </button>
    {open&&<div className="db-period-week-body"><div className="db-history-table-wrap"><table className="db-history-table db-period-product-table" style={{tableLayout:"fixed",width:"100%"}}><thead><tr><th>Sản phẩm</th><th>Dự báo (gói)</th><th>Chi tiết</th></tr></thead><tbody>{week.rows.map(({p,w})=>{const id=p.ma_san_pham;const expanded=openedProducts.includes(id);return <Fragment key={id}><tr><td>{id} · {p.ten_san_pham??names[id]}</td><td className="db-blue-value">{fmt(w.so_luong_du_bao)}</td><td><button type="button" className="db-period-icon-button" aria-label={`Xem giải thích ${id}`} aria-expanded={expanded} onClick={()=>setOpenedProducts(old=>old.includes(id)?old.filter(v=>v!==id):[...old,id])}><Icon name={expanded?'down':'right'}/></button></td></tr>
      {expanded&&<tr><td colSpan={3}><div className="db-period-product-detail" style={{minWidth:0,maxWidth:"100%",overflow:"hidden"}}><ForecastExplanation d={withOptimizerTrace(w,p)}/></div></td></tr>}
      </Fragment>})}</tbody></table></div></div>}
  </div>;
}

function CalendarForecastResults({result,names}: {result:DuBaoResponse;names:Record<string,string>}) {
  const [expanded,setExpanded]=useState<string[]>(result.hinh_thuc==='THANG'&&result.ky_tu_ngay?[result.ky_tu_ngay.slice(0,7)]:[]);
  const [productFilter,setProductFilter]=useState('ALL');
  const allRows:CalendarRow[]=result.ket_qua.flatMap(p=>p.ket_qua.flatMap(w=>(w.phan_bo_ky??[]).map(a=>({p,w,a}))));
  const allMonths=[...new Set(allRows.map(r=>r.a.thang))].sort();
  if(!allRows.length) return <div className="db-warning">Lần dự báo này chưa lưu phân bổ tháng/năm. Vui lòng chạy dự báo mới; không tự suy diễn số liệu từ lịch sử cũ.</div>;
  const monthGroups=allMonths.map(month=>({month,rows:allRows.filter(r=>r.a.thang===month)}));
  const filtered=allRows.filter(r=>productFilter==='ALL'||r.p.ma_san_pham===productFilter);
  const groupWeeks=(rows:CalendarRow[]):CalendarWeek[]=>[...new Set(rows.map(r=>r.w.tu_ngay))].sort().map(start=>{
    const entries=rows.filter(r=>r.w.tu_ngay===start);const first=entries[0];
    return {key:`${first.a.thang}-${start}`,start,end:first.w.den_ngay,partStart:first.a.tu_ngay,partEnd:first.a.den_ngay,days:first.a.so_ngay,rows:entries};
  });
  const legacy=allRows.some(r=>r.a.so_ngay<7);
  const actualStart=allRows.map(r=>r.w.tu_ngay).sort()[0];
  const actualEnd=allRows.map(r=>r.w.den_ngay).sort().slice(-1)[0];
  const byMonth=result.hinh_thuc==='NAM'||allMonths.length>1;
  const chartRows=byMonth?monthGroups.map(g=>({key:g.month,label:`${g.month.slice(5)}/${g.month.slice(0,4)}`,qty:calendarQty(g.rows)})):groupWeeks(allRows).map(w=>({key:w.key,label:`${shortDate(w.start)}`,qty:calendarQty(w.rows)}));
  const max=Math.max(1,...chartRows.map(w=>w.qty));
  return <div className="db-results db-calendar-results">
    <div className="db-section-heading"><div><h3>Kết quả dự báo {labelKy(result).toLowerCase()}</h3><p>{fmtDate(legacy?result.ky_tu_ngay:actualStart)} – {fmtDate(legacy?result.ky_den_ngay:actualEnd)} · {result.so_tuan_du_bao} tuần</p></div><span className="db-status-success">Thành công</span></div>
    <div className="db-run-metrics"><div><small>Mã lần chạy</small><strong>{result.ma_lich_su_du_bao}</strong></div><div><small>Thời gian chạy</small><strong>{dateTime(result.thoi_gian_chay)}</strong></div><div><small>Sản phẩm dự báo</small><strong>{result.tong_san_pham}</strong></div></div>
    <div className="db-total-summary"><small>Tổng nhu cầu dự kiến</small><div><strong>{fmt(calendarQty(allRows))}</strong><span>gói</span></div></div>
    <div className="db-inner-card"><h4>{byMonth?'Tổng nhu cầu theo tháng (gói)':'Nhu cầu theo tuần thuộc tháng (gói)'}</h4><div className="db-period-chart">{chartRows.map(w=><div className="db-period-bar-item" key={w.key}><div className="db-period-bar-area"><div className="db-period-bar" style={{height:`${w.qty/max*100}%`}}><b>{fmt(w.qty)}</b></div></div><strong>{w.label}</strong></div>)}</div></div>
    <ProductForecastSummary key={result.ma_lich_su_du_bao} unit="tháng" periodCount={allMonths.length} rows={result.ket_qua.map(p=>({id:p.ma_san_pham,name:p.ten_san_pham??names[p.ma_san_pham]??p.ma_san_pham,periods:monthGroups.map(g=>{const rows=g.rows.filter(r=>r.p.ma_san_pham===p.ma_san_pham);return {key:g.month,label:`Tháng ${Number(g.month.slice(5))}/${g.month.slice(0,4)}`,qty:rows.length?calendarQty(rows):null};})}))}/>
    <div className="db-details-section"><div className="db-section-heading"><div><h3>Chi tiết dự báo</h3><p>Nhấn vào tháng, tuần, sản phẩm để xem các thành phần đã học.</p></div></div>
    <div className="db-period-tools"><label>Sản phẩm <select className="db-period-select" value={productFilter} onChange={e=>setProductFilter(e.target.value)}><option value="ALL">Tất cả sản phẩm</option>{result.ket_qua.map(p=><option key={p.ma_san_pham} value={p.ma_san_pham}>{p.ma_san_pham} · {p.ten_san_pham??names[p.ma_san_pham]}</option>)}</select></label><button type="button" className="db-outline-button" onClick={()=>setExpanded(expanded.length===allMonths.length?[]:allMonths)}>{expanded.length===allMonths.length?'Thu gọn tháng':'Mở tất cả tháng'}</button></div>
    <div className="db-period-groups">{allMonths.map(month=>{const rows=filtered.filter(r=>r.a.thang===month);const weeks=groupWeeks(rows);const open=expanded.includes(month);return <section className="db-period-month" key={month}><button type="button" className="db-period-row db-period-month-row" aria-expanded={open} onClick={()=>setExpanded(old=>old.includes(month)?old.filter(m=>m!==month):[...old,month])}><Icon name={open?'down':'right'}/><span><b>Tháng {Number(month.slice(5))}/{month.slice(0,4)}</b><small>{weeks.length} tuần</small></span><span className="db-blue-value"><b>{fmt(calendarQty(rows))}</b><small>gói trong tháng</small></span></button>{open&&<div className="db-period-month-body">{weeks.map((w,i)=><CalendarWeekDetails key={w.key} week={w} names={names} index={i}/>)}</div>}</section>})}</div></div>
    {result.canh_bao?.map((warning,i)=><p key={i} className="db-footer-note">{warning}</p>)}
    <p className="db-footer-note">Dữ liệu huấn luyện: {fmtDate(result.ngay_bat_dau_huan_luyen)} – {fmtDate(result.ngay_ket_thuc_huan_luyen)}. {legacy?"Lịch sử cũ: tổng tháng giữ nguyên số gói phân bổ theo ngày đã lưu; chi tiết sản phẩm là dự báo cả tuần.":"Mỗi tuần tính vào tháng chứa ngày Chủ nhật kết thúc tuần; tổng tháng/năm là tổng các tuần, không phải tổng chính xác theo ngày dương lịch."} Kỳ tháng/năm dùng để tham khảo kế hoạch; chưa chuyển trực tiếp sang nhu cầu nguyên liệu.</p>
  </div>;
}

function ForecastResults({result,names}: {result:DuBaoResponse;names:Record<string,string>}) {
  return result.hinh_thuc==='THANG'||result.hinh_thuc==='NAM'?<CalendarForecastResults key={result.ma_lich_su_du_bao} result={result} names={names}/>:<WeeklyForecastResults key={result.ma_lich_su_du_bao} result={result} names={names}/>;
}

/* ---------- trang ---------- */
export default function DuBaoNhuCauPage({
  tenSanPham = {},
  mode = "du-bao",
}: Props) {
  const { can } = useAuth();
  const tab = mode;
  const [soTuan, setSoTuan] = useState<SoTuanDuBao>(4);
  const [hinhThuc,setHinhThuc]=useState<HinhThucDuBao>('TUAN');
  const [thang,setThang]=useState(()=>todayVN().slice(0,7));
  const [thangDen,setThangDen]=useState(()=>todayVN().slice(0,7));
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
  const today = todayVN();
  const months = monthOptions(today);
  const selectedMonth = months.includes(thang)?thang:months[0];
  const forecastYear = Number(today.slice(0,4))+1;
  const selectedEndMonth = months.includes(thangDen) && thangDen >= selectedMonth ? thangDen : selectedMonth;
  const period = calendarRange(today,hinhThuc,soTuan,selectedMonth,selectedEndMonth);
  const startDate = period.start;
  const endDate = period.end;
  const firstWeek = period.first;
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
    function handleOutside(event: globalThis.MouseEvent) {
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
        hinh_thuc:hinhThuc,
        ...(hinhThuc==='THANG'?{thang:selectedMonth,thang_den:selectedEndMonth}:hinhThuc==='NAM'?{nam:forecastYear}:{}),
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
                    Chọn hình thức dự báo và sản phẩm. Tuần đầu dùng để dự báo: {fmtDate(firstWeek)}. Dữ liệu huấn luyện chỉ lấy tuần đã kết thúc.
                  </p>
                </div>
                <div className="db-period-mode"><label>Hình thức dự báo</label><div className="db-period-tabs" role="group" aria-label="Hình thức dự báo">{([{id:'TUAN',name:'Theo tuần'},{id:'THANG',name:'Theo tháng'},{id:'NAM',name:'Theo năm'}] as const).map(t=><button type="button" key={t.id} disabled={running} aria-pressed={hinhThuc===t.id} className={hinhThuc===t.id?'active':''} onClick={()=>{setHinhThuc(t.id);setWeekDropdown(false)}}>{t.name}</button>)}</div></div>
                <div className="db-config-grid">
                  {hinhThuc==='TUAN'?<div className="db-field">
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
                  </div>:hinhThuc==='THANG'?<div className="db-field"><label>Tháng dự báo</label><div className="db-month-range"><div><label htmlFor="db-month">Từ tháng</label><select id="db-month" className="db-select-trigger db-period-select" value={selectedMonth} disabled={running} onChange={e=>{setThang(e.target.value);if(e.target.value>selectedEndMonth)setThangDen(e.target.value)}}>{months.map(m=><option key={m} value={m}>{m.slice(5)}/{m.slice(0,4)}</option>)}</select></div><div><label htmlFor="db-month-end">Đến tháng</label><select id="db-month-end" className="db-select-trigger db-period-select" value={selectedEndMonth} disabled={running} onChange={e=>setThangDen(e.target.value)}>{months.filter(m=>m>=selectedMonth).map(m=><option key={m} value={m}>{m.slice(5)}/{m.slice(0,4)}{m===nextYearDay(today).slice(0,7)?` (đến ${fmtDate(lastSunday(nextYearDay(today)))})`:''}</option>)}</select></div></div></div>:<div className="db-field"><label>Năm dự báo</label><div className="db-select-trigger"><span>{forecastYear}</span><Icon name="calendar"/></div></div>}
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
                    Dự báo {hinhThuc==='TUAN'?`${soTuan} tuần`:hinhThuc==='THANG'?`tháng ${selectedMonth.slice(5)}/${selectedMonth.slice(0,4)}${selectedEndMonth!==selectedMonth?` – ${selectedEndMonth.slice(5)}/${selectedEndMonth.slice(0,4)}`:""}`:`năm ${forecastYear}`} ({fmtDate(startDate)} – {fmtDate(endDate)}) cho {selectedIds.length} sản phẩm. Tuần đầu tiên: {fmtDate(firstWeek)}.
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
                      <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 20, paddingBottom: 16 }}>
                        <button
                          type="button"
                          className="db-primary-button"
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
                        (historyDetail.hinh_thuc??'TUAN')==='TUAN' && historyDetail.ma_lich_su_du_bao && (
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
                      { key: "weeks", title: "Kỳ dự báo", render: item => labelKy(item) },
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
