import type { ReactNode } from 'react';
import { t, type TranslationKey } from '../i18n/es';

export function PageHeader({ titleKey, subtitleKey, actions }: { titleKey: TranslationKey; subtitleKey?: TranslationKey; actions?: ReactNode }) {
  return (
    <header className="page-header">
      <div>
        <h1>{t(titleKey)}</h1>
        {subtitleKey ? <p>{t(subtitleKey)}</p> : null}
      </div>
      {actions ? <div className="page-actions">{actions}</div> : null}
    </header>
  );
}
