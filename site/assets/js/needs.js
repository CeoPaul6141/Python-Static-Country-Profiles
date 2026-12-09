// Customer needs: each country's largest source of National Post revenue (indicators 6.1-6.4),
// a year filter with play, a comparison year, and the mix over time. Shares are used as reported.
import { $, get, esc, root, flagSrc, rgRow, rgTag, rgLegend } from './common.js';

const [DIR, RM, MAP] = await Promise.all([get('countries.json'), get('revenue-mix.json'), get('map-paths.json')]);
const C = Object.fromEntries(DIR.map(c => [c.iso3, c]));
// Same names and colours as the revenue mix on the country pages.
const LINES = [['6.1', 'Letter post', '--c-net'], ['6.2', 'Parcels and logistics', '--c-vol'], ['6.3', 'Postal financial services', '--c-acc'], ['6.4', 'Other products', '--c-rev']];
const YEARS = Object.keys(RM.countries).map(Number).sort((a, b) => a - b);
const FIRST = YEARS[0], LAST = YEARS[YEARS.length - 1];
const mainOf = r => (r || '').split(' (')[0];
const REGIONS = [...new Set(DIR.map(c => mainOf(c.region)).filter(Boolean))].sort();
const CODE = { ND: 'No data (ND)', NA: 'Not applicable (NA)' };
// Change in a line's share, percentage points: five classes, centred on "about the same".
const STEPS = [-10, -2, 2, 10];
const DIV = ['color-mix(in srgb,var(--neg) 90%,var(--card))', 'color-mix(in srgb,var(--neg) 45%,var(--card))', 'color-mix(in srgb,var(--mute) 45%,var(--card))',
  'color-mix(in srgb,var(--pos) 45%,var(--card))', 'color-mix(in srgb,var(--pos) 90%,var(--card))'];
const DIVL = ['Down 10 pts or more', 'Down 2 to 10 pts', 'Within 2 pts', 'Up 2 to 10 pts', 'Up 10 pts or more'];
const cls = d => STEPS.filter(t => d >= t).length;

const p = new URLSearchParams(location.hash.slice(1));
const yr = v => YEARS.includes(+v) ? +v : null;
const st = { y: yr(p.get('y')) || LAST, view: p.get('v') === 'chg' ? 'chg' : 'dom', line: [0, 1, 2, 3].includes(+p.get('l')) && p.get('l') !== null ? +p.get('l') : 1, grp: REGIONS.includes(p.get('r')) ? p.get('r') : '' };
st.b = yr(p.get('b')) || yr(st.y - 5) || FIRST;
if (st.b === st.y) st.b = st.y === FIRST ? YEARS[1] : FIRST;

const row = (y, i) => RM.countries[y]?.[i];
const domOf = (y, i) => row(y, i)?.[4] ?? null;
const pct = x => x == null ? '—' : x.toFixed(1) + '%';
const pts = d => (d > 0 ? '+' : d < 0 ? '−' : '±') + Math.abs(d).toFixed(1) + ' pts';
const lineName = k => k == null ? 'Not known' : LINES[k][1];
const dot = k => k == null ? '<span class="dot" style="background:var(--part)"></span>' : `<span class="dot" style="background:var(${LINES[k][2]})"></span>`;
const inGrp = i => !st.grp || mainOf(C[i]?.region) === st.grp;
const delta = i => { const a = row(st.b, i)?.[st.line], b = row(st.y, i)?.[st.line]; return a != null && b != null ? b - a : null; };

function controls() {
  const opts = (sel, cur) => YEARS.map(y => `<option${y === cur ? ' selected' : ''}>${y}</option>`).join('');
  $('yr').innerHTML = opts('yr', st.y);
  $('base').innerHTML = opts('base', st.b);
  $('view').innerHTML = '<label>Show</label>' + [['dom', 'Largest source'], ['chg', 'Change in share']].map(([k, l]) => `<button data-view="${k}" class="${k === st.view ? 'on' : ''}" aria-pressed="${k === st.view}">${l}</button>`).join('');
  $('line').hidden = st.view !== 'chg';
  $('line').innerHTML = '<label>Line</label>' + LINES.map(([, l], k) => `<button data-line="${k}" class="${k === st.line ? 'on' : ''}" aria-pressed="${k === st.line}">${l}</button>`).join('');
  $('grp').innerHTML = `<option value="">All regions</option>` + REGIONS.map(r => `<option${r === st.grp ? ' selected' : ''}>${esc(r)}</option>`).join('');
}

function counts(y, filter = () => true) {
  const n = [0, 0, 0, 0]; let k = 0;
  for (const [i, r] of Object.entries(RM.countries[y] || {})) if (C[i] && filter(i) && r[4] != null) { n[r[4]]++; k++; }
  return { n, k };
}

