/** เสิร์ฟไฟล์เกมจากก้อนเดียวที่ tools/pack-files.mjs สร้าง: [ความยาวสารบัญ 4 ไบต์][สารบัญ JSON][เนื้อไฟล์เรียงต่อกัน] */
export type Row = [type: string, at: number, size: number, br: 0 | 1, tag: string, cache: string];

let of: ArrayBuffer | null = null, table: Record<string, Row> = {}, base = 0;

export function fromPack(pack: ArrayBuffer, req: Request): Response {
  if (of !== pack) {
    const n = new DataView(pack).getUint32(0, true);
    table = JSON.parse(new TextDecoder().decode(new Uint8Array(pack, 4, n))) as Record<string, Row>; base = 4 + n; of = pack;
  }
  if (req.method !== 'GET' && req.method !== 'HEAD') return new Response(null, { status: 405, headers: { allow: 'GET, HEAD' } });
  let p = new URL(req.url).pathname; if (p.endsWith('/')) p += 'index.html';
  const f = Object.hasOwn(table, p) ? table[p] : undefined;
  if (!f) return new Response('ไม่พบไฟล์นี้', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store' } });
  const [type, at, size, br, tag, cache] = f, headers: Record<string, string> = { 'content-type': type, 'cache-control': cache, etag: `"${tag}"`, 'x-content-type-options': 'nosniff' };
  // เครื่องที่มีไฟล์รุ่นเดียวกันแล้วไม่ต้องโหลดซ้ำ (ทางผ่านอาจเติม W/ หน้า etag จึงดูแค่ตัวเลข)
  if (req.headers.get('if-none-match')?.includes(tag)) return new Response(null, { status: 304, headers });
  if (br) headers['content-encoding'] = 'br';
  const init: ResponseInit & { encodeBody?: 'automatic' | 'manual' } = { headers }; if (br) init.encodeBody = 'manual';
  return new Response(req.method === 'HEAD' ? null : new Uint8Array(pack, base + at, size), init);
}
