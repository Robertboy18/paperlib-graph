"""Write the site: index.html (interactive map with a side panel, numbers, fields, citations, papers by year) and
papers.html (live search over every formalized paper). The pages load graph.json, areas/<k>.json and papers.json, which
export.py writes. Browser-side code is inline in the pages (the site owner allowed it for this site; nothing runs on the
build machine).

Usage: python3 site.py <paperlib.json> <citations.json> <papers.json from export.py> <site dir>
"""
import collections
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import FAMILIES, OTHER, SURFACE, TEXT1, TEXT2, fam  # noqa: E402

E = html.escape
SITE_URL = 'https://robertboy18.github.io/paperlib-graph/'
CSS = '''
:root{color-scheme:dark;--surface:%s;--text1:%s;--text2:%s;--line:#2c2c2c;--link:#7fb6f5;--panel:#1d1d1d}
*{box-sizing:border-box} body{margin:0;background:var(--surface);color:var(--text1);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1320px;margin:0 auto;padding:2rem 1.25rem 4rem} nav{display:flex;gap:1.2rem;font-size:.95rem;margin-bottom:1.4rem}
h1{font-size:2.1rem;font-weight:650;margin:0 0 .5rem;letter-spacing:-.01em} h2{font-size:1.3rem;font-weight:600;margin:2.8rem 0 .6rem}
p{color:var(--text2);max-width:52rem} a{color:var(--link);text-decoration:none} a:hover{text-decoration:underline}
.heroes{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.75rem;margin:1.4rem 0}
.hero{border:1px solid var(--line);border-radius:12px;padding:.8rem 1rem} .num{font-size:1.5rem;font-weight:650;font-variant-numeric:tabular-nums}
.lab{color:var(--text2);font-size:.85rem}
.app{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:1rem;align-items:start}
@media (max-width:960px){.app{grid-template-columns:1fr}}
.mapbox{position:relative;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--surface)}
.toolbar{display:flex;gap:.5rem;flex-wrap:wrap;padding:.6rem;border-bottom:1px solid var(--line);align-items:center}
.toolbar input{flex:1;min-width:12rem;padding:.5rem .7rem;border-radius:9px;border:1px solid #3a3a3a;background:#202020;color:var(--text1);font-size:.95rem}
.toolbar button,.btn{padding:.5rem .8rem;border-radius:9px;border:1px solid #3a3a3a;background:#2a2f3a;color:var(--text1);font-size:.9rem;cursor:pointer}
canvas#map{display:block;width:100%%;height:min(76vh,860px);touch-action:none;cursor:grab}
#tip{position:absolute;pointer-events:none;background:#242424;border:1px solid #3a3a3a;border-radius:8px;padding:.45rem .6rem;font-size:.82rem;max-width:300px;line-height:1.4}
aside#panel{position:sticky;top:1rem;max-height:calc(min(76vh,860px) + 3.4rem);overflow:auto;border:1px solid var(--line);border-radius:14px;padding:1rem 1.1rem;background:var(--panel);font-size:.92rem}
aside#panel h3{margin:.1rem 0 .3rem;font-size:1.1rem;word-break:break-word} aside#panel h4{margin:1.1rem 0 .4rem;font-size:.95rem;color:var(--text2);font-weight:500}
aside#panel ul{list-style:none;margin:0;padding:0} aside#panel li{padding:.35rem 0;border-bottom:1px solid #262626}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:.4rem .8rem;margin:.6rem 0} .stats b{display:block;font-size:1.05rem;font-variant-numeric:tabular-nums}
.stats span{color:var(--text2);font-size:.8rem} .chip{display:inline-block;margin:.15rem .3rem .15rem 0;padding:.12rem .5rem;border:1px solid #333;border-radius:999px;font-size:.82rem;cursor:pointer;color:var(--text1);background:#232323}
ul.legend{list-style:none;padding:0;margin:.8rem 0 0;display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-size:.9rem}
.sw{display:inline-block;width:.75rem;height:.75rem;border-radius:50%%;margin-right:.45rem;vertical-align:-.05rem}
figcaption{color:var(--text2);font-size:.9rem;margin-top:.6rem;max-width:58rem} figure{margin:1rem 0 0}
table{width:100%%;border-collapse:collapse;font-size:.92rem;margin-top:.6rem} th,td{padding:.45rem .5rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--text2);font-weight:500} td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.bar{width:28%%} td.bar span{display:block;height:.55rem;border-radius:0 4px 4px 0;margin-top:.45rem}
tbody tr:hover td{background:#212121} .by{color:var(--text2);font-size:.82rem} .note{font-size:.85rem;color:var(--text2);margin-top:2.6rem}
svg.years rect.b{fill:#338ced} svg.years rect.b:hover{fill:#7fb6f5} svg.years text{fill:var(--text2);font-size:11px}
.search{display:flex;gap:.5rem;margin:1rem 0 .4rem} .search input{flex:1;padding:.75rem .9rem;border-radius:11px;border:1px solid #3a3a3a;background:#202020;color:var(--text1);font-size:1.05rem}
ol.results{list-style:none;margin:.6rem 0;padding:0} ol.results li{padding:.6rem 0;border-bottom:1px solid var(--line)} ol.results .meta{color:var(--text2);font-size:.82rem}
#info{color:var(--text2);font-size:.92rem}
''' % (SURFACE, TEXT1, TEXT2)

