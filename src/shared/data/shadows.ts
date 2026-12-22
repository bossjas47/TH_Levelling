/** คณะเงา: ทหารเงาที่ฉลุมาจากศัตรู */
import { clamp } from '../rng.ts';
import { MOBS } from './mobs.ts';
import { expectAtk, expectHp, LEVEL_CAP, mobExp } from './stats.ts';

export const GRADES = [
  { name: 'พลเงา', color: '#a9a4b8', pow: 1 }, { name: 'นายหมู่เงา', color: '#7ccf9a', pow: 1.3 }, { name: 'นายกองเงา', color: '#5aa8ff', pow: 1.75 },
  { name: 'ขุนศึกเงา', color: '#b77bff', pow: 2.5 }, { name: 'แม่ทัพเงา', color: '#ffb53a', pow: 3.9 },
] as const;
export interface Shadow {
  u: number; /** ชนิด */ k: string; /** ชั้น 0..4 */ g: number; l: number; x: number; /** ดาว 0..5 */ s: number; /** ชื่อที่เจ้านายตั้ง */ n?: string; /** ล็อกกันปล่อยพลาด */ lock?: 1;
}
export const STAR_MAX = 5;
export const ARMY_BASE = 30;
/** จุคณะเงาได้กี่ตน */
export const armyCap = (level: number) => ARMY_BASE + Math.floor(level / 2);
/** พาออกรบได้กี่ตน ตามจำนวนผู้เล่นในเกต (ไม่ให้ฉากแน่นเกิน) */
export function fieldCap(players: number, level: number, slots: number): number {
  const cap = [0, 10, 8, 7, 6, 5, 5, 4][clamp(players, 1, 7)]!;
  const grown = 2 + Math.floor(level / 8);
  return Math.min(cap, grown + slots);
}
/** ช่องจัดทัพสูงสุด */
export const TEAM_MAX = 10;

export function shadowPower(s: Shadow): number {
  return GRADES[s.g]!.pow * (1 + 0.07 * s.s);
}
export function shadowStats(s: Shadow, might: number) {
  const p = shadowPower(s), m = MOBS[s.k];
  const tank = m?.role === 'tank' ? 1.5 : m?.role === 'boss' ? 1.3 : m?.role === 'ranged' || m?.role === 'support' || m?.role === 'flyer' ? 0.75 : 1;
  return { atk: expectAtk(s.l) * 0.34 * p * might, hp: Math.round(expectHp(s.l) * 0.95 * p * tank * (0.6 + 0.4 * might)) };
}
export const shadowExpNext = (l: number) => (l >= LEVEL_CAP ? Number.POSITIVE_INFINITY : Math.round(26 * mobExp(l) * (0.6 + 0.02 * l)));
/** มานาที่เสียเมื่อเงาก่อร่างใหม่ */
export const reformCost = (s: Shadow) => Math.round(5 + s.g * 6 + s.s);
export const REFORM_SEC = 5;

/** โอกาสฉลุสำเร็จ  q = คุณภาพจังหวะ 0 พลาด 1 ดี 2 คม */
export function carveChance(tier: 0 | 1 | 2, stat: number, q: 0 | 1 | 2, pity: number, gap: number): number {
  const b = [0.62, 0.36, 0.16][tier]!;
  return clamp((b + stat / 100 + pity * [0.1, 0.08, 0.07][tier]!) * [0.35, 1, 1.55][q]! * clamp(1 - Math.max(0, gap) * 0.05, 0.3, 1), 0.02, 0.97);
}
export const carveTries = (tier: 0 | 1 | 2) => (tier === 2 ? 3 : 1);

/** หลอมรวมเงาชนิดเดียวกัน: +1 ดาว  ครบ 5 ดาวเลื่อนชั้น */
export function gradeCap(k: string): number {
  const m = MOBS[k];
  return m ? (m.tier === 2 ? 4 : m.tier === 1 ? 4 : 3) : 3;
}
export const promoteCost = (s: Shadow) => ({ shard: 8 * (s.g + 1) * (s.g + 1), gold: 200 * (s.g + 1) * (s.g + 2) });
export const releaseShards = (s: Shadow) => 1 + s.g * s.g * 2 + s.s;

/** คำสั่งคณะเงา */
export const ORDERS = [
  { id: 'follow', name: 'ตามนาย', icon: 'follow' }, { id: 'attack', name: 'รุมเป้าหมาย', icon: 'sword' }, { id: 'hold', name: 'ยึดจุด', icon: 'flag' },
  { id: 'guard', name: 'คุ้มกัน', icon: 'shield' }, { id: 'free', name: 'บุกอิสระ', icon: 'swarm' }, { id: 'recall', name: 'เรียกกลับเข้าเงา', icon: 'recall' },
] as const;
/** 'seal' ใช้ตอนบอสตั้งเกราะ: กระจายเงาไปยึดจุดกลไก */
export type Order = (typeof ORDERS)[number]['id'] | 'seal';
