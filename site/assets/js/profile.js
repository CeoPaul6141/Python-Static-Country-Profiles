// Country profile page. Ported from docs/reference/country-profile-mockup.html.
// Reads dist/data JSON written by the pipeline. All workbook text is escaped before use.
import { rgRow } from './common.js';
const root = document.documentElement.dataset.root || '/';
const ISO3 = document.documentElement.dataset.iso3;
const get = p => fetch(root + 'data/' + p).then(r => { if (!r.ok) throw new Error(p + ' ' + r.status); return r.json(); });
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

const [P, INDS, META, DIR, MAP, KDEFS] = await Promise.all([
  get(`countries/${ISO3}.json`), get('indicators.json'), get('meta.json'), get('countries.json'), get('map-paths.json'), get('kpis.json'),
]);

const LAST = META.years[1], FIRST = META.years[0];
const YEARS = Array.from({ length: LAST - FIRST + 1 }, (_, i) => LAST - i), SPAN = [...YEARS].reverse(), S0 = SPAN[0];
// Thin out x-axis year labels so they never overlap.
const showYr = (y, w) => { const every = Math.ceil(SPAN.length / Math.max(4, Math.floor(w / 46))), sel = st.y; if (y === sel) return true; return (LAST - y) % every === 0 && Math.abs(y - sel) >= Math.ceil(every / 2); };
const IND = Object.fromEntries(INDS.map(i => [i.number, i]));
// Derived KPIs (pipeline/derive.py) behave like indicators on this page: tile, sparkline, trend dialog.
// Money KPIs carry unit 'SDR' so they follow the currency switch.
const KPI_IDS = KDEFS.map(k => k.id);
for (const [n, k] of KDEFS.entries()) {
  IND[k.id] = { number: k.id, display_name: k.label, short: k.label, unit: k.money ? 'SDR' : k.unit, per: k.unit, display_format: k.format,
    source_scope: 'derived KPI', country_key: 'yes', country_section: 'kpi', map_eligible: 'no', rank_eligible: 'no', sort_order: 9000 + n, derived: true, formula: k.formula };
  const s = (P.derived.kpis || {})[k.id]; if (s) P.series[k.id] = s;
}
const NAME = Object.fromEntries(DIR.map(c => [c.iso3, c.name]));
const DIRC = Object.fromEntries(DIR.map(c => [c.iso3, c]));
const PEERS = new Set(DIR.filter(c => c.upu_group && c.upu_group === P.upu_group).map(c => c.iso3));
const groupLabel = (P.upu_group || '').replace('Developing countries - ', '');
const isM = c => IND[c]?.unit === 'SDR';
// Local currency is offered only when it differs from SDR/USD and the workbook has a rate.
const hasLCU = !!(P.currency && !['USD', 'SDR'].includes(P.currency) && P.series['1.5'] && Object.keys(P.series['1.5']).length);
const CUR = { SDR: 'SDR', ...(hasLCU ? { LCU: P.currency } : {}), USD: 'USD' };
const KEY = { SDR: 'sdr', LCU: 'lcu', USD: 'usd' };

