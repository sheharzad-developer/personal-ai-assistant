import { defineConfig, devices } from '@playwright/test'

// End-to-end tests: the real backend (with the mock agent) and the real frontend, in Chrome.
// They use their own database and ports, so your dev servers and data are untouched.
// Needs: the Postgres container running (docker compose up -d) and backend/venv set up.
const API_PORT = 8010
const WEB_PORT = 5180
export const E2E_DATABASE_URL =
  process.env.E2E_DATABASE_URL ?? 'postgresql+psycopg://assistant_user:assistant_password@localhost:5433/personal_assistant_e2e'

export default defineConfig({
  testDir: './e2e',
  globalSetup: './e2e/global-setup.ts',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [['list']],
  use: {
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], channel: process.env.PW_CHANNEL ?? 'chrome' } },
    {
      name: 'mobile',
      use: { ...devices['Pixel 7'], channel: process.env.PW_CHANNEL ?? 'chrome' },
      testMatch: /responsive\.spec\.ts/,
    },
  ],
  webServer: [
    {
      command: `../backend/venv/bin/uvicorn app.main:app --app-dir ../backend --host 127.0.0.1 --port ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/health`, // not /health/db: the database is created in global setup
      env: { DATABASE_URL: E2E_DATABASE_URL, RATE_LIMIT_ENABLED: 'false', LOG_LEVEL: 'WARNING' },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `node_modules/.bin/vite --host 127.0.0.1 --port ${WEB_PORT} --strictPort --bypass-lock`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      env: { API_PROXY_TARGET: `http://127.0.0.1:${API_PORT}` },
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
