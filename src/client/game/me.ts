/** ตัวละครของเรา: เดิน ม้วนหลบ ต่อคอมโบ ใช้สกิล ตรวจโดน แล้วแจ้งเซิร์ฟเวอร์ */
import { type ActSlot, CLASSES, type ClassId, DODGE, DOMAIN, type SkillSlot } from '../../shared/data/classes.ts';
import type { Derived } from '../../shared/data/stats.ts';
import { type Act, actOf, actSpeed, deriveHero, hitAt, unlocked } from '../../shared/hero.ts';
import { type Hero, MV } from '../../shared/net.ts';
import { angDiff, clamp, yawTo } from '../../shared/rng.ts';
import { inShape, reachOf } from '../../shared/shapes.ts';
import { COL, type Fx } from '../fx/fx.ts';
import { IMPACT } from '../fx/skills.ts';
import type { Shot } from '../fx/solids.ts';
import type { Actor } from './actor.ts';
import type { CamRig } from './camera.ts';
import type { Input } from './input.ts';
import type { Net } from './net.ts';
import type { Stage } from './stage.ts';
import { Unit, type Units } from './units.ts';

/** สิ่งที่ตีได้: มอน ทหารเงาฝ่ายตรงข้าม หรือผู้เล่นคู่แข่ง */
export type Foe = Unit | Actor;
export interface Host {
  readonly fx: Fx; readonly units: Units; readonly net: Net; readonly cam: CamRig; readonly input: Input; stage: Stage;
  /** ผู้เล่นคนอื่นที่เป็นศัตรู */ rivals(): Actor[];
  /** กดใช้ไม่ได้: บอกเหตุผลที่ปุ่ม */ deny(slot: string, why: string): void;
}
interface Doing { n: number; a: ActSlot; A: Act; el: number; sp: number; h: number; yaw: number; p?: [number, number]; mvd: number; tg: Foe | null; walk: boolean }
interface Fly { s: Shot; h: number; n: number; r: number; pierce: boolean; seen: Set<number>; x: number; z: number; pow: number }

const R = 0.38;
export const foeR = (f: Foe) => (f instanceof Unit ? f.r : 0.4);
export const foeH = (f: Foe) => (f instanceof Unit ? f.h : 1.7);
export const foeOk = (f: Foe) => (f instanceof Unit ? !f.gone && f.alive : !f.down);

export class Me {
  hero!: Hero; d!: Derived;
  hp = 1; mx = 1; mp = 0; mm = 1; ult = 0; sh = 0; team = 1;
  /** ปุ่มที่ยังใช้ไม่ได้: จบเมื่อไร (ms ของเครื่อง) และยาวเท่าไร */ readonly cds = new Map<string, { end: number; len: number }>();
  rolls = 2; private rollAt = 0; frozen = false; combat = true; lock: Foe | null = null; soft: Foe | null = null;
  doing: Doing | null = null; run = 0; mv: number = MV.idle;
  /** ห้ามทำอะไรนอกจากเดิน (กำลังฉลุ เปิดของ ฯลฯ) */ busy = false;
  private n = 0; private combo = 0; private comboEnd = 0; private roll: { yaw: number; t: number } | null = null; private kb: { dx: number; dz: number; t: number } | null = null; private flies: Fly[] = []; private rollGap = 0; private bufHits = new Map<string, { n: number; h: number; e: number[] }>();
  /** ช่วงเวลาช้าหลังหลบสมบูรณ์แบบ (วิ) */ slowmo = 0; foes: Foe[] = [];
  constructor(readonly av: Actor, private g: Host) {}
  get x() { return this.av.x; } get y() { return this.av.y; } get z() { return this.av.z; } get yaw() { return this.av.yaw; }

  setHero(h: Hero) { this.hero = h; const old = this.d?.dodges; this.d = deriveHero(h); if (old === undefined) this.rolls = this.d.dodges; else this.rolls = Math.min(this.d.dodges, this.rolls + Math.max(0, this.d.dodges - old)); }
  place(x: number, z: number, yaw?: number) { this.av.x = x; this.av.z = z; if (yaw !== undefined) this.av.yaw = yaw; this.kb = null; this.roll = null; this.av.y = this.g.stage.yAt(x, z); }
  clear() { this.stop(); this.lock = this.soft = null; this.flies.length = 0; this.cds.clear(); this.rolls = this.d?.dodges ?? 2; this.roll = null; this.kb = null; this.combo = 0; this.run = 0; this.busy = false; this.frozen = false; this.slowmo = 0; this.bufHits.clear(); }
  /** ยกเลิกท่าที่ทำอยู่ */
  stop() { this.doing = null; this.av.stopAct(); }
  knock(x: number, z: number) { this.kb = { dx: (x - this.x) / 0.16, dz: (z - this.z) / 0.16, t: 0.16 }; }
  cd(k: string) { const c = this.cds.get(k), t = performance.now(); return c && c.end > t ? c.end - t : 0; }
  setCd(k: string, sec: number) { this.cds.set(k, { end: performance.now() + sec * 1000, len: sec * 1000 }); }
  rollFill() { return this.rolls >= this.d.dodges ? 1 : clamp(1 - (this.rollAt - performance.now()) / (DODGE.recharge * 1000), 0, 1); }

