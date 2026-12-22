/** ผู้เล่นที่ออนไลน์อยู่: ข้อมูลถาวร + สถานะรบชั่วคราว */
import { type ActSlot, type BuffId, DODGE } from '../../shared/data/classes.ts';
import type { Derived } from '../../shared/data/stats.ts';
import { deriveHero } from '../../shared/hero.ts';
import { type Down, type Hero, MV } from '../../shared/net.ts';
import { clamp, lerp } from '../../shared/rng.ts';
import type { Account, Conn } from './types.ts';
import type { Zone } from './zone.ts';

export interface Cast { n: number; a: ActSlot; t0: number; sp: number; x: number; z: number; yaw: number; px: number; pz: number; done: Map<number, Set<number>>; hits: number; veil: boolean; edge: number; gain: number }

export class Player {
  readonly id: number;
  conn: Conn | null = null;
  zone: Zone | null = null;
  /** สร้างฉากเสร็จและพร้อมเล่น */ ready = false;
  x = 0; z = 0; yaw = 0; mv = 0;
  readonly r = 0.38;
  hist: { t: number; x: number; z: number }[] = [];
  /** เวลาเดินทางของข้อความเที่ยวเดียว (มิลลิวินาที) */ owl = 40;
  d!: Derived;
  hp = 1; mp = 1; ult = 0; shield = 0; shieldEnd = 0;
  buffs = new Map<BuffId, { v: number; end: number }>();
  cds = new Map<string, number>();
  casts: Cast[] = [];
  /** ช่วงที่โดนตีไม่เข้า [เริ่ม, จบ, เป็นการม้วนหลบ] */ inv: [number, number, boolean][] = [];
  rolls = 2; rollAt = 0;
  down = false; downAt = 0; freeRise = true; lifting = 0; liftAt = 0;
  team = 1;
  lastHurt = 0; undyingAt = 0; swapAt = 0; lastV = ''; potAt = 0;
  score = { dmg: 0, taken: 0, heal: 0, kills: 0 };
  out: Down[] = [];
  dirty = false;
  run = 0; lastRun = 0; lastSeen = 0;
  regenPool = 0; regenEnd = 0;
  /** ฉลุพลาดกี่ครั้งแล้ว ต่อชนิด (ยิ่งพลาดยิ่งง่าย) */ pity = new Map<string, number>();
  /** ผู้ชมประลอง: ไม่ใช่เป้าและตีไม่ได้ */ watch = false;

  constructor(readonly acc: Account) {
    this.id = acc.id;
    if (acc.hero) this.refresh(true);
  }
  get hero(): Hero { return this.acc.hero!; }
  get alive() { return !this.down && !this.watch && this.hp > 0; }

  /** คำนวณค่ารบใหม่หลังของ/แต้มเปลี่ยน */
  refresh(full = false) {
    const f = this.d ? this.hp / this.d.hp : 1, m = this.d ? this.mp / this.d.mp : 1;
    this.d = deriveHero(this.hero);
    this.hp = full ? this.d.hp : Math.round(clamp(f, 0, 1) * this.d.hp);
    this.mp = full ? this.d.mp : Math.round(clamp(m, 0, 1) * this.d.mp);
    this.lastV = '';
  }
  push(e: Down) { this.out.push(e); }
  say(m: string, k: 'good' | 'bad' | 'info' | 'system' = 'info') { this.push({ t: 'say', m, k }); }
  /** ส่งข้อมูลถาวรที่เปลี่ยน และจดว่าต้องบันทึก */
  sync(...keys: (keyof Hero)[]) {
    this.dirty = true;
    const h: Partial<Hero> = {};
    for (const k of keys) (h as Record<string, unknown>)[k] = this.hero[k];
    const last = this.out[this.out.length - 1];
    if (last?.t === 'me') Object.assign(last.h, h); else this.push({ t: 'me', h });
  }

  /** ค่าที่เปลี่ยนถี่: รวบส่งเป็นรอบ */ lazy = new Set<keyof Hero>(); lazyAt = 0; armyAt = 0; saveAt = 0; goneAt = 0;
  late(...keys: (keyof Hero)[]) { this.dirty = true; for (const k of keys) this.lazy.add(k); }
  flushLate(now: number) {
    if (!this.lazy.size || now < this.lazyAt) return;
    this.lazyAt = now + 900;
    const l = [...this.lazy].filter((k) => (k !== 'army' && k !== 'tally') || now >= this.armyAt);
    if (!l.length) return;
    if (l.includes('army') || l.includes('tally')) this.armyAt = now + 4000;
    for (const k of l) this.lazy.delete(k);
    this.sync(...l);
  }
  has(b: BuffId, now: number) { const q = this.buffs.get(b); return !!q && q.end > now; }
  val(b: BuffId, now: number) { const q = this.buffs.get(b); return q && q.end > now ? q.v : 0; }

  /** ตำแหน่งย้อนหลัง ณ เวลา t */
  at(t: number): { x: number; z: number } {
    const h = this.hist;
    for (let i = h.length - 1; i >= 0; i--) {
      const a = h[i]!;
      if (a.t <= t) {
        const b = h[i + 1];
        if (!b) return { x: this.x, z: this.z };
        const k = clamp((t - a.t) / Math.max(1, b.t - a.t), 0, 1);
        return { x: lerp(a.x, b.x, k), z: lerp(a.z, b.z, k) };
      }
    }
    return h[0] ?? { x: this.x, z: this.z };
  }
  move(t: number, x: number, z: number, yaw: number, mv: number) {
    this.x = x; this.z = z; this.yaw = yaw; this.mv = this.down ? MV.down : mv;
    this.hist.push({ t, x, z });
    if (this.hist.length > 24) this.hist.shift();
  }
  /** ถูกย้ายที่แล้ว กำลังรอให้เครื่องผู้เล่นตอบจากที่ใหม่ */ hop: { x: number; z: number; at: number } | null = null;
  place(x: number, z: number, yaw = this.yaw) {
    this.x = x; this.z = z; this.yaw = yaw; this.hist.length = 0; this.hop = { x, z, at: 0 };
  }
  /** อยู่ในช่วงโดนตีไม่เข้า ณ เวลา t  คืน 0 ไม่อยู่ 1 อยู่ 2 หลบสมบูรณ์แบบ */
  invAt(t: number): 0 | 1 | 2 {
    let o: 0 | 1 | 2 = 0;
    const w = DODGE.perfect * 1000 * (this.d.perks.has('keenDodge') ? 1.5 : 1);
    for (const [a, b, roll] of this.inv) if (t >= a - 20 && t <= b) { if (roll && t - a <= w) return 2; o = 1; }
    return o;
  }
  clearFight() {
    this.buffs.clear(); this.casts.length = 0; this.inv.length = 0; this.shield = 0; this.down = false; this.lifting = 0; this.watch = false; this.team = 1; this.regenEnd = 0;
    this.lastV = '';
  }
}
