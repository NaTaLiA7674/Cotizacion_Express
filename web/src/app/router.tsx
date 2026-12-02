import { Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './Layout';
import { RequireAuth } from './guards';
import { LoginPage, PasswordChangePage, RecoverPage } from '../features/auth/LoginPage';
import { DeniedPage } from '../features/auth/DeniedPage';
import { BuilderPage } from '../features/quotes/builder/BuilderPage';
import { QuotesPage } from '../features/quotes/list/QuotesPage';
import { QuoteDetailPage } from '../features/quotes/detail/QuoteDetailPage';
import { IssuingPage } from '../features/issuing/IssuingPage';
import { SharingPage } from '../features/sharing/SharingPage';
import { CustomersPage } from '../features/customers/CustomersPage';
import { CustomerDetailPage } from '../features/customers/CustomerDetailPage';
import { CatalogPage } from '../features/catalog/CatalogPage';
import { OrdersPage } from '../features/orders/OrdersPage';
import { OrderDetailPage } from '../features/orders/OrderDetailPage';
import { ReportsPage } from '../features/reports/ReportsPage';
import { AuditPage } from '../features/audit/AuditPage';
import { TenantSettingsPage } from '../features/tenant/SettingsPage';
import { UsersPage } from '../features/users/UsersPage';
import { PlatformPage } from '../features/platform/PlatformPage';
import { PublicQuotePage } from '../features/public/PublicQuotePage';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/recuperar" element={<RecoverPage />} />
      <Route path="/cambiar-clave" element={<RequireAuth><PasswordChangePage /></RequireAuth>} />
      <Route path="/acceso-denegado" element={<DeniedPage />} />
      <Route path="/c/:token" element={<PublicQuotePage />} />
      <Route element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Navigate to="/cotizaciones" replace />} />
        <Route path="cotizaciones" element={<QuotesPage />} />
        <Route path="cotizaciones/nueva" element={<RequireAuth roles={['SELLER']}><BuilderPage /></RequireAuth>} />
        <Route path="cotizaciones/:id" element={<QuoteDetailPage />} />
        <Route path="cotizaciones/:id/emitir" element={<IssuingPage />} />
        <Route path="cotizaciones/:id/compartir" element={<SharingPage />} />
        <Route path="clientes" element={<CustomersPage />} />
        <Route path="clientes/:id" element={<CustomerDetailPage />} />
        <Route path="pedidos" element={<OrdersPage />} />
        <Route path="pedidos/:id" element={<OrderDetailPage />} />
        <Route
          path="catalogo"
          element={<RequireAuth roles={['ADMIN']}><CatalogPage /></RequireAuth>}
        />
        <Route
          path="reportes"
          element={<RequireAuth roles={['ADMIN']}><ReportsPage /></RequireAuth>}
        />
        <Route
          path="auditoria"
          element={<RequireAuth roles={['ADMIN']}><AuditPage /></RequireAuth>}
        />
        <Route
          path="usuarios"
          element={<RequireAuth roles={['ADMIN']}><UsersPage /></RequireAuth>}
        />
        <Route
          path="configuracion"
          element={<RequireAuth roles={['ADMIN']}><TenantSettingsPage /></RequireAuth>}
        />
        <Route
          path="plataforma"
          element={<RequireAuth roles={['PLATFORM_ADMIN']}><PlatformPage /></RequireAuth>}
        />
      </Route>
      <Route path="*" element={<Navigate to="/cotizaciones" replace />} />
    </Routes>
  );
}
