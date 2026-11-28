import type {
  AuditEvent,
  CatalogItem,
  Category,
  Customer,
  Metrics,
  Order,
  PlatformTenant,
  Quote,
  Tax,
  TenantSettings,
  User
} from '../api/types';

const now = Date.now();
const iso = (offsetDays: number) => new Date(now + offsetDays * 86_400_000).toISOString();

const cash = (amount: number, currency = 'COP') => ({ amount: amount.toFixed(2), currency });

const seedCustomer = (id: string, name: string, document: string, email: string, linked = false): Customer => ({
  id,
  name,
  document,
  email,
  phone: `+57 300 000 ${id.padStart(4, '0')}`,
  address: 'Calle 10 # 20-30',
  telegram_linked: linked,
  created_at: iso(-30)
});

export const db = {
  currentUserId: '' as string,
  csrf: 'mock-csrf-token',
  users: [
    { id: 'u-1', name: 'Ana Rodríguez', email: 'ana@ejemplo.com', role: 'ADMIN', status: 'ACTIVO' },
    { id: 'u-2', name: 'Luis Pérez', email: 'luis@ejemplo.com', role: 'SELLER', status: 'ACTIVO' },
    { id: 'u-3', name: 'Marta Gómez', email: 'marta@ejemplo.com', role: 'VIEWER', status: 'ACTIVO' }
  ] as User[],
  settings: {
    name: 'Cotización Express Demo',
    nit: '900123456-7',
    email: 'contacto@ejemplo.com',
    currency: 'COP',
    tax_rate: '0.19',
    quote_validity_days: 15,
    features: { telegram_enabled: true }
  } as TenantSettings,
  tenants: [
    { id: 't-1', name: 'Cotización Express Demo', slug: 'demo', status: 'ACTIVO', plan: 'PRO' }
  ] as PlatformTenant[],
  customers: [
    seedCustomer('c-1', 'Inversiones La 80 S.A.S.', '901234567-1', 'compras@la80.com', true),
    seedCustomer('c-2', 'Distribuidora Norte', '800123456-2', 'pedidos@norte.com'),
    seedCustomer('c-3', 'Constructora Horizonte', '901111222-3', 'gerencia@horizonte.com')
  ] as Customer[],
  categories: [
    { id: 'cat-1', name: 'Servicios', code: 'SRV' },
    { id: 'cat-2', name: 'Equipos', code: 'EQ' },
    { id: 'cat-3', name: 'Licencias', code: 'LIC' }
  ] as Category[],
  items: [
    { id: 'i-1', name: 'Consultoría técnica', code: 'CONS-01', description: 'Diagnóstico y acompañamiento', unit_price: cash(850000), category_id: 'cat-1', unit: 'hora', active: true },
    { id: 'i-2', name: 'Router corporativo', code: 'ROU-01', description: 'Equipo de red de alta disponibilidad', unit_price: cash(1250000), category_id: 'cat-2', unit: 'unidad', active: true },
    { id: 'i-3', name: 'Licencia anual', code: 'LIC-01', description: 'Suscripción anual por usuario', unit_price: cash(240000), category_id: 'cat-3', unit: 'usuario', active: true }
  ] as CatalogItem[],
  taxes: [
    { id: 'tax-1', name: 'IVA', rate: '0.19', active: true }
  ] as Tax[],
  quotes: [] as Quote[],
  orders: [] as Order[],
  audit: [] as AuditEvent[],
  publicTokens: new Map<string, string>(),
  usedTokens: new Set<string>(),
  resetTokens: new Map<string, string>()
};

export function currentUser(): User | undefined {
  return db.users.find((user) => user.id === db.currentUserId);
}

export function isAdmin(user: User | undefined): boolean {
  return user?.role === 'ADMIN' || user?.role === 'PLATFORM_ADMIN';
}

export function publicTokenFor(quoteId: string): string {
  const existing = [...db.publicTokens.entries()].find(([, id]) => id === quoteId);
  if (existing && !db.usedTokens.has(existing[0])) return existing[0];
  const token = `tok_${Math.random().toString(36).slice(2, 12)}`;
  db.publicTokens.set(token, quoteId);
  return token;
}

export function audit(action: string, entity: string, entityId: string, detail = ''): void {
  db.audit.unshift({
    id: `a-${db.audit.length + 1}`,
    actor: currentUser()?.name ?? 'Sistema',
    action,
    entity,
    entity_id: entityId,
    created_at: new Date().toISOString(),
    ip: '127.0.0.1',
    detail
  });
}

export function metrics(): Metrics {
  const issued = db.quotes.filter((quote) => quote.status !== 'BORRADOR');
  const accepted = db.quotes.filter((quote) => ['ACEPTADA', 'CONVERTIDA'].includes(quote.status));
  return {
    quotes_issued: String(issued.length),
    conversion_rate: issued.length ? (accepted.length / issued.length).toFixed(4) : '0',
    average_amount: cash(db.quotes.length ? Math.round(db.quotes.reduce((sum, quote) => sum + Number(quote.totals.total.amount), 0) / db.quotes.length) : 0),
    expired: String(db.quotes.filter((quote) => quote.status === 'VENCIDA').length),
    pending: String(db.quotes.filter((quote) => ['EMITIDA', 'ENVIADA'].includes(quote.status)).length),
    by_month: [
      { month: '2026-10', count: String(Math.max(0, issued.length - 1)) },
      { month: '2026-11', count: String(issued.length) }
    ],
    by_status: ['BORRADOR', 'EMITIDA', 'ACEPTADA', 'VENCIDA'].map((status) => ({
      status: status as Quote['status'],
      count: String(db.quotes.filter((quote) => quote.status === status).length)
    }))
  };
}

export function pdfBytes(title: string): Uint8Array {
  const lines = [
    'BT',
    '/F1 18 Tf',
    '72 760 Td',
    `(${title.replace(/[()\\]/g, '')}) Tj`,
    'ET'
  ];
  const stream = lines.join('\n');
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`
  ];
  let body = '%PDF-1.4\n';
  const offsets: number[] = [];
  objects.forEach((object, index) => {
    offsets.push(body.length);
    body += `${index + 1} 0 obj\n${object}\nendobj\n`;
  });
  const xref = body.length;
  body += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  offsets.forEach((offset) => {
    body += `${String(offset).padStart(10, '0')} 00000 n \n`;
  });
  body += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return new TextEncoder().encode(body);
}

export function isoFuture(days: number): string {
  return iso(days);
}
