/** ค่าสถานะ 5 อย่าง เลเวล และสูตรทั้งหมด (ใช้ชุดเดียวกันทั้งเซิร์ฟเวอร์และหน้าต่างสถานะ)
 *
 *  เลเวลขึ้น 1 ครั้ง: ทุกค่า +1 อัตโนมัติ, ได้แต้มว่าง 5 แต้มไว้อัปเอง, แต้มสกิล 1 แต้ม
 *  ภารกิจฝึกประจำวัน: แต้มว่าง +3 */
import { clamp } from '../rng.ts';
import type { ClassId } from './classes.ts';

export const STATS = ['str', 'agi', 'vit', 'int', 'sen'] as const;
export type StatKey = (typeof STATS)[number];
export type StatMap = Record<StatKey, number>;
export const LEVEL_CAP = 100;
export const BASE_STAT = 10;
export const POINTS_PER_LEVEL = 5;
export const DAILY_POINTS = 3;
export const RESPEC_NOTE = 'คืนแต้มได้ฟรีเมื่ออยู่ในเมือง';

export const STAT_INFO: Record<StatKey, { name: string; en: string; desc: string }> = {
  str: { name: 'พลัง', en: 'STR', desc: 'ตีกายภาพแรงขึ้น ทำให้ศัตรูเสียหลักไวขึ้น' },
  agi: { name: 'ว่องไว', en: 'AGI', desc: 'ตีเร็ว วิ่งเร็ว คริติคอลแรงขึ้น' },
  vit: { name: 'อึด', en: 'VIT', desc: 'เลือดและพลังป้องกันเพิ่ม' },
  int: { name: 'ปัญญา', en: 'INT', desc: 'พลังเวท มานา คูลดาวน์ลด เงาแข็งแกร่งขึ้น' },
  sen: { name: 'สัมผัส', en: 'SEN', desc: 'โอกาสคริติคอล ฉลุเงาสำเร็จ และของดรอปดีขึ้น' },
};

/** ตัวปรับค่าที่ของ ฉายา สกิลติดตัว และหลักไมล์ใช้ร่วมกัน (P = เปอร์เซ็นต์) */
export const MODS = {
  atk: 'พลังโจมตี', hp: 'เลือดสูงสุด', mp: 'มานาสูงสุด', def: 'ป้องกัน',
  atkP: 'พลังโจมตี %', hpP: 'เลือดสูงสุด %', mpP: 'มานาสูงสุด %', defP: 'ป้องกัน %',
  crit: 'โอกาสคริติคอล %', critDmg: 'ความแรงคริติคอล %', aspd: 'ความเร็วโจมตี %', move: 'ความเร็วเคลื่อนที่ %', cdr: 'ลดคูลดาวน์ %',
  stagger: 'แรงเสียหลัก %', might: 'พลังกองเงา %', carve: 'โอกาสฉลุเงา %', loot: 'ของดรอป %', gold: 'เบี้ยที่ได้ %', exp: 'ค่าประสบการณ์ %',
  regenHp: 'ฟื้นเลือดต่อวินาที %', regenMp: 'ฟื้นมานาต่อวินาที', steal: 'ดูดเลือด %', guard: 'ลดความเสียหายที่ได้รับ %', ult: 'เกจไม้ตาย %',
  dodges: 'จำนวนครั้งที่ม้วนหลบ', slots: 'ช่องทหารเงา', boss: 'ความเสียหายต่อบอส %', heal: 'แรงรักษา %',
} as const;
export type ModKey = keyof typeof MODS;
export type Mods = Partial<Record<ModKey, number>>;

/** ความสามารถพิเศษที่ไม่ใช่ตัวเลข */
export type Perk = 'lastStand' | 'undying' | 'execute' | 'echo' | 'wideCarve' | 'keenDodge' | 'dodgeHeal' | 'shadowRush' | 'overcrit';
export const PERK_TEXT: Record<Perk, string> = {
  lastStand: 'เลือดต่ำกว่า 30 % ได้รับความเสียหายลดลงหนึ่งในสี่',
  undying: 'รอดจากการโจมตีที่ถึงตาย 1 ครั้ง ทุก 3 นาที',
  execute: 'ตีศัตรูที่เลือดต่ำกว่า 25 % แรงขึ้น 20 %',
  echo: 'มีโอกาส 15 % ที่สกิลจะไม่ติดคูลดาวน์',
  wideCarve: 'วงจังหวะฉลุเงากว้างขึ้น',
  keenDodge: 'ช่วงหลบสมบูรณ์แบบนานขึ้น',
  dodgeHeal: 'หลบสมบูรณ์แบบฟื้นเลือด 6 %',
  shadowRush: 'เงาที่ล้มก่อร่างใหม่เร็วขึ้นเท่าตัว',
  overcrit: 'คริติคอลส่วนที่เกิน 60 % กลายเป็นความแรงคริติคอล',
};

