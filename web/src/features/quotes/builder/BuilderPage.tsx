import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createQuote, listCatalog, listCustomers } from '../../../api/endpoints';
import type { CatalogItem, Customer, Money, QuoteItem } from '../../../api/types';
import { Button } from '../../../components/Button';
import { DataTable, type Column } from '../../../components/DataTable';
import { Field } from '../../../components/Field';
import { MoneyText } from '../../../components/MoneyText';
import { useMutation } from '../../../components/useMutation';
import { useNotify } from '../../../components/ToastProvider';
import { useSession } from '../../../app/SessionProvider';
import { t } from '../../../i18n/es';

type DraftItem = Pick<QuoteItem, 'id' | 'catalog_item_id' | 'description' | 'quantity' | 'unit_price' | 'discount' | 'line_total'>;

function defaultValidUntil(): string {
  const date = new Date();
  date.setUTCDate(date.getUTCDate() + 15);
  return date.toISOString().slice(0, 10);
}

export function BuilderPage() {
  const navigate = useNavigate();
  const notify = useNotify();
  const { session } = useSession();
  const [step, setStep] = useState(0);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [catalog, setCatalog] = useState<CatalogItem[]>([]);
  const [customerId, setCustomerId] = useState('');
  const [selectedItemId, setSelectedItemId] = useState('');
  const [items, setItems] = useState<DraftItem[]>([]);
  const [notesInternal, setNotesInternal] = useState('');
  const [notesPublic, setNotesPublic] = useState('');
  const [validUntil, setValidUntil] = useState(defaultValidUntil());

  useEffect(() => {
    void Promise.all([listCustomers(), listCatalog()]).then(([customerPage, catalogData]) => {
      setCustomers(customerPage.items);
      setCatalog(catalogData.items);
      setSelectedItemId(catalogData.items[0]?.id ?? '');
      setCustomerId(customerPage.items[0]?.id ?? '');
    });
  }, []);

  function addItem() {
    const source = catalog.find((item) => item.id === selectedItemId);
    if (!source) return;
    const zero: Money = { amount: '0', currency: source.unit_price.currency };
    setItems((current) => [...current, {
      id: `draft-${current.length + 1}`,
      catalog_item_id: source.id,
      description: source.name,
      quantity: '1',
      unit_price: source.unit_price,
      discount: zero,
      line_total: zero
    }]);
  }

  const save = useMutation(async () => {
    const quote = await createQuote({
      customerId,
      sellerId: session?.user.id ?? '',
      items,
      notesInternal,
      notesPublic,
      validUntil
    });
    notify.success(t('quotes.draftSaved'));
    navigate(`/cotizaciones/${quote.id}`);
  });

  const columns: Column<DraftItem>[] = [
    { key: 'description', headerKey: 'catalog.name', cell: (item) => item.description },
    {
      key: 'quantity',
      headerKey: 'quotes.quantity',
      cell: (item, index) => (
        <input
          aria-label={t('quotes.quantity')}
          type="number"
          min="1"
          value={item.quantity}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, quantity: event.target.value } : row))}
        />
      )
    },
    { key: 'unitPrice', headerKey: 'quotes.unitPrice', cell: (item) => <MoneyText value={item.unit_price} /> },
    {
      key: 'discount',
      headerKey: 'quotes.discount',
      cell: (item, index) => (
        <input
          aria-label={t('quotes.discount')}
          inputMode="decimal"
          value={item.discount.amount}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, discount: { ...row.discount, amount: event.target.value } } : row))}
        />
      )
    },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (_item, index) => <Button variant="danger" className="btn-sm" onClick={() => setItems((current) => current.filter((_, i) => i !== index))}>{t('quotes.removeItem')}</Button>
    }
  ];

  const steps = ['quotes.steps.customer', 'quotes.steps.items', 'quotes.steps.review'] as const;

  return (
    <>
      <div className="steps">
        {steps.map((key, index) => <span key={key} className={`step ${index === step ? 'current' : ''}`}>{t(key)}</span>)}
      </div>
      {step === 0 ? (
        <section className="card">
          <h2>{t('quotes.steps.customer')}</h2>
          <label className="field">
            <span className="field-label">{t('quotes.selectCustomer')}</span>
            <select value={customerId} onChange={(event) => setCustomerId(event.target.value)}>
              {customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.name}</option>)}
            </select>
          </label>
          <div className="page-actions" style={{ marginTop: 16 }}>
            <Button onClick={() => setStep(1)} disabled={!customerId}>{t('quotes.continue')}</Button>
          </div>
        </section>
      ) : null}
      {step === 1 ? (
        <section className="card">
          <h2>{t('quotes.items')}</h2>
          <div className="row">
            <label className="field">
              <span className="field-label">{t('common.items')}</span>
              <select value={selectedItemId} onChange={(event) => setSelectedItemId(event.target.value)}>
                {catalog.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
            <Button variant="secondary" onClick={addItem}>{t('quotes.addItem')}</Button>
          </div>
          <DataTable columns={columns} rows={items} rowKey={(item) => item.id} />
          <div className="page-actions">
            <Button variant="secondary" onClick={() => setStep(0)}>{t('quotes.back')}</Button>
            <Button onClick={() => setStep(2)} disabled={items.length === 0}>{t('quotes.continue')}</Button>
          </div>
        </section>
      ) : null}
      {step === 2 ? (
        <section className="card">
          <h2>{t('quotes.steps.review')}</h2>
          <div className="grid">
            <Field labelKey="quotes.validUntil" type="date" value={validUntil} onChange={(event) => setValidUntil(event.target.value)} />
          </div>
          <div style={{ marginTop: 16 }}>
            <Field labelKey="quotes.notes" multiline value={notesInternal} onChange={(event) => setNotesInternal(event.target.value)} />
          </div>
          <div style={{ marginTop: 16 }}>
            <Field labelKey="quotes.publicNotes" multiline value={notesPublic} onChange={(event) => setNotesPublic(event.target.value)} />
          </div>
          <div className="summary-row"><span>{t('quotes.customer')}</span><span>{customers.find((customer) => customer.id === customerId)?.name ?? ''}</span></div>
          <div className="summary-row"><span>{t('common.items')}</span><span>{String(items.length)}</span></div>
          <div className="page-actions" style={{ marginTop: 16 }}>
            <Button variant="secondary" onClick={() => setStep(1)}>{t('quotes.back')}</Button>
            <Button onClick={() => void save.run()} loading={save.pending}>{t('common.save')}</Button>
          </div>
        </section>
      ) : null}
    </>
  );
}
