// Yearly Highlights: winners and losers over the five years to a selected year.
// Every number here is derived from reported values (pipeline/highlights.py); no gap is filled.
import { $, get, esc, comp, root, store, cmpCurrency, flagSrc, CMP, rateFor, REGIONS, regionMain, rgRow, rgLegend } from './common.js';

const [DIR, META, IDX] = await Promise.all([get('countries.json'), get('meta.json'), get('highlights/index.json')]);
const C = Object.fromEntries(DIR.map(c => [c.iso3, c]));
const DEF = IDX.definitions, SPAN = IDX.span;
const mainOf = r => (r || '').split(' (')[0];
const SUBS = [...new Set(DIR.map(c => c.region).filter(Boolean))].sort();
const MAINS = [...new Set(SUBS.map(mainOf))].sort();
const isMain = g => MAINS.includes(g);
const inRegion = (iso, g) => !g || (isMain(g) ? mainOf(C[iso]?.region) === g : C[iso]?.region === g);
const rgCode = c => (REGIONS.find(r => r[0] === regionMain(c)) || [, ''])[1];
const subLabel = s => (s.match(/\((.*)\)$/) || [])[1] || s;
const PROD = { '9.2': 'domestic letters', '9.3': 'letters', '9.4': 'letters', '10.4': 'domestic parcels', '10.5': 'parcels', '10.6': 'parcels', '10.1': 'domestic express', '10.2': 'express', '10.3': 'express' };

const params = new URLSearchParams(location.hash.slice(1));
const st = { y: IDX.years.includes(+params.get('y')) ? +params.get('y') : IDX.years.at(-1), g: params.get('r') || '', cur: cmpCurrency('USD'), comp: 'change' };
if (st.g && !SUBS.includes(st.g) && !MAINS.includes(st.g)) st.g = '';
const cache = {};
const load = y => cache[y] ??= get(`highlights/${y}.json`);

const sign = x => (x > 0 ? '+' : x < 0 ? '−' : '');
const pctTxt = x => sign(x) + Math.abs(x).toFixed(1) + '%';
const growth = (a, b) => (a > 0 ? (b / a - 1) * 100 : null);
const compsTxt = cs => cs.map(n => PROD[n]).join(', ');

// One row per country: { iso, v (ranking value), label, title }.
function rows(key, data, y) {
  const a = y - SPAN, list = (data[key] || []).filter(r => inRegion(r[0], st.g) && C[r[0]]);
  const name = r => C[r[0]].name;
  if (key === 'competition') return list.map(([iso, s, e]) => st.comp === 'change'
    ? { iso, v: e - s, tie: e, label: `${sign(e - s)}${Math.abs(e - s)}`, title: `${name([iso])}: ${s} operators in ${a}, ${e} in ${y}` }
    : { iso, v: e, tie: e - s, label: String(e), title: `${name([iso])}: ${e} operators in ${y} (${s} in ${a})` });
  if (key === 'revenue') {
    const ra = rateFor(META, st.cur, String(a)), rb = rateFor(META, st.cur, String(y));
    if (ra == null || rb == null) return [];
    return list.map(([iso, s, e]) => { const g = growth(s * ra, e * rb); return g == null ? null : { iso, v: g, label: pctTxt(g), title: `${name([iso])}: ${st.cur} ${comp(s * ra)} in ${a}, ${st.cur} ${comp(e * rb)} in ${y}` }; }).filter(Boolean);
  }
  if (key === 'gdp') // [iso, revenue_lcu_start, revenue_lcu_end, gdp_lcu_start, gdp_lcu_end, break note?]: all national currency
    return list.map(([iso, rs, re, gs, ge, brk]) => { const g = growth(rs, re), gd = growth(gs, ge); if (g == null || gd == null) return null; const gap = g - gd;
      const cur = C[iso].currency ? ` (${C[iso].currency})` : '';
      return { iso, v: gap, brk, label: sign(gap) + Math.abs(gap).toFixed(1) + ' pp', title: `${name([iso])}: revenue ${pctTxt(g)}, GDP ${pctTxt(gd)}, both in national currency${cur}, ${a}–${y}${brk ? `. ${brk}` : ''}` }; }).filter(Boolean);
  if (key === 'volume') return list.map(([iso, s, e, cs]) => { const g = growth(s, e); return { iso, v: g, label: pctTxt(g), title: `${name([iso])}: ${comp(s)} items in ${a}, ${comp(e)} in ${y} (${compsTxt(cs)})`, partial: cs.length < 6 }; });
  if (key === 'productivity') return list.map(([iso, vs, ve, ss, se, cs]) => { const pa = vs / ss, pb = ve / se, g = growth(pa, pb); return { iso, v: g, label: pctTxt(g), title: `${name([iso])}: ${comp(pa)} items per staff in ${a}, ${comp(pb)} in ${y} (${compsTxt(cs)})`, partial: cs.length < 6 }; });
  return list.map(([iso, s, e, cs]) => { const g = growth(s, e); return { iso, v: e, label: comp(e), title: `${name([iso])}: ${comp(e)} items in ${y}${g != null ? `, ${pctTxt(g)} since ${a}` : ''} (${compsTxt(cs)})`, partial: cs.length < 3 }; });
}

