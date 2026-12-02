import { useCallback, useEffect, useState } from 'react';
import { createCategory, createCatalogItem, createTax, listCatalog, updateCatalogItem, type CatalogItemInput } from '../../api/endpoints';
import type { CatalogItem, Category, Tax } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';

type Tab = 'categories' | 'items' | 'taxes';

function emptyItemForm(): CatalogItemInput {
  return {
    name: '',
    code: '',
    description: '',
    reference: '',
    unit: 'unidad',
    price: '0.00',
    categoryId: null,
    defaultTaxId: null
  };
}

export function CatalogPage() {
  const [tab, setTab] = useState<Tab>('items');
  const [categories, setCategories] = useState<Category[]>([]);
  const [items, setItems] = useState<CatalogItem[]>([]);
  const [taxes, setTaxes] = useState<Tax[]>([]);
  const [categoryName, setCategoryName] = useState('');
  const [itemForm, setItemForm] = useState<CatalogItemInput>(emptyItemForm);
  const [editingItemId, setEditingItemId] = useState<string | null>(null);
  const [taxName, setTaxName] = useState('');
  const [taxRate, setTaxRate] = useState('');
  const notify = useNotify();

  const load = useCallback(() => {
    void listCatalog().then((data) => {
      setCategories(data.categories);
      setItems(data.items);
      setTaxes(data.taxes);
    });
  }, []);

  useEffect(load, [load]);

  const createCategoryAction = useMutation(async () => {
    const created = await createCategory(categoryName);
    setCategories((current) => [...current, created]);
    setCategoryName('');
    notify.success(t('catalog.saved'));
  });

  const saveItem = useMutation(async () => {
    const saved = editingItemId
      ? await updateCatalogItem(editingItemId, itemForm)
      : await createCatalogItem(itemForm);
    setItems((current) => editingItemId
      ? current.map((item) => item.id === saved.id ? saved : item)
      : [...current, saved]);
    setItemForm(emptyItemForm());
    setEditingItemId(null);
    notify.success(t('catalog.saved'));
  });

  const createTaxAction = useMutation(async () => {
    const created = await createTax(taxName, taxRate);
    setTaxes((current) => [...current, created]);
    setTaxName('');
    setTaxRate('');
    notify.success(t('catalog.saved'));
  });

  const categoryColumns: Column<Category>[] = [
    { key: 'code', headerKey: 'catalog.code', cell: (category) => category.code },
    { key: 'name', headerKey: 'catalog.name', cell: (category) => category.name }
  ];
  const itemColumns: Column<CatalogItem>[] = [
    { key: 'code', headerKey: 'catalog.code', cell: (item) => item.code },
    { key: 'name', headerKey: 'catalog.name', cell: (item) => item.name },
    { key: 'description', headerKey: 'catalog.description', cell: (item) => item.description },
    { key: 'reference', headerKey: 'catalog.reference', cell: (item) => item.reference },
    { key: 'unit', headerKey: 'catalog.unit', cell: (item) => item.unit },
    { key: 'price', headerKey: 'catalog.price', cell: (item) => <MoneyText value={item.unit_price} /> },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (item) => (
        <Button
          variant="secondary"
          className="btn-sm"
          onClick={() => {
            setEditingItemId(item.id);
            setItemForm({
              name: item.name,
              code: item.code,
              description: item.description,
              reference: item.reference,
              unit: item.unit,
              price: item.unit_price.amount,
              categoryId: item.category_id,
              defaultTaxId: item.default_tax_id ?? null
            });
          }}
        >
          {t('common.edit')}
        </Button>
      )
    }
  ];
  const taxColumns: Column<Tax>[] = [
    { key: 'name', headerKey: 'catalog.name', cell: (tax) => tax.name },
    { key: 'rate', headerKey: 'catalog.rate', cell: (tax) => tax.rate }
  ];

  return (
    <>
      <PageHeader titleKey="catalog.title" subtitleKey="catalog.subtitle" />
      <div className="tabs" role="tablist">
        {(['items', 'categories', 'taxes'] as Tab[]).map((value) => (
          <button key={value} type="button" role="tab" aria-selected={tab === value} className={tab === value ? 'active' : ''} onClick={() => setTab(value)}>
            {t(`catalog.tabs.${value}`)}
          </button>
        ))}
      </div>
      {tab === 'categories' ? (
        <>
          <section className="card management-form">
            <h2>{t('catalog.newCategory')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={categoryName} onChange={(event) => setCategoryName(event.target.value)} />
              <Button onClick={() => void createCategoryAction.run()} loading={createCategoryAction.pending}>{t('common.create')}</Button>
            </div>
          </section>
          <section className="card management-table"><DataTable columns={categoryColumns} rows={categories} rowKey={(category) => category.id} /></section>
        </>
      ) : null}
      {tab === 'items' ? (
        <>
          <section className="card management-form">
            <h2>{t(editingItemId ? 'catalog.editItem' : 'catalog.newItem')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={itemForm.name} onChange={(event) => setItemForm({ ...itemForm, name: event.target.value })} />
              <Field labelKey="catalog.code" value={itemForm.code} onChange={(event) => setItemForm({ ...itemForm, code: event.target.value })} />
              <Field labelKey="catalog.reference" value={itemForm.reference} onChange={(event) => setItemForm({ ...itemForm, reference: event.target.value })} />
              <Field labelKey="catalog.description" multiline value={itemForm.description} onChange={(event) => setItemForm({ ...itemForm, description: event.target.value })} />
              <Field labelKey="catalog.unit" value={itemForm.unit} onChange={(event) => setItemForm({ ...itemForm, unit: event.target.value })} />
              <Field labelKey="catalog.price" value={itemForm.price} inputMode="decimal" onChange={(event) => setItemForm({ ...itemForm, price: event.target.value })} />
              <label className="field">
                <span className="field-label">{t('catalog.category')}</span>
                <select value={itemForm.categoryId ?? ''} onChange={(event) => setItemForm({ ...itemForm, categoryId: event.target.value || null })}>
                  <option value="">{t('common.none')}</option>
                  {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
                </select>
              </label>
              <label className="field">
                <span className="field-label">{t('catalog.defaultTax')}</span>
                <select value={itemForm.defaultTaxId ?? ''} onChange={(event) => setItemForm({ ...itemForm, defaultTaxId: event.target.value || null })}>
                  <option value="">{t('common.none')}</option>
                  {taxes.filter((tax) => tax.active).map((tax) => <option key={tax.id} value={tax.id}>{tax.name} ({tax.rate}%)</option>)}
                </select>
              </label>
              <Button onClick={() => void saveItem.run()} loading={saveItem.pending} disabled={!itemForm.name.trim() || !itemForm.code.trim() || !itemForm.unit.trim()}>
                {t(editingItemId ? 'common.save' : 'common.create')}
              </Button>
              {editingItemId ? <Button variant="secondary" onClick={() => { setEditingItemId(null); setItemForm(emptyItemForm()); }}>{t('common.cancel')}</Button> : null}
            </div>
          </section>
          <section className="card management-table"><DataTable columns={itemColumns} rows={items} rowKey={(item) => item.id} /></section>
        </>
      ) : null}
      {tab === 'taxes' ? (
        <>
          <section className="card management-form">
            <h2>{t('catalog.newTax')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={taxName} onChange={(event) => setTaxName(event.target.value)} />
              <Field labelKey="catalog.rate" value={taxRate} inputMode="decimal" onChange={(event) => setTaxRate(event.target.value)} />
              <Button onClick={() => void createTaxAction.run()} loading={createTaxAction.pending}>{t('common.create')}</Button>
            </div>
          </section>
          <section className="card management-table"><DataTable columns={taxColumns} rows={taxes} rowKey={(tax) => tax.id} /></section>
        </>
      ) : null}
    </>
  );
}
