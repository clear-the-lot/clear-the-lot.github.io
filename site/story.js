// The scroll story: a flat canvas for homes, records and the ask, and the permit pits (quarry.js) for everything about waiting.
const f = n => n.toLocaleString('en-US'), cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const num = v => (v[4] ? '' : v[3] < 20 ? '~' : '') + v[0].toFixed(1) + (v[4] ? '!' : '');
const src = v => v[5] === 'S' ? 'State report' : 'City portal';
const pct = c => { const [n, l] = c.r2; return n < 10 ? 'Not shown' : l && l / n < .01 ? '<1%' : Math.floor(l / n * 100) + '%'; };
const uncollected = c => c.t.some(t => t[2].startsWith('We have not collected city portal records'));
const whyNone = (c, s) => uncollected(c) ? 'not collected yet' : 'too few dates';

Promise.all(['data/cities.json', 'data/pits.json'].map(u => fetch(u).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r.json(); }))).then(([D, P]) => {
const $ = q => document.querySelector(q), still = matchMedia('(prefers-reduced-motion:reduce)').matches;
const T = ['#21776b', '#3fa394', '#5fcab7', '#7ff0d8'], WC = ['#7b4fc0', '#9f78cf', '#bd98dd', '#dcbce8', '#ffe2f6'];
const wc = m => WC[m < 3 ? 0 : m < 6 ? 1 : m < 9 ? 2 : m < 12 ? 3 : 4], rc = c => { const p = c.r2[1] / c.r2[0]; return p < .25 ? 0 : p < .75 ? 1 : p < .95 ? 2 : 3; };
const ic = { check: '<svg class="k" viewBox="0 0 18 18"><path d="M9 2L17 16H1Z" fill="#fff"/><path d="M9 7V11M9 13V14.5" stroke="#0d1117" stroke-width="2"/></svg>', way: '<svg class="k" viewBox="0 0 18 18"><circle cx="9" cy="9" r="7" fill="none" stroke="#fff" stroke-width="2"/><path d="M9 8V13M9 5V6.5" stroke="#fff" stroke-width="2"/></svg>', gap: '<svg class="k" viewBox="0 0 18 18"><rect x="2" y="2" width="14" height="14" fill="none" stroke="#9198a1" stroke-width="2" stroke-dasharray="3 2.6"/></svg>' };
const kn = { check: 'Check this', way: 'How this city records it', gap: 'What we are missing' };
document.querySelectorAll('[data-k]').forEach(e => e.innerHTML = ic[e.dataset.k] + kn[e.dataset.k]);
const day = s => new Date(s + 'T12:00').toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
const lost = f(D.reduce((a, c) => a + c.r2[0] - c.r2[1], 0));
const id = n => D.findIndex(c => c.n === n), slug = n => n.toLowerCase().replace(/ /g, '-');

// ---------- flat canvas: rings and seeded dots ----------
const cv = $('#map'), g = cv.getContext('2d');
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const inR = (r, x, y) => { let k = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) k = !k; return k; };
const homes = [], bk = [];
D.forEach((c, i) => { c.i = i;
  c.R = c.d.split('M').filter(Boolean).map(s => { const n = s.match(/-?[\d.]+/g).map(Number), p = []; for (let j = 0; j < n.length; j += 2) p.push([n[j], n[j + 1]]); return p; });
  const a = c.R.flat(), x0 = Math.min(...a.map(p => p[0])), x1 = Math.max(...a.map(p => p[0])), y0 = Math.min(...a.map(p => p[1])), y1 = Math.max(...a.map(p => p[1]));
  const put = () => { for (;;) { const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0); if (c.R.reduce((k, r) => k !== inR(r, x, y), false)) return [x, y]; } };
  for (let k = 0; k < Math.round(c.h / 20); k++) homes.push([...put(), rnd()]);
  const n = Math.round(c.r2[0] / 5), l = Math.round(c.r2[1] / 5); for (let k = 0; k < n; k++) bk.push([...put(), k < l ? 1 : 0, rnd()]); });