const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
const hashYear = +(location.hash.match(/^#y(\d{4})$/) || [])[1];
const st = {
  y: YEARS.includes(hashYear) ? hashYear : (YEARS.includes(P.latest_year) ? P.latest_year : LAST),
  sec: 'all', sel: '9.2', prod: 'all',
  cur: CUR[store.get('pip-currency')] ? store.get('pip-currency') : 'SDR',
};

const S = c => { const s = P.series[c]; if (!s) return {}; return isM(c) ? (s[KEY[st.cur]] || {}) : s; };
const v = (c, y) => S(c)[y];
const latest = (c, y) => { const s = S(c); for (let k = y; k >= FIRST; k--) if (s[k] != null) return { y: k, v: s[k] }; return null; };
const prev = (c, y) => latest(c, y - 1);
const SECS = { 'whole-market': ['Whole postal market', '--c-mkt'], 'national-post': ['National Post', '--red'], kpi: ['KPIs', '--c-kpi'], revenue: ['Revenue', '--c-rev'], network: ['Network', '--c-net'], delivery: ['Access and delivery', '--c-acc'], volumes: ['Mail volumes', '--c-vol'], staff: ['Staff', '--c-staff'] };
// Key figures of the National Post get their own section, in this order (Paul, Dec 6).
const NATIONAL = ['8.5', '3.1', '9.2', '10.4', '10.1'];
// International dispatch/receipt cards are left out: the International flows section covers them.
const FLOW_CODES = new Set(['9.3', '9.4', '10.2', '10.3', '10.5', '10.6']);
// KPI section (Paul, Dec 9): items per inhabitant (9.1, reported) first, then the derived KPIs.
const KPI_SEC = ['9.1', ...KPI_IDS];
const secOf = i => i.country_key !== 'yes' || FLOW_CODES.has(i.number) ? null : NATIONAL.includes(i.number) ? 'national-post' : KPI_SEC.includes(i.number) ? 'kpi' : (i.country_section || 'delivery');
const cardName = i => i.short || i.display_name;
const SPARK_YEARS = 10;
const comp = x => { const a = Math.abs(x); return a >= 1e9 ? (x / 1e9).toFixed(2) + 'bn' : a >= 1e6 ? (x / 1e6).toFixed(2) + 'm' : a >= 1e5 ? (x / 1e3).toFixed(1) + 'k' : Number.isInteger(x) || a >= 100 ? Math.round(x).toLocaleString('en-US') : x.toFixed(2); };
const pct = c => IND[c].display_format.startsWith('percent');
function fmt(c, x, label) {
  if (x == null) return '—';
  const i = IND[c], f = i.display_format;
  if (i.unit.startsWith('millions')) return comp(x * 1e6);
  if (f === 'compact-amount') return (isM(c) ? (label || CUR[st.cur]) + ' ' : '') + comp(x);
  if (f === 'percent-1dp') return x.toFixed(1) + '%';
  if (f === 'decimal-2dp') return Math.abs(x) >= 100 ? Math.round(x).toLocaleString('en-US') : x.toFixed(2);
  if (f === 'decimal-3dp') return x.toFixed(3);
  if (f === 'ordinal-J+n') return 'J+' + x;
  return comp(x);
}
const unitOf = c => { if (IND[c].per) return IND[c].per; const u = IND[c].unit; return u === 'SDR' || u === '%' ? '' : u.startsWith('millions') ? 'inhabitants' : u; };
const statusOf = (c, y) => (P.status[c] || {})[y];
function change(c, y) {
  const cur = latest(c, y); if (!cur) return null;
  const p = prev(c, cur.y); if (!p) return { t: 'first value', k: 'flat', vs: '' };
  let d, t;
  if (pct(c)) { d = cur.v - p.v; t = (d > 0 ? '+' : d < 0 ? '−' : '') + Math.abs(d).toFixed(1) + ' pp'; }
  else if (p.v <= 0 || cur.v < 0) { d = cur.v - p.v; t = (d > 0 ? '+' : d < 0 ? '−' : '') + fmt(c, Math.abs(d)); }
  else { d = (cur.v / p.v - 1) * 100; t = (d > 0 ? '+' : d < 0 ? '−' : '') + Math.abs(d).toFixed(1) + '%'; }
  return { t, k: Math.abs(d) < 0.05 ? 'flat' : d > 0 ? 'up' : 'dn', vs: 'vs ' + p.y };
}
function spark(c, y, col) {
  // Ten years ending with the selected year, as on the agreed mockup.
  const a = y - SPARK_YEARS + 1, ks = Array.from({ length: SPARK_YEARS }, (_, i) => a + i);
  const pts = ks.map(k => [k, v(c, k)]), vals = pts.map(p => p[1]).filter(x => x != null);
  if (vals.length < 2) return '<svg class="spark" aria-hidden="true"></svg>';
  const lo = Math.min(...vals), hi = Math.max(...vals), X = k => (k - a) / (SPARK_YEARS - 1) * 92 + 2, Y = x => hi === lo ? 17 : 30 - (x - lo) / (hi - lo) * 26;
  let d = '', pen = false;
  pts.forEach(([k, x]) => { if (x == null) { pen = false; return; } d += (pen ? 'L' : 'M') + X(k).toFixed(1) + ',' + Y(x).toFixed(1); pen = true; });
  const cur = latest(c, y), dot = cur && cur.y >= a ? `<circle cx="${X(cur.y)}" cy="${Y(cur.v)}" r="3" fill="var(${col})" stroke="var(--card)" stroke-width="1.5"/>` : '';
  return `<svg class="spark" viewBox="0 0 96 34" aria-hidden="true"><path d="${d}" fill="none" stroke="var(${col})" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>${dot}</svg>`;
}
const cardOrder = i => NATIONAL.includes(i.number) ? NATIONAL.indexOf(i.number) - 1000 : KPI_SEC.includes(i.number) ? KPI_SEC.indexOf(i.number) - 500 : i.sort_order;
const codeOf = i => i.derived ? 'Derived: ' + i.formula : i.number + ' ' + i.display_name;
const kpis = INDS.concat(KPI_IDS.map(k => IND[k])).filter(i => secOf(i) && secOf(i) !== 'context').sort((a, b) => cardOrder(a) - cardOrder(b));

function header() {
  const y = st.y;
  const ext = '<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M4.5 2H2v8h8V7.5M7 2h3v3M10 2 5.5 6.5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>';
  const safe = u => /^https?:\/\/\S+$/.test(u || '') ? u : null;
  const chips = [['National Post', P.operator?.name, safe(P.operator?.url)], ['Regulator', P.regulator?.name, safe(P.regulator?.url)], ['Income group', P.income_group], ['Development stage', P.development_stage], ['Currency', P.currency]].filter(c => c[1]);
  $('chips').innerHTML = chips.map(([k, x, u]) => u ? `<a class="chip" href="${esc(u)}" target="_blank" rel="noopener" title="Open website">${esc(k)} <b>${esc(x)}</b>${ext}</a>` : `<span class="chip">${esc(k)} <b>${esc(x)}</b></span>`).join('');
  const reported = INDS.filter(i => P.series[i.number] && v(i.number, y) != null).length;
  const cx = [['1.2', 'Population', ''], ['1.1', 'Area', 'km²'], ['1.5', 'Exchange rate', (P.currency ? esc(P.currency) + ' ' : '') + 'per SDR']].map(([k, l, u]) => { const L = latest(k, y); return `<div><span>${l}</span><strong>${L ? fmt(k, L.v) : '—'}</strong> <small>${u}${L && L.y !== y ? ' · ' + L.y : ''}</small></div>`; });
  cx.push(`<div><span>Indicators reported in ${y}</span><strong>${reported}</strong> <small>of ${INDS.length}</small></div>`);
  $('ctx').innerHTML = cx.join('');
}

function controls() {
  $('years').innerHTML = '<label for="ysel">Year</label><select id="ysel" class="ysel">' + YEARS.map(y => `<option value="${y}"${y === st.y ? ' selected' : ''}>${y}</option>`).join('') + '</select>';
  $('curs').innerHTML = '<label>Currency</label>' + Object.entries(CUR).map(([k, l]) => `<button data-cur="${k}" class="${k === st.cur ? 'on' : ''}" aria-pressed="${k === st.cur}" title="${k === 'LCU' ? 'Local currency' : k === 'SDR' ? 'Special Drawing Rights, as reported' : 'US dollars'}">${esc(l)}</button>`).join('');
  $('secs').innerHTML = '<label>Section</label>' + [['all', 'All']].concat(Object.entries(SECS).filter(([k]) => kpis.some(i => secOf(i) === k)).map(([k, x]) => [k, x[0]])).map(([k, l]) => `<button data-s="${k}" class="${k === st.sec ? 'on' : ''}" aria-pressed="${k === st.sec}">${l}</button>`).join('');
}

// Five-year revenue growth vs volume growth (derived). Both ends must be reported: nothing is filled in.
const GROWTH = [['letters', 'Letter post', 'letter-post items, domestic plus international dispatch (9.2, 9.3); revenue = operating revenue × letter-post share (6.1)'],
  ['parcels_express', 'Parcels and express', 'parcels and express items, domestic plus international dispatch (10.1, 10.2, 10.4, 10.5); revenue = operating revenue × parcels and logistics share (6.2)']];
const gpct = x => x == null ? '—' : (x > 0.05 ? '+' : x < -0.05 ? '−' : '') + (Math.abs(x) >= 100 ? Math.round(Math.abs(x)).toLocaleString('en-US') : Math.abs(x).toFixed(1)) + '%';
function growthPanel(y) {
  const G = P.derived.growth || {}, a = y - 5;
  const rows = GROWTH.map(([k, l, how]) => { const g = G[k] || {}; return { k, l, how, rev: ((g.rev || {})[KEY[st.cur]] || {})[y], vol: (g.vol || {})[y] }; });
  const mx = Math.max(1, ...rows.flatMap(r => [r.rev, r.vol]).filter(x => x != null).map(Math.abs));
  const bar = (x, col) => x == null ? '<div class="gtrack"><span class="gna">not reported for both years</span></div>'
    : `<div class="gtrack"><div class="gbar" style="${x >= 0 ? 'left:50%' : 'right:50%'};width:${Math.max(.5, Math.abs(x) / mx * 50)}%;background:var(${col})"></div></div>`;
  let h = `<div class="growth"><h4>Revenue growth vs volume growth, ${a}–${y}</h4><p class="note">Percentage change over five years, in ${CUR[st.cur]}${st.cur === 'SDR' ? '' : ' (converted from SDR)'}. Both ${a} and ${y} must be reported. <span class="tag">derived</span></p>`;
  h += rows.map(r => {
    const unit = r.rev != null && r.vol != null && r.vol > -100 ? ((1 + r.rev / 100) / (1 + r.vol / 100) - 1) * 100 : null;
    return `<div class="grow" title="${esc(r.l)}: ${esc(r.how)}"><span class="glbl">${r.l}</span>
      <span class="gk">Revenue</span>${bar(r.rev, '--c-rev')}<span class="gv ${r.rev == null ? '' : r.rev >= 0 ? 'up' : 'dn'}">${gpct(r.rev)}</span>
      <span class="gk">Volume</span>${bar(r.vol, '--c-net')}<span class="gv ${r.vol == null ? '' : r.vol >= 0 ? 'up' : 'dn'}">${gpct(r.vol)}</span>
      <span class="gsum">${unit != null ? `Revenue per item <b>${gpct(unit)}</b>: ${Math.abs(r.rev - r.vol) < 0.05 ? 'revenue moved in line with volume.' : `revenue ${r.rev > r.vol ? 'outpaced' : 'lagged'} volume by ${Math.abs(r.rev - r.vol).toFixed(1)} points.`}` : ''}</span></div>`;
  }).join('');
  return h + '<p class="note">Letter post: items = domestic plus international dispatch (9.2, 9.3), revenue = operating revenue × letter-post share (6.1). Parcels and express: items = 10.1, 10.2, 10.4, 10.5, revenue = operating revenue × parcels and logistics share (6.2). A component marked "not applicable" in the workbook counts as none.</p></div>';
}

function tiles() {
  const y = st.y; let h = '';
  for (const [k, [t, col]] of Object.entries(SECS)) {
    if (st.sec !== 'all' && st.sec !== k) continue;
    const list = kpis.filter(i => secOf(i) === k);
    if (!list.length) continue;   // e.g. Staff, once its only card moved to National Post
    h += `<section class="sec" style="--c:var(${col})"><div class="sech"><i></i><h3>${t}</h3><span>${k === 'whole-market' ? 'All licensed operators' : k === 'kpi' ? 'National Post · ratios derived from reported values' : 'National Post'} · ${list.length} indicators</span></div><div class="grid">`;
    h += list.map(i => {
      const c = i.number, L = latest(c, y), ch = change(c, y), fl = statusOf(c, y);
      return `<button class="tile${c === st.sel ? ' sel' : ''}" data-c="${esc(c)}" title="${esc(codeOf(i))} · click for the full trend" aria-label="${esc(i.display_name)}: ${L ? esc(fmt(c, L.v)) + ' in ' + L.y : 'no data'}"><span class="lbl">${esc(cardName(i))}</span><span class="yr${L && L.y !== y ? ' old' : ''}">${L ? L.y : 'n/a'}</span>
      <span><span class="val">${L ? fmt(c, L.v) : '—'}</span><br><span class="unit">${L ? esc(unitOf(c)) : fl === 'NA' ? 'Not applicable' : 'No data reported'}${i.derived ? ' <span class="tag">derived</span>' : ''}</span></span>
      <span class="foot"><span class="chg ${ch ? ch.k : 'flat'}">${ch ? ch.t : ''}<small>${ch ? ch.vs : ''}</small></span>${spark(c, y, col)}</span></button>`;
    }).join('');
    h += '</div>' + (k === 'kpi' ? growthPanel(y) : '') + '</section>';
  }
  $('tiles').innerHTML = h;
}

function axis(lo, hi, n = 4) {
  if (hi === lo) { hi = lo + 1; }
  const step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n || 1)));
  const m = [1, 2, 2.5, 5, 10].find(m => (hi - lo) / (m * step) <= n) * step;
  const t = []; let x = Math.floor(lo / m) * m; for (; x < hi - 1e-9; x += m) t.push(+x.toFixed(6)); t.push(+x.toFixed(6)); return t;
}
const tick = x => x === 0 ? '0' : comp(x).replace(/\.00(?=[a-z])/, '');

