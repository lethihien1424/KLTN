
//D:\KLTN\KLTN\frontend\src\components\common\DataTable.tsx
import { useEffect, useState, type ReactNode } from "react";
import SharedDataTable from "./SharedDataTable";
import { EmptyState } from "./PurchaseUI";

export type Column<T> = {
  key: string;
  label: ReactNode;
  render: (row: T) => ReactNode;
  numeric?: boolean;
  align?: "left" | "center" | "right";
  width?: string | number;
};
export default function DataTable<T>({
  rows,
  columns,
  rowKey,
  onRowClick,
  pageSize = 10,
  renderExpanded,
  resetPageKey,
}: {
  rows: T[];
  columns: Column<T>[];
  rowKey: (row: T) => string;
  onRowClick?: (row: T) => void;
  pageSize?: number;
  renderExpanded?: (row: T) => ReactNode;
  resetPageKey?: string;
}) {
  const [page, setPage] = useState(1);
  const [selectedPageSize, setSelectedPageSize] = useState(pageSize);
  useEffect(() => {
    setSelectedPageSize(pageSize);
    setPage(1);
  }, [pageSize]);
  useEffect(() => {
    setPage(1);
  }, [rows.length, resetPageKey]);
  const columnsWithActions = columns.map((column, index) => ({
    key: column.key,
    title: column.label,
    width: column.width,
    align: column.align ?? (column.numeric ? "right" as const : "left" as const),
    className: column.key === "actions" ? "pm-action-cell" : column.numeric ? "numeric" : undefined,
    render: (row: T) => index === 0 && onRowClick ? (
      <button
        className="pm-link"
        type="button"
        onClick={() => onRowClick(row)}
      >
        {column.render(row)}
      </button>
    ) : column.render(row),
  }));

  return (
    <SharedDataTable
      legacy
      renderExpanded={renderExpanded}
      emptyMessage={<EmptyState />}
      rows={rows}
      columns={columnsWithActions}
      rowKey={rowKey}
      total={rows.length}
      page={page}
      pageSize={selectedPageSize}
      onPageChange={setPage}
      onPageSizeChange={size => { setSelectedPageSize(size); setPage(1); }}
    />
  );
}