const hull = D.flatMap(c => c.R.flatMap(r => r.filter((_, i) => i % 6 === 0)));

// ---------- scenes: north is always up; every scroll position is a target the picture eases toward ----------
const MAX = 13, month = p => cl((p - .05) / .85) * MAX;
const base = { q: .5, top: 0, bot: 0, hA: 0, hp: 1, bA: 0, fall: 0, rise: 0, rA: 0, wA: 0, sp: 0, mA: 0 };
const flat = { hero: () => ({ q: .3, sp: 1, top: 760, hA: 1, rA: 1, wA: 1, mA: 1 }), homes: p => ({ q: .96 - p * .4, hA: 1, hp: cl(p * 1.7) }), paper: p => ({ q: .56, bA: cl(p * 3) }),
  fall: p => ({ q: .36, bA: 1, fall: cl(p * 1.6), rA: cl(p * 2.2), bot: 430 }), ask: p => ({ q: .36, bA: 1, fall: 1, rise: cl(p * 1.7 - .3), rA: 1, bot: 430 }) };
const Q = ['San Juan Capistrano', 'Fullerton', 'Irvine', 'Santa Ana'];
let sel = -1, tab = 1, cur = null, tgt = { ...base, ...flat.hero() }, name = 'hero', W, H, B, hits = [], raf = 0, quarry = null;
const pits = () => !(name in flat);
const secs = [...document.querySelectorAll('main section')], nav = [['top', 'All sheets'], ['homes', 'Homes'], ['record', 'Record'], ['wait', 'Wait'], ['types', 'Types'], ['quirks', 'Quirks'], ['ask', 'The ask'], ['cities', 'Your city']];
$('#nav').innerHTML = nav.map(([h, t], i) => `<a href="#${h}" aria-label="${t}, ${i + 1} of ${nav.length}"><span>${t}<i> ${i + 1} of ${nav.length}</i></span></a>`).join('');
const arr = D.filter(c => c.w[1][0] !== null).sort((a, b) => a.w[1][0] - b.w[1][0]), DB = { 1: 'many same-day records, not speed', 2: 'many dates fall after their report year', 4: 'file stops July 1, 2024' };
const pat = (w, fn) => { const c = document.createElement('canvas'); c.width = c.height = w; fn(c.getContext('2d')); return g.createPattern(c, 'repeat'); };
const hatch = pat(8, x => { x.fillStyle = '#161b22'; x.fillRect(0, 0, 8, 8); x.strokeStyle = '#9198a1'; x.lineWidth = 1.1; x.beginPath(); x.moveTo(-2, 2); x.lineTo(2, -2); x.moveTo(0, 8); x.lineTo(8, 0); x.moveTo(6, 10); x.lineTo(10, 6); x.stroke(); });