const fin = $('fin');
function drawFin() {
  $('finh').textContent = `Financial results, ${S0}–${LAST}`;
  $('finsub').textContent = `National Post · operating revenue and expenditure in ${CUR[st.cur]}, with operating result. ${st.cur === 'SDR' ? 'SDR as reported.' : st.cur === 'LCU' ? 'Converted from SDR with the workbook exchange rate for each year (indicator 1.5).' : 'Converted from SDR with the US dollar rate per SDR in the workbook for each year.'} Gaps are unreported years.`;
  const W = fin.clientWidth, H = fin.clientHeight, pl = W < 520 ? 42 : 56, pb = 24, pt = 10, r = '5.1', e = '5.2', o = '5.3';
  const vals = SPAN.flatMap(y => [v(r, y), v(e, y), v(o, y)]).filter(x => x != null);
  if (!vals.length) { fin.innerHTML = '<p class="note">No financial results reported for these years.</p>'; return; }
  const t = axis(Math.min(0, ...vals), Math.max(0, ...vals)), lo = t[0], hi = t[t.length - 1];
  const Y = x => pt + (1 - (x - lo) / (hi - lo)) * (H - pt - pb), bw = (W - pl) / SPAN.length, X = i => pl + i * bw;
  let s = t.map(x => `<line x1="${pl}" x2="${W}" y1="${Y(x)}" y2="${Y(x)}" stroke="var(--line)"/><text x="${pl - 6}" y="${Y(x) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${tick(x)}</text>`).join('');
  SPAN.forEach((y, i) => {
    const g = bw * .18, w = (bw - g * 2) / 2;
    [[r, '--c-net', 0], [e, '--q2', 1]].forEach(([c, col, j]) => { const x = v(c, y); if (x != null) s += `<rect x="${X(i) + g + j * w}" y="${Y(Math.max(x, 0))}" width="${w - 1}" height="${Math.abs(Y(x) - Y(0))}" fill="var(${col})" opacity="${y === st.y ? 1 : .75}"><title>${y} ${esc(IND[c].display_name)}: ${fmt(c, x)}</title></rect>`; });
    if (showYr(y, W - pl)) s += `<text x="${X(i) + bw / 2}" y="${H - 6}" text-anchor="middle" font-size="11" fill="${y === st.y ? 'var(--ink)' : 'var(--mute)'}" font-weight="${y === st.y ? 600 : 400}">${W < 520 ? "'" + String(y).slice(2) : y}</text>`;
  });
  const pts = SPAN.map((y, i) => v(o, y) != null ? [X(i) + bw / 2, Y(v(o, y)), y] : null).filter(Boolean);
  if (pts.length) s += `<path d="${pts.map((p, i) => (i ? 'L' : 'M') + p[0] + ',' + p[1]).join('')}" fill="none" stroke="var(--red)" stroke-width="2"/>` + pts.map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="3.5" fill="var(--card)" stroke="var(--red)" stroke-width="2"><title>${p[2]} operating result: ${fmt(o, v(o, p[2]))}</title></circle>`).join('');
  fin.innerHTML = `<svg role="img" aria-label="Operating revenue, expenditure and result">${s}</svg>`;
}
const roF = new ResizeObserver(drawFin); roF.observe(fin);

const mapCache = {};
const loadMap = n => mapCache[n] ??= get(`map/${n}.json`).catch(() => null);
let posToken = 0;
async function position() {
  const c = st.sel, i = IND[c], y = st.y, el = $('pos'), token = ++posToken;
  let h = `<h2>Position</h2><p class="sub">${esc(i.display_name)}, ${y}. Click any tile to see its full trend and compare it here.</p>`;
  if (i.derived) { el.innerHTML = h + `<p class="note">Derived KPI: ${esc(i.formula)}. Derived KPIs are not compared across countries here.</p>`; return; }
  if (i.map_eligible !== 'yes') { el.innerHTML = h + '<p class="note">This indicator is not compared across countries.</p>'; return; }
  const m = await loadMap(c); if (token !== posToken) return;
  const cc = isM(c) && st.cur === 'USD' ? 'USD' : 'SDR';
  const md = m && (isM(c) ? (m[cc.toLowerCase()] || {})[y] : m[y]);
  if (!md) { el.innerHTML = h + `<p class="note">No cross-country values for this indicator in ${y}.</p>`; return; }
  const ent = Object.entries(md).sort((a, b) => b[1] - a[1]), n = ent.length, rk = (P.ranks[c] || {})[y];
  const vs = ent.map(e => e[1]).sort((a, b) => a - b), q = [.2, .4, .6, .8].map(p => vs[Math.floor(p * (n - 1))]), cls = x => 'var(--q' + (1 + q.filter(t => x > t).length) + ')';
  const peers = ent.filter(e => PEERS.has(e[0]));
  h += rk ? `<div class="rank">#${rk.rank}<small>of ${rk.of} reporting countries</small></div><p class="note" style="margin-top:4px">#${rk.group_rank} of ${rk.group_of} in the UPU ${esc(groupLabel)} group</p>`
    : `<p class="note">${esc(P.name)} did not report this indicator in ${y}. ${n} countries did.</p>`;
  h += `<svg class="map" viewBox="${MAP.viewBox.join(' ')}" role="img" aria-label="World map of ${esc(i.display_name)}, ${y}">` + Object.entries(MAP.paths).map(([id, d]) => `<path d="${d}" fill="${md[id] != null ? cls(md[id]) : 'var(--nodata)'}"${id === ISO3 ? ' class="me"' : ''}><title>${esc(NAME[id] || '')}${md[id] != null ? ': ' + esc(fmt(c, md[id], cc)) : ''}</title></path>`).join('') + '</svg>';
  h += `<div class="legend"><span>Smaller</span>${[1, 2, 3, 4, 5].map(k => `<i style="background:var(--q${k});margin:0"></i>`).join('')}<span>Larger</span><span><i style="background:var(--nodata)"></i>Not reported</span></div>`;
  const pr = peers.findIndex(e => e[0] === ISO3), top = peers.slice(0, 8); if (pr >= 8) top.push(peers[pr]);
  const mx = peers[0] ? Math.max(peers[0][1], 1e-9) : 1;
  if (top.length) h += `<p class="note" style="color:var(--ink);font-weight:600;margin-top:14px">UPU ${esc(groupLabel)} group</p><div class="peers">` + top.map(([id, x]) => `<div class="peer${id === ISO3 ? ' me' : ''}" ${rgRow(DIRC[id])}><span title="${esc(DIRC[id]?.region || '')}">${esc(NAME[id] || id)}</span><div><div class="b" style="width:${Math.max(1, x / mx * 100)}%"></div></div><span>${fmt(c, x, cc)}</span></div>`).join('') + '</div>';
  if (isM(c)) h += '<p class="note">' + (st.cur === 'LCU' ? 'Comparisons are shown in SDR, because local currencies cannot be compared across countries. Switch to USD to compare in dollars.' : 'Comparisons are in ' + cc + '. The order of countries is the same in SDR and USD.') + '</p>';
  el.innerHTML = h;
  const me = el.querySelector('path.me'); if (me) me.parentNode.appendChild(me);
}