// Top and bottom ten; with fewer than twenty countries the two lists split them without overlap.
function split(list) {
  const s = [...list].sort((p, q) => q.v - p.v || (q.tie ?? 0) - (p.tie ?? 0) || C[p.iso].name.localeCompare(C[q.iso].name));
  const k = Math.min(10, Math.ceil(s.length / 2));
  return { top: s.slice(0, k), bottom: s.slice(k).slice(-10).reverse(), n: s.length };
}

// Horizontal bars, drawn at the container's real pixel width.
const NS = 'http://www.w3.org/2000/svg';
function bars(el, list, dom) {
  const draw = () => {
    const w = el.clientWidth; if (!w) return;
    const rh = 30, h = Math.max(list.length * rh, 30), lab = Math.min(Math.max(w * .42, 120), 210), val = 64, x0 = 26 + lab, bw = Math.max(w - x0 - val - 6, 20);
    const X = v => x0 + (v - dom[0]) / ((dom[1] - dom[0]) || 1) * bw, z = X(Math.max(dom[0], Math.min(0, dom[1])));
    let s = `<svg xmlns="${NS}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="list">`;
    if (dom[0] < 0) s += `<line x1="${z}" x2="${z}" y1="0" y2="${h}" stroke="var(--line)"/>`;
    list.forEach((r, k) => {
      const c = C[r.iso], y = k * rh, xv = X(r.v), x = Math.min(z, xv), bwid = Math.max(Math.abs(xv - z), 1.5);
      const room = Math.floor((lab - (c.has_flag ? 24 : 0) - 34 - (r.brk ? 12 : 0)) / 7), nm = c.name.length > room ? c.name.slice(0, Math.max(room - 1, 4)).trimEnd() + '…' : c.name;
      s += `<a href="${root}countries/${esc(c.slug)}/" ${rgRow(c)} role="listitem" aria-label="${esc(r.title)}"><title>${esc(r.title)}</title>
<rect x="0" y="${y + 4}" width="3" height="22" rx="1" fill="var(--rg)"/>
<text x="7" y="${y + 19}" class="hrk">${k + 1}</text>`
        + (c.has_flag ? `<image href="${flagSrc(c.iso2)}" x="24" y="${y + 8}" width="18" height="13.5" preserveAspectRatio="none"/>` : '')
        + `<text x="${c.has_flag ? 48 : 24}" y="${y + 19}" class="hnm">${esc(nm)}${r.partial ? '*' : ''}${r.brk ? ' †' : ''}<tspan class="hrg" dx="6">${rgCode(c)}</tspan></text>
<rect x="${x}" y="${y + 7}" width="${bwid}" height="16" rx="2" fill="var(${r.v < 0 ? '--neg' : r.kind === 'level' ? '--q4' : '--pos'})"/>
<text x="${w - 2}" y="${y + 19}" text-anchor="end" class="hvl ${r.v < 0 ? 'dn' : r.kind === 'level' ? 'lv' : ''}">${esc(r.label)}</text></a>`;
    });
    el.innerHTML = s + '</svg>';
    el.style.height = h + 'px';
  };
  el._draw = draw; draw();
}
const ro = new ResizeObserver(es => es.forEach(e => e.target._draw?.()));