function aim() {
  const y = scrollY, m = y + innerHeight * .5; let s = secs[0]; for (const e of secs) if (e.offsetTop <= m) s = e;
  const p = cl((y - s.offsetTop) / Math.max(1, s.offsetHeight - innerHeight)); name = s.dataset.s;
  if (flat[name]) tgt = { ...base, ...flat[name](p) };
  const ids = nav.map(n => n[0]); let on = 0; secs.forEach(e => { if (e.offsetTop <= s.offsetTop && ids.includes(e.id)) on = ids.indexOf(e.id); });
  [...$('#nav').children].forEach((a, i) => { a.classList.toggle('on', i === on); i === on ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'); });
  $('#nav').hidden = y > $('footer').offsetTop - innerHeight * .5;
  $('#scene').classList.toggle('on', pits()); cv.classList.toggle('off', pits());
  if (quarry) quarry.set({ on: pits(), live: name === 'cities', mode: name === 'cities' ? tab : 1, t: name === 'wait' ? month(p) : quarry.END, city: name === 'cities' ? sel : name === 'types' ? id('Lake Forest') : name[0] === 'q' ? id(Q[+name[1]]) : -1 });
  if (name === 'wait') { const t = month(p); $('#clock').textContent = t.toFixed(1);
    const li = (a, b, c) => `<li><span>${a}</span><b>${b}</b><small>${c}</small></li>`;
    $('#led').innerHTML = (t >= MAX ? li(D.length - arr.length + ' areas not dug yet', '', 'We have not collected their portals, and the state report has too few dates.') : '') +
      arr.filter(c => c.w[1][0] <= t + 1e-9).reverse().slice(0, t >= MAX ? 3 : 4).map(c => { const v = c.w[1]; return li(c.n, num(v), `${src(v)}, ${f(v[3])} permits${v[4] ? '. Doubtful: ' + DB[v[4]] : ''}`); }).join(''); }
  if (!pits()) kick(); }
const kick = () => { if (!raf) raf = requestAnimationFrame(tick); };
function tick() { raf = 0; if (!cur || still) cur = { ...tgt }; let go = false; for (const k in tgt) { const d = tgt[k] - cur[k]; if (Math.abs(d) > .0008 * (Math.abs(tgt[k]) + 1)) { cur[k] += d * .13; go = true; } else cur[k] = tgt[k]; } draw(); if (go && !pits()) kick(); }

function draw() {
  const S = cur, k = Math.sqrt(1 - S.q * S.q), G = 240 * S.sp, lone = S.sp < .05;
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const [x, y] of hull) { x0 = Math.min(x0, x - 330); x1 = Math.max(x1, x - 330); y0 = Math.min(y0, (y - 330) * S.q); y1 = Math.max(y1, (y - 330) * S.q); }
  y0 -= S.top * k; y1 += S.bot * k; const s = Math.min(B.w / (x1 - x0), B.h / (y1 - y0)), ox = B.x + B.w / 2 - s * (x0 + x1) / 2, oy = B.y + B.h / 2 - s * (y0 + y1) / 2;
  const X = x => ox + s * (x - 330), Y = (y, z) => oy + s * ((y - 330) * S.q - z * k), sz = Math.max(1.4, 2.5 * s), hz = Math.max(3.4, sz);
  const path = (c, z) => { const p = new Path2D; for (const r of c.R) { r.forEach(([x, y], i) => i ? p.lineTo(X(x), Y(y, z)) : p.moveTo(X(x), Y(y, z))); p.closePath(); } return p; };
  g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0); g.fillStyle = '#0d1117'; g.fillRect(0, 0, W, H); g.lineJoin = 'round'; hits = []; const lab = [];
  const sheet = (z, al, fill, ln) => { g.globalAlpha = al; for (const c of D) { const p = path(c, z); g.fillStyle = fill(c); g.fill(p, 'evenodd'); g.strokeStyle = ln; g.lineWidth = 1.2; g.stroke(p); if (al > .5) hits.push([c.i, p]); } g.globalAlpha = 1; };
  const spot = (ds, z, al, col) => { g.globalAlpha = al; g.fillStyle = col; for (const d of ds) g.fillRect(X(d[0]) - sz / 2, Y(d[1], z) - sz / 2, sz, sz); g.globalAlpha = 1; };
  if (S.bA > .01 && S.fall > .01) {                                     // the missing sheet, below everything
    g.globalAlpha = S.fall * .6; g.strokeStyle = '#3d444d'; g.setLineDash([3, 4]); g.lineWidth = 1; for (const c of D) g.stroke(path(c, -430 * S.fall)); g.setLineDash([]); g.globalAlpha = 1; g.fillStyle = '#fff';
    for (const d of bk) if (!d[2] && S.rise * 1.8 - d[3] * .8 <= 0) { const t = cl(S.fall * 1.7 - d[3] * .7); g.fillRect(X(d[0]) - sz / 2, Y(d[1], -430 * t * t) - sz / 2, sz, sz); }
    if (S.rise < .5 && S.fall > .8) lab.push([X(330), oy + s * y1, lost + ' permits, no application matched', 9]); }
  sheet(0, 1, () => '#161b22', '#3d444d');
  if (S.hA > .01) { spot(homes.filter(d => d[2] <= S.hp), 0, S.hA, '#c9d1d9');
    if (lone) { g.fillStyle = '#fff'; for (const d of homes) { const t = (S.hp - d[2]) / .12; if (t < 0 && t > -1) g.fillRect(X(d[0]), Y(d[1], t * t * 160), sz, sz); } } }
  if (S.rA > .01) { sheet(G, S.rA, c => c.r2[0] < 10 ? hatch : T[rc(c)], '#0d1117');
    if (S.rA > .6) for (const c of D) if (c.r2[0] >= 10) lab.push([X(c.x), Y(c.y, G), pct(c), c.r / 10 + (c.r2[0] > 400 ? 3 : 0)]); }
  if (S.bA > .01) { spot(bk.filter(d => d[2]), 0, S.bA, S.rA > .4 ? '#0d1117' : '#fff'); if (S.fall < .02) spot(bk.filter(d => !d[2]), 0, S.bA, '#fff');
    if (S.rise > .01) { g.strokeStyle = '#fff'; g.lineWidth = 1; for (const d of bk) if (!d[2]) { const e = cl(S.rise * 1.8 - d[3] * .8); if (e > 0) g.strokeRect(X(d[0]) - hz / 2, Y(d[1], -430 * (1 - e)) - hz / 2, hz, hz); } } }
  if (S.wA > .01 && !lone) { const z = 2 * G; g.globalAlpha = S.wA;       // the wait sheet: every city dug down by its months
    for (const c of D) { const v = c.w[1], no = v[0] === null, p = path(c, z), col = no ? hatch : v[5] === 'S' ? '#9aa0a8' : wc(v[0]);
      if (no) { g.fillStyle = hatch; g.fill(p, 'evenodd'); } else { g.save(); g.clip(p, 'evenodd'); g.fillStyle = '#2c1a4a'; g.fill(p, 'evenodd'); g.fillStyle = col; g.fill(path(c, z - v[0] * 2), 'evenodd'); g.restore(); lab.push([X(c.x), Y(c.y, z - v[0] * 2), num(v) + (v[5] === 'S' ? ' state' : ''), c.r / 10]); }
      g.strokeStyle = '#0d1117'; g.lineWidth = 1.2; g.stroke(p); hits.push([c.i, p]); } g.globalAlpha = 1; }
  if (S.mA > .01 && !lone) { const z = 3 * G; g.globalAlpha = S.mA; g.strokeStyle = '#3d444d'; g.lineWidth = 1; for (const c of D) g.stroke(path(c, z));
    g.fillStyle = '#fff'; for (const c of D) if (c.t.some(t => t[0] === 'check')) { const x = X(c.x), y = Y(c.y, z), r = Math.max(5, 9 * s); g.beginPath(); g.moveTo(x, y - r); g.lineTo(x + r, y + r * .8); g.lineTo(x - r, y + r * .8); g.fill(); } g.globalAlpha = 1;
    if (S.sp > .5) ['Homes', 'Record on file', 'Months to permit', 'Things to check'].forEach((t, i) => lab.push([X(-20), Y(560, i * G), t, 99])); }
  const min = W < 900 ? 13 : 14, done = []; lab.sort((p, q) => q[3] - p[3]); g.textBaseline = 'middle';
  for (let [x, y, t, w] of lab) { const fs = w >= 99 ? 17 : w > 6 ? min + 3 : min; g.font = `700 ${fs}px Gabarito, sans-serif`; g.textAlign = w >= 99 ? 'left' : 'center'; const tw = g.measureText(t).width;
    if (w === 9) y = Math.min(y, H - 14); const l = w >= 99 ? x : x - tw / 2, b = [l - 3, y - fs * .6, l + tw + 3, y + fs * .6];
    if (done.some(d => b[0] < d[2] && b[2] > d[0] && b[1] < d[3] && b[3] > d[1])) continue; done.push(b); g.strokeStyle = '#0d1117'; g.lineWidth = 5; g.strokeText(t, x, y); g.fillStyle = '#fff'; g.fillText(t, x, y); } }