const MIX = [['6.1', 'Letter post', '--c-net'], ['6.2', 'Parcels and logistics', '--c-vol'], ['6.3', 'Postal financial services', '--c-acc'], ['6.4', 'Other products', '--c-rev']];
function mix() {
  const y = st.y, rev = '5.1', ry = v(rev, y); let sum = 0;
  let t = '<thead><tr><th>Line of business</th><th class="n">Share</th><th class="n">Change</th><th class="n hide-s">Amount</th><th class="hide-s"></th></tr></thead><tbody>';
  t += MIX.map(([c, l, col]) => { const x = v(c, y), ch = change(c, y); if (x != null) sum += x; return `<tr><td><span class="dot" style="background:var(${col})"></span>${l}</td><td class="n">${x != null ? x.toFixed(1) + '%' : '—'}</td><td class="n ${x != null && ch ? ch.k : ''}">${x != null && ch ? ch.t : ''}</td><td class="n hide-s">${x != null && ry != null ? fmt(rev, ry * x / 100) : '—'}</td><td class="hide-s">${x != null && ry != null ? '<span class="tag">derived</span>' : ''}</td></tr>`; }).join('') + '</tbody>';
  $('mixt').innerHTML = t;
  $('mixn').textContent = ry != null ? `Operating revenue ${y}: ${fmt(rev, ry)}. Reported shares sum to ${sum.toFixed(1)}%.` : `No operating revenue reported in ${CUR[st.cur]} for ${y}.`;
  $('mixc').innerHTML = SPAN.map(yy => `<div class="col${yy === y ? ' sel' : ''}" title="${yy}">${MIX.map(([c, l, col]) => { const x = v(c, yy); return x != null ? `<div style="height:${x}%;background:var(${col})" title="${yy} ${l}: ${x.toFixed(1)}%"></div>` : ''; }).join('')}</div>`).join('');
  const mw = $('mixc').clientWidth || 300;
  $('mixy').innerHTML = SPAN.map(yy => `<span>${showYr(yy, mw) ? "'" + String(yy).slice(2) : ''}</span>`).join('');
  $('mixl').innerHTML = MIX.map(([, l, col]) => `<span><i style="background:var(${col})"></i>${l}</span>`).join('');
}

