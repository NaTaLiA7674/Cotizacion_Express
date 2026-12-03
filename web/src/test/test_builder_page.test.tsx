import { render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { ToastProvider } from '../components/ToastProvider';
import { BuilderPage } from '../features/quotes/builder/BuilderPage';
import { db } from '../mocks/data';
import { server } from '../mocks/server';

vi.mock('../app/SessionProvider', () => ({
  useSession: () => ({ session: { user: { id: 'u-2', role: 'SELLER' } } })
}));

describe('constructor de cotizaciones para vendedor', () => {
  beforeEach(() => {
    db.currentUserId = 'u-2';
  });

  afterEach(() => {
    db.currentUserId = '';
  });

  it('carga los clientes en el desplegable al iniciar', async () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <BuilderPage />
        </ToastProvider>
      </MemoryRouter>
    );

    const select = screen.getByLabelText('Selecciona un cliente') as HTMLSelectElement;
    await waitFor(() => expect(select.options.length).toBeGreaterThan(0));
    expect(Array.from(select.options).map((option) => option.text)).toContain('Inversiones La 80 S.A.S.');
    expect(screen.getByRole('button', { name: 'Continuar' })).toBeEnabled();
  });

  it('mantiene los clientes disponibles aunque falle la lectura de configuración', async () => {
    server.use(
      http.get('*/api/v1/tenant/settings', () =>
        HttpResponse.json({ detail: 'Rol insuficiente' }, { status: 403 })
      )
    );

    render(
      <MemoryRouter>
        <ToastProvider>
          <BuilderPage />
        </ToastProvider>
      </MemoryRouter>
    );

    const select = screen.getByLabelText('Selecciona un cliente') as HTMLSelectElement;
    await waitFor(() => expect(select.options.length).toBeGreaterThan(0));
    expect(Array.from(select.options).map((option) => option.text)).toContain('Inversiones La 80 S.A.S.');
    expect(screen.getByRole('button', { name: 'Continuar' })).toBeEnabled();
  });
});
