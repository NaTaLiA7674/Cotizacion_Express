import { useState } from 'react';
import { publicLink } from '../../api/endpoints';
import { Button } from '../../components/Button';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';

export function PublicLinkModal({ quoteId }: { quoteId: string }) {
  const [url, setUrl] = useState('');
  const [expiresAt, setExpiresAt] = useState('');
  const notify = useNotify();

  const generate = useMutation(async () => {
    const result = await publicLink(quoteId);
    setUrl(result.url);
    setExpiresAt(result.expires_at);
  });

  async function copy() {
    await navigator.clipboard.writeText(url);
    notify.success(t('sharing.publicLink.copied'));
  }

  return (
    <section className="card">
      <h2>{t('sharing.publicLink.title')}</h2>
      <p className="field-hint">{t('sharing.publicLink.hint')}</p>
      {url ? (
        <div className="alert alert-info" role="status">
          <div>{t('sharing.publicLink.generated', { url })}</div>
          <div>{t('quotes.validUntil')}: {formatDate(expiresAt)}</div>
        </div>
      ) : null}
      <div className="page-actions">
        <Button onClick={() => void generate.run()} loading={generate.pending}>{t('sharing.publicLink.generate')}</Button>
        {url ? <Button variant="secondary" onClick={() => void copy()}>{t('sharing.publicLink.copy')}</Button> : null}
      </div>
    </section>
  );
}
