/** มอนสเตอร์ บอส และทหารเงาทุกตัวในฉาก: ตำแหน่งย้อนหลังเล็กน้อยให้ลื่น ท่าโจมตีตรงเวลาเซิร์ฟเวอร์ */
import * as THREE from 'three';
import type { Affix } from '../../shared/data/gates.ts';
import { AURAS } from '../../shared/data/look.ts';
import { type AtkMeta, MOB_IDS, MOB_META, MOBS, type MobDef, type MobMeta, slamOf } from '../../shared/data/mobs.ts';
import { type Down, type SnapUnit, type SpawnMsg, ST } from '../../shared/net.ts';
import { angDiff, lerp, yawTo } from '../../shared/rng.ts';
import { Bars } from '../fx/bars.ts';
import { COL, DK, type Fx, hex, P, rnd, SK, type Token } from '../fx/fx.ts';
import { loadModel } from '../gfx/assets.ts';
import { Crowd, CrowdModel, type CrowdUnit } from '../gfx/crowd.ts';
import type { Stage } from './stage.ts';

interface Snap { t: number; x: number; z: number; yaw: number; st: number }
interface Atk { a: string; at: number; sp: number; m: AtkMeta; tok: Token; yaw: number; path?: { x0: number; z0: number; x1: number; z1: number; t0: number; t1: number } }
/** ชนิดกระสุนและหน้าตาของแต่ละตัว */
const SHOT: Record<string, { k: number; w: number; len: number; c?: string; low?: number }> = {
  slime: { k: SK.blob, w: 0.34, len: 0.4 }, monitor: { k: SK.blob, w: 0.62, len: 0.7 }, scorpion: { k: SK.blade, w: 0.2, len: 0.6 }, digger: { k: SK.orb, w: 0.4, len: 0.4 }, krasue: { k: SK.orb, w: 0.42, len: 0.4 },
  kinnari: { k: SK.feather, w: 0.2, len: 0.62 }, leafbride: { k: SK.feather, w: 0.3, len: 0.8 }, stormtrunk: { k: SK.feather, w: 0.3, len: 0.9 }, crocolord: { k: SK.blade, w: 0.05, len: 0.1 },
};

export class Unit {
  readonly def: MobDef; readonly meta: MobMeta; readonly k: string;
  x = 0; y = 0; z = 0; yaw = 0; hop = 0; r = 0.5; h = 2; scale = 1;
  hp = 1; lag = 1; mx = 1; st: number = ST.spawn; tm = 0; own = 0; g = 0; stars = 0; lv = 1; name: string; boss = false; af: Affix[] = []; s = 0;
  cu: CrowdUnit | null = null; crowd: Crowd | null = null;
  readonly buf: Snap[] = []; atk: Atk | null = null; readonly glow: THREE.Color; readonly deb = new Map<string, number>();
  born = 0; dead = 0; keep = 0; seen = 0; stagT = 0; hurtAt = -9; flashAt = -9; hopT = 0; hopH = 0; shake = 0; ph = 1; gone = false; hold = 0;
  constructor(readonly id: number, k: number) { this.k = MOB_IDS[k]!; this.def = MOBS[this.k]!; this.meta = MOB_META[this.k] ?? { height: 2, radius: 0.5, eye: 1.5, walkSpeed: 3, attacks: {} }; this.name = this.def.name; this.glow = hex(this.def.glow, 1.3); this.r = this.meta.radius; }
  get alive() { return !this.dead && this.hp > 0; }
  /** จุดกลางลำตัวไว้วางเอฟเฟกต์ */ get mid() { return this.y + this.hop + (this.meta.hover ?? 0) * 0.6 + this.h * 0.5; }
  has(b: string, t: number) { return (this.deb.get(b) ?? 0) > t; }
}

