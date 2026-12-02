import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getMetrics, listCustomers, listUsers, type QuoteReportFilters } from '../../api/endpoints';
import type { Customer, Metrics, QuoteReportItem, User } from '../../api/types';
import { useSession } from '../../app/SessionProvider';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { StatusChart } from './StatusChart';
import { formatDate, formatPercent } from '../../i18n/format';
import { t, type TranslationKey } from '../../i18n/es';

type ReportForm = {
  fromDate: string;
  toDate: string;
  customerId: string;
  sellerId: string;
  status: string;
  minTotal: string;
  maxTotal: string;
};

const emptyForm: ReportForm = {
  fromDate: '',
  toDate: '',
  customerId: '',
  sellerId: '',
  status: '',
  minTotal: '',
  maxTotal: ''
};

function cents(value: string): number | undefined {
  if (!value.trim()) return undefined;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? Math.round(parsed * 100) : undefined;
}

export function ReportsPage() {
  const { session } = useSession();
  const [form, setForm] = useState<ReportForm>(emptyForm);
  const [filters, setFilters] = useState<QuoteReportFilters>({ page: 1, pageSize: 50 });
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const isAdmin = session?.user.role === 'ADMIN' || session?.user.role === 'BUSINESS_ADMIN';

  useEffect(() => {
    void listCustomers().then((page) => setCustomers(page.items)).catch(() => setLoadError(true));
    if (isAdmin) void listUsers().then((page) => setUsers(page.items)).catch(() => setLoadError(true));
  }, [isAdmin]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(false);
    void getMetrics(filters).then((result) => {
      if (active) setMetrics(result);
    }).catch(() => {
      if (active) {
        setMetrics(null);
        setLoadError(true);
      }
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [filters]);

  function applyFilters() {
    setFilters({
      fromDate: form.fromDate || undefined,
      toDate: form.toDate || undefined,
      customerId: form.customerId || undefined,
      sellerId: isAdmin ? form.sellerId || undefined : undefined,
      status: form.status || undefined,
      minTotalCents: cents(form.minTotal),
      maxTotalCents: cents(form.maxTotal),
      page: 1,
      pageSize: 50
    });
  }

  const columns: Column<QuoteReportItem>[] = [
    { key: 'quote', headerKey: 'quotes.code', cell: (row) => <Link to={`/cotizaciones/${row.id}`}>{row.id.slice(0, 8)}</Link> },
    { key: 'customer', headerKey: 'reports.customer', cell: (row) => customers.find((customer) => customer.id === row.customer_id)?.name ?? row.customer_id },
    { key: 'seller', headerKey: 'reports.seller', cell: (row) => users.find((user) => user.id === row.seller_id)?.name ?? (isAdmin ? row.seller_id : session?.user.name ?? '') },
    { key: 'status', headerKey: 'common.status', cell: (row) => <StatusBadge status={row.status} /> },
    { key: 'total', headerKey: 'quotes.total', cell: (row) => <MoneyText value={row.total} /> },
    { key: 'created', headerKey: 'common.createdAt', cell: (row) => formatDate(row.created_at) }
  ];

  const totalPages = metrics ? Math.max(1, Math.ceil(metrics.total_matching / Math.max(1, metrics.page_size))) : 1;

  return (
    <>
      <PageHeader titleKey="reports.title" subtitleKey="reports.subtitle" />
      <section className="card">
        <h2>{t('reports.filters')}</h2>
        <div className="grid">
          <Field labelKey="reports.fromDate" type="date" value={form.fromDate} onChange={(event) => setForm({ ...form, fromDate: event.target.value })} />
          <Field labelKey="reports.toDate" type="date" value={form.toDate} onChange={(event) => setForm({ ...form, toDate: event.target.value })} />
          <label className="field">
            <span className="field-label">{t('reports.customer')}</span>
            <select value={form.customerId} onChange={(event) => setForm({ ...form, customerId: event.target.value })}>
              <option value="">{t('common.all')}</option>
              {customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.name}</option>)}
            </select>
          </label>
          {isAdmin ? (
            <label className="field">
              <span className="field-label">{t('reports.seller')}</span>
              <select value={form.sellerId} onChange={(event) => setForm({ ...form, sellerId: event.target.value })}>
                <option value="">{t('common.all')}</option>
                {users.filter((user) => user.role === 'SELLER').map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}
              </select>
            </label>
          ) : null}
          <label className="field">
            <span className="field-label">{t('common.status')}</span>
            <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value })}>
              <option value="">{t('common.all')}</option>
              {(['BORRADOR', 'EMITIDA', 'ENVIADA', 'VISTA', 'ACEPTADA', 'RECHAZADA', 'AJUSTE_SOLICITADO', 'VENCIDA', 'REEMPLAZADA', 'ANULADA', 'CONVERTIDA'] as const).map((status) => (
                <option key={status} value={status}>{t(`status.${status}` as TranslationKey)}</option>
              ))}
            </select>
          </label>
          <Field labelKey="reports.minTotal" type="number" min="0" step="0.01" value={form.minTotal} onChange={(event) => setForm({ ...form, minTotal: event.target.value })} />
          <Field labelKey="reports.maxTotal" type="number" min="0" step="0.01" value={form.maxTotal} onChange={(event) => setForm({ ...form, maxTotal: event.target.value })} />
        </div>
        <div className="page-actions" style={{ marginTop: 16 }}>
          <Button onClick={applyFilters}>{t('reports.applyFilters')}</Button>
        </div>
      </section>
      {loading ? <div className="loading">{t('common.loading')}</div> : null}
      {loadError ? <section className="card" role="alert">{t('common.error')}</section> : null}
      {!loading && metrics ? (
        <>
          <section className="grid">
            <div className="card"><strong>{t('reports.quotesIssued')}</strong><div>{metrics.quotes_issued}</div></div>
            <div className="card"><strong>{t('reports.conversionRate')}</strong><div>{formatPercent(metrics.conversion_rate)}</div></div>
            <div className="card"><strong>{t('reports.averageAmount')}</strong><div>{metrics.average_amount.amount === '0.00' ? t('common.notAvailable') : <MoneyText value={metrics.average_amount} />}</div></div>
            <div className="card"><strong>{t('reports.expired')}</strong><div>{metrics.expired}</div></div>
            <div className="card"><strong>{t('reports.pending')}</strong><div>{metrics.pending}</div></div>
          </section>
          <section className="card">
            <h2>{t('reports.byStatus')}</h2>
            {metrics.by_status.length === 0 ? <p>{t('reports.noData')}</p> : null}
            {metrics.by_status.length > 0 ? (
              <StatusChart items={metrics.by_status.map((row) => ({
                status: row.status,
                label: t(`status.${row.status}` as TranslationKey),
                count: row.count
              }))} />
            ) : null}
          </section>
          <section className="card">
            <h2>{t('reports.quoteDetails')}</h2>
            <p>{t('reports.matchingQuotes', { total: metrics.total_matching })}</p>
            <DataTable columns={columns} rows={metrics.quote_rows} rowKey={(row) => row.id} />
            <div className="page-actions">
              <Button variant="secondary" disabled={metrics.page <= 1} onClick={() => setFilters({ ...filters, page: metrics.page - 1 })}>{t('common.previous')}</Button>
              <span>{t('common.page')} {metrics.page} {t('common.of')} {totalPages}</span>
              <Button variant="secondary" disabled={metrics.page >= totalPages} onClick={() => setFilters({ ...filters, page: metrics.page + 1 })}>{t('common.next')}</Button>
            </div>
          </section>
        </>
      ) : null}
    </>
  );
}