const PRODS = { all: ['All products'], letter: ['Letter post', '9.3', '9.4'], parcels: ['Parcels', '10.5', '10.6'], express: ['Express', '10.2', '10.3'] };
// Sum whatever is reported. Net only where the same products are reported both ways.
const flowOf = (p, y) => {
  const ks = p === 'all' ? ['letter', 'parcels', 'express'] : [p];
  let ex = null, im = null; const exK = [], imK = [];
  for (const k of ks) { const a = v(PRODS[k][1], y), b = v(PRODS[k][2], y); if (a != null) { ex = (ex || 0) + a; exK.push(k); } if (b != null) { im = (im || 0) + b; imK.push(k); } }
  if (ex == null && im == null) return null;
  const same = exK.length === imK.length && exK.every((k, i) => k === imK[i]);
  return { ex, im, net: ex != null && im != null && same ? ex - im : null, exK, imK, full: exK.length === ks.length && imK.length === ks.length };
};
const prodList = ks => ks.map(k => PRODS[k][0].toLowerCase()).join(', ');
const flow = $('flow');
function drawFlow() {
  const W = flow.clientWidth, H = flow.clientHeight, pl = W < 520 ? 42 : 52, pb = 22, pt = 8, data = SPAN.map(y => [y, flowOf(st.prod, y)]);
  if (!data.some(d => d[1])) { flow.innerHTML = '<p class="note">No international flows reported in these years.</p>'; return; }
  const vals = data.flatMap(([, f]) => f ? [f.ex || 0, -(f.im || 0)] : [0]), t = axis(Math.min(0, ...vals), Math.max(0, ...vals)), lo = t[0], hi = t[t.length - 1], Y = x => pt + (1 - (x - lo) / (hi - lo)) * (H - pt - pb), bw = (W - pl) / SPAN.length;
  let s = t.map(x => `<line x1="${pl}" x2="${W}" y1="${Y(x)}" y2="${Y(x)}" stroke="var(--line)"/><text x="${pl - 6}" y="${Y(x) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${x === 0 ? '0' : (x > 0 ? '+' : '−') + tick(Math.abs(x))}</text>`).join('');
  const pts = [];
  data.forEach(([y, f], i) => {
    const x0 = pl + i * bw + bw * .2, w = bw * .6;
    if (f) {
      if (f.ex != null) s += `<rect x="${x0}" y="${Y(f.ex)}" width="${w}" height="${Y(0) - Y(f.ex)}" fill="var(--c-net)"><title>${y} exports ${comp(f.ex)} (${prodList(f.exK)})</title></rect>`;
      if (f.im != null) s += `<rect x="${x0}" y="${Y(0)}" width="${w}" height="${Y(-f.im) - Y(0)}" fill="var(--c-rev)"><title>${y} imports ${comp(f.im)} (${prodList(f.imK)})</title></rect>`;
      if (f.net != null) pts.push([x0 + w / 2, Y(f.net)]); else if (pts.length) pts.push(null);
    }
    if (showYr(y, W - pl)) s += `<text x="${x0 + w / 2}" y="${H - 5}" text-anchor="middle" font-size="11" fill="${y === st.y ? 'var(--ink)' : 'var(--mute)'}" font-weight="${y === st.y ? 600 : 400}">'${String(y).slice(2)}</text>`;
  });
  s += `<line x1="${pl}" x2="${W}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink)"/><path d="${pts.map((p, i) => p ? ((i && pts[i - 1]) ? 'L' : 'M') + p : '').join('')}" fill="none" stroke="var(--ink)" stroke-width="1.6"/>` + pts.filter(Boolean).map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="3.5" fill="var(--card)" stroke="var(--ink)" stroke-width="1.6"/>`).join('');
  flow.innerHTML = `<svg role="img" aria-label="International exports and imports">${s}</svg>`;
}
const roW = new ResizeObserver(drawFlow); roW.observe(flow);
function flows() {
  const y = st.y, f = flowOf(st.prod, y), p = flowOf(st.prod, y - 1), sg = x => (x > 0 ? '+' : x < 0 ? '−' : '') + comp(Math.abs(x));
  $('prods').innerHTML = '<label>Product</label>' + Object.entries(PRODS).map(([k, [l]]) => `<button data-p="${k}" class="${k === st.prod ? 'on' : ''}" aria-pressed="${k === st.prod}">${l}</button>`).join('');
  const cell = (x, ks) => x == null ? '—' : comp(x);
  const partial = f && !f.full ? `<p class="note" style="grid-column:1/-1;margin:0">Shows only the flows reported for ${y}: exports ${f.exK.length ? prodList(f.exK) : 'none'}; imports ${f.imK.length ? prodList(f.imK) : 'none'}.${f.net == null ? ' No net balance, because the two sides cover different products.' : ''}</p>` : '';
  $('flowk').innerHTML = f ? `<div><span>Exports ${y}</span><strong>${cell(f.ex)}</strong></div><div><span>Imports ${y}</span><strong>${cell(f.im)}</strong></div><div><span>Net balance ${y}</span>${f.net != null ? `<strong class="${f.net >= 0 ? 'up' : 'dn'}">${sg(f.net)}</strong>${p && p.net != null ? `<span>${f.net >= 0 ? 'net exporter' : 'net importer'} · ${sg(f.net - p.net)} vs ${y - 1}</span>` : ''}` : '<strong>—</strong>'}</div>${partial}` : `<div><span>${y}</span><strong>—</strong><span>No international flows reported</span></div>`;
  $('flowt').innerHTML = `<thead><tr><th>${y}</th><th class="n">Exports</th><th class="n">Imports</th><th class="n">Net</th></tr></thead><tbody>` + Object.keys(PRODS).map(k => { const g = flowOf(k, y); return `<tr${k === st.prod ? ' style="font-weight:600"' : ''}><td>${PRODS[k][0]}${k === 'all' && g && !g.full ? ' <span class="flag">reported only</span>' : ''}</td><td class="n">${g ? cell(g.ex) : '—'}</td><td class="n">${g ? cell(g.im) : '—'}</td><td class="n ${g && g.net != null ? (g.net >= 0 ? 'up' : 'dn') : ''}">${g && g.net != null ? sg(g.net) : '—'}</td></tr>`; }).join('') + '</tbody>';
  drawFlow();
}

function ledger() {
  const y = st.y, q = $('q').value.toLowerCase();
  const rows = [...INDS].sort((a, b) => a.sort_order - b.sort_order).filter(i => !q || i.display_name.toLowerCase().includes(q) || i.source_scope.toLowerCase().includes(q) || i.number.startsWith(q));
  $('ledn').textContent = `Every indicator in the workbook for ${P.name}, ${y}, with the previous reported value and the workbook's notes.`;
  $('led').innerHTML = `<thead><tr><th>No.</th><th>Indicator</th><th class="n">${y}</th><th class="n hide-s">Previous</th><th class="n">Change</th><th class="hide-s">Section</th></tr></thead><tbody>` + rows.map(i => {
    const c = i.number, x = v(c, y), p = prev(c, y), ch = x != null ? change(c, y) : null, fl = statusOf(c, y), r = (P.remarks[c] || {})[y];
    return `<tr><td>${esc(c)}</td><td>${esc(i.display_name)}${r ? `<br><span class="flag">${esc(r)}</span>` : ''}</td><td class="n">${x != null ? fmt(c, x) : `<span class="flag">${fl === 'NA' ? 'not applicable' : fl === 'ND' ? 'no data' : '—'}</span>`}</td><td class="n hide-s">${p ? fmt(c, p.v) + ' <span class="flag">' + p.y + '</span>' : '—'}</td><td class="n ${ch ? ch.k : ''}">${ch && ch.vs ? ch.t : ''}</td><td class="hide-s flag">${esc(i.source_scope.toLowerCase())}</td></tr>`;
  }).join('') + '</tbody>';
}

