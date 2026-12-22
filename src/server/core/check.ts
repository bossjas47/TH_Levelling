/** ตรวจรูปร่างข้อความจากเครื่องผู้เล่นก่อนใช้: ข้อมูลจากภายนอกเชื่อถือไม่ได้ */
import type { Up } from '../../shared/net.ts';

/** i จำนวนเต็ม  n ตัวเลข  s ข้อความ  p จุด [x,z]  l รายการเลข  b จริง/เท็จ  o วัตถุ  (ต่อท้าย ? = ไม่บังคับ) */
const RULES: { [K in Up['t']]: Record<string, string> } = {
  hello: { v: 'i', code: 's', name: 's', pin: 's', token: 's?' }, make: { cls: 's', look: 'o' }, ready: {}, ping: { c: 'n', r: 'n' },
  cast: { n: 'i', a: 's', y: 'n', p: 'p?', at: 'n' }, hit: { n: 'i', h: 'i', e: 'l', p: 'p?' }, dodge: { y: 'n', at: 'n' }, use: { g: 's' },
  order: { o: 's', tg: 'i?', p: 'p?' }, carve: { id: 'i', q: 'i' }, lift: { id: 'i' }, rise: { wake: 'b?' }, swap: { id: 'i?' }, domain: {},
  open: { g: 's', lv: 'i' }, join: { z: 's' }, leave: {}, retry: {}, chest: { i: 'i' }, rest: {}, chat: { m: 's' }, emote: { e: 's' },
  equip: { u: 'i' }, unequip: { s: 's' }, sell: { u: 'l', salt: 'b?' }, lock: { u: 'i' }, enhance: { u: 'i' }, buy: { g: 's', n: 'i' }, trade: { i: 'i' },
  forge: { k: 's', s: 's', g: 's' }, box: {}, alloc: { a: 'o' }, respec: { k: 's' }, skill: { id: 's' }, path: { id: 's' }, title: { id: 's' }, look: { look: 'o' }, class: { cls: 's' },
  team: { l: 'l' }, fuse: { u: 'i', w: 'i' }, promote: { u: 'i' }, train: { u: 'i', n: 'i' }, release: { u: 'l' }, rename: { u: 'i', n: 's' }, quest: {}, daily: {}, travel: { to: 's' },
  repin: { id: 'i' }, erase: { name: 's' }, duel: { k: 's', id: 'i?', side: 'i?', mode: 's?', army: 'b?' },
};
const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e12;
function ok(v: unknown, k: string): boolean {
  switch (k) {
    case 'i': return num(v) && Number.isInteger(v);
    case 'n': return num(v);
    case 's': return typeof v === 'string' && v.length <= 200;
    case 'p': return Array.isArray(v) && v.length === 2 && num(v[0]) && num(v[1]);
    case 'l': return Array.isArray(v) && v.length <= 200 && v.every((x) => num(x) && Number.isInteger(x));
    case 'b': return typeof v === 'boolean';
    default: return !!v && typeof v === 'object' && !Array.isArray(v);
  }
}
export function parseUp(d: string): Up | null {
  let m: unknown;
  try { m = JSON.parse(d); } catch { return null; }
  if (!m || typeof m !== 'object') return null;
  const o = m as Record<string, unknown>, t = o.t;
  if (typeof t !== 'string' || !Object.hasOwn(RULES, t)) return null;
  const r = RULES[t as Up['t']];
  for (const k in r) {
    const q = r[k]!, opt = q.length > 1;
    if (o[k] === undefined || o[k] === null) { if (!opt) return null; delete o[k]; continue; }
    if (!ok(o[k], q[0]!)) return null;
  }
  return o as unknown as Up;
}
