import { http, HttpResponse, type DefaultBodyType } from 'msw';
import { t } from '../i18n/es';
import {
  audit,
  currentUser,
  db,
  isAdmin,
  isoFuture,
  metrics,
  pdfBytes,
  publicTokenFor
} from './data';
import type {
  CatalogItem,
  Category,
  Customer,
  Money,
  Order,
  PlatformTenant,
  Quote,
  QuoteItem,
  QuoteVersion,
  Tax,
  Totals,
  User
} from '../api/types';

function problem(status: number, title: string, detail: string, code?: string, fieldErrors?: Record<string, string>) {
  return HttpResponse.json(
    { status, title, detail, code, correlation_id: 'mock-correlation', field_errors: fieldErrors },
    { status, headers: { 'Content-Type': 'application/problem+json' } }
  );
}

function unauthenticated() {
  return problem(401, t('errors.401.title'), t('errors.401.detail'));
}

function forbidden() {
  return problem(403, t('errors.403.title'), t('errors.403.detail'));
}

function badRequest(fieldErrors?: Record<string, string>) {
  return problem(422, t('errors.422.title'), t('errors.422.detail'), undefined, fieldErrors);
}

function conflict(detail: string, code?: string) {
  return problem(409, t('errors.409.title'), detail, code);
}

function csrfValid(request: Request): boolean {
  if (request.method === 'GET' || request.method === 'HEAD') return true;
  return request.headers.get('X-CSRF-Token') === db.csrf;
}

function sessionGuard(request: Request, adminOnly = false): User | HttpResponse<DefaultBodyType> {
  const user = currentUser();
  if (!user) return unauthenticated();
  if (!csrfValid(request)) return problem(403, t('errors.csrf.title'), t('errors.csrf.detail'), 'csrf_invalid');
  if (adminOnly && !isAdmin(user)) return forbidden();
  return user;
}

function cents(amount: string): number {
  return Math.round(Number(amount) * 100);
}

function money(valueCents: number, currency: string): Money {
  return { amount: (valueCents / 100).toFixed(2), currency };
}

function computeTotals(items: QuoteItem[], currency: string): Totals {
  const subtotal = items.reduce(
    (sum, item) => sum + Math.round(Number(item.quantity) * cents(item.unit_price.amount)) - cents(item.discount.amount),
    0
  );
  const taxRate = Number(db.settings.tax_rate);
  const taxes = db.taxes.filter((tax) => tax.active).map((tax) => ({
    name: tax.name,
    ...money(Math.round(subtotal * Number(tax.rate) || subtotal * taxRate), currency)
  })) as unknown as Money[];
  const taxTotal = taxes.reduce((sum, tax) => sum + cents(tax.amount), 0);
  return { subtotal: money(subtotal, currency), taxes, total: money(subtotal + taxTotal, currency) };
}

function validateItems(raw: unknown): { items: QuoteItem[]; errors: Record<string, string> } {
  const source = Array.isArray(raw) ? raw : [];
  const errors: Record<string, string> = {};
  const items: QuoteItem[] = source.map((entry, index) => {
    const item = entry as Partial<QuoteItem>;
    const quantity = Number(item.quantity);
    const unitPrice = item.unit_price?.amount ?? '0';
    const discount = item.discount?.amount ?? '0';
    if (!Number.isFinite(quantity) || quantity <= 0) errors[`items.${index}.quantity`] = t('validation.positive');
    if (!Number.isFinite(Number(unitPrice)) || Number(unitPrice) <= 0) errors[`items.${index}.unit_price`] = t('validation.positive');
    if (Number(discount) < 0) errors[`items.${index}.discount`] = t('validation.number');
    return {
      id: item.id ?? `qi-${index + 1}`,
      catalog_item_id: item.catalog_item_id ?? null,
      description: item.description ?? '',
      quantity: String(quantity || 0),
      unit_price: { amount: String(unitPrice), currency: item.unit_price?.currency ?? db.settings.currency },
      discount: { amount: String(discount), currency: item.discount?.currency ?? db.settings.currency },
      line_total: money(Math.max(0, Math.round(quantity * cents(String(unitPrice)) - cents(String(discount)))), db.settings.currency)
    };
  });
  if (items.length === 0) errors.items = t('quotes.missingItems');
  return { items, errors };
}

