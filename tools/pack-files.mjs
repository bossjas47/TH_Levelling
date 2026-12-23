// รวมทุกไฟล์ใน dist เป็นก้อนเดียวที่บีบแล้ว สำหรับขึ้น Cloudflare แบบชิ้นเดียว (อ่านกลับใน src/server/files.ts)
//   node tools/pack-files.mjs [โฟลเดอร์ต้นทาง] [ไฟล์ปลายทาง]
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { promisify } from 'node:util';
import { brotliCompress, constants as Z } from 'node:zlib';

const TYPES = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json', webmanifest: 'application/manifest+json', svg: 'image/svg+xml', png: 'image/png', webp: 'image/webp', woff: 'font/woff', woff2: 'font/woff2', glb: 'model/gltf-binary' };
const br = promisify(brotliCompress);

/** กฎแคชจากไฟล์ _headers ตัวเดียวกับที่ Static Assets ใช้ */
function rules(dir) {
  const out = []; let at = null, text = ''; try { text = readFileSync(path.join(dir, '_headers'), 'utf8'); } catch { return out; }
  for (const l of text.split(/\r?\n/)) { if (/^\//.test(l)) at = l.trim(); else { const m = /^\s+cache-control:\s*(.+)$/i.exec(l); if (m && at) out.push([at.replace(/\*$/, ''), m[1].trim()]); } }
  return out;
}

export async function pack(dir) {
  const cache = rules(dir), names = readdirSync(dir, { recursive: true, withFileTypes: true }).filter((e) => e.isFile() && e.name !== '_headers').map((e) => path.join(e.parentPath, e.name)).sort();
  const files = await Promise.all(names.map(async (f) => {
    const url = '/' + path.relative(dir, f).split(path.sep).join('/'), type = TYPES[path.extname(f).slice(1)];
    if (!type) throw new Error(`ไม่รู้จักชนิดไฟล์ ${url} เติมใน TYPES ก่อน`);
    const raw = readFileSync(f), z = await br(raw, { params: { [Z.BROTLI_PARAM_QUALITY]: 11, [Z.BROTLI_PARAM_LGWIN]: 24, [Z.BROTLI_PARAM_SIZE_HINT]: raw.length } }), on = z.length < raw.length * 0.97;
    return { url, type, body: on ? z : raw, br: on ? 1 : 0, tag: createHash('sha256').update(raw).digest('hex').slice(0, 20), cache: cache.find(([p]) => url.startsWith(p))?.[1] ?? 'public, max-age=0, must-revalidate', raw: raw.length };
  }));
  let at = 0; const table = {}; for (const f of files) { table[f.url] = [f.type, at, f.body.length, f.br, f.tag, f.cache]; at += f.body.length; }
  const head = Buffer.from(JSON.stringify(table)), n = Buffer.alloc(4); n.writeUInt32LE(head.length);
  return { data: Buffer.concat([n, head, ...files.map((f) => f.body)]), count: files.length, raw: files.reduce((s, f) => s + f.raw, 0) };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const root = path.resolve(import.meta.dirname, '..'), src = path.resolve(process.argv[2] ?? path.join(root, 'dist')), dst = path.resolve(process.argv[3] ?? path.join(root, '.pack', 'files.bin'));
  const r = await pack(src); mkdirSync(path.dirname(dst), { recursive: true }); writeFileSync(dst, r.data);
  console.log(`รวม ${r.count} ไฟล์ ${(r.raw / 1e6).toFixed(1)} MB เหลือ ${(r.data.length / 1e6).toFixed(1)} MB → ${path.relative(root, dst)}`);
}
