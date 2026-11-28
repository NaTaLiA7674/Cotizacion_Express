import type {
  AuditEvent,
  CatalogItem,
  Category,
  Customer,
  DecisionType,
  Metrics,
  Money,
  Order,
  OrderStatus,
  Page,
  PlatformTenant,
  PublicQuote,
  Quote,
  QuoteItem,
  QuoteResponse,
  QuoteStatus,
  QuoteVersion,
  ResponseChannel,
  Tax,
  TelegramLink,
  TenantSettings,
  Totals,
  User
} from './types';

type Dict = Record<string, unknown>;

function record(value: unknown): Dict {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Dict : {};
}

function list(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function text(value: unknown, fallback = ''): string {
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return fallback;
}

function first(...values: unknown[]): unknown {
  return values.find((value) => value !== undefined && value !== null && value !== '');
}

export function asMoney(value: unknown, currency = 'COP'): Money {
  const raw = record(value);
  if (raw.amount !== undefined || raw.currency !== undefined) {
    return { amount: text(raw.amount, '0.00'), currency: text(raw.currency, currency) };
  }
  return { amount: text(value, '0.00'), currency };
}

function moneyList(value: unknown): Money[] {
  if (!value) return [];
  return list(value).map((entry) => asMoney(entry));
}

export function adaptTotals(value: unknown): Totals {
  const raw = record(value);
  return {
    subtotal: asMoney(first(raw.subtotal, { amount: '0.00', currency: 'COP' })),
    taxes: moneyList(raw.taxes),
    total: asMoney(first(raw.total, { amount: '0.00', currency: 'COP' })),
    line_discounts: raw.line_discounts === undefined ? undefined : asMoney(raw.line_discounts),
    global_discount: raw.global_discount === undefined ? undefined : asMoney(raw.global_discount),
    taxable_base: raw.taxable_base === undefined ? undefined : asMoney(raw.taxable_base)
  };
}

export function adaptPage<T>(raw: unknown, adapt: (entry: unknown) => T): Page<T> {
  if (Array.isArray(raw)) {
    const items = raw.map(adapt);
    return { items, total: items.length, page: 1, pageSize: items.length };
  }
  const source = record(raw);
  const items = list(source.items).map(adapt);
  return {
    items,
    total: Number(source.total ?? items.length),
    page: Number(source.page ?? 1),
    pageSize: Number(source.pageSize ?? source.page_size ?? items.length),
    next_cursor: source.next_cursor === undefined ? undefined : text(source.next_cursor),
    has_more: source.has_more === undefined ? undefined : Boolean(source.has_more)
  };
}

function telegramLinked(value: unknown): boolean {
  const raw = record(value);
  if (raw.telegram_linked !== undefined) return Boolean(raw.telegram_linked);
  const status = text(record(raw.telegram).status);
  return status === 'LINKED';
}

export function adaptCustomer(value: unknown): Customer {
  const raw = record(value);
  const telegram = record(raw.telegram);
  return {
    id: text(first(raw.id, raw.customer_id)),
    name: text(first(raw.nombre, raw.name)),
    document: text(first(raw.nit, raw.document)),
    email: text(first(raw.email)),
    phone: text(first(raw.telefono, raw.phone)),
    address: text(first(raw.direccion, raw.address)),
    telegram_linked: telegramLinked(raw),
    telegram_status: text(telegram.status) || undefined,
    created_at: text(first(raw.created_at, telegram.linked_at))
  };
}

export function adaptCatalogItem(value: unknown): CatalogItem {
  const raw = record(value);
  return {
    id: text(raw.id),
    name: text(raw.name),
    code: text(first(raw.sku, raw.code)),
    description: text(first(raw.reference, raw.description)),
    unit_price: asMoney(first(raw.unit_price, { amount: '0.00', currency: 'COP' })),
    category_id: text(first(raw.category_id)),
    unit: text(raw.unit, 'unidad'),
    active: raw.active === undefined ? true : Boolean(raw.active),
    default_tax_id: raw.default_tax_id === undefined ? undefined : text(raw.default_tax_id)
  };
}

export function adaptCategory(value: unknown): Category {
  const raw = record(value);
  return { id: text(raw.id), name: text(raw.name), code: text(first(raw.code, raw.position)) };
}

export function adaptTax(value: unknown): Tax {
  const raw = record(value);
  return { id: text(raw.id), name: text(raw.name), rate: text(raw.rate), active: raw.active === undefined ? true : Boolean(raw.active) };
}

export function adaptQuoteItem(value: unknown, index: number): QuoteItem {
  const raw = record(value);
  const price = asMoney(first(raw.unit_price, { amount: '0.00', currency: 'COP' }));
  const total = asMoney(first(raw.line_total, raw.total, { amount: '0.00', currency: price.currency }), price.currency);
  return {
    id: text(first(raw.id), `line-${index + 1}`),
    catalog_item_id: raw.catalog_item_id === undefined ? null : text(raw.catalog_item_id) || null,
    description: text(first(raw.description, raw.name)),
    quantity: text(first(raw.quantity), '1'),
    unit_price: price,
    discount: asMoney(first(raw.discount, raw.line_discount, { amount: '0.00', currency: price.currency }), price.currency),
    line_total: total
  };
}

export function adaptQuote(value: unknown, customerName = ''): Quote {
  const raw = record(value);
  return {
    id: text(first(raw.id, raw.quote_id)),
    code: text(first(raw.quote_number, raw.code)),
    version: Number(first(raw.version, raw.version_number, 1)),
    version_number: Number(first(raw.version_number, raw.version, 1)),
    status: text(first(raw.status, 'BORRADOR')) as QuoteStatus,
    customer_id: text(first(raw.customer_id)),
    customer_name: text(first(raw.customer_name, customerName)),
    items: list(first(raw.lines, raw.items)).map(adaptQuoteItem),
    totals: adaptTotals(raw.totals),
    notes_internal: text(first(raw.notes, raw.notes_internal)),
    notes_public: text(first(raw.conditions, raw.notes_public)),
    valid_until: text(first(raw.valid_until)),
    created_at: text(first(raw.created_at, raw.issue_date)),
    updated_at: text(first(raw.updated_at, raw.issue_date)),
    responses: list(raw.responses).map((entry) => adaptResponse(entry)),
    shares: list(raw.shares).map((entry) => adaptShare(entry)),
    history: list(raw.history).map((entry) => {
      const version = adaptQuote(entry);
      return {
        version: version.version_number ?? version.version,
        created_at: version.created_at,
        reason: version.notes_internal,
        totals: version.totals
      };
    })
  };
}

function adaptShare(value: unknown): Quote['shares'][number] {
  const raw = record(value);
  return {
    id: text(first(raw.id, raw.share_id), 'share'),
    channel: text(first(raw.channel, 'MANUAL')) as ResponseChannel,
    created_at: text(first(raw.created_at, raw.delivered_at)),
    recipient: text(first(raw.recipient)),
    verified: Boolean(raw.verified ?? raw.provider_verified)
  };
}

export function adaptPublicQuote(value: unknown): PublicQuote {
  const raw = record(value);
  return {
    code: text(first(raw.quote_number, raw.code)),
    customer_name: text(first(raw.customer_nombre, raw.customer_name)),
    valid_until: text(first(raw.valid_until)),
    items: list(first(raw.lines, raw.items)).map(adaptQuoteItem),
    totals: adaptTotals(raw.totals),
    notes_public: text(first(raw.conditions, raw.notes_public)),
    status: text(first(raw.status, 'BORRADOR')) as QuoteStatus,
    can_respond: raw.can_respond === undefined ? undefined : Boolean(raw.can_respond)
  };
}

export function adaptHistory(value: unknown): QuoteVersion[] {
  const raw = record(value);
  const versions = Array.isArray(value) ? value : list(raw.versions);
  const events = list(raw.events);
  return versions.map((entry, index) => {
    const quote = adaptQuote(entry);
    const event = record(events[index]);
    const transition = event.from || event.to ? `${text(event.from)} → ${text(event.to)}` : '';
    return {
      version: quote.version,
      created_at: text(first(quote.created_at, event.occurred_at, event.created_at, event.at)),
      reason: text(first(event.reason, event.action, transition)),
      event: text(first(event.action, event.reason, transition)),
      event_at: text(first(event.at, event.occurred_at, event.created_at)),
      totals: quote.totals
    };
  });
}

export function adaptResponse(value: unknown, fallback?: Partial<QuoteResponse>): QuoteResponse {
  const raw = record(value);
  const decision = text(first(raw.decision, raw.type, fallback?.decision, 'ACEPTAR')) as DecisionType;
  return {
    id: text(first(raw.id, raw.response_id), `response-${Date.now()}`),
    channel: text(first(raw.channel, fallback?.channel, 'MANUAL')) as ResponseChannel,
    decision,
    comment: text(first(raw.comment, raw.note, fallback?.comment)),
    created_at: text(first(raw.created_at, raw.occurred_at, new Date().toISOString())),
    verified: raw.verified === undefined ? Boolean(raw.provider_verified ?? true) : Boolean(raw.verified)
  };
}

function moneyFromCents(value: unknown): Money {
  const digits = text(first(value), '0').replace(/[^0-9]/g, '').padStart(3, '0');
  return { amount: `${digits.slice(0, -2)}.${digits.slice(-2)}`, currency: 'COP' };
}

export function adaptOrder(value: unknown): Order {
  const raw = record(value);
  return {
    id: text(first(raw.id, raw.order_id)),
    code: text(first(raw.order_number, raw.code)),
    quote_id: text(first(raw.quote_version_id, raw.quote_id)),
    quote_code: text(first(raw.quote_code)),
    customer_name: text(first(raw.customer_name)),
    total: raw.total === undefined ? moneyFromCents(raw.total_cents) : asMoney(raw.total),
    status: text(first(raw.state, raw.status, 'PENDIENTE')) as OrderStatus,
    created_at: text(first(raw.created_at)),
    version: raw.version === undefined ? undefined : Number(raw.version)
  };
}

export function adaptAudit(value: unknown): AuditEvent {
  const raw = record(value);
  const before = raw.before_json === undefined ? '' : JSON.stringify(raw.before_json);
  const after = raw.after_json === undefined ? '' : JSON.stringify(raw.after_json);
  return {
    id: text(first(raw.id)),
    actor: text(first(raw.actor, raw.actor_id, raw.actor_type, 'Sistema')),
    action: text(first(raw.action)),
    entity: text(first(raw.entity, raw.entity_type)),
    entity_id: text(first(raw.entity_id)),
    created_at: text(first(raw.created_at, raw.occurred_at)),
    ip: text(first(raw.ip)),
    detail: text(first(raw.detail, raw.correlation_id, before, after))
  };
}

export function adaptUser(value: unknown): User {
  const raw = record(value);
  const role = text(first(raw.role));
  const status = text(first(raw.state, raw.status, 'ACTIVE'));
  return {
    id: text(first(raw.id, raw.user_id)),
    name: text(first(raw.full_name, raw.name)),
    email: text(first(raw.email)),
    role: (role === 'BUSINESS_ADMIN' ? 'ADMIN' : role === 'ACTIVE' || role === 'INACTIVE' ? 'SELLER' : role || 'SELLER') as User['role'],
    status: status === 'ACTIVE' || status === 'ACTIVO' ? 'ACTIVO' : 'INACTIVO'
  };
}

export function adaptTenantSettings(value: unknown): TenantSettings {
  const raw = record(value);
  return {
    name: text(first(raw.razon_social, raw.name)),
    nit: text(first(raw.nit, raw.identificacion)),
    email: text(first(raw.email_contacto, raw.email)),
    currency: text(first(raw.currency, 'COP')),
    tax_rate: text(first(raw.tax_rate, '0.00')),
    quote_validity_days: Number(first(raw.days_valid, raw.quote_validity_days, 15)),
    features: {
      telegram_enabled: Boolean(record(raw.features).telegram_enabled)
    },
    phone: text(raw.telefono_contacto) || undefined,
    address: text(raw.direccion) || undefined,
    contact_name: text(raw.contacto_nombre) || undefined,
    primary_color: text(raw.primary_color) || undefined,
    quote_prefix: text(raw.quote_prefix) || undefined,
    order_prefix: text(raw.order_prefix) || undefined,
    conditions: text(raw.conditions) || undefined,
    conversion_enabled: raw.conversion_enabled === undefined ? undefined : Boolean(raw.conversion_enabled)
  };
}

export function adaptMetrics(value: unknown): Metrics {
  const raw = record(value);
  const source = raw.quotes_by_status === undefined ? first(raw.by_status, []) : raw.quotes_by_status;
  const byStatus = Array.isArray(source)
    ? source.map((entry) => {
      const row = record(entry);
      return { status: text(first(row.status)) as QuoteStatus, count: text(first(row.count), '0') };
    })
    : Object.entries(record(source)).map(([status, count]) => ({ status: status as QuoteStatus, count: text(count, '0') }));
  const quotes = Number(first(raw.quotes_total, raw.quotes_issued, 0));
  const accepted = byStatus.filter((row) => row.status === 'ACEPTADA' || row.status === 'CONVERTIDA').reduce((sum, row) => sum + Number(row.count), 0);
  const findCount = (status: string) => byStatus.find((row) => row.status === status)?.count ?? '0';
  return {
    quotes_issued: text(first(raw.quotes_total, raw.quotes_issued, '0')),
    conversion_rate: raw.conversion_rate === undefined ? (quotes ? String(accepted / quotes) : '0') : text(raw.conversion_rate),
    average_amount: raw.average_amount === undefined ? { amount: '0.00', currency: 'COP' } : asMoney(raw.average_amount),
    expired: text(first(raw.expired, findCount('VENCIDA'))),
    pending: text(first(raw.pending, findCount('EMITIDA'), findCount('ENVIADA'))),
    by_month: Array.isArray(raw.by_month) ? raw.by_month.map((entry) => {
      const row = record(entry);
      return { month: text(row.month), count: text(row.count, '0') };
    }) : [],
    by_status: byStatus
  };
}

export function adaptPlatformTenant(value: unknown, previous?: PlatformTenant): PlatformTenant {
  const raw = record(value);
  return {
    id: text(first(raw.id, raw.tenant_id), previous?.id ?? ''),
    name: text(first(raw.name, raw.razon_social), previous?.name ?? ''),
    slug: text(first(raw.slug, raw.tenant_id), previous?.slug ?? ''),
    status: (text(first(raw.status), previous?.status ?? 'ACTIVO')) as PlatformTenant['status'],
    plan: text(first(raw.plan), previous?.plan ?? '')
  };
}

export function adaptTelegramLink(value: unknown): TelegramLink {
  const raw = record(value);
  return { url: text(first(raw.deep_link, raw.url)), expires_at: text(first(raw.expires_at)) };
}

export function adaptResetToken(value: unknown): string {
  const raw = record(value);
  return text(first(raw.reset_url, raw.token, raw.url));
}
