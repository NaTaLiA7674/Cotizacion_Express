import { Link } from 'react-router-dom';
import { Button } from '../../components/Button';
import { t } from '../../i18n/es';

export function DeniedPage() {
  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1>{t('auth.denied.title')}</h1>
        <p>{t('auth.denied.text')}</p>
        <Link className="btn" to="/cotizaciones">{t('common.back')}</Link>
        <div style={{ marginTop: 12 }}><Button variant="ghost" onClick={() => window.history.back()}>{t('common.back')}</Button></div>
      </div>
    </div>
  );
}
