import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getPublicQuote, publicPdf, respondPublicQuote, usesMockRoutes } from '../../api/endpoints';
import { ApiError } from '../../api/errors';
import type { DecisionType, PublicQuote } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { MoneyText } from '../../components/MoneyText';
import { StatusBadge } from '../../components/StatusBadge';
import { useMutation } from '../../components/useMutation';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';

export function PublicQuotePage() {
  const { token = '' } = useParams();
  const [quote, setQuote] = useState<PublicQuote | null>(null);
  const [invalid, setInvalid] = useState(false);
  const [comment, setComment] = useState('');
  const [done, setDone] = useState('');

  useEffect(() => {
    void getPublicQuote(token)
      .then(setQuote)
      .catch((error) => {
        if (error instanceof ApiError && error.status === 404) setInvalid(true);
      });
  }, [token]);

  const respond = useMutation(async (decision: DecisionType) => {
    const status = await respondPublicQuote(token, decision, comment);
    const mapped = status === 'RECHAZADA' ? 'RECHAZAR' : status === 'AJUSTE_SOLICITADO' ? 'AJUSTAR' : decision;
    const nextStatus = decision === 'ACEPTAR' ? 'ACEPTADA' : decision === 'RECHAZAR' ? 'RECHAZADA' : 'AJUSTE_SOLICITADO';
    setDone(mapped);
    setQuote((current) => current ? { ...current, status: nextStatus, can_respond: false } : current);
  });

  const pdf = useMutation(async () => {
    await publicPdf(token, quote?.code || token);
  });

  if (invalid) return <div className="public-page"><div className="public-card"><div className="alert">{t('public.invalid')}</div></div></div>;
  if (!quote) return <div className="public-page"><div className="public-card loading">{t('common.loading')}</div></div>;

  const columns: Column<PublicQuote['items'][number]>[] = [
    { key: 'description', headerKey: 'catalog.name', cell: (item) => item.description },
    { key: 'quantity', headerKey: 'quotes.quantity', cell: (item) => item.quantity },
    { key: 'unitPrice', headerKey: 'quotes.unitPrice', cell: (item) => <MoneyText value={item.unit_price} /> },
    { key: 'total', headerKey: 'common.total', cell: (item) => <MoneyText value={item.line_total} /> }
  ];
  const additionalColumns: Column<PublicQuote['additional_charges'][number]>[] = [
    { key: 'description', headerKey: 'quotes.additionalCharge', cell: (item) => item.description },
    { key: 'amount', headerKey: 'quotes.amount', cell: (item) => <MoneyText value={item.amount} /> },
    { key: 'tax', headerKey: 'common.taxes', cell: (item) => <MoneyText value={item.tax} /> },
    { key: 'total', headerKey: 'common.total', cell: (item) => <MoneyText value={item.total} /> }
  ];

  const ended = done !== '' || quote.can_respond === false || ['ACEPTADA', 'RECHAZADA', 'ANULADA', 'CONVERTIDA', 'REEMPLAZADA', 'AJUSTE_SOLICITADO'].includes(quote.status);

  return (
    <div className="public-page">
      <div className="public-card">
        <h1>{t('public.title')}</h1>
        <p>{t('public.greeting', { name: quote.customer_name })}</p>
        <p>{t('public.intro', { code: quote.code, date: formatDate(quote.valid_until) })}</p>
        <StatusBadge status={quote.status} />
        <section className="card" style={{ marginTop: 18 }}>
          <DataTable columns={columns} rows={quote.items} rowKey={(item) => item.id} />
        </section>
        {quote.additional_charges.length > 0 ? (
          <section className="card">
            <h2>{t('quotes.additionalCharges')}</h2>
            <DataTable columns={additionalColumns} rows={quote.additional_charges} rowKey={(item) => item.id} />
          </section>
        ) : null}
        <section className="card">
          <h2>{t('public.totals')}</h2>
          <div className="summary-row"><span>{t('common.subtotal')}</span><MoneyText value={quote.totals.subtotal} /></div>
          <div className="summary-row"><span>{t('quotes.lineDiscounts')}</span><MoneyText value={quote.totals.line_discounts ?? { amount: '0.00', currency: 'COP' }} /></div>
          <div className="summary-row"><span>{t('quotes.globalDiscount')}</span><MoneyText value={quote.totals.global_discount ?? { amount: '0.00', currency: 'COP' }} /></div>
          <div className="summary-row"><span>{t('quotes.taxableBase')}</span><MoneyText value={quote.totals.taxable_base ?? { amount: '0.00', currency: 'COP' }} /></div>
          {quote.totals.taxes.map((tax, index) => <div className="summary-row" key={`${tax.currency}-${index}`}><span>{t('common.taxes')}</span><MoneyText value={tax} /></div>)}
          <div className="summary-row"><strong>{t('common.total')}</strong><strong><MoneyText value={quote.totals.total} /></strong></div>
        </section>
        {quote.notes_public ? <section className="card"><h2>{t('quotes.publicNotes')}</h2><p>{quote.notes_public}</p></section> : null}
        <div className="page-actions">
          <Button variant="secondary" onClick={() => void pdf.run()} loading={pdf.pending}>{t('public.pdf')}</Button>
        </div>
        {ended ? (
          <div className="alert alert-info" style={{ marginTop: 18 }} role="status">
            {t(done === 'AJUSTAR' || quote.status === 'AJUSTE_SOLICITADO'
              ? 'public.adjustmentRequested'
              : done === 'RECHAZAR' || quote.status === 'RECHAZADA'
                ? 'public.rejected'
                : 'public.accepted')}
          </div>
        ) : (
          <section className="card" style={{ marginTop: 18 }}>
            <h2>{t('public.responseTitle')}</h2>
            <Field labelKey="public.comment" multiline value={comment} onChange={(event) => setComment(event.target.value)} />
            <div className="page-actions" style={{ marginTop: 12 }}>
              <Button onClick={() => void respond.run('ACEPTAR')} loading={respond.pending}>{t('public.accept')}</Button>
              <Button variant="danger" onClick={() => void respond.run('RECHAZAR')} loading={respond.pending}>{t('public.reject')}</Button>
              {!usesMockRoutes ? <Button variant="secondary" onClick={() => void respond.run('AJUSTAR')} loading={respond.pending}>{t('public.requestAdjustment')}</Button> : null}
            </div>
          </section>
        )}
        <p className="field-hint" style={{ marginTop: 24 }}>{t('public.poweredBy')}</p>
      </div>
    </div>
  );
}
