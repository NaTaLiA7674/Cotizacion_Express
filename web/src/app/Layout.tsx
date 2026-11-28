import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useSession } from './SessionProvider';
import { Button } from '../components/Button';
import { t, type TranslationKey } from '../i18n/es';
import type { Role } from '../api/types';

interface NavItem {
  to: string;
  labelKey: TranslationKey;
  roles?: Role[];
}

const items: NavItem[] = [
  { to: '/cotizaciones', labelKey: 'nav.quotes' },
  { to: '/cotizaciones/nueva', labelKey: 'nav.newQuote', roles: ['ADMIN', 'SELLER'] },
  { to: '/clientes', labelKey: 'nav.customers' },
  { to: '/catalogo', labelKey: 'nav.catalog', roles: ['ADMIN'] },
  { to: '/pedidos', labelKey: 'nav.orders' },
  { to: '/reportes', labelKey: 'nav.reports', roles: ['ADMIN'] },
  { to: '/auditoria', labelKey: 'nav.audit', roles: ['ADMIN'] },
  { to: '/usuarios', labelKey: 'nav.users', roles: ['ADMIN'] },
  { to: '/configuracion', labelKey: 'nav.tenant', roles: ['ADMIN'] },
  { to: '/plataforma', labelKey: 'nav.platform', roles: ['PLATFORM_ADMIN'] }
];

export function Layout() {
  const { session, logout, hasRole } = useSession();
  const navigate = useNavigate();

  async function onLogout() {
    await logout();
    navigate('/login', { replace: true });
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <strong>{t('app.title')}</strong>
          <span>{t('app.tagline')}</span>
        </div>
        <nav aria-label={t('app.sidebar')}>
          {items
            .filter((item) => !item.roles || hasRole(...item.roles))
            .map((item) => (
              <NavLink key={item.to} to={item.to} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
                {t(item.labelKey)}
              </NavLink>
            ))}
        </nav>
      </aside>
      <div className="main">
        <header className="topbar">
          <div>{t('auth.welcome', { name: session?.user?.name ?? '' })}</div>
          <Button variant="ghost" onClick={() => void onLogout()}>{t('common.signOut')}</Button>
        </header>
        <main className="content"><Outlet /></main>
      </div>
    </div>
  );
}