MAP_JS = r'''
(() => {
  'use strict';
  const cv = document.getElementById('map'), ctx = cv.getContext('2d');
  const tip = document.getElementById('tip'), panel = document.getElementById('panel'), find = document.getElementById('find');
  const intro = panel.innerHTML;
  let N = [], L = [], F = [], nbr = [], deg = [], groups = [], byName = new Map(), byLow = new Map();
  const lookup = s => byName.has(s) ? byName.get(s) : (byLow.has(s.toLowerCase()) ? byLow.get(s.toLowerCase()) : -1);
  let k = 1, tx = 0, ty = 0, hover = -1, sel = -1, heat = 0, dragNode = -1, panStart = null, downAt = null, moved = 0, activeId = null;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const box = () => cv.getBoundingClientRect();

  function resize() {
    const r = box(), d = window.devicePixelRatio || 1;
    cv.width = Math.max(1, Math.round(r.width * d)); cv.height = Math.max(1, Math.round(r.height * d));
    draw();
  }
  function fit() {
    const r = box();
    k = Math.min(r.width, r.height) / 2000; tx = (r.width - 2000 * k) / 2; ty = (r.height - 2000 * k) / 2;
  }
  const toWorld = (sx, sy) => [(sx - tx) / k, (sy - ty) / k];

  fetch('graph.json').then(r => r.json()).then(g => {
    F = g.families; N = g.nodes; L = g.links;
    N.forEach((n, i) => {
      n.ax = n.x; n.ay = n.y; n.vx = 0; n.vy = 0;
      n.x = 1000 + (n.x - 1000) * 0.12; n.y = 1000 + (n.y - 1000) * 0.12;   // start packed, fly out to the layout
      byName.set(n.n, i); if (!byLow.has(n.n.toLowerCase())) byLow.set(n.n.toLowerCase(), i);
    });
    nbr = N.map(() => []);
    L.forEach(l => {
      const a = N[l[0]], b = N[l[1]];
      l.push(Math.hypot(a.ax - b.ax, a.ay - b.ay));                        // l[3]: rest length
      const big = a.l >= b.l ? a : b;
      l.push(big.f, l[2] >= 40 ? 2 : (l[2] >= 10 ? 1 : 0));                // l[4]: family, l[5]: weight bucket
      nbr[l[0]].push([l[1], l[2]]); nbr[l[1]].push([l[0], l[2]]);
    });
    deg = nbr.map(x => Math.sqrt(Math.max(1, x.length)));
    groups = [];
    for (let fi = 0; fi < F.length; fi++) for (let b = 0; b < 3; b++) groups.push({f: fi, b: b, links: L.filter(l => l[4] === fi && l[5] === b)});
    resize(); fit(); heat = 1;
    let h = location.hash.slice(1);
    try { h = decodeURIComponent(h); } catch (err) { h = ''; }
    const hi = h ? lookup(h) : -1;
    if (hi >= 0) setTimeout(() => focusOn(hi), 600);
    requestAnimationFrame(tick);
  }).catch(() => { panel.innerHTML = '<p>The map data could not be loaded.</p>'; });

  function step() {
    for (const l of L) {
      const a = N[l[0]], b = N[l[1]];
      let dx = b.x - a.x, dy = b.y - a.y;
      const d = Math.hypot(dx, dy) || 1e-6;
      const f = (d - l[3]) / d * 0.03 * Math.min(3, 1 + Math.log2(l[2]) / 3);
      dx *= f; dy *= f;
      a.vx += dx / deg[l[0]]; a.vy += dy / deg[l[0]]; b.vx -= dx / deg[l[1]]; b.vy -= dy / deg[l[1]];
    }
    let e = 0;
    for (let i = 0; i < N.length; i++) {
      const n = N[i];
      if (i === dragNode) { n.vx = 0; n.vy = 0; continue; }
      n.vx += (n.ax - n.x) * 0.018; n.vy += (n.ay - n.y) * 0.018;          // each area is pulled back to its place
      n.vx *= 0.84; n.vy *= 0.84; n.x += n.vx; n.y += n.vy;
      e += Math.abs(n.vx) + Math.abs(n.vy);
    }
    return e / Math.max(1, N.length);
  }
  function tick() {
    if (heat > 0) {
      const e = step();
      heat = (dragNode >= 0 || e > 0.01) ? 1 : heat - 0.04;
      draw();
    }
    requestAnimationFrame(tick);
  }

  const ALPHA = [0.10, 0.18, 0.30], WIDTH = [0.6, 1.1, 1.8];
  function draw() {
    const d = window.devicePixelRatio || 1;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.globalAlpha = 1; ctx.fillStyle = '#191919'; ctx.fillRect(0, 0, cv.width / d, cv.height / d);
    if (!N.length) return;
    ctx.setTransform(d * k, 0, 0, d * k, d * tx, d * ty);
    const focus = sel >= 0 ? sel : hover;
    const near = focus >= 0 ? new Set([focus].concat(nbr[focus].map(x => x[0]))) : null;
    ctx.lineCap = 'round';
    for (const g of groups) {
      ctx.beginPath(); let any = false;
      for (const l of g.links) {
        if (near && l[0] !== focus && l[1] !== focus) continue;
        const a = N[l[0]], c = N[l[1]];
        ctx.moveTo(a.x, a.y); ctx.lineTo(c.x, c.y); any = true;
      }
      if (!any) continue;
      ctx.strokeStyle = F[g.f].color;
      ctx.globalAlpha = near ? Math.min(0.85, ALPHA[g.b] * 3) : ALPHA[g.b];
      ctx.lineWidth = WIDTH[g.b] / Math.sqrt(k); ctx.stroke();
    }
    for (let fi = 0; fi < F.length; fi++) {
      for (const lit of (near ? [false, true] : [true])) {
        ctx.beginPath(); let any = false;
        for (let i = 0; i < N.length; i++) {
          const n = N[i];
          if (n.f !== fi || (near && near.has(i) !== lit)) continue;
          ctx.moveTo(n.x + n.r, n.y); ctx.arc(n.x, n.y, n.r, 0, 6.2832); any = true;
        }
        if (!any) continue;
        ctx.globalAlpha = lit ? 1 : 0.16; ctx.fillStyle = F[fi].color; ctx.fill();
      }
    }
    if (focus >= 0) {
      const n = N[focus];
      ctx.globalAlpha = 1; ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2.5 / k;
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 2.5 / k, 0, 6.2832); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  function pick(sx, sy) {
    const w = toWorld(sx, sy), slack = 5 / k;
    let best = -1, bd = Infinity;
    for (let i = 0; i < N.length; i++) {
      const n = N[i], dd = Math.hypot(n.x - w[0], n.y - w[1]) - n.r;
      if (dd < slack && dd < bd) { bd = dd; best = i; }
    }
    return best;
  }
  function showTip(i, sx, sy) {
    const n = N[i], r = box();
    tip.innerHTML = '<b>' + esc(n.n) + '</b><br>' + esc(F[n.f].name) + '<br>' + fmt(n.m) + ' modules · ' + fmt(n.t) +
      ' theorems and lemmas<br>' + fmt(n.l) + ' lines of Lean · ' + nbr[i].length + ' linked areas';
    tip.hidden = false; tip.style.left = '0px'; tip.style.top = '0px';
    const left = sx + 16 + tip.offsetWidth > r.width ? sx - 16 - tip.offsetWidth : sx + 16;
    const top = sy + 16 + tip.offsetHeight > r.height ? sy - 16 - tip.offsetHeight : sy + 16;
    tip.style.left = Math.max(4, left) + 'px'; tip.style.top = (Math.max(4, top) + cv.offsetTop) + 'px';
  }
  const hideTip = () => { tip.hidden = true; };
  const pt = e => { const r = box(); return [e.clientX - r.left, e.clientY - r.top]; };

  cv.addEventListener('pointerdown', e => {
    if (e.button !== 0 || downAt) return;
    activeId = e.pointerId;
    const p = pt(e); downAt = p; moved = 0;
    try { cv.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
    const i = pick(p[0], p[1]);
    if (i >= 0) { dragNode = i; heat = 1; } else { panStart = [p[0] - tx, p[1] - ty]; cv.style.cursor = 'grabbing'; }
  });
  cv.addEventListener('pointermove', e => {
    if (downAt && e.pointerId !== activeId) return;
    const p = pt(e);
    if (downAt) moved = Math.max(moved, Math.hypot(p[0] - downAt[0], p[1] - downAt[1]));
    if (dragNode >= 0) {
      if (moved >= 4) { const w = toWorld(p[0], p[1]); N[dragNode].x = w[0]; N[dragNode].y = w[1]; heat = 1; hideTip(); }
      return;
    }
    if (panStart) { tx = p[0] - panStart[0]; ty = p[1] - panStart[1]; draw(); return; }
    const i = pick(p[0], p[1]);
    if (i !== hover) { hover = i; if (heat <= 0) draw(); }
    if (i >= 0) showTip(i, p[0], p[1]); else hideTip();
    cv.style.cursor = i >= 0 ? 'pointer' : 'grab';
  });
  function release(e) {
    if (!downAt || e.pointerId !== activeId) return;
    const p = pt(e);
    if (moved < 4) {
      const i = dragNode >= 0 ? dragNode : pick(p[0], p[1]);
      if (i >= 0) select(i); else clearSel();
    }
    dragNode = -1; panStart = null; downAt = null; cv.style.cursor = 'grab'; heat = 1;
  }
  cv.addEventListener('pointerup', release);
  cv.addEventListener('pointercancel', release);
  cv.addEventListener('pointerleave', () => { if (!downAt) { hover = -1; hideTip(); if (heat <= 0) draw(); } });
  cv.addEventListener('wheel', e => {
    e.preventDefault();
    const p = pt(e); zoomAt(p[0], p[1], Math.exp(-e.deltaY * 0.0015));
  }, {passive: false});
  function zoomAt(sx, sy, f) {
    const nk = Math.min(24, Math.max(0.15, k * f));
    tx = sx - (sx - tx) * nk / k; ty = sy - (sy - ty) * nk / k; k = nk; draw();
  }
  document.getElementById('zin').addEventListener('click', () => { const r = box(); zoomAt(r.width / 2, r.height / 2, 1.4); });
  document.getElementById('zout').addEventListener('click', () => { const r = box(); zoomAt(r.width / 2, r.height / 2, 1 / 1.4); });
  document.getElementById('reset').addEventListener('click', () => { fit(); clearSel(); draw(); });
  window.addEventListener('resize', () => resize());

  function focusOn(i) {
    const r = box(), n = N[i];
    k = Math.max(k, Math.min(r.width, r.height) / 2000 * 3);
    tx = r.width / 2 - n.ax * k; ty = r.height / 2 - n.ay * k;
    select(i);
  }
  let lastFind = -1;
  const jump = i => { if (i >= 0 && i !== lastFind) { lastFind = i; focusOn(i); } };
  find.addEventListener('change', () => {
    const q = find.value.trim();
    if (!q) { lastFind = -1; return; }
    let i = lookup(q);
    if (i < 0) i = N.findIndex(n => n.n.toLowerCase().includes(q.toLowerCase()));
    jump(i);
  });
  find.addEventListener('keydown', e => { if (e.key === 'Enter') { lastFind = -1; find.dispatchEvent(new Event('change')); } });
  find.addEventListener('input', () => {                                  // picking a suggestion jumps at once
    const q = find.value.trim();
    if (!q) lastFind = -1; else if (byName.has(q)) jump(byName.get(q));
  });

  function clearSel() {
    sel = -1; panel.innerHTML = intro; draw();
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  }
  function select(i) {
    sel = i; draw();
    const n = N[i];
    history.replaceState(null, '', '#' + encodeURIComponent(n.n));
    panel.innerHTML = '<h3>' + esc(n.n) + '</h3><p class="by">Loading…</p>';
    fetch('areas/' + i + '.json').then(r => r.json()).then(a => {
      if (sel !== i) return;
      const linked = nbr[i].slice().sort((x, y) => y[1] - x[1]).slice(0, 12);
      let h = '<h3>' + esc(a.n) + '</h3><div class="by"><span class="sw" style="background:' + F[n.f].color + '"></span>' +
        esc(F[n.f].name) + '</div><div class="stats">' +
        '<div><b>' + fmt(a.m) + '</b><span>modules</span></div><div><b>' + fmt(a.t) + '</b><span>theorems and lemmas</span></div>' +
        '<div><b>' + fmt(a.l) + '</b><span>lines of Lean</span></div><div><b>' + fmt(a.defs) + '</b><span>definitions</span></div></div>' +
        '<a href="' + esc(a.gh) + '" target="_blank" rel="noopener">Open the folder on GitHub ↗</a>';
      h += '<h4>Papers that import it (' + fmt(a.np) + ')</h4>';
      if (a.papers.length) {
        h += '<ul>' + a.papers.map(p => '<li>' + (p.u ? '<a href="' + esc(p.u) + '" target="_blank" rel="noopener">' + esc(p.t) + '</a>' : esc(p.t)) +
          '<div class="by">' + esc(p.a) + (p.y ? ' · ' + esc(p.y) : '') + ' · <a href="' + esc(p.l) + '" target="_blank" rel="noopener">Lean</a></div></li>').join('') + '</ul>';
        if (a.np > a.papers.length) h += '<p><a href="papers.html?area=' + encodeURIComponent(a.n) + '">All ' + fmt(a.np) + ' papers that import it →</a></p>';
      } else h += '<p class="by">No formalized paper imports this area directly; other PaperLib areas build on it.</p>';
      if (a.cites && a.cites.length) {
        h += '<h4>Most cited here</h4><ul>' + a.cites.map(c => '<li>' + (c.url ? '<a href="' + esc(c.url) + '" target="_blank" rel="noopener">' + esc(c.title) + '</a>' : esc(c.title)) +
          '<div class="by">' + esc((c.authors || []).filter(Boolean).join(', ') + (c.more_authors ? ' et al.' : '')) + (c.year ? ', ' + esc(c.year) : '') + ' · ' + fmt(c.modules) + ' modules</div></li>').join('') + '</ul>';
      }
      if (linked.length) {
        h += '<h4>Most connected areas</h4><div>' + linked.map(x => '<span class="chip" data-k="' + x[0] + '" title="' + fmt(x[1]) + ' imports">' + esc(N[x[0]].n) + '</span>').join('') + '</div>';
      }
      panel.innerHTML = h; panel.scrollTop = 0;
    }).catch(() => { if (sel === i) panel.innerHTML = '<h3>' + esc(n.n) + '</h3><p class="by">Could not load this area.</p>'; });
  }
  panel.addEventListener('click', e => {
    const t = e.target.closest('[data-k]');
    if (t) focusOn(Number(t.getAttribute('data-k')));
  });
})();
'''

