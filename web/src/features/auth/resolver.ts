import type { FieldErrors, FieldValues, Resolver, ResolverResult } from 'react-hook-form';
import type { z } from 'zod';

function setPath(target: Record<string, unknown>, path: string, value: unknown): void {
  const parts = path.split('.');
  let cursor = target;
  for (const part of parts.slice(0, -1)) {
    if (!cursor[part] || typeof cursor[part] !== 'object') cursor[part] = {};
    cursor = cursor[part] as Record<string, unknown>;
  }
  cursor[parts[parts.length - 1]] = value;
}

export function zodResolver<T extends FieldValues>(schema: z.ZodType<T>): Resolver<T> {
  return (async (values: FieldValues): Promise<ResolverResult<T>> => {
    const result = await schema.safeParseAsync(values);
    if (result.success) return { values: result.data, errors: {} };
    const errors: FieldErrors<T> = {};
    for (const issue of result.error.issues) {
      setPath(errors as Record<string, unknown>, issue.path.join('.') || '_', {
        type: 'validation',
        message: issue.message
      });
    }
    return { values: {}, errors };
  }) as Resolver<T>;
}
