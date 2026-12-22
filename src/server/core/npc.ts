/** มอนสเตอร์และทหารเงาใช้ตัวเดียวกัน ต่างกันที่ฝ่ายและสมอง */
import type { DebuffId } from '../../shared/data/classes.ts';
import type { Affix } from '../../shared/data/gates.ts';
import { type AtkMeta, MOB_META, MOBS, type MobDef, type MobMeta, mobIndex } from '../../shared/data/mobs.ts';
import type { Shadow } from '../../shared/data/shadows.ts';
import { type SpawnMsg, ST } from '../../shared/net.ts';
import type { Player } from './player.ts';

export interface Body { id: number; x: number; z: number; r: number; team: number; readonly alive: boolean }
export interface Act { a: string; m: AtkMeta; t0: number; end: number; sp: number; yaw: number; tg: Body | null; /** การเคลื่อนที่ระหว่างท่า */ mv: { a: number; b: number; dx: number; dz: number; last: number }[] }

export class Npc implements Body {
  readonly def: MobDef;
  readonly meta: MobMeta;
  x = 0; z = 0; yaw = 0; r = 0.5;
  hp = 1; pow = 1; dr = 0.2;
  st: number = ST.idle;
  poise = 10; poiseMax = 10; /** หลังเซหนัก ช่วงนี้ทนเซเป็นพิเศษ */ firmEnd = 0;
  stagEnd = 0; wakeAt = 0; cdAt = 0; scanAt = 0; pathAt = 0; freeAt = 0;
  act: Act | null = null;
  tg: Body | null = null;
  way: { x: number; z: number } | null = null;
  deb = new Map<DebuffId, { v: number; end: number; src: Player | null; next: number }>();
  affix: Affix[] = [];
  own: Player | null = null;
  sh: Shadow | null = null;
  slot = 0;
  room = -1;
  tauntBy: Player | null = null; tauntEnd = 0;
  hasteEnd = 0;
  kb: { dx: number; dz: number; end: number; last: number } | null = null;
  gone = false;
  spin = 1;
  credit = new Map<number, number>();
  /** บอส */ phase = 1; immune = false; soft = 0; chain = 0; rage = 0; lastBig = 0;
  hurtBy = 0;
  constructor(readonly id: number, readonly kind: string, readonly lv: number, readonly team: number, public hpMax: number) {
    this.def = MOBS[kind]!;
    this.meta = MOB_META[kind] ?? { height: 2, radius: 0.5, eye: 1.5, walkSpeed: 3, attacks: { attack1: { dur: 1.2, hit: [0.6], shape: 'arc', range: 2.4, arc: 120 } } };
    this.r = this.meta.radius;
    this.hp = hpMax;
    this.poise = this.poiseMax = this.def.poise;
    this.spin = id % 2 ? 1 : -1;
  }
  get alive() { return !this.gone && this.hp > 0; }
  get tier() { return this.def.tier; }
  slow(now: number) { const s = this.deb.get('slow'); return s && s.end > now ? 1 - s.v : 1; }
  is(d: DebuffId, now: number) { const s = this.deb.get(d); return !!s && s.end > now; }
  msg(rise = false): SpawnMsg {
    return { t: 'sp', id: this.id, k: mobIndex.get(this.kind)!, x: r2(this.x), z: r2(this.z), y: r2(this.yaw), lv: this.lv, hp: Math.ceil(this.hp), mx: this.hpMax, tm: this.team, own: this.own?.id, g: this.sh?.g, st: this.sh?.s, n: this.sh?.n, af: this.affix.length ? this.affix : undefined, boss: this.tier === 2 && !this.own ? 1 : undefined, rise: rise ? 1 : undefined };
  }
}
export const r2 = (v: number) => Math.round(v * 100) / 100;