/** หลักไมล์ของค่าสถานะ: อัปถึงเท่าไรได้อะไร */
export const MILESTONES: Record<StatKey, { at: number; mods?: Mods; perk?: Perk }[]> = {
  str: [{ at: 30, mods: { stagger: 12 } }, { at: 60, mods: { atkP: 6 } }, { at: 100, mods: { boss: 10 } }, { at: 150, perk: 'execute' }, { at: 220, mods: { atkP: 12, stagger: 20 } }],
  agi: [{ at: 30, mods: { dodges: 1 } }, { at: 60, mods: { aspd: 6 } }, { at: 100, mods: { move: 6, critDmg: 20 } }, { at: 150, perk: 'dodgeHeal' }, { at: 220, mods: { dodges: 1, aspd: 10 } }],
  vit: [{ at: 30, mods: { regenHp: 0.3 } }, { at: 60, perk: 'lastStand' }, { at: 100, mods: { hpP: 10 } }, { at: 150, mods: { guard: 8 } }, { at: 220, perk: 'undying' }],
  int: [{ at: 30, mods: { regenMp: 2 } }, { at: 60, mods: { cdr: 5 } }, { at: 100, mods: { slots: 1 } }, { at: 150, perk: 'shadowRush' }, { at: 220, mods: { slots: 1 }, perk: 'echo' }],
  sen: [{ at: 30, perk: 'keenDodge' }, { at: 60, mods: { crit: 5 } }, { at: 100, perk: 'wideCarve' }, { at: 150, mods: { loot: 20, gold: 20 } }, { at: 220, perk: 'overcrit' }],
};

// ---------------------------------------------------------------- เส้นโค้งพื้นฐาน: ทุกอย่างในเกมตั้งค่าเทียบกับสองเส้นนี้
/** พลังโจมตีที่ผู้เล่นทั่วไปควรมี ณ เลเวลนั้น */
export const expectAtk = (l: number) => 62 + 22 * (l - 1) + 0.04 * (l - 1) * (l - 1);
/** เลือดที่ผู้เล่นทั่วไปควรมี ณ เลเวลนั้น */
export const expectHp = (l: number) => 390 + 38 * (l - 1) + 0.12 * (l - 1) * (l - 1);
/** ผู้เล่นโตเร็วกว่าเส้นข้างบนเพราะของ สกิล และกองเงา เกตจึงต้องหนาและดุขึ้นตามเลเวล */
export const toughness = (l: number, boss: boolean) => 1 + (boss ? 0.032 : 0.014) * (l - 1);
export const danger = (l: number) => 1.05 + 0.02 * (l - 1);
/** ค่าประสบการณ์จากมอนตัวเล็กหนึ่งตัว */
export const mobExp = (l: number) => 10 * (1 + 0.18 * (l - 1));
/** ค่าประสบการณ์ที่ต้องใช้เพื่อขึ้นเลเวลถัดไป (หนึ่งเกตจบให้ราว 72 หน่วยมอนเล็ก) */
export function expNext(l: number): number {
  if (l >= LEVEL_CAP) return Number.POSITIVE_INFINITY;
  const early = l < 10 ? 0.24 + 0.076 * l : 1;
  return Math.round(72 * mobExp(l) * (0.8 + 0.025 * l) * early);
}
/** ตัวคูณประสบการณ์ตามผลต่างเลเวล (มอน - ผู้เล่น) */
export const expGap = (d: number) => clamp(1 + (d > 0 ? 0.04 : 0.06) * d, 0.1, 1.4);

/** อาชีพแปลงค่าสถานะเป็นพลังโจมตีต่างกัน */
export const CLASS_SCALE: Record<ClassId, { scale: Partial<StatMap>; hp: number; def: number; speed: number }> = {
  assassin: { scale: { str: 1.2, agi: 1.4 }, hp: 0.92, def: 0.9, speed: 6.3 },
  boxer: { scale: { str: 2.0, vit: 0.5 }, hp: 1.1, def: 1.05, speed: 6.0 },
  guardian: { scale: { str: 1.3, vit: 1.0 }, hp: 1.3, def: 1.4, speed: 5.6 },
  glaive: { scale: { str: 2.3 }, hp: 1.05, def: 1.0, speed: 5.7 },
  ranger: { scale: { agi: 1.7, sen: 0.7 }, hp: 0.92, def: 0.85, speed: 6.1 },
  mystic: { scale: { int: 2.2 }, hp: 0.88, def: 0.8, speed: 5.7 },
  healer: { scale: { int: 1.5, sen: 0.7 }, hp: 1.0, def: 0.95, speed: 5.8 },
};

