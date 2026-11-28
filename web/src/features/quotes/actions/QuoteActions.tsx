import { Link } from 'react-router-dom';
import { cancelQuote, convertQuoteToOrder, duplicateQuote, getQuote, issueQuote, newVersionQuote, quotePdf } from '../../../api/endpoints';
import type { Quote } from '../../../api/types';
import { Button } from '../../../components/Button';
import { useMutation } from '../../../components/useMutation';
import { useNotify } from '../../../components/ToastProvider';
import { t } from '../../../i18n/es';

export function QuoteActions({ quote, onChanged }: { quote: Quote; onChanged: (quote: Quote) => void }) {
  const notify = useNotify();

  const issue = useMutation(async () => {
    onChanged(await issueQuote(quote));
    notify.success(t('quotes.issued'));
  });

  const newVersion = useMutation(async () => {
    onChanged(await newVersionQuote(quote, t('quotes.newVersion')));
    notify.success(t('quotes.versionCreated'));
  });

  const cancel = useMutation(async () => {
    onChanged(await cancelQuote(quote, t('quotes.cancel')));
    notify.success(t('quotes.cancelled'));
  });

  const duplicate = useMutation(async () => {
    await duplicateQuote(quote);
    notify.success(t('quotes.duplicated'));
  });

  const convert = useMutation(async () => {
    const orderNumber = await convertQuoteToOrder(quote.id);
    onChanged(await getQuote(quote.id));
    notify.success(t('quotes.orderCreated', { code: orderNumber }));
  });

  const pdf = useMutation(async () => {
    await quotePdf(quote.id, quote.code);
  });

  const replaceable = ['ENVIADA', 'VISTA', 'RECHAZADA', 'VENCIDA', 'AJUSTE_SOLICITADO'].includes(quote.status);
  const terminal = ['REEMPLAZADA', 'ANULADA', 'ANULADO', 'CONVERTIDA', 'FACTURADO'].includes(quote.status);

  return (
    <div className="page-actions">
      {quote.status === 'BORRADOR' ? <Button onClick={() => void issue.run()} loading={issue.pending}>{t('quotes.issue')}</Button> : null}
      {quote.status === 'ACEPTADA' ? <Button onClick={() => void convert.run()} loading={convert.pending}>{t('quotes.convertToOrder')}</Button> : null}
      {replaceable ? <Button variant="secondary" onClick={() => void newVersion.run()} loading={newVersion.pending}>{t('quotes.newVersion')}</Button> : null}
      <Button variant="secondary" onClick={() => void duplicate.run()} loading={duplicate.pending}>{t('quotes.duplicate')}</Button>
      {!terminal ? <Button variant="danger" onClick={() => void cancel.run()} loading={cancel.pending}>{t('quotes.cancel')}</Button> : null}
      <Link className="btn btn-secondary" to={`/cotizaciones/${quote.id}/emitir`}>{t('issuing.title')}</Link>
      <Link className="btn btn-secondary" to={`/cotizaciones/${quote.id}/compartir`}>{t('sharing.title')}</Link>
      <Button variant="ghost" onClick={() => void pdf.run()} loading={pdf.pending}>{t('issuing.pdf')}</Button>
    </div>
  );
}
