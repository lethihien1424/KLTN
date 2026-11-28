import { useState } from 'react';
import { api } from '../../services/apiClient';
import { FormDrawer, LoadingState, ErrorState, useResource, formatNumber, formatDate } from '../../components/common/PurchaseUI';
type Line = { ma_nguyen_lieu: string; ten_nguyen_lieu: string; don_vi_do_luong: string; so_luong: string; ton_truoc: string; ton_sau: string };
type Issue = { id: string; ma_lo: string; ma_don_hang: string; ten_san_pham: string; ngay_xuat: string; chi_tiet: Line[] };
type Result = { total: number; items: Issue[]; schema_ready: boolean };
export default function HistoricalIssuesDrawer({ onClose }: { onClose: () => void }) {
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState('');
  const result = useResource(() => api<Result>(`/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=${offset}&limit=50&search=${encodeURIComponent(search)}`), [offset, search]);
  return <FormDrawer open title="Phiếu xuất lịch sử" onClose={onClose}>
    <p className="pm-help">Lịch sử kho mô phỏng đã hoàn tất. Phiếu chỉ xem, không thực hiện sản xuất hoặc xuất kho lại.</p>
    <input className="pm-input" aria-label="Tìm phiếu xuất lịch sử" placeholder="Mã lô, mã đơn hoặc sản phẩm" value={search} onChange={e => { setSearch(e.target.value); setOffset(0); }} />
    {result.loading ? <LoadingState /> : result.error ? <ErrorState message={result.error} retry={result.refetch} /> : <>
      <p>{result.data?.total ?? 0} phiếu xuất lịch sử</p>
      {!result.data?.items.length && <p>Chưa có dữ liệu phiếu xuất lịch sử.</p>}
      {result.data?.items.map(row => <section key={row.id}>
        <h3>{row.ma_lo} · {row.ma_don_hang}</h3>
        <p>{row.ten_san_pham} · {formatDate(row.ngay_xuat)}</p>
        <table className="pm-table"><thead><tr><th>Nguyên liệu</th><th>Thực xuất</th><th>Tồn trước</th><th>Tồn sau</th></tr></thead>
          <tbody>{row.chi_tiet.map(line => <tr key={line.ma_nguyen_lieu}><td>{line.ten_nguyen_lieu} ({line.ma_nguyen_lieu})</td>
            <td>{formatNumber(line.so_luong)} {line.don_vi_do_luong}</td><td>{formatNumber(line.ton_truoc)}</td><td>{formatNumber(line.ton_sau)}</td></tr>)}</tbody></table>
      </section>)}
      <div className="pm-actions"><button className="pm-btn" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>Trước</button>
        <span>Trang {Math.floor(offset / 50) + 1}</span>
        <button className="pm-btn" disabled={offset + 50 >= (result.data?.total ?? 0)} onClick={() => setOffset(offset + 50)}>Sau</button></div>
    </>}
  </FormDrawer>;
}
