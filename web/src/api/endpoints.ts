import { api, apiBlob, downloadBlob, type RequestOptions } from './client';
import {
  adaptAudit,
  adaptCatalogItem,
  adaptCategory,
  adaptCustomer,
  adaptHistory,
  adaptMetrics,
  adaptOrder,
  adaptPage,
  adaptPlatformTenant,
  adaptPublicQuote,
  adaptQuote,
  adaptResetToken,
  adaptResponse,
  adaptTax,
  adaptTenantSettings,
  adaptTelegramLink,
  adaptUser,
  adaptTotals,
  asMoney
} from './adapters';
import type {
  AuditEvent,
  CatalogItem,
  Category,
  Customer,
  CustomerType,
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
  QuoteVersion,
  ResponseChannel,
  Role,
  Tax,
  TelegramLink,
  TelegramStatus,
  TenantSettings,
  Totals,
  User
} from './types';

export const usesMockRoutes = import.meta.env.VITE_USE_MOCKS !== 'false' || import.meta.env.MODE === 'test';
export const platformListAvailable = usesMockRoutes;

const customerNames = new Map<string, string>();
const userNames = new Map<string, string>();
const draftValidUntil = new Map<string, string>();
let userNamesLoaded = false;

function validUntilKey(id: string): string {
  return `ce:quote-valid-until:${id}`;
}

function rememberValidUntil(id: string, value: string): void {
  if (!id || !value) return;
  draftValidUntil.set(id, value);
  try {
    window.sessionStorage.setItem(validUntilKey(id), value);
  } catch {
    return;
  }
}

function readValidUntil(id: string): string {
  const remembered = draftValidUntil.get(id);
  if (remembered) return remembered;
  try {
    return window.sessionStorage.getItem(validUntilKey(id)) ?? '';
  } catch {
    return '';
  }
}

function rememberCustomer(customer: Customer): void {
  if (customer.id && customer.name) customerNames.set(customer.id, customer.name);
}

function rememberCustomers(customers: Customer[]): void {
  customers.forEach(rememberCustomer);
}

function rememberUsers(users: User[]): void {
  users.forEach((user) => {
    if (user.id && user.name) userNames.set(user.id, user.name);
  });
}

async function ensureUserNames(): Promise<void> {
  if (userNamesLoaded) return;
  userNamesLoaded = true;
  try {
    rememberUsers((await listUsers()).items);
  } catch {
    return;
  }
}

function ifMatch(version: number | string): RequestOptions {
  return { ifMatch: String(version) };
}

function amount(value: string): string {
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric.toFixed(2) : '0.00';
}

function realRole(role: Role): Role {
  if (role === 'ADMIN' || role === 'PLATFORM_ADMIN') return 'BUSINESS_ADMIN';
  if (role === 'VIEWER') return 'SELLER';
  return role;
}

export async function listCustomers(search = ''): Promise<Page<Customer>> {
  const raw = await api<unknown>('/api/v1/customers', {
    query: usesMockRoutes ? { search, page_size: 100 } : { limit: 100 }
  });
  const page = adaptPage(raw, adaptCustomer);
  rememberCustomers(page.items);
  return page;
}

export async function getCustomer(id: string): Promise<Customer> {
  const raw = await api<unknown>(`/api/v1/customers/${id}`);
  const customer = adaptCustomer(raw);
  rememberCustomer(customer);
  return customer;
}

export interface CustomerInput {
  name: string;
  customerType: CustomerType;
  document: string;
  email: string;
  phone?: string;
  address?: string;
}

export async function createCustomer(input: CustomerInput): Promise<Customer> {
  const body = usesMockRoutes
    ? { name: input.name, customer_type: input.customerType, document: input.document, email: input.email, phone: input.phone ?? '', address: input.address ?? '' }
    : { nombre: input.name, customer_type: input.customerType, nit: input.document, email: input.email, telefono: input.phone ?? null, direccion: input.address ?? null };
  const customer = adaptCustomer(await api<unknown>('/api/v1/customers', { method: 'POST', body }));
  rememberCustomer(customer);
  return customer;
}

export async function updateCustomer(id: string, input: CustomerInput): Promise<Customer> {
  const body = usesMockRoutes
    ? { name: input.name, customer_type: input.customerType, document: input.document, email: input.email, phone: input.phone ?? '', address: input.address ?? '' }
    : { nombre: input.name, customer_type: input.customerType, nit: input.document, email: input.email, telefono: input.phone ?? null, direccion: input.address ?? null };
  const customer = adaptCustomer(await api<unknown>(`/api/v1/customers/${id}`, { method: 'PATCH', body }));
  rememberCustomer(customer);
  return customer;
}

