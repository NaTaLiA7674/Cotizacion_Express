export interface StatusChartItem {
  status: string;
  label: string;
  count: string;
}

export function StatusChart({ items }: { items: StatusChartItem[] }) {
  const counts = items.map((item) => {
    const count = Number(item.count);
    return Number.isFinite(count) ? Math.max(0, count) : 0;
  });
  const maxCount = Math.max(1, ...counts);

  return (
    <div className="report-chart" role="list">
      {items.map((item, index) => {
        const count = counts[index];
        const width = `${(count / maxCount) * 100}%`;
        return (
          <div className="report-chart-row" key={item.status} role="listitem">
            <span className="report-chart-label">{item.label}</span>
            <div
              className="report-chart-track"
              role="progressbar"
              aria-label={item.label}
              aria-valuemin={0}
              aria-valuemax={maxCount}
              aria-valuenow={count}
            >
              <span className="report-chart-bar" style={{ width }} />
            </div>
            <strong className="report-chart-value">{count.toLocaleString('es-CO')}</strong>
          </div>
        );
      })}
    </div>
  );
}
