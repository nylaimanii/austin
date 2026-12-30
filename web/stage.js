// Plays one saved run in 3D. the live page and the camera both use this, so what you see is what gets filmed.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { makeAustin } from './austin.js';
import { makeRoom } from './room.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), s2t = v => V(v.x, v.z, -v.y);
export const SHOTS = ['wide', 'follow', 'face', 'low', 'top', 'plant', 'orbit'];

export class Stage {
  constructor(canvas, { shadows = 2048, ratio = Math.min(2, devicePixelRatio), film = 0 } = {}) {
    const r = this.r = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true }); r.setPixelRatio(ratio); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0;
    const s = this.scene = new THREE.Scene(); r.setClearColor(0, 0); s.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture; s.environmentIntensity = .48;
    const sun = this.sun = new THREE.DirectionalLight('#ffeacb', 2.6); sun.position.set(-2.6, 4.0, 2.6); sun.castShadow = true; sun.shadow.mapSize.set(shadows, shadows); Object.assign(sun.shadow.camera, { left: -2.8, right: 2.8, top: 2.5, bottom: -2.5, near: .5, far: 11 }); sun.shadow.radius = 5; sun.shadow.bias = -.0004; sun.shadow.normalBias = .008; s.add(sun);
    this.sky = new THREE.HemisphereLight('#fff3e4', '#ffd9b8', .95); s.add(this.sky); this.film = film; if (film) this.filmLights(shadows);
    const w = this.world = new THREE.Group(); w.rotation.x = -Math.PI / 2; s.add(w); this.austin = makeAustin(); w.add(this.austin.root); this.room = makeRoom(); w.add(this.room.group);
    this.cam = new THREE.PerspectiveCamera(35, 16 / 9, .02, 40); this.shot = 'follow'; this.zoom = 1; this.run = null;
  }
  size(w, h) { this.r.setSize(w, h, false); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); }
  load(run) {
    this.run = run; this.dur = (run.pos.length - 1) / run.fps; this.austin.load(run); this.room.load(run);
    // a smooth line for the camera to follow, so it never jerks
    const P = run.pos.map(p => [(p[0][0] + p.at(-2)[0]) / 2, (p[0][1] + p.at(-2)[1]) / 2, p[0][2]]), S = P.map(p => [...p]); for (let k = 0; k < 2; k++) { for (let i = 1; i < S.length; i++) for (let j = 0; j < 3; j++) S[i][j] = S[i - 1][j] + (S[i][j] - S[i - 1][j]) * .06; for (let i = S.length - 2; i >= 0; i--) for (let j = 0; j < 3; j++) S[i][j] = S[i + 1][j] + (S[i][j] - S[i + 1][j]) * .06; } this.path = S;
    let a = 0; const Y = run.quat.map(q => { const y = Math.atan2(2 * (q[0][0] * q[0][3] + q[0][1] * q[0][2]), 1 - 2 * (q[0][2] ** 2 + q[0][3] ** 2)); a += Math.atan2(Math.sin(y - a), Math.cos(y - a)); return a; }), H = [...Y]; for (let k = 0; k < 2; k++) { for (let i = 1; i < H.length; i++) H[i] = H[i - 1] + (H[i] - H[i - 1]) * .05; for (let i = H.length - 2; i >= 0; i--) H[i] = H[i + 1] + (H[i] - H[i + 1]) * .05; } this.head = H;
    // his face shot: pick the side of him where the furniture is in the way the least, and stay there for the whole clip
    let best = 1e9; for (const d of [.55, -.55, .85, -.85, 1.2, -1.2]) { let bad = Math.abs(d) * .2; H.forEach((h, i) => { const x = S[i][0] + Math.cos(h + d), y = S[i][1] + Math.sin(h + d); bad += (Math.max(0, y - .72) * 3 + (Math.hypot(x - .42, y - .2) < .36 ? 1 : 0) + (Math.hypot(x + .78, y - .42) < .2 ? .6 : 0)) / H.length; }); if (bad < best) { best = bad; this.side = d; } }
  }
  seek(t) {
    if (!this.run) return; const x = Math.min(this.dur, Math.max(0, t)) * this.run.fps, i = Math.min(this.run.pos.length - 2, Math.floor(x)), k = x - i; this.camera(t, i, k); this.room.seek(x); const c = this.cam.position; this.austin.seek(x, V(c.x, -c.z, c.y));
  }
  camera(t, i, k) {
    const mix = (a, b) => a + (b - a) * k, p = [0, 1, 2].map(j => mix(this.path[i][j], this.path[i + 1][j])), h = mix(this.head[i], this.head[i + 1]), tall = this.cam.aspect < 1, H = V(...this.run.pos[i][0]).lerp(V(...this.run.pos[i + 1][0]), k); let pos, at, fov;
    // the camera stays on the open side of the room, so the couch is always behind him
    if (this.at) ({ pos, at, fov } = this.at);
    else if (this.shot === 'wide') { pos = V(p[0] * .5 - .35, -4.2, 1.72); at = V(p[0] * .5 + .02, -.02, .16); fov = tall ? 56 : 26; }
    else if (this.shot === 'top') { pos = V(p[0] * .4, -1.5, 4.6); at = V(p[0] * .4, -.05, 0); fov = tall ? 60 : 36; }
    else if (this.shot === 'plant') { pos = V(-1.75, -.95, .42); at = V(-.72, .36, .17); fov = tall ? 52 : 38; }
    else if (this.shot === 'face') { const a = h + this.side, q = 1; pos = V(H.x + q * Math.cos(a), Math.min(.72, H.y + q * Math.sin(a)), .27); at = V(H.x + .05 * Math.cos(h), H.y + .05 * Math.sin(h), H.z + .06); fov = tall ? 44 : 31; }
    else if (this.shot === 'low') { pos = V(p[0] - .30, p[1] - 1.25, .13); at = V(p[0], p[1], .17); fov = tall ? 48 : 34; }
    else if (this.shot === 'orbit') { const a = -Math.PI / 2 + .7 * Math.sin(t * .25); pos = V(p[0] + 1.7 * Math.cos(a), p[1] + 1.7 * Math.sin(a), .75); at = V(p[0], p[1], .14); fov = tall ? 50 : 32; }
    else { pos = V(p[0] * .85 - .35, p[1] - 2.05, .98); at = V(p[0], p[1] + .03, .12); fov = tall ? 48 : 33; }
    const c = this.cam; c.position.copy(s2t(pos)); c.fov = fov / this.zoom; c.updateProjectionMatrix(); c.lookAt(s2t(at));
  }
  // ---- film quality: every frame is really many, with the light and the lens moved a hair, for soft shadows and smooth edges
  filmLights(shadows) {
    const d = this.dome = new THREE.DirectionalLight('#fff0de', 1.25), c = d.shadow.camera; d.castShadow = true; d.shadow.mapSize.set(shadows, shadows); Object.assign(c, { left: -3, right: 3, top: 3, bottom: -3, near: .5, far: 12 }); d.shadow.bias = -.0006; d.shadow.normalBias = .010; d.shadow.radius = 3; this.scene.add(d);
    this.sky.intensity = .55; this.scene.environmentIntensity = .34; this.sunAt = this.sun.position.clone();
    const pass = (frag, blending, tone) => { const m = new THREE.ShaderMaterial({ uniforms: { map: { value: null }, k: { value: 1 } }, depthTest: false, depthWrite: false, transparent: true, blending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, toneMapped: tone, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: frag }), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m), sc = new THREE.Scene(); q.frustumCulled = false; sc.add(q); return { m, sc }; };
    this.addUp = pass('uniform sampler2D map; uniform float k; varying vec2 v; void main(){ vec4 c = texture2D(map, v); gl_FragColor = vec4(min(c.rgb, vec3(6.)), c.a) * k; }', THREE.CustomBlending, false);
    this.develop = pass('uniform sampler2D map; varying vec2 v; void main(){ vec4 c = texture2D(map, v); float a = clamp(c.a, 0., 1.); gl_FragColor = vec4(c.rgb / max(a, 1e-4), 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\ngl_FragColor = vec4(gl_FragColor.rgb * a, a); }', THREE.NoBlending, true); this.flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  }
  draw() {
    const { r, scene, cam, film: N } = this; if (!N) return r.render(scene, cam); const w = r.domElement.width, h = r.domElement.height, T = o => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, ...o });
    if (this.one?.width !== w || this.one?.height !== h) { this.one?.dispose(); this.sum?.dispose(); this.one = T({ samples: 4 }); this.sum = T({ depthBuffer: false }); }
    const home = cam.position.clone(), turn = cam.quaternion.clone(), X = V(1, 0, 0).applyQuaternion(turn), Y = V(0, 1, 0).applyQuaternion(turn), F = V(0, 0, -1).applyQuaternion(turn), far = Math.max(.3, this.austin.head.getWorldPosition(V()).sub(home).dot(F)), look = home.clone().addScaledVector(F, far), lens = this.lens ?? (this.shot === 'face' ? .010 : .003), auto = r.autoClear; r.setRenderTarget(this.sum); r.clear();
    for (let i = 0; i < N; i++) { const u = (i + .5) / N, a = i * 2.39996, q = Math.sqrt(u), b = (i * .7548777 + .5) % 1, c = (i * .5698403 + .5) % 1; this.sun.position.copy(this.sunAt).add(V(Math.cos(a) * q * .3, 0, Math.sin(a) * q * .3)); const e = Math.sqrt(1 - u * .93), z = Math.sqrt(1 - e * e); this.dome.position.set(Math.cos(a) * e * 5.5 * (z < .05 ? 0 : 1), Math.max(.12, z) * 5.5, Math.sin(a) * e * 5.5);
      const p = b * 2 * Math.PI, l = lens * Math.sqrt(c); cam.position.copy(home).addScaledVector(X, Math.cos(p) * l).addScaledVector(Y, Math.sin(p) * l); if (l) cam.lookAt(look); cam.setViewOffset(w, h, b - .5, c - .5, w, h); r.autoClear = true; r.setRenderTarget(this.one); r.render(scene, cam); r.autoClear = false; r.setRenderTarget(this.sum); this.addUp.m.uniforms.map.value = this.one.texture; this.addUp.m.uniforms.k.value = 1 / N; r.render(this.addUp.sc, this.flat); }
    cam.clearViewOffset(); cam.position.copy(home); cam.quaternion.copy(turn); cam.updateMatrixWorld(); this.sun.position.copy(this.sunAt); r.setRenderTarget(null); r.clear(); this.develop.m.uniforms.map.value = this.sum.texture; r.render(this.develop.sc, this.flat); r.autoClear = auto;
  }
}
