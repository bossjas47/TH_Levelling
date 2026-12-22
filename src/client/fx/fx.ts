/** ศูนย์รวมเอฟเฟกต์: เม็ด ลายพื้น เสี้ยวคม กระสุน ตัวเลข แสงวาบ สั่นกล้อง และเฟรมหนังใหญ่ */
import * as THREE from 'three';
import { type AtkMeta, slamOf } from '../../shared/data/mobs.ts';
import { toonShared } from '../gfx/toon.ts';
import { type Decal, Decals, DK } from './decals.ts';
import { Numbers, type Word } from './numbers.ts';
import { P, Particles } from './particles.ts';
import { Arcs, Dome, ShadowWall, type Shot, Shots, SK } from './solids.ts';

export { DK, P, SK };
export const rnd = (a: number, b: number) => a + Math.random() * (b - a);
const TAU = Math.PI * 2;
export const hex = (h: string | number, k = 1) => new THREE.Color(h).multiplyScalar(k);
/** สีเตือนท่าศัตรู: ใช้ที่เดียวทั้งเกม */
export const WARN = hex('#ff2e88', 1.5);
export const COL = {
  white: hex('#fff4e0', 1.2), amber: hex('#ffb03a', 1.3), red: hex('#ff4a4a', 1.3), green: hex('#6dffa8', 1.1), blue: hex('#8fc6ff', 1.2), gold: hex('#ffcf5a', 1.4), ink: hex('#0b0714'), smoke: hex('#4a4460'), dust: hex('#7a7288', 0.7),
  mine: hex('#fff1d6'), crit: hex('#ffae2e'), hurt: hex('#ff5c5c'), heal: hex('#7dffb0'), other: hex('#9aa0b8'), shade: hex('#c9a2ff'), dot: hex('#ff8a4a'),
};
export const RARE = [hex('#c9ccd8', 1.1), hex('#6de08a', 1.2), hex('#59b4ff', 1.3), hex('#b97bff', 1.4), hex('#ffb03a', 1.6)];

/** ใบสั่งที่ยกเลิกได้เมื่อท่าถูกขัด */
export interface Token { live: boolean }
interface Timer { t: number; f: () => void; k?: Token }
interface Live { update(dt: number): boolean; dispose(): void }
interface Flare { x: number; y: number; z: number; r: number; c: THREE.Color; k: number; t: number; sec: number }
interface Warn { d: Decal; t0: number; t1: number; k: Token; hold: number; done?: () => void }

export class Fx {
  readonly group = new THREE.Group();
  readonly parts: Particles; readonly decals = new Decals(); readonly nums = new Numbers(); readonly arcs = new Arcs(); readonly shots = new Shots();
  /** แรงสั่นกล้อง 0..1 */ shake = 0; /** หยุดเวลาชั่วครู่ (วิ) */ stop = 0;
  /** เปิดเฟรมหนังใหญ่ได้หรือไม่ */ theatreOn = true; shakeOn = 1;
  /** จุดที่ผู้เล่นยืน ใช้ลดแรงสั่นตามระยะ */ readonly ear = { x: 0, z: 0 };
  /** หาความสูงพื้น */ ground: (x: number, z: number) => number = () => 0;
  /** ส่งเสียงออกไปให้ระบบเสียง */ sound: (id: string, x: number, z: number, v?: number) => void = () => {};
  private theatre = 0; private theatreMax = 0;
  private q: Timer[] = []; private live: Live[] = []; private warns: Warn[] = [];
  private fl: Flare[] = Array.from({ length: 4 }, () => ({ x: 0, y: 0, z: 0, r: 0, c: new THREE.Color(), k: 0, t: 1, sec: 1 }));
  constructor(cap = 900) {
    this.parts = new Particles(cap);
    this.group.add(this.decals.mesh, this.arcs.mesh, this.shots.mesh, this.parts.mesh, this.nums.mesh);
  }
  clear() {
    this.parts.clear(); this.decals.clear(); this.nums.clear(); this.arcs.clear(); this.shots.clear(); this.q.length = 0; this.warns.length = 0;
    for (const l of this.live) l.dispose(); this.live.length = 0; for (const f of this.fl) f.t = 1; this.shake = 0; this.stop = 0; this.theatre = 0; toonShared.uTheatre.value = 0;
  }
  after(sec: number, f: () => void, k?: Token) { if (sec <= 0) { if (!k || k.live) f(); } else this.q.push({ t: sec, f, k }); }
  addLive(l: Live & { mesh: THREE.Object3D }) { this.group.add(l.mesh); this.live.push(l); return l; }