const models = new Map<string, Promise<CrowdModel>>();
/** โหลดมอนล่วงหน้า (ใช้ตอนเข้าเกต)  มอนที่ยังไม่มีโมเดลใช้ตัวแทน */
export function loadMob(k: string): Promise<CrowdModel> {
  let p = models.get(k);
  if (!p) { p = loadModel(k).catch(() => loadModel(MOBS[k]?.tier === 2 ? 'monitor' : 'ratman')).then((g) => new CrowdModel(k, g)); models.set(k, p); p.catch(() => models.delete(k)); }
  return p;
}

export class Units {
  readonly map = new Map<number, Unit>(); readonly bars = new Bars(); readonly group = new THREE.Group();
  /** หน่วงภาพ (ms) */ delay = 150; me = 0; outline = true;
  /** สีออร่าของผู้เล่นแต่ละคน */ aura: (pid: number) => number = () => 0;
  /** พิกัดผู้เล่นตามรหัส ใช้หาเป้าของกระสุน */ onBoss: (u: Unit | null) => void = () => {};
  private crowds = new Map<string, Crowd[]>(); private bodies: Unit[] = []; private t = 0;
  constructor(private fx: Fx) { this.group.add(this.bars.mesh); }
  clear() { for (const u of this.map.values()) if (u.atk) u.atk.tok.live = false; this.map.clear(); this.bodies.length = 0; for (const l of this.crowds.values()) for (const c of l) { c.mesh.removeFromParent(); c.outline?.removeFromParent(); c.dispose(); } this.crowds.clear(); }
  get(id: number) { return this.map.get(id); }
  /** ศัตรูที่ตีได้ */
  *foes(tm: number): Generator<Unit> { for (const u of this.map.values()) if (u.tm !== tm && u.alive && u.st !== ST.hidden && u.st !== ST.spawn) yield u; }

