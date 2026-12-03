import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, setCsrfToken, setUnauthorizedHandler } from '../api/client';
import { ApiError } from '../api/errors';
import { normalizeSession, type RawSession } from '../api/session';
import type { Role, Session } from '../api/types';
import { getTelegramInitData } from '../telegram';

interface SessionContextValue {
  status: 'loading' | 'anonymous' | 'authenticated';
  session: Session | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  expire: () => void;
  hasRole: (...roles: Role[]) => boolean;
}

const Context = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<SessionContextValue['status']>('loading');
  const [session, setSession] = useState<Session | null>(null);
  const navigate = useNavigate();

  const apply = useCallback((next: Session | null) => {
    setSession(next);
    setCsrfToken(next?.csrf_token ?? '');
    setStatus(next ? 'authenticated' : 'anonymous');
  }, []);

  const expire = useCallback(() => {
    apply(null);
    navigate('/login', { replace: true, state: { reason: 'session_expired' } });
  }, [apply, navigate]);

  const refresh = useCallback(async () => {
    try {
      const next = await api<RawSession>('/api/v1/auth/session', { skipUnauthorized: true });
      apply(normalizeSession(next));
    } catch (error) {
      const initData = getTelegramInitData();
      if (!initData || !(error instanceof ApiError) || error.status !== 401) {
        apply(null);
        return;
      }
      try {
        const bootstrap = await api<{ csrf_token: string }>('/api/v1/telegram/miniapp/session', {
          method: 'POST',
          body: { initData },
          public: true,
          skipUnauthorized: true
        });
        setCsrfToken(bootstrap.csrf_token);
        const next = await api<RawSession>('/api/v1/auth/session', { skipUnauthorized: true });
        apply(normalizeSession(next));
      } catch {
        apply(null);
      }
    }
  }, [apply]);

  useEffect(() => {
    setUnauthorizedHandler(expire);
    void refresh();
    const onRefresh = () => void refresh();
    document.addEventListener('ce-session-refresh', onRefresh);
    return () => {
      setUnauthorizedHandler(() => undefined);
      document.removeEventListener('ce-session-refresh', onRefresh);
    };
  }, [expire, refresh]);

  const login = useCallback(async (email: string, password: string) => {
    const next = await api<RawSession>('/api/v1/auth/login', {
      method: 'POST',
      body: { email, password },
      skipUnauthorized: true
    });
    const initData = getTelegramInitData();
    if (initData) {
      setCsrfToken(next.csrf_token);
      try {
        await api('/api/v1/telegram/miniapp/link', {
          method: 'POST',
          body: { initData }
        });
      } catch (linkError) {
        try {
          await api<void>('/api/v1/auth/logout', { method: 'POST' });
        } catch (logoutError) {
          console.error('No se pudo cerrar la sesión después de fallar la vinculación de Telegram.', logoutError);
        } finally {
          apply(null);
        }
        throw linkError;
      }
    }
    apply(normalizeSession(next));
    await refresh();
  }, [apply, refresh]);

  const logout = useCallback(async () => {
    try {
      await api<void>('/api/v1/auth/logout', { method: 'POST' });
    } finally {
      apply(null);
      navigate('/login', { replace: true });
    }
  }, [apply, navigate]);

  const value = useMemo<SessionContextValue>(() => ({
    status,
    session,
    login,
    logout,
    refresh,
    expire,
    hasRole: (...roles) => Boolean(session?.user && roles.includes(session.user.role))
  }), [status, session, login, logout, refresh, expire]);

  return <Context.Provider value={value}>{children}</Context.Provider>;
}

export function useSession(): SessionContextValue {
  const value = useContext(Context);
  if (!value) throw new Error('SessionProvider requerido');
  return value;
}
