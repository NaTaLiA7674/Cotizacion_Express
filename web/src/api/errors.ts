import { t, type TranslationKey } from '../i18n/es';
import type { Problem } from './types';

export class ApiError extends Error {
  readonly status: number;
  readonly problem: Problem;

  constructor(problem: Problem) {
    super(problem.detail || problem.title);
    this.name = 'ApiError';
    this.status = problem.status;
    this.problem = problem;
  }
}

type TextPair = { title: string; detail: string };

const statusKeys: Record<number, TranslationKey> = {
  400: 'errors.400.title',
  401: 'errors.401.title',
  403: 'errors.403.title',
  404: 'errors.404.title',
  409: 'errors.409.title',
  412: 'errors.412.title',
  422: 'errors.422.title',
  429: 'errors.429.title',
  500: 'errors.500.title',
  502: 'errors.502.title',
  503: 'errors.503.title'
};

const codeKeys: Record<string, TranslationKey> = {
  telegram_not_linked: 'errors.telegram_not_linked.title',
  telegram_delivery_failed: 'errors.telegram_delivery_failed.title',
  telegram_disabled: 'errors.telegram_disabled.title'
};

const statusDetails: Record<number, TranslationKey> = {
  400: 'errors.400.detail',
  401: 'errors.401.detail',
  403: 'errors.403.detail',
  404: 'errors.404.detail',
  409: 'errors.409.detail',
  412: 'errors.412.detail',
  422: 'errors.422.detail',
  429: 'errors.429.detail',
  500: 'errors.500.detail',
  502: 'errors.502.detail',
  503: 'errors.503.detail'
};

const codeDetails: Record<string, TranslationKey> = {
  telegram_not_linked: 'errors.telegram_not_linked.detail',
  telegram_delivery_failed: 'errors.telegram_delivery_failed.detail',
  telegram_disabled: 'errors.telegram_disabled.detail'
};

export function spanishProblem(problem: Problem): TextPair {
  const codeTitle = problem.code ? codeKeys[problem.code] : undefined;
  const codeDetail = problem.code ? codeDetails[problem.code] : undefined;
  const hasSpanishTitle = /[áéíóúñ¿¡]/i.test(problem.title);
  const hasSpanishDetail = /[áéíóúñ¿¡]/i.test(problem.detail);
  return {
    title: codeTitle ? t(codeTitle) : hasSpanishTitle ? problem.title : t(statusKeys[problem.status] ?? 'errors.generic.title'),
    detail: codeDetail ? t(codeDetail) : hasSpanishDetail ? problem.detail : t(statusDetails[problem.status] ?? 'errors.generic.detail')
  };
}

export function errorText(error: unknown): TextPair {
  if (error instanceof ApiError) {
    const text = spanishProblem(error.problem);
    const fieldDetails = Object.entries(error.problem.field_errors ?? {})
      .map(([field, message]) => `${field}: ${message}`)
      .join(' | ');
    return error.status === 422 && fieldDetails
      ? { ...text, detail: `${text.detail} ${fieldDetails}` }
      : text;
  }
  if (error instanceof Error && error.name === 'TypeError') {
    return { title: t('errors.network.title'), detail: t('errors.network.detail') };
  }
  return { title: t('errors.generic.title'), detail: t('errors.generic.detail') };
}

export function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {};
  return error.problem.field_errors ?? {};
}

export function isTelegramError(error: unknown, code: string): boolean {
  return error instanceof ApiError && error.problem.code === code;
}

export function problemFromStatus(status: number): Problem {
  const titleKey = statusKeys[status] ?? 'errors.generic.title';
  const detailKey = statusDetails[status] ?? 'errors.generic.detail';
  return { status, title: t(titleKey), detail: t(detailKey) };
}