export async function forgotPassword(email: string): Promise<void> {
  await api<void>('/api/v1/auth/password/forgot', { method: 'POST', body: { email }, public: true });
}

export async function resetPassword(token: string, password: string, confirmPassword: string): Promise<void> {
  const body = usesMockRoutes
    ? { token, password, confirm_password: confirmPassword }
    : { token, new_password: password };
  await api<void>('/api/v1/auth/password/reset', { method: 'POST', body, public: true });
}

export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await api<void>('/api/v1/auth/password/change', {
    method: 'POST',
    body: { current_password: currentPassword, new_password: newPassword }
  });
}

export async function listUsers(): Promise<Page<User>> {
  const page = adaptPage(await api<unknown>('/api/v1/users'), adaptUser);
  rememberUsers(page.items);
  return page;
}

export async function createUser(name: string, email: string, password: string, role: Role): Promise<User> {
  const body = usesMockRoutes
    ? { name, email, role }
    : { full_name: name, email, password, role: realRole(role) };
  return adaptUser(await api<unknown>('/api/v1/users', { method: 'POST', body }));
}

export async function resetUserPassword(id: string): Promise<string> {
  const raw = await api<unknown>(`/api/v1/users/${id}/password-reset-token`, { method: 'POST' });
  return adaptResetToken(raw);
}

export async function deactivateUser(user: User): Promise<User> {
  const body = usesMockRoutes ? { status: 'INACTIVO' } : { state: 'INACTIVE' };
  return adaptUser(await api<unknown>(`/api/v1/users/${user.id}`, { method: 'PATCH', body }));
}

export async function listCatalog(): Promise<{ categories: Category[]; items: CatalogItem[]; taxes: Tax[] }> {
  const [categories, items, taxes] = await Promise.all([
    api<unknown>('/api/v1/categories'),
    api<unknown>('/api/v1/catalog-items'),
    api<unknown>('/api/v1/taxes')
  ]);
  return {
    categories: adaptPage(categories, adaptCategory).items,
    items: adaptPage(items, adaptCatalogItem).items,
    taxes: adaptPage(taxes, adaptTax).items
  };
}

export async function createCategory(name: string): Promise<Category> {
  return adaptCategory(await api<unknown>('/api/v1/categories', { method: 'POST', body: { name } }));
}

export interface CatalogItemInput {
  name: string;
  code: string;
  description: string;
  reference: string;
  unit: string;
  price: string;
  categoryId: string | null;
  defaultTaxId: string | null;
}

export async function createCatalogItem(input: CatalogItemInput): Promise<CatalogItem> {
  const body = usesMockRoutes
    ? {
      name: input.name,
      code: input.code,
      description: input.description,
      reference: input.reference,
      category_id: input.categoryId,
      unit: input.unit,
      unit_price: { amount: amount(input.price), currency: 'COP' }
    }
    : {
      category_id: input.categoryId || null,
      sku: input.code || `SKU-${Date.now()}`,
      name: input.name,
      description: input.description,
      reference: input.reference || null,
      unit: input.unit,
      unit_price: amount(input.price),
      default_tax_id: input.defaultTaxId,
      active: true
    };
  return adaptCatalogItem(await api<unknown>('/api/v1/catalog-items', { method: 'POST', body }));
}

export async function updateCatalogItem(id: string, input: CatalogItemInput): Promise<CatalogItem> {
  const body = usesMockRoutes
    ? {
      name: input.name,
      code: input.code,
      description: input.description,
      reference: input.reference,
      category_id: input.categoryId,
      unit: input.unit,
      unit_price: { amount: amount(input.price), currency: 'COP' }
    }
    : {
      category_id: input.categoryId,
      sku: input.code,
      name: input.name,
      description: input.description,
      reference: input.reference || null,
      unit: input.unit,
      unit_price: amount(input.price),
      default_tax_id: input.defaultTaxId,
      active: true
    };
  return adaptCatalogItem(await api<unknown>(`/api/v1/catalog-items/${id}`, { method: 'PATCH', body }));
}

export async function createTax(name: string, rate: string): Promise<Tax> {
  return adaptTax(await api<unknown>('/api/v1/taxes', { method: 'POST', body: { name, rate } }));
}

