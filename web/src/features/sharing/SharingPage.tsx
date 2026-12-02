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
  const [channel, setChannel] = useState<'MANUAL' | 'WHATSAPP' | 'OTRO'>('MANUAL');
  const notify = useNotify();

  useEffect(() => {
    void getQuote(id).then(setQuote).catch(() => setQuote(null));
  }, [id]);

  const registerShare = useMutation(async () => {
    if (!quote) return;
    await shareQuote(quote, channel, recipient);
    notify.success(t('sharing.manual.registered'));
  });

  if (!quote) return <div className="loading">{t('common.loading')}</div>;

  return (
    <>
      <PageHeader titleKey="sharing.title" />
      <PublicLinkModal quoteId={quote.id} />
      <section className="card">
        <h2>{t('sharing.manual.title')}</h2>
        <p>{t('sharing.manual.hint')}</p>
        <label className="field">
          <span className="field-label">{t('telegram.channel')}</span>
          <select value={channel} onChange={(event) => setChannel(event.target.value as typeof channel)}>
            <option value="MANUAL">{t('channels.MANUAL')}</option>
            <option value="WHATSAPP">{t('channels.WHATSAPP')}</option>
            <option value="OTRO">{t('channels.OTRO')}</option>
          </select>
        </label>
        <label className="field">
          <span className="field-label">{t('sharing.manual.recipient')}</span>
          <input value={recipient} onChange={(event) => setRecipient(event.target.value)} />
        </label>
        <div className="page-actions" style={{ marginTop: 12 }}>
          <Button onClick={() => void registerShare.run()} loading={registerShare.pending}>{t('sharing.manual.register')}</Button>
        </div>
      </section>
      <SendTelegram quoteId={quote.id} customerId={quote.customer_id} status={quote.status} />
    </>
  );
}
