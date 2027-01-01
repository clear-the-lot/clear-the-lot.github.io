// The permit pits, from the "Orange County permit pits" wireframe. One terrace is one month of median wait.
// The story scrubs it by scroll; the city section lets people open any pit. Ground that was never dug stays flat and hatched.
function Quarry(C, P, { open, still }) {
  const $ = id => document.getElementById(id), S = 4, END = 24, TRAIL = 3;       // S: ground units per month
  let mode = 1, shown = 1, city = -1, live = false, scrub = true, t = 0, tGoal = 0, cut = 0, cutGoal = 0, focus = 0, need = false, last = 0, hover = -1, on = false, lit = '', slow = 16, run = 0;
  const sun = { x: -.75, y: .55 }, sunGoal = { ...sun };
  const wake = () => { if (!need && on) { need = true; run = 0; last = performance.now(); requestAnimationFrame(tick); } };
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(26, 1, 10, 6000);
  const gl = new THREE.WebGLRenderer({ antialias: true });
  gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.outputEncoding = THREE.sRGBEncoding; gl.setClearColor('#0d1117');
  gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.shadowMap.autoUpdate = false;
  $('scene').prepend(gl.domElement); gl.domElement.setAttribute('aria-hidden', 'true');
  const key = new THREE.DirectionalLight('#fff1fb', 1.5); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0012; key.shadow.normalBias = .25;
  Object.assign(key.shadow.camera, { left: -420, right: 420, top: 420, bottom: -420, near: 10, far: 2400 });
  scene.add(key, key.target, new THREE.HemisphereLight('#a89ad0', '#1a1030', .42));

  const U = { uT: { value: 0 }, uSel: { value: -1 }, uHov: { value: -1 }, uFocus: { value: 0 }, uFlat: { value: 0 }, uPx: { value: 1 }, uCut: { value: 0 } };
  const sink = `transformed.y = position.y - max(min(aD, uT), uFlat > .5 ? 0. : -9.) * ${S.toFixed(1)};`;
  const patch = m => { m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = 'attribute float aD, aS, aC; uniform float uT, uFlat; varying float vD, vS, vC; varying vec3 vP;\n' + s.vertexShader.replace('#include <begin_vertex>',
      `#include <begin_vertex>\n${sink} vD = min(aD, uT); vS = aS; vC = aC; vP = transformed;`);
    s.fragmentShader = `uniform float uSel, uHov, uFocus, uFlat; varying float vD, vS, vC; varying vec3 vP;
      vec3 hx(float r, float g, float b){ return pow(vec3(r, g, b) / 255., vec3(2.2)); }
      float h3(vec3 p){ return fract(sin(dot(p, vec3(12.99, 78.23, 37.72))) * 43758.5); }
      float ns(vec3 p){ vec3 i = floor(p), u = fract(p); u = u*u*(3.-2.*u);
        return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),u.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),u.x),u.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),u.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),u.x),u.y),u.z); }
      vec3 rock(float d, float s){
        vec3 top = hx(30., 25., 41.);
        vec3 a = s > .5 ? hx(62., 66., 74.) : hx(70., 40., 128.), b = s > .5 ? hx(112., 117., 126.) : hx(128., 84., 196.), c = s > .5 ? hx(164., 169., 177.) : hx(189., 140., 226.), e = s > .5 ? hx(200., 204., 210.) : hx(226., 180., 236.), g = s > .5 ? hx(236., 238., 242.) : hx(255., 222., 246.);
        if (d < 1.) return mix(top, a, smoothstep(0., 1., d));
        if (d < 4.5) return mix(a, b, (d - 1.) / 3.5);
        if (d < 7.5) return mix(b, c, (d - 4.5) / 3.);
        if (d < 10.5) return mix(c, e, (d - 7.5) / 3.);
        return mix(e, g, min(1., (d - 10.5) / 3.)); }\n` + s.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        float grain = .72 + .36 * ns(vP * vec3(.9, 3.5, .9)) + .2 * ns(vP * 4.);
        vec3 R = rock(vD, vS);
        if (vS > 2.5) R = mix(hx(30., 34., 42.), hx(120., 128., 140.), uFlat > .5 ? 0. : step(.8, fract((vP.x + vP.z) * .16)));
        if (vC < -1.5) R = mix(hx(44., 34., 62.), hx(13., 17., 23.), smoothstep(0., 50., -vP.y));
        float dim = uSel > -.5 && abs(vC - uSel) > .5 ? 1. - .72 * uFocus : 1.;
        if (uHov > -.5 && abs(vC - uHov) < .5) dim *= 1.35;
        diffuseColor.rgb = R * grain * dim * mix(1., .42, uFlat);`)
      .replace('#include <emissivemap_fragment>', `totalEmissiveRadiance += diffuseColor.rgb * (vS > 1.5 || vC < -1.5 ? 0. : .1 + .3 * smoothstep(1., 11., vD));`); };
    return m; };
  const mat = patch(new THREE.MeshStandardMaterial({ roughness: .82, metalness: .05, side: THREE.DoubleSide }));
  const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  depth.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = 'attribute float aD; uniform float uT, uFlat;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + sink); };

  const rnd = (seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647)(20261230);
  const hash = (x, y, k) => { const q = Math.sin(x * 12.9898 + y * 78.233 + k * 37.7) * 43758.5453; return q - Math.floor(q) - .5; };
  const inside = ([x, y], r) => { let o = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) o = !o; return o; };
  const CX = 330, CY = 338;

  function mesh() { const a = { p: [], d: [], s: [], c: [] };
    a.v = (x, y, h, d, s, c) => { a.p.push(x - CX, h, y - CY); a.d.push(d); a.s.push(s); a.c.push(c); };
    a.make = () => { const g = new THREE.BufferGeometry(), n = [];
      g.setAttribute('position', new THREE.Float32BufferAttribute(a.p, 3));
      for (const [k, q] of [['aD', a.d], ['aS', a.s], ['aC', a.c]]) g.setAttribute(k, new THREE.Float32BufferAttribute(q, 1));
      const y = i => a.p[i * 3 + 1] - a.d[i] * S, A = new THREE.Vector3(), B = new THREE.Vector3(), O = new THREE.Vector3();   // normals of the finished ground
      for (let i = 0; i < a.d.length; i += 3) { O.set(a.p[i*3], y(i), a.p[i*3+2]); A.set(a.p[i*3+3], y(i+1), a.p[i*3+5]).sub(O); B.set(a.p[i*3+6], y(i+2), a.p[i*3+8]).sub(O); A.cross(B).normalize(); for (let j = 0; j < 3; j++) n.push(A.x, A.y, A.z); }
      g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); return g; };
    return a; }
  function floor(a, outer, holes, dep, s, c, tri) {
    const V = r => r.map(p => new THREE.Vector2(p[0], p[1])), all = [outer, ...holes].flat();
    for (let q of THREE.ShapeUtils.triangulateShape(V(outer), holes.map(V))) {
      const [i, j, k] = q.map(z => all[z]);
      if ((j[0]-i[0]) * (k[1]-i[1]) - (j[1]-i[1]) * (k[0]-i[0]) > 0) q = [q[0], q[2], q[1]];      // face up
      for (const z of q) a.v(all[z][0], all[z][1], 0, dep(all[z]), s, c);
      if (tri) tri.push([i, j, k, dep(i)]);
    } }
  function wall(a, ring, up, down, s, c) {
    let ar = 0; ring.forEach((p, i) => { const q = ring[(i + 1) % ring.length]; ar += p[0] * q[1] - q[0] * p[1]; });
    const r = ar > 0 ? ring : [...ring].reverse();
    r.forEach((p, i) => { const q = r[(i + 1) % r.length];
      for (const [z, k] of [[p, up], [q, up], [q, down], [p, up], [q, down], [p, down]]) a.v(z[0], z[1], 0, k(z), s, c); }); }

  function dots(rows) {   // rows: x, y, depth, month it lights, on file, city
    const g = new THREE.BufferGeometry(), at = (n, k, w = 1) => g.setAttribute(n, new THREE.Float32BufferAttribute(rows.flatMap(k), w));
    at('position', r => [r[0] - CX, 0, r[1] - CY], 3); at('aD', r => [r[2]]); at('aW', r => [r[3]]); at('aOn', r => [r[4]]); at('aC', r => [r[5]]); at('aR', () => [rnd()]); return g; }
  const spark = trail => new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aD, aW, aOn, aC, aR; uniform float uT, uPx, uCut, uSel, uFocus; varying vec4 vK;
      void main(){ vec3 p = position; p.y = .9 - min(aD, uT) * ${S.toFixed(1)}; vec4 m = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * m;
      ${trail ? `float dead = (1. - aOn) * step(aR, uCut); vK = mix(vec4(.5, 1., .88, .95), vec4(.55, .5, .62, .2), dead); float z = mix(1.5, 1., dead);`
              : `float lit = aW < 0. ? .3 : step(aW, uT + .001); vK = mix(vec4(.6, .55, .75, .16), vec4(1., .95, 1., .95), lit); float z = mix(.9, 1.5, lit);`}
      if (uSel > -.5 && abs(aC - uSel) > .5) vK.a *= 1. - .85 * uFocus;
      gl_PointSize = clamp(z * uPx / -m.z, 1.6, 9.); }`,
    fragmentShader: `varying vec4 vK; void main(){ float d = length(gl_PointCoord - .5) * 2.; float a = smoothstep(1., .35, d); if (a < .01) discard; gl_FragColor = vec4(vK.rgb, vK.a * a); }` });

  function scatter(tris, n, row) { let sum = 0; const cum = tris.map(([a, b, c]) => sum += Math.abs((b[0]-a[0]) * (c[1]-a[1]) - (b[1]-a[1]) * (c[0]-a[0])));
    return Array.from({ length: n }, (_, i) => { const q = rnd() * sum; let lo = 0, hi = cum.length - 1; while (lo < hi) { const m = lo + hi >> 1; cum[m] < q ? lo = m + 1 : hi = m; }
      let u = rnd(), v = rnd(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const [a, b, c, d] = tris[lo]; return row(a[0] + u * (b[0]-a[0]) + v * (c[0]-a[0]), a[1] + u * (b[1]-a[1]) + v * (c[1]-a[1]), d, i); }); }

  function dig(s) {
    const a = mesh(), lights = [], trail = [], zero = () => 0;
    for (const p of P.tops[s]) floor(a, p[0], p.slice(1), zero, 0, -1);
    for (const p of P.land) for (const r of p) r.forEach((u, i) => { const v = r[(i + 1) % r.length]; for (const [z, h] of [[u, 0], [u, -60], [v, -60], [u, 0], [v, -60], [v, 0]]) a.v(z[0], z[1], h, 0, 0, -2); });
    C.forEach((c, i) => {
      const w = c.w[s], L = P.pits[s][i], none = w[0] === null, rough = w[4] && !none, src = none ? 2 : w[5] === 'S' ? 1 : 0, tri = [];
      const at = k => k < 0 || none ? zero : p => Math.min(k + 1, w[0]) + (rough ? hash(p[0], p[1], k) * 1.7 : 0);
      L.forEach((region, k) => {
        const next = L[k + 1] || [];
        if (!none) for (const p of region) for (const r of p) wall(a, r, at(k - 1), at(k), src, i);
        if (none) { for (const p of region) floor(a, p[0], p.slice(1), zero, 3, i, tri); return; }   // not dug: a flat lid
        for (const p of region) {
          const kids = next.filter(q => inside(q[0][0], p[0])), isles = kids.flatMap(q => q.slice(1));
          floor(a, p[0], [...p.slice(1).filter(h => !isles.some(o => inside(h[0], o))), ...kids.map(q => q[0])], at(k), src, i, tri);
          for (const o of isles) floor(a, o, p.slice(1).filter(h => inside(h[0], o)), at(k), src, i, tri);
        } });
      lights.push(...scatter(tri, Math.max(1, Math.round(c.h / 10)), (x, y, d) => none ? [x, y, 0, -1, 0, i] : [x, y, d, w[0], 0, i]));
      trail.push(...scatter(tri, c.r2[0], (x, y, d, n) => [x, y, d, 0, n < c.r2[1] ? 1 : 0, i]));
    });
    return { ground: a.make(), lights: dots(lights), trail: dots(trail) };
  }
  const cache = {}, geo = s => cache[s] = cache[s] || dig(s);
  const ground = new THREE.Mesh(geo(1).ground, mat); ground.customDepthMaterial = depth; ground.castShadow = ground.receiveShadow = true;
  const lights = new THREE.Points(geo(1).lights, spark(false)), trail = new THREE.Points(geo(1).trail, spark(true)); trail.visible = false;
  for (const o of [ground, lights, trail]) { o.frustumCulled = false; scene.add(o); }

  // ---------- labels ----------
  $('labels').innerHTML = C.map((c, i) => `<button type="button" data-c="${i}"></button>`).join('');
  const tags = [...$('labels').children];
  function relabel() { C.forEach((c, i) => { const v = c.w[Math.min(shown, 2)], b = tags[i], tr = shown === TRAIL, few = c.r2[0] < 10, none = tr ? few : v[0] === null;
    const n = tr ? pct(c).replace('<', '&lt;') : none ? '' : num(v), sub = none ? (tr ? 'too few permits' : whyNone(c, shown)) : !tr && v[5] === 'S' ? 'state' : '';
    b.innerHTML = (none ? '<i class="un"></i>' : n) + `<small><span>${c.n}<br></span>${sub}</small>`; b.className = none ? 'v' : !tr && v[5] === 'S' ? 's' : '';
    b.setAttribute('aria-label', c.n + ', ' + (none ? sub : tr ? n + ' on file' : num(v) + ' months, ' + src(v).toLowerCase())); }); }

  // ---------- camera ----------
  const view = { x: 0, z: 0, r: 300, el: 1, ox: 0, oy: 0 }, goal = { ...view }; let W = 1, H = 1;
  const box4 = P.pits[1].map(L => { const q = L[0].flatMap(p => p[0]), X = q.map(p => p[0]), Y = q.map(p => p[1]), a = Math.min(...X), b = Math.max(...X), c = Math.min(...Y), d = Math.max(...Y); return [(a + b) / 2, (c + d) / 2, (b - a) / 2, (d - c) / 2]; });
  // free is where the reader has zoomed or dragged to; null means the framing the page chose
  let free = null, saved = null, full = { x: 8, z: 14, r: 300 };
  const X0 = Math.min(...box4.map(b => b[0] - b[2])) - CX, X1 = Math.max(...box4.map(b => b[0] + b[2])) - CX, Z0 = Math.min(...box4.map(b => b[1] - b[3])) - CY, Z1 = Math.max(...box4.map(b => b[1] + b[3])) - CY, CLOSE = 13;
  // never let the map be dragged out to empty sea: the middle of the view stays on or near land
  const shore = P.land.map(p => p[0]);
  function ashore() { const p = [free.x + CX, free.z + CY]; if (!zoomed() || shore.some(q => inside(p, q))) return; let m = 1e9, n; for (const q of shore) for (const v of q) { const d = Math.hypot(v[0] - p[0], v[1] - p[1]); if (d < m) { m = d; n = v; } }
    const k = Math.min(1, free.r * .25 / m); free.x = n[0] - CX + (p[0] - n[0]) * k; free.z = n[1] - CY + (p[1] - n[1]) * k; }
  const zoomed = () => !!free && free.r < full.r * .985, near1 = r => cl((r / full.r - .1) / .9);
  function aim(jump) {
    const wide = innerWidth >= 900, L = wide ? .4 * W : 0, w = W - L, b = box4[city];
    full = { x: 8, z: 14, r: Math.max(300, 338 / (w / H)) };
    if (live && free) { free.r = cl(free.r, CLOSE, full.r); const k = 1 - free.r / full.r, lim = (v, a, b, m) => cl(v, m + (a - m) * k, m + (b - m) * k);      // the closer in, the further you can go
      free.x = lim(free.x, X0, X1, full.x); free.z = lim(free.z, Z0, Z1, full.z); ashore(); Object.assign(goal, free, { el: .86 + .16 * near1(free.r) }); }
    else if (b) Object.assign(goal, { x: b[0] - CX, z: b[1] - CY + 3, r: Math.max(live ? 13 : 34, b[2] * (live ? 1.12 : 1.9) / Math.min(1, w / H), b[3] * (live ? 1.12 : 1.9)), el: .86 });
    else Object.assign(goal, full, { el: 1.02 });
    goal.ox = -(L + w / 2 - W / 2); goal.oy = !wide || (b && !free) ? 0 : -8 * (live && free ? near1(free.r) : 1);
    if (jump || still) Object.assign(view, goal); controls(); wake(); }
  // one finger scrolls the page until the reader zooms in; only then does it move the map
  function controls() { const z = live && zoomed(); $('scene').style.touchAction = z ? 'none' : 'pan-y'; $('scene').classList.toggle('zoomed', z);
    $('zall').hidden = !z && city < 0; $('zin').disabled = goal.r <= CLOSE * 1.01; $('zout').disabled = goal.r >= full.r * .985; }
  function size() { const b = $('scene').getBoundingClientRect(); W = b.width; H = b.height; gl.setSize(W, H, false); cam.aspect = W / H; aim(true); }
  const V3 = new THREE.Vector3(), spot = [];
  function setCam(v) { const d = v.r / Math.tan(13 * Math.PI / 180); cam.near = Math.max(1, d - 900); cam.far = d + 1200;
    cam.position.set(v.x, d * Math.sin(v.el), v.z + d * Math.cos(v.el)); cam.lookAt(v.x, 0, v.z); cam.setViewOffset(W, H, v.ox, v.oy, W, H); cam.updateMatrixWorld(); }
  function place() {
    setCam(view);
    U.uPx.value = H * gl.getPixelRatio() / 2 / Math.tan(13 * Math.PI / 180);
    key.position.set(sun.x * 900, 900 * (.28 + (1 - sun.y) * .45), -620);
    const px = H / 2 / view.r, wide = innerWidth >= 900;             // screen pixels per ground unit
    C.forEach((c, i) => { const v = c.w[Math.min(shown, 2)], b = tags[i], dug = shown !== TRAIL && v[0] !== null;
      V3.set(c.x - CX, dug ? -Math.min(v[0], t) * S : 0, c.y - CY).project(cam);
      const x = (V3.x + 1) / 2 * W, y = (1 - V3.y) / 2 * H, R = c.r * px, me = i === city, named = R > (live && zoomed() ? 21 : 30) || me || i === hover, small = R < 8 && i !== hover && !me; spot[i] = [x, y];
      b.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(-50%,-50%)`;
      b.style.fontSize = Math.max(13.5, Math.min(58, R * .62)) + 'px'; const st = dug && v[5] === 'S'; b.lastElementChild.hidden = !named && !st; b.lastElementChild.firstChild.hidden = !named;
      b.style.visibility = small || (city >= 0 && !me && (R < 40 || (wide && x < .46 * W))) || (me && live) || (dug && t < v[0] - .001) ? 'hidden' : 'visible'; });
  }

  // ---------- time ----------
  function tick(now) {
    const real = now - last, dt = Math.min(.05, real / 1000); last = now; let busy = false;
    const ease = (o, k, g, sp) => { const q = g - o[k]; if (Math.abs(q) < .002 * Math.max(1, Math.abs(g))) { o[k] = g; return; } o[k] += q * Math.min(1, dt * sp); busy = true; };
    for (const k in goal) ease(view, k, goal[k], 4.2);
    ease(sun, 'x', sunGoal.x, 5); ease(sun, 'y', sunGoal.y, 5);
    const want = shown !== mode ? 0 : tGoal;                      // another view: fill the ground in, swap it, dig again
    if (t !== want) { const v = (want > t ? (scrub ? 40 : Math.max(4, t * 2.2)) : -50) * dt; t = still || Math.abs(want - t) <= Math.abs(v) ? want : t + v; busy = true; }
    if (t === 0 && shown !== mode) { shown = mode; const g = geo(Math.min(shown === TRAIL ? 1 : shown, 2)); ground.geometry = g.ground; lights.geometry = g.lights; trail.geometry = g.trail; trail.visible = shown === TRAIL; lights.visible = !trail.visible; cut = 0; cutGoal = trail.visible ? 1 : 0; relabel(); busy = true; }
    if (cut !== cutGoal) { cut = still ? cutGoal : Math.min(cutGoal, cut + dt / 2.2); busy = true; }
    const fg = city >= 0 ? 1 : 0; if (focus !== fg) { focus = still ? fg : Math.max(0, Math.min(1, focus + (fg ? dt : -dt) * 2.5)); busy = true; }
    U.uT.value = t; U.uCut.value = cut; U.uFocus.value = focus; if (city >= 0) U.uSel.value = city; else if (!focus) U.uSel.value = -1; U.uHov.value = hover; U.uFlat.value = shown === TRAIL ? 1 : 0;
    const sh = [t, sun.x, sun.y, shown].join(); if (sh !== lit) { lit = sh; gl.shadowMap.needsUpdate = true; }
    place(); gl.render(scene, cam);
    // a slow phone gets fewer pixels instead of a stuttering map
    if (run++ > 3) { slow = slow * .85 + real * .15; if (slow > 30 && gl.getPixelRatio() > 1) { gl.setPixelRatio(Math.max(1, gl.getPixelRatio() * .75)); gl.setSize(W, H, false); slow = 16; run = 0; } }
    need = busy && on; if (need) requestAnimationFrame(tick);
  }

  // ---------- pointer: only where people explore ----------
  const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), flat2 = new THREE.Vector2();
  const ground2 = (x, y, v) => { setCam(v); ray.setFromCamera(flat2.set(x / W * 2 - 1, 1 - y / H * 2), cam); const q = ray.ray.intersectPlane(plane, new THREE.Vector3()); setCam(view); return q && [q.x, q.z]; };
  const cast = e => { const q = ground2(e.clientX, e.clientY, view); if (!q) return -1; const p = [q[0] + CX, q[1] + CY];
    return P.pits[1].findIndex(L => L[0].some(g => inside(p, g[0]) && !g.slice(1).some(h => inside(p, h)))); };
  // a pit big enough to hit is taken as tapped; beside a small one, the nearest city opens, so nobody has to hit a 10 pixel target
  const near = e => { const hit = cast(e); if (hit > 0 && C[hit].r * H / 2 / view.r > 14) return hit;
    let best = -1, m = 24; spot.forEach(([x, y], i) => { const d = Math.hypot(x - e.clientX, y - e.clientY); if (i && d < m) { m = d; best = i; } }); return best >= 0 ? best : hit; };

  // ---------- zoom and drag ----------
  const take = () => free = free || { x: goal.x, z: goal.z, r: goal.r };
  function keep(A, x, y) { aim(); const g = ground2(x, y, goal); if (A && g) { free.x += A[0] - g[0]; free.z += A[1] - g[1]; } }     // slide so ground point A sits under x, y
  const settle = now => { if (city < 0 && free && !zoomed()) free = null; aim(now); };
  function zoom(f, x, y) { const A = ground2(x, y, goal); take(); free.r = cl(free.r * f, CLOSE, full.r); keep(A, x, y); settle(); }
  const mid = () => [innerWidth >= 900 ? W * .7 : W / 2, H / 2];
  const home = () => { free = saved = null; if (city >= 0) open(-1); aim(); };
  $('zin').onclick = () => zoom(1 / 1.6, ...mid()); $('zout').onclick = () => zoom(1.6, ...mid()); $('zall').onclick = () => { home(); $('zin').focus({ preventScroll: true }); };
  $('zoom').addEventListener('keydown', e => { const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!d || !zoomed()) return; e.preventDefault(); free.x += d[0] * free.r * .3; free.z += d[1] * free.r * .3; aim(); });
  $('scene').addEventListener('wheel', e => { if (!live || !(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom(Math.exp(cl(e.deltaY, -120, 120) * (e.deltaMode ? .05 : .0022)), e.clientX, e.clientY); }, { passive: false });
  // two fingers are always the map's, even while one finger belongs to the page
  $('scene').addEventListener('touchmove', e => { if (live && e.touches.length > 1 && e.cancelable) e.preventDefault(); }, { passive: false });
  const fingers = new Map(); let moved = false, grip = null;
  const pinch = () => { const [a, b] = [...fingers.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, d: Math.max(20, Math.hypot(a.x - b.x, a.y - b.y)) }; };
  function hold() { const two = fingers.size === 2, q = two ? pinch() : [...fingers.values()][0]; grip = fingers.size && fingers.size < 3 ? { two, x: q.x, y: q.y, d: q.d, r: goal.r, A: null } : null; }
  $('scene').addEventListener('pointerdown', e => { if (!live || e.button || e.target.closest('#zoom')) return; if (e.isPrimary) { fingers.clear(); moved = false; } fingers.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (fingers.size > 1) moved = true; hold(); });
  addEventListener('pointermove', e => { const q = fingers.get(e.pointerId); if (!q || !grip || !live) return; q.x = e.clientX; q.y = e.clientY; const n = grip.two ? pinch() : q;
    if (!grip.two) { if (!moved && Math.hypot(n.x - grip.x, n.y - grip.y) < 7) return; moved = true; if (!zoomed()) return; }
    if (!grip.A) { Object.assign(goal, view); grip.r = view.r; grip.A = ground2(grip.x, grip.y, view); take(); $('scene').classList.add('drag'); hover = -1; }
    if (grip.two) free.r = cl(grip.r * grip.d / n.d, CLOSE, full.r);
    keep(grip.A, n.x, n.y); aim(true); });
  const lift = e => { if (!fingers.delete(e.pointerId)) return; const was = grip && grip.A; hold(); $('scene').classList.remove('drag'); if (was && !fingers.size) settle(); };
  addEventListener('pointerup', lift); addEventListener('pointercancel', lift);
  $('scene').addEventListener('click', e => { if (moved && !e.target.closest('#zoom')) { e.stopPropagation(); e.preventDefault(); } moved = false; }, true);    // a drag or pinch is never a tap
  gl.domElement.addEventListener('click', e => { if (!live) return; const i = near(e); if (i >= 0 && i !== city) open(i); else if (i < 0 && city >= 0) open(-1); });
  $('labels').addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) open(+b.dataset.c); });
  $('scene').addEventListener('pointermove', e => { if (e.pointerType === 'touch' || !live || fingers.size || e.target.closest('#zoom')) return; sunGoal.x = (e.clientX / innerWidth - .5) * 2.2; sunGoal.y = Math.min(1, e.clientY / innerHeight);
    const b = e.target.closest('[data-c]'); hover = b ? +b.dataset.c : cast(e); gl.domElement.style.cursor = hover >= 0 ? 'pointer' : zoomed() ? 'grab' : ''; wake(); });
  $('scene').addEventListener('pointerleave', () => { hover = -1; wake(); });

  relabel(); size();
  return { size, view: () => ({ x: view.x, z: view.z, zoom: +(full.r / view.r).toFixed(2) }),
    ms() { const sync = () => gl.getContext().readPixels(0, 0, 1, 1, 6408, 5121, new Uint8Array(4)), time = () => { const a = performance.now(); for (let i = 0; i < 5; i++) { place(); gl.render(scene, cam); sync(); } return Math.round((performance.now() - a) / 5); }; const a = time(); gl.shadowMap.needsUpdate = true; const b = performance.now(); gl.render(scene, cam); sync(); return { still: a, withShadows: Math.round(performance.now() - b) }; },
     END, TRAIL, t: () => t, busy: () => need, at: i => spot[i], focus: i => tags[i].focus({ preventScroll: true }),
    set(s) { const fresh = s.city !== city || s.live !== live;
      if (s.live && s.city !== city) { if (city < 0) saved = free; free = s.city < 0 ? saved : null; }      // climbing out returns to where you were looking
      mode = s.mode; city = s.city; live = s.live; scrub = !live; tGoal = s.t; on = s.on; if (!live) hover = -1;
      $('scene').classList.toggle('live', live); $('labels').inert = !live; if (fresh) { fingers.clear(); grip = null; aim(); } wake(); } };
}