export async function listQuotes(search = '', status = ''): Promise<Page<Quote>> {
  const raw = await api<unknown>('/api/v1/quotes', {
    query: usesMockRoutes
      ? { search, status: status || undefined, page_size: 100 }
      : { limit: 100 }
  });
  return adaptPage(raw, (entry) => adaptQuote(entry, customerNames.get(String((entry as { customer_id?: string })?.customer_id ?? '')) ?? ''));
}

export async function getQuote(id: string): Promise<Quote> {
  const raw = await api<unknown>(`/api/v1/quotes/${id}`);
  const quote = adaptQuote(raw);
  if (!quote.customer_name && quote.customer_id) {
    const cached = customerNames.get(quote.customer_id);
    if (cached) quote.customer_name = cached;
    else {
      try {
        const customer = await getCustomer(quote.customer_id);
        quote.customer_name = customer.name;
      } catch {
        quote.customer_name = '';
      }
    }
  }
  return quote;
}

export interface QuoteDraftLineInput {
  catalogItemId: string | null;
  description: string;
  unit: string;
  quantity: number;
  unitPrice: Money;
  discountType: 'PERCENT' | 'AMOUNT';
  discountValue: string;
  taxRate: string;
}

export interface QuoteAdditionalChargeInput {
  description: string;
  amount: string;
  taxable: boolean;
  taxRate: string;
}

export interface QuoteDraftInput {
  customerId: string;
  sellerId: string;
  items: QuoteDraftLineInput[];
  additionalCharges: QuoteAdditionalChargeInput[];
  globalDiscount: string;
  notesInternal: string;
  notesPublic: string;
  validUntil: string;
}

function quoteLines(items: Array<QuoteDraftLineInput | QuoteItem>): Record<string, unknown>[] {
  return items.map((item) => {
    if ('catalogItemId' in item) {
      return {
        catalog_item_id: item.catalogItemId,
        description: item.description,
        unit: item.unit,
        quantity: Math.max(1, Math.round(Number(item.quantity) || 1)),
        unit_price: { amount: amount(item.unitPrice.amount), currency: item.unitPrice.currency || 'COP' },
        line_discount: { type: item.discountType, value: amount(item.discountValue) },
        tax_rate: amount(item.taxRate)
      };
    }

    return {
      catalog_item_id: item.catalog_item_id,
      description: item.description,
      unit: item.unit ?? 'unidad',
      quantity: Math.max(1, Math.round(Number(item.quantity) || 1)),
      unit_price: { amount: amount(item.unit_price.amount), currency: item.unit_price.currency || 'COP' },
      line_discount: { type: 'AMOUNT', value: amount(item.discount.amount) },
      tax_rate: amount(item.tax_rate ?? '0.00')
    };
  });
}

function quoteDraftBody(input: QuoteDraftInput): Record<string, unknown> {
  const globalDiscount = Number(input.globalDiscount) > 0
    ? { type: 'PERCENT', value: amount(input.globalDiscount) }
    : null;
  const additionals = input.additionalCharges.filter((charge) => charge.description.trim() && Number(charge.amount) > 0)
    .map((charge) => ({
      kind: 'OTRO',
      description: charge.description.trim(),
      unit: 'unidad',
      amount: { amount: amount(charge.amount), currency: 'COP' },
      taxable: charge.taxable,
      tax_rate: charge.taxable ? amount(charge.taxRate) : '0.00'
    }));
  return {
    customer_id: input.customerId,
    seller_id: input.sellerId,
    lines: quoteLines(input.items),
    additional_charges: additionals,
    global_discount: globalDiscount,
    conditions: input.notesPublic,
    notes: input.notesInternal,
    valid_until: input.validUntil
  };
}

export async function createQuote(input: QuoteDraftInput): Promise<{ id: string }> {
  const body = usesMockRoutes
    ? {
      ...quoteDraftBody(input),
      items: quoteLines(input.items).map((line, index) => ({
        ...line,
        id: `draft-${index + 1}`,
        discount: { amount: input.items[index].discountType === 'AMOUNT' ? amount(input.items[index].discountValue) : '0.00', currency: input.items[index].unitPrice.currency },
        line_total: { amount: '0.00', currency: input.items[index].unitPrice.currency }
      })),
      notes_internal: input.notesInternal,
      notes_public: input.notesPublic
    }
    : quoteDraftBody(input);
  const raw = await api<unknown>('/api/v1/quotes', { method: 'POST', body });
  const created = adaptQuote(raw);
  rememberValidUntil(created.id, input.validUntil);
  return { id: created.id };
}

