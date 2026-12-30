// The camera crew. re-films any saved try from any angle, into footage/.
//   node film.mjs --watch                                   films the good stuff by itself, forever
//   node film.mjs --id L1_000000000_first --shot face       one clip. --from 2 --to 5 --slow 4 --zoom 1.3 --width 1080 --height 1920 --nonumber
//   node film.mjs --lapse 2                                 time lapse of lesson 2: many tries flying by, first to last
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { fileURLToPath } from 'node:url';
try { os.setPriority(10); } catch {}                      // filming never slows his training down
const ROOT = path.dirname(fileURLToPath(import.meta.url)), RUNS = path.join(ROOT, 'runs'), OUT = path.join(ROOT, 'footage'), A = process.argv, arg = (n, d) => { const i = A.indexOf('--' + n); return i < 0 ? d : A[i + 1] === undefined || A[i + 1].startsWith('--') ? true : A[i + 1]; };
const W = +arg('width', 1920), H = +arg('height', 1080), FPS = 30, URL_ = arg('url', 'http://localhost:4700'), rows = f => { try { return fs.readFileSync(path.join(RUNS, f), 'utf8').trim().split('\n').flatMap(l => { try { return [JSON.parse(l)]; } catch { return []; } }); } catch { return []; } };
async function camera() {
  const { chromium } = await import(process.env.PLAYWRIGHT || 'playwright-core').then(m => m.default ?? m), mac = process.platform === 'darwin', o = { args: mac ? ['--use-angle=metal', '--ignore-gpu-blocklist', '--force-color-profile=srgb'] : ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--force-color-profile=srgb', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] };
  let b; try { b = await chromium.launch({ ...o, channel: 'chrome' }); } catch { b = await chromium.launch(o); } const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); p.setDefaultTimeout(180000); await p.goto(URL_ + '/film.html?n=' + arg('samples', 12)); await p.waitForFunction('window.ready'); return { b, p };
}
// chrome sometimes misses a picture when the computer is busy. try again instead of losing the clip
async function snap(p) { for (let k = 0; ; k++) try { return await p.screenshot({ type: 'jpeg', quality: 93 }); } catch (e) { if (k > 7) throw e; await new Promise(r => setTimeout(r, 250 * (k + 1))); } }
async function roll(p, out, n, frame) {
  fs.mkdirSync(path.dirname(out), { recursive: true }); const tmp = out.replace(/\.mp4$/, '.part.mp4'), ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', FPS, '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((ok, no) => { ff.on('close', c => c ? no(new Error('ffmpeg failed')) : ok()); ff.on('error', no); }); ff.stdin.on('error', () => {});
  for (let i = 0; i < n; i++) { await frame(i); if (!ff.stdin.write(await snap(p))) await new Promise(r => ff.stdin.once('drain', r)); } ff.stdin.end(); await done; fs.renameSync(tmp, out); console.log('filmed', path.relative(ROOT, out));
}
export async function film(p, { id, shot = 'wide', from = 0, to, slow = 1, zoom = 1, out, number = true }) {
  const dur = await p.evaluate(a => window.film.load(...a), [id, shot, zoom, number]); from = Math.max(0, from); to = Math.min(dur, to ?? dur); await roll(p, out ?? path.join(OUT, `lesson${id[1]}`, `${id}_${shot}${slow > 1 ? '_slow' : ''}.mp4`), Math.max(2, Math.round((to - from) * slow * FPS)), i => p.evaluate(t => window.film.seek(t), from + i / FPS / slow));
}
export async function lapse(p, lesson) {                  // every try gets a flash, the last one plays out
  const all = rows('index.jsonl').filter(r => r.lesson === lesson && ['first', 'day_one', 'try', 'passed'].includes(r.tag)); if (all.length < 4) return; const k = Math.max(1, all.length / 26), pick = Array.from({ length: Math.min(26, all.length) }, (_, i) => all[Math.min(all.length - 1, Math.floor(i * k))]); pick[pick.length - 1] = all.at(-1); const plan = [];
  pick.forEach((r, i) => { const last = i === pick.length - 1, big = i === 0 || last, secs = last ? Math.min(r.secs + .8, 14) : big ? 3 : 1.1, rate = last ? Math.max(1, (r.secs + .8) / 14) : big ? 1 : 2.4; for (let f = 0; f < secs * FPS; f++) plan.push([r.id, Math.max(0, (big ? 0 : r.secs * .3)) + f / FPS * rate]); }); let cur = '';
  await roll(p, path.join(OUT, `lesson${lesson}`, `lesson${lesson}_time_lapse.mp4`), plan.length, async i => { const [id, t] = plan[i]; if (id !== cur) { await p.evaluate(a => window.film.load(...a), [id, 'wide', 1, true]); cur = id; } await p.evaluate(t => window.film.seek(t), t); });
}
if (arg('watch', false)) {
  const f = path.join(RUNS, 'filmed.json'); let done; try { done = new Set(JSON.parse(fs.readFileSync(f, 'utf8'))); } catch { done = new Set(); } console.log('camera crew is rolling'); const seen = {};
  for (;;) { const jobs = [];
    for (const r of rows('index.jsonl')) { const add = (shot, o = {}) => { const k = `${r.id}_${shot}${o.slow ? '_slow' : ''}`; if (!done.has(k)) jobs.push([k, { id: r.id, shot, ...o }]); }, long = r.secs > 40;
      if (['first', 'passed', 'day_one'].includes(r.tag)) { add('wide'); if (!long) { add('follow'); add('face'); } }
      else if (r.tag === 'plant' && r.plant != null) { const n = (seen[r.lesson + 'p'] ??= new Set()).add(r.id); if ([...n].indexOf(r.id) < 6) { const c = { from: r.plant - 3, to: r.plant + 4 }; add('wide', c); add('plant', c); add('plant', { from: r.plant - .8, to: r.plant + 1.2, slow: 3 }); } }
      else if (r.tag === 'flip') { const n = (seen[r.lesson + 'f'] ??= new Set()).add(r.id); if ([...n].indexOf(r.id) < 5) { const c = { from: r.secs - 5, to: r.secs + 1 }; add('wide', c); add('low', c); } } }
    for (const r of rows('index.jsonl').filter(r => r.tag === 'passed')) { const k = `lapse_${r.lesson}`; if (!done.has(k)) jobs.push([k, null, r.lesson]); }
    if (jobs.length) { let c; try { c = await camera(); } catch (e) { console.error('no camera:', e.message.split('\n')[0]); } if (c) { for (const [k, j, l] of jobs) { try { j ? await film(c.p, j) : await lapse(c.p, l); } catch (e) { console.error('camera problem:', k, e.message.split('\n')[0]); if (c.p.isClosed()) break; } done.add(k); fs.writeFileSync(f, JSON.stringify([...done])); } await c.b.close().catch(() => {}); } }
    await new Promise(r => setTimeout(r, 15000)); }
} else if (arg('lapse', false)) { const { b, p } = await camera(); await lapse(p, +arg('lapse')); await b.close(); }
else if (arg('id', false)) { const { b, p } = await camera(), num = (n, d) => arg(n) === undefined ? d : +arg(n); await film(p, { id: arg('id'), shot: arg('shot', 'wide'), from: num('from', 0), to: num('to'), slow: num('slow', 1), zoom: num('zoom', 1), number: !arg('nonumber', false), out: arg('out') }); await b.close(); }
else console.log('try: node film.mjs --watch');
