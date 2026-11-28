import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { createCustomer, listCustomers } from '../../api/endpoints';
import type { Customer } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';

export function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState('');
  const [name, setName] = useState('');
  const [document, setDocument] = useState('');
  const [email, setEmail] = useState('');
  const notify = useNotify();

  const load = useCallback(() => {
    void listCustomers(search).then((page) => setCustomers(page.items));
  }, [search]);

  useEffect(() => {
    const timer = setTimeout(load, 200);
    return () => clearTimeout(timer);
  }, [load]);

  const create = useMutation(async () => {
    const customer = await createCustomer({ name, document, email });
    setCustomers((current) => [customer, ...current]);
    setName('');
    setDocument('');
    setEmail('');
    notify.success(t('customers.saved'));
  });

  const columns: Column<Customer>[] = [
    { key: 'name', headerKey: 'customers.name', cell: (customer) => <Link to={`/clientes/${customer.id}`}>{customer.name}</Link> },
    { key: 'document', headerKey: 'customers.document', cell: (customer) => customer.document },
    { key: 'email', headerKey: 'customers.email', cell: (customer) => customer.email },
    { key: 'telegram', headerKey: 'customers.telegram', cell: (customer) => t(customer.telegram_linked ? 'customers.telegramLink.linked' : 'customers.telegramLink.notLinked') },
    { key: 'created', headerKey: 'common.createdAt', cell: (customer) => formatDate(customer.created_at) }
  ];

  return (
    <>
      <PageHeader titleKey="customers.title" subtitleKey="customers.subtitle" />
      <section className="card">
        <h2>{t('customers.new')}</h2>
        <div className="row">
          <Field labelKey="customers.name" value={name} onChange={(event) => setName(event.target.value)} />
          <Field labelKey="customers.document" value={document} onChange={(event) => setDocument(event.target.value)} />
          <Field labelKey="customers.email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
          <Button onClick={() => void create.run()} loading={create.pending}>{t('common.create')}</Button>
        </div>
      </section>
      <section className="card">
        <div className="row" style={{ marginBottom: 14 }}>
          <Field labelKey="common.search" value={search} onChange={(event) => setSearch(event.target.value)} />
        </div>
        <DataTable columns={columns} rows={customers} rowKey={(customer) => customer.id} />
      </section>
    </>
  );
}
