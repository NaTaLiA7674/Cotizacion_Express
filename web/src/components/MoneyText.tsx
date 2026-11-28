import { formatMoney } from '../i18n/format';
import type { Money } from '../api/types';

export function MoneyText({ value }: { value: Money }) {
  return <span className="money">{formatMoney(value.amount, value.currency)}</span>;
}