export async function previewQuote(input: QuoteDraftInput): Promise<Totals> {
  const totals = await api<unknown>('/api/v1/quotes/preview', {
    method: 'POST',
    body: quoteDraftBody(input)
  });
  return adaptTotals(recordResponse(totals).totals);
}

export async function updateQuote(quote: Quote, patch: Partial<Quote>): Promise<Quote> {
  const body = usesMockRoutes
    ? {
      customer_id: patch.customer_id,
      items: patch.items,
      global_discount_rate: patch.global_discount_rate,
      notes_internal: patch.notes_internal,
      notes_public: patch.notes_public,
      valid_until: patch.valid_until
    }
    : {
      customer_id: patch.customer_id ?? quote.customer_id,
      seller_id: undefined,
      lines: patch.items ? quoteLines(patch.items) : undefined,
      global_discount: patch.global_discount_rate === undefined
        ? undefined
        : Number(patch.global_discount_rate) > 0
          ? { type: 'PERCENT', value: amount(patch.global_discount_rate) }
          : null,
      conditions: patch.notes_public ?? quote.notes_public,
      notes: patch.notes_internal ?? quote.notes_internal,
      valid_until: patch.valid_until ?? quote.valid_until ?? undefined
    };
  return adaptQuote(await api<unknown>(`/api/v1/quotes/${quote.id}`, {
    method: 'PATCH',
    body,
    ...ifMatch(quote.version)
  }));
}

export async function issueQuote(quote: Quote): Promise<Quote> {
  const body = { valid_until: quote.valid_until || readValidUntil(quote.id) || null };
  return adaptQuote(await api<unknown>(`/api/v1/quotes/${quote.id}/issue`, {
    method: 'POST',
    body,
    ...ifMatch(quote.version)
  }));
}

export async function newVersionQuote(quote: Quote, reason: string): Promise<Quote> {
  return adaptQuote(await api<unknown>(`/api/v1/quotes/${quote.id}/new-version`, {
    method: 'POST',
    body: { reason },
    ...ifMatch(quote.version)
  }));
}

export async function cancelQuote(quote: Quote, reason: string): Promise<Quote> {
  return adaptQuote(await api<unknown>(`/api/v1/quotes/${quote.id}/cancel`, {
    method: 'POST',
    body: { reason },
    ...ifMatch(quote.version)
  }));
}

export async function duplicateQuote(quote: Quote): Promise<Quote> {
  return adaptQuote(await api<unknown>(`/api/v1/quotes/${quote.id}/duplicate`, { method: 'POST', body: {} }));
}

export async function getQuoteHistory(id: string): Promise<QuoteVersion[]> {
  return adaptHistory(await api<unknown>(`/api/v1/quotes/${id}/history`));
}

export async function listAuditEvents(entityId?: string): Promise<AuditEvent[]> {
  await ensureUserNames();
  const events = adaptPage(await api<unknown>('/api/v1/audit-events'), adaptAudit).items.map((event) => ({
    ...event,
    actor: userNames.get(event.actor) ?? event.actor
  }));
  return entityId ? events.filter((event) => event.entity_id === entityId) : events;
}

export async function getQuoteAudit(id: string): Promise<AuditEvent[]> {
  if (usesMockRoutes) return adaptPage(await api<unknown>(`/api/v1/quotes/${id}/audit`), adaptAudit).items;
  return listAuditEvents(id);
}

export async function getQuoteResponses(id: string): Promise<QuoteResponse[]> {
  if (usesMockRoutes) return adaptPage(await api<unknown>(`/api/v1/quotes/${id}/responses`), (entry) => adaptResponse(entry)).items;
  const events = await listAuditEvents(id);
  return events
    .filter((event) => /RESPONSE/i.test(event.action))
    .map((event) => adaptResponse({
      response_id: event.id,
      type: /RECHAZAR/.test(event.detail) ? 'RECHAZAR' : /AJUSTAR/.test(event.detail) ? 'AJUSTAR' : 'ACEPTAR',
      note: event.detail,
      occurred_at: event.created_at,
      channel: 'MANUAL'
    }));
}

