import { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getQuote, getQuoteAudit, getQuoteHistory, getQuoteResponses, recordManualResponse } from '../../../api/endpoints';
import type { AuditEvent, DecisionType, Quote, QuoteResponse, QuoteVersion } from '../../../api/types';
import { Button } from '../../../components/Button';
import { DataTable, type Column } from '../../../components/DataTable';
import { Field } from '../../../components/Field';
import { MoneyText } from '../../../components/MoneyText';
import { PageHeader } from '../../../components/PageHeader';
import { StatusBadge } from '../../../components/StatusBadge';
import { useMutation } from '../../../components/useMutation';
import { useNotify } from '../../../components/ToastProvider';
import { formatDate, formatDateTime } from '../../../i18n/format';
import { t, type TranslationKey } from '../../../i18n/es';
import { QuoteActions } from '../actions/QuoteActions';

type Tab = 'detail' | 'history' | 'responses' | 'audit';

export function QuoteDetailPage() {
  const { id = '' } = useParams();
  const [quote, setQuote] = useState<Quote | null>(null);
  const [tab, setTab] = useState<Tab>('detail');
  const [history, setHistory] = useState<QuoteVersion[]>([]);
  const [responses, setResponses] = useState<QuoteResponse[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [decision, setDecision] = useState<DecisionType>('ACEPTAR');
  const [comment, setComment] = useState('');
  const notify = useNotify();

  const load = useCallback(() => {
    void getQuote(id).then(setQuote).catch(() => setQuote(null));
  }, [id]);

  useEffect(load, [load]);

  useEffect(() => {
    if (tab === 'history') void getQuoteHistory(id).then(setHistory).catch(() => setHistory([]));
    if (tab === 'responses') void getQuoteResponses(id).then(setResponses).catch(() => setResponses([]));
    if (tab === 'audit') void getQuoteAudit(id).then(setAudit).catch(() => setAudit([]));
  }, [tab, id]);

  const respond = useMutation(async () => {
    const created = await recordManualResponse(id, decision, comment, 'MANUAL');
    setResponses((current) => [created, ...current]);
    setComment('');
    notify.success(t('quotes.response.registered'));
    load();
  });

  if (!quote) return <div className="loading">{t('common.loading')}</div>;

  const itemColumns: Column<Quote['items'][number]>[] = [
    { key: 'description', headerKey: 'catalog.name', cell: (item) => item.description },
    { key: 'quantity', headerKey: 'quotes.quantity', cell: (item) => item.quantity },
    { key: 'unitPrice', headerKey: 'quotes.unitPrice', cell: (item) => <MoneyText value={item.unit_price} /> },
    { key: 'discount', headerKey: 'quotes.discount', cell: (item) => <MoneyText value={item.discount} /> },
    { key: 'lineTotal', headerKey: 'common.total', cell: (item) => <MoneyText value={item.line_total} /> }
  ];
  const additionalColumns: Column<Quote['additional_charges'][number]>[] = [
    { key: 'description', headerKey: 'quotes.additionalCharge', cell: (item) => item.description },
    { key: 'amount', headerKey: 'quotes.amount', cell: (item) => <MoneyText value={item.amount} /> },
    { key: 'tax', headerKey: 'common.taxes', cell: (item) => <MoneyText value={item.tax} /> },
    { key: 'total', headerKey: 'common.total', cell: (item) => <MoneyText value={item.total} /> }
  ];

  const historyColumns: Column<QuoteVersion>[] = [
    { key: 'version', headerKey: 'quotes.version', cell: (version) => String(version.version) },
    { key: 'date', headerKey: 'common.createdAt', cell: (version) => formatDateTime(version.created_at) },
    { key: 'event', headerKey: 'quotes.event', cell: (version) => version.event ? `${version.event} · ${formatDateTime(version.event_at)}` : t('common.notAvailable') },
    { key: 'total', headerKey: 'quotes.total', cell: (version) => <MoneyText value={version.totals.total} /> }
  ];

  const responseColumns: Column<QuoteResponse>[] = [
    { key: 'date', headerKey: 'common.createdAt', cell: (response) => formatDateTime(response.created_at) },
    { key: 'channel', headerKey: 'telegram.channel', cell: (response) => t(`channels.${response.channel}` as TranslationKey) },
    { key: 'decision', headerKey: 'common.status', cell: (response) => t(`decision.${response.decision}` as TranslationKey) },
    { key: 'comment', headerKey: 'quotes.response.comment', cell: (response) => response.comment }
  ];

  const auditColumns: Column<AuditEvent>[] = [
    { key: 'actor', headerKey: 'audit.actor', cell: (event) => event.actor },
    { key: 'action', headerKey: 'audit.action', cell: (event) => event.action },
    { key: 'entity', headerKey: 'audit.entity', cell: (event) => event.entity },
    { key: 'when', headerKey: 'audit.when', cell: (event) => formatDateTime(event.created_at) },
    { key: 'ip', headerKey: 'audit.ip', cell: (event) => event.ip }
  ];

  const tabs: Array<{ key: Tab; labelKey: TranslationKey }> = [
    { key: 'detail', labelKey: 'common.details' },
    { key: 'history', labelKey: 'quotes.history' },
    { key: 'responses', labelKey: 'quotes.response.title' },
    { key: 'audit', labelKey: 'nav.audit' }
  ];

  return (
    <>
      <PageHeader
        titleKey="quotes.detail"
        actions={<StatusBadge status={quote.status} />}
      />
      <section className="card">
        <div className="grid">
          <div><strong>{t('quotes.code')}</strong><div>{quote.code || t('quotes.noNumber')}</div></div>
          <div><strong>{t('quotes.version')}</strong><div>{String(quote.version_number ?? quote.version)}</div></div>
          <div><strong>{t('quotes.customer')}</strong><div>{quote.customer_name || t('common.notAvailable')}</div></div>
          <div><strong>{t('quotes.validUntil')}</strong><div>{formatDate(quote.valid_until)}</div></div>
        </div>
        <div style={{ marginTop: 16 }}><QuoteActions quote={quote} onChanged={setQuote} /></div>
      </section>
      <div className="tabs" role="tablist">
        {tabs.map((entry) => (
          <button key={entry.key} type="button" role="tab" aria-selected={tab === entry.key} className={tab === entry.key ? 'active' : ''} onClick={() => setTab(entry.key)}>
            {t(entry.labelKey)}
          </button>
        ))}
      </div>
      {tab === 'detail' ? (
        <>
          <section className="card">
            <h2>{t('quotes.items')}</h2>
            <DataTable columns={itemColumns} rows={quote.items} rowKey={(item) => item.id} />
          </section>
          {quote.additional_charges.length > 0 ? (
            <section className="card">
              <h2>{t('quotes.additionalCharges')}</h2>
              <DataTable columns={additionalColumns} rows={quote.additional_charges} rowKey={(item) => item.id} />
            </section>
          ) : null}
          <section className="card">
            <h2>{t('quotes.totals')}</h2>
            <div className="summary-row"><span>{t('common.subtotal')}</span><MoneyText value={quote.totals.subtotal} /></div>
            <div className="summary-row"><span>{t('quotes.lineDiscounts')}</span><MoneyText value={quote.totals.line_discounts ?? { amount: '0.00', currency: 'COP' }} /></div>
            <div className="summary-row"><span>{t('quotes.globalDiscount')}</span><MoneyText value={quote.totals.global_discount ?? { amount: '0.00', currency: 'COP' }} /></div>
            <div className="summary-row"><span>{t('quotes.taxableBase')}</span><MoneyText value={quote.totals.taxable_base ?? { amount: '0.00', currency: 'COP' }} /></div>
            {quote.totals.taxes.map((tax, index) => <div className="summary-row" key={`${tax.currency}-${index}`}><span>{t('common.taxes')}</span><MoneyText value={tax} /></div>)}
            <div className="summary-row"><strong>{t('common.total')}</strong><strong><MoneyText value={quote.totals.total} /></strong></div>
          </section>
        </>
      ) : null}
      {tab === 'history' ? <section className="card"><DataTable columns={historyColumns} rows={history} rowKey={(version) => String(version.version)} /></section> : null}
      {tab === 'responses' ? (
        <>
          <section className="card">
            <h2>{t('quotes.response.register')}</h2>
            <div className="row">
              <label className="field">
                <span className="field-label">{t('common.status')}</span>
                <select value={decision} onChange={(event) => setDecision(event.target.value as DecisionType)}>
                  {(['ACEPTAR', 'RECHAZAR', 'AJUSTAR'] as DecisionType[]).map((value) => (
                    <option key={value} value={value}>{t(`decision.${value}` as TranslationKey)}</option>
                  ))}
                </select>
              </label>
              <Field labelKey="quotes.response.comment" value={comment} onChange={(event) => setComment(event.target.value)} />
              <Button onClick={() => void respond.run()} loading={respond.pending}>{t('quotes.response.register')}</Button>
            </div>
          </section>
          <section className="card"><DataTable columns={responseColumns} rows={responses} rowKey={(response) => response.id} /></section>
        </>
      ) : null}
      {tab === 'audit' ? <section className="card"><DataTable columns={auditColumns} rows={audit} rowKey={(event) => event.id} /></section> : null}
    </>
  );
}
