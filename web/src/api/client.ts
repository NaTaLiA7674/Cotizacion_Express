import { ApiError } from './errors';
import type { Problem } from './types';

type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';

export interface RequestOptions {
  method?: Method;
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  idempotency?: string;
  ifMatch?: string;
  signal?: AbortSignal;
  public?: boolean;
  skipUnauthorized?: boolean;
}

let csrfToken = '';
let unauthorizedHandler: () => void = () => undefined;

export function setCsrfToken(token: string): void {
  csrfToken = token;
}

export function setUnauthorizedHandler(handler: () => void): void {
  unauthorizedHandler = handler;
}

export function newRequestId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function buildUrl(path: string, query?: RequestOptions['query']): string {
  const url = new URL(path, window.location.origin);
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== '') url.searchParams.set(key, String(value));
  }
  return `${url.pathname}${url.search}`;
}

function normalizeProblem(body: Record<string, unknown>, status: number): Problem {
  const type = typeof body.type === 'string' ? body.type : undefined;
  const typeCode = type?.split('/').filter(Boolean).pop()?.replace(/-/g, '_');
  const rawFields = body.field_errors;
  const fieldErrors = Array.isArray(rawFields)
    ? Object.fromEntries(rawFields.map((entry) => {
      const field = entry as { field?: unknown; message?: unknown };
      return [String(field.field ?? ''), String(field.message ?? '')];
    }))
    : rawFields && typeof rawFields === 'object'
      ? rawFields as Record<string, string>
      : undefined;
  return {
    status,
    title: String(body.title ?? ''),
    detail: String(body.detail ?? body.message ?? ''),
    type,
    code: typeof body.code === 'string' && body.code ? body.code : typeCode && typeCode !== 'about' ? typeCode : undefined,
    correlation_id: typeof body.correlation_id === 'string' ? body.correlation_id : undefined,
    field_errors: fieldErrors
  };
}

async function parseProblem(response: Response, status: number): Promise<Problem> {
  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('json')) {
    try {
      return normalizeProblem((await response.json()) as Record<string, unknown>, status);
    } catch {
      return { status, title: '', detail: '' };
    }
  }
  try {
    return { status, title: '', detail: await response.text() };
  } catch {
    return { status, title: '', detail: '' };
  }
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? 'GET';
  const isMutation = method === 'POST' || method === 'PATCH' || method === 'PUT' || method === 'DELETE';
  const headers = new Headers({ Accept: 'application/json' });
  if (options.body !== undefined) headers.set('Content-Type', 'application/json');
  if (isMutation && !options.public && csrfToken) headers.set('X-CSRF-Token', csrfToken);
  if (isMutation) headers.set('Idempotency-Key', options.idempotency ?? newRequestId());
  if (options.ifMatch) headers.set('If-Match', options.ifMatch);
  headers.set('X-Correlation-Id', newRequestId());

  const response = await fetch(buildUrl(path, options.query), {
    method,
    headers,
    credentials: 'include',
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
    signal: options.signal
  });

  if (!response.ok) {
    const problem = await parseProblem(response, response.status);
    if (response.status === 401 && !options.skipUnauthorized && !path.endsWith('/auth/session') && !path.endsWith('/auth/login')) {
      unauthorizedHandler();
    }
    throw new ApiError(problem);
  }

  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get('content-type') ?? '';
  if (!contentType.includes('json')) return (await response.text()) as T;
  return (await response.json()) as T;
}

export async function apiBlob(path: string, options: RequestOptions = {}): Promise<Blob> {
  const headers = new Headers({ Accept: 'application/pdf' });
  if (!options.public && csrfToken) headers.set('X-CSRF-Token', csrfToken);
  const response = await fetch(buildUrl(path, options.query), { headers, credentials: 'include' });
  if (!response.ok) throw new ApiError(await parseProblem(response, response.status));
  return response.blob();
}

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
