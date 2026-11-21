//D:\KLTN_511\KLTN\frontend\src\pages\dashboard\ProductConsumptionChart.tsx
import { useId, useState } from "react";
type Row = { ma_san_pham: string; ten_san_pham: string; so_luong_ban: number };
const format = (value: number) => value.toLocaleString("vi-VN", { maximumFractionDigits: 3 });
const palette = ["#18b89c", "#3478f6", "#8b5cf6", "#f3ad00", "#f56b6b", "#df4695", "#14b8c5"];
export default function ProductConsumptionChart({ rows, unit }: { rows: Row[]; unit: string }) {
  const id = useId();
  const [active, setActive] = useState<Row | null>(null);
  const maximum = Math.max(1, ...rows.map(r => Math.abs(r.so_luong_ban)));
  const hasNegative = rows.some(r => r.so_luong_ban < 0);
  const left = 220, plot = 370, baseline = hasNegative ? left + plot / 2 : left;
  const scale = (hasNegative ? plot / 2 : plot) / maximum;
  const height = 48 + rows.length * 42;
  return <article className="dv-chart">
    <header><h3 id={id}>Tiêu thụ theo sản phẩm ({unit})</h3><p>Tổng số lượng theo ngày bán, bao gồm mọi trạng thái.</p></header>
    <div className="dv-consumption-legend"><i aria-hidden="true" /><span>Độ dài cột: số lượng bán ({unit}) · Màu sắc phân biệt sản phẩm</span></div>
    <div className="dv-consumption-plot">
      <svg viewBox={`0 0 650 ${height}`} role="group" aria-labelledby={id}>
        {[0, .25, .5, .75, 1].map(t => {
          const value = hasNegative ? (t * 2 - 1) * maximum : t * maximum;
          const x = left + t * plot;
          return <g key={t}><line x1={x} x2={x} y1={26} y2={height - 12} stroke="#edf1f7" /><text x={x} y={16} textAnchor="middle" fontSize={10} fill="#99a5b8">{format(value)}</text></g>;
        })}
        {rows.map((row, i) => {
          const value = row.so_luong_ban;
          const width = Math.abs(value) * scale;
          const y = 32 + i * 42;
          const label = `${row.ma_san_pham} – ${row.ten_san_pham}: ${format(value)} ${unit}`;
          const end = value < 0 ? baseline - width : baseline + width;
          return <g key={row.ma_san_pham} tabIndex={0} role="img" aria-label={label}
            onMouseEnter={() => setActive(row)} onMouseLeave={() => setActive(null)}
            onFocus={() => setActive(row)} onBlur={() => setActive(null)}>
            <title>{label}</title>
            <rect x={0} y={y - 4} width={650} height={38} fill="transparent" />
            <text x={left - 12} y={y + 17} textAnchor="end" fontSize={11} fill="#7c899e">{row.ma_san_pham} – {row.ten_san_pham.length > 24 ? row.ten_san_pham.slice(0, 23) + "…" : row.ten_san_pham}</text>
            <rect x={value < 0 ? baseline - width : baseline} y={y} width={value === 0 ? 0 : Math.max(1, width)} height={24} rx={2} fill={palette[i % palette.length]} />
            <text x={end + (value < 0 ? -6 : 6)} y={y + 17} textAnchor={value < 0 ? "end" : "start"} fontSize={11} fontWeight={600} fill="#53637b">{format(value)}</text>
          </g>;
        })}
      </svg>
    </div>
    <div className="dv-consumption-tooltip" aria-live="polite">{active ? `${active.ma_san_pham} – ${active.ten_san_pham}: ${format(active.so_luong_ban)} ${unit}` : "Rê chuột hoặc dùng phím Tab vào cột để xem chi tiết."}</div>
  </article>;
}