  /** dt = เวลาภาพ (ช้าลงได้) real = เวลาจริง now = เวลาเซิร์ฟเวอร์ */
  update(dt: number, real: number, now: number) {
    for (let i = 0; i < this.q.length; i++) { const e = this.q[i]!; e.t -= dt; if (e.t <= 0) { this.q.splice(i--, 1); if (!e.k || e.k.live) e.f(); } }
    for (let i = 0; i < this.live.length; i++) if (!this.live[i]!.update(dt)) { this.live[i]!.dispose(); this.live.splice(i--, 1); }
    for (let i = 0; i < this.warns.length; i++) {
      const w = this.warns[i]!, p = (now - w.t0) / Math.max(1, w.t1 - w.t0);
      if (!w.k.live) { w.d.on = false; this.warns.splice(i--, 1); continue; }
      w.d.p = Math.min(1, Math.max(0, p)); w.d.a = Math.min(1, (now - w.t0) / 90 + 0.25);
      if (now >= w.t1) { w.done?.(); w.done = undefined; if (now > w.t1 + w.hold) { w.d.on = false; this.warns.splice(i--, 1); } else { w.d.a = 1 - (now - w.t1) / Math.max(1, w.hold); } }
    }
    this.decals.update(dt); this.arcs.update(dt); this.shots.update(dt, this.trail); this.parts.update(dt); this.nums.update(real);
    this.shake = Math.max(0, this.shake - real * (1.6 + this.shake * 2.2));
    if (this.theatre > 0) { this.theatre -= real; const t = 1 - this.theatre / this.theatreMax; toonShared.uTheatre.value = Math.min(1, t * 14) * Math.min(1, Math.max(0, this.theatre) / 0.09); }
    for (let i = 0; i < 4; i++) {
      const f = this.fl[i]!, P4 = toonShared.uFlareP.value[i]!, C4 = toonShared.uFlareC.value[i]!; if (f.t < 1) f.t = Math.min(1, f.t + dt / f.sec);
      const k = f.k * (1 - f.t) ** 1.4; P4.set(f.x, f.y, f.z, Math.max(0.01, f.r)); C4.set(f.c.r * k, f.c.g * k, f.c.b * k);
    }
  }
  private trail = (s: Shot) => {
    if (Math.random() > (s.trail ?? 1)) return;
    const k = s.k === SK.blob ? P.ink : s.k === SK.arrow || s.k === SK.blade ? P.spark : P.dot;
    this.parts.add({ x: s.x - s.dx * s.len * 0.6, y: s.y - s.dy * s.len * 0.6, z: s.z - s.dz * s.len * 0.6, vx: -s.dx * 1.5 + rnd(-0.6, 0.6), vy: rnd(-0.4, 0.5), vz: -s.dz * 1.5 + rnd(-0.6, 0.6), life: rnd(0.16, 0.34), size: k === P.spark ? 0.05 : s.w * rnd(0.35, 0.7), color: s.color, k, len: 0.16, a: 0.8 });
  };

