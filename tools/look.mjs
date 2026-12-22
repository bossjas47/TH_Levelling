// ถ่ายภาพโมเดลด้วยแสงเซลเชดจริงของเกม
//   node tools/look.mjs <โมเดล> <ไฟล์ออก.png> [เซลล์ ...] [--cell=260x320] [--cols=6] [--raw] [--only=ชื่อ,ชื่อ] [--spread=เมตร] [--mood=studio|hub|E|D|C|B|A|S|duel]
//   เซลล์มอนสเตอร์ = คลิป@วินาที/yaw/pitch/ซูม/ความสูงที่มอง   ต่อท้าย ! = ร่างเงาหนังใหญ่   เช่น idle@0.2/30/10  attack1@0.35/60  idle@0/30!
//   ผู้เล่น = โมเดล 'player:<อาชีพ>' ต่อท้ายเซลล์ด้วย ;ช่องแต่งตัว=เลข  เช่น 'idle@0/20;body=1;bang=2;ex=2'  (ex = สีหน้า 0-3)  หรือ --look='{"body":1}'
//   เซลล์ของนิ่ง (เมือง/ดันเจียน) = '#ชื่อชิ้น/yaw/pitch/ซูม'  จัดกรอบให้ทีละชิ้น  เช่น '#tuktuk/40/15'  ('#wall_*' = ทุกชิ้นที่ขึ้นต้นด้วย wall_)
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
const require = createRequire(import.meta.url);
let pw; try { pw = require('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/')('playwright'); }
const root = path.resolve(import.meta.dirname, '..');
const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const [k, v] = a.slice(2).split('='); return [k, v ?? '1']; }));
const pos = args.filter((a) => !a.startsWith('--'));
const [model, out, ...cellArgs] = pos;
if (!model || !out) { console.error('ใช้: node tools/look.mjs <โมเดล> <ออก.png> [คลิป@วินาที/yaw/pitch ...]'); process.exit(1); }
const cells = (cellArgs.length ? cellArgs : ['@0/28', '@0/90', '@0/180', '@0/28!']).map((s) => {
  const sh = s.endsWith('!'); if (sh) s = s.slice(0, -1);
  const lk = {}; let ex; { const q = s.split(';'); s = q[0]; for (const kv of q.slice(1)) { const [k, v] = kv.split('='); if (k === 'ex') ex = Number(v); else lk[k] = Number(v); } }
  const [a, yaw, pitch, zoom, y] = s.split('/'); const [c, t] = a.split('@');
  const o = { t: Number(t ?? 0) }; if (c?.startsWith('#')) o.only = c.slice(1); else if (c) o.c = c; if (yaw) o.yaw = Number(yaw); if (pitch) o.pitch = Number(pitch); if (zoom) o.zoom = Number(zoom); if (y) o.y = Number(y); if (sh) o.s = 1; if (ex !== undefined) o.ex = ex; if (Object.keys(lk).length) o.look = lk; return o;
});
const dist = opt.dist ?? process.env.LOOK_DIST ?? path.join(root, 'dist');
if (!existsSync(path.join(dist, 'viewer.html'))) { console.error('ยังไม่มี', dist, '- รัน npx vite build ก่อน'); process.exit(1); }
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.png': 'image/png', '.json': 'application/json' };
const srv = createServer(async (q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  const f = u.startsWith('/models/') ? path.join(root, 'public', u) : path.join(dist, u);
  try { const b = await readFile(f); r.writeHead(200, { 'content-type': types[path.extname(f)] ?? 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end(); }
});
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
const cell = opt.cell ?? '260x320', cols = Math.min(Number(opt.cols ?? 6), cells.length);
const [cw, ch] = cell.split('x').map(Number);
const b = await pw.chromium.launch();
const p = await b.newPage({ viewport: { width: cw * cols, height: ch * Math.ceil(cells.length / cols) } });
const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => { if (m.type() === 'error' || m.text().includes('THREE.')) errs.push(m.text().slice(0, 1500)); });
const qs = new URLSearchParams({ m: model, cells: JSON.stringify(cells), cell, cols: String(cols), ...(opt.raw ? { raw: '1' } : {}), ...(opt.only ? { only: opt.only } : {}), ...(opt.spread ? { spread: opt.spread } : {}), ...(opt.bg ? { bg: opt.bg } : {}), ...(opt.outline ? { outline: opt.outline } : {}), ...(opt.mood ? { mood: opt.mood } : {}), ...(opt.look ? { look: opt.look } : {}) });
await p.goto(`http://127.0.0.1:${srv.address().port}/viewer.html?${qs}`);
await p.waitForFunction('window.__ready||window.__error', null, { timeout: 45000 }).catch(() => errs.push('หมดเวลารอ'));
const err = await p.evaluate('window.__error'); if (err) errs.push(err);
for (const l of (await p.evaluate('window.__info')) ?? []) console.log(l);
await p.screenshot({ path: out, omitBackground: opt.bg === 'none' });
if (errs.length) console.log('ข้อผิดพลาด:', [...new Set(errs)].slice(0, 3).join('\n'));
await b.close(); srv.close();
