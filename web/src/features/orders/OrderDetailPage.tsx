import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getOrder } from '../../api/endpoints';
import type { Order } from '../../api/types';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { formatDate, formatDateTime } from '../../i18n/format';
import { t } from '../../i18n/es';

export function OrderDetailPage() {
  const { id = '' } = useParams();
  const [order, setOrder] = useState<Order | null>(null);

  useEffect(() => {
    void getOrder(id).then(setOrder).catch(() => setOrder(null));
  }, [id]);

  if (!order) return <div className="loading">{t('common.loading')}</div>;

  return (
    <>
      <PageHeader titleKey="orders.detail" actions={<StatusBadge status={order.status} />} />
      <section className="card">
        <div className="grid">
          <div><strong>{t('orders.code')}</strong><div>{order.code}</div></div>
          <div><strong>{t('orders.customer')}</strong><div>{order.customer_name}</div></div>
          <div><strong>{t('orders.sourceQuote')}</strong><div><Link to={`/cotizaciones/${order.quote_id}`}>{order.quote_code}</Link></div></div>
          <div><strong>{t('orders.total')}</strong><div><MoneyText value={order.total} /></div></div>
          <div><strong>{t('common.createdAt')}</strong><div>{formatDate(order.created_at) || formatDateTime(order.created_at)}</div></div>
          <div><strong>{t('quotes.version')}</strong><div>{String(order.version ?? '')}</div></div>
        </div>
      </section>
    </>
  );
}
