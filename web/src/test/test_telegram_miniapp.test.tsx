import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { useState } from 'react';
import { server } from '../mocks/server';
import { SessionProvider, useSession } from '../app/SessionProvider';

function SessionStatus() {
  const { status, session, login } = useSession();
  const [error, setError] = useState('');
  return (
    <div>
      <span data-testid="session">{status}:{session?.user.name ?? ''}</span>
      <button onClick={() => void login('admin@example.test', 'password').catch((cause: unknown) => {
        setError(cause instanceof Error ? cause.message : 'Unknown error');
      })}>Log in</button>
      {error ? <span data-testid="login-error">{error}</span> : null}
    </div>
  );
}

describe('Telegram Mini App authentication', () => {
  afterEach(() => {
    window.Telegram = undefined;
    vi.restoreAllMocks();
  });

  it('authenticates an existing user and links Telegram after the first in-app login', async () => {
    window.Telegram = {
      WebApp: {
        initData: 'signed-telegram-init-data',
        ready: () => undefined,
        expand: () => undefined
      }
    };
    let sessionRequests = 0;
    server.use(
      http.get('*/api/v1/auth/session', () => {
        sessionRequests += 1;
        if (sessionRequests === 1) return HttpResponse.json({ detail: 'unauthorized' }, { status: 401 });
        return HttpResponse.json({
          user_id: 'user-1',
          role: 'BUSINESS_ADMIN',
          full_name: 'Admin Demo',
          csrf_token: 'csrf-token',
          features: { telegram_enabled: true }
        });
      }),
      http.post('*/api/v1/telegram/miniapp/session', () =>
        HttpResponse.json({ detail: 'Telegram user not linked' }, { status: 401 })
      ),
      http.post('*/api/v1/auth/login', () =>
        HttpResponse.json({
          user_id: 'user-1',
          role: 'BUSINESS_ADMIN',
          tenant_id: 'tenant-1',
          csrf_token: 'csrf-token'
        })
      ),
      http.post('*/api/v1/telegram/miniapp/link', async ({ request }) => {
        const body = await request.json() as { initData: string };
        expect(body.initData).toBe('signed-telegram-init-data');
        expect(request.headers.get('X-CSRF-Token')).toBe('csrf-token');
        return HttpResponse.json({ linked: true });
      })
    );

    render(
      <MemoryRouter>
        <SessionProvider>
          <SessionStatus />
        </SessionProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByTestId('session')).toHaveTextContent('anonymous:'));
    fireEvent.click(screen.getByRole('button', { name: 'Log in' }));

    await waitFor(() => expect(screen.getByTestId('session')).toHaveTextContent('authenticated:Admin Demo'));
  });

  it('preserves the Telegram-link error if the cleanup logout also fails', async () => {
    window.Telegram = {
      WebApp: {
        initData: 'signed-telegram-init-data',
        ready: () => undefined,
        expand: () => undefined
      }
    };
    const cleanupError = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    let logoutRequests = 0;
    server.use(
      http.get('*/api/v1/auth/session', () =>
        HttpResponse.json({ detail: 'unauthorized' }, { status: 401 })
      ),
      http.post('*/api/v1/telegram/miniapp/session', () =>
        HttpResponse.json({ detail: 'Telegram user not linked' }, { status: 401 })
      ),
      http.post('*/api/v1/auth/login', () =>
        HttpResponse.json({
          user_id: 'user-1',
          role: 'SELLER',
          tenant_id: 'tenant-1',
          csrf_token: 'csrf-token'
        })
      ),
      http.post('*/api/v1/telegram/miniapp/link', () =>
        HttpResponse.json({ detail: 'Telegram initData inválido.' }, { status: 401 })
      ),
      http.post('*/api/v1/auth/logout', () => {
        logoutRequests += 1;
        return HttpResponse.json({ detail: 'Sesión ausente.' }, { status: 401 });
      })
    );

    render(
      <MemoryRouter>
        <SessionProvider>
          <SessionStatus />
        </SessionProvider>
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByTestId('session')).toHaveTextContent('anonymous:'));
    fireEvent.click(screen.getByRole('button', { name: 'Log in' }));

    await waitFor(() => expect(screen.getByTestId('login-error')).toHaveTextContent('Telegram initData inválido.'));
    expect(logoutRequests).toBe(1);
    expect(cleanupError).toHaveBeenCalled();
    expect(screen.getByTestId('session')).toHaveTextContent('anonymous:');
  });
});
