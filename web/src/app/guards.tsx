import type { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { t } from '../i18n/es';
import type { Role } from '../api/types';
import { useSession } from './SessionProvider';

export function Loading() {
  return <div className="loading" role="status">{t('common.loading')}</div>;
}

export function RequireAuth({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const { status, session, hasRole } = useSession();
  if (status === 'loading') return <Loading />;
  if (!session) return <Navigate to="/login" replace state={{ reason: 'session_expired' }} />;
  if (roles && !hasRole(...roles)) return <Navigate to="/acceso-denegado" replace />;
  return <>{children}</>;
}
