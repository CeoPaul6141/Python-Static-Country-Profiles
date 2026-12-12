// World map: any map-eligible indicator, any year, ranked table. Financial values in SDR, USD or EUR.
import { $, get, esc, fmt, root, store, cmpCurrency, flagSrc, CMP, rateFor, rgRow, rgTag, rgLegend } from './common.js';

const [DIR, INDS, META, MAP, AGG] = await Promise.all([get('countries.json'), get('indicators.json'), get('meta.json'), get('map-paths.json'), get('aggregates.json')]);
const IND = Object.fromEntries(INDS.map(i => [i.number, i]));
const C = Object.fromEntries(DIR.map(c => [c.iso3, c]));
const eligible = INDS.filter(i => i.map_eligible === 'yes').sort((a, b) => a.sort_order - b.sort_order);
// Region filter: each continent, then its sub-regions as the workbook names them.
const mainOf = r => (r || '').split(' (')[0];
const SUBS = [...new Set(DIR.map(c => c.region).filter(Boolean))].sort();
const MAINS = [...new Set(SUBS.map(mainOf))].sort();
const isMain = g => MAINS.includes(g);
const inRegion = (c, g) => isMain(g) ? mainOf(c.region) === g : c.region === g;
const subLabel = s => (s.match(/\((.*)\)$/) || [])[1] || s;
const isM = n => IND[n].unit === 'SDR';
const params = new URLSearchParams(location.hash.slice(1));
const st = { n: IND[params.get('i')]?.map_eligible === 'yes' ? params.get('i') : '5.1', y: +params.get('y') || null, cur: cmpCurrency('USD'), grp: '' };
const cache = {};
const load = n => cache[n] ??= get(`map/${n}.json`);
const title = s => s.charAt(0) + s.slice(1).toLowerCase();

function selects(years) {
  const scopes = [...new Set(eligible.map(i => i.source_scope))];
  $('ind').innerHTML = scopes.map(s => `<optgroup label="${esc(title(s))}">` + eligible.filter(i => i.source_scope === s).map(i => `<option value="${esc(i.number)}"${i.number === st.n ? ' selected' : ''}>${esc(i.number)} ${esc(i.display_name)}</option>`).join('') + '</optgroup>').join('');
  $('yr').innerHTML = years.map(y => `<option${y === st.y ? ' selected' : ''}>${y}</option>`).join('');
  const opt = (g, l) => `<option value="${esc(g)}"${g === st.grp ? ' selected' : ''}>${esc(l)}</option>`;
  $('grp').innerHTML = opt('', 'All regions') + MAINS.map(m => `<optgroup label="${esc(m)}">` + opt(m, `All of ${m}`) + SUBS.filter(s => mainOf(s) === m && s !== m).map(s => opt(s, subLabel(s))).join('') + '</optgroup>').join('');
  $('cur').hidden = !isM(st.n);
  $('cur').innerHTML = '<label>Currency</label>' + CMP.map(k => `<button data-cur="${k}" class="${k === st.cur ? 'on' : ''}" aria-pressed="${k === st.cur}">${k}</button>`).join('');
}

