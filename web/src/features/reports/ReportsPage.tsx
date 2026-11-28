import { useEffect, useState } from 'react';
import { getMetrics } from '../../api/endpoints';
import type { Metrics } from '../../api/types';
import { MoneyText } from '../../components/MoneyText';
import { PageHeader } from '../../components/PageHeader';
import { formatPercent } from '../../i18n/format';
import { t, type TranslationKey } from '../../i18n/es';

export function ReportsPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);

  useEffect(() => {
    void getMetrics().then(setMetrics).catch(() => setMetrics(null));
  }, []);

  return (
    <>
      <PageHeader titleKey="reports.title" subtitleKey="reports.subtitle" />
      {!metrics ? <div className="loading">{t('common.loading')}</div> : (
        <>
          <section className="grid">
            <div className="card"><strong>{t('reports.quotesIssued')}</strong><div>{metrics.quotes_issued}</div></div>
            <div className="card"><strong>{t('reports.conversionRate')}</strong><div>{formatPercent(metrics.conversion_rate)}</div></div>
            <div className="card"><strong>{t('reports.averageAmount')}</strong><div>{metrics.average_amount.amount === '0.00' ? t('common.notAvailable') : <MoneyText value={metrics.average_amount} />}</div></div>
            <div className="card"><strong>{t('reports.expired')}</strong><div>{metrics.expired}</div></div>
            <div className="card"><strong>{t('reports.pending')}</strong><div>{metrics.pending}</div></div>
          </section>
          <section className="card">
            <h2>{t('reports.byStatus')}</h2>
            {metrics.by_status.length === 0 ? <p>{t('reports.noData')}</p> : null}
            {metrics.by_status.map((row) => (
              <div className="summary-row" key={row.status}>
                <span>{t(`status.${row.status}` as TranslationKey)}</span>
                <span>{row.count}</span>
              </div>
            ))}
          </section>
        </>
      )}
    </>
  );
}
