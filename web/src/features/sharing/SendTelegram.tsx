import { useEffect, useState } from 'react';
import { getTelegramStatus, sendQuoteTelegram } from '../../api/endpoints';
import type { QuoteStatus } from '../../api/types';
import { useSession } from '../../app/SessionProvider';
import { Button } from '../../components/Button';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t } from '../../i18n/es';

interface Props {
  quoteId: string;
  customerId: string;
  status?: QuoteStatus;
}

export function SendTelegram({ quoteId, customerId, status = 'EMITIDA' }: Props) {
  const { session } = useSession();
  const [linked, setLinked] = useState(false);
  const [verified, setVerified] = useState(false);
  const notify = useNotify();
  const enabled = session?.features.telegram_enabled ?? false;

  useEffect(() => {
    void getTelegramStatus(customerId)
      .then((status) => {
        setLinked(status.linked);
        setVerified(status.verified);
      })
      .catch(() => undefined);
  }, [customerId]);

  const send = useMutation(async () => {
    await sendQuoteTelegram(quoteId, customerId);
    setVerified(true);
    notify.success(t('sharing.telegram.sent'));
  });

  const blockedReason = !enabled
    ? t('telegram.disabled')
    : !linked
      ? t('telegram.notLinked')
      : status !== 'EMITIDA'
        ? t('telegram.notEmitted')
        : '';

  return (
    <section className="card">
      <h2>{t('sharing.telegram.title')}</h2>
      <p className="field-hint">{t('sharing.telegram.hint')}</p>
      {blockedReason ? <div className="alert" role="alert">{blockedReason}</div> : null}
      {verified && linked && enabled ? <div className="alert alert-info" role="status">{t('telegram.verified')}</div> : null}
      <Button onClick={() => void send.run()} loading={send.pending} disabled={Boolean(blockedReason) || send.pending}>
        {send.pending ? t('telegram.sending') : t('telegram.send')}
      </Button>
    </section>
  );
}
