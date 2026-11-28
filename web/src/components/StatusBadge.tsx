import { t } from '../i18n/es';

export function StatusBadge({ status }: { status: string }) {
  const key = `status.${status}` as Parameters<typeof t>[0];
  const known = status in ({
    BORRADOR: 1, EMITIDA: 1, ENVIADA: 1, VISTA: 1, ACEPTADA: 1, RECHAZADA: 1,
    AJUSTE_SOLICITADO: 1, VENCIDA: 1, REEMPLAZADA: 1, ANULADA: 1, ANULADO: 1,
    CONVERTIDA: 1, FACTURADO: 1, PENDIENTE: 1, CONFIRMADO: 1, ENTREGADO: 1,
    CANCELADO: 1, ACTIVO: 1, INACTIVO: 1, ACTIVE: 1, INACTIVE: 1, SUSPENDIDO: 1
  } as Record<string, number>);
  return <span className={`badge badge-${status.toLowerCase()}`}>{known ? t(key) : status}</span>;
}
