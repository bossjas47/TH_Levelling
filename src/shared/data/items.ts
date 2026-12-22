/** อุปกรณ์ ของใช้ การตีบวก และร้านค้า */
import type { Rng } from '../rng.ts';
import type { ClassId } from './classes.ts';
import { GATES, GATE_IDS } from './gates.ts';
import type { GateId } from './mobs.ts';
import type { ModKey, Mods } from './stats.ts';

export const SLOTS = ['weapon', 'armor', 'gloves', 'boots', 'charm'] as const;
export type Slot = (typeof SLOTS)[number];
export const SLOT_NAMES: Record<Slot, string> = { weapon: 'อาวุธ', armor: 'เกราะ', gloves: 'ปลอกมือ', boots: 'รองเท้า', charm: 'เครื่องราง' };
export const RARITY = [
  { name: 'ธรรมดา', color: '#b9b4ad' }, { name: 'ดี', color: '#7ccf6a' }, { name: 'หายาก', color: '#5aa8ff' }, { name: 'วิเศษ', color: '#b77bff' }, { name: 'ตำนาน', color: '#ffb53a' },
] as const;
const RAR_MULT = [0.82, 0.93, 1.06, 1.22, 1.42];

export interface Item {
  /** เลขประจำชิ้น */ u: number; s: Slot; r: number; l: number; /** ตีบวก */ p: number; /** เกตต้นทาง */ o: GateId;
  /** ออปชันเสริม */ m: [ModKey, number][]; /** ล็อกกันขายพลาด */ k?: 1; /** แต้มกันพลาดตีบวก */ f?: number;
}

const WEAPON_NAMES: Record<ClassId, string> = { assassin: 'เขี้ยวคู่', boxer: 'เชือกคาดหมัด', guardian: 'ดั้งและดาบ', glaive: 'ง้าว', ranger: 'คันธนู', mystic: 'เหล็กจาร', healer: 'ไม้เท้ากระดิ่ง' };
const NOUN: Record<Exclude<Slot, 'weapon'>, string> = { armor: 'เกราะ', gloves: 'ปลอกมือ', boots: 'รองเท้า', charm: 'เครื่องราง' };
const ORIGIN: Record<GateId, string> = { E: 'ท่อราตรี', D: 'รางเงียบ', C: 'ผลึกม่วง', B: 'ใบจันทร์', A: 'หิมพานต์', S: 'บาดาล' };
const TOP: Record<GateId, string> = { E: 'พญาตะกวด', D: 'สิบสามนาฬิกา', C: 'ยักษ์เสาเข็ม', B: 'นางใบจันทร์', A: 'งวงพายุ', S: 'กลืนแสง' };
export function itemName(i: Item, cls: ClassId): string {
  const n = i.s === 'weapon' ? WEAPON_NAMES[cls] : NOUN[i.s];
  return `${n}${i.r === 4 ? TOP[i.o] : ORIGIN[i.o]}${i.p ? ` +${i.p}` : ''}`;
}