// [label, colour, National Post domestic, National Post all flows, whole market (domestic only)]
const IDX = [['Letter post', '--c-net', ['9.2'], ['9.2', '9.3', '9.4'], ['2.3']], ['Parcels', '--c-vol', ['10.4'], ['10.4', '10.5', '10.6'], ['2.4']], ['Express', '--c-rev', ['10.1'], ['10.1', '10.2', '10.3'], ['2.5']]];
const ist = { src: 'post', scope: 'dom', log: false, start: null };
const IDX_DEFAULT = 2015;
const pctLbl = x => { const p = x - 100, a = Math.abs(p); if (a < 0.05) return '0%'; return (p > 0.05 ? '+' : p < -0.05 ? '−' : '') + (a >= 10 ? Math.round(a).toLocaleString('en-US') : a.toFixed(1)) + '%'; };
const idxVal = (p, y) => { const ks = ist.src === 'market' ? p[4] : ist.scope === 'dom' ? p[2] : p[3]; let s = 0; for (const k of ks) { const x = v(k, y); if (x == null) return null; s += x; } return s; };
const idxFirst = () => { let f = 9999; for (const p of IDX) for (let y = FIRST; y <= LAST; y++) if (idxVal(p, y) != null) { f = Math.min(f, y); break; } return f; };
const idxEl = $('idx');
function idxData() {
  const end = st.y, start = ist.start;
  return IDX.map(p => {
    let b = null; for (let y = start; y <= end; y++) { const x = idxVal(p, y); if (x != null && x > 0) { b = { y, v: x }; break; } }
    const pts = []; if (b) for (let y = b.y; y <= end; y++) { const x = idxVal(p, y); pts.push([y, x == null ? null : x / b.v * 100]); }
    return { p, b, pts };
  });
}
function drawIdx() {
  if (ist.start == null) return;
  const W = idxEl.clientWidth, H = idxEl.clientHeight, pr = 12, pb = 24, pt = 10, end = st.y, start = ist.start, data = idxData();
  const vals = data.flatMap(d => d.pts.map(q => q[1]).filter(x => x != null && x > 0)).concat([100]);
  let lo = Math.min(...vals), hi = Math.max(...vals), ticks, Y;
  if (ist.log) {
    lo = Math.max(lo, 0.5); const L = Math.log10;
    ticks = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000].filter(x => x >= lo / 1.5 && x <= hi * 1.5);
    const a = L(Math.min(lo, ticks[0])), b = L(Math.max(hi, ticks[ticks.length - 1])); Y = x => pt + (1 - (L(Math.max(x, 0.5)) - a) / (b - a || 1)) * (H - pt - pb);
  } else { ticks = axis(Math.min(0, lo - 100), Math.max(0, hi - 100), 5).map(x => x + 100); const a = ticks[0], b = ticks[ticks.length - 1]; Y = x => pt + (1 - (x - a) / (b - a)) * (H - pt - pb); }
  const pl = Math.max(W < 520 ? 36 : 46, 10 + 6.6 * Math.max(...ticks.map(x => pctLbl(x).length)));
  const n = Math.max(1, end - start), X = y => pl + (y - start) / n * (W - pl - pr);
  let s = ticks.map(x => `<line x1="${pl}" x2="${W - pr}" y1="${Y(x)}" y2="${Y(x)}" stroke="${Math.abs(x - 100) < 1e-9 ? 'var(--ink)' : 'var(--line)'}" ${Math.abs(x - 100) < 1e-9 ? 'stroke-dasharray="4 3"' : ''}/><text x="${pl - 6}" y="${Y(x) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${pctLbl(x)}</text>`).join('');
  const every = Math.ceil((end - start + 1) / (W < 520 ? 6 : 13));
  for (let y = start; y <= end; y++) if ((y - start) % every === 0 || y === end) s += `<text x="${X(y)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="var(--mute)">${W < 520 ? "'" + String(y).slice(2) : y}</text>`;
  for (const d of data) {
    let path = '', pen = false;
    d.pts.forEach(([y, x]) => { if (x == null || x <= 0) { pen = false; return; } path += (pen ? 'L' : 'M') + X(y).toFixed(1) + ',' + Y(x).toFixed(1); pen = true; });
    s += `<path d="${path}" fill="none" stroke="var(${d.p[1]})" stroke-width="2.2" stroke-linejoin="round"/>` + d.pts.filter(q => q[1] != null && q[1] > 0).map(([y, x]) => `<circle cx="${X(y)}" cy="${Y(x)}" r="${end - start > 15 ? 2 : 3}" fill="var(${d.p[1]})"><title>${d.p[0]} ${y}: ${pctLbl(x)} since ${d.b.y} (${comp(idxVal(d.p, y))} items)</title></circle>`).join('');
  }
  idxEl.innerHTML = `<svg role="img" aria-label="Volume change since the start year, in percent">${s}</svg>`;
}
const roI = new ResizeObserver(drawIdx); roI.observe(idxEl);
function idx() {
  const f = idxFirst(), r = $('idxr');
  const mkt = ist.src === 'market', who = mkt ? 'Whole postal market' : 'National Post';
  $('idxsrc').innerHTML = '<label>Volumes of</label>' + [['market', 'Market'], ['post', 'National Post']].map(([k, l]) => `<button data-isrc="${k}" class="${k === ist.src ? 'on' : ''}" aria-pressed="${k === ist.src}">${l}</button>`).join('');
  $('idxscope').hidden = mkt;
  if (f === 9999) { $('idxsub').textContent = `No ${mkt ? 'whole-market' : 'National Post'} letter, parcel or express volumes reported for ${P.name}.`; r.disabled = true; idxEl.innerHTML = ''; $('idxl').innerHTML = ''; return; }
  r.disabled = false;
  const maxStart = Math.max(f, st.y - 1);
  r.min = f; r.max = maxStart;
  if (ist.start == null) ist.start = Math.max(f, IDX_DEFAULT);
  if (ist.start < f) ist.start = f;
  if (ist.start > maxStart) ist.start = maxStart;
  r.value = ist.start; $('idxy').textContent = ist.start;
  $('idxsub').textContent = `${who} · ${mkt || ist.scope === 'dom' ? 'domestic items' : 'domestic plus international dispatch and receipt'}, % change from ${ist.start} to ${st.y}. Data for ${P.name} starts in ${f}.`;
  $('idxscope').innerHTML = '<label>Scope</label>' + [['dom', 'Domestic'], ['all', 'All flows']].map(([k, l]) => `<button data-is="${k}" class="${k === ist.scope ? 'on' : ''}" aria-pressed="${k === ist.scope}">${l}</button>`).join('');
  $('idxscale').innerHTML = '<label>Scale</label>' + [['lin', 'Linear'], ['log', 'Log']].map(([k, l]) => `<button data-il="${k}" class="${(k === 'log') === ist.log ? 'on' : ''}" aria-pressed="${(k === 'log') === ist.log}">${l}</button>`).join('');
  const data = idxData();
  $('idxl').innerHTML = data.map(d => { const last = [...d.pts].reverse().find(q => q[1] != null); return `<span><i style="background:var(${d.p[1]});height:3px"></i>${d.p[0]} ${last ? `<b>${pctLbl(last[1])}</b> in ${last[0]}` : 'not reported'}${d.b && d.b.y !== ist.start ? ` (base ${d.b.y})` : ''}</span>`; }).join('');
  drawIdx();
}
$('idxr').addEventListener('input', e => { ist.start = +e.target.value; idx(); });

