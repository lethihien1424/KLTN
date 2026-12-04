///D:\KLTN_final1\KLTN\frontend\src\pages\ban-hang\ThemMoiBanHangButton.tsx
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { CloseOutlined, PlusOutlined } from "@ant-design/icons";
import { useDashboardPermissions } from "../../components/dashboard/DashboardBase";
import {
  calculateSalesAmount, createSalesOrder, formatSalesMoney, formatSalesDate,
  parseSalesDate, getSalesCreateCatalog, updateSalesData,
  type PendingOrderInput, type SalesCreateCatalog, type SalesCreateResult,
  type SalesOrderStatus, type SalesRow,
} from "../../services/duLieuBanHangService";

type ButtonProps = { disabled?: boolean; onCreated?: (result: SalesCreateResult) => void | Promise<void> };
export default function ThemMoiBanHangButton({ disabled = false, onCreated }: ButtonProps) {
  const { loading, can } = useDashboardPermissions();
  const [open, setOpen] = useState(false);
  if (loading || !can("du_lieu_ban_hang", "XEM") || !can("du_lieu_ban_hang", "THEM")) return null;
  return <>
    <button type="button" className="bh-btn bh-primary" disabled={disabled} onClick={() => setOpen(true)}><PlusOutlined /> Thêm mới</button>
    {open && <SalesOrderModal onClose={() => setOpen(false)} onSaved={async result => { setOpen(false); await onCreated?.(result); }} />}
  </>;
}