SEARCH_JS = r'''
(() => {
  'use strict';
  const q = document.getElementById('q'), out = document.getElementById('results'), info = document.getElementById('info'), more = document.getElementById('more');
  let P = [], S = [], AREAS = [], hits = [], shown = 0, areaFilter = -1, timer = 0;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  info.textContent = 'Loading the papers…';
  Promise.all([fetch('papers.json').then(r => r.json()), fetch('graph.json').then(r => r.json())]).then(([p, g]) => {
    P = p.papers; AREAS = g.nodes.map(n => n.n);
    S = P.map(x => [x.t, x.a, x.x, x.c, x.v, x.y, x.d, x.r.map(k => AREAS[k]).join(' ')].join(' ').toLowerCase());
    const u = new URLSearchParams(location.search);
    if (u.get('area')) areaFilter = AREAS.indexOf(u.get('area'));
    if (u.get('q')) q.value = u.get('q');
    run(); q.focus();
  }).catch(() => { info.textContent = 'The paper list could not be loaded.'; });

  function run() {
    const terms = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    hits = [];
    for (let i = 0; i < P.length; i++) {
      if (areaFilter >= 0 && P[i].r.indexOf(areaFilter) < 0) continue;
      const s = S[i];
      let ok = true;
      for (const t of terms) { if (s.indexOf(t) < 0) { ok = false; break; } }
      if (ok) hits.push(i);
    }
    shown = 0; out.innerHTML = ''; render();
    let msg = terms.length ? fmt(hits.length) + ' of ' + fmt(P.length) + ' papers match' : 'The newest of ' + fmt(P.length) + ' formalized papers';
    if (areaFilter >= 0) msg += ' · importing ' + AREAS[areaFilter];
    info.innerHTML = esc(msg) + (areaFilter >= 0 ? ' · <a href="papers.html">show all areas</a>' : '');
  }
  function row(p) {
    const areas = p.r.slice(0, 4).map(k => '<a href="index.html#' + encodeURIComponent(AREAS[k]) + '">' + esc(AREAS[k]) + '</a>').join(', ') +
      (p.r.length > 4 ? ' +' + (p.r.length - 4) : '');
    return '<li>' + (p.u ? '<a href="' + esc(p.u) + '" target="_blank" rel="noopener">' + esc(p.t) + '</a>' : esc(p.t)) +
      '<div class="by">' + esc([p.a, p.v, p.c].filter(Boolean).join(' · ')) + '</div><div class="meta">' + esc(p.d || p.y || '') +
      ' · <a href="' + esc(p.l) + '" target="_blank" rel="noopener">Lean formalization</a>' + (areas ? ' · uses ' + areas : '') + '</div></li>';
  }
  function render() {
    const end = Math.min(hits.length, shown + 100);
    let h = '';
    for (let j = shown; j < end; j++) h += row(P[hits[j]]);
    out.insertAdjacentHTML('beforeend', h); shown = end; more.hidden = shown >= hits.length;
  }
  q.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      run();
      const u = new URL(location.href);
      if (q.value.trim()) u.searchParams.set('q', q.value.trim()); else u.searchParams.delete('q');
      history.replaceState(null, '', u.toString());
    }, 120);
  });
  more.addEventListener('click', render);
})();
'''


