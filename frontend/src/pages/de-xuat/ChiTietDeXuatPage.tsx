//D:\KLTN\KLTN\frontend\src\pages\de-xuat\ChiTietDeXuatPage.tsx
import RecordHistoryButton from "../../components/common/RecordHistoryButton";
import { useEffect, useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import DataTable from "../../components/common/DataTable";
import ReviewDialog from "../../components/common/ReviewDialog";
import ReasonConfirmDialog from "../../components/common/ReasonConfirmDialog";
import type { ReasonSelection } from "../../services/reasonService";
import {
  PageHeader,
  SummaryCard,
  StatusBadge,
  ConfirmDialog,
  Field,
  LoadingState,
  ErrorState,
  Feedback,
  useResource,
  useMutation,
  formatDate,
  formatNumber,
  formatMoney,
  number,
  today,
} from "../../components/common/PurchaseUI";
import {
  getProposal,
  reviewProposal,
  generateOrders,
  resubmitRejectedProposal,
  adjustApprovedProposal,
} from "../../services/deXuatService";
import { confirmationAction, supplyStatusText, withSavedConfirmation } from "../../services/supplyStatus";
import SupplyConfirmationAction from "../goi-y/SupplyConfirmationAction";
import SupplyConfirmationDrawer from "../goi-y/SupplyConfirmationDrawer";
import SupplyConfirmationNotice from "../goi-y/SupplyConfirmationNotice";
import type { Order } from "../../services/purchaseTypes";
export default function ChiTietDeXuatPage({ id }: { id: string }) {
  const { can } = useAuth();
  const resource = useResource(() => getProposal(id), [id]);
  const mutation = useMutation();
  const [review, setReview] = useState<"approve" | "reject" | null>(null);
  const [generate, setGenerate] = useState(false);
  const [delivery, setDelivery] = useState(today());
  const [created, setCreated] = useState<Order[]>([]);
  const [confirmationLine, setConfirmationLine] = useState("");
  const [clock, setClock] = useState(Date.now());
  const [reopen, setReopen] = useState(false);
  const [reopenLines, setReopenLines] = useState<{ma_nguyen_lieu:string;ma_ncc:string;so_luong_de_xuat_kg:string}[]>([]);
  useEffect(() => {
    const tick = setInterval(() => setClock(Date.now()), 1000);
    const refresh = setInterval(resource.refetch, 30000);
    window.addEventListener("focus", resource.refetch);
    return () => { clearInterval(tick); clearInterval(refresh); window.removeEventListener("focus", resource.refetch); };
  }, [id]);
  const proposal = resource.data;
  if (resource.loading && !proposal) return <LoadingState />;
  if (!proposal)
    return (
      <ErrorState
        message={resource.error || "Không tìm thấy đề xuất."}
        retry={resource.refetch}
      />
    );
  const pending = proposal.trang_thai === "CHO_DUYET";
  const rejected = proposal.trang_thai === "TU_CHOI";
  const confirmationRow = proposal.chi_tiet.find(row => row.ma_chi_tiet === confirmationLine);
  const actionFor = (row: typeof proposal.chi_tiet[number]) => row.kiem_tra_cung_ung
    ? confirmationAction(row.kiem_tra_cung_ung, row.so_luong_de_xuat_kg, proposal.ma_lich_su_du_bao ?? "", clock) : null;
  const unresolved = proposal.chi_tiet.filter(row => !actionFor(row)?.view);
  const submitReview = (reason?: ReasonSelection) => void mutation.run(async () => {
    if (!pending || !can(reason === undefined ? "DE_XUAT_NHAP_HANG_APPROVE" : "DE_XUAT_NHAP_HANG_REJECT"))
      throw new Error("Không thể duyệt/từ chối đề xuất trong trạng thái hiện tại.");
    const value = await reviewProposal(id, reason);
    resource.setData(value);
    setReview(null);
  });
  return (
    <>
      <PageHeader
        title={proposal.ma_de_xuat}
        description="Chi tiết đề xuất nhập hàng và tiến trình phê duyệt."
        actions={
          <>
            <RecordHistoryButton entity="de-xuat-nhap-hang" code={proposal.ma_de_xuat} />
            <a className="pm-btn" href="#/de-xuat">
              ← Danh sách
            </a>
            {pending && can("DE_XUAT_NHAP_HANG_APPROVE") && (
              <button
                className="pm-btn primary"
                onClick={() => {
                  mutation.setError("");
                  setReview("approve");
                }}
              >
                Duyệt đề xuất
              </button>
            )}
            {pending && can("DE_XUAT_NHAP_HANG_REJECT") && (
              <button
                className="pm-btn danger"
                onClick={() => {
                  mutation.setError("");
                  setReview("reject");
                }}
              >
                Từ chối
              </button>
            )}
            {rejected && can("DE_XUAT_NHAP_HANG_CREATE") && !proposal.don_mua?.length && (
              <button className="pm-btn primary" onClick={() => {
                setReopenLines(proposal.chi_tiet.map(r => ({ma_nguyen_lieu:r.ma_nguyen_lieu,ma_ncc:r.ma_ncc,so_luong_de_xuat_kg:String(r.so_luong_de_xuat_kg)})));
                setReopen(true); mutation.setError("");
              }}>Mở lại đề xuất</button>
            )}
            {proposal.trang_thai === "DA_DUYET" && !proposal.don_mua?.length && !created.length && can("DON_MUA_CREATE") && (
              <button
                className="pm-btn primary"
                onClick={() => {
                  mutation.setError("");
                  setGenerate(true);
                }}
              >
                Tạo đơn mua
              </button>
            )}
            {proposal.trang_thai === "DA_DUYET" && !proposal.don_mua?.length && !created.length && can("DE_XUAT_NHAP_HANG_CREATE") && <button className="pm-btn" onClick={() => { setReopenLines(proposal.chi_tiet.map(r=>({ma_nguyen_lieu:r.ma_nguyen_lieu,ma_ncc:r.ma_ncc,so_luong_de_xuat_kg:String(r.so_luong_de_xuat_kg)}))); setReopen(true); }}>Điều chỉnh số lượng</button>}
          </>
        }
      />
      {resource.error && <ErrorState message={resource.error} retry={resource.refetch} />}
      <Feedback
        error={review || generate ? "" : mutation.error}
        success={mutation.success}
      />
      {reopen && (rejected || proposal.trang_thai === "DA_DUYET") && <section className="pm-panel" aria-label={rejected ? "Mở lại đề xuất" : "Điều chỉnh số lượng"}>
        <h2>{rejected ? "Mở lại đề xuất" : "Điều chỉnh số lượng"} {proposal.ma_de_xuat}</h2>
        <p>Kiểm tra nhu cầu và xác nhận cung ứng. Chỉ gửi mới chuyển về Chờ duyệt.</p>
        {reopenLines.map((line,i) => <div className="pm-info" key={i}>
          <Field label="Nguyên liệu"><select value={line.ma_nguyen_lieu} onChange={e=>setReopenLines(rows=>rows.map((r,j)=>j===i?{...r,ma_nguyen_lieu:e.target.value}:r))}>{proposal.chi_tiet.map(r=><option key={r.ma_nguyen_lieu} value={r.ma_nguyen_lieu}>{r.ten_nguyen_lieu} ({r.ma_nguyen_lieu})</option>)}</select></Field>
          <Field label="NCC"><select value={line.ma_ncc} onChange={e=>setReopenLines(rows=>rows.map((r,j)=>j===i?{...r,ma_ncc:e.target.value}:r))}>{proposal.chi_tiet.filter(r=>r.ma_nguyen_lieu===line.ma_nguyen_lieu).map(r=><option key={r.ma_ncc} value={r.ma_ncc}>{r.ten_ncc}</option>)}</select></Field>
          <Field label="Số lượng kg"><input type="number" min="0.01" step="0.01" value={line.so_luong_de_xuat_kg} onChange={e=>setReopenLines(rows=>rows.map((r,j)=>j===i?{...r,so_luong_de_xuat_kg:e.target.value}:r))}/></Field>
          <p className="pm-small">Đã duyệt: {formatNumber(proposal.chi_tiet.find(r=>r.ma_nguyen_lieu===line.ma_nguyen_lieu)?.so_luong_de_xuat_kg ?? 0)} kg · Tối đa theo nhu cầu hiện tại, bỏ qua đề xuất này: {formatNumber(proposal.chi_tiet.find(r=>r.ma_nguyen_lieu===line.ma_nguyen_lieu)?.so_luong_toi_da_hien_tai_kg ?? 0)} kg</p>
          <button className="pm-link" type="button" onClick={()=>setReopenLines(rows=>rows.filter((_,j)=>j!==i))}>Bỏ dòng</button>
        </div>)}
        <div className="pm-actions"><button className="pm-btn" onClick={()=>setReopen(false)}>Đóng</button><button className="pm-btn primary" disabled={mutation.busy || !reopenLines.length} onClick={()=>void mutation.run(async()=>{
          if (!can("DE_XUAT_NHAP_HANG_CREATE") || proposal.trang_thai !== (rejected ? "TU_CHOI" : "DA_DUYET")) throw new Error("Đề xuất đã đổi trạng thái; hãy tải lại trước khi gửi.");
          const updated=rejected ? await resubmitRejectedProposal(id,{chi_tiet:reopenLines}) : await adjustApprovedProposal(id,{chi_tiet:reopenLines}); resource.setData(updated); setReopen(false);
        },"Đề xuất đã chuyển về Chờ duyệt.")}>{rejected ? "Gửi duyệt lại" : "Gửi điều chỉnh duyệt lại"}</button></div>
        <Feedback error={mutation.error} success=""/>
      </section>}
      <div className="pm-cards">
        <SummaryCard
          label="Trạng thái"
          value={<StatusBadge status={proposal.trang_thai} />}
        />
        <SummaryCard label="Số nguyên liệu" value={proposal.chi_tiet.length} />
        <SummaryCard
          label="Tổng lượng (kg)"
          value={formatNumber(
            proposal.chi_tiet.reduce(
              (s, r) => s + number(r.so_luong_de_xuat_kg),
              0,
            ),
          )}
        />
        <SummaryCard
          label="Giá trị dự kiến"
          value={formatMoney(
            proposal.chi_tiet.reduce(
              (s, r) =>
                s + number(r.so_luong_de_xuat_kg) * number(r.don_gia_du_kien),
              0,
            ),
          )}
        />
      </div>
      <section className="pm-panel">
        <h2>Thông tin đề xuất</h2>
        {proposal.ma_lich_su_du_bao && <p>Lần dự báo: <a href={`#/nhu-cau?forecast=${encodeURIComponent(proposal.ma_lich_su_du_bao)}`}>{proposal.ma_lich_su_du_bao}</a></p>}
        {pending && <div role="status">
          {unresolved.length ? <><p>Cần xử lý xác nhận cho các dòng sau:</p><ul>{unresolved.map(row => <li key={row.ma_chi_tiet}>
            <SupplyConfirmationNotice material={row.ten_nguyen_lieu} supplier={row.ten_ncc}
              reason={actionFor(row)?.reason || (row.kiem_tra_cung_ung ? "Chưa có xác nhận cung ứng." : "Chưa có kết quả kiểm tra cung ứng hiện tại.")} />
          </li>)}</ul></> : <p>Tất cả nguyên liệu đã có xác nhận đủ lượng và còn hiệu lực cho đề xuất này.</p>}
        </div>}
        <dl className="pm-info">
          <div>
            <dt>Ngày tạo</dt>
            <dd>{formatDate(proposal.ngay_tao_de_xuat)}</dd>
          </div>
          <div>
            <dt>Người tạo</dt>
            <dd>{proposal.nguoi_tao ?? "—"}</dd>
          </div>
          <div>
            <dt>{proposal.trang_thai === "TU_CHOI" ? "Người từ chối" : "Người duyệt"}</dt>
            <dd>{proposal.nguoi_duyet ?? "—"}</dd>
          </div>
          <div>
            <dt>{proposal.trang_thai === "TU_CHOI" ? "Thời gian từ chối" : "Thời gian duyệt"}</dt>
            <dd>{formatDate(proposal.thoi_gian_duyet)}</dd>
          </div>
        </dl>
        <p>Ghi chú: {proposal.ghi_chu || "—"}</p>
        {proposal.ly_do_tu_choi && (
          <div className="pm-error">
            <p>Lý do từ chối: {proposal.ly_do_tu_choi}</p>
            {proposal.ghi_chu_tu_choi && <p>Ghi chú: {proposal.ghi_chu_tu_choi}</p>}
          </div>
        )}
      </section>
      <section className="pm-panel">
        <h2>Nguyên liệu đề xuất</h2>
        <DataTable
          rows={proposal.chi_tiet}
          rowKey={(r) => r.ma_chi_tiet}
          columns={[
            {
              key: "material",
              label: "Nguyên liệu",
              render: (r) => (
                <>
                  {r.ten_nguyen_lieu}
                  <div className="pm-small">{r.ma_nguyen_lieu}</div>
                </>
              ),
            },
            {
              key: "supplier",
              label: "Nhà cung cấp",
              render: (r) => <>{r.ten_ncc}
                {pending && r.kiem_tra_cung_ung && <SupplyConfirmationAction material={r.ten_nguyen_lieu} supplier={r.kiem_tra_cung_ung} qty={r.so_luong_de_xuat_kg}
                  forecast={proposal.ma_lich_su_du_bao ?? ""} canConfirm={can("goi_y_nha_cung_cap:XAC_NHAN")} onOpen={() => setConfirmationLine(r.ma_chi_tiet)} />}
              </>,
            },
            {
              key: "supply",
              label: "Xác nhận cung ứng",
              render: (r) => <>
                {pending ? <div>Hiện tại: {actionFor(r)?.view ? "Đủ lượng và còn hiệu lực" : actionFor(r)?.reason || (r.kiem_tra_cung_ung ? "Chưa xác nhận" : "Chưa có kết quả kiểm tra")}</div> : <div>Kiểm tra xác nhận cung ứng khi gửi duyệt lại.</div>}
                <div className="pm-small">Lúc lưu: {r.trang_thai_cung_ung ? supplyStatusText(r.trang_thai_cung_ung) : "Chưa có dữ liệu xác nhận đã lưu"}</div>
                {r.kiem_tra_cung_ung && <div className="pm-small">Kiểm tra lúc {new Date(r.kiem_tra_cung_ung.kiem_tra_luc).toLocaleString("vi-VN")}</div>}
              </>,
            },
            {
              key: "qty",
              label: "SL đề xuất (kg)",
              numeric: true,
              render: (r) => formatNumber(r.so_luong_de_xuat_kg),
            },
            {
              key: "price",
              label: "Đơn giá dự kiến",
              numeric: true,
              render: (r) => formatMoney(r.don_gia_du_kien),
            },
            {
              key: "total",
              label: "Thành tiền",
              numeric: true,
              render: (r) =>
                formatMoney(
                  number(r.so_luong_de_xuat_kg) * number(r.don_gia_du_kien),
                ),
            },
          ]}
        />
      </section>
      {(created.length > 0 || !!proposal.don_mua?.length) && (
        <section className="pm-panel">
          <h2>Đơn mua đã tạo</h2>
          <div className="pm-actions">
            {(created.length ? created : proposal.don_mua ?? []).map((order) =>
              can("DON_MUA_VIEW") ? (
                <a
                  key={order.ma_don_mua}
                  className="pm-btn"
                  href={`#/don-mua/${order.ma_don_mua}`}
                >
                  {order.ma_don_mua} · {order.trang_thai} →
                </a>
              ) : (
                <span key={order.ma_don_mua}>{order.ma_don_mua}</span>
              ),
            )}
          </div>
        </section>
      )}
      {confirmationRow?.kiem_tra_cung_ung && <SupplyConfirmationDrawer key={confirmationRow.ma_chi_tiet}
        supplier={confirmationRow.kiem_tra_cung_ung} material={confirmationRow.ten_nguyen_lieu}
        qty={confirmationRow.so_luong_de_xuat_kg} forecast={proposal.ma_lich_su_du_bao ?? ""} proposal={proposal.ma_de_xuat}
        onClose={() => { setConfirmationLine(""); resource.refetch(); }} onSaved={evidence => {
          resource.setData(current => current ? { ...current, chi_tiet: current.chi_tiet.map(row =>
            row.ma_chi_tiet === confirmationRow.ma_chi_tiet && row.kiem_tra_cung_ung ? { ...row,
              kiem_tra_cung_ung: withSavedConfirmation(row.kiem_tra_cung_ung, evidence, row.so_luong_de_xuat_kg) } : row) } : current);
          setConfirmationLine(""); resource.refetch();
        }} />}
      <ReviewDialog
        action={review === "approve" ? "approve" : null}
        title={`đề xuất ${proposal.ma_de_xuat}`}
        onClose={() => setReview(null)}
        busy={mutation.busy}
        error={mutation.error}
        onConfirm={() => submitReview()}
      />
      <ReasonConfirmDialog open={review === "reject"} title="Từ chối đề xuất nhập hàng"
        functionCode="TU_CHOI_DE_XUAT_NHAP_HANG" reasonLabel="Lý do từ chối *" confirmLabel="Xác nhận từ chối"
        emptyMessage="Chưa có lý do đang sử dụng thuộc nhóm Từ chối đề xuất nhập hàng. Vui lòng bổ sung tại Cấu hình → Quản lý lý do và chọn nhóm Từ chối đề xuất nhập hàng."
        busy={mutation.busy} onClose={() => setReview(null)} onConfirm={submitReview}>
        <p>Chọn lý do từ chối đề xuất {proposal.ma_de_xuat}. Lý do và ghi chú được lưu vào lịch sử đề xuất.</p>
        <Feedback error={mutation.error} success="" />
      </ReasonConfirmDialog>
      <ConfirmDialog
        open={generate}
        title="Tạo đơn mua từ đề xuất"
        onClose={() => setGenerate(false)}
        busy={mutation.busy}
        confirmLabel="Tạo đơn mua"
        onConfirm={() =>
          void mutation.run(async () => {
            if (!can("DON_MUA_CREATE") || proposal.trang_thai !== "DA_DUYET")
              throw new Error("Đề xuất phải được duyệt trước khi tạo đơn mua.");
            if (!delivery || delivery < today())
              throw new Error(
                "Ngày dự kiến giao không được trước ngày hiện tại.",
              );
            const result = await generateOrders(id, delivery);
            setCreated(result.don_mua);
            setGenerate(false);
          }, "Đã tạo đơn mua chờ duyệt.")
        }
      >
        <p>
          Hệ thống tách đơn theo nhà cung cấp. Mỗi đơn sẽ cần được duyệt trước
          khi nhận hàng.
        </p>
        <Field label="Ngày dự kiến giao *">
          <input
            required
            type="date"
            min={today()}
            value={delivery}
            onChange={(e) => setDelivery(e.target.value)}
          />
        </Field>
        <Feedback error={mutation.error} success="" />
      </ConfirmDialog>
    </>
  );
}
