/** ข้อความระหว่างเครื่องผู้เล่นกับเซิร์ฟเวอร์: คำสั่ง/เหตุการณ์เป็น JSON (รวมก้อนต่อติ๊ก) ตำแหน่งเป็นไบนารี */
import type { ActSlot, BuffId, ClassId, DebuffId } from './data/classes.ts';
import type { Affix } from './data/gates.ts';
import type { Good, Goods, Item, Slot } from './data/items.ts';
import type { Look } from './data/look.ts';
import type { GateId } from './data/mobs.ts';
import type { DailyId } from './data/quests.ts';
import type { Order, Shadow } from './data/shadows.ts';
import type { StatKey, StatMap } from './data/stats.ts';

export const PROTO = 8;
export const MAX_PLAYERS = 7;
export const TICK_MS = 50;
export const SNAP_EVERY = 2;

// ---------------------------------------------------------------- ข้อมูลตัวละครของเรา (เก็บถาวร)
export type SkillId = 's1' | 's2' | 's3' | 's4' | 'ult' | 'p1' | 'p2' | 'p3' | 'p4' | 'p5';
export interface Tally { kills: Partial<Record<GateId, number>>; boss: number; carve: number; duelWin: number; duel: number; perfect: number; daily: number; enh: number; deaths: number; play: number }
export interface Hero {
  name: string; cls: ClassId; path: string; look: Look; level: number; exp: number; gold: number;
  points: number; sp: number; alloc: StatMap; skills: Record<SkillId, number>;
  equip: Partial<Record<Slot, Item>>; bag: Item[]; goods: Goods;
  army: Shadow[]; team: number[]; title: string; titles: string[];
  quest: number; qn: number; daily: { day: string; n: Record<DailyId, number>; done: boolean };
  clears: Partial<Record<GateId, number>>; best: Partial<Record<GateId, number>>; tally: Tally; shop: number[];
}
export interface Peer { id: number; name: string; cls: ClassId; path: string; look: Look; level: number; title: string; rank: string; zone: string; online: boolean }

// ---------------------------------------------------------------- เครื่องผู้เล่น -> เซิร์ฟเวอร์
export type Up =
  | { t: 'hello'; v: number; code: string; name: string; pin: string; token?: string }
  | { t: 'make'; cls: ClassId; look: Look }
  | { t: 'ready' }
  | { t: 'ping'; c: number; r: number }
  /** เริ่มท่า: n = เลขท่า, y = มุมหัน, p = จุดเล็ง, at = เวลาเซิร์ฟเวอร์ที่เครื่องประเมิน */
  | { t: 'cast'; n: number; a: ActSlot; y: number; p?: [number, number]; at: number }
  /** โดน: h = จังหวะที่, e = รายชื่อเป้า */
  | { t: 'hit'; n: number; h: number; e: number[]; p?: [number, number] }
  | { t: 'dodge'; y: number; at: number }
  | { t: 'use'; g: Good }
  | { t: 'order'; o: Order; tg?: number; p?: [number, number] }
  | { t: 'carve'; id: number; q: 0 | 1 | 2 }
  | { t: 'lift'; id: number }
  | { t: 'rise'; wake?: boolean }
  | { t: 'swap'; id?: number }
  | { t: 'domain' }
  | { t: 'open'; g: GateId; lv: number }
  | { t: 'join'; z: string }
  | { t: 'leave' }
  | { t: 'retry' }
  | { t: 'chest'; i: number }
  | { t: 'rest' }
  | { t: 'chat'; m: string }
  | { t: 'emote'; e: string }
  | { t: 'equip'; u: number }
  | { t: 'unequip'; s: Slot }
  | { t: 'sell'; u: number[]; salt?: boolean }
  | { t: 'lock'; u: number }
  | { t: 'enhance'; u: number }
  | { t: 'buy'; g: Good; n: number }
  | { t: 'trade'; i: number }
  | { t: 'forge'; k: 'epic' | 'legend'; s: Slot; g: GateId }
  | { t: 'box' }
  | { t: 'alloc'; a: Partial<Record<StatKey, number>> }
  | { t: 'respec'; k: 'stat' | 'skill' }
  | { t: 'skill'; id: SkillId }
  | { t: 'path'; id: string }
  | { t: 'title'; id: string }
  | { t: 'look'; look: Look }
  | { t: 'class'; cls: ClassId }
  | { t: 'team'; l: number[] }
  | { t: 'fuse'; u: number; w: number }
  | { t: 'promote'; u: number }
  | { t: 'train'; u: number; n: number }
  | { t: 'release'; u: number[] }
  | { t: 'rename'; u: number; n: string }
  | { t: 'quest' }
  | { t: 'daily' }
  | { t: 'travel'; to: string }
  /** ให้เพื่อนที่ลืม PIN ตั้งใหม่ได้ใน 10 นาที */
  | { t: 'repin'; id: number }
  /** ลบตัวละครตัวเอง (ต้องพิมพ์ชื่อยืนยัน) */
  | { t: 'erase'; name: string }
  | { t: 'duel'; k: 'make' | 'join' | 'side' | 'start' | 'quit' | 'watch' | 'opt'; id?: number; side?: number; mode?: DuelMode; army?: boolean };