  /** เลือกเป้า: เป้าที่ล็อกไว้ก่อน แล้วค่อยตัวที่ใกล้และตรงทิศที่สุด */
  aim(range: number, look: number, wide = false): Foe | null {
    const L = this.lock; if (L && foeOk(L) && Math.hypot(L.x - this.x, L.z - this.z) < Math.max(range, 5) + foeR(L) + 4) return L;
    let best: Foe | null = null, bs = 1e9;
    for (const f of this.foes) {
      const d = Math.hypot(f.x - this.x, f.z - this.z) - foeR(f); if (d > range) continue; const a = Math.abs(angDiff(yawTo(f.x - this.x, f.z - this.z), look)); if (!wide && d > 2.6 && a > 1.5) continue;
      const s = d + a * 2.6 + (f === this.soft ? -1.2 : 0); if (s < bs) { bs = s; best = f; }
    }
    return best;
  }
  toggleLock() {
    if (this.lock) { this.lock = null; return; } let best: Foe | null = null, bs = 1e9;
    for (const f of this.foes) { const d = Math.hypot(f.x - this.x, f.z - this.z), a = Math.abs(angDiff(yawTo(f.x - this.x, f.z - this.z), this.g.cam.yaw)); if (d > 32 || a > 1.3) continue; const s = d * 0.5 + a * 9 - (f instanceof Unit && f.boss ? 12 : 0); if (s < bs) { bs = s; best = f; } }
    this.lock = best; if (best) this.g.fx.sound('lock', this.x, this.z);
  }