function kpis() {
  const a = counts(st.y, inGrp), b = counts(st.b, inGrp);
  $('counts').innerHTML = LINES.map(([, l, col], k) => {
    const d = a.n[k] - b.n[k];
    return `<div><span>${dot(k)}${esc(l)}</span><strong>${a.n[k]}</strong><span>countries where it is the largest source in ${st.y}${st.grp ? ', ' + esc(st.grp) : ''}. ${b.n[k]} in ${st.b} <b class="${d > 0 ? 'up' : d < 0 ? 'dn' : 'flat'}">(${d > 0 ? '+' : d < 0 ? '−' : '±'}${Math.abs(d)})</b></span></div>`;
  }).join('') + `<p class="note">Out of ${a.k} countries with a known largest source in ${st.y} and ${b.k} in ${st.b}. The countries reporting differ between years.</p>`;
}

function drawMap() {
  const md = RM.countries[st.y] || {};
  const fill = i => {
    const r = md[i]; if (!r) return 'var(--nodata)';
    if (st.view === 'dom') return r[4] == null ? 'var(--part)' : `var(${LINES[r[4]][2]})`;
    const d = delta(i); return d == null ? 'var(--nodata)' : DIV[cls(d)];
  };
  const sw = i => st.view === 'chg' && domOf(st.y, i) != null && domOf(st.b, i) != null && domOf(st.y, i) !== domOf(st.b, i);
  $('map').innerHTML = Object.entries(MAP.paths).map(([id, d]) => `<path d="${d}" data-i="${id}" fill="${fill(id)}"${sw(id) ? ' class="sw"' : ''}/>`).join('');
  const swd = [...$('map').querySelectorAll('path.sw')]; swd.forEach(el => el.parentNode.appendChild(el));
  $('map').setAttribute('viewBox', MAP.viewBox.join(' '));
  const reported = Object.keys(md).filter(i => C[i]).length;
  if (st.view === 'dom') {
    $('mtitle').textContent = `Largest source of revenue, ${st.y}`;
    $('map').setAttribute('aria-label', `World map of each country's largest source of postal revenue, ${st.y}`);
    $('msub').textContent = `${reported} countries reported revenue shares in ${st.y}. Colour: the line of business with the largest share of the National Post's operating revenue.`;
    $('legend').innerHTML = LINES.map(([, l, col]) => `<span><i style="background:var(${col})"></i>${esc(l)}</span>`).join('') + '<span><i style="background:var(--part)"></i>Shares incomplete</span><span><i style="background:var(--nodata)"></i>Not reported</span>';
    $('mnote').textContent = 'Largest source (derived) compares the shares as reported. It is only shown where all four shares are reported, or where one share is over 50%. Shares are not rescaled, so they may not add up to exactly 100%.';
  } else {
    const l = LINES[st.line][1], both = Object.keys(md).filter(i => C[i] && delta(i) != null).length;
    $('mtitle').textContent = `${l}: change in share, ${st.b}–${st.y}`;
    $('map').setAttribute('aria-label', `World map of the change in the ${l.toLowerCase()} share of postal revenue from ${st.b} to ${st.y}`);
    $('msub').textContent = `${both} countries reported the ${l.toLowerCase()} share in both ${st.b} and ${st.y}. Change in percentage points of operating revenue.`;
    $('legend').innerHTML = DIV.map((c, k) => `<span><i style="background:${c}"></i>${DIVL[k]}</span>`).join('') + '<span><i class="swk"></i>Largest source changed</span><span><i style="background:var(--nodata)"></i>Not reported in both years</span>';
    $('mnote').textContent = 'Change in share (derived) = share in the later year minus share in the earlier year, as reported. Green and red show the direction only, not whether it is good or bad.';
  }
}

