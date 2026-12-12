// Country directory: search, grouping, sortable key figures.
import { $, get, esc, fmt, comp, root, store, cmpCurrency, flagSrc, CMP, rateFor, rgRow, rgTag, rgLegend } from './common.js';

const [DIR, INDS, META] = await Promise.all([get('countries.json'), get('indicators.json'), get('meta.json')]);
const IND = Object.fromEntries(INDS.map(i => [i.number, i]));
const COLS = [['1.2', 'Population'], ['2.1', 'Operators'], ['9.2', 'Domestic letters'], ['10.4', 'Domestic parcels'], ['10.1', 'Domestic express'], ['4.1', 'Post offices'], ['3.1', 'Staff'], ['5.1', 'Operating revenue']];
const GROUPS = { region: 'Region', upu_group: 'UPU group', income_group: 'Income group', none: 'No grouping' };
const LAST = META.years[1];
const st = { q: '', group: 'none', sort: 'name', dir: 1, cur: cmpCurrency() };

const region = c => (c.region || 'Other').replace(/\s*\(.*\)$/, '');
const groupOf = c => st.group === 'region' ? region(c) : st.group === 'none' ? '' : (c[st.group] || 'Other').replace('Developing countries - ', '');
const val = (c, n) => {
  const k = c.key[n]; if (!k) return null;
  if (n === '5.1' && st.cur !== 'SDR') { const r = rateFor(META, st.cur, k[1]); return r ? [k[0] * r, k[1]] : null; }
  return k;
};

// Column totals (derived): a sum where the registry says the indicator adds up across countries,
// a weighted average where it says so and the weight is in the directory, otherwise left blank.
const how = n => IND[n].additive_across_countries === 'yes' ? 'sum' : IND[n].group_aggregation === 'weighted-average' ? 'wavg' : null;
const weightOf = n => (IND[n].weight_indicator_number || '').split(' ')[0];
function total(list, n) {
  const m = how(n); if (!m) return null;
  let s = 0, w = 0, k = 0;
  for (const c of list) {
    const v = val(c, n); if (!v) continue;
    if (m === 'sum') { s += v[0]; k++; continue; }
    const wt = val(c, weightOf(n)); if (!wt || wt[1] !== v[1] || !wt[0]) continue;
    s += v[0] * wt[0]; w += wt[0]; k++;
  }
  if (!k) return null;
  return { v: m === 'sum' ? s : s / w, k };
}
function totalRow(label, list, cls) {
  return `<tr class="${cls}"><th scope="row">${esc(label)} <span class="flag">${list.length} countries</span></th>` + COLS.map(([n]) => {
    const t = total(list, n);
    if (!t) return '<td class="n"><span class="flag" title="Not added up across countries">—</span></td>';
    return `<td class="n" title="${how(n) === 'sum' ? 'Sum' : 'Weighted average'} of ${t.k} reporting countries (derived)">${fmt(IND[n], t.v, st.cur)}<span class="flag">${t.k} of ${list.length}</span></td>`;
  }).join('') + '</tr>';
}

function controls() {
  $('grp').innerHTML = '<label>Group by</label>' + Object.entries(GROUPS).map(([k, l]) => `<button data-g="${k}" class="${k === st.group ? 'on' : ''}" aria-pressed="${k === st.group}">${l}</button>`).join('');
  $('cur').innerHTML = '<label>Revenue in</label>' + CMP.map(k => `<button data-cur="${k}" class="${k === st.cur ? 'on' : ''}" aria-pressed="${k === st.cur}">${k}</button>`).join('');
}

function render() {
  const q = st.q.toLowerCase();
  const list = DIR.filter(c => !q || c.name.toLowerCase().includes(q) || c.iso3.toLowerCase() === q || String(c.operator || '').toLowerCase().includes(q));
  const key = c => st.sort === 'name' ? c.name : (val(c, st.sort)?.[0] ?? null);
  list.sort((a, b) => {
    const x = key(a), y = key(b);
    if (x == null && y == null) return a.name.localeCompare(b.name);
    if (x == null) return 1; if (y == null) return -1;
    return (typeof x === 'string' ? x.localeCompare(y) : x - y) * st.dir;
  });
  const groups = new Map();
  for (const c of list) { const g = groupOf(c); if (!groups.has(g)) groups.set(g, []); groups.get(g).push(c); }
  const order = [...groups.keys()].sort();
  const head = `<thead><tr><th><button data-sort="name">Country${st.sort === 'name' ? (st.dir > 0 ? ' ↑' : ' ↓') : ''}</button></th>` + COLS.map(([n, l]) => `<th class="n"><button data-sort="${n}" title="${esc(IND[n].display_name)}">${l}${st.sort === n ? (st.dir > 0 ? ' ↑' : ' ↓') : ''}</button></th>`).join('') + '</tr></thead>';
  const row = c => `<tr ${rgRow(c)}><td><a class="cname" href="${root}countries/${esc(c.slug)}/">${c.has_flag ? `<img src="${flagSrc(c.iso2)}" alt="" width="20" height="15" loading="lazy">` : '<span class="noflag"></span>'}${esc(c.name)}</a>${rgTag(c)}<span class="flag">${esc(c.operator || '')}</span></td>` +
    COLS.map(([n]) => { const v = val(c, n); return `<td class="n">${v ? fmt(IND[n], v[0], st.cur) + (v[1] !== LAST ? ` <span class="flag">${v[1]}</span>` : '') : '<span class="flag">—</span>'}</td>`; }).join('') + '</tr>';
  const body = order.map(g => (g ? `<tr class="gh"><th colspan="${COLS.length + 1}">${esc(g)} <span class="flag">${groups.get(g).length}</span></th></tr>` : '') + groups.get(g).map(row).join('') + (g ? totalRow(`${g} total`, groups.get(g), 'tot sub') : '')).join('');
  $('list').innerHTML = list.length ? rgLegend() + `<table class="dirt">${head}<tbody>${body}</tbody><tfoot>${totalRow(st.q ? 'Total shown' : 'Grand total', list, 'tot grand')}</tfoot></table>` : '<p class="note">No country matches.</p>';
  $('count').textContent = `${list.length} of ${DIR.length} countries and territories. Latest reported value; a small year shows when it is older than ${LAST}. The coloured bar and code beside each name show its region. Revenue in ${st.cur}${st.cur !== 'SDR' ? ' (derived from SDR)' : ''}. Operators: licensed, authorised or declared operators in the whole postal market. Totals${st.group !== 'none' ? ' (per group and grand total)' : ''} are derived: they add up the latest value of each country shown, so the years can differ; the small line says how many countries reported.`;
}

document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.g) { st.group = b.dataset.g; controls(); render(); }
  else if (b.dataset.cur) { st.cur = b.dataset.cur; store.set('pip-currency', st.cur); controls(); render(); }
  else if (b.dataset.sort) { const s = b.dataset.sort; st.dir = st.sort === s ? -st.dir : (s === 'name' ? 1 : -1); st.sort = s; render(); }
});
$('q').addEventListener('input', e => { st.q = e.target.value; render(); });
controls(); render();