function buildQuote(body: Record<string, unknown>): Quote | HttpResponse<DefaultBodyType> {
  const customerId = String(body.customer_id ?? '');
  if (!db.customers.some((customer) => customer.id === customerId)) {
    return badRequest({ customer_id: t('validation.required') });
  }
  const { items, errors } = validateItems(body.items);
  if (Object.keys(errors).length > 0) return badRequest(errors);
  return {
    id: `q-${db.quotes.length + 1}`,
    code: '',
    version: 1,
    status: 'BORRADOR',
    customer_id: customerId,
    customer_name: db.customers.find((customer) => customer.id === customerId)?.name ?? '',
    items,
    totals: computeTotals(items, db.settings.currency),
    notes_internal: String(body.notes_internal ?? ''),
    notes_public: String(body.notes_public ?? ''),
    valid_until: String(body.valid_until ?? isoFuture(db.settings.quote_validity_days)),
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    public_token: undefined,
    responses: [],
    shares: [],
    history: []
  };
}

function findQuote(id: string): Quote | undefined {
  return db.quotes.find((quote) => quote.id === id);
}

function paginate<T>(items: T[], url: URL): { items: T[]; total: number; page: number; pageSize: number } {
  const page = Math.max(1, Number(url.searchParams.get('page') ?? 1));
  const pageSize = Math.max(1, Number(url.searchParams.get('page_size') ?? 20));
  return { items: items.slice((page - 1) * pageSize, page * pageSize), total: items.length, page, pageSize };
}

function pdfResponse(title: string) {
  return new HttpResponse(pdfBytes(title).buffer as ArrayBuffer, {
    headers: {
      'Content-Type': 'application/pdf',
      'Content-Disposition': `attachment; filename="${title}.pdf"`
    }
  });
}

