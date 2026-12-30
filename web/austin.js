// What austin looks like. tentacles are drawn as smooth tubes through the real physics pieces, so if a tentacle does something dumb, he really did that.
// x forward, y left, z up. sizes match austin/body.py
import * as THREE from 'three';
const V = (...a) => new THREE.Vector3(...a), D = Math.PI / 180;
const M = (color, o = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: .5, clearcoat: .35, clearcoatRoughness: .45, ...o });
export const mesh = (geo, mat, x = 0, y = 0, z = 0, p) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; p?.add(m); return m; };
const step = (a, b, v) => { v = Math.max(0, Math.min(1, (v - a) / (b - a))); return v * v * (3 - 2 * v); }, mix = (a, b, k) => a + (b - a) * k, clamp = (v, m) => Math.max(-m, Math.min(m, v));

const LILAC = new THREE.Color('#8d83dc'), DEEP = new THREE.Color('#6f64c4'), PALE = new THREE.Color('#f7b9d3'), BLUSH = new THREE.Color('#ee7fa6');
const skin = M('#fff', { vertexColors: true, roughness: .42, clearcoat: .5, clearcoatRoughness: .35 }), lidMat = M('#8379d3', { roughness: .45 }), sucker = M('#ffe3ee', { roughness: .5 }), ink = new THREE.MeshStandardMaterial({ color: '#2b2140', roughness: .6 });
const HAIR = [M('#ff2f86', { roughness: .55, clearcoat: .25, sheen: .6, sheenColor: new THREE.Color('#ff9cc6') }), M('#ff5aa0', { roughness: .55, clearcoat: .25, sheen: .6, sheenColor: new THREE.Color('#ffc0dc') }), M('#e01670', { roughness: .6, clearcoat: .2 })];

// ---- his head: one smooth egg that leans back a little, wider at the bottom where the tentacles come out
function headAt(th, ph) {            // th: 0 top to PI bottom. ph: around
  const s = Math.sin(th), c = Math.cos(th), up = Math.max(0, c), r = .112 * (1 - .10 * up) * (1 + .05 * Math.max(0, -c));
  const face = Math.max(0, Math.cos(ph)) * s; return V(r * s * Math.cos(ph) * (1 + .02 * face) - .010 - .030 * up * up, r * s * Math.sin(ph) * .975, .050 + (c > 0 ? .127 : .112) * c);
}
function headGeo(U = 128, W = 96) {
  const P = [], C = [], I = [], c = new THREE.Color(), SP = [[.55, 2.2, .20], [.8, -2.35, .16], [.45, -1.5, .12], [1.05, 2.75, .13], [1.0, 1.75, .10], [.7, -2.9, .09], [1.25, -1.9, .12]];
  for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) { const th = j / W * Math.PI, ph = i / U * 2 * Math.PI, p = headAt(th, ph); P.push(p.x, p.y, p.z);
    c.copy(LILAC).lerp(DEEP, .35 * step(.9, 0, th));
    for (const [a, b, r] of SP) { const q = headAt(a, b).distanceTo(p); c.lerp(DEEP, .75 * step(r * .115, r * .085, q)); }
    for (const y of [1, -1]) c.lerp(BLUSH, .55 * step(.026, .004, Math.hypot(p.y - .073 * y, (p.z - .018) * 1.2, (p.x - .062) * .7)));
    C.push(c.r, c.g, c.b); }
  for (let j = 0; j < W; j++) for (let i = 0; i < U; i++) { const a = j * (U + 1) + i, b = a + U + 1; I.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals();
  const N = g.attributes.normal; for (let j = 0; j <= W; j++) { const a = j * (U + 1), b = a + U, v = V().fromBufferAttribute(N, a).add(V().fromBufferAttribute(N, b)).normalize(); N.setXYZ(a, v.x, v.y, v.z); N.setXYZ(b, v.x, v.y, v.z); } return g;
}

