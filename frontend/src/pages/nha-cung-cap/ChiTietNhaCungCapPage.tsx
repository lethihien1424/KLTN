import { useState } from 'react';
import { useAuth } from '../../auth/AuthContext';
import { api } from '../../services/apiClient';
import { listMappings, supplierPerformance } from '../../services/nhaCungCapService';
import { listOrders } from '../../services/donMuaService';
import type { SupplierDetail } from '../../services/purchaseTypes';
import DataTable from '../../components/common/DataTable';
import RecordHistoryButton from '../../components/common/RecordHistoryButton';
import { PageHeader, StatusTabs, StatusBadge, SummaryCard, LoadingState, ErrorState, useResource,
  formatNumber, formatMoney, formatDate } from '../../components/common/PurchaseUI';
import './suppliers.css';

const time = (value: string) => new Date(value).toLocaleString('vi-VN');
export default function ChiTietNhaCungCapPage({ id }: { id: string }) {
  const { can } = useAuth();
  const [tab, setTab] = useState('info');
  const resource = useResource(() => api<SupplierDetail>(`/nha-cung-cap/${encodeURIComponent(id)}`), [id]);
  const supplies = useResource(() => tab === 'supplies' && can('NGUYEN_LIEU_NCC_VIEW') ? listMappings(id) : Promise.resolve([]), [id, tab, can('NGUYEN_LIEU_NCC_VIEW')]);
  const orders = useResource(() => tab === 'orders' && can('DON_MUA_VIEW') ? listOrders({ ma_ncc: id }) : Promise.resolve([]), [id, tab, can('DON_MUA_VIEW')]);
  const performance = useResource(() => tab === 'performance' && can('NHA_CUNG_CAP_PERFORMANCE_VIEW') ? supplierPerformance() : Promise.resolve([]), [tab, can('NHA_CUNG_CAP_PERFORMANCE_VIEW')]);
  const data = resource.data;
  const metrics = performance.data?.find(r => r.ma_ncc === id);
  if (resource.loading) return <LoadingState />;
  if (resource.error || !data) return <ErrorState message={resource.error} retry={resource.refetch} />;
  const last = data.lan_ngung_gan_nhat;
  return <>
    <PageHeader title={data.ten_ncc} description={`Nhà cung cấp ${id}`} actions={<>
      <RecordHistoryButton entity="nha-cung-cap" code={id} /><a className="pm-btn" href="#/nha-cung-cap">← Danh sách</a>
    </>} />
    <StatusTabs value={tab} onChange={setTab} options={[
      ['info', 'Thông tin chung'],
      ...(can('NGUYEN_LIEU_NCC_VIEW') ? [['supplies', 'Nguyên liệu cung cấp'] as [string, string]] : []),
      ...(can('DON_MUA_VIEW') ? [['orders', 'Đơn mua liên quan'] as [string, string]] : []),
      ['history', 'Lịch sử trạng thái'],
      ...(can('NHA_CUNG_CAP_PERFORMANCE_VIEW') ? [['performance', 'Hiệu suất'] as [string, string]] : []),
    ]} />
    {tab === 'info' && <section className="pm-panel">
      <dl className="supplier-general">
        <div><dt>Mã NCC</dt><dd>{id}</dd></div><div><dt>Trạng thái</dt><dd><StatusBadge status={data.trang_thai} /></dd></div>
        <div><dt>Tên nhà cung cấp</dt><dd>{data.ten_ncc}</dd></div><div><dt>Mã số thuế</dt><dd>{data.ma_so_thue || '—'}</dd></div>
        <div><dt>Người liên hệ</dt><dd>{data.nguoi_lien_he || '—'}</dd></div><div><dt>Số điện thoại</dt><dd>{data.so_dien_thoai || '—'}</dd></div>
        <div><dt>Email</dt><dd>{data.email || '—'}</dd></div><div><dt>Địa chỉ</dt><dd>{data.dia_chi || '—'}</dd></div>
        <div className="supplier-form-wide"><dt>Ghi chú</dt><dd>{data.ghi_chu || '—'}</dd></div>
      </dl>
      {last ? <>
        <h3>{data.trang_thai === 'NGUNG_HOAT_DONG' ? 'Lần ngừng hoạt động gần nhất' : 'Lịch sử ngừng hoạt động gần nhất'}</h3>
        <dl className="supplier-general">
          <div><dt>Lý do ngừng hoạt động</dt><dd>{last.ly_do || 'Chưa có thông tin'}{last.ghi_chu && <div>{last.ghi_chu}</div>}</dd></div>
          <div><dt>Thời gian ngừng hoạt động</dt><dd>{time(last.thoi_gian)}</dd></div>
          <div><dt>Người thực hiện</dt><dd>{last.nguoi_thuc_hien || last.ma_nguoi_dung || 'Chưa có thông tin'}</dd></div>
        </dl>
      </> : data.trang_thai === 'NGUNG_HOAT_DONG' && <p className="pm-help">Chưa có lý do và thời gian ngừng hoạt động được ghi nhận trong nhật ký của nhà cung cấp này.</p>}
      <p className="pm-help">Đổi trạng thái tại danh sách nhà cung cấp. Đơn đã có vẫn có thể duyệt và nhận tiếp sau khi NCC ngừng hoạt động.</p>
    </section>}
    {tab === 'supplies' && (supplies.loading ? <LoadingState /> : supplies.error ? <ErrorState message={supplies.error} retry={supplies.refetch} /> :
      <section className="pm-panel"><h3>Nguyên liệu cung cấp</h3><p className="pm-help">Giá tham khảo và thời gian giao lấy từ liên kết cung ứng hiện có.</p>
        <DataTable rows={supplies.data ?? []} rowKey={r => r.ma_nguyen_lieu_ncc} columns={[
          { key: 'id', label: 'Mã nguyên liệu', render: r => r.ma_nguyen_lieu },
          { key: 'name', label: 'Tên nguyên liệu', render: r => r.ten_nguyen_lieu },
          { key: 'unit', label: 'Đơn vị', render: r => r.don_vi_do_luong },
          { key: 'price', label: 'Giá mua tham khảo', render: r => `${formatMoney(r.don_gia_nguyen_lieu)}/${r.don_vi_do_luong.toLowerCase() === 'g' ? 'kg' : r.don_vi_do_luong}` },
          { key: 'lead', label: 'Thời gian giao', render: r => `${r.lead_time_ngay} ngày` },
        ]} />
      </section>)}
    {tab === 'orders' && (orders.loading ? <LoadingState /> : orders.error ? <ErrorState message={orders.error} retry={orders.refetch} /> :
      <section className="pm-panel"><h3>Đơn mua liên quan</h3><DataTable rows={orders.data ?? []} rowKey={r => r.ma_don_mua} columns={[
        { key: 'id', label: 'Mã đơn', render: r => <a className="pm-link" href={`#/don-mua/${encodeURIComponent(r.ma_don_mua)}`}>{r.ma_don_mua}</a> },
        { key: 'placed', label: 'Ngày đặt', render: r => formatDate(r.ngay_dat_hang) },
        { key: 'expected', label: 'Dự kiến giao', render: r => formatDate(r.ngay_du_kien_giao) },
        { key: 'value', label: 'Tổng tiền', render: r => formatMoney(r.tong_tien) },
        { key: 'status', label: 'Trạng thái', render: r => <StatusBadge status={r.trang_thai} /> },
      ]} /></section>)}
    {tab === 'history' && <section className="pm-panel"><h3>Lịch sử trạng thái</h3>
      <p className="pm-help">Tên lý do được lưu tại thời điểm xác nhận; đổi tên hoặc ngừng sử dụng lý do không thay đổi lịch sử này.</p>
      <DataTable rows={data.lich_su_trang_thai ?? []} rowKey={r => r.ma_nhat_ky} columns={[
        { key: 'time', label: 'Thời gian', render: r => time(r.thoi_gian) },
        { key: 'before', label: 'Trạng thái trước', render: r => r.trang_thai_cu ? <StatusBadge status={r.trang_thai_cu} /> : '—' },
        { key: 'after', label: 'Trạng thái sau', render: r => <StatusBadge status={r.trang_thai_moi} /> },
        { key: 'reason', label: 'Lý do', render: r => r.ly_do || (r.trang_thai_moi === 'DANG_HOAT_DONG' ? 'Kích hoạt lại' : '—') },
        { key: 'actor', label: 'Người thực hiện', render: r => r.nguoi_thuc_hien || r.ma_nguoi_dung || '—' },
        { key: 'note', label: 'Ghi chú', render: r => r.ghi_chu || '—' },
      ]} />
    </section>}
    {tab === 'performance' && (performance.loading ? <LoadingState /> : performance.error ? <ErrorState message={performance.error} retry={performance.refetch} /> : <>
      <div className="pm-cards"><SummaryCard label="Điểm NCC" value={formatNumber(metrics?.diem_ncc)} />
        <SummaryCard label="Giao đúng hạn" value={metrics?.ty_le_giao_dung_han_thuc_te == null ? 'Chưa có dữ liệu' : `${formatNumber(metrics.ty_le_giao_dung_han_thuc_te)}%`} />
        <SummaryCard label="Giao đủ" value={metrics?.ty_le_giao_du_thuc_te == null ? 'Chưa có dữ liệu' : `${formatNumber(metrics.ty_le_giao_du_thuc_te)}%`} /></div>
      <a className="pm-btn" href="#/hieu-suat">So sánh hiệu suất nhà cung cấp →</a>
    </>)}
  </>;
}
