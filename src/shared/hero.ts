/** คำนวณตัวละครจากข้อมูลเก็บ: ใช้ร่วมกันทั้งเซิร์ฟเวอร์และหน้าต่างสถานะ */
import { type ActSlot, CLASSES, type ClassId, type Hit, PASSIVES, SKILL_MAX, SKILL_SLOTS, type SkillDef, type SkillSlot, UNLOCK, skillCd, skillMult } from './data/classes.ts';
import { GOOD_IDS, type Goods, type Item, itemMods, SLOTS, setMods } from './data/items.ts';
import { type ActMeta, PLAYER_META } from './data/mobs.ts';
import { DAILY, type DailyId, type Quest, type TitleDef, TITLES } from './data/quests.ts';
import { type Derived, derive, type Mods, zeroStats } from './data/stats.ts';
import type { Look } from './data/look.ts';
import type { Hero, SkillId } from './net.ts';
import type { Shape } from './shapes.ts';

export const emptyGoods = (): Goods => Object.fromEntries(GOOD_IDS.map((k) => [k, 0])) as Goods;
const SKILL_IDS: SkillId[] = ['s1', 's2', 's3', 's4', 'ult', 'p1', 'p2', 'p3', 'p4', 'p5'];
export const freshSkills = () => ({ ...Object.fromEntries(SKILL_IDS.map((k) => [k, k[0] === 'p' ? 0 : 1])) }) as Record<SkillId, number>;
export const freshDaily = (day: string) => ({ day, n: Object.fromEntries(DAILY.map((d) => [d.id, 0])) as Record<DailyId, number>, done: false });

export function newHero(name: string, cls: ClassId, look: Look, day: string): Hero {
  return {
    name, cls, path: '', look, level: 1, exp: 0, gold: 120, points: 0, sp: 0, alloc: zeroStats(), skills: freshSkills(),
    equip: {}, bag: [], goods: { ...emptyGoods(), hp: 5, mp: 3, wake: 1 }, army: [], team: [], title: 't0', titles: ['t0'],
    quest: 0, qn: 0, daily: freshDaily(day), clears: {}, best: {}, shop: [],
    tally: { kills: {}, boss: 0, carve: 0, duelWin: 0, duel: 0, perfect: 0, daily: 0, enh: 0, deaths: 0, play: 0 },
  };
}

export function heroMods(h: Hero): Mods[] {
  const items = SLOTS.map((s) => h.equip[s]).filter((i): i is Item => !!i);
  const o: Mods[] = [...items.map(itemMods), ...setMods(items)];
  for (const p of PASSIVES) {
    const n = h.skills[p.id as SkillId] ?? 0;
    if (n) o.push(Object.fromEntries(Object.entries(p.per).map(([k, v]) => [k, (v ?? 0) * n])));
  }
  const t = TITLES.find((x) => x.id === h.title);
  if (t) o.push(t.mods);
  const path = CLASSES[h.cls].paths.find((x) => x.id === h.path);
  if (path) o.push(path.mods);
  return o;
}
export const deriveHero = (h: Hero): Derived => derive({ cls: h.cls, level: h.level, alloc: h.alloc, mods: heroMods(h) });

const scaleShape = (s: Shape, r: number): Shape => (r === 1 ? s : s.k === 'line' ? { ...s, r: s.r * r, w: s.w * r } : { ...s, r: s.r * r });

export interface Act { hits: Hit[]; mp: number; cd: number; def?: SkillDef; meta: ActMeta; ex: NonNullable<SkillDef['ex']> }
const FALLBACK: ActMeta = { hits: [0.25], move: [0.4, 0.05, 0.2], cancel: 0.36, dur: 0.6 };
export const actMeta = (cls: ClassId, a: ActSlot): ActMeta => PLAYER_META[cls]?.act[a] ?? (a === 'ult' ? { hits: [0.9], cancel: 1.6, dur: 2 } : FALLBACK);

