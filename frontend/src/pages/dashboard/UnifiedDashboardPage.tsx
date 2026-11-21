// D:\KLTN_511\KLTN\frontend\src\pages\dashboard\UnifiedDashboardPage.tsx
import { Component, lazy, Suspense, useState, type ReactNode } from "react";
import { useAuth } from "../../auth/AuthContext";
import { canViewDashboard, dashboardRouteGroup, productDashboardMode, type DashboardId } from "../../auth/dashboardPolicy";
import "../../styles/dashboardBoards.css";

// Thứ tự DOM cũng là thứ tự hiển thị và đánh số: trái sang phải, trên xuống dưới.
const definitions = [
  { id: "orders", title: "Dashboard tiêu thụ sản phẩm", description: "Tổng hợp tiêu thụ theo ngày, tuần, tháng, năm", members: ["orders"], Page: lazy(() => import("./DashboardBoards").then(m => ({ default: m.SalesBoard }))) },
  { id: "supply", title: "Nguyên liệu cung ứng và điểm nhà cung cấp", description: "Báo giá, chất lượng, giao hàng và điểm thương mại", members: ["supply", "suppliers", "suggestions"], Page: lazy(() => import("./DashboardBoards").then(m => ({ default: m.SupplierBoard }))) },
  { id: "prophet", title: "Dự báo và nhu cầu nguyên liệu", description: "Kết quả Prophet và nhu cầu nguyên liệu theo quyền", members: ["prophet", "demand"], Page: lazy(() => import("./DashboardBoards").then(m => ({ default: m.ForecastDemandBoard }))) },
  { id: "accounts", title: "Thời gian đăng nhập", description: "Thống kê lượt đăng nhập theo tài khoản và ngày", members: ["accounts"], Page: lazy(() => import("./DashboardBoards").then(m => ({ default: m.AdministrationBoard }))) },
] as const;

class SectionError extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed ? <div className="dv-state dv-error" role="alert">Không thể hiển thị khu vực này. <button type="button" onClick={() => window.location.reload()}>Tải lại trang</button></div> : this.props.children;
  }
}

export default function UnifiedDashboardPage({ only }: { only?: DashboardId }) {
  const { user, refreshPermissions } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const mode = productDashboardMode(user.permissions);
  const group = only ? dashboardRouteGroup[only] ?? only : undefined;
  const allowed = !only || (group === "orders" ? mode !== null : canViewDashboard(user.permissions, only));
  const visible = allowed ? definitions.filter(d => (!group || d.id === group) &&
    (d.id === "orders" ? mode !== null : d.members.some(id => canViewDashboard(user.permissions, id)))) : [];
  const title = (id: string, normal: string) => id === "orders" && mode === "catalog" ? "Dashboard danh mục sản phẩm" : normal;
  async function refresh() {
    if (busy) return;
    setBusy(true); setError("");
    try { await refreshPermissions(); }
    catch (e) { setError(e instanceof Error ? e.message : "Không cập nhật được quyền."); }
    finally { setBusy(false); }
  }
  return <div className="dv-overview">
    <header className="dv-page-heading">
      <div><h1>{only && visible[0] ? title(visible[0].id, visible[0].title) : only ? "Dashboard" : "Tổng quan hoạt động"}</h1><p>Các biểu đồ theo chức năng được cấp quyền</p></div>
      <button type="button" disabled={busy} onClick={() => void refresh()}>{busy ? "Đang cập nhật…" : "Cập nhật quyền"}</button>
    </header>
    {error && <p className="dv-error" role="alert">{error}</p>}
    {!visible.length && <p className="dv-state">Bạn chưa được cấp quyền xem dashboard tương ứng.</p>}
    <div className={`dv-boards${only ? " dv-boards-single" : ""}`}>
      {visible.map(({ id, title: normal, description, Page }, index) => <section className={`dv-board dv-board-${id}`} key={`${user.ma_nguoi_dung}:${id}:${id === "orders" ? mode : ""}`} aria-labelledby={`board-${id}`}>
        <header className="dv-board-heading">
          <span className="dv-board-number" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span>
          <div><h2 id={`board-${id}`}>{title(id, normal)}</h2><p>{id === "orders" && mode === "catalog" ? "Thống kê danh mục từ bảng sản phẩm" : description}</p></div>
        </header>
        <SectionError><Suspense fallback={<p className="dv-state" role="status">Đang tải biểu đồ…</p>}><Page /></Suspense></SectionError>
      </section>)}
    </div>
  </div>;
}
