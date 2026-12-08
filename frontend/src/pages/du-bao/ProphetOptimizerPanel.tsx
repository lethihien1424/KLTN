import { useMemo, useState, type ReactNode } from 'react';
import type { ChiTietDuBao, OptimizerState, OptimizerTrace, DuBaoSanPham } from '../../services/duBaoService';

// Chỉ đọc kết quả của cùng sản phẩm; không fit lại Prophet.
export function withOptimizerTrace(d: ChiTietDuBao, p: DuBaoSanPham): ChiTietDuBao {
  const training = d.giai_thich?.training;
  if (!d.giai_thich || !training || training.optimizer_trace) return d;
  const trace = p.ket_qua.find(w => w.giai_thich?.training?.optimizer_trace)?.giai_thich?.training?.optimizer_trace;
  return trace ? {...d, giai_thich: {...d.giai_thich, training: {...training, optimizer_trace: trace}}} : d;
}
const numberFormat = new Intl.NumberFormat('vi-VN', {maximumSignificantDigits: 15, useGrouping: false});
const f = (v: number | null | undefined) => v == null || !Number.isFinite(v) ? '—' : v === 0 ? '0' : Math.abs(v) < 1e-7 ? v.toExponential(10).replace('.', ',') : numberFormat.format(v);
const fmtDate = (s: string) => s.slice(0,10).split('-').reverse().join('/');
const sum = (v: number[]) => v.reduce((a,b) => a+b,0);
const dot = (a: number[], b: number[]) => a.reduce((v,x,i) => v+x*(b[i]??0),0);
const frac = (a: ReactNode,b: ReactNode) => <span className="db-math-fraction"><span>{a}</span><span>{b}</span></span>;
const F = ({children}: {children: ReactNode}) => <div className="db-formula db-v4-formula db-opt-formula">{children}</div>;
const name = (s: OptimizerState) => s.kind === 'initial' ? 'Khởi tạo (tính từ dữ liệu)' : s.kind === 'final' ? 'Kết quả Prophet chính thức' : `Bản ghi Stan ${s.record}`;
const short = (s: OptimizerState) => s.kind === 'initial' ? 'Khởi tạo' : s.kind === 'final' ? 'Cuối' : `Stan ${s.record}`;
const adjacent = (a?: OptimizerState,b?: OptimizerState) => !!a && !!b && a.kind==='stan' && b.kind==='stan' && a.record!=null && b.record===a.record+1 && a.sigma>0 && b.sigma>0 && a.delta.length===b.delta.length && a.beta.length===b.beta.length;
function parameterDistance(a?: OptimizerState,b?: OptimizerState): number|null {
  if (!a || !b || !adjacent(a,b)) return null;
  const diff=[b.k-a.k,b.m-a.m,...b.delta.map((v,i)=>v-a.delta[i]),...b.beta.map((v,i)=>v-a.beta[i]),Math.log(b.sigma)-Math.log(a.sigma)];
  return diff.every(Number.isFinite)?Math.hypot(...diff):null;
}
// D minh họa chỉ xét k và m; không dùng thay tiêu chí dừng thực tế của Stan.
function distanceKM(a?: OptimizerState,b?: OptimizerState): number|null {
  if (!a || !b || !adjacent(a,b)) return null;
  const diff = [b.k-a.k,b.m-a.m];
  return diff.every(Number.isFinite) ? Math.hypot(...diff) : null;
}
function LinePlot({series,labels,caption}:{series:{name:string;values:number[];color:string}[];labels:string[];caption:string}) {
  const all=series.flatMap(s=>s.values).filter(Number.isFinite); if(!all.length)return null;
  const low=Math.min(...all),high=Math.max(...all),pad=Math.max((high-low)*.08,Math.abs(high)*1e-8,1e-9);
  const x=(i:number)=>86+600*i/Math.max(labels.length-1,1), y=(v:number)=>20+155*(high+pad-v)/(high-low+2*pad);
  return <div className="db-opt-chart"><svg viewBox="0 0 710 215" role="img" aria-label={caption}>
    {[0,.25,.5,.75,1].map(r=>{const v=low+(high-low)*r;return <g key={r}><line x1="86" x2="686" y1={y(v)} y2={y(v)} stroke="#dce4ef"/><text x="80" y={y(v)+4} textAnchor="end" fontSize="10">{f(v).slice(0,13)}</text></g>})}
    <path d="M86 12 V180 H686" fill="none" stroke="#94a3b8"/>
    {series.map(s=><g key={s.name}>{s.values.map((v,i)=>i>0&&Number.isFinite(v)&&Number.isFinite(s.values[i-1])?<line key={i} x1={x(i-1)} y1={y(s.values[i-1])} x2={x(i)} y2={y(v)} stroke={s.color} strokeWidth="2"/>:null)}{s.values.map((v,i)=>Number.isFinite(v)?<circle key={i} cx={x(i)} cy={y(v)} r="2.4" fill={s.color}><title>{labels[i]} · {s.name}: {f(v)}</title></circle>:null)}</g>)}
    <text x="86" y="200" fontSize="10">{labels[0]}</text><text x="686" y="200" fontSize="10" textAnchor="end">{labels[labels.length-1]}</text>
  </svg><div className="db-opt-legend">{series.map(s=><span key={s.name}><i style={{background:s.color}}/>{s.name}</span>)}</div><p>{caption}</p></div>;
}
function LazyDetails({title,children,initialOpen=false}:{title:string;children:ReactNode;initialOpen?:boolean}) {
  const [loaded,setLoaded]=useState(initialOpen);
  return <details className="db-v4-step" ref={el=>{if(el && initialOpen && !el.dataset.initialized){el.dataset.initialized='1';el.open=true;}}} onToggle={e=>{if(e.currentTarget.open)setLoaded(true);}}>
    <summary>{title}</summary>{loaded && <div className="db-v4-body" style={{minWidth:0,maxWidth:'100%',boxSizing:'border-box'}}>{children}</div>}
  </details>;
}
function Cards({items}:{items:[string,ReactNode][]}){return <div className="db-opt-cards">{items.map(([label,value])=><div key={label}><small>{label}</small><strong>{value}</strong></div>)}</div>}
// Ghép dựa vào lp và norm bước đi, KHÔNG ghép bằng số thứ tự CSV.
// Kết quả vẫn là đối chiếu gần đúng vì stdout và CSV được làm tròn.
function matchProgress(trace:OptimizerTrace,a?:OptimizerState,b?:OptimizerState){
  if (!/^(l?bfgs)$/i.test(trace.meta?.algorithm??'')) return null;
  const dx=parameterDistance(a,b); if(dx===null||!b||b.lp==null||dx===0)return null;
  const close=(x:number,y:number)=>Math.abs(x-y)<=Math.max(1e-8,Math.abs(y)*2e-5);
  const matches=(trace.meta?.progress??[]).filter(p=>p.alpha>0&&Number.isFinite(p.alpha)&&close(p.lp,b.lp!)&&close(p.dx,dx));
  return matches.length===1?matches[0]:null;
}
export default function ProphetOptimizerPanel({d}:{d:ChiTietDuBao}){
  const tr=d.giai_thich?.training, trace=tr?.optimizer_trace;
  if(!d.giai_thich||!tr||!trace?.initial||!trace.final||!trace.features||!trace.changepoints||!trace.holiday_mask||!tr.history?.length)return <p className="db-explain-note">{trace?.message??'Chưa có nhật ký tối ưu. Chạy dự báo mới để xem dữ liệu thật.'}</p>;
  return <OptimizerContent d={d} trace={trace}/>;
}
function OptimizerContent({d,trace}:{d:ChiTietDuBao;trace:OptimizerTrace}){
  const ex=d.giai_thich!, hist=ex.training!.history!, initial=trace.initial!, final=trace.final!, records=trace.records??[];
  const states=[initial,...records,final], N=hist.length, scale=ex.trend_detail.y_scale,duration=ex.trend_detail.time_scale_days;
  const [record,setRecord]=useState(0),[week,setWeek]=useState(0),[yearFilter,setYear]=useState('all'),[monthFilter,setMonth]=useState('all');
  const ri=Math.max(0,Math.min(record,states.length-1)),a=states[ri],b=states[ri+1];
  const first=hist[0],last=hist[N-1],wi=Math.min(week,N-1);
  const years=Array.from(new Set(hist.map(h=>h.date.slice(0,4)))).sort(),year=years.includes(yearFilter)?yearFilter:'all';
  const months=Array.from(new Set(hist.filter(h=>year==='all'||h.date.slice(0,4)===year).map(h=>h.date.slice(5,7)))).sort(),month=months.includes(monthFilter)?monthFilter:'all';
  const visibleHistory=hist.filter(h=>(year==='all'||h.date.slice(0,4)===year)&&(month==='all'||h.date.slice(5,7)===month));
  const allRows=useMemo(()=>[initial,...records,final].map(state=>hist.map((h,i)=>{const adjustment=dot(trace.changepoints!.map(s=>Math.max(0,h.t-s)),state.delta);const xx=trace.features![i]??[];const season=dot(xx.map((v,j)=>trace.holiday_mask![j]?0:v),state.beta),holiday=dot(xx.map((v,j)=>trace.holiday_mask![j]?v:0),state.beta);const trend=state.k*h.t+state.m+adjustment,estimate=trend+season+holiday,error=h.y_scaled-estimate;return {...h,adjustment,season,holiday,trend,estimate,error,square:error**2,weighted:h.t*error,raw:estimate*scale+(h.floor??ex.trend_detail.floor)};})),[hist,trace,initial,records,final,scale,ex.trend_detail.floor]);
  const rows=allRows[ri];
  const stats=useMemo(()=>allRows.map((rr,i)=>{
    const state=states[i], errorSum=sum(rr.map(x=>x.error)), weighted=sum(rr.map(x=>x.weighted)), sse=sum(rr.map(x=>x.square));
    const valid=state.sigma>0&&Number.isFinite(state.sigma);
    return {errorSum,weighted,sse,gk:valid?state.k/25-weighted/state.sigma**2:NaN,gm:valid?state.m/25-errorSum/state.sigma**2:NaN,gs:valid?N/state.sigma-sse/state.sigma**3+4*state.sigma:NaN};
  }),[allRows,N]);
  const r=rows[wi], {sse,weighted,errorSum,gk,gm,gs}=stats[ri];
  const loopRows=records.slice(0,-1).flatMap((before,i)=>{
    const after=records[i+1];
    if(!adjacent(before,after))return [];
    return [{before,after,loop:before.record!,stateIndex:i+1,stats:stats[i+1],dist:distanceKM(before,after)}];
  });
  const step=adjacent(a,b)&&b?Math.log(b.sigma/a.sigma):null,dx=parameterDistance(a,b),p=matchProgress(trace,a,b),alpha=p?.alpha??null;
  const labels=states.map(short),progress=trace.meta?.progress??[];
  const nav=<div className="db-opt-nav"><button type="button" disabled={ri===0} onClick={e=>{e.stopPropagation();setRecord(v=>Math.max(0,v-1));}}>← Trước</button><label>Bản ghi <select value={ri} onChange={e=>setRecord(Number(e.target.value))}>{states.map((s,i)=><option key={i} value={i}>{name(s)}</option>)}</select></label><button type="button" disabled={ri===states.length-1} onClick={e=>{e.stopPropagation();setRecord(v=>Math.min(states.length-1,v+1));}}>Tiếp →</button></div>;
  return <div className="db-opt-panel" style={{width:"100%",maxWidth:"100%",minWidth:0,boxSizing:"border-box",contain:"inline-size"}}>
    <p className="db-explain-note">Nhật ký thực tế của Prophet. Mỗi bản ghi dùng toàn bộ {N} tuần. Các phép tính từ CSV là xấp xỉ do làm tròn. Không tạo bước tối ưu giả, không thay đổi dự báo chính thức.</p>
    {trace.message&&<p>{trace.message}</p>}
    <Cards items={[["k khởi tạo",f(initial.k)],["Số bản ghi Stan",`${records.length}/${trace.total_records??0}`],["k cuối",f(final.k)],["σ cuối",f(final.sigma)]]}/>
    <LazyDetails title="1. Dữ liệu và khởi tạo k, m, sigma" initialOpen>
      <p>{fmtDate(first.date)} – {fmtDate(last.date)} · {N} tuần · {f(duration)} ngày. y_scale = {f(scale)}.</p>
      <F>y′ = {frac('y − floor','y_scale')}</F>
      <F>y′ đầu = {frac(`${f(first.y)} − (${f(first.floor??ex.trend_detail.floor)})`,f(scale))} ≈ {f(first.y_scaled)}</F>
      <F>y′ cuối = {frac(`${f(last.y)} − (${f(last.floor??ex.trend_detail.floor)})`,f(scale))} ≈ {f(last.y_scaled)}</F>
      <F>t = {frac('Ngày đang xét − Ngày đầu','Ngày cuối − Ngày đầu')}; t đầu = {f(first.t)}; t cuối = {f(last.t)}</F>
      <F>k₀ = {frac('y′ cuối − y′ đầu','t cuối − t đầu')} = {frac(`${f(last.y_scaled)} − (${f(first.y_scaled)})`,`${f(last.t)} − (${f(first.t)})`)} ≈ {f(initial.k)}</F>
      <F>m₀ = y′ đầu − k₀ × t đầu = {f(first.y_scaled)} − {f(initial.k)} × {f(first.t)} ≈ {f(initial.m)}</F>
      <F>σ₀ = {f(initial.sigma)}; δ₀ = 0; β₀ = 0</F>
      <p>t = 0 ở đầu lịch sử, t = 1 ở cuối lịch sử, t &gt; 1 là thời điểm sau lịch sử. Sigma khởi tạo bằng 1 trong cấu hình này.</p>
      <details><summary>Xem dữ liệu thực tế theo năm, tháng</summary><div className="db-opt-nav"><label>Năm <select value={year} onChange={e=>{setYear(e.target.value);setMonth('all')}}><option value="all">Tất cả</option>{years.map(v=><option key={v}>{v}</option>)}</select></label><label>Tháng <select value={month} onChange={e=>setMonth(e.target.value)}><option value="all">Tất cả</option>{months.map(v=><option key={v} value={v}>Tháng {Number(v)}</option>)}</select></label><button type="button" onClick={()=>{setYear('all');setMonth('all')}}>Bỏ lọc</button></div>
      <p>Nhóm theo tháng của thứ Hai đại diện. Bộ lọc không thay đổi dữ liệu huấn luyện.</p><Cards items={[["Số tuần",`${visibleHistory.length}/${N}`],["Tổng lượng bán",`${f(sum(visibleHistory.map(h=>h.y)))} gói`],["Cao nhất",visibleHistory.length?f(Math.max(...visibleHistory.map(h=>h.y))):'—']]}/>
      <LinePlot labels={visibleHistory.map(h=>fmtDate(h.date))} series={[{name:'Thực tế',values:visibleHistory.map(h=>h.y),color:'#2563eb'}]} caption="Lượng bán theo tuần."/>
      <div className="db-opt-scroll" style={{width:"100%",maxWidth:"100%",minWidth:0,overflowX:"auto",boxSizing:"border-box"}}><table className="db-history-table"><thead><tr>{['Tuần','Thực tế','t','y′'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{visibleHistory.map(h=><tr key={h.date}><td>{fmtDate(h.date)}</td><td>{f(h.y)}</td><td>{f(h.t)}</td><td>{f(h.y_scaled)}</td></tr>)}</tbody></table></div></details>
    </LazyDetails>
    <LazyDetails title="2. Chọn bản ghi và tính sai số của từng tuần">{nav}
      <Cards items={[["k hiện tại",f(a.k)],["m hiện tại",f(a.m)],["σ hiện tại",f(a.sigma)],["SSE",f(sse)]]}/>
      <F>g(tᵢ) = k × tᵢ + m + Σ δⱼ max(0,tᵢ − sⱼ)</F><F>ŷ′ᵢ = g(tᵢ) + mùa vụ + ngày lễ</F>
      <LinePlot labels={rows.map(h=>fmtDate(h.date))} series={[{name:'Thực tế (gói)',values:rows.map(h=>h.y),color:'#64748b'},{name:'Ước tính (gói)',values:rows.map(h=>h.raw),color:'#2563eb'}]} caption="Ước tính theo bộ tham số của bản ghi đang xem."/>
      <div className="db-opt-scroll" style={{width:"100%",maxWidth:"100%",minWidth:0,overflowX:"auto",boxSizing:"border-box"}}><table className="db-history-table"><thead><tr>{['Tuần','Thực tế','tᵢ','y′ᵢ','ŷ′ᵢ','Ước tính (gói)','eᵢ','tᵢeᵢ','eᵢ²'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{rows.map((h,i)=><tr key={h.date} className={i===wi?'db-opt-selected':''}><td><button type="button" className="db-v4-link" onClick={()=>setWeek(i)}>{fmtDate(h.date)}</button></td>{[h.y,h.t,h.y_scaled,h.estimate,h.raw,h.error,h.weighted,h.square].map((v,j)=><td key={j}>{f(v)}</td>)}</tr>)}</tbody><tfoot><tr><td colSpan={6}>Tổng {N} tuần</td><td>{f(errorSum)}</td><td>{f(weighted)}</td><td>{f(sse)}</td></tr></tfoot></table></div>
      <label>Tuần <select value={wi} onChange={e=>setWeek(Number(e.target.value))}>{rows.map((h,i)=><option key={h.date} value={i}>{i+1}. {fmtDate(h.date)}</option>)}</select></label>
      <F>tᵢ = {frac(`${fmtDate(r.date)} − ${fmtDate(first.date)}`,f(duration))} = {frac(f(r.t*duration),f(duration))} ≈ {f(r.t)}</F>
      <F>y′ᵢ = {frac(`${f(r.y)} − (${f(r.floor??ex.trend_detail.floor)})`,f(scale))} ≈ {f(r.y_scaled)}</F>
      <F>g(tᵢ) = {f(a.k)} × {f(r.t)} + ({f(a.m)}) + ({f(r.adjustment)}) ≈ {f(r.trend)}</F>
      <F>ŷ′ᵢ = {f(r.trend)} + ({f(r.season)}) + ({f(r.holiday)}) ≈ {f(r.estimate)}</F>
      <F>ŷᵢ = {f(r.estimate)} × {f(scale)} + ({f(r.floor??ex.trend_detail.floor)}) ≈ {f(r.raw)} gói</F>
      <F>eᵢ = y′ᵢ − ŷ′ᵢ = {f(r.y_scaled)} − ({f(r.estimate)}) ≈ {f(r.error)}</F>
      <F>tᵢeᵢ = {f(r.t)} × ({f(r.error)}) ≈ {f(r.weighted)}</F><F>eᵢ² = ({f(r.error)})² ≈ {f(r.square)}</F>
      <F>Σ eᵢ = {f(errorSum)}; Σ tᵢeᵢ = {f(weighted)}; SSE = Σ eᵢ² = {f(sse)}</F>
      <details><summary>Thay số toàn bộ {N} tuần</summary><F>Σ eᵢ = {rows.map(x=>`(${f(x.error)})`).join(' + ')} ≈ {f(errorSum)}</F><F>Σ tᵢeᵢ = {rows.map(x=>`(${f(x.t)} × ${f(x.error)})`).join(' + ')} ≈ {f(weighted)}</F><F>SSE = {rows.map(x=>`(${f(x.error)})²`).join(' + ')} ≈ {f(sse)}</F></details>
      <p>N và y thực tế giữ nguyên. k, m, δ, β thay đổi nên ŷ, e và SSE được tính lại ở mỗi bản ghi.</p>
    </LazyDetails>
    <LazyDetails title="3. Tính đạo hàm k, m và sigma">
      <h5>3.1. Đạo hàm k</h5><F>J′(k) = {frac('k cũ','25')} − {frac('Σ tᵢeᵢ','(σ cũ)²')}</F>
      <F>J′(k) = {frac(f(a.k),'25')} − {frac(`(${f(weighted)})`,`(${f(a.sigma)})²`)} ≈ {f(gk)}</F>
      <p>25 = 5² là phương sai tiên nghiệm của k. Dấu đạo hàm chỉ cho hướng giảm riêng k; L-BFGS cập nhật đồng thời nhiều biến.</p>
      <h5>3.2. Đạo hàm m</h5><F>J′(m) = {frac('m cũ','25')} − {frac('Σ eᵢ','(σ cũ)²')}</F>
      <F>J′(m) = {frac(f(a.m),'25')} − {frac(`(${f(errorSum)})`,`(${f(a.sigma)})²`)} ≈ {f(gm)}</F>
      <p>Đạo hàm m sử dụng tổng sai số của toàn bộ {N} tuần tại bản ghi hiện tại. Khi xét riêng m, dấu âm gợi ý tăng m, dấu dương gợi ý giảm m.</p>
      <h5>3.3. Đạo hàm sigma</h5><F>J′(σ) = {frac('N','σ cũ')} − {frac('SSE cũ','(σ cũ)³')} + 4 × σ cũ</F>
      <F>J′(σ) = {frac(N,f(a.sigma))} − {frac(f(sse),`(${f(a.sigma)})³`)} + 4 × {f(a.sigma)} ≈ {f(gs)}</F>
      <p>4 = 1/0,5² từ tiên nghiệm sigma. Đạo hàm này dùng sigma và SSE của bản ghi hiện tại, không dùng sigma mới.</p>
      <h5>3.4. Đổi đạo hàm sang thang log(sigma)</h5><F>u = ln(σ); σ = eᵘ</F><F>J′(u) = σ cũ × J′(σ) = {f(a.sigma)} × ({f(gs)}) ≈ {f(a.sigma*gs)}</F>
      <p>Công thức áp dụng cho MAP không có hiệu chỉnh Jacobian (mặc định Stan), mô hình tuyến tính cộng như backend hiện tại.</p>
    </LazyDetails>
    <LazyDetails title="4. Tính hướng d và alpha">
      <F>d = −H × gradient</F><p>L-BFGS tính hướng từ vector đạo hàm của tất cả tham số và lịch sử tối ưu. Khi H là ma trận đơn vị (ví dụ bước âm gradient ban đầu):</p>
      <F>dₖ = −J′(k) = −({f(gk)}) ≈ {f(-gk)}</F><F>dₘ = −J′(m) = −({f(gm)}) ≈ {f(-gm)}</F><F>dσ = −σ cũ × J′(σ) = −{f(a.sigma)} × ({f(gs)}) ≈ {f(-a.sigma*gs)}</F>
      <p>Các kết quả trên chỉ là hướng âm gradient tham chiếu, không khẳng định đó là hướng thực tế của mọi vòng.</p>
      <h5>Alpha được tìm như thế nào?</h5><p>Line Search thử độ dài bước α theo hướng d, đánh giá hàm mục tiêu và đạo hàm, rồi chọn bước phù hợp. Không lấy 0,001 cố định cho mọi vòng.</p>
      <F>θ thử = θ cũ + α thử × d</F>
      <Cards items={[["init_alpha trong cấu hình",trace.meta?.initial_alpha==null?'Không đọc được':f(trace.meta.initial_alpha)],["α₀ của bước kế tiếp",f(p?.alpha0)],["α của bước kế tiếp",f(alpha)]]}/>
      {p?<p>Đối chiếu gần đúng với dòng stdout Iter {p.iteration} theo lp__ và ||dx||; không ghép theo số thứ tự CSV. Alpha đọc từ dòng này, không phải tự đặt.</p>:<p>Chưa ghép được duy nhất dòng stdout với bước CSV đang xem. Không gán alpha cho bước này.</p>}
      {step!==null&&b?<><F>α × dσ = ln(σ mới / σ cũ) = ln({f(b.sigma)} / {f(a.sigma)}) ≈ {f(step)}</F><F>α × dₖ = k mới − k cũ = {f(b.k)} − ({f(a.k)}) ≈ {f(b.k-a.k)}</F><F>α × dₘ = m mới − m cũ = {f(b.m)} − ({f(a.m)}) ≈ {f(b.m-a.m)}</F>{alpha!==null?<><F>dₘ ≈ {frac(f(b.m-a.m),f(alpha))} ≈ {f((b.m-a.m)/alpha)}</F><F>dσ ≈ {frac(f(step),f(alpha))} ≈ {f(step/alpha)}</F><F>dₖ ≈ {frac(f(b.k-a.k),f(alpha))} ≈ {f((b.k-a.k)/alpha)}</F><p>Hướng tính ngược từ CSV và alpha đối chiếu, không phải vector nội bộ L-BFGS.</p></>:<p>Chỉ xác định được tích α × d. Thiếu alpha tương ứng nên không tách riêng d.</p>}</>:<p>Không có cặp bản ghi Stan liên tiếp để phân tích bước cập nhật.</p>}
    </LazyDetails>
    <LazyDetails title="5. Tính k mới, m mới và sigma mới"><F>k mới = k cũ + α × dₖ</F><F>m mới = m cũ + α × dₘ</F><F>σ mới = σ cũ × e<sup>α × dσ</sup></F>
      {step!==null&&b?<><F>k mới ≈ {f(a.k)} + ({f(b.k-a.k)}) ≈ {f(b.k)}</F><F>m mới ≈ {f(a.m)} + ({f(b.m-a.m)}) ≈ {f(b.m)}</F>{alpha!==null?<><F>k mới ≈ {f(a.k)} + {f(alpha)} × ({f((b.k-a.k)/alpha)}) ≈ {f(b.k)}</F><F>m mới ≈ {f(a.m)} + {f(alpha)} × ({f((b.m-a.m)/alpha)}) ≈ {f(b.m)}</F><F>σ mới ≈ {f(a.sigma)} × e<sup>{f(alpha)} × ({f(step/alpha)})</sup> ≈ {f(a.sigma*Math.exp(alpha*(step/alpha)))}</F></>:<F>σ mới ≈ {f(a.sigma)} × e<sup>{f(step)}</sup> ≈ {f(a.sigma*Math.exp(step))}</F>}<Cards items={[["k mới trong CSV",f(b.k)],["m mới trong CSV",f(b.m)],["σ mới trong CSV",f(b.sigma)]]}/><p>Đối chiếu bằng tích bước tính ngược từ hai bản ghi. Không phải tự chạy lại thuật toán tối ưu.</p></>:<p>Khởi tạo và kết quả chính thức ghi riêng; chỉ tính bước mới giữa hai bản ghi Stan liên tiếp.</p>}
      <F>D = √[(k mới − k cũ)² + (m mới − m cũ)²]</F>
      {b&&adjacent(a,b)?<F>D = √[({f(b.k)} − ({f(a.k)}))² + ({f(b.m)} − ({f(a.m)}))²] ≈ {f(distanceKM(a,b))}</F>:<p>Chọn bản ghi Stan có bản ghi kế tiếp để xem D.</p>}
      <p>D (k, m) chỉ đo sự thay đổi của hai tham số để minh họa. D đầy đủ từ CSV (k, m, δ, β, ln σ) của bước kế tiếp ≈ {f(dx)}. Ngưỡng 10⁻⁸ là một tiêu chí dừng của Stan đối với bộ tham số đầy đủ, không phải chỉ D (k, m). Lý do dừng thực tế: {trace.meta?.termination??'Không đọc được nhật ký dừng'}.</p>{nav}
    </LazyDetails>
    <LazyDetails title="6. Bảng và biểu đồ tất cả bản ghi Stan">
      <LinePlot labels={labels} series={[{name:'k',values:states.map(s=>s.k),color:'#2563eb'}]} caption="Giá trị k đã lưu."/>
      <LinePlot labels={labels} series={[{name:'J′(k)',values:states.map(s=>s.gradient_k),color:'#2563eb'}]} caption="Đạo hàm k đã lưu."/>
      <LinePlot labels={labels} series={[{name:'σ',values:states.map(s=>s.sigma),color:'#2563eb'}]} caption="Sigma có thể tăng hoặc giảm trong quá trình tối ưu."/>
      <LinePlot labels={labels} series={[{name:'m',values:states.map(s=>s.m),color:'#2563eb'}]} caption="Giá trị m đã lưu."/>
      <LinePlot labels={labels} series={[{name:'J′(m)',values:stats.map(s=>s.gm),color:'#2563eb'}]} caption="Đạo hàm theo m tính từ sai số của từng bản ghi."/>
      <LinePlot labels={labels} series={[{name:'J′(σ)',values:stats.map(s=>s.gs),color:'#2563eb'}]} caption="Đạo hàm theo sigma tính từ sai số của từng bản ghi."/>
      <p>Vòng lặp 1 là bước Stan 1 → Stan 2: k₀, m₀, σ₀ là đầu vào; k₁, m₁, σ₁ là kết quả. Vòng lặp 2 lấy kết quả vòng 1 làm đầu vào. Đạo hàm trong mỗi hàng được tính từ tham số cũ và toàn bộ dữ liệu huấn luyện.</p>
      <div className="db-opt-scroll" style={{width:"100%",maxWidth:"100%",minWidth:0,overflowX:"auto",boxSizing:"border-box"}}><table className="db-history-table" style={{minWidth:1600}}><thead><tr>{['Vòng lặp','k cũ','J′(k)','k mới','m cũ','J′(m)','m mới','σ cũ','J′(σ)','σ mới','D (k, m)','So sánh D với 10⁻⁸'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{loopRows.map(({before,after,loop,stateIndex,stats:g,dist})=><tr key={loop} className={stateIndex===ri?'db-opt-selected':''}><td><button type="button" className="db-v4-link" onClick={()=>setRecord(stateIndex)}>Vòng {loop}</button></td><td>k<sub>{loop-1}</sub> = {f(before.k)}</td><td>{f(g.gk)}</td><td>k<sub>{loop}</sub> = {f(after.k)}</td><td>m<sub>{loop-1}</sub> = {f(before.m)}</td><td>{f(g.gm)}</td><td>m<sub>{loop}</sub> = {f(after.m)}</td><td>σ<sub>{loop-1}</sub> = {f(before.sigma)}</td><td>{f(g.gs)}</td><td>σ<sub>{loop}</sub> = {f(after.sigma)}</td><td>{f(dist)}</td><td>{dist===null?'—':dist<1e-8?'Dưới ngưỡng (k, m)':'Chưa dưới ngưỡng (k, m)'}</td></tr>)}</tbody></table></div>
      <p>Chỉ ghép hai bản ghi Stan liên tiếp. Không tự tạo vòng lặp từ bản ghi khởi tạo hoặc kết quả chính thức. Nếu nhật ký thiếu bản ghi, bảng bỏ qua bước không đủ dữ liệu. D (k, m) không quyết định việc dừng huấn luyện thực tế.</p>
      <details><summary>Xem bảng bản ghi gốc và các thông số Stan</summary><div className="db-opt-scroll" style={{width:"100%",maxWidth:"100%",minWidth:0,overflowX:"auto",boxSizing:"border-box"}}><table className="db-history-table"><thead><tr>{['Bản ghi','k','J′(k)','m','J′(m)','σ','SSE','J′(σ)','α₀*','α*','α × dσ','dσ*','D đầy đủ'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{states.map((s,i)=>{const before=states[i-1],dist=parameterDistance(before,s),pr=matchProgress(trace,before,s),product=dist!==null?Math.log(s.sigma/before.sigma):null;return <tr key={i} className={i===ri?'db-opt-selected':''}><td><button type="button" className="db-v4-link" onClick={()=>setRecord(i)}>{name(s)}</button></td>{[s.k,stats[i].gk,s.m,stats[i].gm,s.sigma,stats[i].sse,stats[i].gs,pr?.alpha0,pr?.alpha,product,product!==null&&pr?product/pr.alpha:null,dist].map((v,j)=><td key={j}>{f(v)}</td>)}</tr>})}</tbody></table></div></details>
      <p>Đạo hàm được tính lại từ dữ liệu thực tế và bộ tham số đã lưu, có thể chênh lệch nhỏ do CSV làm tròn. α chỉ hiển thị khi ghép được dòng stdout tương ứng.</p>
      {trace.skipped?.length?<p>Bản ghi thiếu: {trace.skipped.join(', ')}. Không ghép qua khoảng trống.</p>:null}
      <details><summary>Tiến trình Stan gốc (α, α₀, gradient norm)</summary>{progress.length?<div className="db-opt-scroll" style={{width:"100%",maxWidth:"100%",minWidth:0,overflowX:"auto",boxSizing:"border-box"}}><table className="db-history-table"><thead><tr>{['Iter','lp__','||dx||','||grad||','α','α₀','Số đánh giá'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{progress.map((p,i)=><tr key={i}>{[p.iteration,p.lp,p.dx,p.grad_norm,p.alpha,p.alpha0,p.evaluations].map((v,j)=><td key={j}>{f(v)}</td>)}</tr>)}</tbody></table></div>:<p>Không đọc được dòng tiến trình Stan.</p>}<p>Đây là các giá trị được Stan ghi vào stdout. Không có lịch sử từng alpha thử bị loại.</p></details>
      <Cards items={[["k chính thức",f(final.k)],["m chính thức",f(final.m)],["σ chính thức",f(final.sigma)],["J′(k) cuối",f(stats[states.length-1].gk)],["J′(m) cuối",f(stats[states.length-1].gm)],["J′(σ) cuối",f(stats[states.length-1].gs)]]}/><p>Thuật toán: {trace.meta?.algorithm??'Không đọc được'}. k dùng dự báo = {f(ex.trend_detail.k)}. Lý do dừng: {trace.meta?.termination??'Không đọc được'}.</p>
    </LazyDetails>
  </div>;
}