def shell(title, desc, body, script=''):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta property="og:title" '
            f'content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" '
            f'content="{SITE_URL}paperlib-map.png"><meta name="twitter:card" content="summary_large_image"><style>{CSS}</style></head>'
            f'<body><main><nav><a href="index.html">Map</a><a href="papers.html">Search all papers</a><a href="https://github.com/'
            f'google-deepmind/formal-papers">formal-papers on GitHub</a><a href="https://github.com/Robertboy18/paperlib-graph">'
            f'Source</a></nav>{body}</main>' + (f'<script>{script}</script>' if script else '') + '</body></html>')


def years_chart(papers):
    c = collections.Counter(p['y'] for p in papers if isinstance(p['y'], int))
    early = sum(v for y, v in c.items() if y < 2008)
    vals = [('≤2007', early)] + [(str(y), c.get(y, 0)) for y in range(2008, max(c) + 1)]
    W, H, L, B = 1100, 260, 56, 28
    bw = (W - L - 10) / len(vals)
    top = max(v for _, v in vals)
    out = [f'<svg class="years" viewBox="0 0 {W} {H}" role="img" aria-label="Formalized papers by year of the original paper">']
    for tick in range(0, top + 1, 1000):
        y = H - B - (H - B - 12) * tick / top
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{y:.1f}" y2="{y:.1f}" stroke="#2c2c2c"/><text x="{L - 8}" y="{y + 4:.1f}" text-anchor="end">{tick:,}</text>')
    for k, (lab, v) in enumerate(vals):
        h = (H - B - 12) * v / top
        x = L + k * bw + 2
        out.append(f'<rect class="b" x="{x:.1f}" y="{H - B - h:.1f}" width="{bw - 4:.1f}" height="{max(h, 0):.1f}" rx="3"><title>{E(lab)}: {v:,} papers</title></rect>')
        if k == 0 or int(lab) % 2 == 0:
            out.append(f'<text x="{x + (bw - 4) / 2:.1f}" y="{H - 8}" text-anchor="middle">{E(lab)}</text>')
    out.append('</svg>')
    return ''.join(out)