function size() { W = document.documentElement.clientWidth; H = cv.clientHeight; cv.width = W * devicePixelRatio; cv.height = H * devicePixelRatio;
  B = W >= 900 ? { x: W * .4, y: H * .07, w: W * .54, h: H * .86 } : { x: 22, y: 26, w: W - 84, h: H * .58 - 52 }; if (quarry) quarry.size(); aim(); kick(); }

// ---------- one city ----------
// what each wait measures: [name, in general, from the city portal, from the state report, what is counted]. The long version is #how in index.html.
const LATE = 'From the day the city called the housing application complete to ', ST = [
  ['Application', 'From planning application to planning approval. Includes time waiting on the applicant. Many homes skip this step.', 'From planning application to planning approval. Includes time waiting on the applicant.', LATE + 'planning approval. Time before that is not counted.', 'planning applications'],
  ['Issued', 'From permit application to building permit. Includes the applicant’s time fixing plans. State figures start at the housing application instead.', 'From permit application to building permit. Includes the applicant’s time fixing plans.', LATE + 'the building permit. It can include planning approval, so do not compare it with a portal figure.', 'permits'],
  ['Finalized', 'From building permit to finished home. Mostly construction time.', 'From building permit to the final date in the city portal. Mostly construction time.', 'From building permit to the day the home was ready to live in. Mostly construction time.', 'permits']];
