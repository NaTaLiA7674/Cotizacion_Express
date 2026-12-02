import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { duplicateQuote, listQuotes } from '../../../api/endpoints';
import type { Quote, QuoteStatus } from '../../../api/types';
import { Button } from '../../../components/Button';
import { DataTable, type Column } from '../../../components/DataTable';
import { Field } from '../../../components/Field';
import { MoneyText } from '../../../components/MoneyText';
import { PageHeader } from '../../../components/PageHeader';
import { StatusBadge } from '../../../components/StatusBadge';
import { useMutation } from '../../../components/useMutation';
import { useNotify } from '../../../components/ToastProvider';
import { formatDate } from '../../../i18n/format';
import { t, type TranslationKey } from '../../../i18n/es';
import { useSession } from '../../../app/SessionProvider';

const statuses: QuoteStatus[] = [
  'BORRADOR', 'EMITIDA', 'ENVIADA', 'VISTA', 'ACEPTADA', 'RECHAZADA',
  'AJUSTE_SOLICITADO', 'VENCIDA', 'REEMPLAZADA', 'ANULADA', 'CONVERTIDA'
];

export function QuotesPage() {
  const { session } = useSession();
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const notify = useNotify();
  const canCreateQuotes = session?.user.role === 'SELLER';

  const load = useCallback(() => {
    void listQuotes(search, status).then((page) => setQuotes(page.items));
  }, [search, status]);

  useEffect(() => {
    const timer = setTimeout(load, 200);
    return () => clearTimeout(timer);
  }, [load]);

  const duplicate = useMutation(async (quote: Quote) => {
    const created = await duplicateQuote(quote);
    setQuotes((current) => [created, ...current]);
    notify.success(t('quotes.duplicated'));
  });

  const columns: Column<Quote>[] = [
    { key: 'code', headerKey: 'quotes.code', cell: (quote) => <Link to={`/cotizaciones/${quote.id}`}>{quote.code || t('quotes.noNumber')}</Link> },
    { key: 'customer', headerKey: 'quotes.customer', cell: (quote) => quote.customer_name },
    { key: 'status', headerKey: 'common.status', cell: (quote) => <StatusBadge status={quote.status} /> },
    { key: 'total', headerKey: 'quotes.total', cell: (quote) => <MoneyText value={quote.totals.total} /> },
    { key: 'version', headerKey: 'quotes.version', cell: (quote) => String(quote.version_number ?? quote.version) },
    { key: 'valid', headerKey: 'quotes.validUntil', cell: (quote) => formatDate(quote.valid_until) },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (quote) => (
        <div className="actions-cell">
          <Link className="btn btn-secondary btn-sm" to={`/cotizaciones/${quote.id}`}>{t('common.view')}</Link>
          {canCreateQuotes ? <Button variant="secondary" className="btn-sm" onClick={() => void duplicate.run(quote)} loading={duplicate.pending}>{t('quotes.duplicate')}</Button> : null}
        </div>
      )
    }
  ];

  return (
    <>
      <PageHeader
        titleKey="quotes.title"
        subtitleKey="quotes.subtitle"
        actions={canCreateQuotes ? <Link className="btn" to="/cotizaciones/nueva">{t('quotes.new')}</Link> : null}
      />
      <section className="card">
        <div className="row">
          <Field labelKey="common.search" value={search} onChange={(event) => setSearch(event.target.value)} />
          <label className="field">
            <span className="field-label">{t('common.status')}</span>
            <select value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">{t('common.all')}</option>
              {statuses.map((value) => <option key={value} value={value}>{t(`status.${value}` as TranslationKey)}</option>)}
            </select>
          </label>
        </div>
      </section>
      <section className="card"><DataTable columns={columns} rows={quotes} rowKey={(quote) => quote.id} /></section>
    </>
  );
}