  // ---------------------------------------------------------------- ความรู้สึก
  /** สั่นกล้องตามแรงและระยะ */
  bump(v: number, x = this.ear.x, z = this.ear.z) { const d = Math.hypot(x - this.ear.x, z - this.ear.z); this.shake = Math.min(1, Math.max(this.shake, v * this.shakeOn * Math.max(0, 1 - d / 34))); }
  hitStop(sec: number) { this.stop = Math.max(this.stop, sec); }
  /** ค้างเป็นภาพหนังใหญ่ชั่วครู่ */
  frame(sec = 0.32) { if (!this.theatreOn || this.theatre > 0) return; this.theatre = this.theatreMax = sec; }
  get framing() { return this.theatre > 0; }
  flare(x: number, y: number, z: number, r: number, c: THREE.Color, k = 1, sec = 0.25) {
    let b = this.fl[0]!; for (const f of this.fl) if (f.k * (1 - f.t) < b.k * (1 - b.t)) b = f;
    b.x = x; b.y = y; b.z = z; b.r = r; b.c.copy(c); b.k = k; b.t = 0; b.sec = sec;
  }

  // ---------------------------------------------------------------- ชิ้นย่อย
  spark(x: number, y: number, z: number, n: number, c: THREE.Color, sp = 6, o: { yaw?: number; cone?: number; up?: number; life?: number; size?: number; grav?: number } = {}) {
    n = Math.ceil(n * this.parts.rate);
    for (let i = 0; i < n; i++) {
      const a = o.yaw !== undefined ? o.yaw + rnd(-1, 1) * (o.cone ?? 0.8) : rnd(0, TAU), v = sp * rnd(0.35, 1);
      this.parts.add({ x, y, z, vx: Math.sin(a) * v, vy: rnd(-0.1, 1) * (o.up ?? sp * 0.55), vz: Math.cos(a) * v, life: rnd(0.5, 1) * (o.life ?? 0.38), size: o.size ?? rnd(0.03, 0.06), color: c, k: P.spark, len: 0.055, grav: o.grav ?? 9, drag: 2.2 });
    }
  }
  ink(x: number, y: number, z: number, n: number, c: THREE.Color, sp = 3, size = 0.3, yaw?: number) {
    n = Math.ceil(n * this.parts.rate);
    for (let i = 0; i < n; i++) { const a = yaw !== undefined ? yaw + rnd(-0.7, 0.7) : rnd(0, TAU), v = sp * rnd(0.3, 1); this.parts.add({ x: x + rnd(-0.1, 0.1), y: y + rnd(-0.15, 0.15), z: z + rnd(-0.1, 0.1), vx: Math.sin(a) * v, vy: rnd(0.2, 1) * sp * 0.6, vz: Math.cos(a) * v, life: rnd(0.28, 0.62), size: size * rnd(0.5, 1.1), grow: 0.5, color: c, k: P.ink, grav: 5, drag: 2.5 }); }
  }
  puff(x: number, z: number, n: number, sp = 2.2, size = 0.42, c = COL.dust, y = 0) {
    n = Math.ceil(n * this.parts.rate); const g = this.ground(x, z) + y;
    for (let i = 0; i < n; i++) { const a = rnd(0, TAU), v = sp * rnd(0.4, 1); this.parts.add({ x: x + Math.sin(a) * 0.2, y: g + rnd(0.05, 0.35), z: z + Math.cos(a) * 0.2, vx: Math.sin(a) * v, vy: rnd(0.2, 0.9), vz: Math.cos(a) * v, life: rnd(0.35, 0.75), size: size * rnd(0.6, 1.2), grow: 1.2, color: c, k: P.smoke, drag: 3.5, rot: rnd(0, 6), spin: rnd(-2, 2), a: 0.85 }); }
  }
  embers(x: number, y: number, z: number, n: number, c: THREE.Color, r = 0.6, up = 2.4, life = 0.9) {
    n = Math.ceil(n * this.parts.rate); for (let i = 0; i < n; i++) { const a = rnd(0, TAU), d = r * Math.sqrt(Math.random()); this.parts.add({ x: x + Math.sin(a) * d, y: y + rnd(0, 0.5), z: z + Math.cos(a) * d, vx: rnd(-0.4, 0.4), vy: up * rnd(0.4, 1.1), vz: rnd(-0.4, 0.4), life: life * rnd(0.5, 1), size: rnd(0.03, 0.075), color: c, k: P.ember, drag: 0.6, rot: rnd(0, 3), spin: rnd(-4, 4) }); }
  }
  star(x: number, y: number, z: number, size: number, c: THREE.Color, life = 0.14) { this.parts.add({ x, y, z, life, size, grow: 0.5, color: c, k: P.star, rot: rnd(0, 0.8) }); }
  line(x: number, y: number, z: number, len: number, c: THREE.Color, o: { rot?: number; w?: number; life?: number } = {}) { this.parts.add({ x, y, z, life: o.life ?? 0.17, size: o.w ?? 0.07, len, rot: o.rot ?? rnd(0, Math.PI), color: c, k: P.slash }); }
  halo(x: number, y: number, z: number, size: number, c: THREE.Color, life = 0.22, grow = 1.4, a = 0.9) { this.parts.add({ x, y, z, life, size, grow, color: c, k: P.ring, a }); }
  glow(x: number, y: number, z: number, size: number, c: THREE.Color, life = 0.25, a = 0.8) { this.parts.add({ x, y, z, life, size, grow: 0.6, color: c, k: P.dot, a }); }
  /** คลื่นบนพื้น */
  wave(x: number, z: number, r: number, c: THREE.Color, sec = 0.45, a = 1) { return this.decals.add({ k: DK.shock, x, z, y: this.ground(x, z) + 0.06, r, color: c, life: sec, auto: 1, a }); }
  crack(x: number, z: number, r: number, c: THREE.Color, sec = 2.6) { return this.decals.add({ k: DK.crack, x, z, y: this.ground(x, z) + 0.03, r, color: c, life: sec, auto: 1, yaw: rnd(0, 6) }); }
  mark(k: number, x: number, z: number, r: number, c: THREE.Color, sec?: number, a = 1) { return this.decals.add({ k, x, z, y: this.ground(x, z) + 0.05, r, color: c, life: sec, a }); }
  /** ลำแสงตั้ง */
  pillar(x: number, z: number, w: number, h: number, c: THREE.Color, sec = 0.6, a = 1, y?: number) {
    let t = 0; return this.shots.add({ k: SK.beam, x, y: (y ?? this.ground(x, z)) + h, z, dx: 0, dy: 1, dz: 0, w, len: h, color: c, a: 0, life: sec, move: (s, dt) => { t += dt / sec; s.a = a * Math.min(1, t * 8) * (1 - t) ** 0.8; s.w = w * (1 - t * 0.45); } });
  }
  /** สายฟ้าระหว่างสองจุด */
  bolt(ax: number, ay: number, az: number, bx: number, by: number, bz: number, c: THREE.Color, w = 0.32, life = 0.22, seg = 3) {
    let px = ax, py = ay, pz = az; const L = Math.hypot(bx - ax, by - ay, bz - az);
    for (let i = 1; i <= seg; i++) { const t = i / seg, j = i < seg ? L * 0.07 : 0, x = ax + (bx - ax) * t + rnd(-j, j), y = ay + (by - ay) * t + rnd(-j, j), z = az + (bz - az) * t + rnd(-j, j); this.parts.add({ x: (px + x) / 2, y: (py + y) / 2, z: (pz + z) / 2, vx: x - px, vy: y - py, vz: z - pz, life: life * rnd(0.8, 1.1), size: w, color: c, k: P.bolt }); px = x; py = y; pz = z; }
  }
  thread(ax: number, ay: number, az: number, bx: number, by: number, bz: number, c: THREE.Color, w = 0.07, life = 0.5) {
    const dx = bx - ax, dy = by - ay, dz = bz - az, L = Math.hypot(dx, dy, dz) || 1;
    this.shots.add({ k: SK.arrow, x: ax, y: ay, z: az, dx: dx / L, dy: dy / L, dz: dz / L, speed: L / 0.16, max: L, w: w * 1.6, len: 0.5, color: c, life: 0.3, trail: 0.6 });
    this.parts.add({ x: ax + dx / 2, y: ay + dy / 2, z: az + dz / 2, vx: dx, vy: dy, vz: dz, life, size: w, color: c, k: P.spark, len: 1, drag: 0 });
  }

