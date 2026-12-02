import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { t } from '../i18n/es';
import type { Role } from '../api/types';
import { useSession } from './SessionProvider';

export function Loading() {
  return <div className="loading" role="status">{t('common.loading')}</div>;
}

export function RequireAuth({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const { status, session, hasRole } = useSession();
  const location = useLocation();
  if (status === 'loading') return <Loading />;
  if (!session) return <Navigate to="/login" replace state={{ reason: 'session_expired' }} />;
  if (session.must_change_password && location.pathname !== '/cambiar-clave') {
    return <Navigate to="/cambiar-clave" replace />;
  }
  if (roles && !hasRole(...roles)) return <Navigate to="/acceso-denegado" replace />;
  return <>{children}</>;
}