// ---- the mohawk. spikes in a row down the middle, tallest on top, stiff like it has way too much gel in it
function mohawk() {
  const g = new THREE.Group(), spikes = [], n = 11; let s = 3; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < n; i++) for (const side of [0, 1, -1]) {
    const u = i / (n - 1), a = mix(-.88, 1.30, u), th = Math.abs(a), ph = a < 0 ? 0 : Math.PI, p = headAt(th, ph), q = headAt(th + .02, ph), o = headAt(Math.max(0, th - .02), ph), tan = q.clone().sub(o).normalize(), nor = V(-tan.z, 0, tan.x).multiplyScalar(ph ? -1 : 1); if (nor.dot(p.clone().sub(V(-.02, 0, .05))) < 0) nor.negate();
    const L = (.066 + .088 * Math.sin(Math.PI * Math.min(1, u * .86 + .12)) ** 1.1) * (side ? .80 : 1) * (.94 + .12 * R()), w = side ? .0120 : .0155, pts = [], k = 12; for (let j = 0; j <= k; j++) { const t = j / k; pts.push(new THREE.Vector2(Math.max(.0004, w * (1 - t ** 1.7) * (1 + .15 * Math.sin(t * 3))), t * L)); }
    const geo = new THREE.LatheGeometry(pts, 14), A = geo.attributes.position; for (let v = 0; v < A.count; v++) { const t = A.getY(v) / L; A.setX(v, A.getX(v) * 1.25 - .012 * t * t * (u - .25)); A.setZ(v, A.getZ(v) * .85); } geo.computeVertexNormals();
    const pv = new THREE.Group(); pv.position.copy(p).addScaledVector(nor, -.008); pv.position.y += side * .008; const m = mesh(geo, HAIR[side ? (i % 2 ? 1 : 2) : 0], 0, 0, 0, pv); m.quaternion.setFromUnitVectors(V(0, 1, 0), nor.clone().add(V((R() - .5) * .12, side * .17, 0)).normalize()); g.add(pv); spikes.push({ pv, u });
  }
  return { g, spikes };
}

// ---- a tentacle: a tube that gets rebuilt every frame
const K = 16;
class Tentacle {
  constructor(root, r0 = .034, r1 = .0065, dots = 15, N = 50) {
    this.N = N;
    this.r0 = r0; this.r1 = r1; const n = (N + 1) * (K + 1), g = this.g = new THREE.BufferGeometry(), I = [], C = [], c = new THREE.Color();
    for (const k of ['position', 'normal']) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage));
    for (let i = 0; i <= N; i++) for (let j = 0; j <= K; j++) { const a = j / K * 2 * Math.PI, under = step(.55, .86, -Math.cos(a)); c.copy(LILAC).lerp(DEEP, .28 * i / N + .12 * Math.max(0, Math.cos(a))).lerp(PALE, under); C.push(c.r, c.g, c.b); }
    for (let i = 0; i < N; i++) for (let j = 0; j < K; j++) { const a = i * (K + 1) + j, b = a + K + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); this.m = mesh(g, skin, 0, 0, 0, root); this.m.frustumCulled = false;
    this.dots = new THREE.InstancedMesh(new THREE.TorusGeometry(1, .42, 8, 14), sucker, dots * 2); this.dots.frustumCulled = false; this.dots.receiveShadow = true; root.add(this.dots);
  }
  // pts: where it goes. ups: which way is the back of the tentacle at each point
  set(pts, ups) {
    const N = this.N;
    const c = new THREE.CatmullRomCurve3(pts, false, 'centripetal'), P = this.g.attributes.position, Q = this.g.attributes.normal, m = pts.length - 1, u = V(), s = V(), t = V(), v = V(), F = [], w = V(), mt = new THREE.Matrix4(), q = new THREE.Quaternion();
    for (let i = 0; i <= N; i++) { const k = i / N, T = c.getUtoTmapping(k), p = c.getPoint(T), x = T * m, a = Math.min(m - 1, Math.floor(x)); c.getTangent(T, t); u.copy(ups[a]).lerp(ups[a + 1], x - a); u.addScaledVector(t, -u.dot(t)).normalize(); s.crossVectors(t, u).normalize(); const r = this.rad(k); F.push([p, u.clone(), s.clone(), t.clone(), r]);
      for (let j = 0; j <= K; j++) { const an = j / K * 2 * Math.PI, o = i * (K + 1) + j; v.copy(u).multiplyScalar(Math.cos(an)).addScaledVector(s, Math.sin(an)); P.setXYZ(o, p.x + v.x * r, p.y + v.y * r, p.z + v.z * r); Q.setXYZ(o, v.x, v.y, v.z); } }
    P.needsUpdate = Q.needsUpdate = true; const n = this.dots.count / 2;
    for (let i = 0; i < n; i++) for (const y of [0, 1]) { const f = F[Math.round(mix(.20, .95, i / (n - 1)) * N)], r = f[4], z = r * .19 + .0008; w.copy(f[1]).multiplyScalar(-Math.cos(.42)).addScaledVector(f[2], (y ? 1 : -1) * Math.sin(.42)); v.copy(f[0]).addScaledVector(w, r * .97); q.setFromUnitVectors(V(0, 0, 1), w); mt.compose(v, q, V(z, z, z)); this.dots.setMatrixAt(i * 2 + y, mt); }
    this.dots.instanceMatrix.needsUpdate = true;
  }
  rad(k) { return (this.r1 + (this.r0 - this.r1) * (1 - k) ** 1.15) * Math.sqrt(Math.min(1, (1 - k) * 14 + .02)); }
}

