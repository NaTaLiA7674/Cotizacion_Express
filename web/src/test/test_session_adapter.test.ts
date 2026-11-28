import { describe, expect, it } from 'vitest';
import { normalizeSession } from '../api/session';

describe('normalizeSession', () => {
  it('normaliza la respuesta del backend', () => {
    const session = normalizeSession({
      user_id: 'u-1',
      role: 'BUSINESS_ADMIN',
      full_name: 'Admin Alfa',
      csrf_token: 'csrf-token',
      features: { telegram_enabled: true }
    });

    expect(session.user.id).toBe('u-1');
    expect(session.user.name).toBe('Admin Alfa');
    expect(session.user.role).toBe('ADMIN');
    expect(session.features.telegram_enabled).toBe(true);
  });

  it('respeta la respuesta de los mocks', () => {
    const session = normalizeSession({
      user: {
        id: 'u-2',
        name: 'Luis Pérez',
        email: 'luis@ejemplo.com',
        role: 'SELLER',
        status: 'ACTIVO'
      },
      csrf_token: 'mock-csrf',
      features: { telegram_enabled: false }
    });

    expect(session.user.email).toBe('luis@ejemplo.com');
    expect(session.user.role).toBe('SELLER');
  });
});
