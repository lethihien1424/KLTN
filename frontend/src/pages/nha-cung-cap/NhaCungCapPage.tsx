import { useMemo, useRef, useState } from 'react';
import { useAuth } from '../../auth/AuthContext';
import ActionIconButton from '../../components/common/ActionIconButton';
import DataTable from '../../components/common/DataTable';
import ReasonConfirmDialog from '../../components/common/ReasonConfirmDialog';
import { PageHeader, SummaryCard, StatusBadge, SearchInput, FilterSelect, FormDrawer, Field, ConfirmDialog,
  LoadingState, ErrorState, Feedback, useResource, useMutation } from '../../components/common/PurchaseUI';
import { navigate } from '../../routes/navigation';
import { listSuppliers, saveSupplier, changeSupplierStatus, type SupplierInput } from '../../services/nhaCungCapService';
import type { Supplier } from '../../services/purchaseTypes';
import './suppliers.css';
import { downloadSupplierTemplate, exportSuppliers, readSupplierExcel, type SupplierExcelRow } from '../../services/supplierExcel';

const blank = (): SupplierInput => ({ ten_ncc: '', ma_so_thue: '', nguoi_lien_he: '', so_dien_thoai: '', email: '', dia_chi: '', ghi_chu: '' });
export default function NhaCungCapPage() {
  const { can } = useAuth();
  const resource = useResource(listSuppliers);
  const mutation = useMutation();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Supplier | null>(null);
  const [form, setForm] = useState<SupplierInput>(blank);
  const [confirm, setConfirm] = useState<Supplier | null>(null);
  const excelInput = useRef<HTMLInputElement>(null);
  const rows = useMemo(() => (resource.data ?? []).filter(r => (!status || r.trang_thai === status) &&
    ([r.ma_ncc, r.ten_ncc, r.so_dien_thoai].some(v => v?.toLowerCase().includes(search.trim().toLowerCase())) ||
      Boolean(r.ma_so_thue?.includes(search.trim().replace(/-/g, ''))))), [resource.data, status, search]);
  const edit = (row?: Supplier) => {
    setEditing(row ?? null);
    const values = blank();
    for (const key of Object.keys(values) as (keyof SupplierInput)[]) values[key] = row?.[key] ?? '';
    setForm(values); mutation.setError(''); setOpen(true);
  };
  const update = (key: keyof SupplierInput, value: string) => setForm(f => ({ ...f, [key]: value }));
  const changeStatus = (reason?: { ly_do_id: string; ghi_chu: string | null }) => void mutation.run(async () => {
    if (!confirm || !can('NHA_CUNG_CAP_CONFIRM')) throw new Error('Bạn chưa có quyền đổi trạng thái.');
    await changeSupplierStatus(confirm.ma_ncc, confirm.trang_thai === 'DANG_HOAT_DONG' ? 'NGUNG_HOAT_DONG' : 'DANG_HOAT_DONG', reason, confirm.trang_thai);
    setConfirm(null); resource.refetch();
  });
  const runExcel = (action: string, task: () => Promise<void>) => void mutation.run(async () => {
    if (!can(action)) throw new Error('Bạn chưa được cấp quyền thao tác Excel này.');
    await task();
  });
  const importExcel = (file: File) => runExcel('IMPORT_NHA_CUNG_CAP', async () => {
    const entries = await readSupplierExcel(file);
    const current = new Map((await listSuppliers()).map(row => [row.ma_ncc, row]));
    const errors: string[] = [];
    const results: string[] = [];
    for (const entry of entries) {
      const existing = current.get(entry.ma_ncc);
      if (!existing) { errors.push(`Dòng ${entry.row}, cột Mã NCC: không tìm thấy ${entry.ma_ncc}; không tạo NCC mới.`); continue; }
      const patch: Partial<SupplierExcelRow> = {};
      for (const key of ['ten_ncc','ma_so_thue','nguoi_lien_he','so_dien_thoai','dia_chi'] as const) {
        if (entry[key] !== '') patch[key] = entry[key];
      }
      if (!Object.keys(patch).length) { results.push(`${entry.ma_ncc}: không có ô nào để cập nhật.`); continue; }
      try {
        await saveSupplier({
          ten_ncc: patch.ten_ncc || existing.ten_ncc,
          ma_so_thue: patch.ma_so_thue ?? existing.ma_so_thue ?? null,
          nguoi_lien_he: patch.nguoi_lien_he ?? existing.nguoi_lien_he ?? null,
          so_dien_thoai: patch.so_dien_thoai ?? existing.so_dien_thoai ?? null,
          email: existing.email ?? null,
          dia_chi: patch.dia_chi ?? existing.dia_chi ?? null,
          ghi_chu: existing.ghi_chu ?? null,
        }, existing.ma_ncc);
        results.push(`${existing.ma_ncc}: đã cập nhật ${Object.keys(patch).join(', ')}.`);
      } catch (error) { errors.push(`Dòng ${entry.row}, cột ${error instanceof Error && error.message.includes('mã số thuế') ? 'Mã số thuế' : 'Dữ liệu'}: ${error instanceof Error ? error.message : 'Không cập nhật được.'}`); }
    }
    resource.refetch();
    setExcelReport([...results, ...errors].join('\n') || 'Không có dòng dữ liệu để nhập.');
    if (errors.length) throw new Error(`${results.length} dòng xử lý; ${errors.length} dòng lỗi. Xem kết quả chi tiết bên dưới.`);
    mutation.setSuccess(`Đã xử lý ${results.length} dòng Excel.`);
  });
  const [excelReport, setExcelReport] = useState('');
  return <>
    <PageHeader title="Nhà cung cấp" description="Thông tin đối tác và liên hệ cung ứng."
      actions={<>{can('IMPORT_NHA_CUNG_CAP') && <>
        <button className="pm-btn" disabled={mutation.busy} onClick={() => runExcel('IMPORT_NHA_CUNG_CAP', downloadSupplierTemplate)}>Tải template</button>
        <button className="pm-btn" disabled={mutation.busy || resource.loading} onClick={() => excelInput.current?.click()}>Nhập Excel</button>
        <input ref={excelInput} type="file" accept=".xlsx" hidden onChange={event => { const file=event.target.files?.[0]; event.target.value=''; if(file) importExcel(file); }} />
      </>}
        {can('NHA_CUNG_CAP_EXPORT') && <button className="pm-btn" disabled={mutation.busy || resource.loading || !rows.length} onClick={() => runExcel('NHA_CUNG_CAP_EXPORT', async () => { await exportSuppliers(rows); mutation.setSuccess(`Đã xuất ${rows.length} nhà cung cấp.`); })}>Xuất Excel</button>}
        {can('NHA_CUNG_CAP_PERFORMANCE_VIEW') && <a className="pm-btn" href="#/hieu-suat">Xem hiệu suất</a>}
        {can('NHA_CUNG_CAP_CREATE') && <button className="pm-btn primary" onClick={() => edit()}>+ Thêm nhà cung cấp</button>}</>} />
    <div className="pm-cards">
      <SummaryCard label="Tổng nhà cung cấp" value={resource.data?.length ?? '—'} />
      <SummaryCard label="Đang hoạt động" value={resource.data?.filter(r => r.trang_thai === 'DANG_HOAT_DONG').length ?? '—'} />
      <SummaryCard label="Ngừng hoạt động" value={resource.data?.filter(r => r.trang_thai === 'NGUNG_HOAT_DONG').length ?? '—'} />
    </div>
    <Feedback error={open || confirm ? '' : mutation.error} success={mutation.success} />
    {excelReport && <pre className="pm-help supplier-excel-report" role="status">{excelReport}</pre>}
    <section className="pm-panel">
      <div className="pm-toolbar">
        <SearchInput value={search} onChange={setSearch} placeholder="Tìm mã, tên, mã số thuế hoặc số điện thoại" />
        <FilterSelect label="Trạng thái" value={status} onChange={setStatus} options={[
          { value: '', label: 'Tất cả' }, { value: 'DANG_HOAT_DONG', label: 'Đang hoạt động' }, { value: 'NGUNG_HOAT_DONG', label: 'Ngừng hoạt động' }]} />
      </div>
      {resource.loading ? <LoadingState /> : resource.error ? <ErrorState message={resource.error} retry={resource.refetch} /> :
        <DataTable rows={rows} rowKey={r => r.ma_ncc} columns={[
          { key: 'id', label: 'Mã NCC', render: r => <a className="supplier-detail-link" href={`#/nha-cung-cap/${encodeURIComponent(r.ma_ncc)}`}>{r.ma_ncc}</a> },
          { key: 'name', label: 'Tên nhà cung cấp', render: r => <a className="supplier-detail-link" href={`#/nha-cung-cap/${encodeURIComponent(r.ma_ncc)}`}>{r.ten_ncc}</a> },
          { key: 'tax', label: 'Mã số thuế', render: r => r.ma_so_thue || '—' },
          { key: 'contact', label: 'Người liên hệ', render: r => r.nguoi_lien_he || '—' },
          { key: 'phone', label: 'Số điện thoại', render: r => r.so_dien_thoai || '—' },
          { key: 'address', label: 'Địa chỉ', render: r => <span className="supplier-address">{r.dia_chi || '—'}</span> },
          { key: 'status', label: 'Trạng thái', render: r => <StatusBadge status={r.trang_thai} /> },
          { key: 'actions', label: 'Thao tác', render: r => <div className="pm-actions">
            <ActionIconButton action="view" label="Xem chi tiết" onClick={() => navigate(`/nha-cung-cap/${r.ma_ncc}`)} />
            {can('NHA_CUNG_CAP_UPDATE') && <ActionIconButton action="edit" label="Chỉnh sửa" onClick={() => edit(r)} />}
            {can('NHA_CUNG_CAP_CONFIRM') && <ActionIconButton action="status" label="Đổi trạng thái" onClick={() => { mutation.setError(''); setConfirm(r); }} />}
          </div> },
        ]} />}
    </section>
    <FormDrawer open={open} className="supplier-form-dialog" title={editing ? 'Chỉnh sửa nhà cung cấp' : 'Thêm nhà cung cấp'} busy={mutation.busy}
      onClose={() => setOpen(false)} footer={<><button className="pm-btn" disabled={mutation.busy} onClick={() => setOpen(false)}>Hủy</button>
        <button className="pm-btn primary" type="submit" form="supplier-form" disabled={mutation.busy || !can(editing ? 'NHA_CUNG_CAP_UPDATE' : 'NHA_CUNG_CAP_CREATE')}>Lưu nhà cung cấp</button></>}>
      <form id="supplier-form" className="pm-form supplier-form" onSubmit={e => { e.preventDefault(); void mutation.run(async () => {
        if (!can(editing ? 'NHA_CUNG_CAP_UPDATE' : 'NHA_CUNG_CAP_CREATE')) throw new Error('Bạn chưa có quyền lưu nhà cung cấp.');
        if (!form.ten_ncc.trim()) throw new Error('Tên nhà cung cấp không được để trống.');
        await saveSupplier({ ...form, ten_ncc: form.ten_ncc.trim() }, editing?.ma_ncc); setOpen(false); resource.refetch();
      }); }}>
        <div className="pm-form-grid">
          <Field label="Mã NCC"><input readOnly value={editing?.ma_ncc ?? 'Tự động sinh khi lưu'} /></Field>
          <Field label="Trạng thái"><input readOnly value={editing?.trang_thai === 'NGUNG_HOAT_DONG' ? 'Ngừng hoạt động' : 'Đang hoạt động'} /></Field>
          <div className="supplier-form-wide"><Field label="Tên NCC *"><input required maxLength={150} value={form.ten_ncc} onChange={e => update('ten_ncc', e.target.value)} /></Field></div>
          <Field label="Mã số thuế" hint="10 hoặc 13 chữ số; chấp nhận dạng 10-3."><input maxLength={14} value={form.ma_so_thue ?? ''} onChange={e => update('ma_so_thue', e.target.value)} /></Field>
          <Field label="Người liên hệ"><input maxLength={150} value={form.nguoi_lien_he ?? ''} onChange={e => update('nguoi_lien_he', e.target.value)} /></Field>
          <Field label="Số điện thoại"><input type="tel" maxLength={30} value={form.so_dien_thoai ?? ''} onChange={e => update('so_dien_thoai', e.target.value)} /></Field>
          <Field label="Email"><input type="email" maxLength={254} value={form.email ?? ''} onChange={e => update('email', e.target.value)} /></Field>
          <div className="supplier-form-wide"><Field label="Địa chỉ"><textarea rows={2} maxLength={500} value={form.dia_chi ?? ''} onChange={e => update('dia_chi', e.target.value)} /></Field></div>
          <div className="supplier-form-wide"><Field label="Ghi chú"><textarea rows={3} maxLength={2000} value={form.ghi_chu ?? ''} onChange={e => update('ghi_chu', e.target.value)} /></Field></div>
        </div>
        <p className="pm-help">Thay đổi trạng thái bằng thao tác riêng trong danh sách.</p><Feedback error={mutation.error} success="" />
      </form>
    </FormDrawer>
    <ReasonConfirmDialog open={confirm?.trang_thai === 'DANG_HOAT_DONG'} title="Ngừng hoạt động nhà cung cấp"
      functionCode="DOI_TRANG_THAI_NHA_CUNG_CAP" reasonLabel="Lý do ngừng hoạt động *" busy={mutation.busy} onClose={() => setConfirm(null)} onConfirm={changeStatus}>
      <p>Ngừng hoạt động {confirm?.ten_ncc}?</p><p className="pm-help">Không thể tạo hoặc sửa đơn mua cho NCC này. Đơn đã có vẫn có thể duyệt và nhận tiếp; lịch sử được giữ nguyên.</p>
      <Feedback error={mutation.error} success="" />
    </ReasonConfirmDialog>
    <ConfirmDialog open={confirm?.trang_thai === 'NGUNG_HOAT_DONG'} title="Kích hoạt lại nhà cung cấp" busy={mutation.busy} onClose={() => setConfirm(null)} onConfirm={() => changeStatus()}>
      <p>Kích hoạt lại {confirm?.ten_ncc}? Lịch sử ngừng hoạt động trước đó vẫn được giữ.</p><Feedback error={mutation.error} success="" />
    </ConfirmDialog>
  </>;
}