export async function recordManualResponse(
  id: string,
  type: DecisionType,
  note: string,
  channel: ResponseChannel
): Promise<QuoteResponse> {
  const apiChannel: ResponseChannel = !usesMockRoutes && (channel === 'MANUAL' || channel === 'EMAIL') ? 'TELEFONO' : channel;
  const body = usesMockRoutes
    ? { decision: type, comment: note, channel: apiChannel }
    : { type, note: note || null, channel: apiChannel, occurred_at: new Date().toISOString() };
  const raw = await api<unknown>(`/api/v1/quotes/${id}/responses`, { method: 'POST', body });
  return adaptResponse(raw, { decision: type, comment: note, channel: apiChannel });
}

export async function publicLink(quoteId: string): Promise<TelegramLink> {
  const raw = await api<unknown>(`/api/v1/quotes/${quoteId}/public-link`, {
    method: 'POST',
    body: { reason: 'USER_REQUEST' }
  });
  const data = raw as { url?: string; public_url?: string; expires_at?: string; expires_at_action?: string };
  return {
    url: String(data.url ?? data.public_url ?? ''),
    expires_at: String(data.expires_at ?? data.expires_at_action ?? '')
  };
}

export async function convertQuoteToOrder(id: string): Promise<string> {
  const raw = await api<unknown>(`/api/v1/quotes/${id}/convert-to-order`, { method: 'POST' });
  const data = raw as { order_number?: string };
  return String(data.order_number ?? '');
}

export async function shareQuote(quote: Quote, channel: 'MANUAL' | 'WHATSAPP' | 'OTRO', recipient: string): Promise<void> {
  await api(`/api/v1/quotes/${quote.id}/share`, {
    method: 'POST',
    body: { channel, recipient: recipient || null, note: null },
    ...ifMatch(quote.version)
  });
}

export async function sendQuoteTelegram(quoteId: string, customerId: string): Promise<void> {
  const quote = await getQuote(quoteId);
  if (usesMockRoutes) {
    await api(`/api/v1/quotes/${quoteId}/share`, {
      method: 'POST',
      body: { channel: 'TELEGRAM', recipient: customerId },
      ...ifMatch(quote.version)
    });
    return;
  }
  await api(`/api/v1/quotes/${quoteId}/share/telegram`, { method: 'POST', ...ifMatch(quote.version) });
}

export async function quotePdf(id: string, code: string): Promise<void> {
  const blob = await apiBlob(`/api/v1/quotes/${id}/pdf`);
  downloadBlob(blob, `${code || id}.pdf`);
}

export async function getPublicQuote(token: string): Promise<PublicQuote> {
  const path = usesMockRoutes ? `/public/quotes/${token}` : `/public/v1/quotes/${token}`;
  return adaptPublicQuote(await api<unknown>(path, { public: true }));
}

export async function respondPublicQuote(token: string, type: DecisionType, note: string): Promise<string> {
  const body = usesMockRoutes
    ? { decision: type, comment: note }
    : { type, note: note || null };
  const path = usesMockRoutes ? `/public/quotes/${token}/responses` : `/public/v1/quotes/${token}/response`;
  const raw = recordResponse(await api<unknown>(path, { method: 'POST', body, public: true }));
  return String(raw.status ?? type);
}

function recordResponse(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' ? value as Record<string, unknown> : {};
}

export async function publicPdf(token: string, code: string): Promise<void> {
  const path = usesMockRoutes ? `/public/quotes/${token}/pdf` : `/public/v1/quotes/${token}/pdf`;
  const blob = await apiBlob(path, { public: true });
  downloadBlob(blob, `${code || token}.pdf`);
}

export async function listOrders(): Promise<Order[]> {
  return adaptPage(await api<unknown>('/api/v1/orders'), adaptOrder).items;
}

export async function getOrder(id: string): Promise<Order> {
  return adaptOrder(await api<unknown>(`/api/v1/orders/${id}`));
}

export async function updateOrder(order: Order, status: OrderStatus, reason?: string): Promise<Order> {
  const path = usesMockRoutes ? `/api/v1/orders/${order.id}/status` : `/api/v1/orders/${order.id}`;
  const body = usesMockRoutes ? { status } : { state: status, reason: reason ?? null };
  return adaptOrder(await api<unknown>(path, {
    method: 'PATCH',
    body,
    ...ifMatch(order.version ?? 1)
  }));
}

export interface QuoteReportFilters {
  fromDate?: string;
  toDate?: string;
  customerId?: string;
  sellerId?: string;
  status?: string;
  minTotalCents?: number;
  maxTotalCents?: number;
  page?: number;
  pageSize?: number;
}

