import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { RequireAuth } from '../app/guards';
import { SessionProvider } from '../app/SessionProvider';
import { ToastProvider } from '../components/ToastProvider';
import { db } from '../mocks/data';
import { t } from '../i18n/es';

function renderGuarded(path: string, roles: ('ADMIN' | 'SELLER')[] = ['ADMIN']) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ToastProvider>
        <SessionProvider>
          <Routes>
            <Route path="/privado" element={<RequireAuth roles={roles}><div>Contenido privado</div></RequireAuth>} />
            <Route path="/acceso-denegado" element={<div>{t('auth.denied.title')}</div>} />
            <Route path="/login" element={<div>{t('auth.login.title')}</div>} />
          </Routes>
        </SessionProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe('AC-021 y AC-037 guardas de permisos en UX', () => {
  it('redirige a login cuando no hay sesión', async () => {
    db.currentUserId = '';
    renderGuarded('/privado');
    await waitFor(() => expect(screen.getByText(t('auth.login.title'))).toBeInTheDocument());
  });

  it('redirige a acceso restringido cuando el rol no corresponde', async () => {
    db.currentUserId = 'u-3';
    renderGuarded('/privado');
    await waitFor(() => expect(screen.getByText(t('auth.denied.title'))).toBeInTheDocument());
  });

  it('permite el acceso al rol autorizado', async () => {
    db.currentUserId = 'u-1';
    renderGuarded('/privado');
    await waitFor(() => expect(screen.getByText('Contenido privado')).toBeInTheDocument());
  });

  it('limita el constructor al rol vendedor', async () => {
    db.currentUserId = 'u-1';
    renderGuarded('/privado', ['SELLER']);
    await waitFor(() => expect(screen.getByText(t('auth.denied.title'))).toBeInTheDocument());

    db.currentUserId = 'u-2';
    renderGuarded('/privado', ['SELLER']);
    await waitFor(() => expect(screen.getByText('Contenido privado')).toBeInTheDocument());
  });
});