function list() {
  const ids = Object.keys(RM.countries[st.y] || {}).filter(i => C[i] && inGrp(i));
  const name = i => `<a class="cname" href="${root}countries/${esc(C[i].slug)}/">${C[i].has_flag ? `<img src="${flagSrc(C[i].iso2)}" alt="" width="20" height="15" loading="lazy">` : '<span class="noflag"></span>'}${esc(C[i].name)}</a>${rgTag(C[i])}`;
  const bar = (r, y) => r ? `<span class="mixbar" title="${y}: ${LINES.map(([, l], k) => `${l} ${pct(r[k])}`).join(', ')}">${LINES.map(([, , col], k) => r[k] ? `<i style="width:${Math.min(100, r[k])}%;background:var(${col})"></i>` : '').join('')}</span>` : '';
  let h;
  if (st.view === 'dom') {
    ids.sort((a, b) => (domOf(st.y, a) ?? 9) - (domOf(st.y, b) ?? 9) || (row(st.y, b)[domOf(st.y, b)] ?? 0) - (row(st.y, a)[domOf(st.y, a)] ?? 0) || C[a].name.localeCompare(C[b].name));
    h = `<thead><tr><th>Country</th><th>Largest, ${st.y}</th><th class="hide-s">Mix</th><th>${st.b}</th></tr></thead><tbody>` + ids.map(i => {
      const k = domOf(st.y, i), r = row(st.y, i), was = row(st.b, i) ? domOf(st.b, i) : undefined;
      const top = k != null ? ` <span class="flag">${pct(r[k])}</span>` : '';
      const wasT = was === undefined ? '<span class="flag">not reported</span>' : was === k ? '<span class="flag">same</span>' : `${dot(was)}<span class="flag">${esc(lineName(was))}</span>`;
      return `<tr data-i="${i}" ${rgRow(C[i])}><td>${name(i)}</td><td>${dot(k)}${esc(lineName(k))}${top}</td><td class="hide-s">${bar(r, st.y)}</td><td>${wasT}</td></tr>`;
    }).join('') + '</tbody>';
    $('lnote').textContent = `${ids.length} countries reported shares in ${st.y}${st.grp ? ' in ' + st.grp : ''}. Last column: the largest source in ${st.b}. Click a country to open its profile.`;
  } else {
    const withD = ids.filter(i => delta(i) != null).sort((a, b) => delta(b) - delta(a) || C[a].name.localeCompare(C[b].name));
    h = `<thead><tr><th>Country</th><th class="n">${st.b}</th><th class="n">${st.y}</th><th class="n">Change</th></tr></thead><tbody>` + withD.map(i => {
      const d = delta(i), s = domOf(st.y, i) != null && domOf(st.b, i) != null && domOf(st.y, i) !== domOf(st.b, i);
      return `<tr data-i="${i}" ${rgRow(C[i])}><td>${name(i)}${s ? `<span class="flag blk">largest now ${esc(lineName(domOf(st.y, i)).toLowerCase())}, was ${esc(lineName(domOf(st.b, i)).toLowerCase())}</span>` : ''}</td><td class="n">${pct(row(st.b, i)[st.line])}</td><td class="n">${pct(row(st.y, i)[st.line])}</td><td class="n ${d > 0 ? 'up' : d < 0 ? 'dn' : 'flat'}">${pts(d)}</td></tr>`;
    }).join('') + '</tbody>';
    $('lnote').textContent = `${LINES[st.line][1]} share of operating revenue, ${withD.length} countries that reported it in both years${st.grp ? ' in ' + st.grp : ''}, largest rise first. Change in percentage points (derived).`;
  }
  $('list').innerHTML = h;
  $('rglg').innerHTML = rgLegend();
}

// Trend charts: stacked columns per year, drawn at real pixel size.
const mixfig = $('mixfig'), cntfig = $('cntfig');
const showYr = (y, w) => { const step = w / YEARS.length < 22 ? (w / YEARS.length < 12 ? 10 : 5) : 1; return y === st.y || y === st.b || (y % step === 0 && Math.abs(y - st.y) > 1 && Math.abs(y - st.b) > 1); };
function stacked(el, data, max, fmtY, label, unit) {
  const W = el.clientWidth, H = el.clientHeight; if (!W || !H) return;
  const pl = 40, pb = 22, pt = 8, bw = (W - pl) / YEARS.length, Y = v => pt + (1 - v / max) * (H - pt - pb);
  const ticks = [0, max / 2, max];
  let s = ticks.map(t => `<line x1="${pl}" x2="${W}" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--line)"/><text x="${pl - 6}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${fmtY(t)}</text>`).join('');
  YEARS.forEach((y, k) => {
    const x0 = pl + k * bw + bw * .15, w = bw * .7, d = data[y], on = y === st.y || y === st.b;
    if (d) {
      let acc = 0;
      d.v.forEach((v, j) => { if (!v) return; s += `<rect x="${x0}" y="${Y(acc + v)}" width="${w}" height="${Y(acc) - Y(acc + v)}" fill="var(${LINES[j][2]})" opacity="${on ? 1 : .55}"/>`; acc += v; });
      s += `<rect x="${pl + k * bw}" y="${pt}" width="${bw}" height="${H - pt - pb}" fill="transparent" data-y="${y}"><title>${y}: ${LINES.map(([, l], j) => `${l} ${unit(d.v[j])}`).join(', ')} (${d.n} countries)</title></rect>`;
    }
    if (showYr(y, W - pl)) s += `<text x="${k === YEARS.length - 1 ? x0 + w : x0 + w / 2}" y="${H - 5}" text-anchor="${k === YEARS.length - 1 ? 'end' : 'middle'}" font-size="11" fill="${on ? 'var(--ink)' : 'var(--mute)'}" font-weight="${on ? 600 : 400}">'${String(y).slice(2)}</text>`;
  });
  el.innerHTML = `<svg role="img" aria-label="${esc(label)}">${s}</svg>`;
}
function trends() {
  const g = st.grp || 'World', mix = RM.groups[g] || {};
  const mixD = Object.fromEntries(YEARS.filter(y => mix[y]).map(y => [y, { v: mix[y].shares, n: mix[y].n }]));
  stacked(mixfig, mixD, 100, t => t + '%', `Revenue mix of the average country, ${g}, ${FIRST}–${LAST}`, pct);
  const cD = {}; let mx = 1;
  for (const y of YEARS) { const c = counts(y, inGrp); if (c.k) { cD[y] = { v: c.n, n: c.k }; mx = Math.max(mx, c.k); } }
  const nice = Math.ceil(mx / 10) * 10;
  stacked(cntfig, cD, nice, t => String(Math.round(t)), `Countries by largest revenue source, ${g}`, x => String(x));
  $('tsub').textContent = `${st.grp || 'All regions'}, ${FIRST}–${LAST}. The selected years (${st.b} and ${st.y}) are in full colour. Click a column to select its year.`;
  $('tlegend').innerHTML = LINES.map(([, l, col]) => `<span><i style="background:var(${col})"></i>${esc(l)}</span>`).join('');
}
new ResizeObserver(trends).observe(mixfig);

