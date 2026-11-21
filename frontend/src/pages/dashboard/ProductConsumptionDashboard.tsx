///D:\KLTN_511\KLTN\frontend\src\pages\dashboard\ProductConsumptionDashboard.tsx
import { useEffect, useState } from "react";
import { getConsumption, getWeeks, type Consumption, type Period, type Week } from "../../services/productConsumptionDashboardService";
import ProductConsumptionChart from "./ProductConsumptionChart";
const fmt = (d: string) => d.split("-").reverse().join("/");
const number = (n: number) => n.toLocaleString("vi-VN", { maximumFractionDigits: 3 });
export default function ProductConsumptionDashboard() {
  const now = new Date();
  const [period, setPeriod] = useState<Period>("thang");
  const [date, setDate] = useState(() => `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,"0")}-${String(now.getDate()).padStart(2,"0")}`);
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth()+1);
  const [weeks, setWeeks] = useState<Week[]>([]);
  const [week, setWeek] = useState("");
  const [data, setData] = useState<Consumption | null>(null);
  const [error, setError] = useState("");
  const [weekError, setWeekError] = useState("");
  const [loading, setLoading] = useState(false);
  const [weeksLoading, setWeeksLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const c = new AbortController(); setWeeksLoading(true); setWeekError("");
    getWeeks(c.signal).then(rows => {
      if (c.signal.aborted) return;
      setWeeks(rows); setWeek(old => rows.some(w => w.start_date === old) ? old : rows[0]?.start_date ?? "");
    }).catch(e => { if (!c.signal.aborted) setWeekError(e instanceof Error ? e.message : "Không tải được tuần."); })
      .finally(() => { if (!c.signal.aborted) setWeeksLoading(false); });
    return () => c.abort();
  }, [refresh]);
  useEffect(() => {
    const c = new AbortController(); setData(null); setError("");
    if ((period === "tuan" && !week) || (period === "ngay" && !date) ||
        ((period === "thang" || period === "nam") && (!Number.isInteger(year) || year < 1900 || year > 9998))) {
      setLoading(false); return () => c.abort();
    }
    setLoading(true);
    getConsumption({ period_type: period, date: period === "ngay" ? date : undefined,
      week_start: period === "tuan" ? week : undefined,
      year: period === "thang" || period === "nam" ? year : undefined,
      month: period === "thang" ? month : undefined }, c.signal)
      .then(value => { if (!c.signal.aborted) setData(value); })
      .catch(e => { if (!c.signal.aborted) setError(e instanceof Error ? e.message : "Không tải được dữ liệu."); })
      .finally(() => { if (!c.signal.aborted) setLoading(false); });
    return () => c.abort();
  }, [period, date, week, year, month, refresh]);
  const units = [...new Set(data?.products.map(p => p.don_vi_tinh) ?? [])];
  return <div className="dv-frame">
    <div className="dv-filters">
      <label className="dv-field">Kỳ tiêu thụ<select value={period} onChange={e => setPeriod(e.target.value as Period)}>
        <option value="ngay">Ngày</option><option value="tuan">Tuần</option><option value="thang">Tháng</option><option value="nam">Năm</option>
      </select></label>
      {period === "ngay" && <label className="dv-field">Chọn ngày<input type="date" max="9998-12-31" value={date} onChange={e => setDate(e.target.value)} /></label>}
      {period === "tuan" && <label className="dv-field">Chọn tuần<select disabled={weeksLoading || !weeks.length} value={week} onChange={e => setWeek(e.target.value)}>
        {!weeks.length && <option value="">{weeksLoading ? "Đang tải tuần…" : "Chưa có tuần có dữ liệu"}</option>}
        {weeks.map(w => <option key={w.start_date} value={w.start_date}>{w.label}</option>)}
      </select></label>}
      {period === "thang" && <label className="dv-field">Tháng<select value={month} onChange={e => setMonth(Number(e.target.value))}>
        {Array.from({length:12},(_,i) => i+1).map(m => <option key={m} value={m}>{m}</option>)}
      </select></label>}
      {(period === "thang" || period === "nam") && <label className="dv-field">Năm<input type="number" min={1900} max={9998} value={year} onChange={e => setYear(Number(e.target.value))} /></label>}
      <button type="button" onClick={() => setRefresh(n => n+1)}>Tải lại dữ liệu</button>
    </div>
    {period === "tuan" && weekError && <p className="dv-state dv-error" role="alert">{weekError}</p>}
    {loading && <p className="dv-state" role="status">Đang tổng hợp dữ liệu…</p>}
    {error && <p className="dv-state dv-error" role="alert">{error}</p>}
    {data && <>
      <p>Từ {fmt(data.start_date)} đến {fmt(data.end_date)} · Tổng hợp theo ngày bán · Tất cả trạng thái</p>
      <div className="dv-kpi-grid">
        {Object.entries(data.totals_by_unit).map(([unit,total]) => <div className="dv-kpi-card" key={unit}><div className="dv-kpi-title">Tổng tiêu thụ ({unit})</div><div className="dv-kpi-value">{number(total)}</div></div>)}
        <div className="dv-kpi-card"><div className="dv-kpi-title">Sản phẩm có bán trong kỳ</div><div className="dv-kpi-value">{data.sold_product_count} / {data.products.length}</div></div>
      </div>
      {data.sold_product_count === 0 && <p className="dv-state">Chưa có lượng bán dương trong kỳ đã chọn.</p>}
      <div className="dv-grid">{units.map(unit => {
        const rows = data.products.filter(p => p.don_vi_tinh === unit);
        return <ProductConsumptionChart key={unit} rows={rows} unit={unit} />;
      })}</div>
    </>}
  </div>;
}