export async function getMetrics(filters: QuoteReportFilters = {}): Promise<Metrics> {
  const path = usesMockRoutes ? '/api/v1/reports/metrics' : '/api/v1/reports/quote-metrics';
  const query = {
    from_date: filters.fromDate || undefined,
    to_date: filters.toDate || undefined,
    customer_id: filters.customerId || undefined,
    seller_id: filters.sellerId || undefined,
    status: filters.status || undefined,
    min_total: filters.minTotalCents,
    max_total: filters.maxTotalCents,
    page: filters.page ?? 1,
    page_size: filters.pageSize ?? 50
  };
  return adaptMetrics(await api<unknown>(path, { query }));
}

export async function getTelegramStatus(customerId: string): Promise<TelegramStatus> {
  if (usesMockRoutes) {
    const raw = recordResponse(await api<unknown>(`/api/v1/customers/${customerId}/telegram-status`));
    return { linked: Boolean(raw.linked), verified: Boolean(raw.verified ?? raw.linked) };
  }
  const customer = await getCustomer(customerId);
  const linked = customer.telegram_status === 'LINKED';
  return { linked, verified: linked };
}

export async function createTelegramLink(customerId: string): Promise<TelegramLink> {
  const path = usesMockRoutes
    ? `/api/v1/customers/${customerId}/telegram-link`
    : `/api/v1/customers/${customerId}/telegram/link`;
  return adaptTelegramLink(await api<unknown>(path, { method: 'POST' }));
}

export async function deleteTelegramLink(customerId: string): Promise<void> {
  const path = usesMockRoutes
    ? `/api/v1/customers/${customerId}/telegram-link`
    : `/api/v1/customers/${customerId}/telegram`;
  await api<void>(path, { method: 'DELETE' });
}

export async function getTenantSettings(): Promise<TenantSettings> {
  return adaptTenantSettings(await api<unknown>('/api/v1/tenant/settings'));
}

export async function updateTenantSettings(form: TenantSettings): Promise<TenantSettings> {
  const body = usesMockRoutes
    ? form
    : {
      razon_social: form.name,
      identificacion: form.nit,
      email_contacto: form.email,
      telefono_contacto: form.phone ?? null,
      direccion: form.address ?? null,
      contacto_nombre: form.contact_name ?? null,
      primary_color: form.primary_color ?? '#2563eb',
      days_valid: form.quote_validity_days,
      quote_prefix: form.quote_prefix ?? 'COT',
      order_prefix: form.order_prefix ?? 'PED',
      conditions: form.conditions ?? '',
      conversion_enabled: form.conversion_enabled ?? true,
      default_template_key: form.default_template_key ?? 'default',
      discount_presets: form.discount_presets,
      logo: form.logo,
      remove_logo: form.remove_logo,
    };
  return adaptTenantSettings(await api<unknown>('/api/v1/tenant/settings', { method: 'PATCH', body }));
}

export async function listPlatformTenants(): Promise<PlatformTenant[]> {
  if (!usesMockRoutes) return [];
  return adaptPage(await api<unknown>('/api/v1/platform/tenants'), adaptPlatformTenant).items;
}

export interface PlatformTenantInput {
  name: string;
  slug: string;
  nit: string;
  email: string;
  adminName: string;
  adminEmail: string;
}

export async function createPlatformTenant(
  input: PlatformTenantInput
): Promise<{ tenant: PlatformTenant; initialPassword?: string }> {
  const body = usesMockRoutes
    ? { name: input.name, slug: input.slug }
    : {
      razon_social: input.name,
      nit: input.nit,
      email_contacto: input.email,
      admin: { full_name: input.adminName, email: input.adminEmail }
    };
  const raw = await api<unknown>('/api/v1/platform/tenants', { method: 'POST', body });
  const response = recordResponse(raw);
  const initialPassword = typeof response.initial_password === 'string'
    ? response.initial_password
    : undefined;
  return {
    tenant: adaptPlatformTenant(raw, { id: '', name: input.name, slug: input.slug, status: 'ACTIVO', plan: '' }),
    initialPassword
  };
}

export async function changePlatformTenantState(tenant: PlatformTenant, status: PlatformTenant['status']): Promise<PlatformTenant> {
  const body = usesMockRoutes ? { status } : { active: status === 'ACTIVO', reason: status };
  const raw = await api<unknown>(`/api/v1/platform/tenants/${tenant.id}/state`, { method: 'PATCH', body });
  return adaptPlatformTenant(raw, { ...tenant, status });
}

export function money(value: string, currency = 'COP'): Money {
  return asMoney({ amount: value, currency });
}
