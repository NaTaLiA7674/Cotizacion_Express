import type { ReactNode } from 'react';
import { t, type TranslationKey } from '../i18n/es';

export interface Column<T> {
  key: string;
  headerKey: TranslationKey;
  cell: (row: T, index: number) => ReactNode;
}

export function DataTable<T>({ columns, rows, rowKey }: { columns: Array<Column<T>>; rows: T[]; rowKey: (row: T) => string }) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            {columns.map((column) => <th key={column.key}>{t(column.headerKey)}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr><td className="empty" colSpan={columns.length}>{t('common.empty')}</td></tr>
          ) : rows.map((row, rowIndex) => (
            <tr key={rowKey(row)}>
              {columns.map((column) => <td key={column.key} data-label={t(column.headerKey)}>{column.cell(row, rowIndex)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
