import { describe, expect, it, vi } from 'vitest';
import { sendQuoteTelegram } from '../api/endpoints';
import { api } from '../api/client';
import { ApiError, errorText, fieldErrors, isTelegramError } from '../api/errors';

describe('errores uniformes problem+json', () => {
  it('traduce errores HTTP a español', () => {
    expect(errorText(new ApiError({ status: 401, title: 'Unauthorized', detail: 'Expired' })).title).toContain('Sesión');
    expect(errorText(new ApiError({ status: 412, title: 'Precondition Failed', detail: 'Stale' })).detail).toContain('modificó');
    expect(errorText(new ApiError({ status: 429, title: 'Too Many Requests', detail: 'Slow down' })).title).toContain('Demasiadas');
  });

  it('incluye los campos rechazados en los errores de validación', () => {
    const text = errorText(new ApiError({
      status: 422,
      title: 'Error de validación',
      detail: 'La solicitud contiene datos inválidos.',
      field_errors: { password: 'String should have at least 8 characters' }
    }));

    expect(text.detail).toContain('password');
    expect(text.detail).toContain('at least 8 characters');
  });

  it('traduce códigos de Telegram y expone field_errors', () => {
    const error = new ApiError({
      status: 409,
      title: 'Telegram not linked',
      detail: 'Missing link',
      code: 'telegram_not_linked',
      field_errors: { email: 'Correo inválido' }
    });
    expect(errorText(error).title).toBe('Telegram no vinculado');
    expect(fieldErrors(error).email).toBe('Correo inválido');
    expect(isTelegramError(error, 'telegram_not_linked')).toBe(true);
  });

  it('envía Idempotency-Key en mutaciones públicas', async () => {
    let headers = new Headers();
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init: RequestInit) => {
      headers = new Headers(init.headers);
      return new Response(JSON.stringify({ status: 'ACEPTADA' }), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      });
    }));

    await api('/public/v1/quotes/token/response', {
      method: 'POST',
      body: { type: 'ACEPTAR', note: null },
      public: true
    });

    expect(headers.get('Idempotency-Key')).toBeTruthy();
    expect(headers.get('X-CSRF-Token')).toBeNull();
    vi.unstubAllGlobals();
  });

  it('usa la versión actual al enviar una cotización por Telegram', async () => {
    const calls: Array<{ url: string; headers: Headers }> = [];
    vi.stubGlobal('fetch', vi.fn(async (url: string, init: RequestInit) => {
      calls.push({ url: String(url), headers: new Headers(init.headers) });
      const body = init.method === 'POST'
        ? { share_id: 's-1' }
        : {
            id: 'q-1',
            code: 'COT-2026-0002',
            version_number: 1,
            version: 5,
            status: 'EMITIDA',
            customer_id: 'c-1',
            customer_name: 'Cliente Telegram',
            lines: []
          };
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'content-type': 'application/json' }
      });
    }));

    await sendQuoteTelegram('q-1', 'c-1');

    expect(calls[0]?.url).toContain('/api/v1/quotes/q-1');
    expect(calls[1]?.headers.get('If-Match')).toBe('5');
    vi.unstubAllGlobals();
  });
});
