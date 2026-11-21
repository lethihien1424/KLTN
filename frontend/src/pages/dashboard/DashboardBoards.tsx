//D:\KLTN_511\KLTN\frontend\src\pages\dashboard\DashboardBoards.tsx
// import ProductConsumptionDashboard from "./ProductConsumptionDashboard";
//D:\KLTN_511\KLTN\frontend\src\pages\dashboard\DashboardBoards.tsx
import ProductConsumptionDashboard from "./ProductConsumptionDashboard";
import ProductCatalogDashboard from "./ProductCatalogDashboard";
import { canViewDashboard, productDashboardMode } from "../../auth/dashboardPolicy";
//D:\KLTN_511\KLTN\frontend\src\pages\dashboard\DashboardBoards.tsx
import { useCallback, useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import { layLichSuDuBao, layChiTietDuBao } from "../../services/duBaoService";
import {
  fetchMaterialDemandStats, fetchSupplierMaterialsStats,
  fetchSupplierScores, fetchSupplierSuggestionStats, fetchAccountStatistics,
} from "../../services/dashboardService";
import { ChartCard, Frame, finite, useBoardData, useUnit, UnitSelect } from "./DashboardVisuals";

const getHistory = () => layLichSuDuBao();
function ForecastDetail({ code }: { code: string }) {
  const fetcher = useCallback(() => layChiTietDuBao(code), [code]);
  const resource = useBoardData(fetcher);
  const products = resource.data?.ket_qua ?? [];
  const [selected, setSelected] = useState("");
  const product = products.find(p => p.ma_san_pham === selected) ?? products[0];
  const weeks = product?.ket_qua ?? [];
  return <Frame resource={resource} note={`Kết quả lần dự báo ${code}. Kỳ tham chiếu không phải lượng thực tế tương lai.`}>
    <div className="dv-filters"><label className="dv-field">Sản phẩm<select value={product?.ma_san_pham ?? ""} onChange={e => setSelected(e.target.value)}>{products.map(p => <option key={p.ma_san_pham} value={p.ma_san_pham}>{p.ten_san_pham || p.ma_san_pham}</option>)}</select></label></div>
    <div className="dv-grid dv-forecast-grid">
      <ChartCard title="Dự báo và kỳ tham chiếu theo tuần" kind="line" labels={weeks.map(w => `${w.tu_ngay} – ${w.den_ngay}`)} series={[{ label: "Dự báo", values: weeks.map(w => w.so_luong_du_bao) }, { label: "Kỳ tham chiếu", values: weeks.map(w => w.ky_truoc ?? null) }]} />
      <ChartCard title="Chênh lệch theo tuần" note="Dự báo trừ kỳ tham chiếu; bỏ trống khi chưa có tham chiếu." labels={weeks.map(w => w.tu_ngay)} series={[{ label: "Chênh lệch", values: weeks.map(w => w.ky_truoc == null ? null : w.so_luong_du_bao - w.ky_truoc) }]} />
      <ChartCard title="Nhu cầu theo sản phẩm" labels={products.map(p => p.ten_san_pham || p.ma_san_pham)} series={[{ label: "Lượng dự báo", values: products.map(p => p.tong_du_bao ?? p.ket_qua.reduce((s, w) => s + w.so_luong_du_bao, 0)) }]} horizontal />
      <ChartCard title="Chênh lệch theo sản phẩm" labels={products.map(p => p.ten_san_pham || p.ma_san_pham)} series={[{ label: "Dự báo − tham chiếu", values: products.map(p => p.tong_ky_truoc == null ? null : (p.tong_du_bao ?? p.ket_qua.reduce((s, w) => s + w.so_luong_du_bao, 0)) - p.tong_ky_truoc) }]} horizontal />
    </div>
  </Frame>;
}
export function ForecastBoard() {
  const resource = useBoardData(getHistory);
  const [selected, setSelected] = useState("");
  const history = resource.data ?? [];
  const code = history.some(r => r.ma_lich_su_du_bao === selected) ? selected : history[0]?.ma_lich_su_du_bao ?? "";
  return <Frame resource={resource} note="Chọn mã lịch sử để xem các biểu đồ của cùng một lần dự báo.">
    <label className="dv-field">Mã lần dự báo<select value={code} onChange={e => setSelected(e.target.value)}>{!history.length && <option value="">Chưa có lịch sử</option>}{history.map(r => <option key={r.ma_lich_su_du_bao} value={r.ma_lich_su_du_bao}>{r.ma_lich_su_du_bao} · {new Date(r.thoi_gian_chay).toLocaleString("vi-VN")}</option>)}</select></label>
    {code ? <div className="dv-run" key={code}><ForecastDetail code={code} /></div> : <p className="dv-state">Chưa có lần dự báo nào.</p>}
  </Frame>;
}
function DemandCharts() {
  const resource = useBoardData(fetchMaterialDemandStats);
  const [order, setOrder] = useState("most");
  const all = resource.data?.all_demand ?? [];
  const { units, unit, setUnit } = useUnit(all.map(r => r.don_vi_do_luong));
  const rows = all.filter(r => r.don_vi_do_luong === unit).sort((a, b) => order === "most" ? b.nhu_cau - a.nhu_cau : a.nhu_cau - b.nhu_cau).slice(0, 10);
  return <Frame resource={resource} note="Cân đối theo kết quả dự báo nguyên liệu đã lưu.">
    {!resource.data?.co_du_lieu_du_bao ? <p className="dv-state">{resource.data?.thong_bao || "Chưa có dữ liệu dự báo nguyên liệu."}</p> : <>
      <div className="dv-filters"><UnitSelect values={units} selected={unit} onChange={setUnit} /><label className="dv-field">Nhu cầu<select value={order} onChange={e => setOrder(e.target.value)}><option value="most">Nhiều nhất</option><option value="least">Ít nhất</option></select></label></div>
      <ChartCard title="Nhu cầu, khả dụng, an toàn và cần mua" labels={rows.map(r => r.ten_nguyen_lieu)} series={[{ label: `Nhu cầu (${unit})`, values: rows.map(r => r.nhu_cau) }, { label: "Khả dụng", values: rows.map(r => r.ton_kho_kha_dung) }, { label: "An toàn", values: rows.map(r => r.ton_kho_an_toan) }, { label: "Cần mua", values: rows.map(r => r.luong_can_mua) }]} />
    </>}
  </Frame>;
}
export function ForecastDemandBoard() {
  const { user } = useAuth();
  return <div className="dv-subsections">
    {canViewDashboard(user.permissions, "prophet") && <ForecastBoard />}
    {canViewDashboard(user.permissions, "demand") && <DemandCharts />}
  </div>;
}

export function SalesBoard() {
  const { user } = useAuth();
  const mode = productDashboardMode(user.permissions);
  if (mode === "sales") return <ProductConsumptionDashboard />;
  if (mode === "catalog") return <ProductCatalogDashboard />;
  return null;
}

function SupplyCharts() {
  const resource = useBoardData(fetchSupplierMaterialsStats);
  const [metric, setMetric] = useState<"price" | "quality" | "ontime">("price");
  const [material, setMaterial] = useState("");
  const data = resource.data;
  const allItems = data?.all_items?.length
    ? data.all_items
    : [...(data?.highest_price_items ?? []), ...(data?.lowest_price_items ?? []), ...(data?.best_quality_items ?? []), ...(data?.worst_quality_items ?? []), ...(data?.best_ontime_items ?? []), ...(data?.worst_ontime_items ?? [])];
  const uniqueItems = [...new Map(allItems.map(item => [`${item.ma_nguyen_lieu}:${item.ma_ncc}`, item])).values()];
  const materials = [...new Map(uniqueItems.map(item => [item.ma_nguyen_lieu, item.ten_nguyen_lieu])).entries()];
  const selected = materials.some(([code]) => code === material) ? material : materials[0]?.[0] ?? "";
  const rows = uniqueItems.filter(item => item.ma_nguyen_lieu === selected);
  const metricLabels = { price: "Gi\u00e1", quality: "Ch\u1ea5t l\u01b0\u1ee3ng", ontime: "Giao \u0111\u00fang h\u1ea1n" };
  const values = rows.map(item => metric === "price" ? item.don_gia : metric === "quality" ? item.ty_le_chat_luong_dat : item.ty_le_giao_dung_han);
  return <Frame resource={resource} note={"So s\u00e1nh c\u00e1c nh\u00e0 cung c\u1ea5p c\u1ee7a c\u00f9ng m\u1ed9t nguy\u00ean li\u1ec7u."}>
    <div className="dv-filters">
      <label className="dv-field">{"Ch\u1ec9 ti\u00eau"}<select value={metric} onChange={event => setMetric(event.target.value as typeof metric)}><option value="price">{"Gi\u00e1"}</option><option value="quality">{"Ch\u1ea5t l\u01b0\u1ee3ng"}</option><option value="ontime">{"\u0110\u00fang h\u1ea1n"}</option></select></label>
      <label className="dv-field">{"Nguy\u00ean li\u1ec7u"}<select value={selected} onChange={event => setMaterial(event.target.value)}>{materials.map(([code, name]) => <option key={code} value={code}>{name}</option>)}</select></label>
    </div>
    <ChartCard title={`${metricLabels[metric]} theo nh\u00e0 cung c\u1ea5p`} labels={rows.map(item => item.ten_ncc)} series={[{ label: metricLabels[metric] + (metric === "price" ? " (VN\u0110)" : " (%)"), values }]} percent={metric !== "price"} />
  </Frame>;
}
function ScoreCharts() {
  const resource = useBoardData(fetchSupplierScores);
  const rows = [...(resource.data ?? [])].sort((a, b) => (finite(b.diem_ncc) ?? -Infinity) - (finite(a.diem_ncc) ?? -Infinity));
  return <Frame resource={resource} note={"\u0110i\u1ec3m th\u01b0\u01a1ng m\u1ea1i t\u1ed5ng h\u1ee3p c\u1ee7a nh\u00e0 cung c\u1ea5p."}>
    <ChartCard title={"\u0110i\u1ec3m th\u01b0\u01a1ng m\u1ea1i nh\u00e0 cung c\u1ea5p"} labels={rows.map(row => row.ten_ncc)} series={[{ label: "\u0110i\u1ec3m th\u01b0\u01a1ng m\u1ea1i", values: rows.map(row => finite(row.diem_ncc)) }]} horizontal />
  </Frame>;
}
function SuggestionCharts() {
  const resource = useBoardData(fetchSupplierSuggestionStats);
  const data = resource.data;
  const [mode, setMode] = useState<"top_suggested" | "least_suggested" | "not_suggested">("top_suggested");
  const rows = data?.[mode] ?? [];
  return <Frame resource={resource} note="Tần suất phải lấy từ lịch sử gợi ý thực tế.">
    {!data?.co_du_lieu_lich_su ? <p className="dv-state">{data?.thong_bao || "Chưa có lịch sử gợi ý để thống kê."}</p> : <>
      <div className="dv-filters"><label className="dv-field">Tần suất<select value={mode} onChange={e => setMode(e.target.value as typeof mode)}><option value="top_suggested">Gợi ý nhiều nhất</option><option value="least_suggested">Gợi ý ít nhất</option><option value="not_suggested">Không được gợi ý</option></select></label></div>
      <ChartCard title="Tần suất nhà cung cấp được ưu tiên" note={mode === "not_suggested" ? rows.map(r => r.ten_ncc).join(" · ") || "Không có NCC trong danh sách này." : undefined} labels={rows.map(r => r.ten_ncc)} series={[{ label: "Số lần ưu tiên", values: rows.map(r => r.so_lan_goi_y_top1) }]} horizontal />
    </>}
  </Frame>;
}
export function SupplierBoard() {
  const { user } = useAuth();
  const canSeeSupplier = canViewDashboard(user.permissions, "supply") || canViewDashboard(user.permissions, "suppliers");
  const canSeeSuggestions = canViewDashboard(user.permissions, "suggestions");
  return <div className="dv-supplier-grid">
    {canSeeSupplier && <ScoreCharts />}
    {canSeeSupplier && <SupplyCharts />}
    {canSeeSuggestions && <div className="dv-supplier-suggestion"><SuggestionCharts /></div>}
  </div>;
}
type LoginEvent = {
  ma_nguoi_dung: string;
  ten_tai_khoan: string;
  vai_tro: string;
  thoi_gian_dang_nhap: string | null;
};

function AccountCharts() {
  const [day, setDay] = useState(() => {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  });
  const fetcher = useCallback(() => fetchAccountStatistics(day), [day]);
  const resource = useBoardData(fetcher);
  const data = resource.data;
  const rows = data?.thong_ke_dang_nhap ?? [];
  const summary = data?.tong_ket_dang_nhap;
  // Bổ sung kiểu dữ liệu cục bộ, không sửa dashboardService của các chức năng khác.
  const events = ((data as (typeof data & { recent_logins?: LoginEvent[] }) | null)?.recent_logins ?? []);
  const sortedRows = [...rows].filter(row => row.so_lan_dang_nhap > 0)
    .sort((a, b) => b.so_lan_dang_nhap - a.so_lan_dang_nhap);
  const formatTime = (value: string | null) => {
    if (!value) return "—";
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) ? value : parsed.toLocaleString("vi-VN", {
      day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit",
    });
  };
  return <div className="dv-frame">
    <div className="dv-filters">
      <label className="dv-field">Ngày thống kê
        <input type="date" max="9998-12-31" value={day} onChange={event => {
          if (event.target.value) setDay(event.target.value);
        }} />
      </label>
    </div>
    <Frame resource={resource} note={`Các lượt đăng nhập thành công ngày ${day.split("-").reverse().join("/")}.`}>
      {!data?.co_du_lieu_nhat_ky || !summary ? (
        <p className="dv-state">{data?.co_du_lieu_nhat_ky === false
          ? "Chưa có bảng nhật ký hoạt động để thống kê."
          : "API chưa trả đủ dữ liệu thống kê đăng nhập."}</p>
      ) : <>
        <div className="dv-kpi-grid">
          <div className="dv-kpi-card">
            <div className="dv-kpi-title">Tổng lượt đăng nhập trong ngày</div>
            <div className="dv-kpi-value">{summary.tong_luot_dang_nhap.toLocaleString("vi-VN")}</div>
          </div>
          <div className="dv-kpi-card">
            <div className="dv-kpi-title">Số tài khoản đã đăng nhập</div>
            <div className="dv-kpi-value">{summary.so_tai_khoan_da_dang_nhap} / {rows.length}</div>
          </div>
        </div>
        <div className="dv-grid dv-account-grid">
          <ChartCard title="Tài khoản đăng nhập nhiều nhất trong ngày"
            note="Xếp hạng giảm dần theo số lượt đăng nhập thành công; rê chuột vào cột để xem số lượt."
            labels={sortedRows.map(row => `${row.ten_tai_khoan} (${row.ma_nguoi_dung})`)}
            series={[{ label: "Số lượt đăng nhập", values: sortedRows.map(row => row.so_lan_dang_nhap) }]}
            horizontal />
          <div className="dv-login">
            <h3>Danh sách các lượt đăng nhập trong ngày</h3>
            <p style={{ color: "#8591a3", fontSize: 11, margin: "6px 0" }}>
              {events.length.toLocaleString("vi-VN")} lượt đăng nhập thành công · Mới nhất trước
            </p>
            <div className="dv-table" style={{ maxHeight: 350 }}>
              <table>
                <thead><tr><th>Tài khoản</th><th>Vai trò</th><th>Thời gian đăng nhập</th></tr></thead>
                <tbody>
                  {events.map((event, index) => <tr key={`${event.ma_nguoi_dung}-${event.thoi_gian_dang_nhap}-${index}`}>
                    <td>{event.ten_tai_khoan}<div style={{ color: "#94a3b8", fontSize: 10 }}>{event.ma_nguoi_dung}</div></td>
                    <td><span className="dv-role-pill">{event.vai_tro}</span></td>
                    <td style={{ whiteSpace: "nowrap" }}>{formatTime(event.thoi_gian_dang_nhap)}</td>
                  </tr>)}
                  {!events.length && <tr><td colSpan={3}>Không có lượt đăng nhập thành công trong ngày đã chọn.</td></tr>}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </>}
    </Frame>
  </div>;
}
export function AdministrationBoard() {
  const { user } = useAuth();
  return canViewDashboard(user.permissions, "accounts")
    ? <AccountCharts />
    : null;
}
