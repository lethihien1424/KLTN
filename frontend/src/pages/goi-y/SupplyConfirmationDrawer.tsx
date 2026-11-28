import { useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import { FormDrawer, Field, Feedback, useMutation, formatNumber } from "../../components/common/PurchaseUI";
import { api, jsonBody } from "../../services/apiClient";
import type { Suggestion, SupplyCandidate } from "../../services/purchaseTypes";
import { confirmationAction, confirmationFor } from "../../services/supplyStatus";
import SupplyConfirmationNotice from "./SupplyConfirmationNotice";

const localInput = (date: Date) => new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export default function SupplyConfirmationDrawer({ supplier, material, qty, forecast, proposal, onClose, onSaved }: {
  supplier: SupplyCandidate; material: string; qty: string; forecast: string; proposal?: string; onClose: () => void; onSaved: (evidence: NonNullable<Suggestion["xac_nhan"]>) => void;
}) {
  const { user, can } = useAuth();
  const mutation = useMutation();
  const evidence = confirmationFor(supplier, forecast);
  const action = confirmationAction(supplier, qty, forecast);
  const [viewing, setViewing] = useState(action.view);
  const [previousVersion, setPreviousVersion] = useState(evidence?.id ?? null);
  const [form, setForm] = useState({
    so_luong_xac_nhan: "", ngay_xac_nhan: localInput(new Date()),
    hieu_luc_den: localInput(new Date(Date.now() + 86400000)),
    nguon_xac_nhan: evidence?.nguon_xac_nhan ?? "EMAIL", ly_do: "", ghi_chu: "",
  });
  const field = (key: keyof typeof form, label: string, type = "text", required = true) => (
    <Field label={label}><input required={required} type={type} value={form[key]}
      min={type === "number" ? "0" : undefined} step={type === "number" ? "0.01" : undefined}
      maxLength={type === "text" ? key === "ghi_chu" ? 2000 : 500 : undefined}
      onChange={(event) => setForm({ ...form, [key]: event.target.value })} /></Field>
  );
  return <FormDrawer open title={`Xác nhận cung ứng – ${supplier.ten_ncc}`} busy={mutation.busy} onClose={onClose}>
    {viewing && evidence ? <div className="pm-form">
      <p>Nguyên liệu: <strong>{material}</strong> · Nhà cung cấp: <strong>{supplier.ten_ncc}</strong></p>
      <p>Nguồn nhu cầu: {forecast || "Nhu cầu không gắn dự báo"} · Cần mua: {formatNumber(qty)} kg</p>
      {proposal && <p>Đề xuất: <strong>{proposal}</strong>. Lượng khả dụng bao gồm phần dành cho đề xuất này, đã trừ phần phân bổ cho các đề xuất khác.</p>}
      {action.reason && <p className="pm-help" role="status"><SupplyConfirmationNotice material={material} supplier={supplier.ten_ncc} reason={action.reason} /></p>}
      <dl>
        <dt>Số lượng NCC xác nhận có thể giao (kg)</dt><dd>{formatNumber(evidence.so_luong_xac_nhan)}</dd>
        <dt>{proposal ? "Khả dụng cho đề xuất này (kg)" : "Còn khả dụng (kg)"}</dt><dd>{action.reason.includes("hiệu lực") ? "Xác nhận không có hiệu lực tại thời điểm xem" : formatNumber(supplier.so_luong_cung_ung_con_lai ?? supplier.giai_thich_xep_hang?.cung_ung?.so_luong_con_lai ?? evidence.so_luong_xac_nhan)}</dd>
        <dt>Ngày xác nhận</dt><dd>{new Date(evidence.ngay_xac_nhan).toLocaleString("vi-VN")}</dd>
        <dt>Thời hạn hiệu lực</dt><dd>{new Date(evidence.hieu_luc_den).toLocaleString("vi-VN")}</dd>
        <dt>Nguồn xác nhận</dt><dd>{{ EMAIL: "Email", DIEN_THOAI: "Điện thoại", VAN_BAN: "Văn bản/Báo giá", TRUC_TIEP: "Trao đổi trực tiếp" }[evidence.nguon_xac_nhan] ?? evidence.nguon_xac_nhan}</dd>
        <dt>Người xác nhận</dt><dd>{evidence.nguoi_xac_nhan}</dd>
        <dt>Lý do xác nhận</dt><dd>{evidence.ly_do}</dd>
        <dt>Ghi chú / tham chiếu chứng từ</dt><dd>{evidence.ghi_chu || "—"}</dd>
      </dl>
      {can("goi_y_nha_cung_cap:XAC_NHAN") && <button type="button" className="pm-btn primary" onClick={() => { setPreviousVersion(evidence.id); setViewing(false); }}>Cập nhật xác nhận</button>}
    </div> : <form className="pm-form" onSubmit={(event) => {
      event.preventDefault();
      void mutation.run(async () => {
        if (!can("goi_y_nha_cung_cap:XAC_NHAN")) throw new Error("Bạn chưa có quyền xác nhận cung ứng.");
        const saved = await api<NonNullable<Suggestion["xac_nhan"]>>("/goi-y-nha-cung-cap/xac-nhan", { method: "POST", body: jsonBody({
          ...form, ngay_xac_nhan: new Date(form.ngay_xac_nhan).toISOString(), hieu_luc_den: new Date(form.hieu_luc_den).toISOString(),
          ma_nguyen_lieu_ncc: supplier.ma_nguyen_lieu_ncc, ma_lich_su_du_bao: forecast || null,
          so_luong_can_mua: qty, phien_ban_truoc: previousVersion,
        }) });
        onSaved(saved);
      }, "Đã ghi nhận xác nhận cung ứng.");
    }}>
      <p>{material} · Số lượng cần mua: <strong>{formatNumber(qty)} kg</strong></p>
      <p>Nhà cung cấp: <strong>{supplier.ten_ncc}</strong></p>
      {forecast && <p>Lần dự báo: <strong>{forecast}</strong></p>}
      {proposal && <p>Đề xuất: <strong>{proposal}</strong></p>}
      <p>Người xác nhận: {user.ho_ten || user.ma_nguoi_dung}</p>
      <p className="pm-small">Chỉ ghi nhận sau khi liên hệ NCC hoặc nhận chứng từ. Số tồn khai báo trước đây không phải xác nhận cung ứng. Ghi nhận số lượng NCC xác nhận, ngày xác nhận, thời hạn hiệu lực, nguồn và minh chứng tại các trường bên dưới.</p>
      {action.reason && <p className="pm-help" role="status"><SupplyConfirmationNotice material={material} supplier={supplier.ten_ncc} reason={action.reason} /></p>}
      {evidence && <><p className="pm-small">Xác nhận trước: {evidence.nguoi_xac_nhan} · {formatNumber(evidence.so_luong_xac_nhan)} kg · hiệu lực đến {new Date(evidence.hieu_luc_den).toLocaleString("vi-VN")}.</p>
        <button type="button" className="pm-link" onClick={() => setViewing(true)}>Xem xác nhận đã lưu</button></>}
      {field("so_luong_xac_nhan", "Số lượng NCC xác nhận có thể giao (kg)", "number")}
      {field("ngay_xac_nhan", "Ngày xác nhận", "datetime-local")}
      {field("hieu_luc_den", "Thời hạn hiệu lực", "datetime-local")}
      <Field label="Nguồn xác nhận"><select value={form.nguon_xac_nhan} onChange={(event) => setForm({ ...form, nguon_xac_nhan: event.target.value })}>
        <option value="EMAIL">Email</option><option value="DIEN_THOAI">Điện thoại</option><option value="VAN_BAN">Văn bản/Báo giá</option><option value="TRUC_TIEP">Trao đổi trực tiếp</option>
      </select></Field>
      {field("ly_do", "Lý do xác nhận")}
      {field("ghi_chu", "Ghi chú / tham chiếu chứng từ", "text", false)}
      <p className="pm-small">Mỗi lần lưu tạo một bản xác nhận mới, giữ nguyên lịch sử. Xác nhận không làm thay đổi tồn kho hoặc tự duyệt đề xuất.</p>
      <Feedback error={mutation.error ? `${material} — ${supplier.ten_ncc}: ${mutation.error}` : ""} success={mutation.success} />
      <button className="pm-btn primary" disabled={mutation.busy || !can("goi_y_nha_cung_cap:XAC_NHAN")}>Lưu xác nhận cung ứng</button>
    </form>}
  </FormDrawer>;
}
