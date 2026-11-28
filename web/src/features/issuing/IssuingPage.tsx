import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getQuote, issueQuote, quotePdf } from '../../api/endpoints';
import type { Quote } from '../../api/types';
import { Button } from '../../components/Button';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';

export function IssuingPage() {
  const { id = '' } = useParams();
  const [quote, setQuote] = useState<Quote | null>(null);
  const notify = useNotify();

  useEffect(() => {
    void getQuote(id).then(setQuote).catch(() => setQuote(null));
  }, [id]);

  const issue = useMutation(async () => {
    if (!quote) return;
    const updated = await issueQuote(quote);
    setQuote(updated);
    notify.success(t('quotes.issued'));
  });

  const pdf = useMutation(async () => {
    if (!quote) return;
    await quotePdf(quote.id, quote.code);
  });

  if (!quote) return <div className="loading">{t('common.loading')}</div>;

  return (
    <>
      <PageHeader titleKey="issuing.title" subtitleKey="issuing.subtitle" actions={<StatusBadge status={quote.status} />} />
      <section className="card">
        <div className="summary-row"><span>{t('quotes.code')}</span><span>{quote.code || quote.id}</span></div>
        <div className="summary-row"><span>{t('quotes.total')}</span><MoneyText value={quote.totals.total} /></div>
        <div className="page-actions" style={{ marginTop: 16 }}>
          {quote.status === 'BORRADOR' ? <Button onClick={() => void issue.run()} loading={issue.pending}>{t('issuing.issue')}</Button> : null}
          <Button variant="secondary" onClick={() => void pdf.run()} loading={pdf.pending}>{t('issuing.pdf')}</Button>
        </div>
      </section>
    </>
  );
}
