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

function parseDiscountPresets(value: string): string[] | null {
  if (!value.trim()) return [];
  const entries = value.split(',').map((entry) => entry.trim());
  if (entries.some((entry) => !/^(?:\d{1,2}(?:\.\d{1,2})?|100(?:\.0{1,2})?)$/.test(entry))) {
    return null;
  }
  const presets = entries.map((entry) => Number(entry).toFixed(2));
  if (new Set(presets).size !== presets.length) return null;
  return presets.sort((left, right) => Number(left) - Number(right));
}

export function TenantSettingsPage() {
  const { session } = useSession();
  const [settings, setSettings] = useState<TenantSettings | null>(null);
  const [form, setForm] = useState<TenantSettings | null>(null);
  const [discountPresetsText, setDiscountPresetsText] = useState('');
  const [discountPresetsError, setDiscountPresetsError] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const notify = useNotify();

  useEffect(() => {
    void getTenantSettings().then((data) => {
      setSettings(data);
      setForm(data);
      setDiscountPresetsText(data.discount_presets.join(', '));
    }).catch(() => setLoadError(true));
  }, []);

  const mutation = useMutation(async () => {
    if (!form) return;
    const discountPresets = parseDiscountPresets(discountPresetsText);
    if (discountPresets === null) {
      setDiscountPresetsError(true);
      return;
    }
    const updated = await updateTenantSettings({ ...form, discount_presets: discountPresets });
    setSettings(updated);
    setForm(updated);
    setDiscountPresetsText(updated.discount_presets.join(', '));
    setDiscountPresetsError(false);
    document.dispatchEvent(new CustomEvent('ce-session-refresh'));
    notify.success(t('tenant.saved'));
  });

  if (loadError) return <div className="card" role="alert">{t('common.error')}</div>;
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
          <label className="field">
            <span className="field-label">{t('tenant.template')}</span>
            <select value={form.default_template_key ?? 'default'} onChange={(event) => setForm({ ...form, default_template_key: event.target.value as TenantSettings['default_template_key'] })}>
              <option value="default">{t('tenant.templates.default')}</option>
              <option value="compact">{t('tenant.templates.compact')}</option>
            </select>
          </label>
          <Field labelKey="tenant.primaryColor" type="color" value={form.primary_color ?? '#2563eb'} onChange={(event) => setForm({ ...form, primary_color: event.target.value })} />
          <Field labelKey="customers.phone" value={form.phone ?? ''} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
          <Field labelKey="customers.address" value={form.address ?? ''} onChange={(event) => setForm({ ...form, address: event.target.value })} />
          <Field labelKey="platform.name" value={form.contact_name ?? ''} onChange={(event) => setForm({ ...form, contact_name: event.target.value })} />
          <Field labelKey="quotes.code" value={form.quote_prefix ?? ''} onChange={(event) => setForm({ ...form, quote_prefix: event.target.value })} />
          <Field labelKey="orders.code" value={form.order_prefix ?? ''} onChange={(event) => setForm({ ...form, order_prefix: event.target.value })} />
        </div>
        <label className="field" style={{ marginTop: 16 }}>
          <span className="field-label">{t('tenant.discountPresets')}</span>
          <input
            value={discountPresetsText}
            aria-invalid={discountPresetsError}
            onChange={(event) => {
              setDiscountPresetsText(event.target.value);
              setDiscountPresetsError(false);
            }}
          />
          <span className="field-hint">{t('tenant.discountPresetsHint')}</span>
          {discountPresetsError ? <span role="alert">{t('tenant.discountPresetsInvalid')}</span> : null}
        </label>
        <label className="field" style={{ marginTop: 16 }}>
          <span className="field-label">{t('tenant.logo')}</span>
          <input
            type="file"
            accept="image/png,image/jpeg"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (!file) return;
              if (file.size > 2 * 1024 * 1024 || !['image/png', 'image/jpeg'].includes(file.type)) {
                notify.error(t('tenant.logoInvalid'));
                event.target.value = '';
                return;
              }
              const reader = new FileReader();
              reader.onload = () => {
                const result = reader.result;
                if (typeof result !== 'string') {
                  notify.error(t('tenant.logoInvalid'));
                  return;
                }
                setForm((current) => current ? { ...current, logo: result.split(',')[1] ?? '', remove_logo: false } : current);
              };
              reader.onerror = () => notify.error(t('tenant.logoInvalid'));
              reader.readAsDataURL(file);
            }}
          />
          <span className="field-hint">
            {form.logo_mime ? t('tenant.logoConfigured', { mime: form.logo_mime }) : t('tenant.logoHint')}
          </span>
          {form.logo_mime || form.logo ? (
            <Button variant="secondary" onClick={() => setForm((current) => current ? { ...current, logo: undefined, remove_logo: true } : current)}>{t('tenant.removeLogo')}</Button>
          ) : null}
        </label>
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
          <Button
            onClick={() => void mutation.run()}
            loading={mutation.pending}
            disabled={JSON.stringify(form) === JSON.stringify(settings) && discountPresetsText === settings.discount_presets.join(', ')}
          >
            {t('common.save')}
          </Button>
        </div>
      </section>
    </>
  );
}
