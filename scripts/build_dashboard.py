"""Build the interactive web dashboard (docs/index.html) from the dbt warehouse.

The page is self-contained (no external files) and mirrors the Tableau dashboard, so the work can be
reviewed in any browser and published on GitHub Pages.

    python scripts/build_dashboard.py
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import duckdb

AUTHOR = "Nathan Tibebe"
REPO = "Nathan-TI/marketplace-performance-analytics"
LINKEDIN = "https://www.linkedin.com/in/nathan-tibebe-30026a19a/"


def q(con, sql):
    df = con.sql(sql).df()
    return json.loads(df.to_json(orient="records", date_format="iso"))


def collect(con) -> dict:
    d = {}
    d["state_cube"] = q(con, """
        select strftime(purchase_month, '%Y-%m') m, customer_state s, any_value(customer_region) r,
               count(*) o, round(sum(gmv), 2) g, round(sum(freight), 2) f,
               sum(is_canceled::int) cx, sum(is_delivered::int) dl, sum(coalesce(is_late, false)::int) lt,
               round(sum(delivery_days), 1) dds, count(delivery_days) ddn,
               round(sum(promised_days), 1) pds, count(promised_days) pdn,
               sum(review_score) rs, count(review_score) rn, sum(coalesce(is_low_review, false)::int) lo,
               sum(coalesce(is_five_star, false)::int) fv, sum((customer_order_number > 1)::int) rp,
               sum(coalesce(seller_dispatch_late, false)::int) sdl, count(seller_dispatch_late) sdn
        from fct_orders where in_analysis_period group by 1, 2 order by 1, 2""")
    d["cat_cube"] = q(con, """
        select strftime(purchase_month, '%Y-%m') m, customer_region r, category c,
               count(*) i, count(distinct order_id) o, round(sum(price), 2) g,
               sum(review_score) rs, count(review_score) rn, sum(coalesce(is_late, false)::int) lt, sum(is_delivered::int) dl
        from fct_order_items where in_analysis_period group by 1, 2, 3""")
    d["bucket_cube"] = q(con, """
        select strftime(purchase_month, '%Y-%m') m, customer_region r, delivery_bucket b,
               count(*) o, sum(review_score) rs, count(review_score) rn, sum(coalesce(is_low_review, false)::int) lo
        from fct_orders where in_analysis_period group by 1, 2, 3""")
    d["sellers"] = q(con, """
        select seller_id id, state, region, tier, status, orders, round(gmv, 2) gmv, round(avg_review, 2) rev,
               round(late_rate, 4) late, round(dispatch_late_rate, 4) disp, round(cancel_rate, 4) cx
        from mart_seller_scorecard order by gmv desc""")
    d["cohort"] = q(con, """
        select strftime(cohort_month, '%Y-%m') c, months_since k, cohort_size n, round(retention_rate, 5) v
        from mart_cohort_retention where months_since between 0 and 12""")
    d["dq"] = q(con, "select * from mart_data_quality")
    d["totals"] = q(con, """
        select count(*) orders, round(sum(gmv)) gmv, count(distinct customer_unique_id) customers,
               (select count(*) from fct_order_items where in_analysis_period) items,
               (select count(*) from dim_sellers) sellers,
               (select count(distinct category) from dim_products) categories
        from fct_orders where in_analysis_period""")[0]
    raw = Path("data/raw")
    d["raw_rows"] = sum(sum(1 for _ in open(f, encoding="utf-8")) - 1 for f in raw.glob("*.csv"))
    d["seller_counts"] = {r["status"]: r["n"] for r in q(con, "select status, count(*) n from mart_seller_scorecard group by 1")}
    d["repeat_customer_rate"] = float(con.sql("select avg((orders > 1)::int) from dim_customers").fetchall()[0][0])
    d["yoy"] = float(con.sql("""select sum(gmv) filter (where purchase_date between '2018-01-01' and '2018-08-31')
        / sum(gmv) filter (where purchase_date between '2017-01-01' and '2017-08-31') - 1 from fct_orders""").fetchall()[0][0])
    return d


CSS = r"""
.viz-root{color-scheme:light;--surface-0:#f4f3ef;--surface-1:#fcfcfb;--surface-2:#f0efec;--text-primary:#0b0b0b;--text-secondary:#52514e;
--text-muted:#7a7974;--rule:#e2e1dc;--c1:#2a78d6;--c2:#eb6834;--c3:#1baf7a;--c4:#eda100;--c5:#e87ba4;--c7:#6250d6;--neutral:#c9c8c1;
--accent:#2a78d6;--good:#0ca30c;--warn:#fab219;--crit:#d03b3b;--na:#b5b4ad}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-0:#121211;--surface-1:#1a1a19;
--surface-2:#242422;--text-primary:#f0efec;--text-secondary:#c3c2b7;--text-muted:#8f8e86;--rule:#2e2e2b;--c1:#3987e5;--c2:#d95926;--c3:#199e70;
--c4:#c98500;--c5:#d55181;--c7:#9085e9;--neutral:#4a4a46;--accent:#3987e5;--na:#5c5b57}}
*{box-sizing:border-box}body{margin:0}
.viz-root{background:var(--surface-0);color:var(--text-primary);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;min-height:100vh}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px 90px}a{color:var(--accent)}
.strip{background:#0b0b0b;color:#f0efec;font-size:13px}.strip .in{max-width:1180px;margin:0 auto;padding:7px 20px;display:flex;gap:16px;flex-wrap:wrap}
.strip a{color:#f0efec;opacity:.9}
.hero{margin:20px 0 0;border-radius:18px;padding:26px 28px 22px;border:1px solid var(--rule);
background:radial-gradient(120% 140% at 0% 0%,color-mix(in srgb,var(--c1) 20%,transparent),transparent 55%),
radial-gradient(120% 140% at 100% 0%,color-mix(in srgb,var(--c2) 16%,transparent),transparent 55%),var(--surface-1)}
.hero h1{font-size:30px;line-height:1.15;margin:0 0 8px;letter-spacing:-.015em}.hero p{margin:0;color:var(--text-secondary);max-width:820px;font-size:15.5px}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;align-items:center}
.chip{font-size:12.5px;border:1px solid var(--rule);background:var(--surface-1);border-radius:999px;padding:3px 10px;color:var(--text-secondary)}
.btn{font:inherit;font-size:13.5px;border:1px solid var(--rule);background:var(--surface-1);color:var(--text-primary);padding:7px 13px;border-radius:9px;
cursor:pointer;white-space:nowrap;display:inline-flex;gap:6px;align-items:center;text-decoration:none}.btn:hover{background:var(--surface-2)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.bar{position:sticky;top:0;z-index:20;margin:16px -20px 0;padding:10px 20px;background:color-mix(in srgb,var(--surface-0) 92%,transparent);
backdrop-filter:blur(8px);border-bottom:1px solid var(--rule)}
.tabs{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;align-items:center}
.tab{font:inherit;font-size:14px;border:1px solid transparent;background:transparent;color:var(--text-secondary);padding:8px 14px;border-radius:999px;cursor:pointer;
white-space:nowrap;display:inline-flex;gap:7px;align-items:center}.tab .d{width:9px;height:9px;border-radius:50%;background:var(--tc)}
.tab:hover{background:var(--surface-2);color:var(--text-primary)}
.tab[aria-selected=true]{background:var(--surface-1);border-color:var(--rule);color:var(--text-primary);font-weight:600;box-shadow:inset 0 -3px 0 var(--tc)}
.filters{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:10px;font-size:13.5px;color:var(--text-secondary)}
.filters select{font:inherit;font-size:13.5px;color:var(--text-primary);background:var(--surface-1);border:1px solid var(--rule);border-radius:8px;padding:5px 8px}
.filters .sp{flex:1}.fnote{font-size:12.5px;color:var(--text-muted)}
.panel{display:none;animation:fade .18s ease}.panel.on{display:block}@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.ph{margin:22px 0 6px}.ph h2{font-size:22px;margin:0}.ph p{margin:3px 0 0;color:var(--text-secondary)}.who{font-size:12.5px;color:var(--text-muted)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin:14px 0}
.tile{background:var(--surface-1);border:1px solid var(--rule);border-radius:14px;padding:13px 15px 13px 18px;position:relative;overflow:hidden}
.tile::before{content:"";position:absolute;inset:0 auto 0 0;width:5px;background:var(--tc)}
.t-label{font-size:12.5px;color:var(--text-secondary)}.t-value{font-size:27px;font-weight:700;margin:2px 0;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.t-sub{font-size:12.5px;color:var(--text-muted)}.up{color:var(--good)}.down{color:var(--crit)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:860px){.grid2{grid-template-columns:1fr}}
.card{background:var(--surface-1);border:1px solid var(--rule);border-radius:16px;padding:18px 20px 16px;margin:0 0 14px}
.card h3{font-size:16px;margin:0 0 3px}.lede{color:var(--text-secondary);margin:0 0 10px;font-size:13.5px}
details.howto{margin:-4px 0 10px;font-size:13px;color:var(--text-secondary)}details.howto summary{cursor:pointer;color:var(--accent);width:max-content}
details.howto p{margin:6px 0 0;padding:9px 11px;border-radius:9px;background:var(--surface-2)}
svg{width:100%;height:auto;display:block;overflow:visible}svg text{font:11.5px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.ax{fill:var(--text-secondary)}.val{fill:var(--text-primary);font-variant-numeric:tabular-nums}.grid{stroke:var(--rule)}
.ref{stroke:var(--text-secondary);stroke-dasharray:4 3;stroke-width:1.3}.hit:hover>.mk{opacity:.8}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12.5px;color:var(--text-secondary);margin-bottom:8px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.tbl{overflow:auto;max-height:420px}table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th{text-align:left;color:var(--text-secondary);font-weight:600;border-bottom:1px solid var(--rule);padding:6px 8px;white-space:nowrap;position:sticky;top:0;background:var(--surface-1)}
th.sort{cursor:pointer}th.sort::after{content:" ↕";color:var(--text-muted);font-weight:400}th.asc::after{content:" ↑"}th.desc::after{content:" ↓"}
td{border-bottom:1px solid var(--rule);padding:6px 8px;white-space:nowrap}.num{text-align:right}
.badge{display:inline-flex;gap:5px;align-items:center;font-size:12px;border-radius:999px;padding:1px 8px;border:1px solid var(--rule)}.badge i{width:8px;height:8px;border-radius:50%}
.toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:8px;font-size:13px;color:var(--text-secondary)}.toolbar .sp{flex:1}
.toolbar select{font:inherit;font-size:13px;background:var(--surface-0);color:var(--text-primary);border:1px solid var(--rule);border-radius:8px;padding:4px 7px}
.actions{display:grid;gap:9px;counter-reset:a}
.action{border:1px solid var(--rule);border-radius:13px;padding:12px 14px 12px 56px;position:relative;background:linear-gradient(90deg,color-mix(in srgb,var(--ac) 9%,transparent),transparent 40%)}
.action::before{counter-increment:a;content:counter(a);position:absolute;left:14px;top:12px;width:30px;height:30px;border-radius:9px;background:var(--ac);color:#fff;font-weight:700;display:grid;place-items:center}
.action b{display:block;font-size:14.5px}.action p{margin:2px 0 5px;color:var(--text-secondary);font-size:13.5px}
.tags{font-size:12px;color:var(--text-muted)}.tag{border:1px solid var(--rule);border-radius:999px;padding:1px 8px;margin-right:6px;background:var(--surface-1)}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.step{border:1px solid var(--rule);border-top:4px solid var(--sc);border-radius:12px;padding:11px 13px;font-size:13px;color:var(--text-secondary)}
.step b{display:block;color:var(--text-primary);font-size:14px;margin-bottom:3px}
.stack{display:flex;gap:8px;flex-wrap:wrap}.stack span{border-radius:999px;padding:3px 11px;font-size:13px;font-weight:500;background:color-mix(in srgb,var(--sc) 14%,transparent);border:1px solid color-mix(in srgb,var(--sc) 35%,transparent)}
code{background:var(--surface-2);padding:1px 6px;border-radius:5px;font-size:12.5px}
#tip{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);font-size:12.5px;padding:6px 9px;border-radius:7px;opacity:0;z-index:60;max-width:300px;white-space:pre-line}
.fab{position:fixed;right:18px;bottom:18px;z-index:30;width:50px;height:50px;border-radius:50%;border:none;background:var(--accent);color:#fff;font-size:21px;font-weight:700;cursor:pointer;box-shadow:0 6px 18px rgba(0,0,0,.2)}
.drawer{position:fixed;inset:0 0 0 auto;width:min(430px,100%);background:var(--surface-1);border-left:1px solid var(--rule);z-index:50;transform:translateX(100%);transition:transform .2s;overflow-y:auto;padding:20px 22px}
.drawer.open{transform:none}.scrim{position:fixed;inset:0;background:rgba(0,0,0,.28);z-index:45;display:none}.scrim.open{display:block}
.drawer h3{margin:0 0 6px}.drawer h4{margin:16px 0 6px}.drawer ul{padding-left:18px;font-size:13.5px;color:var(--text-secondary)}
.drawer dl{font-size:13.5px;margin:0}.drawer dt{font-weight:600;margin-top:8px}.drawer dd{margin:2px 0 0;color:var(--text-secondary)}.x{float:right}
.tour-on{outline:3px solid var(--accent);outline-offset:4px;border-radius:16px}
#tourBox{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:55;width:min(540px,calc(100% - 32px));background:var(--text-primary);color:var(--surface-1);border-radius:14px;padding:14px 16px;display:none}
#tourBox p{margin:0 0 10px}#tourBox .row{display:flex;justify-content:space-between;align-items:center;gap:8px}
#tourBox .btn{background:transparent;color:var(--surface-1);border-color:color-mix(in srgb,var(--surface-1) 40%,transparent)}
footer{color:var(--text-muted);font-size:13px;margin-top:26px;text-align:center}
@media print{.bar,.fab,.strip,.drawer,.scrim,#tourBox{display:none!important}.panel{display:block!important}}
"""

JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const css = v => getComputedStyle($('.viz-root')).getPropertyValue(v).trim();
const nf = (n, d = 0) => Number(n).toLocaleString('en-US', {maximumFractionDigits: d, minimumFractionDigits: d});
const brl = n => n >= 1e6 ? 'R$' + nf(n / 1e6, 2) + 'M' : n >= 1e3 ? 'R$' + nf(n / 1e3, 1) + 'K' : 'R$' + nf(n, 0);
const pct = (v, d = 1) => v == null || isNaN(v) ? '–' : nf(100 * v, d) + '%';
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const MONTHS = [...new Set(D.state_cube.map(r => r.m))].sort();
const mlabel = m => new Date(m + '-01T00:00:00').toLocaleDateString('en-GB', {month: 'short', year: '2-digit'});
const REGIONS = ['Southeast', 'South', 'Centre-West', 'Northeast', 'North'];
const BUCKETS = ['1. 7+ days early', '2. On time', '3. 1-3 days late', '4. 4-7 days late', '5. 8+ days late', 'Not delivered'];
const STATUS = {'Performing well': '--good', 'Watch: low ratings': '--warn', 'Watch: late deliveries': '--warn',
  'At risk: late deliveries and low ratings': '--crit', 'Too few orders to assess': '--na'};

// ---------- filters
const F = {from: MONTHS[0], to: MONTHS.at(-1), region: ''};
function initFilters() {
  const opts = MONTHS.map(m => `<option value="${m}">${mlabel(m)}</option>`).join('');
  $('#fFrom').innerHTML = opts; $('#fTo').innerHTML = opts; $('#fFrom').value = F.from; $('#fTo').value = F.to;
  $('#fRegion').innerHTML = '<option value="">All regions</option>' + REGIONS.map(r => `<option>${r}</option>`).join('');
  $('#fFrom').onchange = e => { F.from = e.target.value; if (F.from > F.to) { F.to = F.from; $('#fTo').value = F.to; } render(); };
  $('#fTo').onchange = e => { F.to = e.target.value; if (F.to < F.from) { F.from = F.to; $('#fFrom').value = F.from; } render(); };
  $('#fRegion').onchange = e => { F.region = e.target.value; render(); };
  $('#fReset').onclick = () => { F.from = MONTHS[0]; F.to = MONTHS.at(-1); F.region = ''; $('#fFrom').value = F.from; $('#fTo').value = F.to; $('#fRegion').value = ''; render(); };
}
const inF = r => r.m >= F.from && r.m <= F.to && (!F.region || r.r === F.region);
function sum(rows, keys) { const o = {}; keys.forEach(k => o[k] = 0); rows.forEach(r => keys.forEach(k => o[k] += r[k] || 0)); return o; }
const SK = ['o', 'g', 'f', 'cx', 'dl', 'lt', 'dds', 'ddn', 'pds', 'pdn', 'rs', 'rn', 'lo', 'fv', 'rp', 'sdl', 'sdn'];
function metrics(t) {
  return {orders: t.o, gmv: t.g, aov: t.o ? t.g / t.o : 0, ontime: t.dl ? 1 - t.lt / t.dl : null, late: t.lt, dd: t.ddn ? t.dds / t.ddn : null,
    pd: t.pdn ? t.pds / t.pdn : null, rev: t.rn ? t.rs / t.rn : null, low: t.rn ? t.lo / t.rn : null, five: t.rn ? t.fv / t.rn : null,
    repeat: t.o ? t.rp / t.o : null, freight: t.g ? t.f / t.g : null, cancel: t.o ? t.cx / t.o : null, disp: t.sdn ? t.sdl / t.sdn : null};
}
function prevWindow() {
  const i0 = MONTHS.indexOf(F.from), i1 = MONTHS.indexOf(F.to), n = i1 - i0 + 1;
  if (i0 - n < 0) return null;
  return [MONTHS[i0 - n], MONTHS[i0 - 1]];
}

// ---------- tooltip
const tip = $('#tip');
function bindTips(root) {
  root.querySelectorAll('.hit').forEach(g => {
    g.addEventListener('mousemove', e => { tip.textContent = g.dataset.tip; tip.style.opacity = 1;
      tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; });
    g.addEventListener('mouseleave', () => tip.style.opacity = 0);
  });
}

// ---------- chart helpers (SVG)
function colPath(x, base, w, h, r = 3) { if (h <= 0) return ''; r = Math.min(r, w / 2, h);
  return `M${x},${base} v-${h - r} a${r},${r} 0 0 1 ${r},-${r} h${w - 2 * r} a${r},${r} 0 0 1 ${r},${r} v${h - r} z`; }
function barPath(x, y, w, h, r = 4) { w = Math.max(w, 2); r = Math.min(r, w / 2, h / 2);
  return `M${x},${y} h${w - r} a${r},${r} 0 0 1 ${r},${r} v${h - 2 * r} a${r},${r} 0 0 1 -${r},${r} h-${w - r} z`; }
function niceMax(v) { if (v <= 0) return 1; const p = Math.pow(10, Math.floor(Math.log10(v))); const n = v / p; return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p; }

function columns(el, pts, o) {
  const W = 560, H = 230, L = 52, B = 26, T = 10, pw = W - L - 8, ph = H - B - T;
  const mx = niceMax(Math.max(...pts.map(p => p.y), 0)), bw = pw / pts.length;
  let s = '';
  [0, mx / 2, mx].forEach(v => { const y = T + ph * (1 - v / mx);
    s += `<line x1="${L}" x2="${W - 8}" y1="${y}" y2="${y}" class="grid"/><text x="${L - 6}" y="${y + 4}" text-anchor="end" class="ax">${o.fmt(v)}</text>`; });
  pts.forEach((p, i) => { const x = L + i * bw, h = ph * p.y / mx;
    s += `<g class="hit" data-tip="${esc(p.tip)}"><rect x="${x}" y="${T}" width="${bw}" height="${ph}" fill="transparent"/>
      <path class="mk" d="${colPath(x + 1.5, T + ph, Math.max(bw - 3, 1), h)}" fill="${p.color || css(o.color || '--c1')}"/></g>`;
    if (i % Math.ceil(pts.length / 8) === 0) s += `<text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle" class="ax">${p.label}</text>`; });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria)}">${s}</svg>`; bindTips(el);
}

function lines(el, series, labels, o) {
  const W = 560, H = 230, L = 52, B = 26, T = 12, R = o.R || 16, pw = W - L - R, ph = H - B - T;
  const vals = series.flatMap(s => s.pts.filter(v => v != null)).concat(o.target != null ? [o.target] : []);
  let lo = o.min != null ? o.min : Math.min(...vals), hi = o.max != null ? o.max : Math.max(...vals);
  if (o.pad) { const d = (hi - lo) || 1; lo -= d * .15; hi += d * .15; }
  const n = labels.length, x = i => L + (n === 1 ? pw / 2 : pw * i / (n - 1)), y = v => T + ph * (1 - (v - lo) / ((hi - lo) || 1));
  let s = '';
  [lo, (lo + hi) / 2, hi].forEach(v => s += `<line x1="${L}" x2="${L + pw}" y1="${y(v)}" y2="${y(v)}" class="grid"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" class="ax">${o.fmt(v)}</text>`);
  if (o.target != null) s += `<line x1="${L}" x2="${L + pw}" y1="${y(o.target)}" y2="${y(o.target)}" class="ref"/><text x="${L + 4}" y="${y(o.target) + 13}" class="ax">${o.targetLabel}</text>`;
  series.forEach(se => {
    const pts = se.pts.map((v, i) => v == null ? null : [x(i), y(v)]).filter(Boolean);
    if (se.area && pts.length) s += `<path d="M${pts[0][0]},${T + ph} ${pts.map(p => 'L' + p.join(',')).join(' ')} L${pts.at(-1)[0]},${T + ph} Z" fill="${css(se.color)}" opacity=".12"/>`;
    s += `<polyline points="${pts.map(p => p.join(',')).join(' ')}" fill="none" stroke="${css(se.color)}" stroke-width="2.5" stroke-linejoin="round"/>`;
    se.pts.forEach((v, i) => { if (v == null) return;
      s += `<g class="hit" data-tip="${esc(labels[i] + ': ' + (se.name ? se.name + ' ' : '') + o.fmt(v))}"><rect x="${x(i) - pw / n / 2}" y="${T}" width="${pw / n}" height="${ph}" fill="transparent"/>
        <circle class="mk" cx="${x(i)}" cy="${y(v)}" r="${n > 14 ? 3 : 4}" fill="${css(se.color)}" stroke="${css('--surface-1')}" stroke-width="1.5"/></g>`; });
    if (o.labelEnd && se.name && pts.length) s += `<text x="${pts.at(-1)[0] + 6}" y="${pts.at(-1)[1] + 4}" class="val">${se.name}</text>`;
  });
  labels.forEach((l, i) => { if (i % Math.ceil(n / 8) === 0) s += `<text x="${x(i)}" y="${H - 8}" text-anchor="middle" class="ax">${l}</text>`; });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria)}">${s}</svg>`; bindTips(el);
}

function hbars(el, rows, o) {
  const W = 560, LW = o.LW || 170, R = 70, bh = o.bh || 15, gap = 8, pw = W - LW - R;
  const mx = o.max || Math.max(...rows.map(r => r.v), 0) || 1; let y = 2, s = '';
  rows.forEach(r => { const w = pw * Math.max(r.v, 0) / mx;
    s += `<g class="hit" data-tip="${esc(r.tip || r.label + ': ' + o.fmt(r.v))}"><rect x="0" y="${y - 4}" width="${W}" height="${bh + 8}" fill="transparent"/>
      <text x="${LW - 10}" y="${y + bh - 3}" text-anchor="end" class="ax">${esc(r.label)}</text>
      <path class="mk" d="${barPath(LW, y, w, bh)}" fill="${r.color || css('--c1')}"/>
      <text x="${LW + Math.max(w, 2) + 6}" y="${y + bh - 3}" class="val">${o.fmt(r.v)}</text></g>`; y += bh + gap; });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${y}" role="img" aria-label="${esc(o.aria)}">${s}</svg>`; bindTips(el);
}

function hex2rgb(h) { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
function mix(a, b, t) { const A = hex2rgb(a), B = hex2rgb(b); return 'rgb(' + A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',') + ')'; }

// Tile grid map of Brazil's 27 states (approximate geography)
const TILES = {RR: [2, 0], AP: [4, 0], AM: [1, 1], PA: [3, 1], MA: [5, 1], CE: [6, 1], RN: [7, 1], AC: [0, 2], RO: [1, 2], MT: [2, 2],
  TO: [4, 2], PI: [5, 2], PE: [6, 2], PB: [7, 2], GO: [3, 3], DF: [4, 3], BA: [5, 3], SE: [6, 3], AL: [7, 3], MS: [2, 4], MG: [4, 4],
  ES: [5, 4], SP: [3, 5], RJ: [4, 5], PR: [3, 6], SC: [3, 7], RS: [3, 8]};
function tileMap(el, vals, o) {
  const S = 46, G = 4, W = 8 * (S + G), H = 9 * (S + G);
  const v = Object.values(vals).filter(x => x != null), lo = Math.min(...v), hi = Math.max(...v);
  let s = '';
  Object.entries(TILES).forEach(([st, [c, r]]) => {
    const val = vals[st], x = c * (S + G), y = r * (S + G); let fill = css('--surface-2');
    if (val != null) {
      if (o.diverging) { const mid = o.mid, t = val < mid ? -Math.min(1, (mid - val) / ((mid - lo) || 1)) : Math.min(1, (val - mid) / ((hi - mid) || 1));
        fill = t < 0 ? mix(css('--neutral'), css('--c2'), -t) : mix(css('--neutral'), css('--c1'), t); }
      else fill = mix(css('--surface-2'), css('--c1'), 0.12 + 0.88 * ((val - lo) / ((hi - lo) || 1)));
    }
    const rgb = (fill.match(/\d+/g) || [255, 255, 255]).map(Number);
    const dark = val != null && (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) < 140;
    s += `<g class="hit" data-tip="${esc(st + ': ' + (val == null ? 'no orders' : o.fmt(val)) + (o.extra && val != null ? '\n' + o.extra(st) : ''))}">
      <rect class="mk" x="${x}" y="${y}" width="${S}" height="${S}" rx="7" fill="${fill}"/>
      <text x="${x + S / 2}" y="${y + 19}" text-anchor="middle" style="font-weight:600;fill:${dark ? '#fff' : 'var(--text-primary)'}">${st}</text>
      <text x="${x + S / 2}" y="${y + 34}" text-anchor="middle" style="font-size:10px;fill:${dark ? '#fff' : 'var(--text-secondary)'}">${val == null ? '–' : o.short(val)}</text></g>`;
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="max-width:420px;margin:0 auto" role="img" aria-label="${esc(o.aria)}">${s}</svg>`
    + `<div class="legend" style="justify-content:center;margin-top:8px">${o.legend}</div>`; bindTips(el);
}

function scatter(el, pts, o) {
  const W = 560, H = 300, L = 46, B = 34, T = 10, R = 14, pw = W - L - R, ph = H - B - T;
  const xm = Math.max(0.4, ...pts.map(p => p.x)), y0 = 1, y1 = 5, gm = Math.max(...pts.map(p => p.g));
  const X = v => L + pw * v / xm, Y = v => T + ph * (1 - (v - y0) / (y1 - y0));
  let s = '';
  [0, xm / 2, xm].forEach(v => s += `<line x1="${X(v)}" x2="${X(v)}" y1="${T}" y2="${T + ph}" class="grid"/><text x="${X(v)}" y="${T + ph + 15}" text-anchor="middle" class="ax">${pct(v, 0)}</text>`);
  [1, 2, 3, 4, 5].forEach(v => s += `<line x1="${L}" x2="${L + pw}" y1="${Y(v)}" y2="${Y(v)}" class="grid"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end" class="ax">${v}</text>`);
  s += `<line x1="${X(.15)}" x2="${X(.15)}" y1="${T}" y2="${T + ph}" class="ref"/><line x1="${L}" x2="${L + pw}" y1="${Y(3.8)}" y2="${Y(3.8)}" class="ref"/>`;
  s += `<text x="${L + pw / 2}" y="${H - 2}" text-anchor="middle" class="ax">Late delivery rate →</text><text transform="translate(11 ${T + ph / 2}) rotate(-90)" text-anchor="middle" class="ax">Average rating →</text>`;
  pts.sort((a, b) => b.g - a.g).forEach(p => {
    const r = 3 + 9 * Math.sqrt(p.g / gm);
    s += `<g class="hit" data-tip="${esc(p.tip)}"><circle class="mk" cx="${X(p.x)}" cy="${Y(p.y)}" r="${r}" fill="${css(p.c)}" fill-opacity=".75" stroke="${css('--surface-1')}" stroke-width="1"/></g>`; });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria)}">${s}</svg>`; bindTips(el);
}

function heatmap(el, rows) {
  const cohorts = [...new Set(rows.map(r => r.c))].sort(), ks = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
  const cell = 36, L = 64, T = 22, W = L + ks.length * cell, H = T + cohorts.length * 20 + 4;
  const mx = Math.max(...rows.filter(r => r.k > 0).map(r => r.v)); let s = '';
  ks.forEach((k, i) => s += `<text x="${L + i * cell + cell / 2}" y="14" text-anchor="middle" class="ax">+${k}</text>`);
  cohorts.forEach((c, j) => {
    const y = T + j * 20; s += `<text x="${L - 6}" y="${y + 14}" text-anchor="end" class="ax">${mlabel(c)}</text>`;
    ks.forEach((k, i) => { const r = rows.find(x => x.c === c && x.k === k); if (!r) return;
      s += `<g class="hit" data-tip="${esc(mlabel(c) + ' cohort (' + nf(r.n) + ' customers): ' + pct(r.v, 2) + ' ordered again ' + k + ' month(s) later')}">
        <rect class="mk" x="${L + i * cell + 1}" y="${y + 1}" width="${cell - 2}" height="18" rx="3" fill="${mix(css('--surface-2'), css('--c1'), Math.min(1, r.v / mx))}"/></g>`; });
  });
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W * 1.35}px" role="img" aria-label="Customer retention by cohort">${s}</svg>`
    + `<div class="legend" style="margin-top:8px"><span class="lg"><i style="background:${mix(css('--surface-2'), css('--c1'), .1)}"></i>Fewer returning customers</span><span class="lg"><i style="background:${css('--c1')}"></i>More returning customers (max ${pct(mx, 2)})</span></div>`; bindTips(el);
}

// ---------- sortable table
function table(el, rows, cols, file) {
  let key = null, dir = -1, view = rows;
  const draw = () => {
    view = key ? [...rows].sort((a, b) => (a[key] > b[key] ? 1 : a[key] < b[key] ? -1 : 0) * dir) : rows;
    el.querySelector('tbody').innerHTML = view.slice(0, 500).map(r => '<tr>' + cols.map(c => `<td class="${c.num ? 'num' : ''}">${c.f ? c.f(r[c.k], r) : esc(r[c.k] ?? '')}</td>`).join('') + '</tr>').join('')
      || `<tr><td colspan="${cols.length}">No records match the current filters.</td></tr>`; };
  el.querySelector('thead').innerHTML = '<tr>' + cols.map(c => `<th class="sort ${c.num ? 'num' : ''}" data-k="${c.k}" tabindex="0">${c.label}</th>`).join('') + '</tr>';
  el.querySelectorAll('th').forEach(th => { const go = () => { dir = key === th.dataset.k ? -dir : -1; key = th.dataset.k;
    el.querySelectorAll('th').forEach(t => t.classList.remove('asc', 'desc')); th.classList.add(dir > 0 ? 'asc' : 'desc'); draw(); };
    th.onclick = go; th.onkeydown = e => { if (e.key === 'Enter') go(); }; });
  draw();
  return {set(r) { rows = r; draw(); }, csv() {
    const e = v => { v = v == null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    const text = [cols.map(c => e(c.label)).join(','), ...view.map(r => cols.map(c => e(r[c.k])).join(','))].join('\n');
    try { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], {type: 'text/csv'})); a.download = file; document.body.appendChild(a); a.click(); a.remove(); }
    catch (err) { alert('Downloads are not available in this view.'); } }};
}

// ---------- tiles
function tile(label, value, sub, color, delta, goodUp = true, unit = '%') {
  let d = '';
  if (delta != null && isFinite(delta)) { const up = delta >= 0;
    const amt = unit === 'pp' ? nf(Math.abs(delta) * 100, 1) + ' pp' : pct(Math.abs(delta));
    d = ` · <span class="${(up === goodUp) ? 'up' : 'down'}">${up ? '▲' : '▼'} ${amt}</span> vs previous period`; }
  return `<div class="tile" style="--tc:var(${color})"><div class="t-label">${label}</div><div class="t-value">${value}</div><div class="t-sub">${sub}${d}</div></div>`;
}

// ---------- render
let sellerTable, stateTable;
function render() {
  const rows = D.state_cube.filter(inF), T = metrics(sum(rows, SK));
  const pw = prevWindow(); let P = null;
  if (pw) { const pr = D.state_cube.filter(r => r.m >= pw[0] && r.m <= pw[1] && (!F.region || r.r === F.region)); P = metrics(sum(pr, SK)); }
  const ch = (a, b) => P && b ? a / b - 1 : null;
  const months = MONTHS.filter(m => m >= F.from && m <= F.to), ML = months.map(mlabel);
  const byMonth = months.map(m => metrics(sum(rows.filter(r => r.m === m), SK)));
  const states = {}; rows.forEach(r => { (states[r.s] = states[r.s] || []).push(r); });
  const S = Object.fromEntries(Object.entries(states).map(([k, v]) => [k, metrics(sum(v, SK))]));
  $('#fnote').textContent = `${months.length} month${months.length > 1 ? 's' : ''} · ${F.region || 'all regions'} · ${nf(T.orders)} orders`;

  // Executive
  $('#kExec').innerHTML = tile('Gross merchandise value (GMV)', brl(T.gmv), 'value of items sold', '--c1', ch(T.gmv, P && P.gmv))
    + tile('Orders', nf(T.orders), 'orders placed', '--c3', ch(T.orders, P && P.orders))
    + tile('Average order value', 'R$' + nf(T.aov, 2), 'GMV per order', '--c7', ch(T.aov, P && P.aov))
    + tile('On-time delivery', pct(T.ontime), 'delivered by the promised date', '--c4', P ? T.ontime - P.ontime : null, true, 'pp')
    + tile('Average rating', nf(T.rev, 2) + ' / 5', 'customer review score', '--c5', P ? (T.rev - P.rev) / P.rev : null)
    + tile('Repeat orders', pct(T.repeat), 'from returning customers', '--c2', null);
  columns($('#cGmv'), byMonth.map((m, i) => ({label: ML[i], y: m.gmv, tip: `${ML[i]}: ${brl(m.gmv)} GMV, ${nf(m.orders)} orders`})), {fmt: brl, aria: 'GMV by month'});
  lines($('#cAov'), [{pts: byMonth.map(m => m.aov), color: '--c7', area: true}], ML, {fmt: v => 'R$' + nf(v, 0), pad: true, aria: 'Average order value by month'});
  tileMap($('#mGmv'), Object.fromEntries(Object.entries(S).map(([k, v]) => [k, v.gmv])),
    {fmt: brl, short: v => brl(v).replace('R$', ''), aria: 'GMV by state', extra: st => `${nf(S[st].orders)} orders · ${pct(S[st].ontime)} on time`,
     legend: '<span class="lg"><i style="background:' + mix(css('--surface-2'), css('--c1'), .15) + '"></i>Lower GMV</span><span class="lg"><i style="background:' + css('--c1') + '"></i>Higher GMV</span>'});
  const cats = {}; D.cat_cube.filter(inF).forEach(r => { const c = cats[r.c] = cats[r.c] || {g: 0, i: 0, rs: 0, rn: 0}; c.g += r.g; c.i += r.i; c.rs += r.rs; c.rn += r.rn; });
  const top = Object.entries(cats).sort((a, b) => b[1].g - a[1].g).slice(0, 10);
  hbars($('#cCats'), top.map(([k, v]) => ({label: k.replaceAll('_', ' '), v: v.g, tip: `${k.replaceAll('_', ' ')}: ${brl(v.g)} GMV, ${nf(v.i)} items, rating ${nf(v.rs / v.rn, 2)}`})), {fmt: brl, aria: 'Top categories by GMV'});

  // Operations
  $('#kOps').innerHTML = tile('On-time delivery', pct(T.ontime), 'delivered by the promised date', '--c3', P ? T.ontime - P.ontime : null, true, 'pp')
    + tile('Average delivery time', nf(T.dd, 1) + ' days', 'from purchase to delivery', '--c1', P ? (T.dd - P.dd) / P.dd : null, false)
    + tile('Average promised time', nf(T.pd, 1) + ' days', 'estimate shown to customer', '--na', null)
    + tile('Late orders', nf(T.late), 'delivered after the promised date', '--c2', P ? ch(T.late, P.late) : null, false)
    + tile('Freight cost share', pct(T.freight), 'freight as a share of GMV', '--c4', null)
    + tile('Late dispatch by sellers', pct(T.disp), 'handed to carrier after deadline', '--c5', null);
  lines($('#cOntime'), [{pts: byMonth.map(m => m.ontime), color: '--c3', area: false}], ML, {fmt: v => pct(v, 0), min: Math.min(.75, ...byMonth.map(m => m.ontime)), max: 1, target: .95, targetLabel: 'Target 95%', aria: 'On-time delivery by month'});
  const reg = REGIONS.map(r => [r, metrics(sum(rows.filter(x => x.r === r), SK))]).filter(([, m]) => m.orders);
  const maxd = Math.max(...reg.map(([, m]) => m.pd || 0));
  let rs = '<div class="legend"><span class="lg"><i style="background:' + css('--c1') + '"></i>Actual delivery days</span><span class="lg"><i style="background:' + css('--na') + '"></i>Promised days</span></div>';
  $('#cRegion').innerHTML = rs + '<div id="cRegionA"></div>';
  hbars($('#cRegionA'), reg.flatMap(([r, m]) => [{label: r + ' · actual', v: m.dd, color: css('--c1'), tip: `${r}: ${nf(m.dd, 1)} days actual vs ${nf(m.pd, 1)} promised; ${pct(m.ontime)} on time`},
    {label: r + ' · promised', v: m.pd, color: css('--na'), tip: `${r}: promised ${nf(m.pd, 1)} days`}]), {fmt: v => nf(v, 1) + ' d', max: maxd, bh: 12, aria: 'Delivery days by region'});
  tileMap($('#mOntime'), Object.fromEntries(Object.entries(S).map(([k, v]) => [k, v.ontime])),
    {diverging: true, mid: T.ontime, fmt: v => pct(v) + ' on time', short: v => pct(v, 0), aria: 'On-time delivery by state',
     extra: st => `${nf(S[st].dd, 1)} days average · ${nf(S[st].orders)} orders`,
     legend: `<span class="lg"><i style="background:${css('--c2')}"></i>Below average</span><span class="lg"><i style="background:${css('--neutral')}"></i>Average (${pct(T.ontime)})</span><span class="lg"><i style="background:${css('--c1')}"></i>Above average</span>`});
  const stRows = Object.entries(S).map(([k, v]) => ({state: k, orders: v.orders, gmv: v.gmv, ontime: v.ontime, dd: v.dd, pd: v.pd, freight: v.freight, rev: v.rev}));
  if (!stateTable) stateTable = table($('#tState'), stRows, [
    {k: 'state', label: 'State'}, {k: 'orders', label: 'Orders', num: 1, f: v => nf(v)}, {k: 'gmv', label: 'GMV', num: 1, f: brl},
    {k: 'ontime', label: 'On-time', num: 1, f: v => pct(v)}, {k: 'dd', label: 'Delivery days', num: 1, f: v => nf(v, 1)},
    {k: 'pd', label: 'Promised days', num: 1, f: v => nf(v, 1)}, {k: 'freight', label: 'Freight share', num: 1, f: v => pct(v)},
    {k: 'rev', label: 'Avg rating', num: 1, f: v => nf(v, 2)}], 'states.csv'); else stateTable.set(stRows);

  // Customer experience
  $('#kCx').innerHTML = tile('Average rating', nf(T.rev, 2) + ' / 5', 'all reviewed orders', '--c1', P ? (T.rev - P.rev) / P.rev : null)
    + tile('Low ratings (1–2 stars)', pct(T.low), 'share of reviews', '--c2', P ? T.low - P.low : null, false, 'pp')
    + tile('Five-star ratings', pct(T.five), 'share of reviews', '--c3', P ? T.five - P.five : null, true, 'pp')
    + tile('Repeat orders', pct(T.repeat), `only ${pct(D.repeat_customer_rate)} of customers ordered twice`, '--c7', null);
  const bk = {}; D.bucket_cube.filter(inF).forEach(r => { const b = bk[r.b] = bk[r.b] || {o: 0, rs: 0, rn: 0, lo: 0}; b.o += r.o; b.rs += r.rs; b.rn += r.rn; b.lo += r.lo; });
  const bl = b => b.replace(/^\d\. /, '');
  const scoreColor = v => v >= 4 ? css('--good') : v >= 3 ? css('--warn') : css('--crit');
  hbars($('#cDriver'), BUCKETS.filter(b => bk[b]).map(b => ({label: bl(b), v: bk[b].rs / bk[b].rn, color: scoreColor(bk[b].rs / bk[b].rn),
    tip: `${bl(b)}: average ${nf(bk[b].rs / bk[b].rn, 2)}, ${pct(bk[b].lo / bk[b].rn)} low ratings, ${nf(bk[b].o)} orders`})), {fmt: v => nf(v, 2), max: 5, aria: 'Average rating by delivery outcome'});
  hbars($('#cLow'), BUCKETS.filter(b => bk[b]).map(b => ({label: bl(b), v: bk[b].lo / bk[b].rn, color: css('--c2')})), {fmt: v => pct(v, 0), max: 1, aria: 'Low-rating share by delivery outcome'});
  lines($('#cRev'), [{pts: byMonth.map(m => m.rev), color: '--c1'}], ML, {fmt: v => nf(v, 2), min: 3.5, max: 4.5, target: 4, targetLabel: '4.0', aria: 'Average rating by month'});
  const worst = Object.entries(cats).filter(([, v]) => v.rn >= 150).map(([k, v]) => [k, v.rs / v.rn]).sort((a, b) => a[1] - b[1]).slice(0, 10);
  hbars($('#cWorst'), worst.map(([k, v]) => ({label: k.replaceAll('_', ' '), v, color: scoreColor(v)})), {fmt: v => nf(v, 2), max: 5, aria: 'Lowest-rated categories'});
  heatmap($('#cCohort'), D.cohort);

  // Sellers
  const sel = D.sellers.filter(s => !F.region || s.region === F.region);
  const cnt = st => sel.filter(s => s.status === st).length, gmvTot = sel.reduce((a, s) => a + s.gmv, 0);
  $('#kSel').innerHTML = tile('Active sellers', nf(sel.length), F.region ? 'based in ' + F.region : 'with sales in the period', '--c1')
    + tile('Performing well', nf(cnt('Performing well')), pct(sel.filter(s => s.status === 'Performing well').reduce((a, s) => a + s.gmv, 0) / gmvTot) + ' of GMV', '--c3')
    + tile('Watch list', nf(cnt('Watch: low ratings') + cnt('Watch: late deliveries')), 'late deliveries or low ratings', '--c4')
    + tile('At risk', nf(cnt('At risk: late deliveries and low ratings')), 'late deliveries and low ratings', '--c2');
  const sts = Object.keys(STATUS);
  hbars($('#cStatus'), sts.map(st => ({label: st.replace(': late deliveries and low ratings', '').replace('Too few orders to assess', 'Too few orders'), v: sel.filter(s => s.status === st).reduce((a, s) => a + s.gmv, 0) / gmvTot,
    color: css(STATUS[st]), tip: `${st}: ${nf(cnt(st))} sellers, ${brl(sel.filter(s => s.status === st).reduce((a, s) => a + s.gmv, 0))} GMV`})), {fmt: v => pct(v, 0), LW: 190, aria: 'Share of GMV by seller status'});
  scatter($('#cScatter'), sel.filter(s => s.orders >= 20).map(s => ({x: s.late || 0, y: s.rev || 0, g: s.gmv, c: STATUS[s.status],
    tip: `Seller ${s.id.slice(0, 8)}… (${s.state})\n${s.status}\n${nf(s.orders)} orders · ${brl(s.gmv)}\nLate ${pct(s.late)} · rating ${nf(s.rev, 2)}`})), {aria: 'Sellers by late rate and rating'});
  const f = $('#fStatus').value; const sv = sel.filter(s => s.orders >= 20 && (!f || s.status === f));
  if (!sellerTable) sellerTable = table($('#tSel'), sv, [
    {k: 'id', label: 'Seller', f: v => esc(v.slice(0, 10)) + '…'}, {k: 'state', label: 'State'}, {k: 'tier', label: 'Tier', f: v => esc(v.replace(/^\d\. /, ''))},
    {k: 'status', label: 'Status', f: v => `<span class="badge"><i style="background:var(${STATUS[v]})"></i>${esc(v)}</span>`},
    {k: 'orders', label: 'Orders', num: 1, f: v => nf(v)}, {k: 'gmv', label: 'GMV', num: 1, f: brl}, {k: 'rev', label: 'Rating', num: 1, f: v => nf(v, 2)},
    {k: 'late', label: 'Late', num: 1, f: v => pct(v)}, {k: 'disp', label: 'Late dispatch', num: 1, f: v => pct(v)}, {k: 'cx', label: 'Cancelled', num: 1, f: v => pct(v)}],
    'seller_scorecard.csv'); else sellerTable.set(sv);
}

// ---------- tabs, help, tour
const tabs = $$('.tab'), panels = $$('.panel');
function show(id) { if (!panels.some(p => p.dataset.p === id)) id = 'executive';
  tabs.forEach(t => t.setAttribute('aria-selected', t.dataset.t === id)); panels.forEach(p => p.classList.toggle('on', p.dataset.p === id));
  if (location.hash !== '#' + id) history.replaceState(null, '', '#' + id); }
tabs.forEach(t => t.onclick = () => show(t.dataset.t));
addEventListener('hashchange', () => show(location.hash.slice(1)));
const dr = $('#help'), sc = $('#scrim');
const openH = () => { dr.classList.add('open'); sc.classList.add('open'); }, closeH = () => { dr.classList.remove('open'); sc.classList.remove('open'); };
$$('[data-help]').forEach(b => b.onclick = openH); $('#hClose').onclick = closeH; sc.onclick = closeH;
const steps = [['executive', '#bar', 'Use the filters to choose a period and a region. Every chart and figure on every tab updates.'],
  ['executive', '#kExec', 'Headline figures, with the change compared with the previous period of the same length.'],
  ['executive', '#acts', 'Recommended actions for management, derived from the data.'],
  ['operations', '#mOntimeCard', 'Delivery performance by state. Orange states are below the average on-time rate.'],
  ['customers', '#driverCard', 'The key finding: late deliveries are the main cause of low ratings.'],
  ['sellers', '#scatterCard', 'Each circle is a seller, sized by sales. Sellers to the right of or below the dashed lines need follow-up.'],
  ['method', '#tableauCard', 'How the data was prepared, and the files for the Tableau version.']];
let ti = -1;
function step(i) { $$('.tour-on').forEach(e => e.classList.remove('tour-on')); if (i < 0 || i >= steps.length) return endT();
  ti = i; show(steps[i][0]); const el = $(steps[i][1]); el.classList.add('tour-on'); setTimeout(() => el.scrollIntoView({behavior: 'smooth', block: 'center'}), 60);
  $('#tText').textContent = steps[i][2]; $('#tCount').textContent = `Step ${i + 1} of ${steps.length}`; $('#tNext').textContent = i === steps.length - 1 ? 'Finish' : 'Next'; $('#tourBox').style.display = 'block'; }
function endT() { $$('.tour-on').forEach(e => e.classList.remove('tour-on')); $('#tourBox').style.display = 'none'; ti = -1; }
$$('[data-tour]').forEach(b => b.onclick = () => { closeH(); step(0); });
$('#tNext').onclick = () => step(ti + 1); $('#tPrev').onclick = () => step(Math.max(0, ti - 1)); $('#tEnd').onclick = endT;
document.addEventListener('keydown', e => { if (e.key === 'Escape') { closeH(); endT(); } });

initFilters();
$('#fStatus').innerHTML = '<option value="">All statuses</option>' + Object.keys(STATUS).filter(s => s !== 'Too few orders to assess').map(s => `<option>${s}</option>`).join('');
$('#fStatus').onchange = render;
$('#dlSel').onclick = () => sellerTable.csv(); $('#dlState').onclick = () => stateTable.csv();
render(); show(location.hash.slice(1));
addEventListener('resize', () => {});
if (matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener('change', render);
"""


def page(d: dict) -> str:
    t = d["totals"]
    dq_rows = "".join(f"<tr><td>{r['check_name']}</td><td>{r['severity']}</td><td class='num'>{r['records']:,}</td></tr>" for r in d["dq"])
    pages = "https://nathan-ti.github.io/marketplace-performance-analytics"
    sc = d["seller_counts"]

    def card(id_, title, lede, body, howto=None, extra=""):
        h = f'<details class="howto"><summary>How to read this</summary><p>{howto}</p></details>' if howto else ""
        return f'<div class="card" id="{id_}"{extra}><h3>{title}</h3><p class="lede">{lede}</p>{h}{body}</div>'

    actions = [
        ("--c2", "Reduce late deliveries, starting with the Northeast and Rio de Janeiro",
         "Orders delivered more than a week late average 1.7 stars, compared with 4.3 for early deliveries. The Northeast averages "
         "20 days to deliver, against 11 in the Southeast. Review carrier performance and delivery estimates for these routes.", "Operations / logistics", "High"),
        ("--c1", "Shorten delivery estimates where performance allows",
         "Orders arrive in 12.5 days on average, but customers are promised 23.7 days. More accurate estimates in fast regions such "
         "as São Paulo may improve conversion, without increasing late deliveries.", "Product / operations", "Medium"),
        ("--c7", "Launch a customer retention programme",
         f"Only {100 * d['repeat_customer_rate']:.1f}% of customers place a second order. Post-delivery follow-up, loyalty offers and "
         "recommendations should be tested, prioritising customers who received on-time deliveries.", "Marketing / CRM", "High"),
        ("--c4", f"Review the {sc.get('At risk: late deliveries and low ratings', 0)} at-risk sellers and "
                 f"{sc.get('Watch: low ratings', 0) + sc.get('Watch: late deliveries', 0)} sellers on the watch list",
         "Sellers with frequent late deliveries and low ratings damage the marketplace's reputation. Agree improvement plans, and limit "
         "visibility for sellers who do not improve.", "Seller management", "Medium"),
        ("--c3", "Plan capacity for peak periods",
         "On-time delivery fell to 88% in November 2017 (Black Friday) and to 81–86% in February–March 2018, with ratings dropping at "
         "the same time. Agree additional carrier capacity before known peaks.", "Operations / logistics", "Medium"),
    ]
    acts = "".join(f'<div class="action" style="--ac:var({c})"><b>{a}</b><p>{b}</p><span class="tags"><span class="tag">Responsible: {o}</span>'
                   f'<span class="tag">Impact: {i}</span></span></div>' for c, a, b, o, i in actions)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Marketplace performance dashboard: sales, delivery, customer satisfaction and seller performance for 99,000 real e-commerce orders.">
<title>Marketplace Performance Dashboard</title><style>{CSS}</style></head><body><div class="viz-root">
<div class="strip"><div class="in"><span>Portfolio project by <b>{AUTHOR}</b></span><a href="https://github.com/{REPO}">View the code</a>
<a href="{pages}/dbt-docs.html">Technical docs</a><a href="https://github.com/{REPO}/tree/main/tableau">Tableau files</a><a href="{LINKEDIN}">LinkedIn</a></div></div>
<div class="wrap">
<header class="hero"><h1>Marketplace Performance Dashboard</h1>
<p>Management dashboard for a Brazilian online marketplace, built on {t['orders']:,} real orders ({d['raw_rows']/1e6:.2f} million source rows).
It covers sales, delivery performance, customer satisfaction and seller performance, with recommended actions for each area.</p>
<div class="chips"><span class="chip">Real public data (Olist, anonymised)</span><span class="chip">Jan 2017 – Aug 2018</span>
<span class="chip">{t['orders']:,} orders · {t['sellers']:,} sellers · {t['customers']:,} customers</span>
<button class="btn primary" data-tour>▶ Guided tour (1 minute)</button><button class="btn" data-help>Help</button></div></header>

<div class="bar" id="bar"><nav class="tabs" role="tablist">
<button class="tab" data-t="executive" style="--tc:var(--c1)"><span class="d"></span>Executive overview</button>
<button class="tab" data-t="operations" style="--tc:var(--c3)"><span class="d"></span>Delivery &amp; operations</button>
<button class="tab" data-t="customers" style="--tc:var(--c5)"><span class="d"></span>Customer experience</button>
<button class="tab" data-t="sellers" style="--tc:var(--c4)"><span class="d"></span>Seller performance</button>
<button class="tab" data-t="method" style="--tc:var(--c7)"><span class="d"></span>Data &amp; method</button></nav>
<div class="filters"><label>From <select id="fFrom"></select></label><label>To <select id="fTo"></select></label>
<label>Region <select id="fRegion"></select></label><button class="btn" id="fReset">Reset</button><span class="sp"></span><span class="fnote" id="fnote"></span></div></div>

<section class="panel" data-p="executive"><div class="ph"><h2>Executive overview</h2><p>Sales performance, growth and recommended actions.</p>
<div class="who">Intended for: senior management and commercial teams</div></div>
<div class="tiles" id="kExec"></div>
<div class="grid2">{card("gmvCard", "Monthly GMV", "Value of items sold per month.", '<div id="cGmv"></div>',
  "Hover over a month to see GMV and orders. GMV grew 137% between Jan–Aug 2017 and Jan–Aug 2018, with a peak in November 2017 (Black Friday).")}
{card("aovCard", "Average order value", "GMV divided by the number of orders.", '<div id="cAov"></div>')}</div>
<div class="grid2">{card("mapCard", "GMV by customer state", "Each square is a Brazilian state, positioned roughly by geography.", '<div id="mGmv"></div>',
  "São Paulo (SP) accounts for about 38% of GMV. Hover over a state to see its orders and on-time rate.")}
{card("catCard", "Top 10 product categories", "By GMV in the selected period.", '<div id="cCats"></div>')}</div>
{card("acts", "Recommended actions", "Derived from the full period of data (Jan 2017 – Aug 2018).", f'<div class="actions">{acts}</div>')}
</section>

<section class="panel" data-p="operations"><div class="ph"><h2>Delivery &amp; operations</h2><p>Delivery speed, reliability and cost by month, region and state.</p>
<div class="who">Intended for: operations, logistics and area managers</div></div>
<div class="tiles" id="kOps"></div>
<div class="grid2">{card("ontimeCard", "On-time delivery by month", "Share of delivered orders that arrived by the promised date.", '<div id="cOntime"></div>',
  "The dashed line is a 95% target. The largest drops coincide with peak demand in November 2017 and February–March 2018.")}
{card("regionCard", "Actual vs promised delivery time", "Average days from purchase, by region.", '<div id="cRegion"></div>',
  "Deliveries arrive well before the promised date in every region, so estimates are conservative. The Northeast and North take the longest.")}</div>
<div class="grid2">{card("mOntimeCard", "On-time delivery by state", "Compared with the average for the current selection.", '<div id="mOntime"></div>')}
{card("stateCard", "State detail", "Select a column heading to sort.", '<div class="toolbar"><span class="sp"></span><button class="btn" id="dlState">⤓ Download (CSV)</button></div><div class="tbl"><table id="tState"><thead></thead><tbody></tbody></table></div>')}</div>
</section>

<section class="panel" data-p="customers"><div class="ph"><h2>Customer experience</h2><p>Customer ratings, the causes of low ratings, and customer retention.</p>
<div class="who">Intended for: customer experience, marketing and management</div></div>
<div class="tiles" id="kCx"></div>
<div class="grid2">{card("driverCard", "Average rating by delivery outcome", "Late deliveries are the main cause of low ratings.", '<div id="cDriver"></div>',
  "Green: 4 or above. Yellow: 3 to 4. Red: below 3. Each step later in delivery reduces the average rating sharply.")}
{card("lowCard", "Share of 1–2 star ratings by delivery outcome", "Percentage of reviews that are low.", '<div id="cLow"></div>')}</div>
<div class="grid2">{card("revCard", "Average rating by month", "Ratings fall when on-time delivery falls.", '<div id="cRev"></div>')}
{card("worstCard", "Lowest-rated categories", "Categories with at least 150 reviews in the selection.", '<div id="cWorst"></div>')}</div>
{card("cohortCard", "Customer retention by first-purchase month", "Share of each month's new customers who ordered again 1 to 12 months later (full period; not affected by filters).",
  '<div id="cCohort"></div>', "Darker cells mean more customers returned. Values are below 1% in most cells, which confirms that repeat purchasing is the largest growth opportunity.")}
</section>

<section class="panel" data-p="sellers"><div class="ph"><h2>Seller performance</h2><p>Seller scorecards, follow-up status and contribution to sales.</p>
<div class="who">Intended for: seller management and account managers · Region filter applies to the seller's location; the period covers Jan 2017 – Aug 2018</div></div>
<div class="tiles" id="kSel"></div>
<div class="grid2">{card("scatterCard", "Late delivery rate vs average rating", "Sellers with at least 20 orders. Circle size shows GMV.",
  '<div class="legend"><span class="lg"><i style="background:var(--good)"></i>Performing well</span><span class="lg"><i style="background:var(--warn)"></i>Watch</span><span class="lg"><i style="background:var(--crit)"></i>At risk</span></div><div id="cScatter"></div>',
  "The dashed lines show the follow-up thresholds: a late rate of 15% and an average rating of 3.8. Sellers to the right of or below these lines are flagged.")}
{card("statusCard", "Share of GMV by seller status", "How much of the marketplace's sales each group generates.", '<div id="cStatus"></div>')}</div>
{card("selTableCard", "Seller scorecard", "Sellers with at least 20 orders. Select a column heading to sort.",
  '<div class="toolbar"><label>Status <select id="fStatus"></select></label><span class="sp"></span><button class="btn" id="dlSel">⤓ Download (CSV)</button></div><div class="tbl"><table id="tSel"><thead></thead><tbody></tbody></table></div>')}
</section>

<section class="panel" data-p="method"><div class="ph"><h2>Data &amp; method</h2><p>Data source, processing steps, data quality and the Tableau version.</p>
<div class="who">Intended for: technical reviewers and data teams</div></div>
{card("srcCard", "Data source", "", f'''<p class="lede">Brazilian E-Commerce Public Dataset by Olist: real, anonymised orders from a Brazilian marketplace, published by
Olist on GitHub and Kaggle under the CC BY-NC-SA 4.0 licence. Nine related tables: orders, order items, payments, reviews, customers, sellers, products,
geolocation (1 million rows) and category names, totalling {d["raw_rows"]:,} rows. The analysis covers the 20 complete months from January 2017 to August 2018.</p>''')}
{card("stepsCard", "Processing steps", "", '''<div class="steps">
<div class="step" style="--sc:var(--c1)"><b>1. Extract</b>Nine CSV tables downloaded from the public source with a script.</div>
<div class="step" style="--sc:var(--c4)"><b>2. Stage</b>dbt models clean types, remove duplicate reviews, translate categories and build location centroids.</div>
<div class="step" style="--sc:var(--c3)"><b>3. Model</b>Star schema: order and item fact tables with customer, seller, product and date dimensions.</div>
<div class="step" style="--sc:var(--c2)"><b>4. Measure</b>KPI tables for monthly trends, states, categories, seller scorecards, review drivers and retention.</div>
<div class="step" style="--sc:var(--c5)"><b>5. Test</b>62 automated data tests: unique keys, valid values, relationships and reconciliations.</div>
<div class="step" style="--sc:var(--c7)"><b>6. Publish</b>Tableau extracts (.hyper and CSV) and this web dashboard, rebuilt by one command.</div></div>''')}
{card("tableauCard", "Tableau version", "The same dashboard is built in Tableau from the files in the repository.", f'''<p class="lede">The <code>tableau/</code> folder contains a
Tableau extract (<code>marketplace_analytics.hyper</code>, 9 tables), CSV versions of each table, and a step-by-step build guide covering calculated fields,
each worksheet, dashboard layout and publishing to Tableau Public.
<a href="https://github.com/{REPO}/blob/main/tableau/TABLEAU_BUILD_GUIDE.md">Open the build guide</a>.</p>''')}
{card("dqCard", "Data quality checks", "Known limitations of the source data and how they are handled.", f'<div class="tbl"><table><thead><tr><th>Check</th><th>Severity</th><th class="num">Records</th></tr></thead><tbody>{dq_rows}</tbody></table></div>')}
{card("defsCard", "Definitions", "", '''<p class="lede" style="margin:0"><b>GMV:</b> value of items sold, excluding freight. <b>On-time:</b> delivered on or before the promised date.
<b>Late dispatch:</b> seller handed the order to the carrier after the shipping deadline. <b>Repeat order:</b> an order from a customer who had ordered before.
<b>Seller status:</b> sellers with at least 20 orders are flagged when their late rate is 15% or more, or their average rating is below 3.8.</p>''')}
{card("stackCard", "Tools", "", '<div class="stack">' + "".join(f'<span style="--sc:var({c})">{n}</span>' for n, c in [("Python", "--c1"), ("SQL", "--c2"), ("dbt", "--c2"), ("DuckDB", "--c4"), ("Tableau", "--c1"), ("Hyper API", "--c7"), ("pandas", "--c1"), ("pytest", "--c3"), ("GitHub Actions", "--c5")]) + "</div>")}
</section>
<footer>Designed and built by {AUTHOR} · Data: Olist Brazilian E-Commerce Public Dataset (CC BY-NC-SA 4.0) · <a href="https://github.com/{REPO}">Source code</a> · <a href="{LINKEDIN}">LinkedIn</a> · Updated {date.today().strftime('%d %b %Y')}</footer>
</div>
<div id="scrim" class="scrim"></div><aside id="help" class="drawer" aria-label="Help"><button class="btn x" id="hClose">Close ✕</button>
<h3>Using this dashboard</h3><p style="color:var(--text-secondary);font-size:13.5px">Choose a period and a region at the top. All figures and charts update immediately.</p>
<p><button class="btn primary" data-tour>▶ Start the guided tour</button></p>
<h4>Pages</h4><ul><li><b>Executive overview:</b> sales, growth, top categories and recommended actions.</li><li><b>Delivery &amp; operations:</b> on-time delivery, delivery time and cost by region and state.</li>
<li><b>Customer experience:</b> ratings, the causes of low ratings, and retention.</li><li><b>Seller performance:</b> seller scorecards and follow-up status.</li><li><b>Data &amp; method:</b> source, processing, data quality and the Tableau files.</li></ul>
<h4>Features</h4><ul><li>Hover over any chart element for exact figures.</li><li>Changes are compared with the previous period of the same length (shown as ▲ / ▼). Changes in rates are shown in percentage points (pp).</li>
<li>Select a table column heading to sort; download tables as CSV.</li><li>Share a page directly using its link, for example <code>#sellers</code>.</li></ul>
<h4>Glossary</h4><dl><dt>GMV</dt><dd>Gross merchandise value: the value of items sold, excluding freight.</dd><dt>Average order value</dt><dd>GMV divided by the number of orders.</dd>
<dt>On-time delivery</dt><dd>Delivered on or before the date promised to the customer.</dd><dt>Low rating</dt><dd>A review of 1 or 2 stars.</dd>
<dt>Cohort</dt><dd>Customers grouped by the month of their first purchase.</dd></dl></aside>
<button class="fab" data-help aria-label="Help">?</button>
<div id="tourBox" role="dialog"><p id="tText"></p><div class="row"><span id="tCount" style="font-size:12.5px;opacity:.8"></span><span style="display:flex;gap:8px">
<button class="btn" id="tEnd">Skip</button><button class="btn" id="tPrev">Back</button><button class="btn" id="tNext">Next</button></span></div></div>
<div id="tip"></div></div>
<script type="application/json" id="data">{json.dumps(d, separators=(",", ":")).replace("</", "<\\/")}</script>
<script>{JS}</script></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/warehouse.duckdb")
    ap.add_argument("--out", default="docs/index.html")
    args = ap.parse_args()
    con = duckdb.connect(args.db, read_only=True)
    html = page(collect(con))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(html, encoding="utf-8")
    print(f"wrote {args.out} ({len(html) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