type ModalProps = { initial?: SalesRow; readOnly?: boolean; onClose: () => void; onSaved?: (result: SalesCreateResult) => void | Promise<void> };
export function SalesOrderModal({ initial, readOnly = false, onClose, onSaved }: ModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null), savingRef = useRef(false), mountedRef = useRef(false);
  const headingId = useId();
  const [catalog, setCatalog] = useState<SalesCreateCatalog | null>(null);
  const [catalogLoading, setCatalogLoading] = useState(!readOnly);
  const [catalogError, setCatalogError] = useState("");
  const [retry, setRetry] = useState(0);
  const [orderId, setOrderId] = useState(initial?.ma_don_hang ?? "");
  const [productId, setProductId] = useState(initial?.ma_san_pham ?? "");
  const [orderDate, setOrderDate] = useState(formatSalesDate(initial?.ngay_ban));
  const [deliveryDate, setDeliveryDate] = useState(formatSalesDate(initial?.ngay_giao_hang));
  const [quantity, setQuantity] = useState(initial ? String(initial.so_luong) : "");
  const [extra, setExtra] = useState<{productId: string; quantity: string; price: string}[]>([]);
  const [price, setPrice] = useState(initial ? String(initial.don_gia) : "");
  const [status, setStatus] = useState<SalesOrderStatus>(initial?.trang_thai_don_hang ?? "CHO_GIAO_HANG");
  const [saving, setSaving] = useState(false), [saved, setSaved] = useState(false), [error, setError] = useState("");
  // Until the booking service is reviewed, allow only unit-price edits for existing pending rows.
  const lockedFields = Boolean(initial);
  const calculation = calculateSalesAmount(price, quantity);
  const product = catalog?.san_pham.find(item => item.ma === productId);

  useEffect(() => {
    mountedRef.current = true;
    const dialog = dialogRef.current, previousFocus = document.activeElement, previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    if (dialog && !dialog.open) dialog.showModal();
    return () => {
      mountedRef.current = false;
      document.body.style.overflow = previousOverflow;
      if (dialog?.open) dialog.close();
      if (previousFocus instanceof HTMLElement) previousFocus.focus();
    };
  }, []);
  useEffect(() => {
    if (readOnly) return;
    const controller = new AbortController();
    setCatalogLoading(true); setCatalogError("");
    getSalesCreateCatalog(controller.signal).then(result => {
      if (controller.signal.aborted) return;
      if (!Array.isArray(result.san_pham)) throw new Error("Danh mục trả về không hợp lệ.");
      setCatalog(result);
    }).catch(cause => { if (!controller.signal.aborted) setCatalogError(cause instanceof Error ? cause.message : "Không tải được danh mục."); })
      .finally(() => { if (!controller.signal.aborted) setCatalogLoading(false); });
    return () => controller.abort();
  }, [retry, readOnly]);

  function close() { if (!savingRef.current) onClose(); }
  function selectProduct(value: string) {
    setProductId(value);
    const selected = catalog?.san_pham.find(item => item.ma === value);
    setPrice(selected ? String(selected.don_gia) : "");
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (readOnly || savingRef.current || saved) return;
    setError("");
    if (!product && !initial) { setError("Vui lòng chọn sản phẩm hợp lệ."); return; }
    if (!orderId.trim() || orderId.trim().length > 50) { setError("Mã đơn hàng phải có từ 1 đến 50 ký tự."); return; }
    const sale = parseSalesDate(orderDate);
    const delivery = deliveryDate.trim() ? parseSalesDate(deliveryDate) : null;
    if (!sale) { setError("Ngày bán phải hợp lệ, theo DD/MM/YYYY."); return; }
    if (deliveryDate.trim() && !delivery) { setError("Ngày giao phải hợp lệ, theo DD/MM/YYYY."); return; }
    if (delivery && delivery < sale) { setError("Ngày giao không được trước ngày bán."); return; }
    if (!calculation) { setError("Số lượng phải là số nguyên dương; đơn giá không âm, tối đa 2 chữ số thập phân."); return; }
    const input: PendingOrderInput = { ma_don_hang: orderId.trim(), ma_san_pham: productId,
      ngay_ban: sale, ngay_giao_hang: delivery, so_luong: Number(quantity), don_gia: price, trang_thai_don_hang: status };
    const inputs = [input];
    if (!initial) {
      for (const item of extra) {
        if (!catalog?.san_pham.some(p => p.ma === item.productId) || !calculateSalesAmount(item.price, item.quantity)) {
          setError("Kiểm tra sản phẩm, số lượng và đơn giá của tất cả các dòng."); return;
        }
        inputs.push({...input, ma_san_pham: item.productId, so_luong: Number(item.quantity), don_gia: item.price});
      }
      if (new Set(inputs.map(p => p.ma_san_pham)).size !== inputs.length) {
        setError("Không được lặp mã sản phẩm trong cùng đơn hàng."); return;
      }
    }
    savingRef.current = true; setSaving(true);
    let result: SalesCreateResult;
    try { result = initial ? await updateSalesData(initial.ma, input) : (await createSalesOrder(inputs))[0]; }
    catch (cause) {
      if (mountedRef.current) { setError(cause instanceof Error ? cause.message : "Không thể lưu đơn."); setSaving(false); }
      savingRef.current = false; return;
    }
    savingRef.current = false;
    if (mountedRef.current) { setSaving(false); setSaved(true); }
    try { await onSaved?.(result); }
    catch { if (mountedRef.current) setError("Đơn đã lưu. Vui lòng đóng và tải lại danh sách."); }
  }
  const title = readOnly ? "Thông tin đơn hàng" : initial ? "Chỉnh sửa đơn hàng" : "Thêm đơn hàng";
  return <dialog ref={dialogRef} className="bh-dialog" aria-labelledby={headingId} onCancel={event => { event.preventDefault(); close(); }}>
    <header className="bh-dialog-head">
      <div><h2 id={headingId}>{title}</h2><p>{readOnly ? `Mã ghi nhận: ${initial?.ma ?? ""}` : initial ? "Chỉ hiệu chỉnh đơn giá; các thông tin ảnh hưởng sản xuất tạm khóa." : "Nhập thông tin đơn hàng và các sản phẩm."}</p></div>
      <button type="button" className="bh-close" aria-label="Đóng" disabled={saving} onClick={close}><CloseOutlined /></button>
    </header>
    <form onSubmit={event => void submit(event)}>
      <div className="bh-dialog-body">
        {catalogLoading && <p className="bh-muted">Đang tải danh mục...</p>}
        {catalogError && <div className="bh-alert error" role="alert">{catalogError} <button type="button" className="bh-btn" onClick={() => setRetry(v => v + 1)}>Tải lại</button></div>}
        <fieldset className="bh-fieldset" disabled={readOnly || saving || saved || catalogLoading || (!readOnly && !catalog)}>
          <div className="bh-form-grid">
            <label className="bh-field"><span>Mã đơn hàng *</span><input value={orderId} maxLength={50} required readOnly={lockedFields} onChange={e => setOrderId(e.target.value)} /></label>
            <label className="bh-field"><span>Sản phẩm *</span><select value={productId} required disabled={lockedFields} onChange={e => selectProduct(e.target.value)}>
              <option value="">Chọn mã SP - tên SP</option>
              {!product && initial && <option value={initial.ma_san_pham}>{initial.ma_san_pham} - {initial.ten_san_pham}</option>}
              {catalog?.san_pham.map(item => <option key={item.ma} value={item.ma}>{item.ma} - {item.ten}</option>)}
            </select></label>
            <label className="bh-field"><span>Ngày bán *</span><input type="text" placeholder="dd/mm/yyyy" maxLength={10} required readOnly={lockedFields} value={orderDate} onChange={e => setOrderDate(e.target.value)} /></label>
            <label className="bh-field"><span>Ngày giao {status === "DA_GIAO_HANG" ? "thực tế" : "dự kiến"}</span><input type="text" placeholder="dd/mm/yyyy" maxLength={10} readOnly={lockedFields} value={deliveryDate} onChange={e => setDeliveryDate(e.target.value)} /></label>
            <label className="bh-field"><span>Số lượng *</span><input type="number" min={1} max={2147483647} step={1} required readOnly={lockedFields} value={quantity} onChange={e => setQuantity(e.target.value)} /></label>
            <label className="bh-field"><span>Đơn giá *</span><input type="text" inputMode="decimal" placeholder="85000" required value={price} onChange={e => { const value = e.target.value.replace(",", "."); if (/^\d{0,13}(?:\.\d{0,2})?$/.test(value)) setPrice(value); }} /><small>{product?.don_vi_tien_te || "VND"} {price ? `— ${formatSalesMoney(price)}` : ""}</small></label>
            <label className="bh-field"><span>Trạng thái đơn *</span><select value={status} disabled={lockedFields} onChange={e => setStatus(e.target.value as SalesOrderStatus)}><option value="CHO_GIAO_HANG">Chờ giao hàng</option><option value="DA_GIAO_HANG">Đã giao hàng</option></select></label>
            <label className="bh-field"><span>{readOnly ? "Tổng tiền đơn hàng" : "Thành tiền sản phẩm"}</span><input readOnly className="bh-total" value={formatSalesMoney(readOnly ? initial?.thanh_tien : calculation?.total)} /></label>
          </div>
          {!initial && !readOnly && <div>
            {extra.map((item, index) => <div key={index} className="bh-form-grid">
              <label className="bh-field"><span>Sản phẩm {index + 2} *</span><select required value={item.productId} onChange={e => {const id=e.target.value; setExtra(old => old.map((x,i) => i===index ? {...x, productId:id, price:String(catalog?.san_pham.find(p=>p.ma===id)?.don_gia ?? "")} : x));}}><option value="">Chọn sản phẩm</option>{catalog?.san_pham.map(p=><option key={p.ma} value={p.ma}>{p.ma} - {p.ten}</option>)}</select></label>
              <label className="bh-field"><span>Số lượng *</span><input type="number" min={1} max={2147483647} step={1} required value={item.quantity} onChange={e=>setExtra(old=>old.map((x,i)=>i===index?{...x,quantity:e.target.value}:x))}/></label>
              <label className="bh-field"><span>Đơn giá *</span><input required inputMode="decimal" value={item.price} onChange={e=>setExtra(old=>old.map((x,i)=>i===index?{...x,price:e.target.value.replace(",",".")}:x))}/></label>
              <button type="button" className="bh-btn" onClick={()=>setExtra(old=>old.filter((_,i)=>i!==index))}>Bỏ sản phẩm</button>
            </div>)}
            <button type="button" className="bh-btn" disabled={extra.length+1 >= (catalog?.san_pham.length ?? 0)} onClick={()=>setExtra(old=>[...old,{productId:"",quantity:"",price:""}])}>Thêm sản phẩm</button>
          </div>}
        </fieldset>
        {error && <div className="bh-alert error" role="alert">{error}</div>}
        {saved && <div className="bh-alert success" role="status">Đã lưu đơn hàng.</div>}
      </div>
      <footer className="bh-dialog-foot"><button type="button" className="bh-btn" disabled={saving} onClick={close}>{readOnly ? "Đóng" : "Hủy"}</button>
        {!readOnly && <button type="submit" className="bh-btn bh-primary" disabled={saving || saved || catalogLoading || !catalog}>{saving ? "Đang lưu..." : initial ? "Lưu thay đổi" : "Thêm đơn"}</button>}
      </footer>
    </form>
  </dialog>;
}
