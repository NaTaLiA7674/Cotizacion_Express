import { render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import { ToastProvider } from '../components/ToastProvider';
import { CustomersPage } from '../features/customers/CustomersPage';

vi.mock('../app/SessionProvider', () => ({
  useSession: () => ({ session: { user: { role: 'SELLER' } } })
}));

describe('pantalla de clientes del vendedor', () => {
  it('aplica los contenedores responsivos al formulario y a la tabla', () => {
    render(
      <ToastProvider>
        <CustomersPage />
      </ToastProvider>
    );

    expect(screen.getByRole('heading', { name: 'Nuevo cliente' }).closest('section')).toHaveClass('management-form');
    expect(screen.getByRole('table').closest('section')).toHaveClass('management-table');
  });
});