  private seat(k: string, M: CrowdModel): Crowd {
    let l = this.crowds.get(k); if (!l) { l = []; this.crowds.set(k, l); }
    let c = l.find((q) => !q.full); if (!c) { c = new Crowd(M, MOBS[k]?.tier === 2 ? 4 : 20, this.outline); l.push(c); this.group.add(c.mesh); if (c.outline) this.group.add(c.outline); }
    return c;
  }
  spawn(m: SpawnMsg, now: number) {
    const old = this.map.get(m.id); if (old) this.drop(old);
    const u = new Unit(m.id, m.k); u.x = m.x; u.z = m.z; u.yaw = m.y; u.lv = m.lv; u.hp = u.lag = m.mx ? m.hp / m.mx : 1; u.mx = m.mx; u.tm = m.tm; u.own = m.own ?? 0; u.g = m.g ?? 0; u.stars = m.st ?? 0; if (m.n) u.name = m.n; u.af = m.af ?? []; u.boss = !!m.boss; u.born = now;
    const big = u.meta.height; if (u.own && big > 3.4) u.scale = 3.4 / big; if (u.own) { u.glow.set(AURAS[this.aura(u.own)]!.hex).multiplyScalar(1.4); u.r = Math.min(0.9, u.r); } else if (u.af.length) u.scale = 1.16;
    u.h = big * u.scale; u.st = m.rise || !m.hp ? ST.spawn : ST.spawn; u.buf.push({ t: now, x: m.x, z: m.z, yaw: m.y, st: ST.spawn }); this.map.set(m.id, u);
    loadMob(u.k).then((M) => {
      if (u.gone) return; const c = this.seat(u.k, M), q = c.add(); u.cu = q; u.crowd = c; q.scale = u.scale; q.shadow = u.own ? 1 : 0; q.aura.copy(u.glow); q.x = u.x; q.y = u.y; q.z = u.z; q.yaw = u.yaw;
      if (this.t - u.seen < 2 || u.st === ST.spawn) { q.play('spawn', { loop: false, restart: true, fade: 0 }); if (u.own) this.fx.rise(u.x, u.z, u.h, u.glow, u.g >= 3); else if (!u.boss) { this.fx.mark(DK.glyph, u.x, u.z, u.r + 0.7, u.glow, 0.8, 0.8); this.fx.ink(u.x, u.y + 0.3, u.z, 5, hex(u.def.glow, 0.25), 2, 0.3); } }
    }).catch(() => {});
    u.seen = this.t; if (u.boss) this.onBoss(u);
    return u;
  }
  snap(t: number, s: SnapUnit) {
    const u = this.map.get(s.id); if (!u) return; const b = u.buf, l = b[b.length - 1]; if (l && t <= l.t) return;
    if (l && Math.hypot(s.x - l.x, s.z - l.z) > 14) b.length = 0;
    b.push({ t, x: s.x, z: s.z, yaw: s.yaw, st: s.st }); if (b.length > 8) b.shift(); u.hp = s.hp; if (s.st === ST.stagger && u.atk) this.halt(u);
  }
  halt(u: Unit) { if (u.atk) { u.atk.tok.live = false; u.atk = null; } }
  /** ประกาศท่าโจมตี */
  attack(m: Extract<Down, { t: 'atk' }>, now: number, st: Stage) {
    const u = this.map.get(m.id); if (!u) return; const fire = m.a.endsWith('!'), a = fire ? m.a.slice(0, -1) : m.a, A = u.meta.attacks[a];
    if (fire) { if (A) this.shoot(u, A, m, now, st); return; }
    this.halt(u); if (!A) { u.cu?.play(a, { loop: false, restart: true }); return; }
    const l = u.buf[u.buf.length - 1] ?? u, tok: Token = { live: true }, at = m.at, sp = m.sp, k: Atk = { a, at, sp, m: A, tok, yaw: m.y }, o = { x: l.x, z: l.z, yaw: m.y }, T = (s: number) => at + (s * 1000) / sp;
    if (m.p?.[0] && (A.shape === 'leap' || A.shape === 'charge')) { const H = T(A.hit[0] ?? 0.6), t0 = A.shape === 'charge' ? H : A.air ? T(A.air[0]) : Math.max(at, H - 380 / sp), t1 = A.shape === 'charge' ? H + ((A.time ?? 0.7) * 1000) / sp : A.air ? T(A.air[1]) : H; k.path = { x0: l.x, z0: l.z, x1: m.p[0][0], z1: m.p[0][1], t0, t1 }; }
    u.atk = k; u.cu?.play(a, { loop: false, speed: sp, restart: true, fade: 0.1 });
    if (u.boss && A.shape === 'summon') { this.fx.after(Math.max(0, (T(A.hit[0] ?? 0.6) - now) / 1000), () => { this.fx.sound('roar', u.x, u.z); this.fx.wave(u.x, u.z, 14, u.glow, 0.9); this.fx.bump(0.8, u.x, u.z); }, tok); return; }
    this.fx.telegraph(A, o, at, sp, m.p, tok, !!u.own, (i, x, z) => this.land(u, A, i, x, z, m.y));
    if (A.shape === 'charge') this.fx.after(Math.max(0, (T(A.hit[0] ?? 0.8) - now) / 1000), () => { this.fx.sound('charge', u.x, u.z); for (let i = 0; i < 7; i++) this.fx.after((i * (A.time ?? 0.7)) / 7 / sp, () => { this.fx.puff(u.x, u.z, 4, 3, 0.55); this.fx.bump(0.25, u.x, u.z); }); }, tok);
    if (u.def.tier === 2 && !u.own) this.fx.sound('windup', u.x, u.z, 0.8);
  }
  /** ภาพตอนท่าลง */
  private land(u: Unit, A: AtkMeta, i: number, x: number, z: number, yaw: number) {
    const f = this.fx, c = u.glow, T = u.def.tier, W = u.own ? 0.6 : 1, y = u.y, sn = Math.sin(yaw), cs = Math.cos(yaw), k = [0.12, 0.35, 0.65][T]! * W;
    if (Math.hypot(x - f.ear.x, z - f.ear.z) > 60) return;
    switch (A.shape) {
      case 'arc': case 'sweep': { const r = A.range ?? 2.5, a = ((A.arc ?? 120) * Math.PI) / 180; f.arcs.add({ x: u.x, y: y + Math.min(1.6, u.h * 0.45), z: u.z, yaw, r: r * 0.98, color: c, roll: (i & 1 ? 1 : -1) * 0.18, dir: i & 1 ? -1 : 1, a: Math.min(6, a), w: Math.min(1.8, r * 0.3), life: 0.24 + T * 0.06, pow: W }); f.sound(T ? 'mobheavy' : 'mobswing', u.x, u.z); if (T) f.bump(k, x, z); break; }
      case 'line': { const L = A.range ?? 5; f.sound(L > 5 ? 'slam' : 'mobswing', u.x, u.z, 0.7); if (L <= 3.2) { f.line(u.x + sn * L * 0.6, y + u.h * 0.45, u.z + cs * L * 0.6, L * 0.5, c, { rot: rnd(-0.3, 0.3), w: 0.07 }); break; } for (let d = 1.2; d < L; d += 1.5) f.after(d / 40, () => { const X = u.x + sn * d, Z = u.z + cs * d; f.pillar(X, Z, 0.3, 1.6 + T, c, 0.4, W); f.puff(X, Z, 2, 2); f.crack(X, Z, 1.1, c, 1.4); }); f.bump(k, x, z); break; }
      case 'circle': { const r = A.radius ?? A.range ?? 3; f.sound(T ? 'mobheavy' : 'mobswing', x, z); f.wave(x, z, r, c, 0.4 + T * 0.1, W); f.arcs.add({ x: u.x, y: y + Math.min(1.2, u.h * 0.35), z: u.z, yaw, r: r * 0.9, color: c, a: 6, w: r * 0.24, life: 0.3, pow: W }); f.puff(x, z, 4 + T * 3, 3 + T); f.bump(k, x, z); break; }
      case 'slam': { const r = slamOf(A).r; f.sound('slam', x, z, 0.6 + T * 0.2); f.wave(x, z, r * 1.1, c, 0.42, W); f.crack(x, z, r, c, 2); f.puff(x, z, 6 + T * 4, 4, 0.5 + T * 0.1); f.spark(x, y + 0.2, z, 6 + T * 5, c, 7, { up: 8 }); if (T === 2) f.flare(x, y + 1, z, 10, c, 1.6, 0.35); f.bump(k * 1.3, x, z); break; }
      case 'aoe': { const r = A.radius ?? 1.9; if (i < 4) f.sound('burst', x, z, 0.7); f.pillar(x, z, r * 0.5, 4.5, c, 0.5, W); f.wave(x, z, r * 1.05, c, 0.35, W); f.crack(x, z, r * 0.9, c, 1.5); f.spark(x, y + 0.3, z, 6, c, 7, { up: 8 }); f.bump(k * 0.7, x, z); break; }
      case 'leap': { const r = A.radius ?? 1.4; f.sound(T ? 'slam' : 'mobswing', x, z, 0.7); f.wave(x, z, r * 1.15, c, 0.35, W); f.puff(x, z, 5 + T * 5, 3 + T, 0.4 + T * 0.12); if (T) { f.crack(x, z, r, c, 2.2); f.flare(x, y + 1, z, 8 + T * 3, c, 1.6, 0.35); } f.bump(k * 1.3, x, z); break; }
      case 'charge': f.puff(x, z, 6, 3); break;
      case 'buff': f.sound('buff', x, z); f.wave(x, z, A.range ?? 8, COL.green, 0.7, 0.8); f.embers(x, y, z, 14, COL.green, 1.2, 3); break;
      default:
    }
  }
  private shoot(u: Unit, A: AtkMeta, m: Extract<Down, { t: 'atk' }>, now: number, st: Stage) {
    const S = SHOT[u.k] ?? { k: SK.orb, w: 0.36, len: 0.4 }, n = A.count ?? 1, l = u.buf[u.buf.length - 1] ?? u, late = Math.max(0, (now - m.at) / 1000), V = A.speed ?? 12, y = Math.max(0.9, Math.min(1.7, (u.meta.hover ?? 0) + u.h * 0.5)); u.hold = m.y;
    this.fx.sound(S.k === SK.blob ? 'spit' : 'cast', u.x, u.z, u.def.tier ? 0.9 : 0.6);
    for (let i = 0; i < n; i++) {
      const q = m.y + (n > 1 ? (i / (n - 1) - 0.5) * (((A.spread ?? 0) * Math.PI) / 180) : 0), dx = Math.sin(q), dz = Math.cos(q), e = st.col.slide(l.x, l.z, q, A.range ?? 12, 0.2), R = Math.max(1, Math.hypot(e.x - l.x, e.z - l.z)), d0 = u.r * 0.6 + V * late;
      if (u.k === 'crocolord' || u.k === 'stormtrunk') this.fx.arcs.add({ x: l.x + dx * d0, y: 1.2, z: l.z + dz * d0, yaw: q, r: 1.9, color: u.glow, a: 2.6, w: 1, life: Math.max(0.1, R / V - late), vx: dx * V, vz: dz * V, hold: true, roll: 0.2, pow: u.own ? 0.7 : 1.2 });
      this.fx.shots.add({ k: S.k, x: l.x + dx * d0, y: this.fx.ground(l.x, l.z) + y, z: l.z + dz * d0, dx, dz, dy: 0, speed: V, max: R - d0, w: S.w * (u.own ? 0.7 : 1), len: S.len, color: u.glow, trail: 0.7, end: (s) => { this.fx.wave(s.x, s.z, 1.1, u.glow, 0.24, 0.6); this.fx.spark(s.x, s.y, s.z, 5, u.glow, 5); if (S.k === SK.blob) this.fx.ink(s.x, s.y, s.z, 6, hex(u.def.glow, 0.5), 3, 0.25); } });
    }
  }
  /** ถูกตี: กระพริบ สะท้าน */
  strike(u: Unit, yaw: number, pow: number) { // ตัวใหญ่โดนรุมจะไม่ขาววาบตลอดเวลา
    const big = u.def.tier === 2, soft = pow < 0.2; if (u.cu && this.t - u.flashAt > (big ? 0.24 : 0.1)) { u.flashAt = this.t; u.cu.flash = Math.max(u.cu.flash, soft ? (big ? 0.14 : 0.35) : big ? 0.42 : 0.85); } u.hurtAt = this.t; u.shake = Math.min(1, u.shake + 0.35 + pow * 0.4); if (u.def.tier === 0 && !u.atk && u.st !== ST.stagger && u.cu && u.stagT <= 0) { u.cu.play('hit', { loop: false, restart: true, fade: 0.04, speed: 1.5 }); u.stagT = 0.2; } void yaw; }
  /** คำว่าเสียหลักของทหารเงาขึ้นทีละตัว ไม่ทับกันเต็มลาน */ private saidAt = -9;
  stagger(id: number, s: number, big: boolean) { const u = this.map.get(id); if (!u) return; this.halt(u); u.stagT = s; u.cu?.play(u.cu.model.clips.has('stagger') ? 'stagger' : 'hit', { loop: big, restart: true, fade: 0.06, speed: big ? 1 : 0.8 }); if (big) { if (u.boss || (!u.own && u.def.tier > 0) || this.t - this.saidAt > 0.9) { this.saidAt = this.t; this.fx.word('เสียหลัก!', u.x, u.y + u.h + 0.5, u.z, COL.gold, u.own ? 0.9 : 1.3); } this.fx.halo(u.x, u.mid, u.z, u.h * 0.7, COL.gold, 0.35, 1.6); this.fx.sound('break', u.x, u.z); } }
  launch(id: number) { const u = this.map.get(id); if (u) { u.hopT = 0.6; u.hopH = u.def.tier === 0 ? 1.5 : 0.5; } }
  remove(id: number, how: 'die' | 'fade' | 'gone') {
    const u = this.map.get(id); if (!u) return; this.halt(u); this.map.delete(id); if (u.boss) this.onBoss(null);
    if (how === 'gone' || !u.cu) { this.drop(u); return; }
    u.dead = this.t || 0.001; u.hp = 0; this.bodies.push(u);
    if (how === 'die') { u.cu.play('death', { loop: false, restart: true, fade: 0.08 }); this.fx.sound(u.boss ? 'bossdie' : 'die', u.x, u.z); this.fx.ink(u.x, u.mid, u.z, u.def.tier * 5 + 5, hex(u.def.glow, 0.35), 3, 0.22 + u.def.tier * 0.1); }
    else { u.keep = -1.2; this.fx.perish(u.x, u.y, u.z, u.h, u.glow); }
  }
  /** ศพที่ฉลุได้: ให้ร่างคาอยู่จนหมดเวลา */
  keep(of: number, sec: number) { const u = this.bodies.find((b) => b.id === of); if (u) u.keep = sec; }
  release(of: number) { const u = this.bodies.find((b) => b.id === of); if (u) { u.keep = 0; u.dead = Math.min(u.dead, this.t - 1.2); } }
  private drop(u: Unit) { u.gone = true; if (u.cu) { u.crowd!.remove(u.cu); u.cu = null; } this.map.delete(u.id); }

