import { readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { es, t, type TranslationKey } from '../i18n/es';
import { formatMoney } from '../i18n/format';

const srcRoot = path.resolve(process.cwd(), 'src');

function listFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? listFiles(full) : [full];
  });
}

const usedKeys = new Set<string>();
for (const file of listFiles(srcRoot)) {
  if (file.endsWith('es.ts') || file.includes(`${path.sep}test${path.sep}`)) continue;
  const source = readFileSync(file, 'utf8');
  for (const match of source.matchAll(/\bt\('([^']+)'/g)) usedKeys.add(match[1]);
}

const dynamicKeys = [
  'status.BORRADOR', 'status.EMITIDA', 'status.CONVERTIDA', 'status.PENDIENTE',
  'roles.ADMIN', 'roles.SELLER', 'channels.TELEGRAM', 'decision.ACEPTAR',
  'errors.telegram_not_linked.title', 'errors.telegram_delivery_failed.title',
  'errors.telegram_disabled.title'
];

function hasKey(key: string): boolean {
  return key.split('.').reduce<unknown>((acc, part) => {
    if (acc && typeof acc === 'object' && part in acc) return (acc as Record<string, unknown>)[part];
    return undefined;
  }, es) !== undefined;
}

describe('AC-035 i18n', () => {
  it('resuelve todas las claves literales usadas en el código', () => {
    const missing = [...usedKeys, ...dynamicKeys].filter((key) => !hasKey(key));
    expect(missing).toEqual([]);
  });

  it('interpola parámetros y mantiene textos en español', () => {
    expect(t('auth.welcome', { name: 'Ana' })).toBe('Bienvenido, Ana');
    expect(t('errors.429.title')).toMatch(/solicitudes/);
    expect(t('decision.ACEPTAR' as TranslationKey)).toBe('Aceptar');
  });

  it('formatea dinero sin calcularlo', () => {
    expect(formatMoney('1234.5', 'COP')).toContain('1.234,5');
    expect(formatMoney('abc', 'COP')).toBe('abc');
  });
});