const WHY = { 1: 'Doubtful: many records show both steps on one day or almost. ', 2: 'Doubtful: many dates fall after their report year. ', 4: 'Doubtful: our file for this city stops on July 1, 2024. ' };
const tag = x => `<span class="tag ${x}">${x === 'S' ? 'State report' : 'City portal'}</span>`;
const cuts = (list, ov) => `<div class="cuts">${list.map(x => { const N = Math.max(1, Math.ceil(x[1])); return `<div class="cut"><b>${x[4] < 20 ? '~' : ''}${x[1].toFixed(1)}</b>${x[0]}<span class="m">${f(x[4])} permits</span><div style="margin-top:auto"><div class="pit ${x[6] ? '' : 'no'}">${Array.from({ length: N }, (_, k) => `<i style="height:${(Math.min(1, x[1] - k) * 11).toFixed(1)}px;width:${100 - 62 * k / N}%;background:${wc(k + .5)}"></i>`).join('')}${ov[0] === null ? '' : `<u style="top:${ov[0] * 11}px"></u>`}</div></div></div>`; }).join('')}</div>`;
const lf = D[id('Lake Forest')]; $('#lf').innerHTML = cuts(lf.b.filter(x => x[6]), lf.w[1]);
function card() {
  const c = D[sel], s = Math.min(tab, 2), v = c.w[s], none = v[0] === null, big = Math.max(...c.ty.map(x => x[1])), [n, l, late, tot] = c.r2;
  const why = (v, k) => v[0] === null ? (uncollected(c) ? 'We have not collected this city’s portal yet, and the state report has ' : 'We have ') + (v[3] ? `only ${v[3]} usable ${v[3] === 1 ? 'record' : 'records'}` : 'no usable dates') + ', so no figure is shown.' : (WHY[v[4]] || (v[3] < 20 ? 'Preliminary. ' : '')) + `${f(v[3])} ${v[5] === 'S' ? 'projects' : ST[k][4]}, middle half ${v[1].toFixed(1)} to ${v[2].toFixed(1)} months.`;
  const full = c.b.filter(x => x[6]).sort((a, b) => a[1] - b[1]), lo = full[0], hi = full[full.length - 1], state = c.b.some(x => x[5] === 'state');
  $('#city').innerHTML = `<button type="button" class="txt" id="up">Climb back out</button><h2 tabindex="-1">${c.n}</h2><p class="m">${c.u.P ? `City portal records collected ${day(c.u.P)}. ` : ''}State report downloaded ${day(c.u.S)}.</p>` +
    (tab === 3 ? `<div class="big" style="color:var(--teal)">${n < 10 ? '<span>Too few permits to show a share</span>' : pct(c).replace('<', '&lt;') + '<span>of backyard-unit permits have an application on file</span>'}</div>`
      : `<div class="big ${none ? 'u' : ''}">${none ? (uncollected(c) ? 'Not dug yet' : 'Too few dates') : num(v) + '<span>months, all housing types</span>'}</div><p>${none ? '' : tag(v[5])}${why(v, s)}</p><p class="m clock">${v[5] === 'S' ? ST[s][3] : s === 1 && c.k ? c.k + ' Includes the applicant’s time fixing plans.' : ST[s][2]} <a href="#how-${ST[s][0].toLowerCase()}">How we define it</a></p>`) +
    `<h3>All three waits</h3><div class="waits">${ST.map((q, k) => `<div><b>${c.w[k][0] === null ? 'Not shown' : num(c.w[k])}</b>${q[0]}<p class="m">${c.w[k][0] === null ? '' : tag(c.w[k][5])}${why(c.w[k], k)}</p></div>`).join('')}${c.o ? `<div><b>${f(c.o)}</b>Still waiting for a permit<p class="m">${tag('P')}Open applications, in no median.</p></div>` : ''}</div>` +
    `<h3>Quirks in this record</h3><ul class="nt">${c.t.map(x => `<li>${ic[x[0]]}<div><b>${kn[x[0]]}</b>${x[2]} <span class="m">${x[1]}</span></div></li>`).join('')}</ul>` +
    `<h3>${f(c.h)} homes permitted</h3><div class="sizes">${[...c.ty].sort((a, b) => b[1] - a[1]).map(x => `<div style="font-size:${Math.max(17, 84 * Math.sqrt(x[1] / big)).toFixed(0)}px">${f(x[1])}<span>${x[0]}</span></div>`).join('')}</div><p class="m" style="margin-top:12px">${tag('S')}2018 to 2025. Bigger numerals mean more homes.</p>` +
    (c.b.length ? `<h3>${c.v && c.v[1] ? 'How deep depends on what gets built' : 'Months to a permit, by type'}</h3>${cuts(c.b, c.w[1])}<p class="m">${tag('P')}Each step is one month. Dashed line: all types. ${state ? 'Types use the state’s label. ' : ''}${c.b.some(x => !x[6]) ? 'Outlined: not compared (few permits, one batch, or type unclear). ' : ''}${full.length > 1 ? `${lo[0]} take ${lo[1].toFixed(1)} months and ${hi[0].toLowerCase()} ${hi[1].toFixed(1)}.` : 'Not enough data to compare types.'}</p>` : '<p class="m" style="margin-top:24px">We cannot split this city’s waits by type yet.</p>') +
    `<h3>Dates on file</h3><p>${tag('S')}${n < 10 ? 'Too few backyard-unit permits to show a share. ' : `We matched ${f(l)} of ${f(n)} backyard-unit permits since 2021 to an application. `}${f(late)} of ${f(tot)} dates fall after their report year.</p>` +
    `<h3>Take the data</h3><div class="files">${file(c, 'totals', 'permit-totals', 'city totals', 'City totals')}${file(c, 'state-records', 'state-permit-records', 'state permit records', 'State permit records')}</div>`;
  $('#up').onclick = () => open(-1); }
