import '@testing-library/jest-dom/vitest';
import { afterAll, afterEach, beforeAll } from 'vitest';
import { server } from '../mocks/server';
import { db } from '../mocks/data';

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));

afterEach(() => {
  server.resetHandlers();
  db.currentUserId = '';
  db.settings.features.telegram_enabled = true;
  db.quotes = [];
  db.orders = [];
  db.audit = [];
  db.publicTokens.clear();
  db.usedTokens.clear();
});

afterAll(() => server.close());