def index(d, cites, papers, site, commit):
    t = d['totals']
    fields = sorted(d['fields'].items(), key=lambda x: -x[1]['lines'])
    big = fields[0][1]['lines']
    legend = ''.join(f'<li><span class="sw" style="background:{c}"></span>{E(n)}</li>' for n, c, _ in FAMILIES) + \
        f'<li><span class="sw" style="background:{OTHER[1]}"></span>{OTHER[0]}</li>'
    rows = ''
    for f, v in fields:
        col = fam(f)[1]
        rows += (f'<tr><td><span class="sw" style="background:{col}"></span><a href="https://github.com/google-deepmind/'
                 f'formal-papers/tree/{commit}/PaperLib/{E(f)}">{E(f)}</a></td><td class="n">{v["modules"]:,}</td>'
                 f'<td class="n">{v["theorems"]:,}</td><td class="n">{v["lines"]:,}</td><td class="bar"><span style="'
                 f'width:{100 * v["lines"] / big:.1f}%;background:{col}"></span></td></tr>')
    works = ''
    for i, w in enumerate(cites['top'][:25], 1):
        title = E(w['title'])
        link = f'<a href="{E(w["url"])}">{title}</a>' if w.get('url') else title
        au = E(', '.join(x for x in w['authors'] if x) + (' et al.' if w.get('more_authors') else ''))
        yr = f', {w["year"]}' if w.get('year') else ''
        works += f'<tr><td class="n">{i}</td><td>{link}<div class="by">{au}{yr}</div></td><td class="n">{w["modules"]:,}</td><td class="n">{len(w["fields"])}</td></tr>'
    hero = [('formalized papers', len(papers)), ('Lean modules in PaperLib', t['modules']), ('theorems and lemmas', t['theorems']),
            ('lines of Lean', t['lines']), ('definitions', t['defs']), ('books and papers cited', cites['distinct_works'])]
    heroes = ''.join(f'<div class="hero"><div class="num">{v:,}</div><div class="lab">{E(k)}</div></div>' for k, v in hero)
    datalist = ''.join(f'<option value="{E(n)}">' for n in sorted(d['areas']))
    panel = ('<h3>Pick an area</h3><p>Click a circle to see its numbers, the formalized papers that import it and the works it '
             'cites most. Drag a circle and the areas linked to it follow; scroll to zoom and drag the background to pan.</p>'
             '<p>A line joins two areas when modules in one import modules in the other; thicker lines mean more imports.</p>')
    body = f'''<h1>A map of PaperLib</h1>
<p>PaperLib is the shared Lean 4 library behind Google DeepMind's <a href="https://github.com/google-deepmind/formal-papers">formal-papers</a>: background theory written autonomously by AI systems so that {len(papers):,} research papers could be formalized on top of it. Every circle is one area of the library, sized by how much Lean it holds.</p>
<div class="heroes">{heroes}</div>
<div class="app"><div><div class="mapbox"><div class="toolbar"><input id="find" list="areas" placeholder="Find an area, e.g. Analysis/Sobolev" aria-label="Find an area">
<button id="zin" aria-label="Zoom in">+</button><button id="zout" aria-label="Zoom out">−</button><button id="reset">Reset</button></div>
<canvas id="map" aria-label="Interactive map of the areas of PaperLib"></canvas><div id="tip" hidden></div></div>
<ul class="legend">{legend}</ul></div>
<aside id="panel">{panel}</aside></div>
<datalist id="areas">{datalist}</datalist>
<figure><figcaption>Figure 1. The {len(d["areas"]):,} areas of PaperLib (the first two levels of its folder tree). Circle area grows with the lines of Lean in an area. Two areas are joined when modules of one import modules of the other at least three times, in the colour of the larger area. Positions come from ForceAtlas2 (LinLog mode); the map then runs a light spring simulation so you can pull areas around.</figcaption></figure>
<h2>The papers</h2>
<p>Every paper in the collection has its own Lean formalization on top of PaperLib. <a href="papers.html">Search all of them</a> by title, author, arXiv number, category or the PaperLib areas they import.</p>
<figure>{years_chart(papers)}<figcaption>Figure 2. Formalized papers by the year of the original paper. Each one records zero sorry in its formalization metadata.</figcaption></figure>
<h2>Fields</h2>
<table><thead><tr><th>Field</th><th class="n">Modules</th><th class="n">Theorems and lemmas</th><th class="n">Lines of Lean</th><th></th></tr></thead><tbody>{rows}</tbody></table>
<h2>What PaperLib cites most</h2>
<p>Each module carries annotations naming the books and papers it formalizes from. These are the works cited by the most modules, out of {cites["distinct_works"]:,} distinct works.</p>
<table><thead><tr><th class="n">#</th><th>Work</th><th class="n">Modules</th><th class="n">Fields</th></tr></thead><tbody>{works}</tbody></table>
<p class="note">Counted from <a href="https://github.com/google-deepmind/formal-papers/tree/{commit}">formal-papers at {commit[:9]}</a> and its year repositories. Declarations are counted from the source text (theorem and lemma keywords), not from a build. PaperLib's maintainers say the library was written by AI systems and that they expect mistakes: Lean checks each proof, not whether each statement says what it should.</p>'''
    open(os.path.join(site, 'index.html'), 'w').write(shell('A map of PaperLib',
        f"Every area of Google DeepMind's PaperLib, the AI-written Lean 4 library behind {len(papers):,} formalized papers, and what it cites.",
        body, MAP_JS))