function lead() { const none = tab < 3 ? D.filter(c => c.w[tab][0] === null) : [], un = none.filter(uncollected).length, few = none.length - un;
  $('#say').textContent = tab === 3 ? `Each light is one backyard-unit permit issued since 2021. The ${lost} we could not match to an application go out. Some gaps may be matches we missed.` : `${ST[tab][1]} ${un ? `${un} flat areas are places we have not collected yet. ` : ''}${few ? `${few} more ${few === 1 ? 'has' : 'have'} too few dates.` : ''}`;
  $('#key').hidden = tab === 3; [...$('#tabs').children].forEach((b, i) => b.setAttribute('aria-pressed', i === tab)); }
function open(i, keep) { const was = sel; sel = i; $('#find').value = i; $('#city').hidden = i < 0; $('#cities').classList.toggle('one', i >= 0); if (i >= 0) card();
  if (!keep) { const h = i < 0 ? 'cities' : slug(D[i].n); if (location.hash !== '#' + h) history.replaceState(null, '', '#' + h); }
  scrollTo({ top: $('#cities').offsetTop, behavior: 'auto' }); aim();
  if (i >= 0) $('#city h2').focus({ preventScroll: true }); else if (was >= 0) $('#find').focus({ preventScroll: true }); }
$('#key').innerHTML = [['linear-gradient(90deg,#4a2f78,#9f78cf,#ffe2f6)', 'Purple rock: the city’s own permit portal. Paler is deeper'], ['linear-gradient(90deg,#4b5058,#9aa0a8,#eceef1)', 'Gray rock: state report, where we have no portal figure'], ['repeating-linear-gradient(115deg,#9f78cf 0 5px,#0d1117 5px 7px,#7b4fc0 7px 10px,#0d1117 10px 12px)', 'Rubble and “!”: dates we doubt'], ['repeating-linear-gradient(135deg,#1e222a 0 5px,#788090 5px 6.5px)', 'Flat and striped: not dug. The gap is in our collection or the dates are too few'], ['radial-gradient(circle at 4px 4px,#fff 1.4px,transparent 2px) 0 0/8px 7px', 'One light: about 10 homes, 2018 to 2025, not an address']].map(([b, t]) => `<li><i style="background:${b}"></i>${t}</li>`).join('');
$('#tabs').innerHTML = [...ST.map(s => s[0]), 'Paper trail'].map((t, i) => `<button type="button" id="tab${i}">${t}</button>`).join('');
$('#tabs').onclick = e => { const b = e.target.closest('button'); if (!b) return; tab = [...$('#tabs').children].indexOf(b); lead(); if (sel >= 0) card(); aim(); };
$('#find').insertAdjacentHTML('beforeend', D.map((c, i) => [c.n, i]).sort((a, b) => a[0].localeCompare(b[0])).map(([n, i]) => `<option value="${i}">${n}</option>`).join(''));
$('#find').onchange = e => open(+e.target.value);
const DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 10.5l5 5 5-5M4 16v4h16v-4"/></svg>';
// Plain links to ready-made files, so saving works in every browser. GoatCounter reads the click name.
const file = (c, kind, name, what, label = '') => `<a class="dl" href="downloads/${kind}/${slug(c.n)}-${name}.csv" download title="Download ${what}" aria-label="Download ${what}, ${c.n}, CSV" data-goatcounter-click="download/${kind}/${slug(c.n)}">${DOWN}${label}</a>`;
$('#tb').innerHTML = D.map((c, i) => `<tr><th scope="row"><button type="button" data-c="${i}">${c.n}</button></th><td>${file(c, 'totals', 'permit-totals', 'city totals')}<small>Totals</small></td><td>${file(c, 'state-records', 'state-permit-records', 'state permit records')}<small>State</small></td><td class="n">${f(c.h)}</td><td class="n">${pct(c).replace('<', '&lt;')}</td>${c.w.map(v => `<td class="n">${v[0] === null ? '<span class="m">Not shown</span>' : num(v)}${v[0] !== null && v[5] === 'S' ? '<small>state</small>' : ''}</td>`).join('')}<td>${c.u.P ? day(c.u.P) : 'None'}</td></tr>`).join('');
$('#tb').onclick = e => { const b = e.target.closest('[data-c]'); if (b) open(+b.dataset.c); };

