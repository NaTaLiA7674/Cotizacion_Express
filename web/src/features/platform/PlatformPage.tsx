import { useEffect, useState } from 'react';
import { changePlatformTenantState, createPlatformTenant, listPlatformTenants, platformListAvailable } from '../../api/endpoints';
import type { PlatformTenant } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';

export function PlatformPage() {
  const [tenants, setTenants] = useState<PlatformTenant[]>([]);
  const [initialAdminPassword, setInitialAdminPassword] = useState<{ email: string; password: string } | null>(null);
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [nit, setNit] = useState('');
  const [email, setEmail] = useState('');
  const [adminName, setAdminName] = useState('');
  const [adminEmail, setAdminEmail] = useState('');
  const notify = useNotify();

  useEffect(() => {
    void listPlatformTenants().then(setTenants).catch(() => setTenants([]));
  }, []);

  const create = useMutation(async () => {
    const adminEmailForTenant = adminEmail;
    const created = await createPlatformTenant({ name, slug, nit, email, adminName, adminEmail });
    setTenants((current) => [...current, created.tenant]);
    setInitialAdminPassword(
      created.initialPassword
        ? { email: adminEmailForTenant, password: created.initialPassword }
        : null
    );
    setName('');
    setSlug('');
    setNit('');
    setEmail('');
    setAdminName('');
    setAdminEmail('');
    notify.success(t('platform.created'));
  });

  const changeState = useMutation(async (tenant: PlatformTenant, status: PlatformTenant['status']) => {
    const updated = await changePlatformTenantState(tenant, status);
    setTenants((current) => current.map((item) => item.id === updated.id ? updated : item));
    notify.success(t(status === 'ACTIVO' ? 'platform.activated' : 'platform.suspended'));
  });

  const columns: Column<PlatformTenant>[] = [
    { key: 'name', headerKey: 'platform.name', cell: (tenant) => tenant.name },
    { key: 'slug', headerKey: 'platform.slug', cell: (tenant) => tenant.slug },
    { key: 'plan', headerKey: 'platform.plan', cell: (tenant) => tenant.plan },
    { key: 'status', headerKey: 'platform.status', cell: (tenant) => <StatusBadge status={tenant.status} /> },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (tenant) => (
        <div className="actions-cell">
          <Button variant="secondary" className="btn-sm" onClick={() => void changeState.run(tenant, 'ACTIVO')}>{t('status.ACTIVO')}</Button>
          <Button variant="danger" className="btn-sm" onClick={() => void changeState.run(tenant, 'INACTIVO')}>{t('status.INACTIVO')}</Button>
        </div>
      )
    }
  ];

  return (
    <>
      <PageHeader titleKey="platform.title" subtitleKey="platform.subtitle" />
      {!platformListAvailable ? <div className="alert" role="alert">{t('platform.listUnavailable')}</div> : null}
      {initialAdminPassword ? (
        <section className="card" role="status">
          <h2>{t('platform.initialPasswordTitle')}</h2>
          <p>{t('platform.initialPasswordHint')}</p>
          <p><strong>{initialAdminPassword.email}</strong></p>
          <p><code>{initialAdminPassword.password}</code></p>
          <p>{t('platform.initialPasswordChange')}</p>
          <Button variant="secondary" onClick={() => setInitialAdminPassword(null)}>{t('common.close')}</Button>
        </section>
      ) : null}
      <section className="card">
        <h2>{t('platform.newTenant')}</h2>
        <div className="grid">
          <Field labelKey="platform.name" value={name} onChange={(event) => setName(event.target.value)} />
          <Field labelKey="platform.slug" value={slug} onChange={(event) => setSlug(event.target.value)} />
          <Field labelKey="platform.nit" value={nit} onChange={(event) => setNit(event.target.value)} />
          <Field labelKey="platform.email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
          <Field labelKey="platform.adminName" value={adminName} onChange={(event) => setAdminName(event.target.value)} />
          <Field labelKey="platform.adminEmail" type="email" value={adminEmail} onChange={(event) => setAdminEmail(event.target.value)} />
        </div>
        <div className="page-actions" style={{ marginTop: 16 }}>
          <Button onClick={() => void create.run()} loading={create.pending}>{t('common.create')}</Button>
        </div>
      </section>
      <section className="card"><DataTable columns={columns} rows={tenants} rowKey={(tenant) => tenant.id} /></section>
    </>
  );
}
