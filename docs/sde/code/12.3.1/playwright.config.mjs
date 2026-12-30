import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  workers: 1,
  use: {
    baseURL: 'http://127.0.0.1:3112',
    browserName: 'chromium',
  },
  webServer: [
    { command: 'npm run backend', url: 'http://127.0.0.1:3113/jobs' },
    { command: 'npm run start', url: 'http://127.0.0.1:3112' },
  ],
});