  private can(a: ActSlot): string {
    if (a[0] === 'a') return ''; const h = this.hero;
    if (!unlocked(h.level, a)) return 'ยังไม่ปลดล็อก';
    if (a === 'ult') return this.ult >= 99.5 ? '' : 'เกจไม้ตายยังไม่เต็ม';
    if (this.cd(a) > 60) return 'ยังไม่พร้อม'; if (this.mp < actOf(h, a, this.d.cdr).mp) return 'มานาไม่พอ'; return '';
  }
  private start(a: ActSlot): boolean {
    const h = this.hero, g = this.g, C = CLASSES[h.cls], A = actOf(h, a, this.d.cdr), sp = actSpeed(a, this.d.aspd * (this.av.has('haste') ? 1.15 : 1)), S = A.hits[0]?.s, reach = S ? (S.k === 'point' ? S.reach : S.k === 'proj' ? S.range : reachOf(S)) : 0;
    const i = g.input, moving = Math.hypot(i.mx, i.my) > 0.2, look = moving ? g.cam.dir(i.mx, i.my) : C.ranged || i.locked ? g.cam.yaw : this.yaw, buff = !A.hits.length && !A.ex.some((e) => e.k === 'zone' && e.at === 'point');
    const tg = buff ? null : this.aim(Math.max(C.seek, a[0] === 'a' ? 0 : Math.min(reach, 15)), look), dist = tg ? Math.hypot(tg.x - this.x, tg.z - this.z) : 0; if (tg) this.soft = tg;
    let yaw = tg ? yawTo(tg.x - this.x, tg.z - this.z) : look, p: [number, number] | undefined;
    if (A.def?.aim === 'point') { const far = S?.k === 'point' ? S.reach : 10; if (tg && dist <= far + 2) p = [tg.x, tg.z]; else { const e = g.stage.col.slide(this.x, this.z, yaw, Math.min(far, 7), 0.3); p = [e.x, e.z]; } }
    // ระยะพุ่ง: ไม่ทะลุเป้า และยืดตามเป้าเล็กน้อยตอนตีธรรมดา
    const m = A.meta.move; let mvd = m?.[0] ?? 0; if (tg && mvd > 0 && !A.def?.iv) { const gap = Math.max(0, dist - foeR(tg) - 0.75); if (a[0] === 'a') mvd = gap > mvd ? Math.min(gap, mvd + (C.ranged ? 0 : 1.7)) : gap; else if (A.meta.hits.length < 3) mvd = Math.min(mvd, gap + 0.3); }
    if (a[0] === 'a') { this.combo = Number(a[1]) % 4; } else { this.setCd(a, A.cd); this.mp = Math.max(0, this.mp - A.mp); if (a === 'ult') this.ult = 0; }
    if (C.ranged && mvd < 0 && tg === null) yaw = look;
    const n = ++this.n; this.doing = { n, a, A, el: 0, sp, h: 0, yaw, p, mvd, tg, walk: !!A.def?.walk }; this.comboEnd = 0; this.run = 0;
    g.net.send({ t: 'cast', n, a, y: yaw, p, at: Math.round(g.net.now()) });
    this.av.cast(a, yaw, sp, { mine: true, p, shapes: (k) => hitAt(A.hits, k)?.s, reach: (x, z, y, max) => { const e = g.stage.col.slide(x, z, y, max, 0.12); return Math.hypot(e.x - x, e.z - z); }, foes: (r) => this.foes.filter((f) => Math.hypot(f.x - this.x, f.z - this.z) < r).map((f) => ({ x: f.x, y: f.y, z: f.z, h: foeH(f) })),
      onShot: (s, k) => { const H = hitAt(A.hits, k); if (H?.s.k === 'proj') this.flies.push({ s, h: k, n, r: H.s.r, pierce: !!H.s.pierce, seen: new Set(), x: this.x, z: this.z, pow: Math.min(1, H.m / 3) }); } });
    if (a === 'ult') g.cam.kick = 1; else if (a[0] === 's' && A.hits.length) g.cam.kick = 0.45;
    this.av.buffs.delete('veil'); return true;
  }
  private send(n: number, h: number, id: number) { const k = `${n}:${h}`, b = this.bufHits.get(k); if (b) b.e.push(id); else this.bufHits.set(k, { n, h, e: [id] }); }
  /** ตอบสนองทันทีเมื่อโดน (ตัวเลขจริงตามมาจากเซิร์ฟเวอร์) */
  private feel(f: Foe, pow: number, yaw: number, stop: boolean) {
    const g = this.g, u = f instanceof Unit ? f : null, r = foeR(f), d = Math.hypot(f.x - this.x, f.z - this.z), k = Math.max(0, d - r * 0.75) / (d || 1), x = this.x + (f.x - this.x) * k, z = this.z + (f.z - this.z) * k, y = u ? Math.min(u.y + u.hop + (u.meta.hover ?? 0) * 0.5 + Math.min(u.h * 0.6, 1.9), u.y + 2.4) : f.y + 1.1;
    g.fx.impact(x, y, z, yaw, this.av.glow, { kind: IMPACT[this.hero.cls], pow, glow: u?.glow }); if (u) g.units.strike(u, yaw, pow); else (f as Actor).av.fx.uFlash.value = 0.8;
    g.fx.sound(IMPACT[this.hero.cls] === 'cut' ? 'hitcut' : IMPACT[this.hero.cls] === 'blunt' ? 'hitblunt' : 'hitmagic', x, z, 0.6 + pow * 0.5);
    if (stop) { g.fx.hitStop(0.035 + pow * 0.075); g.fx.bump(0.12 + pow * 0.45); }
  }
  private strikes(c: Doing) {
    const T = c.A.meta.hits;
    while (c.h < T.length && c.el >= T[c.h]!) {
      const k = c.h++, H = hitAt(c.A.hits, k); if (!H || H.s.k === 'proj') continue; let any = 0; const pow = clamp((H.m - 0.4) / 2.6, 0.08, 1);
      for (const f of this.foes) if (inShape(H.s, this.x, this.z, c.yaw, f.x, f.z, foeR(f), 0.2, c.p?.[0], c.p?.[1])) { this.send(c.n, k, f.id); if (any++ < 6) this.feel(f, pow, H.s.k === 'circle' || H.s.k === 'point' ? yawTo(f.x - (c.p?.[0] ?? this.x), f.z - (c.p?.[1] ?? this.z)) : c.yaw, any === 1); }
      if (any && c.a === 'ult' && k === T.length - 1) this.g.fx.hitStop(0.16);
    }
  }
  private track() {
    for (let i = 0; i < this.flies.length; i++) {
      const q = this.flies[i]!, s = q.s, vx = s.x - q.x, vz = s.z - q.z, L = vx * vx + vz * vz;
      for (const f of this.foes) { if (q.seen.has(f.id)) continue; const t = L ? clamp(((f.x - q.x) * vx + (f.z - q.z) * vz) / L, 0, 1) : 0, d = Math.hypot(q.x + vx * t - f.x, q.z + vz * t - f.z); if (d > q.r + foeR(f) + 0.12) continue; q.seen.add(f.id); this.send(q.n, q.h, f.id); this.feel(f, q.pow, Math.atan2(vx, vz), q.pow > 0.3); if (!q.pierce) { s.on = false; break; } }
      q.x = s.x; q.z = s.z; if (!s.on) this.flies.splice(i--, 1);
    }
  }
  private dodge() {
    const g = this.g, i = g.input; if (this.rolls < 1) { g.deny('dodge', 'หมดแรงม้วน'); return false; } const moving = Math.hypot(i.mx, i.my) > 0.2, t = this.soft && foeOk(this.soft) && Math.hypot(this.soft.x - this.x, this.soft.z - this.z) < 6 ? this.soft : null;
    const yaw = moving ? g.cam.dir(i.mx, i.my) : t ? yawTo(this.x - t.x, this.z - t.z) : this.yaw; if (this.rolls >= this.d.dodges) this.rollAt = performance.now() + DODGE.recharge * 1000; this.rolls--; this.stop(); this.roll = { yaw, t: 0 }; this.rollGap = 0; this.run = 0.7;
    g.net.send({ t: 'dodge', y: yaw, at: Math.round(g.net.now()) }); this.av.roll(yaw, DODGE.time); g.fx.roll(this.x, this.z, yaw, this.av.glow); g.fx.sound('dodge', this.x, this.z); return true;
  }
  /** หลบสมบูรณ์แบบ: ได้แรงม้วนคืนและเวลาช้าลงแวบหนึ่ง */
  perfect() { this.rolls = Math.min(this.d.dodges, this.rolls + 1); this.slowmo = 0.42; this.g.fx.perfect(this.x, this.z, this.av.glow); this.g.fx.sound('perfect', this.x, this.z); }

