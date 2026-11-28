import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';
import { errorText } from '../api/errors';
import { t } from '../i18n/es';

interface Toast {
  id: number;
  kind: 'error' | 'success';
  title: string;
  detail: string;
}

interface Notifier {
  error: (error: unknown) => void;
  success: (text: string) => void;
}

const Context = createContext<Notifier>({ error: () => undefined, success: () => undefined });

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const push = useCallback((toast: Omit<Toast, 'id'>) => {
    const id = Date.now() + Math.random();
    setToasts((current) => [...current, { ...toast, id }]);
    setTimeout(() => setToasts((current) => current.filter((item) => item.id !== id)), 7000);
  }, []);

  const notifier: Notifier = {
    error: (error) => {
      const text = errorText(error);
      push({ kind: 'error', ...text });
    },
    success: (detail) => push({ kind: 'success', title: t('common.success'), detail })
  };

  return (
    <Context.Provider value={notifier}>
      {children}
      <div className="toast-stack" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.kind}`} role={toast.kind === 'error' ? 'alert' : 'status'}>
            <strong>{toast.title}</strong>
            <span>{toast.detail}</span>
            <button type="button" aria-label={t('toast.close')} onClick={() => setToasts((current) => current.filter((item) => item.id !== toast.id))}>
              {t('common.close')}
            </button>
          </div>
        ))}
      </div>
    </Context.Provider>
  );
}

export function useNotify(): Notifier {
  return useContext(Context);
}
