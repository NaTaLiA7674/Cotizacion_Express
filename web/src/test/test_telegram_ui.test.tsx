import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { SessionProvider } from '../app/SessionProvider';
import { ToastProvider } from '../components/ToastProvider';
import type { QuoteStatus } from '../api/types';
import { SendTelegram } from '../features/sharing/SendTelegram';
import { db } from '../mocks/data';
import { t } from '../i18n/es';

function renderSender(status?: QuoteStatus) {
  return render(
    <MemoryRouter>
      <ToastProvider>
        <SessionProvider>
          <SendTelegram quoteId="q-1" customerId="c-1" status={status} />
        </SessionProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe('TASK-062 UI de Telegram', () => {
  it('habilita el envío solo con feature y bot vinculado', async () => {
    db.currentUserId = 'u-1';
    db.settings.features.telegram_enabled = true;
    renderSender();
    const button = await screen.findByRole('button', { name: t('telegram.send') });
    await waitFor(() => expect(button).toBeEnabled());
  });

  it('deshabilita el envío cuando la feature está apagada', async () => {
    db.currentUserId = 'u-1';
    db.settings.features.telegram_enabled = false;
    renderSender();
    const button = await screen.findByRole('button', { name: t('telegram.send') });
    await waitFor(() => expect(button).toBeDisabled());
    expect(screen.getByText(t('telegram.disabled'))).toBeInTheDocument();
  });

  it('deshabilita el envío cuando el cliente no está vinculado', async () => {
    db.currentUserId = 'u-1';
    db.customers.find((customer) => customer.id === 'c-1')!.telegram_linked = false;
    renderSender();
    const button = await screen.findByRole('button', { name: t('telegram.send') });
    await waitFor(() => expect(button).toBeDisabled());
    expect(screen.getByText(t('telegram.notLinked'))).toBeInTheDocument();
    db.customers.find((customer) => customer.id === 'c-1')!.telegram_linked = true;
  });

  it('deshabilita el envío cuando la cotización ya no está emitida', async () => {
    db.currentUserId = 'u-1';
    db.settings.features.telegram_enabled = true;
    renderSender('CONVERTIDA');
    const button = await screen.findByRole('button', { name: t('telegram.send') });
    await waitFor(() => expect(button).toBeDisabled());
    expect(screen.getByText(t('telegram.notEmitted'))).toBeInTheDocument();
  });
});