  /** dt = เวลาภาพ (หยุดได้) real = เวลาจริง */
  update(dt: number, real: number) {
    const g = this.g, i = g.input, av = this.av, col = g.stage.col, now = performance.now(), fight = this.combat && !this.frozen && !av.down && !this.busy;
    this.foes.length = 0; for (const u of g.units.foes(this.team)) this.foes.push(u); for (const a of g.rivals()) if (!a.down) this.foes.push(a);
    if (this.lock && (!foeOk(this.lock) || Math.hypot(this.lock.x - this.x, this.lock.z - this.z) > 40)) this.lock = null; if (this.soft && !foeOk(this.soft)) this.soft = null;
    if (this.rolls < this.d.dodges && now >= this.rollAt) { this.rolls++; this.rollAt = now + DODGE.recharge * 1000; g.fx.sound('ready', this.x, this.z, 0.4); }
    this.rollGap += real;
    const c = this.doing, free = !c || c.el >= c.A.meta.cancel, soft = c && c.a[0] === 'a' && c.h >= c.A.meta.hits.length;
    // ---- คำสั่ง
    if (fight || (!av.down && !this.frozen && !this.busy)) {
      if (!this.roll && !(c?.a === 'ult' && !free) && i.take('dodge', 260)) this.dodge();
      else if (this.combat && !this.roll) {
        if (i.take('lock')) this.toggleLock();
        if (free || soft) { let used = false; for (const a of ['ult', 's4', 's3', 's2', 's1'] as SkillSlot[]) { if (!i.take(a, 320)) continue; const why = this.can(a); if (why) { g.deny(a, why); continue; } this.start(a); used = true; break; }
          if (!used && free && (i.take('atk', 280) || i.held('atk'))) { if (this.comboEnd && now > this.comboEnd) this.combo = 0; this.start(`a${this.combo + 1}` as ActSlot); } }
      }
    }
    // ---- ท่าที่กำลังทำ
    const w = this.doing; let nx = this.x, nz = this.z, sp = 0; const stick = Math.hypot(i.mx, i.my), go = stick > 0.12 && !this.frozen && !av.down && !this.busy, dir = go ? g.cam.dir(i.mx, i.my) : 0;
    if (w) {
      const e0 = w.el; w.el += dt * w.sp; const M = w.A.meta.move;
      if (w.tg && foeOk(w.tg) && w.h === 0 && !w.p) { const y = yawTo(w.tg.x - this.x, w.tg.z - this.z); if (Math.abs(angDiff(y, w.yaw)) < 0.9) { w.yaw += clamp(angDiff(y, w.yaw), -dt * 7, dt * 7); } }
      av.yaw = w.yaw; if (M && w.mvd) { const a = clamp((e0 - M[1]) / Math.max(0.04, M[2] - M[1]), 0, 1), b = clamp((w.el - M[1]) / Math.max(0.04, M[2] - M[1]), 0, 1), k = (1 - (1 - b) ** 1.6 - (1 - (1 - a) ** 1.6)) * w.mvd; nx += Math.sin(w.yaw) * k; nz += Math.cos(w.yaw) * k; }
      if (w.walk && go) { const v = this.d.move * 0.55 * dt; nx += Math.sin(dir) * v; nz += Math.cos(dir) * v; }
      this.strikes(w); if (w.el >= w.A.meta.dur || (w.el >= w.A.meta.cancel && go)) { this.comboEnd = now + 420; this.doing = null; av.stopAct(false); }
      this.mv = MV.act;
    } else if (this.roll) {
      const r = this.roll, a = r.t / DODGE.time; r.t += real; const b = Math.min(1, r.t / DODGE.time), f = (t: number) => 1 - (1 - t) ** 1.5, k = (f(b) - f(Math.min(1, a))) * DODGE.dist; av.yaw = r.yaw; nx += Math.sin(r.yaw) * k; nz += Math.cos(r.yaw) * k; this.mv = MV.act; if (r.t >= DODGE.time) this.roll = null;
    } else if (go) {
      const near = this.foes.some((f) => Math.hypot(f.x - this.x, f.z - this.z) < 15), can = !near && stick > 0.8; this.run = can ? this.run + dt : Math.max(0, Math.min(this.run, 1) - dt * 3); const fast = this.run > 0.9; const top = g.stage.kind === 'hub' ? 1.6 : 1.3;
      const v = this.d.move * Math.min(1, stick * 1.15) * (fast ? 1 + (top - 1) * Math.min(1, (this.run - 0.9) * 2) : 1) * (av.has('veil') ? 1.25 : 1) * (av.has('haste') ? 1.08 : 1); av.yaw += clamp(angDiff(dir, av.yaw), -dt * 15, dt * 15); sp = v; const lag = Math.max(0.35, Math.cos(Math.min(1.5, Math.abs(angDiff(dir, av.yaw))))); nx += Math.sin(dir) * v * lag * dt; nz += Math.cos(dir) * v * lag * dt; this.mv = fast ? MV.sprint : MV.run;
    } else { this.run = 0; this.mv = MV.idle; }
    if (av.down) this.mv = MV.down;
    if (this.kb) { const k = Math.min(real, this.kb.t); nx += this.kb.dx * k; nz += this.kb.dz * k; if ((this.kb.t -= real) <= 0) this.kb = null; }
    // ---- ชนตัวศัตรู (ม้วนและพุ่งทะลุได้)
    if (!this.roll && !w?.A.def?.iv) for (const f of this.foes) { if (!(f instanceof Unit) || (f.meta.hover ?? 0) > 1.2) continue; const q = Math.min(f.r * 0.82, 2.2) + R * 0.6, dx = nx - f.x, dz = nz - f.z, d = Math.hypot(dx, dz); if (d < q && d > 1e-3) { const k = Math.min(q - d, 9 * Math.max(dt, real * 0.25)) / d; nx += dx * k; nz += dz * k; } }
    const p = { x: this.x, z: this.z }; col.move(p, nx, nz, R); av.x = p.x; av.z = p.z; const y = g.stage.yAt(p.x, p.z); av.y += (y - av.y) * Math.min(1, real * 14); av.speed = sp; av.mv = this.mv;
    this.track(); for (const b of this.bufHits.values()) g.net.send({ t: 'hit', n: b.n, h: b.h, e: b.e, p: this.doing?.n === b.n ? this.doing.p : undefined }); this.bufHits.clear();
    if (this.slowmo > 0) this.slowmo -= real;
    g.net.pos(this.x, this.z, this.yaw, this.mv);
  }
  /** จุดเล็งหลักไว้วาดวงล็อก */
  get target(): Foe | null { return this.lock ?? (this.soft && Math.hypot(this.soft.x - this.x, this.soft.z - this.z) < 14 ? this.soft : null); }
  skillInfo(a: SkillSlot) { const A = actOf(this.hero, a, this.d.cdr), open = unlocked(this.hero.level, a), c = this.cds.get(a), left = this.cd(a); return { open, left, frac: c && left > 0 ? left / c.len : 0, mp: A.mp, low: a !== 'ult' && this.mp < A.mp }; }
  domainReady() { return unlocked(this.hero.level, 'domain') && this.cd('domain') <= 0 && this.mp >= DOMAIN.mp; }
}
void COL; export type { ClassId };
