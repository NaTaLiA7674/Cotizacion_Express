import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getCustomer, listQuotes, updateCustomer, type CustomerInput } from '../../api/endpoints';
import type { Customer, CustomerType, Quote } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { MoneyText } from '../../components/MoneyText';
import { StatusBadge } from '../../components/StatusBadge';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';
import { TelegramLink } from './TelegramLink';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';

export function CustomerDetailPage() {
  const { id = '' } = useParams();
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [form, setForm] = useState<CustomerInput | null>(null);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const notify = useNotify();

  useEffect(() => {
    void getCustomer(id).then((value) => {
      setCustomer(value);
      setForm({
        name: value.name,
        customerType: value.customer_type,
        document: value.document,
        email: value.email,
        phone: value.phone,
        address: value.address
      });
    });
    void listQuotes().then((page) => {
      setQuotes(page.items.filter((quote) => quote.customer_id === id));
    });
  }, [id]);

  const save = useMutation(async () => {
    if (!form) return;
    const updated = await updateCustomer(id, form);
    setCustomer(updated);
    setForm({
      name: updated.name,
      customerType: updated.customer_type,
      document: updated.document,
      email: updated.email,
      phone: updated.phone,
      address: updated.address
    });
    notify.success(t('customers.saved'));
  });

  if (!customer || !form) return <div className="loading">{t('common.loading')}</div>;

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
        <h2>{t('common.edit')} · {customer.name}</h2>
        <div className="grid">
          <Field labelKey="customers.name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
          <label className="field">
            <span className="field-label">{t('customers.type')}</span>
            <select value={form.customerType} onChange={(event) => setForm({ ...form, customerType: event.target.value as CustomerType })}>
              <option value="PERSONA">{t('customers.types.PERSONA')}</option>
              <option value="EMPRESA">{t('customers.types.EMPRESA')}</option>
            </select>
          </label>
          <Field labelKey="customers.document" value={form.document} onChange={(event) => setForm({ ...form, document: event.target.value })} />
          <Field labelKey="customers.email" type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
          <Field labelKey="customers.phone" value={form.phone ?? ''} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
          <Field labelKey="customers.address" value={form.address ?? ''} onChange={(event) => setForm({ ...form, address: event.target.value })} />
        </div>
        <div className="page-actions" style={{ marginTop: 16 }}>
          <Button onClick={() => void save.run()} loading={save.pending}>{t('common.save')}</Button>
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
