import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Button } from '../components/Button';
import { DataTable, type Column } from '../components/DataTable';
import { MoneyText } from '../components/MoneyText';
import { StatusBadge } from '../components/StatusBadge';
import { t } from '../i18n/es';

interface Row { id: string; name: string }

const columns: Column<Row>[] = [
  { key: 'name', headerKey: 'customers.name', cell: (row) => row.name }
];

describe('componentes base', () => {
  it('muestra estados y dinero en español', () => {
    render(<><StatusBadge status="EMITIDA" /><MoneyText value={{ amount: '100', currency: 'COP' }} /></>);
    expect(screen.getByText(t('status.EMITIDA'))).toBeInTheDocument();
    expect(screen.getByText(/100/)).toBeInTheDocument();
  });

  it('deshabilita botones durante la operación', () => {
    render(<Button loading>{t('common.save')}</Button>);
    expect(screen.getByRole('button')).toBeDisabled();
    expect(screen.getByText(t('common.loading'))).toBeInTheDocument();
  });

  it('muestra estado vacío traducido', () => {
    render(<DataTable columns={columns} rows={[]} rowKey={(row) => row.id} />);
    expect(screen.getByText(t('common.empty'))).toBeInTheDocument();
  });

  it('incluye la etiqueta de columna para presentar filas en móvil', () => {
    render(<DataTable columns={columns} rows={[{ id: '1', name: 'Cliente' }]} rowKey={(row) => row.id} />);
    expect(screen.getByRole('cell', { name: 'Cliente' })).toHaveAttribute('data-label', t('customers.name'));
  });
});