def papers_page(papers, site):
    body = f'''<h1>Search {len(papers):,} formalized papers</h1>
<p>Type anything: words of a title, an author, an arXiv number, a category such as math.NT, a venue or a PaperLib area such as NumberTheory/Sieve. Each result links to the original paper and to its Lean formalization in Google DeepMind's formal-papers.</p>
<div class="search"><input id="q" type="search" placeholder="Search titles, authors, arXiv numbers, categories, areas…" aria-label="Search the formalized papers" autocomplete="off"></div>
<div id="info"></div><ol class="results" id="results"></ol><button class="btn" id="more" hidden>Show more</button>
<noscript><p>Search needs JavaScript. Without it, <a href="https://github.com/search?type=code&q=org%3Agoogle-deepmind+path%3Aformalization.yaml">search the formalizations on GitHub</a>.</p></noscript>'''
    open(os.path.join(site, 'papers.html'), 'w').write(shell(f'Search {len(papers):,} formalized papers',
        "Every paper formalized in Lean in Google DeepMind's formal-papers, with links to the paper and its formalization.",
        body, SEARCH_JS))


def main(summary, citations, papers_json, site):
    d = json.load(open(summary))
    cites = json.load(open(citations))
    papers = json.load(open(papers_json))['papers']
    commit = d['source']['commit']
    index(d, cites, papers, site, commit)
    papers_page(papers, site)
    print('site:', ', '.join(f'{f} {os.path.getsize(os.path.join(site, f)) / 1e6:.1f} MB' for f in sorted(os.listdir(site))
                             if os.path.isfile(os.path.join(site, f))))


if __name__ == '__main__':
    main(*sys.argv[1:5])
