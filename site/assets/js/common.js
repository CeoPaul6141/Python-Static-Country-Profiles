// Helpers shared by the directory and map pages. Mirrors pipeline/fmt.py.
export const root = document.documentElement.dataset.root || '/';
export const get = p => fetch(root + 'data/' + p).then(r => { if (!r.ok) throw new Error(p + ' ' + r.status); return r.json(); });
export const $ = id => document.getElementById(id);
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const comp = x => { const a = Math.abs(x); return a >= 1e9 ? (x / 1e9).toFixed(2) + 'bn' : a >= 1e6 ? (x / 1e6).toFixed(2) + 'm' : a >= 1e5 ? (x / 1e3).toFixed(1) + 'k' : Number.isInteger(x) || a >= 100 ? Math.round(x).toLocaleString('en-US') : x.toFixed(2); };
export function fmt(ind, x, label = 'SDR') {
  if (x == null) return '—';
  const f = ind.display_format, u = ind.unit;
  if (u.startsWith('millions')) return comp(x * 1e6);
  if (f === 'compact-amount') return (u === 'SDR' ? label + ' ' : '') + comp(x);
  if (f === 'percent-1dp') return x.toFixed(1) + '%';
  if (f === 'decimal-2dp') return Math.abs(x) >= 100 ? Math.round(x).toLocaleString('en-US') : x.toFixed(2);
  if (f === 'decimal-3dp') return x.toFixed(3);
  if (f === 'ordinal-J+n') return 'J+' + x;
  return comp(x);
}
export const store = {
  get: k => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};
// Global comparison pages use SDR, USD or EUR; a stored local-currency choice falls back to the default.
export const CMP = ['SDR', 'USD', 'EUR'];
export const cmpCurrency = (dflt = 'USD') => { const s = store.get('pip-currency'); return CMP.includes(s) ? s : dflt; };
// USD and EUR are derived from SDR with the workbook's own rates (meta.usd_per_sdr / eur_per_sdr).
export const rateFor = (meta, cur, y) => cur === 'SDR' ? 1 : (meta[cur === 'USD' ? 'usd_per_sdr' : 'eur_per_sdr'][y] || {}).rate ?? null;
export const flagSrc = iso2 => iso2 ? `${root}assets/flags/${iso2.toLowerCase()}.svg` : '';
// Region colour coding for every table that lists countries. Colour follows the continent part of the
// workbook region ("Africa (Eastern Africa)" -> Africa); a short text code always sits beside the colour,
// so identity never rests on colour alone. Same regions as the world map's region filter.
export const REGIONS = [
  ['Africa', 'AFR'], ['Americas', 'AME'], ['Asia', 'ASI'], ['Europe', 'EUR'], ['Latin America & Caribbean', 'LAC'], ['Oceania', 'OCE'],
];
export const regionMain = c => (c?.region || '').split(' (')[0];
const rgIdx = c => REGIONS.findIndex(r => r[0] === regionMain(c));
// Inline style for a row (or any element) so CSS can draw the region bar: <tr ${rgRow(c)}>.
export const rgRow = c => { const k = rgIdx(c); return `data-rg="${k < 0 ? 'x' : k + 1}"`; };
// Small pill: coloured dot + region code, with the full workbook region on hover.
export const rgTag = c => {
  const k = rgIdx(c), code = k < 0 ? '—' : REGIONS[k][1];
  return `<span class="rgn" data-rg="${k < 0 ? 'x' : k + 1}" title="Region: ${esc(c?.region || 'not given')}"><i aria-hidden="true"></i>${code}</span>`;
};
export const rgLegend = () => '<div class="rglegend" aria-label="Region colours">' + REGIONS.map(([n, code], k) => `<span data-rg="${k + 1}"><i aria-hidden="true"></i><b>${code}</b> ${esc(n)}</span>`).join('') + '</div>';