function setYear(y) { st.y = y; history.replaceState(null, '', '#y' + st.y); all(); }
document.addEventListener('change', e => { if (e.target.id === 'ysel') setYear(+e.target.value); });
function all() { header(); controls(); tiles(); idx(); drawFin(); position(); mix(); flows(); ledger(); }
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.y) { setYear(+b.dataset.y); }
  else if (b.dataset.s) { st.sec = b.dataset.s; controls(); tiles(); }
  else if (b.dataset.c) { st.sel = b.dataset.c; tiles(); position(); openTrend(st.sel); }
  else if (b.dataset.cur) { st.cur = b.dataset.cur; store.set('pip-currency', st.cur); all(); }
  else if (b.dataset.isrc) { ist.src = b.dataset.isrc; ist.start = null; idx(); }
  else if (b.dataset.is) { ist.scope = b.dataset.is; idx(); }
  else if (b.dataset.il) { ist.log = b.dataset.il === 'log'; idx(); }
  else if (b.dataset.p) { st.prod = b.dataset.p; flows(); }
});
$('q').addEventListener('input', ledger);

// Detailed trend of one indicator, every year in the workbook, in a dialog.
const dlg = $('trend'), tfig = $('trendfig');
let tc = null;
function openTrend(c) {
  tc = c; const i = IND[c], col = SECS[secOf(i)]?.[1] || '--c-net';
  $('trendh').textContent = i.display_name;
  $('trendk').textContent = i.derived ? `Derived KPI · ${i.formula}${isM(c) ? ' · ' + CUR[st.cur] : ''}` : `${c} · ${i.source_scope.toLowerCase()} · ${isM(c) ? CUR[st.cur] + (st.cur !== 'SDR' ? ' (derived from SDR)' : '') : i.unit}`;
  const ys = SPAN.filter(y => v(c, y) != null), first = ys[0], last = ys[ys.length - 1];
  const L = latest(c, st.y), ch = change(c, st.y);
  const long = first != null && last > first ? (() => { const a = v(c, first), b = v(c, last); return a > 0 && i.unit !== '%' ? `${(b / a - 1) * 100 >= 0 ? '+' : '−'}${Math.abs((b / a - 1) * 100).toFixed(1)}%` : i.unit === '%' ? `${b - a >= 0 ? '+' : '−'}${Math.abs(b - a).toFixed(1)} pp` : '—'; })() : '—';
  $('trendk2').innerHTML = `<div><span>${L ? L.y : st.y}</span><strong>${L ? fmt(c, L.v) : '—'}</strong></div><div><span>Change vs previous</span><strong class="${ch ? ch.k : ''}">${ch ? ch.t : '—'}</strong></div><div><span>${first != null ? first + '–' + last : 'Years reported'}</span><strong>${long}</strong><span>${ys.length} of ${SPAN.length} years reported</span></div>`;
  $('trendt').innerHTML = '<thead><tr><th>Year</th><th class="n">Value</th><th class="n">Change</th></tr></thead><tbody>' + [...SPAN].reverse().map(y => { const x = v(c, y), fl = statusOf(c, y), cc = x != null ? change(c, y) : null, r = (P.remarks[c] || {})[y]; return `<tr${y === st.y ? ' style="font-weight:600"' : ''}><td>${y}</td><td class="n">${x != null ? fmt(c, x) : `<span class="flag">${fl === 'NA' ? 'not applicable' : fl === 'ND' ? 'no data' : '—'}</span>`}${r ? `<br><span class="flag">${esc(r)}</span>` : ''}</td><td class="n ${cc ? cc.k : ''}">${cc && cc.vs ? cc.t : ''}</td></tr>`; }).join('') + '</tbody>';
  tfig.dataset.col = col;
  if (!dlg.open) dlg.showModal();
  drawTrend();
}
function drawTrend() {
  if (!tc || !dlg.open) return;
  const c = tc, col = tfig.dataset.col, W = tfig.clientWidth, H = tfig.clientHeight, pb = 24, pt = 12, pr = 20;
  const pts = SPAN.map(y => [y, v(c, y)]), vals = pts.map(p => p[1]).filter(x => x != null);
  if (!vals.length) { tfig.innerHTML = '<p class="note">No values reported for this indicator.</p>'; return; }
  const t = axis(Math.min(0, ...vals), Math.max(...vals, 0) || 1), lo = t[0], hi = t[t.length - 1];
  const pl = Math.max(44, 12 + 6.6 * Math.max(...t.map(x => tick(x).length)));
  const X = y => pl + (y - S0) / (LAST - S0) * (W - pl - pr), Y = x => pt + (1 - (x - lo) / (hi - lo)) * (H - pt - pb);
  let s = t.map(x => `<line x1="${pl}" x2="${W - pr}" y1="${Y(x)}" y2="${Y(x)}" stroke="var(--line)"/><text x="${pl - 6}" y="${Y(x) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${tick(x)}</text>`).join('');
  for (const y of SPAN) if (showYr(y, W - pl)) s += `<text x="${X(y)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="${y === st.y ? 'var(--ink)' : 'var(--mute)'}" font-weight="${y === st.y ? 600 : 400}">${y}</text>`;
  let d = '', pen = false; for (const [y, x] of pts) { if (x == null) { pen = false; continue; } d += (pen ? 'L' : 'M') + X(y).toFixed(1) + ',' + Y(x).toFixed(1); pen = true; }
  s += `<path d="${d}" fill="none" stroke="var(${col})" stroke-width="2.4" stroke-linejoin="round"/>` + pts.filter(p => p[1] != null).map(([y, x]) => `<circle cx="${X(y)}" cy="${Y(x)}" r="${y === st.y ? 5 : 3}" fill="${y === st.y ? 'var(--card)' : `var(${col})`}" stroke="var(${col})" stroke-width="2"><title>${y}: ${fmt(c, x)}</title></circle>`).join('');
  tfig.innerHTML = `<svg role="img" aria-label="${esc(IND[c].display_name)}, ${S0}–${LAST}">${s}</svg>`;
}
new ResizeObserver(drawTrend).observe(tfig);
$('trendx').addEventListener('click', () => dlg.close());
dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
all();