export const ENH_MAX = 10;
const enh = (p: number) => 1 + 0.07 * p + (p >= 7 ? 0.03 * (p - 6) : 0);
const base = (l: number) => 8 + 5.2 * l + 0.027 * l * l;
/** ค่าหลักของชิ้นนั้น */
export function mainMods(i: Item): Mods {
  const q = RAR_MULT[i.r]! * enh(i.p), l = i.l;
  switch (i.s) {
    case 'weapon': return { atk: Math.round(base(l) * q) };
    case 'armor': return { hp: Math.round((36 + 14 * l) * q), def: Math.round((4 + 1.25 * l) * q) };
    case 'gloves': return { atk: Math.round(base(l) * 0.28 * q), crit: Math.round((1.5 + 0.7 * i.r) * 10 * (1 + 0.04 * i.p)) / 10 };
    case 'boots': return { def: Math.round((2 + 0.6 * l) * q), hp: Math.round((14 + 5 * l) * q), move: Math.round((1.5 + 0.8 * i.r) * 10) / 10 };
    case 'charm': return { mp: Math.round((14 + 1.3 * l) * q), might: Math.round((3 + 2.2 * i.r) * (1 + 0.05 * i.p) * 10) / 10, atk: Math.round(base(l) * 0.14 * q) };
  }
}
/** ออปชันเสริม: [คีย์, ต่ำสุด, สูงสุด, ช่องที่ออกได้] */
const SUBS: [ModKey, number, number, Slot[]][] = [
  ['atkP', 2, 5, ['weapon', 'gloves', 'charm']], ['hpP', 2, 6, ['armor', 'boots', 'charm']], ['defP', 3, 8, ['armor', 'boots', 'gloves']], ['crit', 1.5, 4, ['weapon', 'gloves', 'charm']],
  ['critDmg', 6, 16, ['weapon', 'gloves', 'charm']], ['aspd', 2, 5, ['weapon', 'gloves', 'boots']], ['cdr', 2, 5, ['weapon', 'charm', 'armor']], ['might', 4, 12, ['charm', 'armor', 'weapon', 'boots']],
  ['stagger', 4, 10, ['weapon', 'gloves']], ['regenMp', 0.5, 1.6, ['charm', 'armor']], ['steal', 0.6, 1.8, ['weapon', 'gloves']], ['move', 1.5, 4, ['boots']], ['loot', 4, 10, ['charm', 'boots', 'gloves']],
  ['exp', 2, 6, ['charm', 'armor']], ['boss', 3, 8, ['weapon', 'gloves']], ['ult', 4, 10, ['charm', 'boots']], ['guard', 1, 3, ['armor']], ['heal', 4, 10, ['charm', 'weapon']], ['carve', 2, 6, ['charm', 'gloves']],
];
export function rollItem(rng: Rng, u: number, l: number, o: GateId, r: number, slot?: Slot): Item {
  const s = slot ?? rng.weigh([['weapon', 22], ['armor', 21], ['gloves', 20], ['boots', 19], ['charm', 18]] as const);
  const pool = rng.shuffle(SUBS.filter((x) => x[3].includes(s)).slice());
  const m: [ModKey, number][] = [];
  for (let i = 0; i < Math.min(r, pool.length); i++) {
    const [k, a, b] = pool[i]!;
    m.push([k, Math.round(rng.range(a, b) * (0.85 + 0.1 * r) * 10) / 10]);
  }
  return { u, s, r, l, p: 0, o, m };
}
export function itemMods(i: Item): Mods {
  const o: Mods = { ...mainMods(i) };
  for (const [k, v] of i.m) o[k] = (o[k] ?? 0) + v;
  return o;
}
/** โบนัสเมื่อใส่ของจากเกตเดียวกัน 2 / 4 ชิ้น */
export const SETS: Record<GateId, { name: string; two: Mods; four: Mods }> = {
  E: { name: 'ชุดท่อราตรี', two: { move: 4 }, four: { atkP: 6, dodges: 1 } },
  D: { name: 'ชุดรางเงียบ', two: { cdr: 4 }, four: { cdr: 8, ult: 12 } },
  C: { name: 'ชุดผลึกม่วง', two: { defP: 10 }, four: { stagger: 22, guard: 5 } },
  B: { name: 'ชุดใบจันทร์', two: { regenHp: 0.4 }, four: { steal: 2.5, heal: 15 } },
  A: { name: 'ชุดหิมพานต์', two: { crit: 5 }, four: { critDmg: 30, aspd: 6 } },
  S: { name: 'ชุดบาดาล', two: { might: 15 }, four: { might: 25, slots: 1, boss: 8 } },
};
export function setMods(items: Item[]): Mods[] {
  const n = new Map<GateId, number>();
  for (const i of items) n.set(i.o, (n.get(i.o) ?? 0) + 1);
  const o: Mods[] = [];
  for (const [g, c] of n) { if (c >= 2) o.push(SETS[g].two); if (c >= 4) o.push(SETS[g].four); }
  return o;
}
/** คะแนนไว้เทียบว่าชิ้นไหนดีกว่า */
export function itemScore(i: Item): number {
  const m = itemMods(i);
  const W: Partial<Record<ModKey, number>> = { atk: 1, hp: 0.16, def: 1.6, mp: 0.5 };
  let s = 0;
  const L = base(i.l);
  for (const k in m) { const v = m[k as ModKey]!; s += W[k as ModKey] !== undefined ? v * W[k as ModKey]! : v * L * 0.011; }
  return Math.round(s);
}
export const sellPrice = (i: Item) => Math.round((8 + i.l * 3.2) * (1 + i.r * 0.9) * (1 + i.p * 0.25));
/** ย่อยของได้เศษเงา */
export const saltShards = (i: Item) => 1 + i.r * 2 + Math.floor(i.l / 20);

