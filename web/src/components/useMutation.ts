import { useState } from 'react';
import { useNotify } from './ToastProvider';

export function useMutation<TArgs extends unknown[], TResult>(action: (...args: TArgs) => Promise<TResult>) {
  const [pending, setPending] = useState(false);
  const notify = useNotify();

  async function run(...args: TArgs): Promise<TResult | undefined> {
    setPending(true);
    try {
      return await action(...args);
    } catch (error) {
      notify.error(error);
      return undefined;
    } finally {
      setPending(false);
    }
  }

  return { run, pending };
}
