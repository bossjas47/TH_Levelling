/** เซิร์ฟเวอร์สำหรับเครื่องตัวเอง (Node): เสิร์ฟไฟล์เกมและ WebSocket ในพอร์ตเดียว บันทึกลง data/save.json */
import { createReadStream, existsSync, mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { networkInterfaces } from 'node:os';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { type WebSocket, WebSocketServer } from 'ws';
import { TICK_MS } from '../shared/net.ts';
import { Game } from './core/game.ts';
import type { Store } from './core/types.ts';

const PORT = Number(process.env.PORT ?? 8787), ROOT = resolve(import.meta.dirname, '../../dist'), FILE = resolve(process.env.SAVE ?? join(import.meta.dirname, '../../data/save.json'));

/** ที่เก็บแบบไฟล์เดียว เขียนไฟล์ชั่วคราวก่อนแล้วสลับ กันไฟล์พังถ้าดับกลางคัน */
class FileStore implements Store {
  private d: Record<string, unknown> = {};
  private timer: NodeJS.Timeout | null = null;
  async load() { if (existsSync(FILE)) this.d = JSON.parse(readFileSync(FILE, 'utf8')); return structuredClone(this.d); }
  async put(k: string, v: unknown) { if (v === null) delete this.d[k]; else this.d[k] = v; this.timer ??= setTimeout(() => this.flush(), 400); }
  flush() {
    if (this.timer) { clearTimeout(this.timer); this.timer = null; }
    mkdirSync(dirname(FILE), { recursive: true });
    writeFileSync(`${FILE}.tmp`, JSON.stringify(this.d)); renameSync(`${FILE}.tmp`, FILE);
  }
}
const MIME: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json', '.wasm': 'application/wasm' };

const store = new FileStore(), game = new Game(store);
await game.load();

const http = createServer((req, res) => {
  const url = new URL(req.url ?? '/', 'http://x');
  if (url.pathname === '/api/info') { res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' }).end(JSON.stringify(game.info())); return; }
  const path = normalize(join(ROOT, decodeURIComponent(url.pathname === '/' ? '/index.html' : url.pathname)));
  if (!path.startsWith(ROOT) || !existsSync(path) || !statSync(path).isFile()) { res.writeHead(404).end('not found'); return; }
  res.writeHead(200, { 'content-type': MIME[extname(path)] ?? 'application/octet-stream', 'cache-control': url.pathname.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache' });
  createReadStream(path).pipe(res);
});
const wss = new WebSocketServer({ noServer: true, maxPayload: 16384 });
http.on('upgrade', (req, sock, head) => {
  if (new URL(req.url ?? '/', 'http://x').pathname !== '/ws') { sock.destroy(); return; }
  wss.handleUpgrade(req, sock, head, (ws: WebSocket) => {
    ws.binaryType = 'arraybuffer';
    const s = game.open({ send: (d) => { if (ws.readyState === 1) ws.send(d); }, close: (c, w) => ws.close(c, w) }, req.socket.remoteAddress ?? '');
    ws.on('message', (d, bin) => game.message(s, bin ? (d as ArrayBuffer) : d.toString()));
    ws.on('close', () => game.close(s));
    ws.on('error', () => game.close(s));
  });
});
setInterval(() => { if (game.busy || game.players.size) game.tick(); }, TICK_MS);
http.listen(PORT, () => {
  console.log(`เงาพระนคร พร้อมแล้ว: http://localhost:${PORT}`);
  for (const l of Object.values(networkInterfaces())) for (const a of l ?? []) if (a.family === 'IPv4' && !a.internal) console.log(`  เพื่อนในวงแลนเข้าได้ที่ http://${a.address}:${PORT}`);
  if (!existsSync(ROOT)) console.log('  (ยังไม่มีไฟล์เกม รัน npm run build ก่อน หรือใช้ npm run dev)');
});
const stop = async () => { await game.saveAll(); store.flush(); process.exit(0); };
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
