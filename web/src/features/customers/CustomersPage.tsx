import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { createCustomer, listCustomers, type CustomerInput } from '../../api/endpoints';
import type { Customer, CustomerType } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { useSession } from '../../app/SessionProvider';
import { formatDate } from '../../i18n/format';
import { t } from '../../i18n/es';

export function CustomersPage() {
  const { session } = useSession();
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState('');
  const [name, setName] = useState('');
  const [customerType, setCustomerType] = useState<CustomerType>('PERSONA');
  const [document, setDocument] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const notify = useNotify();
  const canRegisterCustomers = session?.user.role === 'SELLER';

  const load = useCallback(() => {
    void listCustomers(search).then((page) => setCustomers(page.items));
  }, [search]);

  useEffect(() => {
    const timer = setTimeout(load, 200);
    return () => clearTimeout(timer);
  }, [load]);

  const create = useMutation(async () => {
    const customer = await createCustomer({ name, customerType, document, email, phone, address });
    setCustomers((current) => [customer, ...current]);
    setName('');
    setCustomerType('PERSONA');
    setDocument('');
    setEmail('');
    setPhone('');
    setAddress('');
    notify.success(t('customers.saved'));
  });

  const columns: Column<Customer>[] = [
    { key: 'name', headerKey: 'customers.name', cell: (customer) => <Link to={`/clientes/${customer.id}`}>{customer.name}</Link> },
    { key: 'type', headerKey: 'customers.type', cell: (customer) => t(`customers.types.${customer.customer_type}`) },
    { key: 'document', headerKey: 'customers.document', cell: (customer) => customer.document },
    { key: 'email', headerKey: 'customers.email', cell: (customer) => customer.email },
    { key: 'telegram', headerKey: 'customers.telegram', cell: (customer) => t(customer.telegram_linked ? 'customers.telegramLink.linked' : 'customers.telegramLink.notLinked') },
    { key: 'created', headerKey: 'common.createdAt', cell: (customer) => formatDate(customer.created_at) }
  ];

  return (
    <>
      <PageHeader titleKey="customers.title" subtitleKey="customers.subtitle" />
      {canRegisterCustomers ? (
        <section className="card management-form">
          <h2>{t('customers.new')}</h2>
          <div className="row">
            <Field labelKey="customers.name" value={name} onChange={(event) => setName(event.target.value)} />
            <label className="field">
              <span className="field-label">{t('customers.type')}</span>
              <select value={customerType} onChange={(event) => setCustomerType(event.target.value as CustomerType)}>
                <option value="PERSONA">{t('customers.types.PERSONA')}</option>
                <option value="EMPRESA">{t('customers.types.EMPRESA')}</option>
              </select>
            </label>
            <Field labelKey="customers.document" value={document} onChange={(event) => setDocument(event.target.value)} />
            <Field labelKey="customers.email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
            <Field labelKey="customers.phone" value={phone} onChange={(event) => setPhone(event.target.value)} />
            <Field labelKey="customers.address" value={address} onChange={(event) => setAddress(event.target.value)} />
            <Button onClick={() => void create.run()} loading={create.pending} disabled={!name.trim()}>{t('common.create')}</Button>
          </div>
        </section>
      ) : null}
      <section className="card management-table">
        <div className="row" style={{ marginBottom: 14 }}>
          <Field labelKey="common.search" value={search} onChange={(event) => setSearch(event.target.value)} />
        </div>
        <DataTable columns={columns} rows={customers} rowKey={(customer) => customer.id} />
      </section>
    </>
  );
}
