import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getCustomer, listQuotes } from '../../api/endpoints';
import type { Customer, Quote } from '../../api/types';
import { DataTable, type Column } from '../../components/DataTable';
import { PageHeader } from '../../components/PageHeader';
import { MoneyText } from '../../components/MoneyText';
import { StatusBadge } from '../../components/StatusBadge';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';
import { TelegramLink } from './TelegramLink';

export function CustomerDetailPage() {
  const { id = '' } = useParams();
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [quotes, setQuotes] = useState<Quote[]>([]);

  useEffect(() => {
    void getCustomer(id).then(setCustomer);
    void listQuotes().then((page) => {
      setQuotes(page.items.filter((quote) => quote.customer_id === id));
    });
  }, [id]);

  if (!customer) return <div className="loading">{t('common.loading')}</div>;

  const columns: Column<Quote>[] = [
    { key: 'code', headerKey: 'quotes.code', cell: (quote) => <Link to={`/cotizaciones/${quote.id}`}>{quote.code || quote.id}</Link> },
    { key: 'status', headerKey: 'common.status', cell: (quote) => <StatusBadge status={quote.status} /> },
    { key: 'total', headerKey: 'quotes.total', cell: (quote) => <MoneyText value={quote.totals.total} /> },
    { key: 'date', headerKey: 'common.createdAt', cell: (quote) => formatDate(quote.created_at) }
  ];

  return (
    <>
      <PageHeader titleKey="customers.detail.title" />
      <section className="card">
        <h2>{customer.name}</h2>
        <div className="grid">
          <div><strong>{t('customers.document')}</strong><div>{customer.document}</div></div>
          <div><strong>{t('customers.email')}</strong><div>{customer.email}</div></div>
          <div><strong>{t('customers.phone')}</strong><div>{customer.phone}</div></div>
          <div><strong>{t('customers.address')}</strong><div>{customer.address}</div></div>
        </div>
      </section>
      <TelegramLink customerId={customer.id} />
      <section className="card">
        <h2>{t('customers.detail.quotes')}</h2>
        <DataTable columns={columns} rows={quotes} rowKey={(quote) => quote.id} />
      </section>
    </>
  );
}