export type DuelMode = 'team' | 'ffa';
export interface DuelLobby { id: number; host: number; mode: DuelMode; army: boolean; sides: [number, number][]; on: boolean; z: string }

// ---------------------------------------------------------------- เซิร์ฟเวอร์ -> เครื่องผู้เล่น
/** ธงของตัวเลขความเสียหาย */
export const D = { crit: 1, heal: 2, dodge: 4, block: 8, perfect: 16, weak: 32, dot: 64, shield: 128, immune: 256 } as const;

export interface SpawnMsg {
  t: 'sp'; id: number; /** ลำดับชนิดมอน */ k: number; x: number; z: number; y: number; lv: number; hp: number; mx: number; tm: number;
  /** เจ้าของ (ทหารเงา) */ own?: number; g?: number; st?: number; n?: string; af?: Affix[]; boss?: 1; rise?: 1; s?: number;
}
export type Down =
  | { t: 'no'; m: string; k: string }
  | { t: 'hi'; id: number; token: string; hero: Hero | null; now: number; peers: Peer[]; fresh: boolean }
  | { t: 'me'; h: Partial<Hero> }
  | { t: 'peers'; l: Peer[] }
  | { t: 'pong'; c: number; s: number }
  | { t: 'zone'; k: 'hub' | 'gate' | 'duel'; id: string; seed: number; g?: GateId; lv?: number; frenzy?: boolean; x: number; z: number; y: number; tm: number; rooms?: number[]; duel?: DuelLobby; watch?: boolean; /** ยกที่แต่ละฝั่งชนะแล้ว */ wins?: [number, number][] }
  | SpawnMsg
  | { t: 'rm'; id: number; how: 'die' | 'fade' | 'gone' }
  | { t: 'atk'; id: number; a: string; at: number; y: number; p?: [number, number][]; sp: number; tg?: number }
  | { t: 'cast'; id: number; a: ActSlot; y: number; p?: [number, number]; at: number; sp: number }
  | { t: 'dodge'; id: number; y: number }
  /** ความเสียหาย: [เป้า, จำนวน, ธง, ผู้ตี][] */
  | { t: 'd'; l: [number, number, number, number][] }
  /** สายฟ้าชิ่งต่อกันตามลำดับ */
  | { t: 'arc'; own: number; l: number[] }
  | { t: 'stag'; id: number; s: number; big?: 1 }
  | { t: 'kb'; id: number; x: number; z: number; up?: 1 }
  | { t: 'v'; hp: number; mx: number; mp: number; mm: number; u: number; sh: number }
  | { t: 'buf'; id: number; b: BuffId | DebuffId; s: number }
  | { t: 'zn'; id: number; k: string; x: number; z: number; r: number; s: number; own: number }
  | { t: 'room'; r: number; s: 0 | 1 | 2 }
  | { t: 'boss'; id: number; k: string; ph: number }
  | { t: 'seal'; on: number[]; need: number; got: boolean[]; p: number; end?: 1 }
  /** ศพที่ฉลุเงาได้  of = รหัสตัวที่เพิ่งล้ม */
  | { t: 'corpse'; id: number; of: number; k: number; x: number; z: number; lv: number; tier: number; s: number }
  | { t: 'carve'; id: number; ok: boolean; sh?: Shadow; left?: number; shard?: number }
  | { t: 'loot'; x: number; z: number; gold?: number; it?: Item[]; gd?: Partial<Goods>; exp?: number; why?: string }
  | { t: 'level'; id: number; lv: number }
  | { t: 'fall'; id: number; free: boolean }
  | { t: 'wake'; id: number; hp: number }
  | { t: 'wipe' }
  | { t: 'chest'; i: number }
  | { t: 'clear'; sec: number; best: boolean; first: boolean; rank: { id: number; dmg: number; taken: number; heal: number; kills: number }[] }
  | { t: 'gates'; l: { z: string; g: GateId; lv: number; frenzy: boolean; who: number[]; boss: boolean }[] }
  | { t: 'duels'; l: DuelLobby[] }
  | { t: 'count'; n: number }
  | { t: 'duelEnd'; win: number; names: string[] }
  | { t: 'tp'; id: number; x: number; z: number; y: number; how: 'swap' | 'pull' | 'go' }
  | { t: 'order'; id: number; o: Order; p?: [number, number] }
  | { t: 'domain'; id: number; x: number; z: number; s: number }
  | { t: 'chat'; id: number; m: string }
  | { t: 'emote'; id: number; e: string }
  | { t: 'enh'; u: number; ok: boolean; p: number }
  | { t: 'say'; m: string; k?: 'good' | 'bad' | 'info' | 'system' }
  | { t: 'title'; id: string }
  | { t: 'forge'; it: Item };

