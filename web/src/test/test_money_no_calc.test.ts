import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const source = readFileSync(path.resolve(process.cwd(), 'src/components/MoneyText.tsx'), 'utf8');

describe('regla de oro: el frontend nunca calcula dinero', () => {
  it('MoneyText solo formatea el valor del backend', () => {
    expect(source).not.toMatch(/[+*]/);
    expect(source).not.toContain('parseFloat');
    expect(source).not.toContain('reduce(');
  });
});