  // ---------------------------------------------------------------- เหตุการณ์ใหญ่
  /** ตีเข้าเป้า: yaw = ทิศที่แรงพุ่งไป */
  impact(x: number, y: number, z: number, yaw: number, c: THREE.Color, o: { kind?: 'cut' | 'blunt' | 'arrow' | 'magic'; pow?: number; crit?: boolean; glow?: THREE.Color } = {}) {
    const k = o.pow ?? 0.5, S = 0.55 + k * 0.7 + (o.crit ? 0.35 : 0);
    this.star(x, y, z, S * 0.95, o.crit ? COL.amber : c, 0.13);
    if (o.kind === 'cut' || !o.kind) this.line(x, y, z, S * 1.5, c, { w: 0.05 + k * 0.05 });
    if (o.kind === 'blunt') this.halo(x, y, z, S * 0.7, c, 0.2, 1.5);
    if (o.kind === 'magic') this.glow(x, y, z, S * 1.3, c, 0.24);
    if (o.crit) this.line(x, y, z, S * 2.1, COL.amber, { w: 0.07 });
    this.spark(x, y, z, 4 + k * 7, c, 5 + k * 5, { yaw, cone: 0.9 });
    this.ink(x, y, z, 2 + k * 4, o.glow ?? COL.ink, 2.6 + k * 2, 0.16 + k * 0.14, yaw);
    if (k > 0.35) this.flare(x, y, z, 4 + k * 4, c, 0.8 + k, 0.16);
  }
  /** ร่างสลายเป็นหมึก */
  perish(x: number, y: number, z: number, h: number, c: THREE.Color, big = false) {
    const n = big ? 26 : 9; for (let i = 0; i < 3; i++) this.ink(x, y + h * (0.2 + i * 0.3), z, n / 3, hex(c.getHex(), 0.35), big ? 5 : 2.6, h * 0.16 + 0.08);
    this.embers(x, y + 0.2, z, big ? 40 : 10, c, h * 0.35, 2.6, 1.3); this.wave(x, z, h * 0.8 + 0.6, c, 0.4, 0.7); if (big) { this.pillar(x, z, 1.8, 12, c, 1.4); this.crack(x, z, h, c, 4); this.bump(0.8, x, z); }
  }
  /** เงาผุดจากพื้น */
  rise(x: number, z: number, h: number, c: THREE.Color, big = false) {
    this.mark(DK.glyph, x, z, big ? h * 0.7 : h * 0.55 + 0.4, c, 0.9); const g = this.ground(x, z);
    this.ink(x, g + 0.15, z, big ? 16 : 6, hex(c.getHex(), 0.22), 2.4, h * 0.2); this.embers(x, g, z, big ? 26 : 9, c, h * 0.4, 3.2, 1); this.pillar(x, z, h * 0.32, h * 1.8, c, 0.7, 0.8); if (big) { this.wave(x, z, h * 2, c, 0.7); this.bump(0.5, x, z); }
  }
  levelUp(x: number, z: number, c: THREE.Color) {
    const g = this.ground(x, z); this.pillar(x, z, 0.9, 9, COL.gold, 1.5); this.pillar(x, z, 0.35, 12, c, 1.8); this.wave(x, z, 5, COL.gold, 0.8); this.after(0.18, () => this.wave(x, z, 3.4, c, 0.7)); this.mark(DK.glyph, x, z, 1.8, COL.gold, 1.6); this.embers(x, g, z, 46, COL.gold, 1.2, 4.5, 1.6); this.flare(x, g + 1.6, z, 12, COL.gold, 2.4, 1.1); this.sound('level', x, z);
  }
  loot(x: number, z: number, rare: number) {
    const c = RARE[rare] ?? RARE[0]!, g = this.ground(x, z); if (rare >= 1) this.pillar(x, z, 0.1 + rare * 0.07, 1.4 + rare * 2.4, c, 0.9 + rare * 0.5); this.embers(x, g + 0.2, z, 5 + rare * 7, c, 0.5, 3, 1.1); if (rare >= 3) { this.wave(x, z, 3 + rare, c, 0.7); this.flare(x, g + 1, z, 9, c, 1.6, 0.9); }
  }
  heal(x: number, y: number, z: number, c = COL.green, n = 10) {
    this.mark(DK.mend, x, z, 1.1, c, 0.8, 0.8); this.embers(x, y + 0.1, z, n, c, 0.6, 2.2, 0.9); this.glow(x, y + 1, z, 1.1, c, 0.4, 0.4);
  }
  /** ม้วนหลบ */
  roll(x: number, z: number, yaw: number, c: THREE.Color) { this.puff(x, z, 5, 2.4, 0.34); const g = this.ground(x, z); for (let i = 0; i < 4 * this.parts.rate; i++) this.parts.add({ x: x + rnd(-0.3, 0.3), y: g + rnd(0.3, 1.3), z: z + rnd(-0.3, 0.3), vx: Math.sin(yaw) * 7, vy: 0, vz: Math.cos(yaw) * 7, life: 0.22, size: 0.035, color: c, k: P.spark, len: 0.12, drag: 4 }); }
  perfect(x: number, z: number, c: THREE.Color) { const g = this.ground(x, z); this.halo(x, g + 1, z, 0.9, c, 0.34, 2.6); this.wave(x, z, 3.2, c, 0.4); this.star(x, g + 1.2, z, 1.6, COL.white, 0.2); this.spark(x, g + 1, z, 14, c, 8); this.flare(x, g + 1, z, 8, c, 1.8, 0.4); }
  shield(x: number, y: number, z: number, c: THREE.Color) { this.halo(x, y + 1, z, 1.05, c, 0.4, 0.35); this.mark(DK.glyph, x, z, 1.1, c, 0.7, 0.9); this.glow(x, y + 1, z, 1.3, c, 0.35, 0.35); }
  dome(x: number, z: number, r: number, sec: number, c: THREE.Color) { this.addLive(new Dome(x, z, r, sec, c)); this.wave(x, z, r, COL.amber, 0.9); this.after(0.12, () => this.wave(x, z, r * 0.7, c, 0.8)); this.bump(0.6, x, z); }
  wall(x: number, z: number, yaw: number, w: number, dist: number, sec: number, c: THREE.Color, h = 5) { return this.addLive(new ShadowWall(x, z, yaw, w, dist, sec, c, h)); }

