import { useEffect, useState } from 'react';
import { listAuditEvents } from '../../api/endpoints';
import type { AuditEvent } from '../../api/types';
import { DataTable, type Column } from '../../components/DataTable';
import { PageHeader } from '../../components/PageHeader';
import { formatDateTime } from '../../i18n/format';
import { t } from '../../i18n/es';

export function AuditPage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);

  useEffect(() => {
    void listAuditEvents().then(setEvents).catch(() => setEvents([]));
  }, []);

  const columns: Column<AuditEvent>[] = [
    { key: 'when', headerKey: 'audit.when', cell: (event) => formatDateTime(event.created_at) },
    { key: 'actor', headerKey: 'audit.actor', cell: (event) => event.actor },
    { key: 'action', headerKey: 'audit.action', cell: (event) => event.action },
    { key: 'entity', headerKey: 'audit.entity', cell: (event) => event.entity },
    { key: 'detail', headerKey: 'audit.detail', cell: (event) => event.detail },
    { key: 'ip', headerKey: 'audit.ip', cell: (event) => event.ip }
  ];

  return (
    <>
      <PageHeader titleKey="audit.title" subtitleKey="audit.subtitle" />
      <section className="card"><DataTable columns={columns} rows={events} rowKey={(event) => event.id} /></section>
    </>
  );
}
