const { test, expect } = require('@playwright/test');

function watchErrors(page) {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('requestfailed', r => errors.push('request failed: ' + r.url()));
  page.on('request', r => { if (!r.url().startsWith('http://127.0.0.1:8765/')) errors.push('third-party request: ' + r.url()); });
  return errors;
}

test('home shows world totals for reporting countries', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('./');
  await expect(page.locator('.htile')).toHaveCount(6);
  await expect(page.locator('.htile').first()).toContainText('reporting countries');
  await page.click('.cta a:has-text("Browse countries")');
  await expect(page).toHaveURL(/countries\/$/);
  expect(errors).toEqual([]);
});

test('directory searches, groups and sorts', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('countries/');
  await expect(page.locator('#list tbody tr').first()).toBeVisible();
  await page.fill('#q', 'moroc');
  await expect(page.locator('#list tbody tr:not(.gh)')).toHaveCount(1);
  await expect(page.locator('#list tbody tr:not(.gh)')).toContainText('Morocco');
  await page.fill('#q', '');
  await page.click('#grp button:has-text("UPU group")');
  await expect(page.locator('#list')).toContainText('Arab');
  await page.click('#list button[data-sort="9.2"]');
  await page.click('#cur button:has-text("USD")');
  await expect(page.locator('#list')).toContainText('USD');
  await page.locator('#list a', { hasText: 'Morocco' }).click();
  await expect(page.locator('h1')).toContainText('Morocco');
  expect(errors).toEqual([]);
});

test('directory shows group subtotals and a grand total', async ({ page }) => {
  await page.goto('countries/');
  await expect(page.locator('#list tfoot tr.grand')).toContainText('Grand total');
  await expect(page.locator('#list tr.sub')).toHaveCount(0);
  await page.click('#grp button:has-text("Region")');
  await expect(page.locator('#list tr.sub').first()).toContainText('total');
  expect(await page.locator('#list tr.sub').count()).toBe(await page.locator('#list tr.gh').count());
  await page.fill('#q', 'moroc');
  await expect(page.locator('#list tfoot')).toContainText('Total shown');
});

test('map ranking filters by region', async ({ page }) => {
  await page.goto('map/#i=9.2&y=2024');
  await expect(page.locator('#rank tr').nth(1)).toBeVisible();
  await page.selectOption('#grp', 'Africa');
  await expect(page.locator('#rank')).toContainText('Morocco');
  await expect(page.locator('#rank')).not.toContainText('France');
  await expect(page.locator('#mtotal')).toContainText('Africa');
  await page.selectOption('#grp', 'Africa (Northern Africa)');
  await expect(page.locator('#rnote')).toContainText('Northern Africa');
});

test('map draws, ranks and follows the hash', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('map/#i=9.2&y=2024');
  await expect(page.locator('#map path').first()).toBeVisible();
  await expect(page.locator('#rank tr').nth(1)).toBeVisible();
  await expect(page.locator('#mtitle')).toContainText('letter');
  await page.selectOption('#ind', '5.1');
  await expect(page.locator('#cur button')).toHaveCount(3);
  await page.click('#cur button:has-text("USD")');
  await expect(page.locator('#rank')).toContainText('USD');
  expect(page.url()).toContain('i=5.1');
  await page.locator('#map path[data-i="MAR"]').click();
  await expect(page.locator('h1')).toContainText('Morocco');
  expect(errors).toEqual([]);
});

test('indicators and about pages render', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('indicators/');
  await expect(page.locator('table.dirt tbody tr').nth(5)).toBeVisible();
  await page.locator('a[href*="map/#i=9.2"]').first().click();
  await expect(page.locator('#mtitle')).toContainText('letter');
  await page.goto('about/');
  await expect(page.locator('h1')).toHaveText('About the data');
  await expect(page.locator('nav a[aria-disabled]')).toHaveCount(1);
  expect(errors).toEqual([]);
});

test('404 page, sitemap and robots', async ({ page, request }) => {
  const errors = watchErrors(page);
  await page.goto('404.html');
  await expect(page.locator('h1')).toHaveText('Page not found');
  const sm = await (await request.get('sitemap.xml')).text();
  expect(sm).toContain('https://postalsector.com/countries/morocco/');
  expect((sm.match(/<url>/g) || []).length).toBe(221);
  expect(await (await request.get('robots.txt')).text()).toContain('Sitemap: https://postalsector.com/sitemap.xml');
  expect(await (await request.get('CNAME')).text()).toBe('postalsector.com\n');
  expect(errors).toEqual([]);
});

