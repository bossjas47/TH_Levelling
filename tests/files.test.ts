import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { brotliDecompressSync } from 'node:zlib';
import { afterAll, describe, expect, it } from 'vitest';
import { fromPack } from '../src/server/files.ts';

const dir = mkdtempSync(join(tmpdir(), 'ngao-')), src = join(dir, 'in'), out = join(dir, 'files.bin');
afterAll(() => rmSync(dir, { recursive: true, force: true }));

describe('ไฟล์เกมแบบชิ้นเดียว', () => {
  const noise = Buffer.from(Array.from({ length: 4000 }, (_, i) => (Math.imul(i ^ 0x9e37, 0x5bd1e995) >>> 13) & 255));
  const files: Record<string, Buffer> = { 'index.html': Buffer.from('<!doctype html>เงาพระนคร'), 'assets/a-1.js': Buffer.from('let x = 1;\n'.repeat(900)), 'models/m.glb': Buffer.from('glTF'.repeat(500)), 'thumbs/t.webp': noise };
  mkdirSync(join(src, 'assets'), { recursive: true }); mkdirSync(join(src, 'models')); mkdirSync(join(src, 'thumbs'));
  for (const [n, b] of Object.entries(files)) writeFileSync(join(src, n), b);
  writeFileSync(join(src, '_headers'), '/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n');
  execFileSync(process.execPath, [resolve(import.meta.dirname, '../tools/pack-files.mjs'), src, out]);
  const b = readFileSync(out), pack = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer;
  const get = (p: string, init?: RequestInit) => fromPack(pack, new Request(`https://x.test${p}`, init));
  const body = async (r: Response) => { const d = Buffer.from(await r.arrayBuffer()); return r.headers.get('content-encoding') === 'br' ? brotliDecompressSync(d) : d; };

  it('ได้ไฟล์กลับมาตรงทุกไบต์ ชนิดและแคชถูก', async () => {
    for (const [n, want] of Object.entries(files)) { const r = get(`/${n}`); expect(r.status).toBe(200); expect((await body(r)).equals(want), n).toBe(true); }
    expect((await body(get('/?dev=1'))).equals(files['index.html']!)).toBe(true);
    expect(get('/index.html').headers.get('content-type')).toBe('text/html; charset=utf-8');
    expect(get('/assets/a-1.js').headers.get('cache-control')).toContain('immutable');
    expect(get('/models/m.glb').headers.get('cache-control')).toContain('must-revalidate');
  });
  it('มีรุ่นเดิมแล้วไม่ส่งซ้ำ ของที่ไม่มีตอบ 404', async () => {
    const tag = get('/models/m.glb').headers.get('etag')!;
    const same = get('/models/m.glb', { headers: { 'if-none-match': `W/${tag}` } }); expect(same.status).toBe(304); expect((await same.arrayBuffer()).byteLength).toBe(0);
    expect(get('/models/m.glb', { headers: { 'if-none-match': '"อื่น"'.replace('อื่น', 'x') } }).status).toBe(200);
    for (const p of ['/_headers', '/nope.js', '/constructor', '/models', '/../package.json']) expect(get(p).status, p).toBe(404);
    const head = get('/index.html', { method: 'HEAD' }); expect(head.status).toBe(200); expect((await head.arrayBuffer()).byteLength).toBe(0);
    expect(get('/index.html', { method: 'POST' }).status).toBe(405);
  });
});