  // ---------------------------------------------------------------- เตือนท่าศัตรู
  /** ลายเตือนหนึ่งรูป: เริ่ม t0 โดนที่ t1 (เวลาเซิร์ฟเวอร์) */
  warn(o: { k: number; x: number; z: number; r: number; w?: number; yaw?: number }, t0: number, t1: number, tok: Token, done?: () => void) {
    const d = this.decals.add({ ...o, y: this.ground(o.x, o.z) + 0.07, color: WARN, a: 0 }); this.warns.push({ d, t0, t1, k: tok, hold: 110, done }); return d;
  }
  /** แตกท่ามอนเป็นลายเตือนทุกจังหวะ  hit(i) เรียกตอนโดน */
  telegraph(m: AtkMeta, u: { x: number; z: number; yaw: number }, at: number, sp: number, pts: [number, number][] | undefined, tok: Token, own: boolean, hit: (i: number, x: number, z: number) => void) {
    const T = (s: number) => at + (s * 1000) / sp, sn = Math.sin(u.yaw), cs = Math.cos(u.yaw);
    const add = (o: { k: number; x: number; z: number; r: number; w?: number; yaw?: number }, t0: number, t1: number, i: number, hx = o.x, hz = o.z) => {
      if (own) { this.warns.push({ d: { on: false } as Decal, t0, t1, k: tok, hold: 0, done: () => hit(i, hx, hz) }); return; }
      this.warn(o, t0, t1, tok, () => hit(i, hx, hz));
    };
    m.hit.forEach((h, i) => {
      const t0 = i ? T(m.hit[i - 1]!) : at, t1 = T(h), L = (m.lunge ?? 0) * (i + 1), x = u.x + sn * L, z = u.z + cs * L;
      switch (m.shape) {
        case 'arc': case 'sweep': add({ k: DK.arc, x, z, r: m.range ?? 2.5, w: ((m.arc ?? 120) * Math.PI) / 180, yaw: u.yaw }, t0, t1, i); break;
        case 'line': add({ k: DK.line, x, z, r: m.range ?? 5, w: m.width ?? 1.6, yaw: u.yaw }, t0, t1, i); break;
        case 'circle': add({ k: DK.circle, x, z, r: m.radius ?? m.range ?? 3 }, t0, t1, i); break;
        case 'slam': { const q = slamOf(m); add({ k: DK.circle, x: x + sn * q.fwd, z: z + cs * q.fwd, r: q.r }, t0, t1, i); break; }
        case 'aoe': if (pts) pts.forEach((p, j) => add({ k: DK.circle, x: p[0], z: p[1], r: m.radius ?? 1.9 }, T(m.hit[0]!) - 250, T(m.hit[0]!) + (m.delay ?? 0.5) * 1000, j)); break;
        case 'leap': if (pts?.[i] ?? pts?.[0]) { const p = (pts[i] ?? pts[0])!; add({ k: DK.circle, x: p[0], z: p[1], r: m.radius ?? 1.4 }, t0, t1, i); } break;
        case 'charge': { const e = pts?.[0], r = e ? Math.hypot(e[0] - u.x, e[1] - u.z) : m.range ?? 10; add({ k: DK.line, x: u.x, z: u.z, r: r + 0.6, w: m.width ?? 2, yaw: u.yaw }, t0, t1, i); break; }
        case 'projectile': { const n = m.count ?? 1, R = m.range ?? 12; for (let j = 0; j < n; j++) { const y = u.yaw + (n > 1 ? (j / (n - 1) - 0.5) * (((m.spread ?? 0) * Math.PI) / 180) : 0); add({ k: DK.line, x: u.x, z: u.z, r: Math.min(R, 7), w: (m.radius ?? 0.4) * 2 + 0.2, yaw: y }, t0, t1, i); if (n > 5) break; } break; }
        default: this.warns.push({ d: { on: false } as Decal, t0, t1, k: tok, hold: 0, done: () => hit(i, u.x, u.z) });
      }
    });
  }

  // ---------------------------------------------------------------- ตัวเลข
  number(v: number, x: number, y: number, z: number, who: 'mine' | 'crit' | 'hurt' | 'heal' | 'other' | 'shade' | 'dot', target = 0) {
    const s = { mine: 1, crit: 1.45, hurt: 1.12, heal: 0.95, other: 0.72, shade: 0.7, dot: 0.78 }[who]; this.nums.value(v, x, y, z, COL[who], s, { pop: who === 'crit' ? 0.7 : 0, plus: who === 'heal', bang: who === 'crit', key: target && who !== 'mine' && who !== 'crit' && who !== 'hurt' ? target * 4 + (who === 'shade' ? 1 : who === 'dot' ? 2 : who === 'heal' ? 0 : 3) : 0 });
  }
  word(w: Word, x: number, y: number, z: number, c: THREE.Color, s = 1) { this.nums.word(w, x, y, z, c, s); }
}
