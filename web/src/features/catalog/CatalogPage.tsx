import { useCallback, useEffect, useState } from 'react';
import { createCategory, createCatalogItem, createTax, listCatalog } from '../../api/endpoints';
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

export function CatalogPage() {
  const [tab, setTab] = useState<Tab>('items');
  const [categories, setCategories] = useState<Category[]>([]);
  const [items, setItems] = useState<CatalogItem[]>([]);
  const [taxes, setTaxes] = useState<Tax[]>([]);
  const [categoryName, setCategoryName] = useState('');
  const [itemName, setItemName] = useState('');
  const [itemCode, setItemCode] = useState('');
  const [itemPrice, setItemPrice] = useState('');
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

  const createItem = useMutation(async () => {
    const created = await createCatalogItem({
      name: itemName,
      code: itemCode,
      price: itemPrice,
      categoryId: categories[0]?.id ?? ''
    });
    setItems((current) => [...current, created]);
    setItemName('');
    setItemCode('');
    setItemPrice('');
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
    { key: 'unit', headerKey: 'catalog.unit', cell: (item) => item.unit },
    { key: 'price', headerKey: 'catalog.price', cell: (item) => <MoneyText value={item.unit_price} /> }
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
          <section className="card">
            <h2>{t('catalog.newCategory')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={categoryName} onChange={(event) => setCategoryName(event.target.value)} />
              <Button onClick={() => void createCategoryAction.run()} loading={createCategoryAction.pending}>{t('common.create')}</Button>
            </div>
          </section>
          <section className="card"><DataTable columns={categoryColumns} rows={categories} rowKey={(category) => category.id} /></section>
        </>
      ) : null}
      {tab === 'items' ? (
        <>
          <section className="card">
            <h2>{t('catalog.newItem')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={itemName} onChange={(event) => setItemName(event.target.value)} />
              <Field labelKey="catalog.code" value={itemCode} onChange={(event) => setItemCode(event.target.value)} />
              <Field labelKey="catalog.price" value={itemPrice} inputMode="decimal" onChange={(event) => setItemPrice(event.target.value)} />
              <Button onClick={() => void createItem.run()} loading={createItem.pending}>{t('common.create')}</Button>
            </div>
          </section>
          <section className="card"><DataTable columns={itemColumns} rows={items} rowKey={(item) => item.id} /></section>
        </>
      ) : null}
      {tab === 'taxes' ? (
        <>
          <section className="card">
            <h2>{t('catalog.newTax')}</h2>
            <div className="row">
              <Field labelKey="catalog.name" value={taxName} onChange={(event) => setTaxName(event.target.value)} />
              <Field labelKey="catalog.rate" value={taxRate} inputMode="decimal" onChange={(event) => setTaxRate(event.target.value)} />
              <Button onClick={() => void createTaxAction.run()} loading={createTaxAction.pending}>{t('common.create')}</Button>
            </div>
          </section>
          <section className="card"><DataTable columns={taxColumns} rows={taxes} rowKey={(tax) => tax.id} /></section>
        </>
      ) : null}
    </>
  );
}