// ---------- names, links and accounts come from settings.js ----------
document.querySelectorAll('[data-credit]').forEach(e => { const a = Object.assign(document.createElement('a'), { href: SETTINGS.creditUrl, textContent: SETTINGS.creditName });
  e.append(SETTINGS.siteName + ' is an independent project', ...(SETTINGS.creditName ? [' by ', a] : []), '. It is not affiliated with any city, the county or the state.'); });
for (const [q, url] of [['#form', SETTINGS.correctionsForm], ['#issues', SETTINGS.issues]]) if (url) { $(q).href = url; $(q).hidden = false; $('#corrections').hidden = false; }
if (SETTINGS.goatcounter) { $('#counts').hidden = false; document.body.append(Object.assign(document.createElement('script'), { async: true, src: 'https://gc.zgo.at/count.js' }));
  document.body.lastChild.dataset.goatcounter = `https://${SETTINGS.goatcounter}.goatcounter.com/count`; }
addEventListener('keydown', e => { if (e.key === 'Escape' && sel >= 0) open(-1); });

// ---------- flat map: hover or tap names a city ----------
const tip = $('#tip'), at = e => { g.setTransform(1, 0, 0, 1, 0, 0); for (let i = hits.length - 1; i >= 0; i--) if (g.isPointInPath(hits[i][1], e.clientX, e.clientY, 'evenodd')) return hits[i][0]; return -1; };
const show = e => { const i = at(e); tip.hidden = i < 0; if (i < 0) return; const c = D[i], v = c.w[1]; tip.innerHTML = `<b>${c.n}</b>${f(c.h)} homes permitted<br>${pct(c).replace('<', '&lt;')} on file<br>${v[0] === null ? 'Wait ' + whyNone(c) : num(v) + ' months to permit, ' + src(v).toLowerCase()}`;
  tip.style.left = Math.max(8, Math.min(W - tip.offsetWidth - 8, e.clientX + 14)) + 'px'; tip.style.top = Math.max(8, Math.min(H - tip.offsetHeight - 8, e.clientY + 14)) + 'px'; };
