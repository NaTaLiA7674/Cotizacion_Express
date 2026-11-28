import { forwardRef, type InputHTMLAttributes, type TextareaHTMLAttributes } from 'react';
import { t, type TranslationKey } from '../i18n/es';

type Props = {
  labelKey: TranslationKey;
  error?: string;
  hint?: string;
  multiline?: boolean;
} & Omit<InputHTMLAttributes<HTMLInputElement>, 'children'> &
  Pick<TextareaHTMLAttributes<HTMLTextAreaElement>, 'rows'>;

export const Field = forwardRef<HTMLInputElement, Props>(function Field(
  { labelKey, error, hint, multiline = false, className = '', rows = 3, ...rest },
  ref
) {
  return (
    <label className={`field ${className}`}>
      <span className="field-label">{t(labelKey)}</span>
      {multiline ? (
        <textarea ref={ref as never} rows={rows} className={error ? 'invalid' : ''} {...(rest as TextareaHTMLAttributes<HTMLTextAreaElement>)} />
      ) : (
        <input ref={ref} className={error ? 'invalid' : ''} {...rest} />
      )}
      {hint ? <span className="field-hint">{hint}</span> : null}
      {error ? <span className="field-error" role="alert">{error}</span> : null}
    </label>
  );
});
