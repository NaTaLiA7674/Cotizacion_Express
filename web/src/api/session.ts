import type { Role, Session } from './types';

export interface RawSession {
  user?: {
    id?: string;
    name?: string;
    email?: string;
    role?: string;
    status?: string;
  };
  user_id?: string;
  role?: string;
  status?: string;
  full_name?: string;
  email?: string;
  csrf_token: string;
  must_change_password?: boolean;
  features?: { telegram_enabled?: boolean };
  expires_at?: string;
}

const roleMap: Record<string, Role> = {
  ADMIN: 'ADMIN',
  BUSINESS_ADMIN: 'ADMIN',
  SELLER: 'SELLER',
  VIEWER: 'VIEWER',
  PLATFORM_ADMIN: 'PLATFORM_ADMIN'
};

export function normalizeSession(raw: RawSession): Session {
  const source = raw.user ?? {};
  const rawStatus = String(source.status ?? raw.status ?? 'ACTIVE');
  return {
    user: {
      id: String(source.id ?? raw.user_id ?? ''),
      name: String(source.name ?? raw.full_name ?? raw.email ?? ''),
      email: String(source.email ?? raw.email ?? ''),
      role: roleMap[String(source.role ?? raw.role ?? '')] ?? 'SELLER',
      status: rawStatus === 'ACTIVE' || rawStatus === 'ACTIVO' ? 'ACTIVO' : 'INACTIVO'
    },
    csrf_token: String(raw.csrf_token ?? ''),
    must_change_password: Boolean(raw.must_change_password),
    features: { telegram_enabled: Boolean(raw.features?.telegram_enabled) },
    expires_at: raw.expires_at ?? new Date(Date.now() + 8 * 60 * 60 * 1000).toISOString()
  };
}
