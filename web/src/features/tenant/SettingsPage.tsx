import { useEffect, useState } from 'react';
import { getTenantSettings, updateTenantSettings, usesMockRoutes } from '../../api/endpoints';
import type { TenantSettings } from '../../api/types';
import { useSession } from '../../app/SessionProvider';
import { Button } from '../../components/Button';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';

export function TenantSettingsPage() {
  const { session } = useSession();
  const [settings, setSettings] = useState<TenantSettings | null>(null);
  const [form, setForm] = useState<TenantSettings | null>(null);
  const notify = useNotify();

  useEffect(() => {
    void getTenantSettings().then((data) => {
      setSettings(data);
      setForm(data);
    }).catch(() => undefined);
  }, []);

  const mutation = useMutation(async () => {
    if (!form) return;
    const updated = await updateTenantSettings(form);
    setSettings(updated);
    setForm(updated);
    document.dispatchEvent(new CustomEvent('ce-session-refresh'));
    notify.success(t('tenant.saved'));
  });

  if (!form || !settings) return <div className="loading">{t('common.loading')}</div>;

  return (
    <>
      <PageHeader titleKey="tenant.title" subtitleKey="tenant.subtitle" />
      <section className="card">
        <div className="grid">
          <Field labelKey="tenant.name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
          <Field labelKey="tenant.nit" value={form.nit} onChange={(event) => setForm({ ...form, nit: event.target.value })} />
          <Field labelKey="tenant.email" type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
          <Field labelKey="tenant.currency" value={form.currency} disabled={!usesMockRoutes} onChange={(event) => setForm({ ...form, currency: event.target.value })} />
          <Field labelKey="tenant.taxRate" value={form.tax_rate} disabled={!usesMockRoutes} onChange={(event) => setForm({ ...form, tax_rate: event.target.value })} />
          <Field labelKey="tenant.quoteValidityDays" type="number" value={String(form.quote_validity_days)} onChange={(event) => setForm({ ...form, quote_validity_days: Number(event.target.value) })} />
          <Field labelKey="customers.phone" value={form.phone ?? ''} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
          <Field labelKey="customers.address" value={form.address ?? ''} onChange={(event) => setForm({ ...form, address: event.target.value })} />
          <Field labelKey="platform.name" value={form.contact_name ?? ''} onChange={(event) => setForm({ ...form, contact_name: event.target.value })} />
          <Field labelKey="quotes.code" value={form.quote_prefix ?? ''} onChange={(event) => setForm({ ...form, quote_prefix: event.target.value })} />
          <Field labelKey="orders.code" value={form.order_prefix ?? ''} onChange={(event) => setForm({ ...form, order_prefix: event.target.value })} />
        </div>
        <label className="field" style={{ marginTop: 16 }}>
          <span className="field-label">{t('tenant.telegramEnabled')}</span>
          <input type="checkbox" checked={session?.features.telegram_enabled ?? false} disabled readOnly />
          <span className="field-hint">{t('tenant.telegramReadOnly')}</span>
        </label>
        <label className="field" style={{ marginTop: 16 }}>
          <span className="field-label">{t('quotes.publicNotes')}</span>
          <textarea value={form.conditions ?? ''} rows={3} onChange={(event) => setForm({ ...form, conditions: event.target.value })} />
        </label>
        <div className="page-actions" style={{ marginTop: 16 }}>
          <Button onClick={() => void mutation.run()} loading={mutation.pending} disabled={JSON.stringify(form) === JSON.stringify(settings)}>
            {t('common.save')}
          </Button>
        </div>
      </section>
    </>
  );
}