async function render() {
  const m = await load(st.n), ind = IND[st.n];
  const base = isM(st.n) ? m[{ SDR: 'sdr', USD: 'usd', EUR: 'eur' }[st.cur]] : m;
  const years = Object.keys(base).map(Number).sort((a, b) => b - a);
  if (!st.y || !base[st.y]) st.y = years[0];
  selects(years);
  history.replaceState(null, '', `#i=${st.n}&y=${st.y}`);
  const md = base[st.y] || {}, label = isM(st.n) ? st.cur : 'SDR';
  const ent = Object.entries(md).filter(([i]) => C[i]).sort((a, b) => b[1] - a[1]);
  const vs = ent.map(e => e[1]).sort((a, b) => a - b), n = vs.length;
  const q = [.2, .4, .6, .8].map(p => vs[Math.floor(p * (n - 1))]), cls = x => 'var(--q' + (1 + q.filter(t => x > t).length) + ')';
  $('mtitle').textContent = `${ind.display_name}, ${st.y}`;
  $('msub').textContent = `${n} countries reported this indicator in ${st.y}. Unit: ${isM(st.n) ? label + (st.cur !== 'SDR' ? ' (derived from SDR)' : '') : ind.unit}. Darker means larger.`;
  $('map').innerHTML = Object.entries(MAP.paths).map(([id, d]) => `<path d="${d}" data-i="${id}" fill="${md[id] != null ? cls(md[id]) : 'var(--nodata)'}"/>`).join('');
  $('map').setAttribute('viewBox', MAP.viewBox.join(' '));
  $('map').setAttribute('aria-label', `World map of ${ind.display_name}, ${st.y}`);
  total(ind, label);
  const edges = [vs[0], ...q, vs[n - 1]];
  $('legend').innerHTML = n ? [1, 2, 3, 4, 5].map(k => `<span><i style="background:var(--q${k})"></i>${fmt(ind, edges[k - 1], label)} – ${fmt(ind, edges[k], label)}</span>`).join('') + '<span><i style="background:var(--nodata)"></i>Not reported</span>' : '';
  const rows = ent.map(([i, v], k) => [i, v, k + 1]).filter(([i]) => !st.grp || inRegion(C[i], st.grp));
  $('rank').innerHTML = `<thead><tr><th class="n">#</th><th>Country</th><th class="n">${esc(st.y)}</th></tr></thead><tbody>` + rows.map(([i, v, r]) => `<tr data-i="${i}" ${rgRow(C[i])}><td class="n">${r}</td><td><a class="cname" href="${root}countries/${esc(C[i].slug)}/">${C[i].has_flag ? `<img src="${flagSrc(C[i].iso2)}" alt="" width="20" height="15" loading="lazy">` : '<span class="noflag"></span>'}${esc(C[i].name)}</a>${rgTag(C[i])}</td><td class="n">${fmt(ind, v, label)}</td></tr>`).join('') + '</tbody>';
  $('rnote').textContent = `Bar colour and code: region. Rank among all ${n} reporting countries${st.grp ? `, showing ${st.grp} (${rows.length})` : ''}. ${isM(st.n) ? 'The order is the same in SDR, USD and EUR.' + (st.cur === 'EUR' ? ' EUR values start in 2001, the first year most euro administrations report the same rate.' : '') : ''}`;
}

// Grand total for the selected indicator, year and currency: the pipeline's world aggregate
// (sum or weighted average of reporting countries, as the registry says), and the region's
// when the ranking is filtered. Money is converted with the same rate as the map.
function total(ind, label) {
  const y = String(st.y), rate = isM(st.n) ? rateFor(META, st.cur, y) : 1;
  const cell = (name, a) => {
    if (!a || rate == null) return '';
    const how = ind.group_aggregation === 'sum' ? `Total of ${a.n} reporting countries` : `Average of ${a.n} reporting countries, weighted`;
    return `<div><span>${esc(name)}, ${y}</span><strong>${fmt(ind, a.value * rate, label)}</strong><span>${how}${isM(st.n) && st.cur !== 'SDR' ? ' · converted from SDR (derived)' : ''}</span></div>`;
  };
  const world = cell('World (reporting countries)', AGG.global?.['World (reporting countries)']?.[st.n]?.[y]);
  const grp = st.grp ? cell(st.grp, (isMain(st.grp) ? AGG.region_main : AGG.region)?.[st.grp]?.[st.n]?.[y]) : '';
  $('mtotal').innerHTML = world + grp || `<div><span>${y}</span><strong>—</strong><span>No total: this indicator is not added up across countries</span></div>`;
  $('mtotal').style.gridTemplateColumns = grp ? '' : 'minmax(0,1fr)';
}

const tip = $('tip');
$('map').addEventListener('mousemove', async e => {
  const p = e.target.closest('path'); if (!p) { tip.style.display = 'none'; return; }
  const i = p.dataset.i, m = await load(st.n), base = isM(st.n) ? m[{ SDR: 'sdr', USD: 'usd', EUR: 'eur' }[st.cur]] : m, v = (base[st.y] || {})[i];
  tip.innerHTML = `<b>${esc(C[i]?.name || i)}</b><br>${v != null ? fmt(IND[st.n], v, st.cur) : 'Not reported'}`;
  tip.style.display = 'block'; tip.style.left = Math.min(e.clientX + 14, innerWidth - 270) + 'px'; tip.style.top = e.clientY + 14 + 'px';
});
$('map').addEventListener('mouseleave', () => { tip.style.display = 'none'; });
$('map').addEventListener('click', e => { const i = e.target.closest('path')?.dataset.i; if (C[i]) location.href = `${root}countries/${C[i].slug}/`; });
$('ind').addEventListener('change', e => { st.n = e.target.value; render(); });
$('yr').addEventListener('change', e => { st.y = +e.target.value; render(); });
$('grp').addEventListener('change', e => { st.grp = e.target.value; render(); });
document.addEventListener('click', e => { const b = e.target.closest('button[data-cur]'); if (b) { st.cur = b.dataset.cur; store.set('pip-currency', st.cur); render(); } });
$('rglg').innerHTML = rgLegend();
render();