export interface Derived {
  hp: number; mp: number; atk: number; def: number;
  /** 0..1 */ crit: number; /** ตัวคูณ */ critDmg: number; aspd: number; /** ม./วิ */ move: number; /** 0..0.45 */ cdr: number;
  stagger: number; might: number; carve: number; loot: number; gold: number; exp: number;
  regenHp: number; regenMp: number; steal: number; guard: number; ult: number; dodges: number; slots: number; boss: number; heal: number;
  total: StatMap; perks: Set<Perk>;
}

export interface StatSource {
  cls: ClassId; level: number; alloc: StatMap; mods: Mods[]; perks?: Perk[];
}

export const zeroStats = (): StatMap => ({ str: 0, agi: 0, vit: 0, int: 0, sen: 0 });

export function totalStats(level: number, alloc: StatMap): StatMap {
  const o = zeroStats();
  for (const k of STATS) o[k] = BASE_STAT + (level - 1) + alloc[k];
  return o;
}

/** แปลงทุกอย่างเป็นค่ารบจริง */
export function derive(s: StatSource): Derived {
  const t = totalStats(s.level, s.alloc);
  const m: Record<string, number> = {};
  const perks = new Set<Perk>(s.perks ?? []);
  const take = (x?: Mods) => { if (x) for (const k in x) m[k] = (m[k] ?? 0) + (x[k as ModKey] ?? 0); };
  for (const k of STATS) for (const q of MILESTONES[k]) if (t[k] >= q.at) { take(q.mods); if (q.perk) perks.add(q.perk); }
  for (const x of s.mods) take(x);
  const g = (k: ModKey) => m[k] ?? 0;
  const c = CLASS_SCALE[s.cls];
  let raw = 0;
  for (const k of STATS) raw += t[k] * (c.scale[k] ?? 0);
  const critRaw = 5 + t.sen * 0.12 + g('crit');
  const crit = Math.min(60, critRaw);
  let critDmg = 150 + t.agi * 0.5 + g('critDmg');
  if (perks.has('overcrit') && critRaw > 60) critDmg += (critRaw - 60) * 2;
  return {
    hp: Math.round((200 + 18 * t.vit + 12 * (s.level - 1) + g('hp')) * c.hp * (1 + g('hpP') / 100)),
    mp: Math.round((100 + 6 * t.int + g('mp')) * (1 + g('mpP') / 100)),
    atk: (2 * raw + g('atk')) * (1 + g('atkP') / 100),
    def: (t.vit * 0.8 + g('def')) * c.def * (1 + g('defP') / 100),
    crit: crit / 100, critDmg: critDmg / 100,
    aspd: 1 + Math.min(60, t.agi * 0.12 + g('aspd')) / 100,
    move: c.speed * (1 + Math.min(45, t.agi * 0.08 + g('move')) / 100),
    cdr: Math.min(45, Math.min(25, t.int * 0.1) + g('cdr')) / 100,
    stagger: 1 + (t.str * 0.4 + g('stagger')) / 100,
    might: 1 + (t.int * 0.25 + g('might')) / 100,
    carve: t.sen * 0.15 + g('carve'), loot: t.sen * 0.2 + g('loot'), gold: g('gold'), exp: g('exp'),
    regenHp: g('regenHp') / 100, regenMp: 3 + t.int * 0.03 + g('regenMp'), steal: g('steal') / 100, guard: Math.min(50, g('guard')) / 100,
    ult: 1 + g('ult') / 100, dodges: 2 + g('dodges'), slots: g('slots'), boss: g('boss') / 100, heal: 1 + g('heal') / 100,
    total: t, perks,
  };
}

/** สัดส่วนความเสียหายที่เกราะกันได้ */
export const armour = (def: number, foeLevel: number) => def / (def + 50 + 9 * foeLevel);

/** ค่าพลังรวมไว้โชว์ (ไม่ใช้คำนวณการรบ) */
export function battlePower(d: Derived): number {
  const dps = d.atk * d.aspd * (1 + d.crit * (d.critDmg - 1)) * (1 + d.cdr * 0.5);
  return Math.round(dps * 1.6 + d.hp * 0.35 * (1 + d.def / 400) + (d.might - 1) * 600 + d.mp * 0.3);
}
