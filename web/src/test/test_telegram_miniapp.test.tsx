import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { MemoryRouter } from 'react-router-dom';
import { server } from '../mocks/server';
import { SessionProvider, useSession } from '../app/SessionProvider';

function SessionStatus() {
  const { status, session, login } = useSession();
  return (
    <div>
      <span data-testid="session">{status}:{session?.user.name ?? ''}</span>
      <button onClick={() => void login('admin@example.test', 'password')}>Log in</button>
    </div>
  );
}

describe('Telegram Mini App authentication', () => {
  afterEach(() => {
    window.Telegram = undefined;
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
});
