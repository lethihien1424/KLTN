//D:\KLTN_511\KLTN\frontend\src\pages\dashboard\ProductCatalogDashboard.tsx
import { useEffect, useState } from "react";
import { getCatalog, type Catalog } from "../../services/productConsumptionDashboardService";
import { ChartCard } from "./DashboardVisuals";
export default function ProductCatalogDashboard() {
  const [data, setData] = useState<Catalog | null>(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const c = new AbortController(); setData(null); setError("");
    getCatalog(c.signal).then(d => { if (!c.signal.aborted) setData(d); })
      .catch(e => { if (!c.signal.aborted) setError(e instanceof Error ? e.message : "Không tải được danh mục."); });
    return () => c.abort();
  }, [refresh]);
  const units = [...new Set(data?.products.map(p => p.don_vi_tinh) ?? [])];
  return <div className="dv-frame"><button type="button" onClick={() => setRefresh(n => n+1)}>Tải lại danh mục</button>
    {error ? <p className="dv-state dv-error" role="alert">{error}</p> : !data ? <p className="dv-state">Đang tải danh mục…</p> : <>
      <div className="dv-kpi-card"><div className="dv-kpi-title">Số sản phẩm trong danh mục</div><div className="dv-kpi-value">{data.total_products}</div></div>
      {!data.products.length ? <p className="dv-state">Chưa có sản phẩm.</p> : <ChartCard title="Số sản phẩm theo đơn vị tính" labels={units} series={[{label:"Số sản phẩm", values:units.map(u => data.products.filter(p => p.don_vi_tinh === u).length)}]} />}
      <div className="dv-table"><table><thead><tr><th>Mã sản phẩm</th><th>Tên sản phẩm</th><th>Đơn vị</th></tr></thead><tbody>{data.products.map(p => <tr key={p.ma_san_pham}><td>{p.ma_san_pham}</td><td>{p.ten_san_pham}</td><td>{p.don_vi_tinh}</td></tr>)}</tbody></table></div>
    </>}
  </div>;
}
