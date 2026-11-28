import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getQuote, shareQuote } from '../../api/endpoints';
import type { Quote } from '../../api/types';
import { Button } from '../../components/Button';
import { PageHeader } from '../../components/PageHeader';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';
import { PublicLinkModal } from './PublicLinkModal';
import { SendTelegram } from './SendTelegram';

export function SharingPage() {
  const { id = '' } = useParams();
  const [quote, setQuote] = useState<Quote | null>(null);
  const [recipient, setRecipient] = useState('');
  const notify = useNotify();

  useEffect(() => {
    void getQuote(id).then(setQuote).catch(() => setQuote(null));
  }, [id]);

  const email = useMutation(async () => {
    if (!quote) return;
    await shareQuote(quote, 'EMAIL', recipient);
    notify.success(t('sharing.email.sent'));
  });

  if (!quote) return <div className="loading">{t('common.loading')}</div>;

  return (
    <>
      <PageHeader titleKey="sharing.title" />
      <PublicLinkModal quoteId={quote.id} />
      <section className="card">
        <h2>{t('sharing.email.title')}</h2>
        <label className="field">
          <span className="field-label">{t('sharing.email.to')}</span>
          <input type="email" value={recipient} onChange={(event) => setRecipient(event.target.value)} />
        </label>
        <div className="page-actions" style={{ marginTop: 12 }}>
          <Button onClick={() => void email.run()} loading={email.pending} disabled={!recipient}>{t('sharing.email.send')}</Button>
        </div>
      </section>
      <SendTelegram quoteId={quote.id} customerId={quote.customer_id} status={quote.status} />
    </>
  );
}
