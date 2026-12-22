// ถ่ายภาพฉากในเกมจริง (ใช้ตอนพัฒนา):  node tools/shot.mjs <รายการ.json> <โฟลเดอร์ออก> [--size=1280x720] [--q=high] [--nobuild]
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import path from 'node:path';
const require = createRequire(import.meta.url);
let pw; try { pw = require('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/')('playwright'); }
const root = path.resolve(import.meta.dirname, '..'), args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const [k, v] = a.slice(2).split('='); return [k, v ?? '1']; })), pos = args.filter((a) => !a.startsWith('--'));
const dist = opt.dist ?? process.env.LAB_DIST ?? path.join(root, 'node_modules/.lab');
if (!opt.nobuild) execSync(`npx vite build --outDir ${dist} --emptyOutDir --logLevel error`, { cwd: root, stdio: 'inherit', env: { ...process.env, LAB: '1' } });
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.glb': 'model/gltf-binary', '.png': 'image/png', '.json': 'application/json', '.woff2': 'font/woff2', '.woff': 'font/woff' };
const srv = createServer(async (q, r) => { const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), f = u.startsWith('/models/') ? path.join(root, 'public', u) : path.join(dist, u); try { const b = await readFile(f); r.writeHead(200, { 'content-type': types[path.extname(f)] ?? 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
const [w, h] = (opt.size ?? '1280x720').split('x').map(Number), list = JSON.parse(await readFile(pos[0], 'utf8')), out = pos[1]; await mkdir(out, { recursive: true });
const b = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: w, height: h } }), errs = new Set();
p.on('pageerror', (e) => errs.add(String(e.stack ?? e))); p.on('console', (m) => { if (m.type() === 'error' || m.text().includes('THREE.')) errs.add(m.text().slice(0, 1800)); });
await p.goto(`http://127.0.0.1:${srv.address().port}/lab.html?q=${opt.q ?? 'high'}`); await p.waitForFunction('window.ready', null, { timeout: 60000 }).catch(() => {});
for (const [i, c] of list.entries()) {
  const t = Date.now();
  try { console.log(c.name ?? i, await p.evaluate((q) => window.shot(q), c), `${Date.now() - t} ms`); await p.screenshot({ path: path.join(out, `${c.name ?? i}.png`), timeout: 120000 }); } catch (e) { console.log(c.name ?? i, 'พัง', String(e).slice(0, 900)); }
}
if (errs.size) console.log('ข้อผิดพลาด:\n' + [...errs].slice(0, 4).join('\n----\n'));
await b.close(); srv.close();