function render() {
  history.replaceState(null, '', `#y=${st.y}&b=${st.b}&v=${st.view}${st.view === 'chg' ? '&l=' + st.line : ''}${st.grp ? '&r=' + encodeURIComponent(st.grp) : ''}`);
  controls(); kpis(); drawMap(); list(); trends();
}

// Play: step through every year from the first, keeping the comparison year.
let timer = null;
function stop() { clearInterval(timer); timer = null; $('play').textContent = '▶ Play'; $('play').setAttribute('aria-pressed', 'false'); }
$('play').addEventListener('click', () => {
  if (timer) return stop();
  if (st.y === LAST) st.y = FIRST;
  $('play').textContent = '❚❚ Pause'; $('play').setAttribute('aria-pressed', 'true');
  render();
  timer = setInterval(() => { const i = YEARS.indexOf(st.y); if (i >= YEARS.length - 1) return stop(); st.y = YEARS[i + 1]; render(); }, 900);
});

const tip = $('tip');
$('map').addEventListener('mousemove', e => {
  const el = e.target.closest('path'); if (!el) { tip.style.display = 'none'; return; }
  const i = el.dataset.i, r = row(st.y, i), code = RM.status?.[st.y]?.[i];
  let h = `<b>${esc(C[i]?.name || i)}</b>, ${st.y}<br>`;
  if (!r) h += code ? CODE[code] : 'Not reported';
  else if (st.view === 'dom') h += `Largest: ${esc(lineName(r[4]))}<br>` + LINES.map(([, l], k) => `${l}: ${pct(r[k])}`).join('<br>');
  else { const b = row(st.b, i), d = delta(i); h += `${LINES[st.line][1]}: ${pct(b?.[st.line])} in ${st.b} → ${pct(r[st.line])}` + (d != null ? `<br>Change: ${pts(d)}` : ''); }
  tip.innerHTML = h; tip.style.display = 'block'; tip.style.left = Math.min(e.clientX + 14, innerWidth - 270) + 'px'; tip.style.top = e.clientY + 14 + 'px';
});
$('map').addEventListener('mouseleave', () => { tip.style.display = 'none'; });
$('map').addEventListener('click', e => { const i = e.target.closest('path')?.dataset.i; if (C[i]) location.href = `${root}countries/${C[i].slug}/`; });
for (const f of [mixfig, cntfig]) f.addEventListener('click', e => { const y = +e.target.closest('rect[data-y]')?.dataset.y; if (y && y !== st.b) { stop(); st.y = y; render(); } });
$('yr').addEventListener('change', e => { stop(); st.y = +e.target.value; if (st.b === st.y) st.b = YEARS.find(y => y !== st.y); render(); });
$('base').addEventListener('change', e => { st.b = +e.target.value; if (st.b === st.y) st.y = YEARS.find(y => y !== st.b); render(); });
$('grp').addEventListener('change', e => { st.grp = e.target.value; render(); });
document.addEventListener('click', e => {
  const v = e.target.closest('button[data-view]'), l = e.target.closest('button[data-line]');
  if (v) { st.view = v.dataset.view; render(); }
  if (l) { st.line = +l.dataset.line; render(); }
});
render();
