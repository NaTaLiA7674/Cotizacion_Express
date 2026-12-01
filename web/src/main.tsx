import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { AppRoutes } from './app/router';
import { SessionProvider } from './app/SessionProvider';
import { ToastProvider } from './components/ToastProvider';
import { t } from './i18n/es';
import { startMocks } from './mocks/browser';
import { getTelegramWebApp } from './telegram';
import './styles.css';

async function main() {
  document.title = t('app.title');
  const telegramWebApp = getTelegramWebApp();
  if (telegramWebApp?.initData) {
    document.body.classList.add('telegram-mini-app');
    telegramWebApp.ready();
    telegramWebApp.expand();
  }
  await startMocks();
  const container = document.getElementById('root');
  if (!container) return;
  createRoot(container).render(
    <StrictMode>
      <BrowserRouter>
        <ToastProvider>
          <SessionProvider>
            <AppRoutes />
          </SessionProvider>
        </ToastProvider>
      </BrowserRouter>
    </StrictMode>
  );
}

void main();
