// Front-end smoke tests. Build first: python -m pipeline.build
const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: 'tests/e2e',
  use: { baseURL: 'http://127.0.0.1:8765/' },
  webServer: { command: 'python -m http.server -d dist 8765 --bind 127.0.0.1', url: 'http://127.0.0.1:8765/', reuseExistingServer: true },
});
