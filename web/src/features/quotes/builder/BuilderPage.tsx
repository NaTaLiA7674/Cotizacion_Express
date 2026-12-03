import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createQuote, getTenantSettings, listCatalog, listCustomers, previewQuote } from '../../../api/endpoints';
import type { QuoteAdditionalChargeInput, QuoteDraftInput, QuoteDraftLineInput } from '../../../api/endpoints';
import type { CatalogItem, Customer, Money, Tax, Totals } from '../../../api/types';
import { useSession } from '../../../app/SessionProvider';
import { Button } from '../../../components/Button';
import { DataTable, type Column } from '../../../components/DataTable';
import { Field } from '../../../components/Field';
import { MoneyText } from '../../../components/MoneyText';
import { useMutation } from '../../../components/useMutation';
import { useNotify } from '../../../components/ToastProvider';
import { t } from '../../../i18n/es';

type DraftItem = QuoteDraftLineInput & { id: string };
type DraftCharge = QuoteAdditionalChargeInput & { id: string };

function defaultValidUntil(days = 15): string {
  const dateParts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Bogota',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  }).formatToParts(new Date());
  const year = dateParts.find((entry) => entry.type === 'year')?.value;
  const month = dateParts.find((entry) => entry.type === 'month')?.value;
  const day = dateParts.find((entry) => entry.type === 'day')?.value;
  if (!year || !month || !day) throw new Error('No fue posible calcular la fecha en America/Bogota');
  const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day) + days));
  return date.toISOString().slice(0, 10);
}

function money(amount: string, currency = 'COP'): Money {
  return { amount, currency };
}