const ORDER = ['competition', 'revenue', 'gdp', 'volume', 'productivity', 'trade'];
function card(key, data, y) {
  const a = y - SPAN, reg = st.g ? ` in ${st.g}` : '';
  if (key === 'gdp' && !IDX.gdp_available) return `<section class="panel hl"><h2>Revenue growth vs GDP growth</h2><p class="sub">Not shown: no World Bank GDP table was found.</p></section>`;
  if (key === 'trade') {
    const top = k => { const l = rows(k, data, y).map(r => ({ ...r, kind: 'level' })).sort((p, q) => q.v - p.v); return { top: l.slice(0, 10), n: l.length }; };
    const ex = top('exports'), im = top('imports');
    const max = Math.max(1, ...ex.top.map(r => r.v), ...im.top.map(r => r.v));
    return { html: `<section class="panel hl"><h2>Imports and exports, ${y}</h2>
<p class="sub">${esc(DEF.exports.measure)}. ${esc(DEF.imports.measure)}. Countries that reported these flows in every year ${a}–${y}${esc(reg)}.</p>
<div class="hlcols"><div><h3>Top ${ex.top.length} exporters <span class="flag">${ex.n} countries</span></h3>${ex.n ? '<div class="hlfig" data-k="exports"></div>' : empty()}</div>
<div><h3>Top ${im.top.length} importers <span class="flag">${im.n} countries</span></h3>${im.n ? '<div class="hlfig" data-k="imports"></div>' : empty()}</div></div>
<p class="note">Items in ${y}. * Not every product was reported in every year: the total covers the products that were (hover for the list). Hover a bar for the five-year change.</p></section>`,
      figs: { exports: [ex.top, [0, max]], imports: [im.top, [0, max]] } };
  }
  const d = DEF[key], sp = split(rows(key, data, y)), all = [...sp.top, ...sp.bottom].map(r => r.v);
  const dom = [Math.min(0, ...all), Math.max(0, ...all)];
  const what = key === 'competition' ? (st.comp === 'change' ? `Change in the number of operators, ${a}–${y}` : `Number of operators in ${y}`) : `Change ${a}–${y}`;
  const sub = key === 'gdp'
    ? `Operating revenue growth (5.1) minus nominal GDP growth, both in national currency, ${a}–${y}, in percentage points. Above zero means revenue grew faster than the economy. ${sp.n} countries${esc(reg)} reported revenue in every year ${a}–${y}.`
    : `${esc(d.measure)}. ${what}. ${sp.n} countries${esc(reg)} reported it in every year ${a}–${y}.`;
  const extra = {
    competition: `<div class="seg" style="margin:4px 0 8px"><label>Rank by</label>${[['change', `Change since ${a}`], ['level', `Number in ${y}`]].map(([k, l]) => `<button data-comp="${k}" class="${k === st.comp ? 'on' : ''}" aria-pressed="${k === st.comp}">${l}</button>`).join('')}</div>`,
    revenue: `<p class="note" style="margin:0 0 8px">In ${st.cur}${st.cur !== 'SDR' ? ', converted from SDR with the workbook rate of each year (derived)' : ''}. The order is the same in SDR, USD and EUR; the percentages differ by the change in the exchange rate.</p>`,
    gdp: `<p class="note" style="margin:0 0 8px">Both growth rates are in each country's own currency, so the currency switch does not change this chart. Hover a bar for revenue growth and GDP growth.${sp.top.concat(sp.bottom).some(r => r.brk) ? ' † Likely UPU reporting break in revenue: hover for the note.' : ''}</p>`,
    volume: '', productivity: '',
  }[key];
  const why = key === 'competition' && !sp.n ? `<p class="note">Indicator 2.1 is reported from 2015, so the first year with five years of data is 2020.</p>` : '';
  const star = (key === 'volume' || key === 'productivity') ? ' * Not every product was reported in every year: the total covers the products that were (hover for the list).' : '';
  return { html: `<section class="panel hl"><h2>${esc(d.title)}, ${a}–${y}</h2>
<p class="sub">${sub}</p>${extra}${why}
${sp.n ? `<div class="hlcols"><div><h3>Top ${sp.top.length}: winners</h3><div class="hlfig" data-k="${key}-top"></div></div>
<div><h3>Bottom ${sp.bottom.length}: losers</h3>${sp.bottom.length ? `<div class="hlfig" data-k="${key}-bot"></div>` : empty()}</div></div>` : (why ? '' : empty())}
<p class="note">Derived from reported values.${key === 'gdp' ? ` Revenue: UPU 5.1 (SDR) × UPU 1.5 (national currency per SDR). GDP: ${esc(IDX.gdp_attribution)}.` : ''}${star}</p></section>`, figs: { [key + '-top']: [sp.top, dom], [key + '-bot']: [sp.bottom, dom] } };
}
const empty = () => '<p class="note">No country qualifies for this year and region.</p>';