  update(dt: number, now: number, stage: Stage, fr: THREE.Frustum) {
    this.t += dt; const R = now - this.delay; this.bars.begin();
    for (const u of this.map.values()) {
      // ตำแหน่ง
      const b = u.buf; let st = u.st; if (b.length) {
        let i = b.length - 1; while (i > 0 && b[i]!.t > R) i--; const A = b[i]!, B = b[i + 1];
        if (B && R >= A.t) { const k = (R - A.t) / (B.t - A.t); u.x = lerp(A.x, B.x, k); u.z = lerp(A.z, B.z, k); u.yaw = A.yaw + angDiff(B.yaw, A.yaw) * k; } else { u.x = A.x; u.z = A.z; u.yaw = A.yaw; }
        st = (B && R > A.t ? B : A).st; }
      const p = u.atk?.path; if (p && now < p.t1 + this.delay + 60) { const k = Math.max(0, Math.min(1, (now - p.t0) / Math.max(1, p.t1 - p.t0))); if (now >= p.t0) { u.x = lerp(p.x0, p.x1, k); u.z = lerp(p.z0, p.z1, k); } u.yaw = u.atk!.yaw; }
      const sp = b.length > 1 ? Math.hypot(b[b.length - 1]!.x - b[b.length - 2]!.x, b[b.length - 1]!.z - b[b.length - 2]!.z) / Math.max(0.05, (b[b.length - 1]!.t - b[b.length - 2]!.t) / 1000) : 0;
      u.y = stage.yAt(u.x, u.z); if (u.hopT > 0) { u.hopT -= dt; const k = 1 - Math.max(0, u.hopT) / 0.6; u.hop = u.hopH * 4 * k * (1 - k); } else u.hop = 0;
      if (u.stagT > 0) u.stagT -= dt; const c = u.cu;
      if (u.atk && now > u.atk.at + (u.atk.m.dur * 1000) / u.atk.sp) u.atk = null;
      if (c) {
        if (u.atk) c.time = Math.max(0, (now - u.atk.at) / 1000) * u.atk.sp;
        else if (st === ST.spawn && st === u.st && now - u.born < 1700) { if (c.clip !== 'spawn') c.play('spawn', { loop: false, restart: true }); }
        else if (u.stagT <= 0 && st !== ST.stagger) { if (st === ST.move || sp > 0.6) c.play('move', { speed: Math.max(0.55, Math.min(2, sp / Math.max(0.6, u.meta.walkSpeed * u.scale))), fade: 0.15 }); else c.play('idle', { fade: 0.2 }); }
        c.visible = st !== ST.hidden; c.x = u.x; c.y = u.y + u.hop; c.z = u.z; c.yaw = u.yaw;
        if (u.shake > 0) { u.shake = Math.max(0, u.shake - dt * 6); const q = u.shake * 0.07 * Math.min(1.4, u.h * 0.5); c.x += rnd(-q, q); c.z += rnd(-q, q); c.sx = 1 + u.shake * 0.07; c.sy = 1 - u.shake * 0.06; } else c.sx = c.sy = 1;
        if (u.af.length && Math.random() < dt * 9) this.fx.embers(u.x, u.y, u.z, 1, u.glow, u.r, 2.4, 0.8); if (u.own && Math.random() < dt * 3) this.fx.embers(u.x, u.y, u.z, 1, u.glow, u.r, 1.8, 0.7);
        if (u.has('burn', now) && Math.random() < dt * 12) this.fx.embers(u.x, u.mid - u.h * 0.2, u.z, 1, COL.dot, u.r * 0.7, 2.6, 0.6); if (u.has('bleed', now) && Math.random() < dt * 8) this.fx.ink(u.x, u.mid, u.z, 1, BLOOD, 1, 0.12); if (u.has('stun', now) && Math.random() < dt * 8) this.fx.star(u.x + rnd(-0.4, 0.4), u.y + u.h + 0.2, u.z + rnd(-0.4, 0.4), 0.26, COL.gold, 0.3); if (u.has('root', now) && Math.random() < dt * 8) this.fx.bolt(u.x + rnd(-0.7, 0.7), u.y, u.z + rnd(-0.7, 0.7), u.x, u.mid, u.z, COL.shade, 0.12, 0.25, 2);
      }
      u.st = st; if (c?.visible !== false) stage.blobs.put(u.x, u.y, u.z, u.r * 1.25 + 0.15, u.hop + (u.meta.hover ?? 0) * 0.5);
      // แถบเลือด
      u.lag = u.hp > u.lag ? u.hp : Math.max(u.hp, u.lag - dt * (this.t - u.hurtAt > 0.45 ? 0.7 : 0.05));
      if (u.boss || st === ST.hidden) continue; const el = u.def.tier > 0 || u.af.length > 0, mine = u.own === this.me && !!u.own, d = Math.hypot(u.x - this.fx.ear.x, u.z - this.fx.ear.z), show = u.own ? u.hp < 0.999 && mine : u.hp < 0.999 || el;
      if (show && d < 30) this.bars.put(u.x, u.y + u.hop + (u.meta.hover ?? 0) * 0.3 + u.h + 0.32, u.z, u.own ? 0.8 : el ? 1.9 : 1.05, u.hp, u.lag, Math.min(1, (30 - d) / 6), el && !u.own ? 1 : 0, u.own ? u.glow : u.has('mark', now) ? COL.gold : el ? ELITE : FOE);
    }
    // ร่างที่ล้มแล้ว
    for (let i = 0; i < this.bodies.length; i++) {
      const u = this.bodies[i]!, c = u.cu; if (!c) { this.bodies.splice(i--, 1); continue; } u.keep -= dt; const age = this.t - u.dead, lie = u.boss ? 3.2 : 1.5;
      c.x = u.x; c.z = u.z; c.y = u.y; if (u.keep > 0) { if (Math.random() < dt * 5) this.fx.embers(u.x, u.y + 0.1, u.z, 1, u.glow, u.r, 1.6, 1.2); continue; }
      if (age > lie || u.own) { const before = c.dissolve; c.dissolve = Math.min(1, c.dissolve + dt * (u.own ? 2.4 : 1.4)); if (before === 0 && !u.own) this.fx.perish(u.x, u.y, u.z, u.h * 0.7, u.glow, u.boss); if (c.dissolve >= 1) { u.gone = true; u.crowd!.remove(c); this.bodies.splice(i--, 1); } }
    }
    this.bars.end(); for (const l of this.crowds.values()) for (const c of l) c.update(dt, fr);
  }
}
const FOE = hex('#ff5a52', 0.95), ELITE = hex('#ff9a3a', 1), BLOOD = hex('#8a1420', 1); void P; void yawTo;