/** ตีบวก: โอกาส ค่าใช้จ่าย (พลาดแล้วของไม่หาย แต่สะสมแต้มกันพลาด) */
export const enhanceCost = (i: Item) => ({ gold: Math.round((40 + i.l * 9) * (1 + i.p * 0.55)), crystal: 1 + Math.floor(i.p / 2) + Math.floor(i.l / 40) });
export const enhanceChance = (i: Item) => Math.min(1, [1, 1, 1, 0.9, 0.8, 0.68, 0.55, 0.44, 0.34, 0.26][i.p]! + (i.f ?? 0) * 0.08);

// ---------------------------------------------------------------- ของใช้และวัสดุ
export const GOODS = {
  hp: { name: 'ชาสมุนไพรแดง', desc: 'ฟื้นเลือด 45 % ใน 2 วินาที', icon: 'potion', color: '#ff5a5a', price: 45, max: 20 },
  mp: { name: 'ชาดำเย็นคืนแรง', desc: 'ฟื้นมานา 60 % ทันที', icon: 'potion', color: '#58a8ff', price: 40, max: 20 },
  full: { name: 'พลังฟื้นคืน', desc: 'จากภารกิจฝึกประจำวัน: ฟื้นเลือด มานา และล้างสถานะร้ายทั้งหมดทันที', icon: 'sun', color: '#ffd86b', price: 0, max: 5 },
  wake: { name: 'ด้ายเรียกขวัญ', desc: 'ลุกขึ้นเองได้ 1 ครั้งเมื่อล้มในเกต', icon: 'thread', color: '#fff1c8', price: 260, max: 5 },
  crystal: { name: 'ผลึกเสริม', desc: 'ใช้ตีบวกอุปกรณ์', icon: 'crystal', color: '#c77dff', price: 90, max: 9999 },
  shard: { name: 'เศษเงา', desc: 'ใช้เลื่อนชั้นและฝึกทหารเงา', icon: 'shard', color: '#8f7bd8', price: 0, max: 9999 },
  core: { name: 'แกนเจ้าเกต', desc: 'หัวใจของบอส ใช้แลกอุปกรณ์วิเศษกับช่างตีเหล็ก', icon: 'core', color: '#ff7d33', price: 0, max: 999 },
  box: { name: 'กล่องสุ่มเงา', desc: 'เปิดแล้วได้อุปกรณ์หรือวัสดุแบบสุ่ม', icon: 'box', color: '#4fd8ff', price: 0, max: 99 },
} as const;
export type Good = keyof typeof GOODS;
export const GOOD_IDS = Object.keys(GOODS) as Good[];
export type Goods = Record<Good, number>;
export const BAG_SIZE = 60;

export const mobGold = (l: number) => 3 + l * 1.1;
/** แลกแกนเจ้าเกตเป็นอุปกรณ์ */
export const FORGE = { epic: { core: 3, gold: 1200, r: 3 }, legend: { core: 12, gold: 6000, r: 4 } } as const;

/** ของในร้านนายหน้าเงียบ เปลี่ยนทุกวัน */
export function traderStock(rng: Rng, level: number): { item: Item; price: number }[] {
  const o: { item: Item; price: number }[] = [];
  const near = GATE_IDS.filter((g) => GATES[g].lv[0] <= level + 4);
  for (let i = 0; i < 6; i++) {
    const r = rng.weigh([[1, 30], [2, 45], [3, 22], [4, 3]] as const);
    const g = near[Math.max(0, near.length - 1 - rng.int(2))]!;
    const it = rollItem(rng, -(i + 1), Math.max(1, level + rng.between(-1, 3)), g, r);
    o.push({ item: it, price: Math.round(sellPrice(it) * 9) });
  }
  return o;
}