test('map defaults to operating revenue in USD; EUR available', async ({ page }) => {
  await page.addInitScript(() => localStorage.clear());
  await page.goto('map/');
  await expect(page.locator('#ind')).toHaveValue('5.1');
  await expect(page.locator('#cur button.on')).toHaveText('USD');
  await expect(page.locator('#rank')).toContainText('USD');
  await expect(page.locator('#mtotal')).toContainText('World (reporting countries), 2024');
  await expect(page.locator('#mtotal')).toContainText('USD 414.18bn');
  await page.click('#cur button:has-text("EUR")');
  await expect(page.locator('#rank')).toContainText('EUR');
  await expect(page.locator('#mtotal')).toContainText('EUR');
  await page.selectOption('#grp', { index: 1 });
  await expect(page.locator('#mtotal > div')).toHaveCount(2);
  await expect(page.locator('.hero .sub')).toHaveText('Click a country to open its profile. Choose an indicator and a year to see global overview.');
});

test('countries: no grouping by default, operators column, EUR revenue', async ({ page }) => {
  await page.addInitScript(() => localStorage.clear());
  await page.goto('countries/');
  await expect(page.locator('#grp button.on')).toHaveText('No grouping');
  await expect(page.locator('#list tr.gh')).toHaveCount(0);
  await expect(page.locator('#list button[data-sort="2.1"]')).toHaveText(/Operators/);
  await page.click('#cur button:has-text("EUR")');
  await expect(page.locator('#count')).toContainText('Revenue in EUR');
});

test('country tables are colour coded by region', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('countries/');
  await expect(page.locator('#list .rglegend span')).toHaveCount(6);
  const morocco = page.locator('#list tbody tr', { hasText: 'Morocco' });
  await expect(morocco).toHaveAttribute('data-rg', '1');
  await expect(morocco.locator('.rgn')).toHaveText('AFR');
  await page.goto('map/');
  await expect(page.locator('#rglg .rglegend span')).toHaveCount(6);
  await expect(page.locator('#rank tbody tr[data-rg]').first()).toBeVisible();
  expect(await page.locator('#rank tbody tr:not([data-rg])').count()).toBe(0);
  expect(errors).toEqual([]);
});

test('customer needs map shows largest source, change and trends', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('customer-needs/');
  await expect(page.locator('#map path').first()).toBeVisible();
  await expect(page.locator('#counts > div')).toHaveCount(4);
  await expect(page.locator('#list tbody tr').first()).toBeVisible();
  await expect(page.locator('#list tbody tr').first().locator('.rgn')).toBeVisible();
  await expect(page.locator('#mixfig svg rect').first()).toBeAttached();
  await page.selectOption('#yr', '2010');
  await expect(page.locator('#mtitle')).toContainText('2010');
  await page.click('#view button:has-text("Change in share")');
  await expect(page.locator('#mtitle')).toContainText('change in share');
  await page.click('#line button:has-text("Letter post")');
  await expect(page.locator('#mtitle')).toContainText('Letter post');
  await expect(page).toHaveURL(/v=chg/);
  expect(errors).toEqual([]);
});

test('yearly highlights: winners and losers, region filter, GDP', async ({ page }) => {
  const errors = watchErrors(page);
  await page.goto('highlights/');
  await expect(page.locator('#yr')).toHaveValue('2024');
  await expect(page.locator('.hl h2', { hasText: 'Regions at a glance' })).toBeVisible();
  await expect(page.locator('.hlfig svg')).toHaveCount(12);
  const gdp = page.locator('.hl', { hasText: 'Revenue growth vs GDP growth' });
  await expect(gdp).toContainText('World Bank, GDP (current LCU), NY.GDP.MKTP.CN');
  await expect(gdp).toContainText('both in national currency, 2019–2024');
  await expect(gdp).toContainText('77 countries reported revenue in every year 2019–2024');
  await expect(gdp.locator('a', { hasText: 'Iran' })).toContainText('+33.4 pp');
  await expect(gdp.locator('a', { hasText: 'Ukraine' })).toContainText('†');
  await expect(gdp.locator('a', { hasText: 'Ukraine' }).locator('title')).toContainText('reporting break');
  await page.selectOption('#grp', 'Africa');
  expect(page.url()).toContain('r=Africa');
  await expect(page.locator('.hl h2', { hasText: 'Regions at a glance' })).toHaveCount(0);
  const names = await page.locator('.hlfig .hrg').allTextContents();
  expect(names.length).toBeGreaterThan(0);
  expect(new Set(names)).toEqual(new Set(['AFR']));
  await page.selectOption('#yr', '2015');
  await expect(page.locator('.hl', { hasText: 'Market competition' })).toContainText('reported from 2015');
  expect(errors).toEqual([]);
});