export function BuilderPage() {
  const navigate = useNavigate();
  const notify = useNotify();
  const notifyRef = useRef(notify);
  notifyRef.current = notify;
  const { session } = useSession();
  const [step, setStep] = useState(0);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [catalog, setCatalog] = useState<CatalogItem[]>([]);
  const [taxes, setTaxes] = useState<Tax[]>([]);
  const [customerId, setCustomerId] = useState('');
  const [selectedItemId, setSelectedItemId] = useState('');
  const [items, setItems] = useState<DraftItem[]>([]);
  const [charges, setCharges] = useState<DraftCharge[]>([]);
  const [discountPresets, setDiscountPresets] = useState<string[]>([]);
  const [manualDescription, setManualDescription] = useState('');
  const [manualUnit, setManualUnit] = useState('unidad');
  const [manualPrice, setManualPrice] = useState('');
  const [manualTaxRate, setManualTaxRate] = useState('0.00');
  const [chargeDescription, setChargeDescription] = useState('');
  const [chargeAmount, setChargeAmount] = useState('');
  const [chargeTaxable, setChargeTaxable] = useState(false);
  const [chargeTaxRate, setChargeTaxRate] = useState('0.00');
  const [globalDiscount, setGlobalDiscount] = useState('0.00');
  const [notesInternal, setNotesInternal] = useState('');
  const [notesPublic, setNotesPublic] = useState('');
  const [validUntil, setValidUntil] = useState(defaultValidUntil());
  const [previewTotals, setPreviewTotals] = useState<Totals | null>(null);
  const [previewError, setPreviewError] = useState('');
  const [previewLoading, setPreviewLoading] = useState(false);

  useEffect(() => {
    let active = true;
    void Promise.allSettled([listCustomers(), listCatalog(), getTenantSettings()]).then(([customersResult, catalogResult, settingsResult]) => {
      if (!active) return;
      if (customersResult.status === 'fulfilled') {
        setCustomers(customersResult.value.items);
        setCustomerId(customersResult.value.items[0]?.id ?? '');
      } else {
        notifyRef.current.error(customersResult.reason);
      }
      if (catalogResult.status === 'fulfilled') {
        setCatalog(catalogResult.value.items);
        setTaxes(catalogResult.value.taxes.filter((tax) => tax.active));
        setSelectedItemId(catalogResult.value.items[0]?.id ?? '');
      } else {
        notifyRef.current.error(catalogResult.reason);
      }
      if (settingsResult.status === 'fulfilled') {
        setDiscountPresets(settingsResult.value.discount_presets);
        setValidUntil(defaultValidUntil(settingsResult.value.quote_validity_days));
      }
    });
    return () => {
      active = false;
    };
  }, []);

  const draftInput = useMemo<QuoteDraftInput>(() => ({
    customerId,
    sellerId: session?.user.id ?? '',
    items: items.map(({ id: _id, ...item }) => item),
    additionalCharges: charges.map(({ id: _id, ...charge }) => charge),
    globalDiscount,
    notesInternal,
    notesPublic,
    validUntil
  }), [customerId, session?.user.id, items, charges, globalDiscount, notesInternal, notesPublic, validUntil]);

  useEffect(() => {
    if (step !== 2 || !customerId || !draftInput.sellerId || items.length === 0) {
      setPreviewTotals(null);
      setPreviewError('');
      setPreviewLoading(false);
      return;
    }

    let active = true;
    setPreviewLoading(true);
    setPreviewError('');
    const timer = window.setTimeout(() => {
      void previewQuote(draftInput).then((totals) => {
        if (active) setPreviewTotals(totals);
      }).catch((error: unknown) => {
        if (!active) return;
        setPreviewTotals(null);
        setPreviewError(error instanceof Error ? error.message : t('common.error'));
      }).finally(() => {
        if (active) setPreviewLoading(false);
      });
    }, 250);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [step, customerId, draftInput, items.length]);

  function addCatalogItem() {
    const source = catalog.find((item) => item.id === selectedItemId);
    if (!source) return;
    const defaultTax = taxes.find((tax) => tax.id === source.default_tax_id);
    setItems((current) => [...current, {
      id: `draft-${Date.now()}-${current.length}`,
      catalogItemId: source.id,
      description: source.description || source.name,
      unit: source.unit,
      quantity: 1,
      unitPrice: source.unit_price,
      discountType: 'PERCENT',
      discountValue: '0.00',
      taxRate: defaultTax?.rate ?? '0.00'
    }]);
  }

  function addManualItem() {
    if (!manualDescription.trim() || !manualUnit.trim() || Number(manualPrice) < 0 || !Number.isFinite(Number(manualPrice))) return;
    setItems((current) => [...current, {
      id: `manual-${Date.now()}-${current.length}`,
      catalogItemId: null,
      description: manualDescription.trim(),
      unit: manualUnit.trim(),
      quantity: 1,
      unitPrice: money(Number(manualPrice).toFixed(2)),
      discountType: 'PERCENT',
      discountValue: '0.00',
      taxRate: manualTaxRate
    }]);
    setManualDescription('');
    setManualPrice('');
  }

  function addCharge() {
    if (!chargeDescription.trim() || !Number.isFinite(Number(chargeAmount)) || Number(chargeAmount) <= 0) return;
    setCharges((current) => [...current, {
      id: `charge-${Date.now()}-${current.length}`,
      description: chargeDescription.trim(),
      amount: Number(chargeAmount).toFixed(2),
      taxable: chargeTaxable,
      taxRate: chargeTaxable ? chargeTaxRate : '0.00'
    }]);
    setChargeDescription('');
    setChargeAmount('');
  }

  const save = useMutation(async () => {
    const quote = await createQuote(draftInput);
    notify.success(t('quotes.draftSaved'));
    navigate(`/cotizaciones/${quote.id}`);
  });

  const columns: Column<DraftItem>[] = [
    {
      key: 'description',
      headerKey: 'catalog.description',
      cell: (item, index) => (
        <input
          aria-label={t('catalog.description')}
          value={item.description}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, description: event.target.value } : row))}
        />
      )
    },
    {
      key: 'unit',
      headerKey: 'catalog.unit',
      cell: (item, index) => (
        <input
          aria-label={t('catalog.unit')}
          value={item.unit}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, unit: event.target.value } : row))}
        />
      )
    },
    {
      key: 'quantity',
      headerKey: 'quotes.quantity',
      cell: (item, index) => (
        <input
          aria-label={t('quotes.quantity')}
          type="number"
          min="1"
          step="1"
          value={item.quantity}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, quantity: Math.max(1, Number(event.target.value) || 1) } : row))}
        />
      )
    },
    {
      key: 'unitPrice',
      headerKey: 'quotes.unitPrice',
      cell: (item, index) => (
        <input
          aria-label={t('quotes.unitPrice')}
          inputMode="decimal"
          value={item.unitPrice.amount}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, unitPrice: money(event.target.value, row.unitPrice.currency) } : row))}
        />
      )
    },
    {
      key: 'discount',
      headerKey: 'quotes.discount',
      cell: (item, index) => (
        <select
          aria-label={t('quotes.discount')}
          value={item.discountValue}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, discountType: 'PERCENT', discountValue: event.target.value } : row))}
        >
          <option value="0.00">0%</option>
          {discountPresets.filter((preset) => Number(preset) > 0).map((preset) => (
            <option key={preset} value={preset}>{preset}%</option>
          ))}
        </select>
      )
    },
    {
      key: 'tax',
      headerKey: 'catalog.defaultTax',
      cell: (item, index) => (
        <select
          aria-label={t('catalog.defaultTax')}
          value={item.taxRate}
          onChange={(event) => setItems((current) => current.map((row, i) => i === index ? { ...row, taxRate: event.target.value } : row))}
        >
          <option value="0.00">{t('quotes.noTax')}</option>
          {[...new Set(taxes.map((tax) => tax.rate))].map((rate) => (
            <option key={rate} value={rate}>{rate}%</option>
          ))}
        </select>
      )
    },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (item, index) => (
        <div className="row">
          <Button variant="secondary" className="btn-sm" disabled={index === 0} onClick={() => setItems((current) => {
            const next = [...current];
            [next[index - 1], next[index]] = [next[index], next[index - 1]];
            return next;
          })}>{t('quotes.moveUp')}</Button>
          <Button variant="secondary" className="btn-sm" disabled={index === items.length - 1} onClick={() => setItems((current) => {
            const next = [...current];
            [next[index], next[index + 1]] = [next[index + 1], next[index]];
            return next;
          })}>{t('quotes.moveDown')}</Button>
          <Button variant="danger" className="btn-sm" onClick={() => setItems((current) => current.filter((row) => row.id !== item.id))}>{t('quotes.removeItem')}</Button>
        </div>
      )
    }
  ];

  const chargeColumns: Column<DraftCharge>[] = [
    { key: 'description', headerKey: 'quotes.additionalCharge', cell: (charge) => charge.description },
    { key: 'amount', headerKey: 'quotes.amount', cell: (charge) => <MoneyText value={money(charge.amount)} /> },
    { key: 'tax', headerKey: 'catalog.defaultTax', cell: (charge) => charge.taxable ? `${charge.taxRate}%` : t('quotes.noTax') },
    { key: 'actions', headerKey: 'common.actions', cell: (charge) => <Button variant="danger" className="btn-sm" onClick={() => setCharges((current) => current.filter((row) => row.id !== charge.id))}>{t('common.delete')}</Button> }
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
        <>
          <section className="card">
            <h2>{t('quotes.items')}</h2>
            <div className="quote-catalog-picker">
              <label className="field">
                <span className="field-label">{t('common.items')}</span>
                <select value={selectedItemId} onChange={(event) => setSelectedItemId(event.target.value)}>
                  {catalog.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                </select>
              </label>
              <Button variant="secondary" onClick={addCatalogItem} disabled={!selectedItemId}>{t('quotes.addItem')}</Button>
            </div>
            <div className="quote-entry-grid" style={{ marginTop: 12 }}>
              <Field labelKey="catalog.description" value={manualDescription} onChange={(event) => setManualDescription(event.target.value)} />
              <Field labelKey="catalog.unit" value={manualUnit} onChange={(event) => setManualUnit(event.target.value)} />
              <Field labelKey="quotes.unitPrice" inputMode="decimal" value={manualPrice} onChange={(event) => setManualPrice(event.target.value)} />
              <label className="field">
                <span className="field-label">{t('catalog.defaultTax')}</span>
                <select value={manualTaxRate} onChange={(event) => setManualTaxRate(event.target.value)}>
                  <option value="0.00">{t('quotes.noTax')}</option>
                  {[...new Set(taxes.map((tax) => tax.rate))].map((rate) => <option key={rate} value={rate}>{rate}%</option>)}
                </select>
              </label>
              <Button variant="secondary" onClick={addManualItem} disabled={!manualDescription.trim() || !manualPrice}>{t('quotes.addManualItem')}</Button>
            </div>
            <div className="quote-lines-table">
              <DataTable columns={columns} rows={items} rowKey={(item) => item.id} />
            </div>
          </section>
          <section className="card">
            <h2>{t('quotes.additionalCharges')}</h2>
            <div className="quote-entry-grid">
              <Field labelKey="quotes.additionalCharge" value={chargeDescription} onChange={(event) => setChargeDescription(event.target.value)} />
              <Field labelKey="quotes.amount" inputMode="decimal" value={chargeAmount} onChange={(event) => setChargeAmount(event.target.value)} />
              <label className="field quote-taxable-field">
                <span className="field-label">{t('quotes.taxable')}</span>
                <input type="checkbox" checked={chargeTaxable} onChange={(event) => setChargeTaxable(event.target.checked)} />
              </label>
              <label className="field">
                <span className="field-label">{t('catalog.defaultTax')}</span>
                <select value={chargeTaxRate} disabled={!chargeTaxable} onChange={(event) => setChargeTaxRate(event.target.value)}>
                  <option value="0.00">{t('quotes.noTax')}</option>
                  {[...new Set(taxes.map((tax) => tax.rate))].map((rate) => <option key={rate} value={rate}>{rate}%</option>)}
                </select>
              </label>
              <Button variant="secondary" onClick={addCharge} disabled={!chargeDescription.trim() || !chargeAmount}>{t('quotes.addAdditional')}</Button>
            </div>
            <div className="quote-charges-table">
              <DataTable columns={chargeColumns} rows={charges} rowKey={(charge) => charge.id} />
            </div>
            <div className="grid" style={{ marginTop: 12 }}>
              <label className="field">
                <span className="field-label">{t('quotes.globalDiscountPercent')}</span>
                <select value={globalDiscount} onChange={(event) => setGlobalDiscount(event.target.value)}>
                  <option value="0.00">0%</option>
                  {discountPresets.filter((preset) => Number(preset) > 0).map((preset) => (
                    <option key={preset} value={preset}>{preset}%</option>
                  ))}
                </select>
                {discountPresets.length === 0 ? <span className="field-hint">{t('quotes.noDiscountPresets')}</span> : null}
              </label>
            </div>
          </section>
          <div className="page-actions">
            <Button variant="secondary" onClick={() => setStep(0)}>{t('quotes.back')}</Button>
            <Button onClick={() => setStep(2)} disabled={items.length === 0}>{t('quotes.continue')}</Button>
          </div>
        </>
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
          <div className="summary-row"><span>{t('quotes.additionalCharges')}</span><span>{String(charges.length)}</span></div>
          <section aria-live="polite" style={{ marginTop: 16 }}>
            {previewLoading ? <p>{t('quotes.calculating')}</p> : null}
            {previewError ? <p role="alert">{t('quotes.calculationFailed', { error: previewError })}</p> : null}
            {previewTotals ? (
              <>
                <div className="summary-row"><span>{t('common.subtotal')}</span><MoneyText value={previewTotals.subtotal} /></div>
                <div className="summary-row"><span>{t('quotes.lineDiscounts')}</span><MoneyText value={previewTotals.line_discounts ?? money('0.00')} /></div>
                <div className="summary-row"><span>{t('quotes.globalDiscount')}</span><MoneyText value={previewTotals.global_discount ?? money('0.00')} /></div>
                <div className="summary-row"><span>{t('quotes.taxableBase')}</span><MoneyText value={previewTotals.taxable_base ?? money('0.00')} /></div>
                <div className="summary-row"><span>{t('common.taxes')}</span><MoneyText value={previewTotals.taxes[0] ?? money('0.00')} /></div>
                <div className="summary-row"><strong>{t('common.total')}</strong><strong><MoneyText value={previewTotals.total} /></strong></div>
              </>
            ) : null}
          </section>
          <div className="page-actions" style={{ marginTop: 16 }}>
            <Button variant="secondary" onClick={() => setStep(1)}>{t('quotes.back')}</Button>
            <Button onClick={() => void save.run()} loading={save.pending} disabled={!previewTotals || previewLoading || Boolean(previewError)}>{t('common.save')}</Button>
          </div>
        </section>
      ) : null}
    </>
  );
}