function eye(y, head) {
  const e = new THREE.Group(); e.position.set(.080, .046 * y, .056); e.rotation.z = .26 * y; head.add(e); const R = .0325;
  const cup = mesh(new THREE.SphereGeometry(R * 1.10, 32, 24), lidMat, -.005, 0, 0, e); cup.castShadow = false;
  const ball = new THREE.Group(); e.add(ball); mesh(new THREE.SphereGeometry(R, 40, 28), M('#fffdf8', { roughness: .25, clearcoat: .8, clearcoatRoughness: .1 }), 0, 0, 0, ball);
  const cap = (r, a, m, lift) => { const g = new THREE.SphereGeometry(r, 32, 12, 0, 2 * Math.PI, 0, a); g.rotateZ(-Math.PI / 2); const o = mesh(g, m, 0, 0, 0, ball); o.castShadow = false; o.scale.setScalar(lift); return o; };
  const pupil = cap(R, .64, M('#1f1833', { roughness: .15, clearcoat: 1, clearcoatRoughness: .05 }), 1.012);
  const white = new THREE.MeshBasicMaterial({ color: '#fff' }); const shine = (a, b, r) => { const p = V(Math.cos(a) * Math.cos(b), Math.sin(b), Math.sin(a) * Math.cos(b)).multiplyScalar(R * 1.022), m = mesh(new THREE.SphereGeometry(r, 14, 10), white, p.x, p.y, p.z, e); m.scale.x = .4; m.castShadow = false; return m; }; const s1 = shine(.33, .22, .0068), s2 = shine(-.24, -.2, .0033);
  const lid = line => { const g = new THREE.Group(), s = new THREE.SphereGeometry(R * 1.075, 36, 16, 0, 2 * Math.PI, 0, Math.PI / 2); s.rotateX(Math.PI / 2); e.add(g); mesh(s, lidMat, 0, 0, 0, g).castShadow = false; if (line) mesh(new THREE.TorusGeometry(R * 1.075, .0011, 8, 48), ink, 0, 0, 0, g).castShadow = false; return g; };
  return { y, e, ball, pupil, s1, s2, up: lid(1), lo: lid(0) };
}

