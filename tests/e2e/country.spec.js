const { test, expect } = require('@playwright/test');

function watchErrors(page) {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('requestfailed', r => errors.push('request failed: ' + r.url()));
  page.on('request', r => { if (!r.url().startsWith('http://127.0.0.1:8765/')) errors.push('third-party request: ' + r.url()); });
  return errors;
}

test('Morocco profile matches the agreed mockup values', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('countries/morocco/');
  await expect(page.locator('h1')).toContainText('Morocco');
  const letters = page.locator('.tile[data-c="9.2"]');
  await expect(letters.locator('.val')).toHaveText('92.19m');
  await expect(letters.locator('.chg')).toContainText('−4.5%');
  await expect(page.locator('a.chip', { hasText: 'Poste Maroc' })).toHaveAttribute('href', 'https://www.poste.ma');
  await expect(page.locator('#pos .rank')).toContainText('#41');

  // Currency switch: MAD on the tile, SDR in comparisons; USD in both.
  await page.click('button[data-cur="LCU"]');
  await expect(page.locator('.tile[data-c="5.1"] .val')).toHaveText('MAD 6.39bn');
  await page.click('.tile[data-c="5.1"]');
  await expect(page.locator('#trend')).toBeVisible();
  await expect(page.locator('#trendh')).toHaveText('Operating revenue');
  await expect(page.locator('#trendfig circle').first()).toBeVisible();
  await page.click('#trendx');
  await expect(page.locator('#trend')).toBeHidden();
  await expect(page.locator('#pos .peer.me')).toContainText('SDR 484.44m');
  await page.click('button[data-cur="USD"]');
  await expect(page.locator('#pos .peer.me')).toContainText('USD 644.30m');

  // KPI section: items per inhabitant moved there; derived ratios are labelled.
  await expect(page.locator('.tile[data-c="9.1"]')).toBeVisible();
  await expect(page.locator('.tile[data-c="k.rev_po"] .val')).toHaveText('USD 65,029');
  await expect(page.locator('.tile[data-c="k.rev_po"] .tag')).toHaveText('derived');
  await expect(page.locator('.growth .grow')).toHaveCount(2);

  // Year switch updates tiles and the URL.
  await page.selectOption('#ysel', '2022');
  await expect(page.locator('.tile[data-c="9.2"] .val')).toHaveText('100.02m');
  expect(page.url()).toContain('#y2022');

  // Indexed trend responds to the slider.
  await expect(page.locator('#idxy')).toHaveText('2015');
  await expect(page.locator('#idxl')).toContainText(/Letter post −\d+% in 2022/);
  await page.locator('#idxr').fill('2010');
  await expect(page.locator('#idxy')).toHaveText('2010');
  expect(errors).toEqual([]);
});

for (const slug of ['united-states-of-america', 'germany', 'brazil', 'ascension', 'tuvalu']) {
  test(`${slug} renders without errors`, async ({ page }) => {
    const errors = watchErrors(page);
    const res = await page.goto(`countries/${slug}/`);
    expect(res.status()).toBe(200);
    await expect(page.locator('#tiles .tile').first()).toBeVisible();
    await expect(page.locator('#led tbody tr')).toHaveCount(77);
    expect(errors).toEqual([]);
  });
}

test('USD countries get no duplicate local-currency button', async ({ page }) => {
  await page.goto('countries/united-states-of-america/');
  await expect(page.locator('#curs button')).toHaveText(['SDR', 'USD']);
});

test('nothing overflows a 360 px screen', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto('countries/morocco/');
  await expect(page.locator('#tiles .tile').first()).toBeVisible();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(360);
});

test('directory links to every country page', async ({ page }) => {
  await page.goto('countries/');
  await expect(page.locator('#list a.cname')).toHaveCount(214);
});

test('volume trend starts in 2015 and shows growth in percent', async ({ page }) => {
  await page.goto('countries/morocco/');
  await expect(page.locator('#idxy')).toHaveText('2015');
  await expect(page.locator('#idxl')).toContainText('Letter post −53% in 2024');
  await expect(page.locator('#idx svg text', { hasText: /^0%$/ })).toHaveCount(1);
});

test('sections, years, context bar and partial flows', async ({ page }) => {
  await page.goto('countries/morocco/');
  await expect(page.locator('#tiles .sech h3')).toHaveCount(8);
  const heads = await page.locator('#tiles .sech h3').allTextContents();
  expect(heads).toEqual(['Whole postal market', 'National Post', 'KPIs', 'Revenue', 'Network', 'Access and delivery', 'Mail volumes', 'Staff']);
  // Registry v20.1 puts 3.4 (FTE) back in Staff as a key card.
  await expect(page.locator('#tiles .sec').last().locator('.tile')).toHaveCount(1);
  // National Post cards in Paul's order; international flow cards are gone (the flows section covers them).
  const np = await page.locator('#tiles .sec').nth(1).locator('.tile').evaluateAll(els => els.map(e => e.dataset.c));
  expect(np).toEqual(['8.5', '3.1', '9.2', '10.4', '10.1']);
  for (const c of ['9.3', '9.4', '10.2', '10.3', '10.5', '10.6']) await expect(page.locator(`.tile[data-c="${c}"]`)).toHaveCount(0);
  await expect(page.locator('.tile[data-c="9.2"]')).toHaveCount(1);
  // Card titles use the workbook's short Display names.
  await expect(page.locator('.tile[data-c="9.2"] .lbl')).toHaveText('Letters (Domestic-DO)');
  await expect(page.locator('#ysel option')).toHaveCount(26);
  await expect(page.locator('#ysel option').last()).toHaveText('1999');
  // Context bar now sits below the indicator ledger.
  const ctxY = await page.locator('#ctx').boundingBox(), ledY = await page.locator('#led').boundingBox();
  expect(ctxY.y).toBeGreaterThan(ledY.y);
  await page.selectOption('#ysel', '2005');
  await expect(page).toHaveURL(/#y2005$/);
});

test('home totals are in USD', async ({ page }) => {
  await page.goto('./');
  await expect(page.locator('.htile', { hasText: 'Operating revenue' })).toContainText('USD');
  await expect(page.locator('.htile', { hasText: 'Operating revenue' })).toContainText('derived');
});

test('tiles show the full name on hover and the operator chip says National Post', async ({ page }) => {
  await page.goto('countries/morocco/');
  await expect(page.locator('.tile[data-c="9.2"]')).toHaveAttribute('title', /^9\.2 Number of letter-post items, domestic service/);
  await expect(page.locator('a.chip', { hasText: 'National Post' })).toContainText('Poste Maroc');
  await page.click('.tile[data-c="9.2"]');
  await expect(page.locator('#trendt tbody tr')).toHaveCount(26);
  await page.keyboard.press('Escape');
  await expect(page.locator('#trend')).toBeHidden();
});

test('volume trend switches between Market and National Post', async ({ page }) => {
  await page.goto('countries/morocco/');
  await expect(page.locator('#idxsrc button.on')).toHaveText('National Post');
  await expect(page.locator('#idxsub')).toContainText('National Post');
  await page.click('#idxsrc button:has-text("Market")');
  await expect(page.locator('#idxsub')).toContainText('Whole postal market');
  await expect(page.locator('#idxscope')).toBeHidden();
  await page.click('#idxsrc button:has-text("National Post")');
  await expect(page.locator('#idxscope')).toBeVisible();
  await expect(page.locator('#idxl')).toContainText('Letter post −53% in 2024');
});