function requireVersion(request: Request, quote: Quote): HttpResponse<DefaultBodyType> | undefined {
  const ifMatch = request.headers.get('If-Match');
  if (ifMatch && Number(ifMatch.replace(/"/g, '')) !== quote.version) {
    return problem(412, t('errors.412.title'), t('errors.412.detail'));
  }
  return undefined;
}

function registerShare(quote: Quote, channel: string, recipient: string, verified: boolean) {
  quote.shares.unshift({
    id: `s-${quote.shares.length + 1}`,
    channel: channel as Quote['shares'][number]['channel'],
    created_at: new Date().toISOString(),
    recipient,
    verified
  });
  quote.status = quote.status === 'BORRADOR' ? 'ENVIADA' : quote.status;
  audit('SHARE', 'quote', quote.id, channel);
}

export const handlers = [
  http.post('*/api/v1/auth/login', async ({ request }) => {
    const body = (await request.json()) as { email?: string; password?: string };
    const user = db.users.find((candidate) => candidate.email === body.email);
    if (!user || user.status !== 'ACTIVO' || !body.password || body.password.length < 4) {
      return problem(401, t('errors.401.title'), t('auth.sessionExpired'));
    }
    db.currentUserId = user.id;
    audit('LOGIN', 'session', user.id);
    return HttpResponse.json({
      user,
      csrf_token: db.csrf,
      features: db.settings.features,
      expires_at: isoFuture(1)
    });
  }),

  http.post('*/api/v1/auth/logout', ({ request }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    db.currentUserId = '';
    return new HttpResponse(null, { status: 204 });
  }),

  http.get('*/api/v1/auth/session', () => {
    const user = currentUser();
    if (!user) return unauthenticated();
    return HttpResponse.json({
      user,
      csrf_token: db.csrf,
      features: db.settings.features,
      expires_at: isoFuture(1)
    });
  }),

  http.post('*/api/v1/auth/password/forgot', async ({ request }) => {
    const body = (await request.json()) as { email?: string };
    const user = db.users.find((candidate) => candidate.email === body.email);
    if (user) db.resetTokens.set(user.id, `reset_${Math.random().toString(36).slice(2, 12)}`);
    return HttpResponse.json({ accepted: true });
  }),

  http.post('*/api/v1/auth/password/reset', async ({ request }) => {
    const body = (await request.json()) as { token?: string; password?: string };
    const found = [...db.resetTokens.entries()].find(([, token]) => token === body.token);
    if (!found || !body.password || body.password.length < 8) return badRequest({ password: t('validation.password') });
    db.resetTokens.delete(found[0]);
    return HttpResponse.json({ updated: true });
  }),

  http.get('*/api/v1/tenant/settings', ({ request }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.settings);
  }),

  http.patch('*/api/v1/tenant/settings', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<typeof db.settings>;
    db.settings = { ...db.settings, ...body, features: { ...db.settings.features, ...(body.features ?? {}) } };
    audit('PATCH', 'tenant_settings', 't-1');
    return HttpResponse.json(db.settings);
  }),

  http.get('*/api/v1/users', ({ request }) => {
    const url = new URL(request.url);
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const search = (url.searchParams.get('search') ?? '').toLowerCase();
    return HttpResponse.json(paginate(db.users.filter((user) => `${user.name} ${user.email}`.toLowerCase().includes(search)), url));
  }),

  http.post('*/api/v1/users', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<User>;
    const errors: Record<string, string> = {};
    if (!body.name) errors.name = t('validation.required');
    if (!body.email?.includes('@')) errors.email = t('validation.email');
    if (Object.keys(errors).length) return badRequest(errors);
    const user: User = {
      id: `u-${db.users.length + 1}`,
      name: String(body.name),
      email: String(body.email),
      role: body.role ?? 'SELLER',
      status: 'ACTIVO'
    };
    db.users.push(user);
    return HttpResponse.json(user, { status: 201 });
  }),

  http.patch('*/api/v1/users/:id', async ({ request, params }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const user = db.users.find((candidate) => candidate.id === params.id);
    if (!user) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const body = (await request.json()) as Partial<User>;
    Object.assign(user, body);
    return HttpResponse.json(user);
  }),

  http.post('*/api/v1/users/:id/password-reset-token', ({ request, params }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const token = `reset_${Math.random().toString(36).slice(2, 12)}`;
    db.resetTokens.set(String(params.id), token);
    return HttpResponse.json({ token, url: `/recuperar?token=${token}`, expires_at: isoFuture(1) });
  }),

  http.get('*/api/v1/platform/tenants', ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.tenants);
  }),

  http.post('*/api/v1/platform/tenants', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<PlatformTenant>;
    if (!body.name || !body.slug) return badRequest({ name: t('validation.required') });
    const tenant: PlatformTenant = {
      id: `t-${db.tenants.length + 1}`,
      name: body.name,
      slug: body.slug,
      plan: body.plan ?? 'BASICO',
      status: 'ACTIVO'
    };
    db.tenants.push(tenant);
    return HttpResponse.json(tenant, { status: 201 });
  }),

  http.patch('*/api/v1/platform/tenants/:id/state', async ({ request, params }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const tenant = db.tenants.find((candidate) => candidate.id === params.id);
    if (!tenant) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const body = (await request.json()) as { status?: PlatformTenant['status'] };
    tenant.status = body.status ?? tenant.status;
    return HttpResponse.json(tenant);
  }),

  http.get('*/api/v1/customers', ({ request }) => {
    const url = new URL(request.url);
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const search = (url.searchParams.get('search') ?? '').toLowerCase();
    return HttpResponse.json(paginate(db.customers.filter((customer) => `${customer.name} ${customer.document}`.toLowerCase().includes(search)), url));
  }),

  http.post('*/api/v1/customers', async ({ request }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<Customer>;
    if (!body.name || !body.document) return badRequest({ name: t('validation.required') });
    const customer: Customer = {
      id: `c-${db.customers.length + 1}`,
      name: body.name,
      document: body.document,
      email: body.email ?? '',
      phone: body.phone ?? '',
      address: body.address ?? '',
      telegram_linked: false,
      created_at: new Date().toISOString()
    };
    db.customers.push(customer);
    return HttpResponse.json(customer, { status: 201 });
  }),

  http.get('*/api/v1/customers/:id', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const customer = db.customers.find((candidate) => candidate.id === params.id);
    return customer ? HttpResponse.json(customer) : problem(404, t('errors.404.title'), t('errors.404.detail'));
  }),

  http.patch('*/api/v1/customers/:id', async ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const customer = db.customers.find((candidate) => candidate.id === params.id);
    if (!customer) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    Object.assign(customer, (await request.json()) as Partial<Customer>);
    return HttpResponse.json(customer);
  }),

  http.post('*/api/v1/customers/:id/telegram-link', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const customer = db.customers.find((candidate) => candidate.id === params.id);
    if (!customer) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    return HttpResponse.json({ url: `https://t.me/CotizacionExpressBot?start=bind_${customer.id}_${Math.random().toString(36).slice(2, 8)}`, expires_at: isoFuture(1) });
  }),

  http.get('*/api/v1/customers/:id/telegram-status', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const customer = db.customers.find((candidate) => candidate.id === params.id);
    if (!customer) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    return HttpResponse.json({ linked: customer.telegram_linked, verified: customer.telegram_linked });
  }),

  http.delete('*/api/v1/customers/:id/telegram-link', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const customer = db.customers.find((candidate) => candidate.id === params.id);
    if (!customer) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const pending = db.quotes.some((quote) => quote.customer_id === customer.id && quote.shares.some((share) => share.channel === 'TELEGRAM'));
    if (pending) return conflict(t('customers.telegramLink.blocked'), 'telegram_link_blocked');
    customer.telegram_linked = false;
    return new HttpResponse(null, { status: 204 });
  }),

  http.get('*/api/v1/categories', ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.categories);
  }),

  http.post('*/api/v1/categories', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<Category>;
    if (!body.name) return badRequest({ name: t('validation.required') });
    const category: Category = { id: `cat-${db.categories.length + 1}`, name: body.name, code: body.code ?? '' };
    db.categories.push(category);
    return HttpResponse.json(category, { status: 201 });
  }),

  http.get('*/api/v1/catalog-items', ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.items);
  }),

  http.post('*/api/v1/catalog-items', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<CatalogItem>;
    if (!body.name || !body.unit_price) return badRequest({ name: t('validation.required') });
    const item: CatalogItem = {
      id: `i-${db.items.length + 1}`,
      name: body.name,
      code: body.code ?? '',
      description: body.description ?? '',
      unit_price: body.unit_price,
      category_id: body.category_id ?? db.categories[0]?.id ?? '',
      unit: body.unit ?? 'unidad',
      active: true
    };
    db.items.push(item);
    return HttpResponse.json(item, { status: 201 });
  }),

  http.patch('*/api/v1/catalog-items/:id', async ({ request, params }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const item = db.items.find((candidate) => candidate.id === params.id);
    if (!item) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    Object.assign(item, (await request.json()) as Partial<CatalogItem>);
    return HttpResponse.json(item);
  }),

  http.get('*/api/v1/taxes', ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.taxes);
  }),

  http.post('*/api/v1/taxes', async ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    const body = (await request.json()) as Partial<Tax>;
    if (!body.name || !body.rate) return badRequest({ name: t('validation.required') });
    const tax: Tax = { id: `tax-${db.taxes.length + 1}`, name: body.name, rate: body.rate, active: true };
    db.taxes.push(tax);
    return HttpResponse.json(tax, { status: 201 });
  }),

  http.get('*/api/v1/quotes', ({ request }) => {
    const url = new URL(request.url);
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const search = (url.searchParams.get('search') ?? '').toLowerCase();
    const status = url.searchParams.get('status');
    const items = db.quotes.filter(
      (quote) =>
        (!status || quote.status === status) &&
        `${quote.code} ${quote.customer_name}`.toLowerCase().includes(search)
    );
    return HttpResponse.json(paginate(items, url));
  }),

  http.post('*/api/v1/quotes', async ({ request }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = buildQuote((await request.json()) as Record<string, unknown>);
    if (quote instanceof HttpResponse) return quote;
    db.quotes.unshift(quote);
    audit('CREATE', 'quote', quote.id);
    return HttpResponse.json(quote, { status: 201 });
  }),

  http.get('*/api/v1/quotes/:id', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const { public_token: ignored, ...safe } = quote;
    void ignored;
    return HttpResponse.json(safe);
  }),

  http.patch('*/api/v1/quotes/:id', async ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const versionProblem = requireVersion(request, quote);
    if (versionProblem) return versionProblem;
    const body = (await request.json()) as Record<string, unknown>;
    if (body.customer_id !== undefined) {
      const customer = db.customers.find((candidate) => candidate.id === body.customer_id);
      if (!customer) return badRequest({ customer_id: t('validation.required') });
      quote.customer_id = customer.id;
      quote.customer_name = customer.name;
    }
    if (body.items !== undefined) {
      const { items, errors } = validateItems(body.items);
      if (Object.keys(errors).length) return badRequest(errors);
      quote.items = items;
      quote.totals = computeTotals(items, db.settings.currency);
    }
    if (body.notes_internal !== undefined) quote.notes_internal = String(body.notes_internal);
    if (body.notes_public !== undefined) quote.notes_public = String(body.notes_public);
    if (body.valid_until !== undefined) quote.valid_until = String(body.valid_until);
    quote.version += 1;
    quote.updated_at = new Date().toISOString();
    audit('PATCH', 'quote', quote.id);
    return HttpResponse.json(quote);
  }),

  http.post('*/api/v1/quotes/:id/issue', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    if (quote.status !== 'BORRADOR') return conflict(t('quotes.issueHint'), 'invalid_state');
    quote.status = 'EMITIDA';
    quote.code = `COT-2026-${String(db.quotes.indexOf(quote) + 1).padStart(4, '0')}`;
    quote.history.push({ version: quote.version, created_at: quote.updated_at, reason: 'issue', totals: quote.totals } as QuoteVersion);
    audit('ISSUE', 'quote', quote.id, quote.code);
    return HttpResponse.json(quote);
  }),

  http.get('*/api/v1/quotes/:id/pdf', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    return pdfResponse(quote.code || quote.id);
  }),

  http.get('*/api/v1/quotes/:id/history', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    return quote ? HttpResponse.json(quote.history) : problem(404, t('errors.404.title'), t('errors.404.detail'));
  }),

  http.get('*/api/v1/quotes/:id/responses', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    return quote ? HttpResponse.json(quote.responses) : problem(404, t('errors.404.title'), t('errors.404.detail'));
  }),

  http.post('*/api/v1/quotes/:id/responses', async ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const body = (await request.json()) as { decision?: string; comment?: string; channel?: string };
    if (body.decision !== 'ACEPTAR' && body.decision !== 'RECHAZAR') return badRequest({ decision: t('validation.required') });
    quote.status = body.decision === 'ACEPTAR' ? 'ACEPTADA' : 'RECHAZADA';
    quote.responses.unshift({
      id: `r-${quote.responses.length + 1}`,
      channel: (body.channel as 'MANUAL') ?? 'MANUAL',
      decision: body.decision,
      comment: body.comment ?? '',
      created_at: new Date().toISOString(),
      verified: true
    });
    audit('RESPONSE', 'quote', quote.id, body.decision);
    return HttpResponse.json(quote.responses[0], { status: 201 });
  }),

  http.post('*/api/v1/quotes/:id/convert-to-order', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    if (quote.status !== 'ACEPTADA') return problem(409, t('errors.409.title'), t('errors.409.detail'));
    if (db.orders.some((order) => order.quote_id === quote.id)) return problem(409, t('errors.409.title'), t('errors.409.detail'));
    const order: Order = {
      id: `o-${db.orders.length + 1}`,
      code: `PED-2026-${String(db.orders.length + 1).padStart(4, '0')}`,
      quote_id: quote.id,
      quote_code: quote.code,
      customer_name: quote.customer_name,
      total: quote.totals.total,
      status: 'PENDIENTE',
      created_at: new Date().toISOString()
    };
    db.orders.unshift(order);
    quote.status = 'CONVERTIDA';
    audit('ORDER_CREATED', 'order', order.id);
    return HttpResponse.json({ order_number: order.code });
  }),

  http.post('*/api/v1/quotes/:id/public-link', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const token = publicTokenFor(quote.id);
    quote.public_token = token;
    return HttpResponse.json({ url: `${window.location.origin}/c/${token}`, expires_at: isoFuture(db.settings.quote_validity_days) });
  }),

  http.post('*/api/v1/quotes/:id/share', async ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const body = (await request.json()) as { channel?: string; recipient?: string; url?: string };
    const channel = body.channel ?? 'EMAIL';
    if (channel === 'TELEGRAM') {
      if (!db.settings.features.telegram_enabled) return problem(403, t('errors.telegram_disabled.title'), t('errors.telegram_disabled.detail'), 'telegram_disabled');
      const customer = db.customers.find((candidate) => candidate.id === quote.customer_id);
      if (!customer?.telegram_linked) return problem(409, t('errors.telegram_not_linked.title'), t('errors.telegram_not_linked.detail'), 'telegram_not_linked');
      if (Math.random() < 0.08) return problem(502, t('errors.telegram_delivery_failed.title'), t('errors.telegram_delivery_failed.detail'), 'telegram_delivery_failed');
    }
    const token = publicTokenFor(quote.id);
    quote.public_token = token;
    registerShare(quote, channel, body.recipient ?? '', channel === 'TELEGRAM');
    return HttpResponse.json({
      url: `${window.location.origin}/c/${token}`,
      expires_at: isoFuture(db.settings.quote_validity_days),
      channel,
      verified: channel === 'TELEGRAM'
    });
  }),

  http.post('*/api/v1/quotes/:id/new-version', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    quote.version += 1;
    quote.status = 'BORRADOR';
    quote.history.push({ version: quote.version - 1, created_at: quote.updated_at, reason: 'new_version', totals: quote.totals } as QuoteVersion);
    quote.updated_at = new Date().toISOString();
    audit('NEW_VERSION', 'quote', quote.id);
    return HttpResponse.json(quote, { status: 201 });
  }),

  http.post('*/api/v1/quotes/:id/duplicate', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const copy: Quote = {
      ...structuredClone(quote),
      id: `q-${db.quotes.length + 1}`,
      code: '',
      status: 'BORRADOR',
      version: 1,
      history: [],
      responses: [],
      shares: [],
      public_token: undefined,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };
    db.quotes.unshift(copy);
    return HttpResponse.json(copy, { status: 201 });
  }),

  http.post('*/api/v1/quotes/:id/cancel', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const quote = findQuote(String(params.id));
    if (!quote) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    quote.status = 'ANULADA';
    audit('CANCEL', 'quote', quote.id);
    return HttpResponse.json(quote);
  }),

  http.get('*/api/v1/quotes/:id/audit', ({ request, params }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(db.audit.filter((event) => event.entity_id === params.id));
  }),

  http.get('*/api/v1/orders', ({ request }) => {
    const url = new URL(request.url);
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const search = (url.searchParams.get('search') ?? '').toLowerCase();
    return HttpResponse.json(paginate(db.orders.filter((order) => `${order.code} ${order.customer_name}`.toLowerCase().includes(search)), url));
  }),

  http.get('*/api/v1/orders/:id', ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const order = db.orders.find((candidate) => candidate.id === params.id);
    return order ? HttpResponse.json(order) : problem(404, t('errors.404.title'), t('errors.404.detail'));
  }),

  http.patch('*/api/v1/orders/:id/status', async ({ request, params }) => {
    const guard = sessionGuard(request);
    if (guard instanceof HttpResponse) return guard;
    const order = db.orders.find((candidate) => candidate.id === params.id);
    if (!order) return problem(404, t('errors.404.title'), t('errors.404.detail'));
    const body = (await request.json()) as { status?: Order['status'] };
    if (!body.status) return badRequest({ status: t('validation.required') });
    order.status = body.status;
    audit('ORDER_STATUS', 'order', order.id, body.status);
    return HttpResponse.json(order);
  }),

  http.get('*/api/v1/reports/metrics', ({ request }) => {
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(metrics());
  }),

  http.get('*/api/v1/audit-events', ({ request }) => {
    const url = new URL(request.url);
    const guard = sessionGuard(request, true);
    if (guard instanceof HttpResponse) return guard;
    return HttpResponse.json(paginate(db.audit, url));
  }),

  http.get('*/public/quotes/:token', ({ params }) => {
    const quoteId = db.publicTokens.get(String(params.token));
    const quote = quoteId ? findQuote(quoteId) : undefined;
    if (!quote || db.usedTokens.has(String(params.token))) {
      return problem(404, t('errors.404.title'), t('public.invalid'));
    }
    const { public_token: ignored, notes_internal: hidden, responses, shares, history, ...safe } = quote;
    void ignored;
    void hidden;
    void responses;
    void shares;
    void history;
    return HttpResponse.json(safe);
  }),

  http.post('*/public/quotes/:token/responses', async ({ request, params }) => {
    const token = String(params.token);
    const quoteId = db.publicTokens.get(token);
    const quote = quoteId ? findQuote(quoteId) : undefined;
    if (!quote || db.usedTokens.has(token)) return problem(404, t('errors.404.title'), t('public.invalid'));
    if (new Date(quote.valid_until).getTime() < Date.now()) return conflict(t('public.ended'), 'quote_expired');
    const body = (await request.json()) as { decision?: string; comment?: string };
    if (body.decision !== 'ACEPTAR' && body.decision !== 'RECHAZAR') return badRequest({ decision: t('validation.required') });
    quote.status = body.decision === 'ACEPTAR' ? 'ACEPTADA' : 'RECHAZADA';
    quote.responses.unshift({
      id: `r-${quote.responses.length + 1}`,
      channel: 'PORTAL',
      decision: body.decision,
      comment: body.comment ?? '',
      created_at: new Date().toISOString(),
      verified: true
    });
    db.usedTokens.add(token);
    audit('PUBLIC_RESPONSE', 'quote', quote.id, body.decision);
    return HttpResponse.json({ decision: quote.status, accepted: body.decision === 'ACEPTAR' });
  }),

  http.get('*/public/quotes/:token/pdf', ({ params }) => {
    const quoteId = db.publicTokens.get(String(params.token));
    const quote = quoteId ? findQuote(quoteId) : undefined;
    if (!quote || db.usedTokens.has(String(params.token))) {
      return problem(404, t('errors.404.title'), t('public.invalid'));
    }
    return pdfResponse(quote.code || quote.id);
  }),

  http.get('*/health', () => HttpResponse.json({ status: 'ok' }))
];