/** ท่าหนึ่งท่าหลังคิดระดับสกิลและสายอาชีพแล้ว */
export function actOf(h: Pick<Hero, 'cls' | 'path' | 'skills'>, a: ActSlot, cdr = 0): Act {
  const C = CLASSES[h.cls], meta = actMeta(h.cls, a);
  if (a[0] === 'a') return { hits: C.combo[a as 'a1'], mp: 0, cd: 0, meta, ex: [] };
  const d = C.skills[a as SkillSlot], lv = h.skills[a as SkillId] ?? 1, up = C.paths.find((p) => p.id === h.path)?.up[a as SkillSlot];
  const m = skillMult(lv) * (up?.m ?? 1), r = up?.r ?? 1;
  const ex = (up?.ex ?? d.ex ?? []).map((e) => ('r' in e && e.r && e.r < 40 ? { ...e, r: e.r * r } : e));
  return {
    def: d, meta, ex, mp: d.mp, cd: d.cd * skillCd(lv) * (up?.cd ?? 1) * (1 - cdr),
    hits: d.hits.map((x) => ({ ...x, m: x.m * m, st: x.st * (1 + (lv - 1) * 0.03), s: scaleShape(x.s, r) })),
  };
}
/** ตัวคูณของผลเสริม (รักษา วงพื้น) ตามระดับสกิล */
export function exMult(h: Pick<Hero, 'cls' | 'path' | 'skills'>, a: ActSlot): number {
  if (a[0] === 'a') return 1;
  const up = CLASSES[h.cls].paths.find((p) => p.id === h.path)?.up[a as SkillSlot];
  return skillMult(h.skills[a as SkillId] ?? 1) * (up?.m ?? 1);
}
export const hitAt = (l: Hit[], i: number): Hit | undefined => l[Math.min(i, l.length - 1)];
export const unlocked = (level: number, a: string) => level >= (UNLOCK[a] ?? 1);
/** ความเร็วเล่นท่า: ตีธรรมดาได้เต็ม สกิลได้ครึ่ง */
export const actSpeed = (a: ActSlot, aspd: number) => (a[0] === 'a' ? aspd : a === 'ult' ? 1 : 1 + (aspd - 1) * 0.5);

/** อัปสกิลได้หรือไม่: สกิลสูงสุด 10 และระดับห้ามเกินที่เลเวลอนุญาต */
export function canSkill(h: Hero, id: SkillId): string {
  if (h.sp < 1) return 'แต้มสกิลไม่พอ';
  if (h.skills[id] >= SKILL_MAX) return 'เต็มระดับแล้ว';
  if (id[0] !== 'p' && !unlocked(h.level, id)) return `ปลดล็อกที่เลเวล ${UNLOCK[id]}`;
  if (h.skills[id] >= 2 + Math.floor(h.level / 5)) return `ต้องเลเวล ${(h.skills[id] - 1) * 5} ก่อน`;
  return '';
}
export const isSkillSlot = (s: string): s is SkillSlot => (SKILL_SLOTS as readonly string[]).includes(s);

/** ความคืบหน้าของเควสต์หลัก: คิดจากประวัติจริงของตัวละคร ทำล่วงหน้าไว้ก็นับ */
export function questHave(h: Hero, q: Quest): number {
  const g = q.goal, t = h.tally;
  const n = g.k === 'clear' ? h.clears[g.v as 'E'] ?? 0 : g.k === 'carve' ? t.carve : g.k === 'kill' ? t.kills[g.v as 'E'] ?? 0 : g.k === 'level' ? h.level : g.k === 'enh' ? t.enh : g.k === 'duel' ? t.duel : g.k === 'daily' ? t.daily : h.team.length;
  return Math.min(n, g.n);
}
export function titleHave(h: Hero, d: TitleDef): number {
  const g = d.need, t = h.tally;
  switch (g.k) {
    case 'kill': return t.kills[g.v as 'E'] ?? 0;
    case 'clear': return h.clears[g.v as 'E'] ?? 0;
    case 'carve': return t.carve;
    case 'level': return h.level;
    case 'duelWin': return t.duelWin;
    case 'daily': return t.daily;
    case 'perfect': return t.perfect;
    case 'boss': return t.boss;
    case 'army': return h.army.filter((s) => s.g >= 4).length;
  }
}
export const dailyDone = (h: Hero) => DAILY.every((d) => h.daily.n[d.id] >= d.need);
/** เมล็ดสุ่มของร้านนายหน้าเงียบ: คงที่ทั้งวันต่อคน */
export const shopSeed = (day: string, id: number) => `${day}:${id}`;
