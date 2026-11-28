import { useEffect, useState } from 'react';
import { createTelegramLink, deleteTelegramLink, getTelegramStatus } from '../../api/endpoints';
import type { TelegramStatus } from '../../api/types';
import { Button } from '../../components/Button';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { useSession } from '../../app/SessionProvider';
import { t } from '../../i18n/es';

export function TelegramLink({ customerId }: { customerId: string }) {
  const { session } = useSession();
  const [status, setStatus] = useState<TelegramStatus | null>(null);
  const [url, setUrl] = useState('');
  const notify = useNotify();
  const enabled = session?.features.telegram_enabled ?? false;

  useEffect(() => {
    void getTelegramStatus(customerId).then(setStatus).catch(() => setStatus({ linked: false, verified: false }));
  }, [customerId]);

  const generate = useMutation(async () => {
    const result = await createTelegramLink(customerId);
    setUrl(result.url);
  });

  const unlink = useMutation(async () => {
    await deleteTelegramLink(customerId);
    setStatus({ linked: false, verified: false });
    notify.success(t('customers.telegramLink.unlinked'));
  });

  async function copy() {
    await navigator.clipboard.writeText(url);
    notify.success(t('common.copied'));
  }

  return (
    <section className="card">
      <h2>{t('customers.telegramLink.title')}</h2>
      <p className="field-hint">{t('customers.telegramLink.hint')}</p>
      <p>{t(status?.linked ? 'customers.telegramLink.linked' : 'customers.telegramLink.notLinked')}</p>
      {!enabled ? <div className="alert" role="alert">{t('telegram.disabled')}</div> : null}
      {url ? (
        <div className="alert alert-info" role="status">
          {t('customers.telegramLink.generated', { url })}
          <div style={{ marginTop: 8 }}>
            <Button variant="secondary" className="btn-sm" onClick={() => void copy()}>{t('customers.telegramLink.copy')}</Button>
          </div>
        </div>
      ) : null}
      <div className="page-actions">
        <Button onClick={() => void generate.run()} loading={generate.pending} disabled={!enabled}>{t('customers.telegramLink.generate')}</Button>
        <Button variant="danger" onClick={() => void unlink.run()} loading={unlink.pending} disabled={!status?.linked || !enabled}>{t('customers.telegramLink.unlink')}</Button>
      </div>
    </section>
  );
}