// ---------------------------------------------------------------- สถานะตำแหน่ง (ไบนารี)
export const POS = 64;
/** ท่าเคลื่อนที่ของผู้เล่น */
export const MV = { idle: 0, run: 1, sprint: 2, act: 3, down: 4, ride: 5, sit: 6 } as const;
/** สถานะของมอน/เงา */
export const ST = { idle: 0, move: 1, attack: 2, stagger: 3, dead: 4, hidden: 5, spawn: 6 } as const;
const TAU = Math.PI * 2;
const packYaw = (y: number) => Math.round((((y % TAU) + TAU) % TAU) * (65535 / TAU)) & 65535;
const unpackYaw = (v: number) => (v * TAU) / 65535;

/** เครื่องผู้เล่น -> เซิร์ฟเวอร์: ตำแหน่งของตัวเอง 12 ไบต์ */
export function encodeState(t: number, x: number, z: number, yaw: number, mv: number): ArrayBuffer {
  const b = new ArrayBuffer(12), v = new DataView(b);
  v.setUint8(0, 1); v.setUint8(1, mv); v.setInt16(2, Math.round(x * POS)); v.setInt16(4, Math.round(z * POS)); v.setUint16(6, packYaw(yaw)); v.setUint32(8, Math.max(0, Math.round(t)) >>> 0);
  return b;
}
export function decodeState(b: ArrayBuffer): { mv: number; x: number; z: number; yaw: number; t: number } | null {
  if (b.byteLength !== 12) return null;
  const v = new DataView(b);
  if (v.getUint8(0) !== 1) return null;
  return { mv: v.getUint8(1), x: v.getInt16(2) / POS, z: v.getInt16(4) / POS, yaw: unpackYaw(v.getUint16(6)), t: v.getUint32(8) };
}

export interface SnapUnit { id: number; x: number; z: number; yaw: number; st: number; hp: number }
const REC = 10;
/** ภาพรวมทุกตัวในโซน: [2, เวลา u32, จำนวน u16, แล้วตัวละ 10 ไบต์] */
export function encodeSnap(t: number, l: Iterable<SnapUnit>, n: number): ArrayBuffer {
  const b = new ArrayBuffer(7 + n * REC), v = new DataView(b);
  v.setUint8(0, 2); v.setUint32(1, Math.round(t) >>> 0); v.setUint16(5, n);
  let o = 7;
  for (const u of l) {
    v.setUint16(o, u.id); v.setInt16(o + 2, Math.round(u.x * POS)); v.setInt16(o + 4, Math.round(u.z * POS)); v.setUint16(o + 6, packYaw(u.yaw)); v.setUint8(o + 8, u.st); v.setUint8(o + 9, Math.max(0, Math.min(255, Math.ceil(u.hp * 255))));
    o += REC;
  }
  return b;
}
export function decodeSnap(b: ArrayBuffer): { t: number; l: SnapUnit[] } | null {
  const v = new DataView(b);
  if (b.byteLength < 7 || v.getUint8(0) !== 2) return null;
  const n = v.getUint16(5), l: SnapUnit[] = [];
  for (let i = 0, o = 7; i < n; i++, o += REC) l.push({ id: v.getUint16(o), x: v.getInt16(o + 2) / POS, z: v.getInt16(o + 4) / POS, yaw: unpackYaw(v.getUint16(o + 6)), st: v.getUint8(o + 8), hp: v.getUint8(o + 9) / 255 });
  return { t: v.getUint32(1), l };
}
