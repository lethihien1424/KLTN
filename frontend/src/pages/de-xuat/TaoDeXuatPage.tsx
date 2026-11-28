import { useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import { navigate } from "../../routes/navigation";
import { MaterialField } from "../../components/common/EntityFields";
import { PageHeader, Field, Feedback, useMutation, useResource, formatNumber, formatDate, number } from "../../components/common/PurchaseUI";
import DataTable from "../../components/common/DataTable";
import { api } from "../../services/apiClient";
import type { LichSuDuBao } from "../../services/duBaoService";
import { createProposal, previewProposal, type ProposalPreview, type ProposalPreviewLine } from "../../services/deXuatService";
import type { Proposal } from "../../services/purchaseTypes";
import SupplyConfirmationNotice from "../goi-y/SupplyConfirmationNotice";

import { canDraftWithSupplier, draftSupplyConsent, supplierSupplyStatus, supplyStatusText } from "../../services/supplyStatus";

type ReviewLine = ProposalPreviewLine & { selected: boolean; supplier: string };
export default function TaoDeXuatPage({ material = "", forecast = "", ncc = "" }: {
  material?: string; ncc?: string; qty?: string; forecast?: string; unconfirmed?: boolean;
}) {
  const { can } = useAuth();
  const mutation = useMutation();
  const [mode, setMode] = useState(forecast && !material ? "forecast" : "materials");
  const [source, setSource] = useState(forecast);
  const [materials, setMaterials] = useState([material]);
  const [preview, setPreview] = useState<ProposalPreview | null>(null);
  const [rows, setRows] = useState<ReviewLine[]>([]);
  const [note, setNote] = useState("");
  const [created, setCreated] = useState<Proposal | null>(null);
  const history = useResource(() => api<LichSuDuBao[]>("/nhu-cau-nguyen-lieu/lich-su"), []);
  const load = () => void mutation.run(async () => {
    const codes = mode === "materials" ? materials.filter(Boolean) : [];
    if (mode === "materials" && (!codes.length || codes.length !== materials.length))
      throw new Error("Chọn ít nhất một nguyên liệu và hoàn tất các dòng đã thêm.");
    if (new Set(codes).size !== codes.length) throw new Error("Không được chọn trùng nguyên liệu.");
    if (mode === "forecast" && !source) throw new Error("Chọn một lần dự báo.");
    const result = await previewProposal(source, codes);
    setPreview(result);
    setRows(result.chi_tiet.map(row => {
      const preferred = row.ma_nguyen_lieu === material
        ? row.nha_cung_cap.find(item => item.ma_ncc === ncc && canDraftWithSupplier(item)) : undefined;
      const supplier = preferred?.ma_ncc ?? row.ma_ncc_de_xuat ?? "";
      return { ...row, selected: !!supplier && number(row.so_luong_can_mua_kg) > 0, supplier };
    }));
  }, "Đã tính nhu cầu và gợi ý nhà cung cấp. Chưa tạo đề xuất.");
  const selected = rows.filter(row => row.selected);
  const supplierFor = (row: ReviewLine) => row.nha_cung_cap.find(item => item.ma_ncc === row.supplier);
  const total = selected.reduce((sum, row) => sum + number(row.so_luong_can_mua_kg) * number(supplierFor(row)?.don_gia), 0);
  const save = () => void mutation.run(async () => {
    if (!preview || !selected.length) throw new Error("Chọn ít nhất một nguyên liệu có nhà cung cấp đáp ứng.");
    if (selected.some(row => !canDraftWithSupplier(supplierFor(row)))) throw new Error("Có nguyên liệu chưa có nhà cung cấp đáp ứng.");
    const result = await createProposal({
      ghi_chu: note, ma_lich_su_du_bao: preview.ma_lich_su_du_bao,
      ...draftSupplyConsent(selected.map(supplierFor)),
      chi_tiet: selected.map(row => ({ ma_nguyen_lieu: row.ma_nguyen_lieu, ma_ncc: row.supplier,
        so_luong_de_xuat_kg: row.so_luong_can_mua_kg, don_gia_du_kien: supplierFor(row)!.don_gia })),
    });
    setCreated(result);
    if (can("DE_XUAT_NHAP_HANG_VIEW")) navigate(`/de-xuat/${result.ma_de_xuat}`);
  }, "Đã tạo đề xuất chờ duyệt.");
  const update = (code: string, patch: Partial<ReviewLine>) => setRows(current => current.map(row => row.ma_nguyen_lieu === code ? { ...row, ...patch } : row));
  return <>
    <PageHeader title="Tạo đề xuất nhập hàng" description="Chọn nguyên liệu hoặc một lần dự báo, kiểm tra gợi ý nhà cung cấp rồi xác nhận lập đề xuất."
      actions={can("DE_XUAT_NHAP_HANG_VIEW") && <a className="pm-btn" href="#/de-xuat">← Danh sách đề xuất</a>} />
    <Feedback error={mutation.error} success={mutation.success} />
    {created ? <section className="pm-panel"><h2>Đề xuất {created.ma_de_xuat} đã được tạo</h2><p>Đề xuất đang chờ quản lý duyệt.</p></section> : <>
      <form className="pm-panel pm-form" onSubmit={event => { event.preventDefault(); load(); }}>
        <Field label="Cách bắt đầu"><select disabled={mutation.busy || !!preview} value={mode} onChange={event => setMode(event.target.value)}>
          <option value="materials">Chọn nguyên liệu</option><option value="forecast">Từ kết quả dự báo</option>
        </select></Field>
        <Field label={mode === "forecast" ? "Lần dự báo nguồn" : "Lần dự báo nguồn (tùy chọn)"} hint={history.error || undefined}>
          <select required={mode === "forecast"} disabled={mutation.busy || !!preview} value={source} onChange={event => setSource(event.target.value)}>
            <option value="">{mode === "materials" ? "Dùng nhu cầu từ kế hoạch chờ sản xuất" : "Chọn lần dự báo"}</option>
            {source && !history.data?.some(run => run.ma_lich_su_du_bao === source) && <option value={source}>{source}</option>}
            {history.data?.filter(run => run.trang_thai === "THANH_CONG").map(run => <option key={run.ma_lich_su_du_bao} value={run.ma_lich_su_du_bao}>{run.ma_lich_su_du_bao} · {formatDate(run.thoi_gian_chay)}</option>)}
          </select>
        </Field>
        {mode === "materials" && <>
          {materials.map((code, index) => <div className="pm-line-item" key={index}>
            <MaterialField value={code} disabled={mutation.busy || !!preview} onChange={value => setMaterials(current => current.map((item, i) => i === index ? value : item))} />
            <button className="pm-link" type="button" disabled={materials.length === 1 || mutation.busy || !!preview} onClick={() => setMaterials(current => current.filter((_, i) => i !== index))}>Bỏ dòng</button>
          </div>)}
          <button className="pm-btn" type="button" disabled={mutation.busy || !!preview} onClick={() => setMaterials(current => [...current, ""])}>+ Thêm nguyên liệu</button>
        </>}
        <p className="pm-small">Số lượng cần mua đã trừ tồn kho khả dụng, hàng đang về và chứng từ đang xử lý. Khi không chọn dự báo, nhu cầu lấy từ các kế hoạch chờ sản xuất.</p>
        <div className="pm-actions">
          {preview && <button type="button" className="pm-btn" disabled={mutation.busy} onClick={() => { setPreview(null); setRows([]); }}>Đổi lựa chọn</button>}
          <button type="submit" className="pm-btn primary" disabled={mutation.busy}>{mutation.busy ? "Đang xử lý…" : preview ? "Tính lại và gợi ý lại" : "Gợi ý nhà cung cấp"}</button>
        </div>
      </form>
      {preview && <section className="pm-panel">
        <h2>Xác nhận nguyên liệu cần mua</h2>
        {preview.ma_lich_su_du_bao && <p>Lần dự báo nguồn: {preview.ma_lich_su_du_bao}</p>}
        {!rows.length && <p role="status">Không có nguyên liệu cần mua thêm trong lần dự báo này.</p>}
        <ul>{rows.map(row => {
          const supplier = supplierFor(row);
          return supplier && supplierSupplyStatus(supplier) !== "DA_XAC_NHAN_DU" ? <li key={row.ma_nguyen_lieu} role="status">
            <SupplyConfirmationNotice material={row.ten_nguyen_lieu} supplier={supplier.ten_ncc}
              reason={`${supplyStatusText(supplierSupplyStatus(supplier))}. Cần xác nhận cung ứng còn hiệu lực và đủ số lượng trước khi duyệt.`} />
          </li> : !supplier && row.canh_bao ? <li key={row.ma_nguyen_lieu} role="status"><strong>{row.ten_nguyen_lieu}:</strong> {row.canh_bao}</li> : null;
        })}</ul>
        <DataTable rows={rows} rowKey={row => row.ma_nguyen_lieu} columns={[
          { key: "select", label: "Chọn", render: row => <input type="checkbox" aria-label={`Chọn ${row.ten_nguyen_lieu}`} checked={row.selected} disabled={mutation.busy || !canDraftWithSupplier(supplierFor(row)) || number(row.so_luong_can_mua_kg) <= 0} onChange={event => update(row.ma_nguyen_lieu, { selected: event.target.checked })} /> },
          { key: "material", label: "Nguyên liệu", render: row => <><strong>{row.ten_nguyen_lieu}</strong><div className="pm-small">{row.ma_nguyen_lieu}</div>{row.canh_bao && <p role="status">{row.canh_bao}</p>}</> },
          { key: "qty", label: "Số lượng cần mua (kg)", numeric: true, render: row => formatNumber(row.so_luong_can_mua_kg) },
          { key: "supplier", label: "Nhà cung cấp đề xuất", render: row => <select aria-label={`Nhà cung cấp cho ${row.ten_nguyen_lieu}`} value={row.supplier} disabled={mutation.busy || number(row.so_luong_can_mua_kg) <= 0} onChange={event => update(row.ma_nguyen_lieu, { supplier: event.target.value, selected: row.selected && !!event.target.value })}>
            <option value="">Chưa có NCC đáp ứng</option>{row.nha_cung_cap.map(item => <option key={item.ma_ncc} value={item.ma_ncc} disabled={!canDraftWithSupplier(item)}>{item.ten_ncc}{supplierSupplyStatus(item) === "CHUA_XAC_NHAN" ? " · Cần xác nhận" : !canDraftWithSupplier(item) ? " · Đã xác nhận không đủ" : ""}</option>)}
          </select> },
          { key: "price", label: "Đơn giá (VND/kg)", numeric: true, render: row => supplierFor(row) ? formatNumber(supplierFor(row)!.don_gia) : "—" },
          { key: "total", label: "Thành tiền (VND)", numeric: true, render: row => supplierFor(row) ? formatNumber(number(row.so_luong_can_mua_kg) * number(supplierFor(row)!.don_gia)) : "—" },
          { key: "reason", label: "Lý do gợi ý", render: row => { const item = supplierFor(row); return item ? <><div>{item.giai_thich_xep_hang?.so_sanh}</div><div className="pm-small">Điểm xếp hạng: {formatNumber(item.diem_xep_hang)} · Thời gian giao dự kiến: {item.lead_time_ngay} ngày · {supplyStatusText(supplierSupplyStatus(item))}</div></> : row.canh_bao; } },
        ]} />
        <p><strong>Đã chọn {selected.length} nguyên liệu · Tổng tiền: {formatNumber(total)} VND</strong></p>
        <Field label="Ghi chú"><textarea maxLength={1000} rows={3} disabled={mutation.busy} value={note} onChange={event => setNote(event.target.value)} /></Field>
        <p className="pm-small">Hệ thống kiểm tra lại nhu cầu và giá tham khảo khi lập đề xuất. NCC chưa xác nhận được lưu ở trạng thái chờ xác nhận; phải cập nhật xác nhận cung ứng tại Gợi ý nhà cung cấp trước khi duyệt.</p>
        <button className="pm-btn primary" type="button" disabled={mutation.busy || !selected.length || !can("DE_XUAT_NHAP_HANG_CREATE")} onClick={save}>{mutation.busy ? "Đang xử lý…" : "Xác nhận lập đề xuất"}</button>
      </section>}
    </>}
  </>;
}
