import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listOrders, updateOrder } from '../../api/endpoints';
import type { Order, OrderStatus } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { formatDate } from '../../i18n/format';
import { t, type TranslationKey } from '../../i18n/es';

const transitions: OrderStatus[] = ['PENDIENTE', 'CONFIRMADO', 'FACTURADO', 'ANULADO'];

export function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const notify = useNotify();

  useEffect(() => {
    void listOrders().then(setOrders).catch(() => setOrders([]));
  }, []);

  const change = useMutation(async (order: Order, status: OrderStatus) => {
    const updated = await updateOrder(order, status, t('orders.statusReason'));
    setOrders((current) => current.map((item) => item.id === updated.id ? updated : item));
    notify.success(t('orders.saved'));
  });

  const columns: Column<Order>[] = [
    { key: 'code', headerKey: 'orders.code', cell: (order) => <Link to={`/pedidos/${order.id}`}>{order.code}</Link> },
    { key: 'quote', headerKey: 'orders.sourceQuote', cell: (order) => order.quote_code },
    { key: 'customer', headerKey: 'orders.customer', cell: (order) => order.customer_name },
    { key: 'total', headerKey: 'orders.total', cell: (order) => <MoneyText value={order.total} /> },
    { key: 'status', headerKey: 'orders.status', cell: (order) => <StatusBadge status={order.status} /> },
    { key: 'date', headerKey: 'common.createdAt', cell: (order) => formatDate(order.created_at) },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (order) => (
        <div className="actions-cell">
          {transitions.filter((status) => status !== order.status).map((status) => (
            <Button key={status} variant="secondary" className="btn-sm" onClick={() => void change.run(order, status)} loading={change.pending}>
              {t(`status.${status}` as TranslationKey)}
            </Button>
          ))}
        </div>
      )
    }
  ];

  return (
    <>
      <PageHeader titleKey="orders.title" subtitleKey="orders.subtitle" />
      <section className="card"><DataTable columns={columns} rows={orders} rowKey={(order) => order.id} /></section>
    </>
  );
}
