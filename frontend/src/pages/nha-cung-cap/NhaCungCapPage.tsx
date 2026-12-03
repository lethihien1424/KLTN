import { useMemo, useRef, useState } from 'react';
import { useAuth } from '../../auth/AuthContext';
import ActionIconButton from '../../components/common/ActionIconButton';
import ReasonConfirmDialog from '../../components/common/ReasonConfirmDialog';
import { PageHeader, SummaryCard, StatusBadge, SearchInput, FilterSelect, FormDrawer, Field, ConfirmDialog,
  LoadingState, ErrorState, Feedback, useResource, useMutation, formatMoney } from '../../components/common/PurchaseUI';
import { api, jsonBody } from '../../services/apiClient';
import { navigate } from '../../routes/navigation';
import { listSuppliers, listMappings, saveMapping, saveSupplier, changeSupplierStatus, type SupplierInput } from '../../services/nhaCungCapService';
import type { Mapping, Supplier } from '../../services/purchaseTypes';
import './suppliers.css';
// import './suppliers.css';
import { downloadSupplierTemplate, exportSuppliers, readSupplierExcel, type SupplierExcelRow } from '../../services/supplierExcel';

const blank = (): SupplierInput => ({ ten_ncc: '', ma_so_thue: '', nguoi_lien_he: '', so_dien_thoai: '', email: '', dia_chi: '', ghi_chu: '' });
type MaterialDraft = {
  name?: string;
  price?: string;
};