cv.onpointermove = e => { if (e.pointerType === 'mouse') show(e); }; cv.onclick = show; cv.onpointerleave = () => tip.hidden = true;

lead(); size(); document.fonts.ready.then(kick);
addEventListener('scroll', () => { tip.hidden = true; aim(); }, { passive: true }); addEventListener('resize', size);
const jump = () => { const i = D.findIndex(c => '#' + slug(c.n) === location.hash); if (i >= 0) open(i, true); }; addEventListener('hashchange', jump);
// the story, city cards and table still work where a browser has no WebGL, so say so instead of leaving a hole
setTimeout(() => { if (document.createElement('canvas').getContext('webgl')) quarry = Quarry(D, P, { open, still });
  else $('#labels').innerHTML = '<p style="padding:20vh 24px 0 46%">This browser cannot draw the 3D pits. The figures beside this and in the table below are the same.</p>';
  aim(); jump(); document.documentElement.dataset.ready = 1; });
window.__q = { t: () => quarry.t(), at: n => quarry.at(id(n)), view: () => quarry.view(), ms: () => quarry.ms() };
window.__idle = () => new Promise(r => { let k = 0; const w = () => { k = raf || quarry.busy() ? 0 : k + 1; k > 6 ? r() : requestAnimationFrame(w); }; w(); });
}).catch(e => { console.error(e);          // say so, rather than leave an empty map
  document.querySelector('main').insertAdjacentHTML('afterbegin', '<p id="failed" role="alert">The figures did not load. Please reload the page.</p>'); });