export function makeAustin() {
  const root = new THREE.Group(), head = new THREE.Group(); root.add(head); mesh(headGeo(), skin, 0, 0, 0, head);
  const hair = mohawk(); head.add(hair.g); const eyes = [1, -1].map(y => eye(y, head));
  // a tiny ring in his eyebrow
  const ring = mesh(new THREE.TorusGeometry(.0072, .0014, 10, 28), M('#e9c46a', { metalness: 1, roughness: .2 }), .098, -.063, .090, head); ring.rotation.set(1.3, .2, .5);
  const at = (y, z) => { let a = 0, b = Math.PI; for (let i = 0; i < 24; i++) { const m = (a + b) / 2; headAt(m, 0).z > z ? a = m : b = m; } const p = headAt(a, 0), ph = Math.asin(clamp(y / .108, 1)); return headAt(a, ph).setY(y); };
  let mouth = null, last = ''; const oh = mesh(new THREE.SphereGeometry(1, 20, 16), ink, .1, 0, .012, head); oh.castShadow = false; oh.position.copy(at(0, .010)); oh.visible = false;
  const smile = b => { const k = b.toFixed(2); if (k === last) return; last = k; if (mouth) { head.remove(mouth); mouth.geometry.dispose(); } const pts = []; for (let i = -6; i <= 6; i++) { const t = i / 6; pts.push(at(t * .016 + .002, .014 - b * .008 * (1 - t * t) + b * .003).add(V(.0012, 0, 0))); } mouth = mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, .0019, 8), ink, 0, 0, 0, head); mouth.castShadow = false; };
  const LEG = ['l1', 'l2', 'l3', 'r1', 'r2', 'r3'], legs = {}; for (const k of LEG) legs[k] = new Tentacle(root); const arms = { lh: new Tentacle(root, .0245, .0075, 14, 110), rh: new Tentacle(root, .0245, .0075, 14, 110) };
  let run = null, X = {}, mood = null; const HOLD = V(-.200, .098, .324);
  function load(r) {
    run = r; X = Object.fromEntries(r.bodies.map((b, i) => [b, i])); const n = r.pos.length, f = r.fps, S = (k, w) => { const o = new Float32Array(n); let a = k[0]; for (let i = 0; i < n; i++) o[i] = a += (k[i] - a) * w; return o; };
    const up = [], sp = [], pl = []; for (let i = 0; i < n; i++) { const q = r.quat[i][0], u = 1 - 2 * (q[1] ** 2 + q[2] ** 2), a = r.pos[i][0], b = r.pos[Math.max(0, i - 3)][0]; up.push(u < .72 ? 1 : 0); sp.push(Math.min(1, Math.hypot(a[0] - b[0], a[1] - b[1]) * f / 3 / .5)); const p = r.quat[i][X.plant], t = 1 - 2 * (p[1] ** 2 + p[2] ** 2); pl.push(t < .85 ? 1 : 0); }
    const k = pl.indexOf(1), shock = up.map((u, i) => Math.max(u, k >= 0 && i >= k && i < k + f * 2.2 ? 1 : 0)), done = shock.map((_, i) => r.meta.won && i > n - 26 ? 1 : 0), oops = shock.map((_, i) => k >= 0 && i >= k + f * 2 ? 1 : 0); mood = { shock: S(shock, .35), sp: S(sp, .1), won: S(done, .2), oops: S(oops, .1) };
  }
  const p = V(), q = new THREE.Quaternion(), Q = (i, b, k) => { const a = run.quat[i][b], c = run.quat[i + 1][b]; return new THREE.Quaternion(a[1], a[2], a[3], a[0]).slerp(new THREE.Quaternion(c[1], c[2], c[3], c[0]), k); }, P = (i, b, k) => V(...run.pos[i][b]).lerp(V(...run.pos[i + 1][b]), k), Z = V(0, 0, 1);
  function seek(x, cam) {            // x: frame, can be in between. cam: where the camera is, or nothing
    const i = Math.min(run.pos.length - 2, Math.floor(x)), k = x - i, t = x / run.fps, hq = Q(i, 0, k), hp = P(i, 0, k), m = n => mix(mood[n][i], mood[n][i + 1], k); head.position.copy(hp); head.quaternion.copy(hq);
    const inH = (a, b, c) => V(a, b, c).applyQuaternion(hq).add(hp), hu = Z.clone().applyQuaternion(hq);
    for (const n of LEG) { const A = X[n + '_a'], B = X[n + '_b'], C = X[n + '_c'], a = P(i, A, k), b = P(i, B, k), c = P(i, C, k), qa = Q(i, A, k), qb = Q(i, B, k), qc = Q(i, C, k), dir = V(1, 0, 0).applyQuaternion(qc), u = q => Z.clone().applyQuaternion(q), uc = u(qc), sd = dir.clone().cross(uc), h = n === 'l1' || n === 'r2' || n === 'l3' ? 1 : -1;
      const tip = c.clone().addScaledVector(dir, .085), e1 = c.clone().addScaledVector(dir, .125).addScaledVector(sd, .014 * h), e2 = e1.clone().addScaledVector(dir, .018).addScaledVector(sd, .030 * h).addScaledVector(uc, .003), e3 = e1.clone().addScaledVector(dir, -.004).addScaledVector(sd, .040 * h).addScaledVector(uc, .005);
      const ub = V(1, 0, 1).normalize().applyQuaternion(qb); legs[n].set([a.clone().lerp(hp, .55), a, b, c.clone().addScaledVector(uc, .004), tip, e1, e2, e3], [hu, u(qa), ub, uc, uc, uc, uc, uc]); }
    const vq = Q(i, X.vac, k), vp = P(i, X.vac, k), inV = (a, b, c) => V(a, b, c).applyQuaternion(vq).add(vp);
    for (const [n, y] of [['lh', 1], ['rh', -1]]) { const a = P(i, X[n + '_a'], k), b = P(i, X[n + '_b'], k), pts = [a.clone().lerp(hp, .55), a, b], ups = [hu, hu, hu], c0 = V(HOLD.x, 0, HOLD.z);
      for (let j = 0; j <= 9; j++) { const g = -2.6 + j / 9 * 7.6, r = .0225; pts.push(inV(c0.x + r * Math.cos(g), y * (.114 - j * .0042), c0.z + r * Math.sin(g))); ups.push(V(Math.cos(g), 0, Math.sin(g)).applyQuaternion(vq)); } arms[n].set(pts, ups); }
    // ---- his face. calm and a bit tired, until something goes wrong
    const shock = m('shock'), won = m('won'), oops = m('oops') * (1 - won), look = V(.55, 0, -.17); if (oops > .02 && X.plant) { p.copy(P(i, X.plant, k)).sub(hp).applyQuaternion(q.copy(hq).invert()); look.lerp(p, .6 * oops * (Math.sin(t * 1.1) > .2 ? 1 : 0)); }
    let c = 0; if (cam) { p.copy(cam).sub(hp).applyQuaternion(q.copy(hq).invert()); c = p.x > .1 ? Math.max(won, step(.62, .8, Math.sin(t * .9 + 1.1)) * (1 - shock) * .9, oops * step(.3, .6, -Math.sin(t * 1.1))) : 0; if (run.meta.posed) c = 1; look.lerp(p, c); }
    const bl = t % 3.7, blink = bl < .16 ? Math.sin(bl / .16 * Math.PI) : 0;
    for (const o of eyes) { p.copy(look).sub(o.e.position); const yaw = clamp(Math.atan2(p.y, p.x) - o.e.rotation.z, .55), pit = clamp(Math.atan2(p.z, Math.hypot(p.x, p.y)), .5); o.ball.rotation.set(0, -pit, yaw, 'ZYX'); for (const s of [o.s1, o.s2]) { s.userData.o ??= s.position.clone(); s.position.copy(s.userData.o).applyEuler(new THREE.Euler(0, -pit * .75, yaw * .75, 'ZYX')); }
      const pu = 1 - .28 * shock; o.pupil.scale.set(1.012 + .004 * shock, 1.012 * pu, 1.012 * pu); if (shock > .02) o.pupil.scale.x = 1.012 + .10 * shock * .2;
      const u = mix(mix(30, 4, shock * 1.0), 40, won * .8) - 26 * shock * 1.6, un = mix(90 - 0, 0, 0); const open = mix(mix(24, 72, shock), 15, won) + oops * -4, upA = mix(open, -28, blink), loA = mix(mix(-46, -72, shock), -26, won), lo2 = mix(loA, -32, blink); o.up.rotation.set(-.13 * o.y * (1 - shock) * (1 - oops * 1.8), -upA * D, 0); o.lo.rotation.set(0, Math.PI - lo2 * D, 0); }
    smile(mix(mix(.12, .95, won), -.55, oops)); oh.visible = shock > .25; oh.scale.set(.004, .0085 * shock, .011 * shock); mouth.visible = !oh.visible;
    // the mohawk wobbles a little when he moves
    for (const s of hair.spikes) s.pv.rotation.set(.05 * Math.sin(t * 9 + s.u * 4) * (.25 + m('sp')) + .03 * shock * Math.sin(t * 50 + s.u * 9), .05 * Math.sin(t * 7 + s.u * 5) * (.2 + m('sp')), 0);
  }
  return { root, head, load, seek, eyes };
}