function regions(data, y) {
  if (st.g) return '';
  const a = y - SPAN, ra = rateFor(META, st.cur, String(a)), rb = rateFor(META, st.cur, String(y));
  const groups = [['World (qualifying countries)', () => true], ...MAINS.map(m => [m, iso => mainOf(C[iso]?.region) === m])];
  const agg = (key, f, cols) => { let s = 0, e = 0, n = 0; for (const r of data[key] || []) if (C[r[0]] && f(r[0])) { const [p, q] = cols(r); s += p; e += q; n++; } return n ? { s, e, n } : null; };
  const cell = (x, fmt) => x ? `<td class="n">${fmt(x)}<span class="flag">${x.n}</span></td>` : '<td class="n"><span class="flag">—</span></td>';
  const g = x => { const v = growth(x.s, x.e); return v == null ? '—' : `<span class="${v < 0 ? 'dn' : 'up'}">${pctTxt(v)}</span>`; };
  const body = groups.map(([label, f]) => {
    const comp2 = agg('competition', f, r => [r[1], r[2]]);
    const rev = ra != null && rb != null ? agg('revenue', f, r => [r[1] * ra, r[2] * rb]) : null;
    const vol = agg('volume', f, r => [r[1], r[2]]);
    const pv = agg('productivity', f, r => [r[1], r[2]]), ps = agg('productivity', f, r => [r[3], r[4]]);
    const prod = pv && ps ? { s: pv.s / ps.s, e: pv.e / ps.e, n: pv.n } : null;
    const ex = agg('exports', f, r => [r[1], r[2]]), im = agg('imports', f, r => [r[1], r[2]]);
    return `<tr${label.startsWith('World') ? ' class="tot"' : ' ' + rgRow({ region: label })}><th scope="row">${esc(label)}</th>`
      + cell(comp2, x => `${sign(x.e - x.s)}${Math.abs(x.e - x.s)}`) + cell(rev, g) + cell(vol, g) + cell(prod, g)
      + cell(ex, x => comp(x.e)) + cell(im, x => comp(x.e)) + '</tr>';
  }).join('');
  return `<section class="panel hl"><h2>Regions at a glance, ${a}–${y}</h2>
<p class="sub">Totals of the countries that qualify for each chart below (the small number), so a region's figure is not an estimate for the whole region. Pick a region above to see its own winners and losers.</p>
<div class="tablewrap"><table class="dirt"><thead><tr><th>Region</th><th class="n">Operators, change</th><th class="n">Revenue (${esc(st.cur)})</th><th class="n">Volume</th><th class="n">Items per staff</th><th class="n">Exports ${y}</th><th class="n">Imports ${y}</th></tr></thead><tbody>${body}</tbody></table></div>
<p class="note">Derived. Growth compares the sum for ${a} with the sum for ${y} over the same countries; items per staff divides total items by total staff.</p></section>`;
}

function controls() {
  $('yr').innerHTML = [...IDX.years].reverse().map(y => `<option${y === st.y ? ' selected' : ''}>${y}</option>`).join('');
  const opt = (g, l) => `<option value="${esc(g)}"${g === st.g ? ' selected' : ''}>${esc(l)}</option>`;
  $('grp').innerHTML = opt('', 'All regions (global)') + MAINS.map(m => `<optgroup label="${esc(m)}">` + opt(m, `All of ${m}`) + SUBS.filter(s => mainOf(s) === m && s !== m).map(s => opt(s, subLabel(s))).join('') + '</optgroup>').join('');
  $('cur').innerHTML = '<label>Revenue in</label>' + CMP.map(k => `<button data-cur="${k}" class="${k === st.cur ? 'on' : ''}" aria-pressed="${k === st.cur}">${k}</button>`).join('');
}

async function render() {
  const y = st.y, data = await load(y);
  controls();
  history.replaceState(null, '', `#y=${y}${st.g ? '&r=' + encodeURIComponent(st.g) : ''}`);
  $('hlsub').textContent = `Winners and losers over the five years ${y - SPAN}–${y}${st.g ? ` in ${st.g}` : ', worldwide'}. Only countries that reported the figures behind a chart in each of those six years are included.`;
  const parts = ORDER.map(k => card(k, data, y));
  $('hl').innerHTML = rgLegend() + regions(data, y) + parts.map(p => typeof p === 'string' ? p : p.html).join('');
  ro.disconnect();
  const figs = Object.assign({}, ...parts.map(p => p.figs || {}));
  for (const el of $('hl').querySelectorAll('.hlfig')) { const [list, dom] = figs[el.dataset.k]; bars(el, list, dom); ro.observe(el); }
}

$('yr').addEventListener('change', e => { st.y = +e.target.value; render(); });
$('grp').addEventListener('change', e => { st.g = e.target.value; render(); });
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.cur) { st.cur = b.dataset.cur; store.set('pip-currency', st.cur); render(); }
  else if (b.dataset.comp) { st.comp = b.dataset.comp; render(); }
});
render();
