export type Role = 'ADMIN' | 'SELLER' | 'VIEWER' | 'PLATFORM_ADMIN' | 'BUSINESS_ADMIN';
export type QuoteStatus = 'BORRADOR' | 'EMITIDA' | 'ENVIADA' | 'VISTA' | 'ACEPTADA' | 'RECHAZADA' | 'AJUSTE_SOLICITADO' | 'VENCIDA' | 'REEMPLAZADA' | 'ANULADA' | 'ANULADO' | 'CONVERTIDA' | 'FACTURADO';
export type OrderStatus = 'PENDIENTE' | 'CONFIRMADO' | 'FACTURADO' | 'ANULADO' | 'ENTREGADO' | 'CANCELADO';
export type ResponseChannel = 'PORTAL' | 'MANUAL' | 'EMAIL' | 'TELEGRAM' | 'TELEFONO' | 'WHATSAPP' | 'PRESENCIAL' | 'OTRO';
export type DecisionType = 'ACEPTAR' | 'RECHAZAR' | 'AJUSTAR';
export type CustomerType = 'PERSONA' | 'EMPRESA';

export interface Money {
  amount: string;
  currency: string;
}

export interface Totals {
  subtotal: Money;
  taxes: Money[];
  total: Money;
  line_discounts?: Money;
  global_discount?: Money;
  taxable_base?: Money;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  next_cursor?: string | null;
  has_more?: boolean;
}

export interface Problem {
  type?: string;
  title: string;
  detail: string;
  status: number;
  code?: string;
  correlation_id?: string;
  field_errors?: Record<string, string>;
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  status: 'ACTIVO' | 'INACTIVO';
}

export interface Features {
  telegram_enabled: boolean;
}

export interface Session {
  user: User;
  csrf_token: string;
  must_change_password: boolean;
  features: Features;
  expires_at: string;
}

export interface TenantSettings {
  name: string;
  nit: string;
  email: string;
  currency: string;
  tax_rate: string;
  quote_validity_days: number;
  features: Features;
  phone?: string;
  address?: string;
  contact_name?: string;
  primary_color?: string;
  quote_prefix?: string;
  order_prefix?: string;
  conditions?: string;
  conversion_enabled?: boolean;
  logo_mime?: string | null;
  logo?: string;
  remove_logo?: boolean;
  default_template_key?: 'default' | 'compact';
  discount_presets: string[];
}

export interface Customer {
  id: string;
  name: string;
  customer_type: CustomerType;
  document: string;
  email: string;
  phone: string;
  address: string;
  telegram_linked: boolean;
  telegram_status?: string;
  created_at: string;
}

export interface TelegramLink {
  url: string;
  expires_at: string;
}

export interface TelegramStatus {
  linked: boolean;
  verified: boolean;
}

export interface Category {
  id: string;
  name: string;
  code: string;
}

export interface CatalogItem {
  id: string;
  name: string;
  code: string;
  reference: string;
  description: string;
  unit_price: Money;
  category_id: string | null;
  unit: string;
  active: boolean;
  default_tax_id?: string | null;
}

export interface Tax {
  id: string;
  name: string;
  rate: string;
  active: boolean;
}

export interface QuoteItem {
  id: string;
  catalog_item_id: string | null;
  description: string;
  unit?: string;
  quantity: string;
  unit_price: Money;
  discount: Money;
  line_total: Money;
  tax_rate?: string;
}

export interface QuoteAdditional {
  id: string;
  description: string;
  unit: string;
  amount: Money;
  taxable: boolean;
  tax_rate: string;
  tax: Money;
  total: Money;
}

export interface QuoteVersion {
  version: number;
  created_at: string;
  reason: string;
  event?: string;
  event_at?: string;
  totals: Totals;
}

export interface QuoteResponse {
  id: string;
  channel: ResponseChannel;
  decision: DecisionType;
  comment: string;
  created_at: string;
  verified: boolean;
}

export interface ShareRecord {
  id: string;
  channel: ResponseChannel;
  created_at: string;
  recipient: string;
  verified: boolean;
}

export interface Quote {
  id: string;
  code: string;
  version: number;
  version_number?: number;
  status: QuoteStatus;
  customer_id: string;
  customer_name: string;
  seller_id?: string;
  global_discount_rate?: string;
  items: QuoteItem[];
  additional_charges: QuoteAdditional[];
  totals: Totals;
  notes_internal: string;
  notes_public: string;
  valid_until: string;
  created_at: string;
  updated_at: string;
  public_token?: string;
  responses: QuoteResponse[];
  shares: ShareRecord[];
  history: QuoteVersion[];
}

export interface PublicQuote {
  code: string;
  customer_name: string;
  valid_until: string;
  items: QuoteItem[];
  additional_charges: QuoteAdditional[];
  totals: Totals;
  notes_public: string;
  status: QuoteStatus;
  can_respond?: boolean;
}

export interface Order {
  id: string;
  code: string;
  quote_id: string;
  quote_code: string;
  customer_name: string;
  total: Money;
  status: OrderStatus;
  created_at: string;
  version?: number;
}

export interface AuditEvent {
  id: string;
  actor: string;
  action: string;
  entity: string;
  entity_id: string;
  created_at: string;
  ip: string;
  detail: string;
}

export interface Metrics {
  quotes_issued: string;
  conversion_rate: string;
  average_amount: Money;
  expired: string;
  pending: string;
  by_month: Array<{ month: string; count: string }>;
  by_status: Array<{ status: QuoteStatus; count: string }>;
  quote_rows: QuoteReportItem[];
  total_matching: number;
  page: number;
  page_size: number;
}

export interface QuoteReportItem {
  id: string;
  base_id: string;
  status: QuoteStatus;
  customer_id: string;
  seller_id: string;
  total: Money;
  created_at: string;
}

export interface PlatformTenant {
  id: string;
  name: string;
  slug: string;
  status: 'ACTIVO' | 'INACTIVO' | 'SUSPENDIDO';
  plan: string;
}
