import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { RequireAuth } from '../app/guards';
import { SessionProvider } from '../app/SessionProvider';
import { ToastProvider } from '../components/ToastProvider';
import { db } from '../mocks/data';
import { t } from '../i18n/es';
import { server } from '../mocks/server';

function renderGuarded(path: string, roles: ('ADMIN' | 'SELLER')[] = ['ADMIN']) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ToastProvider>
        <SessionProvider>
          <Routes>
            <Route path="/privado" element={<RequireAuth roles={roles}><div>Contenido privado</div></RequireAuth>} />
            <Route path="/acceso-denegado" element={<div>{t('auth.denied.title')}</div>} />
            <Route path="/login" element={<div>{t('auth.login.title')}</div>} />
            <Route path="/cambiar-clave" element={<div>{t('auth.changePassword.title')}</div>} />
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

  it('forces a temporary-password user to change it before protected access', async () => {
    db.currentUserId = 'u-1';
    server.use(http.get('*/api/v1/auth/session', () => HttpResponse.json({
      user: {
        id: 'u-1',
        name: 'Ana Rodríguez',
        email: 'ana@ejemplo.com',
        role: 'BUSINESS_ADMIN',
        status: 'ACTIVE'
      },
      csrf_token: 'csrf-token',
      must_change_password: true,
      features: { telegram_enabled: true }
    })));

    renderGuarded('/privado');
    await waitFor(() => expect(screen.getByText(t('auth.changePassword.title'))).toBeInTheDocument());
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