export default function NhaCungCapPage() {
  const { can } = useAuth();
  const resource = useResource(listSuppliers);
  const canViewPrices = can('NGUYEN_LIEU_NCC_VIEW');
  const canRenameMaterials = canViewPrices && can('nguyen_lieu:SUA');
  const canEditPrices = canViewPrices && can('NGUYEN_LIEU_NCC_UPDATE');
  const mappingResource = useResource(
    () => canViewPrices ? listMappings() : Promise.resolve([]),
    [canViewPrices],
  );
  const mutation = useMutation();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Supplier | null>(null);
  const [form, setForm] = useState<SupplierInput>(blank);
  const [materialDrafts, setMaterialDrafts] = useState<Record<string, MaterialDraft>>({});
  const [confirm, setConfirm] = useState<Supplier | null>(null);
  const excelInput = useRef<HTMLInputElement>(null);
  const rows = useMemo(() => (resource.data ?? []).filter(r => (!status || r.trang_thai === status) &&
    ([r.ma_ncc, r.ten_ncc, r.so_dien_thoai].some(v => v?.toLowerCase().includes(search.trim().toLowerCase())) ||
      Boolean(r.ma_so_thue?.includes(search.trim().replace(/-/g, ''))))), [resource.data, status, search]);
  const mappingsBySupplier = useMemo(() => {
    const grouped = new Map<string, NonNullable<typeof mappingResource.data>>();
    for (const mapping of mappingResource.data ?? []) {
      const supplierMappings = grouped.get(mapping.ma_ncc) ?? [];
      supplierMappings.push(mapping);
      grouped.set(mapping.ma_ncc, supplierMappings);
    }
    return grouped;
  }, [mappingResource.data]);
  const editingMappings = editing ? mappingsBySupplier.get(editing.ma_ncc) ?? [] : [];

  const updateMaterialDraft = (mapping: Mapping, field: keyof MaterialDraft, value: string) => {
    const id = mapping.ma_nguyen_lieu_ncc;
    setMaterialDrafts(previous => ({ ...previous, [id]: { ...previous[id], [field]: value } }));
  };

  const edit = (row?: Supplier) => {
    setMaterialDrafts({});
    setEditing(row ?? null);
    const values = blank();
    for (const key of Object.keys(values) as (keyof SupplierInput)[]) values[key] = row?.[key] ?? '';
    setForm(values); mutation.setError(''); setOpen(true);
  };
  const update = (key: keyof SupplierInput, value: string) => setForm(f => ({ ...f, [key]: value }));
  const saveForm = () => void mutation.run(async () => {
    if (!can(editing ? 'NHA_CUNG_CAP_UPDATE' : 'NHA_CUNG_CAP_CREATE')) {
      throw new Error('Bạn chưa có quyền lưu nhà cung cấp.');
    }

    const supplierInput = { ...form, ten_ncc: form.ten_ncc.trim() };
    if (!supplierInput.ten_ncc) throw new Error('Tên nhà cung cấp không được để trống.');

    const drafts = Object.entries(materialDrafts);
    if (drafts.some(([, draft]) => draft.name !== undefined) && !canRenameMaterials) {
      throw new Error('Bạn chưa có quyền sửa tên nguyên liệu.');
    }
    if (drafts.some(([, draft]) => draft.price !== undefined) && !canEditPrices) {
      throw new Error('Bạn chưa có quyền sửa giá mua tham khảo.');
    }

    const currentMappings = editing && drafts.length
      ? new Map((await listMappings(editing.ma_ncc)).map(mapping => [mapping.ma_nguyen_lieu_ncc, mapping]))
      : new Map<string, Mapping>();
    const edits = drafts.map(([id, draft]) => {
      const mapping = currentMappings.get(id);
      if (!mapping) throw new Error('Dữ liệu cung ứng đã thay đổi. Hãy mở lại form để tải dữ liệu mới.');

      const name = draft.name?.trim();
      const price = draft.price?.trim();
      if (name === '') throw new Error('Tên nguyên liệu không được để trống.');
      if (price !== undefined && (!/^\d+(?:\.\d{1,2})?$/.test(price) || !Number.isFinite(Number(price)) || Number(price) <= 0)) {
        throw new Error(`Giá mua tham khảo của ${mapping.ten_nguyen_lieu} phải lớn hơn 0 và có tối đa hai chữ số thập phân.`);
      }
      return { mapping, name, price };
    });

    const saved: string[] = [];
    try {
      if (!editing || Object.keys(supplierInput).some(key => {
        const field = key as keyof SupplierInput;
        return (supplierInput[field] ?? '') !== (editing[field] ?? '');
      })) {
        const updated = await saveSupplier(supplierInput, editing?.ma_ncc);
        if (editing) setEditing(updated);
        saved.push('thông tin nhà cung cấp');
      }

      for (const { mapping, name, price } of edits) {
        if (name !== undefined && name !== mapping.ten_nguyen_lieu) {
          const updated = await api<{ ten_nguyen_lieu: string }>(
            `/nguyen-lieu/${encodeURIComponent(mapping.ma_nguyen_lieu)}`,
            { method: 'PUT', body: jsonBody({ ten_nguyen_lieu: name }) },
          );
          if (updated.ten_nguyen_lieu !== name) {
            throw new Error(`Không xác nhận được tên đã lưu cho nguyên liệu ${mapping.ma_nguyen_lieu}.`);
          }
          saved.push(`tên nguyên liệu ${mapping.ma_nguyen_lieu}`);
        }
        if (price !== undefined && Number(price) !== Number(mapping.don_gia_nguyen_lieu)) {
          await saveMapping({
            don_gia_nguyen_lieu: price,
            so_luong_ton_kho: String(mapping.so_luong_ton_kho),
            so_luong_book: String(mapping.so_luong_book),
            so_luong_xuat: String(mapping.so_luong_xuat),
            lead_time_ngay: Number(mapping.lead_time_ngay),
            ty_le_chat_luong_dat: String(mapping.ty_le_chat_luong_dat),
            ty_le_giao_dung_han: String(mapping.ty_le_giao_dung_han),
            ty_le_giao_du: String(mapping.ty_le_giao_du),
          }, mapping.ma_nguyen_lieu_ncc);
          saved.push(`giá mua ${mapping.ma_nguyen_lieu}`);
        }
      }

      setOpen(false);
      mutation.setSuccess(saved.length ? 'Đã lưu nhà cung cấp.' : 'Không có thay đổi cần lưu.');
    } catch (error) {
      if (!saved.length) throw error;
      const message = error instanceof Error ? error.message : 'Không thể lưu phần còn lại.';
      throw new Error(`Đã lưu ${saved.join(', ')}. ${message}`);
    } finally {
      resource.refetch();
      if (drafts.length) mappingResource.refetch();
    }
  });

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
      {resource.loading ? <LoadingState /> : resource.error ? <ErrorState message={resource.error} retry={resource.refetch} /> : (
        <div className="supplier-list-scroll" role="region" aria-label="Danh sách nhà cung cấp" tabIndex={0}>
          <table className="supplier-list-table" aria-label="Danh sách nhà cung cấp">
            <thead>
              <tr>
                <th scope="col">Mã NCC</th>
                <th scope="col">Tên nhà cung cấp</th>
                <th scope="col">Mã số thuế</th>
                <th scope="col">Nguyên liệu cung ứng</th>
                <th scope="col" className="supplier-list-price">Giá mua tham khảo</th>
                <th scope="col">Người liên hệ</th>
                <th scope="col">Số điện thoại</th>
                <th scope="col">Địa chỉ</th>
                <th scope="col" className="supplier-list-centered">Trạng thái</th>
                <th scope="col" className="supplier-list-centered">Thao tác</th>
              </tr>
            </thead>
            {rows.length === 0 && (
              <tbody><tr><td colSpan={10}>Không có nhà cung cấp phù hợp.</td></tr></tbody>
            )}
            {rows.map(row => {
              const materialMessage = !canViewPrices ? 'Không có quyền xem giá'
                : mappingResource.loading ? 'Đang tải…'
                : mappingResource.error ? 'Không tải được giá'
                : 'Chưa khai báo';
              const mappings = canViewPrices && !mappingResource.loading && !mappingResource.error
                ? mappingsBySupplier.get(row.ma_ncc) ?? []
                : [];
              const materialRows = mappings.length ? mappings : [null];
              const rowSpan = materialRows.length;
              const detailHref = `#/nha-cung-cap/${encodeURIComponent(row.ma_ncc)}`;

              return (
                <tbody key={row.ma_ncc}>
                  {materialRows.map((mapping, index) => (
                    <tr key={mapping?.ma_nguyen_lieu_ncc ?? row.ma_ncc}>
                      {index === 0 && <>
                        <th scope="rowgroup" rowSpan={rowSpan}>
                          <a className="supplier-detail-link" href={detailHref}>{row.ma_ncc}</a>
                        </th>
                        <td rowSpan={rowSpan}>
                          <a className="supplier-detail-link" href={detailHref}>{row.ten_ncc}</a>
                        </td>
                        <td rowSpan={rowSpan}>{row.ma_so_thue || '—'}</td>
                      </>}
                      <td className="supplier-list-material">{mapping ? mapping.ten_nguyen_lieu : materialMessage}</td>
                      <td className="supplier-list-material supplier-list-price">
                        {mapping ? `${formatMoney(mapping.don_gia_nguyen_lieu)}/kg` : '—'}
                      </td>
                      {index === 0 && <>
                        <td rowSpan={rowSpan}>{row.nguoi_lien_he || '—'}</td>
                        <td rowSpan={rowSpan}>{row.so_dien_thoai || '—'}</td>
                        <td rowSpan={rowSpan} className="supplier-list-address">{row.dia_chi || '—'}</td>
                        <td rowSpan={rowSpan} className="supplier-list-centered">
                          <StatusBadge status={row.trang_thai} />
                        </td>
                        <td rowSpan={rowSpan} className="supplier-list-centered">
                          <div className="pm-actions">
                            <ActionIconButton action="view" label="Xem chi tiết" onClick={() => navigate(`/nha-cung-cap/${row.ma_ncc}`)} />
                            {can('NHA_CUNG_CAP_UPDATE') && (
                              <ActionIconButton action="edit" label="Chỉnh sửa" onClick={() => edit(row)} />
                            )}
                            {can('NHA_CUNG_CAP_CONFIRM') && (
                              <ActionIconButton action="status" label="Đổi trạng thái" onClick={() => { mutation.setError(''); setConfirm(row); }} />
                            )}
                          </div>
                        </td>
                      </>}
                    </tr>
                  ))}
                </tbody>
              );
            })}
          </table>
        </div>
      )}
    </section>
    <FormDrawer open={open} className="supplier-form-dialog" title={editing ? 'Chỉnh sửa nhà cung cấp' : 'Thêm nhà cung cấp'} busy={mutation.busy}
      onClose={() => setOpen(false)} footer={<><button className="pm-btn" disabled={mutation.busy} onClick={() => setOpen(false)}>Hủy</button>
        <button className="pm-btn primary" type="submit" form="supplier-form" disabled={mutation.busy || !can(editing ? 'NHA_CUNG_CAP_UPDATE' : 'NHA_CUNG_CAP_CREATE')}>Lưu nhà cung cấp</button></>}>
      <form id="supplier-form" className="pm-form supplier-form" onSubmit={event => {
        event.preventDefault();
        if (!mutation.busy) saveForm();
      }}>
        <div className="pm-form-grid">
          <Field label="Mã NCC"><input readOnly value={editing?.ma_ncc ?? 'Tự động sinh khi lưu'} /></Field>
          <Field label="Trạng thái"><input readOnly value={editing?.trang_thai === 'NGUNG_HOAT_DONG' ? 'Ngừng hoạt động' : 'Đang hoạt động'} /></Field>
          <div className="supplier-form-wide"><Field label="Tên NCC *"><input required maxLength={150} value={form.ten_ncc} onChange={e => update('ten_ncc', e.target.value)} /></Field></div>
          <Field label="Mã số thuế" hint="10 hoặc 13 chữ số; chấp nhận dạng 10-3."><input maxLength={14} value={form.ma_so_thue ?? ''} onChange={e => update('ma_so_thue', e.target.value)} /></Field>
          <Field label="Người liên hệ"><input maxLength={150} value={form.nguoi_lien_he ?? ''} onChange={e => update('nguoi_lien_he', e.target.value)} /></Field>
          <Field label="Số điện thoại"><input type="tel" maxLength={30} value={form.so_dien_thoai ?? ''} onChange={e => update('so_dien_thoai', e.target.value)} /></Field>
          <Field label="Email"><input type="email" maxLength={254} value={form.email ?? ''} onChange={e => update('email', e.target.value)} /></Field>
          <div className="supplier-form-wide"><Field label="Địa chỉ"><textarea rows={2} maxLength={500} value={form.dia_chi ?? ''} onChange={e => update('dia_chi', e.target.value)} /></Field></div>
          {editing && canViewPrices && (
            <section className="supplier-form-wide supplier-material-editor" aria-labelledby="supplier-material-heading">
              <h3 id="supplier-material-heading">Nguyên liệu cung ứng</h3>
              {mappingResource.loading ? <LoadingState /> : mappingResource.error ? (
                <ErrorState message={mappingResource.error} retry={mappingResource.refetch} />
              ) : editingMappings.length ? (
                <>
                  {canRenameMaterials && <p className="supplier-material-editor-note">Đổi tên sẽ cập nhật tên nguyên liệu trong toàn hệ thống.</p>}
                  <table>
                    <thead>
                      <tr><th scope="col">Tên nguyên liệu</th><th scope="col">Giá mua tham khảo</th></tr>
                    </thead>
                    <tbody>
                      {editingMappings.map(mapping => {
                        const draft = materialDrafts[mapping.ma_nguyen_lieu_ncc];
                        const unit = mapping.don_vi_do_luong.toLowerCase() === 'g' ? 'kg' : mapping.don_vi_do_luong;
                        return (
                          <tr key={mapping.ma_nguyen_lieu_ncc}>
                            <td>
                              {canRenameMaterials ? (
                                <input
                                  aria-label={`Tên nguyên liệu ${mapping.ma_nguyen_lieu}`}
                                  value={draft?.name ?? mapping.ten_nguyen_lieu}
                                  onChange={event => updateMaterialDraft(mapping, 'name', event.target.value)}
                                  required
                                  disabled={mutation.busy}
                                />
                              ) : mapping.ten_nguyen_lieu}
                              <span className="supplier-material-editor-meta">{mapping.ma_nguyen_lieu}</span>
                            </td>
                            <td>
                              {canEditPrices ? (
                                <>
                                  <input
                                    type="number"
                                    min="0.01"
                                    step="0.01"
                                    aria-label={`Giá mua tham khảo của ${mapping.ma_nguyen_lieu} (VND/${unit})`}
                                    value={draft?.price ?? String(mapping.don_gia_nguyen_lieu)}
                                    onChange={event => updateMaterialDraft(mapping, 'price', event.target.value)}
                                    required
                                    disabled={mutation.busy}
                                  />
                                  <span className="supplier-material-editor-meta">VND/{unit}</span>
                                </>
                              ) : `${formatMoney(mapping.don_gia_nguyen_lieu)}/${unit}`}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </>
              ) : <p className="supplier-material-editor-note">Nhà cung cấp này chưa có nguyên liệu cung ứng.</p>}
            </section>
          )}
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
