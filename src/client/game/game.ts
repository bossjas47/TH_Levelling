/** ตัวเกมฝั่งผู้เล่น: รับเหตุการณ์จากเซิร์ฟเวอร์ ขยับทุกอย่างในฉาก และเชื่อมกับหน้าจอ */
import * as THREE from 'three';
import { type Spot, SPOTS } from '../../shared/city.ts';
import { type ActSlot, DODGE, DOMAIN } from '../../shared/data/classes.ts';
import { GATE_IDS, GATES } from '../../shared/data/gates.ts';
import { GOODS, type Good, RARITY } from '../../shared/data/items.ts';
import { AURAS, type Look } from '../../shared/data/look.ts';
import { type GateId, MOB_IDS, MOBS } from '../../shared/data/mobs.ts';
import { QUESTS, TITLES } from '../../shared/data/quests.ts';
import { carveTries, GRADES, type Order } from '../../shared/data/shadows.ts';
import { actOf, dailyDone, freshSkills, hitAt, questHave } from '../../shared/hero.ts';
import { D, type Down, type DuelLobby, type Hero, MV, type Peer, type SnapUnit, ST } from '../../shared/net.ts';
import { angDiff, clamp, lerp, yawTo } from '../../shared/rng.ts';
import type { Decal } from '../fx/decals.ts';
import { COL, DK, Fx, hex, rnd, WARN } from '../fx/fx.ts';
import { IMPACT } from '../fx/skills.ts';
import { SK } from '../fx/solids.ts';
import { loadKit } from '../gfx/avatar.ts';
import { guessTier, QUALITY, type Tier, View } from '../gfx/view.ts';
import { Actor } from './actor.ts';
import { Sound } from './audio.ts';
import { CamRig } from './camera.ts';
import { Input } from './input.ts';
import { type Foe, foeH, type Host, Me } from './me.ts';
import { type Login, Net, type NetState } from './net.ts';
import { DuelStage, GateStage, HubStage, type Stage } from './stage.ts';
import { loadMob, type Unit, Units } from './units.ts';

export type Msg<T extends Down['t']> = Extract<Down, { t: T }>;
/** ปุ่ม "ใช้" ตอนนี้ทำอะไรได้ */
export interface Act { key: string; text: string; sub?: string; hold?: number; icon?: string; go(): void }
export interface Corpse { id: number; of: number; k: string; x: number; z: number; lv: number; tier: 0 | 1 | 2; end: number; left: number; d: Decal; wait: number }
interface Seal { on: number[]; got: boolean[]; p: number; marks: Decal[] }
interface Field { k: string; x: number; z: number; r: number; end: number; own: number; next: number; d: Decal | null; foe: boolean }

/** สิ่งที่ตัวเกมเรียกใช้จากหน้าจอ */
export interface Screen {
  readonly modal: boolean;
  frame(real: number): void;
  load(on: boolean, title?: string, sub?: string, icon?: string): void;
  progress(f: number): void;
  toast(m: string, k?: string): void;
  big(o: { title: string; sub?: string; note?: string; rank?: string; color?: string; sec?: number }): void;
  loot(m: Msg<'loot'>): void;
  chat(id: number, m: string): void;
  deny(slot: string, why: string): void;
  hero(h: Partial<Hero>): void;
  peers(): void; gates(): void; duels(): void;
  net(s: NetState, why?: string, kind?: string): void;
  login(): void; create(): void; play(): void;
  open(win: string, arg?: string): void; close(): void;
  carve(c: Corpse, wide: boolean, done: (q: 0 | 1 | 2) => void, cancel: () => void): void;
  carveOff(): void;
  fall(on: boolean, free?: boolean): void; wipe(on: boolean): void;
  clear(m: Msg<'clear'>): void; count(n: number): void; duelEnd(m: Msg<'duelEnd'>): void;
  enh(m: Msg<'enh'>): void; forged(m: Msg<'forge'>): void;
  wheel: { open: boolean; feed(dx: number, dy: number): void };
}

/** เพื่อนคนหนึ่งในฉาก */
export class Mate {
  a: Actor | null = null; readonly buf: { t: number; x: number; z: number; yaw: number; mv: number }[] = [];
  hp = 1; seen = 0; tm = 1; down = false; /** ยังดึงขวัญได้ */ lift = true; x = 0; z = 0; private key = ''; private gone = false; private calls: ((a: Actor) => void)[] = [];
  constructor(readonly id: number, private g: Game) { this.dress(); }
  dress() {
    const p = this.g.peer(this.id); if (!p) return; if (p.cls === this.key) { this.a?.dress(p.look); return; } this.key = p.cls;
    loadKit(p.cls).then((kit) => { if (this.gone || this.key !== p.cls) return; this.a?.dispose(); const a = new Actor(this.id, kit, p.look, this.g.fx, this.g.world, { outline: this.g.view.q.outline, face: 256 }); a.combat = this.g.zone?.k !== 'hub'; this.a = a; a.x = this.x; a.z = this.z; a.down = this.down; for (const f of this.calls) f(a); this.calls = []; }).catch(() => {});
  }
  with(f: (a: Actor) => void) { if (this.a) f(this.a); else this.calls.push(f); }
  snap(t: number, s: SnapUnit) { const l = this.buf[this.buf.length - 1]; if (l && t <= l.t) return; if (l && Math.hypot(s.x - l.x, s.z - l.z) > 9) this.buf.length = 0; this.buf.push({ t, x: s.x, z: s.z, yaw: s.yaw, mv: s.st }); if (this.buf.length > 8) this.buf.shift(); this.hp = s.hp; this.seen = performance.now(); }
  update(dt: number, R: number) {
    const b = this.buf, a = this.a; if (!b.length) return; let i = b.length - 1; while (i > 0 && b[i]!.t > R) i--; const A = b[i]!, B = b[i + 1]; let yaw = A.yaw, mv = A.mv, x = A.x, z = A.z, v = 0;
    if (B && R >= A.t) { const k = (R - A.t) / (B.t - A.t); x = lerp(A.x, B.x, k); z = lerp(A.z, B.z, k); yaw = A.yaw + angDiff(B.yaw, A.yaw) * k; mv = B.mv; v = (Math.hypot(B.x - A.x, B.z - A.z) * 1000) / (B.t - A.t); }
    this.x = x; this.z = z; if (!a) return; a.x = x; a.z = z; a.y = this.g.stage!.yAt(x, z); if (!a.act && a.rollT <= 0) a.yaw += angDiff(yaw, a.yaw) * Math.min(1, dt * 14); a.mv = mv; a.speed += (v - a.speed) * Math.min(1, dt * 10); a.hp = this.hp;
    const e = this.g.view.cam.position, far = (e.x - x) ** 2 + (e.z - z) ** 2; a.av.group.visible = far < 130 * 130; if (a.av.group.visible) a.update(dt, far < 45 * 45);
  }
  drop() { this.gone = true; this.a?.dispose(); this.a = null; }
}

export interface Opts { tier: Tier | 'auto'; all: number; sfx: number; mus: number; sens: number; invert: boolean; shake: number; theatre: boolean; dist: number; numbers: boolean; /** วาดเกินรีเฟรชของจอได้ */ free: boolean; /** ไม่ลดความละเอียดเอง */ sharp: boolean }
export const DEFAULTS: Opts = { tier: 'auto', all: 0.8, sfx: 0.9, mus: 0.55, sens: 1, invert: false, shake: 1, theatre: true, dist: 6, numbers: true, free: false, sharp: false };

export class Game implements Host {
  readonly view: View; readonly net = new Net(); readonly sound = new Sound(); readonly input: Input; readonly fx: Fx; readonly units: Units; readonly cam: CamRig;
  /** ทุกตัวที่ย้ายตามผู้เล่นไปทุกฉาก */ readonly world = new THREE.Group();
  stage!: Stage; me: Me | null = null; ui!: Screen; opts: Opts;
  id = 0; hero: Hero | null = null; peers: Peer[] = []; readonly mates = new Map<number, Mate>();
  zone: Msg<'zone'> | null = null; gates: Msg<'gates'>['l'] = []; duels: DuelLobby[] = [];
  boss: Unit | null = null; phase = 1; seal: Seal | null = null; readonly corpses = new Map<number, Corpse>(); readonly opened = new Set<number>();
  act: Act | null = null; hold = 0; busyLoad = true; cleared: Msg<'clear'> | null = null; free = false; fell = 0; order: Order = 'follow'; frozen = false;
  /** ฉากนอกเกม: หน้าแรก / ห้องแต่งตัว */ show: { update(real: number): void; scene: THREE.Scene } | null = null;
  startAt = 0; private fields = new Map<number, Field>(); private last = 0; private scanAt = 0; private loadN = 0; private hurt = 0; private flash = new THREE.Vector4(1, 1, 1, 0); private carving: Corpse | null = null; private word = new Map<string, number>(); private rush = 0; private meCls = ''; private hostile = false;

  constructor(canvas: HTMLCanvasElement, opts: Opts) {
    this.opts = opts; this.view = new View(canvas, QUALITY[opts.tier === 'auto' ? guessTier() : opts.tier]); this.input = new Input(canvas); this.cam = new CamRig(this.view.cam);
    this.fx = new Fx(this.view.q.parts); this.units = new Units(this.fx); this.world.add(this.fx.group, this.units.group); this.units.outline = this.view.q.outline;
    this.fx.sound = (id, x, z, v) => this.sound.play(id, x, z, v); this.fx.ground = (x, z) => this.stage?.yAt(x, z) ?? 0;
    this.units.aura = (pid) => this.peer(pid)?.look.aura ?? 0; this.units.onBoss = (u) => { this.boss = u; };
    this.net.onMsg = (m) => this.msg(m); this.net.onSnap = (t, l) => this.snap(t, l); this.net.onState = (s, why) => this.ui.net(s, why);
    this.apply(opts); addEventListener('resize', () => this.view.moved());
  }
  apply(o: Opts) {
    const t = o.tier === 'auto' ? guessTier() : o.tier; if (t !== this.view.q.tier) { this.view.quality(QUALITY[t]); this.units.outline = this.view.q.outline; if (this.stage) this.stage.enter(this.view); }
    this.opts = o; this.view.pace.auto = !o.sharp; Object.assign(this.sound.vol, { all: o.all, sfx: o.sfx, mus: o.mus }); this.sound.levels(); this.cam.sens = o.sens; this.cam.invert = o.invert ? -1 : 1; this.cam.dist = o.dist; this.fx.shakeOn = o.shake; this.fx.theatreOn = o.theatre; this.fx.nums.mesh.visible = o.numbers;
  }
  peer(id: number) { return this.peers.find((p) => p.id === id); }
  actor(id: number): Actor | null { return id === this.id ? this.me?.av ?? null : this.mates.get(id)?.a ?? null; }
  name(id: number) { return this.peer(id)?.name ?? '?'; }
  glow(id: number) { return hex(AURAS[this.peer(id)?.look.aura ?? 0]!.hex, 1.45); }
  get hub() { return this.zone?.k === 'hub'; }
  /** กำลังนั่งดูประลอง ไม่ได้ลงสนาม */ get watching() { return this.zone?.k === 'duel' && !!this.zone.watch; }
  /** ใช้กล้องคนดู: มานั่งดู หรือล้มในลานประลองจนไม่มีใครดึงขึ้นได้แล้ว */ get seated() { return this.watching || (this.out > 0 && performance.now() > this.out); } private out = 0; private sat = false;
  /** คนที่กล้องผู้ชมตามอยู่ (0 = ดูทั้งลาน) */ eye = 0; /** จุดที่กล้องผู้ชมสนใจ */ readonly seat = { x: 0, y: 0, z: 0, yaw: 0, d: 14, t: 0 }; /** ยกที่แต่ละฝั่งชนะ */ readonly score = new Map<number, number>();
  /** ผู้เล่นคนนี้อยู่ฝั่งตรงข้ามในลานประลองไหม */
  foeOf(id: number) { const m = this.hostile && !this.watching && id !== this.id ? this.mates.get(id) : null; return !!m && m.tm > 0 && m.tm !== this.me?.team; }
  rivals(): Actor[] { if (!this.hostile || this.watching) return []; const t = this.me!.team, o: Actor[] = []; for (const m of this.mates.values()) if (m.a && m.tm > 0 && m.tm !== t) o.push(m.a); return o; }
  deny(slot: string, why: string) { this.sound.play('deny', undefined, undefined, 0.7); this.ui.deny(slot, why); }
  login(l: Login) { this.net.connect(l); }

  // ================================================================ วงรอบ
  /** ไม่มีเพดานเฟรมเรต: ปกติวาดทุกครั้งที่จอรีเฟรช (60 ถึง 240 Hz ตามจอ) โหมดไม่จำกัดวาดต่อทันทีที่การ์ดจอว่าง */
  run() {
    this.last = this.beat = performance.now(); this.chan.port1.onmessage = () => this.spin();
    const vsync = (T: number) => { requestAnimationFrame(vsync); this.view.pace.vsync((T - this.beat) / 1000); this.beat = T; if (!this.loose) this.frame(T); else if (!this.spinning) { this.spinning = true; this.spin(); } }; requestAnimationFrame(vsync);
  }
  private beat = 0; private chan = new MessageChannel(); private spinning = false; private get loose() { return this.opts.free && !this.busyLoad && !document.hidden; }
  private spin() { if (!this.loose) { this.spinning = false; return; } const t = performance.now(); if (t - this.last >= 1 && this.view.ready()) { this.frame(t); this.view.mark(); } this.chan.port2.postMessage(0); }
  private frame(T: number) {
    const real = clamp((T - this.last) / 1000, 0.001, 0.1); this.last = T;
    if (!this.show && (this.busyLoad || !this.me)) this.view.pace.fresh(); else if (this.view.pace.frame(real)) this.view.resize(); // เปลี่ยนขนาดผืนภาพจะล้างจอ ต้องทำก่อนวาด
    this.net.tick(); this.input.poll(real);
    if (this.show) { this.show.update(real); this.view.draw(this.show.scene, real); }
    else if (this.me && !this.busyLoad) this.play(real);
    this.ui.frame(real);
  }
  private play(real: number) {
    const me = this.me!, S = this.stage, fx = this.fx, v = this.view, now = this.net.now(), av = me.av, [lx, ly, wh] = this.input.look();
    if (this.ui.wheel.open) this.ui.wheel.feed(lx, ly); else this.cam.look(lx, ly); if (wh && !this.ui.wheel.open) { this.opts.dist = this.cam.dist = clamp(this.cam.dist + wh * 0.4, 3.2, 9.5); }
    let vis = real; if (fx.stop > 0) { fx.stop -= real; vis = real * 0.04; } const soft = me.slowmo > 0 ? real * 0.35 : vis;
    if (this.input.enabled) this.keys(me, real);
    const W = this.seated ? this.watch(real) : null, at = W ? this.seat : me; me.frozen = this.frozen || !!W; if (this.sat !== !!W) { this.sat = !!W; if (!W) { this.cam.hold = null; this.cam.snap(me.yaw); this.eye = 0; } else if (!this.watching) { this.cam.pitch = 0.5; this.seat.x = me.x; this.seat.z = me.z; for (const m of this.mates.values()) if (m.tm === me.team && !m.down) this.seatTo(m.id); } } if (this.hub) { const d = DUMMY(); me.combat = !!d && Math.hypot(d.x - me.x, d.z - me.z) < 8.5; av.combat = me.combat; }
    me.update(vis, real); av.update(vis); S.blobs.begin(); if (!av.has('veil')) S.blobs.put(me.x, me.y, me.z, 0.5, av.hop);
    const R = now - this.units.delay; for (const m of this.mates.values()) { if (this.heard - m.seen > 1600) { m.drop(); this.mates.delete(m.id); continue; } m.update(real, R); if (m.a?.av.group.visible && !m.a.has('veil')) S.blobs.put(m.x, m.a.y, m.z, 0.5, m.a.hop); }
    this.units.update(vis, now, S, v.fr); this.marks(now, real); fx.ear.x = at.x; fx.ear.z = at.z; fx.update(soft, real, now);
    const L = me.lock, B = this.boss, big = B && !B.dead && Math.hypot(B.x - me.x, B.z - me.z) < 30 ? clamp((B.h - 2.2) / 5, 0, 1) : 0, fast = me.mv === MV.sprint ? 1 : 0; this.rush += ((me.slowmo > 0 ? 0.9 : fast && !this.hub ? 0.35 : 0) - this.rush) * Math.min(1, real * 8);
    if (W) this.cam.update(real, this.seat, S, fx, W); else this.cam.update(real, { x: me.x, y: me.y + av.hop * 0.4, z: me.z, yaw: me.yaw }, S, fx, { lock: L ? { x: L.x, y: L.y, z: L.z, h: foeH(L) } : null, big, run: me.mv === MV.run || me.mv === MV.sprint, follow: true, fast });
    v.aim(); S.update(real, v.cam, v.fr, me); S.blobs.end();
    const e = this.sound.ear; e.x = at.x; e.z = at.z; e.yaw = this.cam.yaw;
    const u = v.post.u; this.hurt = Math.max(0, this.hurt - real * 2.4); u.uHurt!.value = Math.min(1, this.hurt); const low = W ? 0 : av.down ? 1 : me.hp / me.mx < 0.3 ? 1 - me.hp / me.mx / 0.3 : 0; u.uLow!.value += ((this.hub ? 0 : low) - u.uLow!.value) * Math.min(1, real * 4); u.uRush!.value = this.rush;
    if (this.flash.w > 0) this.flash.w = Math.max(0, this.flash.w - real * 3); (u.uFlash!.value as THREE.Vector4).copy(this.flash);
    if ((this.scanAt -= real) <= 0) { this.scanAt = 0.1; this.scan(me, now); this.music(me); }
    v.draw(S.scene, soft);
  }
  /** กล้องผู้ชมประลอง: มองทั้งลาน หรือตามใครสักคนโดยหันหาคู่ต่อสู้ให้เอง */
  private watch(real: number) {
    const q = this.seat, i = this.input, all = [...this.mates.values()].filter((m) => m.tm > 0), up = all.filter((m) => !m.down);
    if (i.take('atk') || i.take('lock') || i.take('next')) this.seatGo(1); else if (i.take('dodge')) this.seatGo(-1);
    let M = this.eye ? this.mates.get(this.eye) : undefined; q.t = M?.down ? q.t + real : 0; if (this.eye && (!M || q.t > 2.4)) { this.eye = 0; M = undefined; this.cam.pitch = 0.5; }
    if (M) {
      let n: Mate | null = null, b = 1e9; for (const m of up) if (m.tm !== M.tm) { const d = Math.hypot(m.x - M.x, m.z - M.z); if (d < b) { b = d; n = m; } }
      q.x = M.x; q.z = M.z; q.y = M.a?.y ?? 0; q.yaw = M.a?.yaw ?? 0; this.cam.hold = { dist: this.cam.dist + 1.2, side: 0.3 }; return { lock: n ? { x: n.x, y: 0, z: n.z, h: 1.8 } : null, calm: true };
    }
    const l = up.length ? up : all, k = 1 - Math.exp(-real * 2); let x = 0, z = 0, r = 0; for (const m of l) { x += m.x / l.length; z += m.z / l.length; } for (const m of l) r = Math.max(r, Math.hypot(m.x - x, m.z - z));
    q.x += (x - q.x) * k; q.z += (z - q.z) * k; q.y = 0; q.d += (r - q.d) * k; this.cam.hold = { dist: clamp((5.6 + q.d * 1.3) * (this.cam.dist / 6), 6, 24), side: 0, up: 1 }; return { lock: null, calm: true, drift: 0.07 };
  }
  /** เปลี่ยนคนที่ดู: ทั้งลาน → คนแรก → … */
  seatGo(d: number) { const ids = [0, ...[...this.mates.values()].filter((m) => m.tm > 0).map((m) => m.id).sort((a, b) => a - b)]; this.seatTo(ids[(ids.indexOf(this.eye) + d + ids.length) % ids.length] ?? 0); }
  seatTo(id: number) { this.eye = id; this.seat.t = 0; this.cam.pitch = id ? 0.3 : 0.5; this.sound.play('lock'); }
  /** ฉายแสงขาววาบ */
  private blink(c: THREE.Color | number, a: number) { const k = new THREE.Color(c as number); this.flash.set(k.r, k.g, k.b, a); }
  private music(me: Me) {
    const z = this.zone!, o = this.seated ? this.seat : me; let near = this.seated ? 2 : 0; if (z.k !== 'hub') for (const f of me.foes) if (Math.hypot(f.x - o.x, f.z - o.z) < 22) near++;
    this.sound.heat = Math.min(1, near / 5); this.sound.music(z.k === 'hub' ? 'hub' : z.k === 'duel' ? 'duel' : this.boss && !this.boss.dead ? 'boss' : 'gate', z.g ? GATE_IDS.indexOf(z.g) : 0);
  }

  // ================================================================ ปุ่ม
  private keys(me: Me, real: number) {
    const i = this.input, A = this.act; if (me.av.down) { this.hold = 0; return; }
    if (i.take('swap', 300)) this.swap(me); if (i.take('domain', 300)) this.domain(me); if (i.take('hp')) this.potion('hp'); if (i.take('mp')) this.potion('mp'); if (!this.watching && i.take('next')) this.next(me);
    if (this.carving && (i.held('dodge') || av(me).down)) this.stopCarve();
    if (this.carving) { this.hold = 0; return; }
    if (A?.hold) { if (i.held('use')) { this.hold += real; if (this.hold >= A.hold) { this.hold = 0; i.lift('use'); A.go(); } } else this.hold = 0; } else { this.hold = 0; if (A && i.take('use', 350)) A.go(); }
  }
  private next(me: Me) { const l = me.foes.filter((f) => Math.hypot(f.x - me.x, f.z - me.z) < 32).sort((a, b) => Math.hypot(a.x - me.x, a.z - me.z) - Math.hypot(b.x - me.x, b.z - me.z)); if (!l.length) return; const i = me.lock ? l.indexOf(me.lock) : -1; me.lock = l[(i + 1) % l.length]!; this.sound.play('lock'); }
  potion(g: 'hp' | 'mp' | 'full') {
    const me = this.me!, h = this.hero!; if (this.zone?.k !== 'gate') return this.deny(g, 'ใช้ได้ในเกตเท่านั้น'); if (me.cd('pot') > 0) return this.deny(g, 'รอสักครู่'); if (!h.goods[g]) return this.deny(g, `ไม่มี${GOODS[g].name}`);
    if (g === 'hp' && me.hp >= me.mx) return this.deny(g, 'เลือดเต็มแล้ว'); if (g === 'mp' && me.mp >= me.mm) return this.deny(g, 'มานาเต็มแล้ว'); if (me.av.down) return; me.setCd('pot', 2.5); this.net.send({ t: 'use', g });
  }
  ghosts() { const o: Unit[] = []; for (const u of this.units.map.values()) if (u.own === this.id && u.alive && u.st !== ST.hidden) o.push(u); return o; }
  private swap(me: Me) {
    if (this.hub || me.av.down) return; if (me.cd('swap') > 0) return this.deny('swap', 'ยังไม่พร้อม'); const l = this.ghosts(); if (!l.length) return this.deny('swap', 'ไม่มีเงาให้สลับ');
    const t = me.target, w = this.input.mx || this.input.my ? this.cam.dir(this.input.mx, this.input.my) : this.cam.yaw; let best = l[0]!, bs = 1e9;
    for (const u of l) { const s = t ? Math.hypot(u.x - t.x, u.z - t.z) : Math.abs(angDiff(yawTo(u.x - me.x, u.z - me.z), w)) * 6 - Math.hypot(u.x - me.x, u.z - me.z) * 0.4; if (s < bs) { bs = s; best = u; } }
    me.stop(); me.setCd('swap', 7.5); this.net.send({ t: 'swap', id: best.id });
  }
  private domain(me: Me) { if (this.hub || me.av.down) return; const why = this.hero!.level < 50 ? 'ปลดล็อกที่เลเวล 50' : me.cd('domain') > 0 ? 'ยังไม่พร้อม' : me.mp < DOMAIN.mp ? 'มานาไม่พอ' : ''; if (why) return this.deny('domain', why); me.setCd('domain', DOMAIN.cd); me.mp -= DOMAIN.mp; this.net.send({ t: 'domain' }); me.av.gesture('command', 0.8); }
  command(o: Order) {
    const me = this.me!; if (this.hub) return; this.order = o; const t = me.target, w = this.cam.yaw, e = this.stage.col.slide(me.x, me.z, w, 9, 0.4), p: [number, number] = t ? [t.x, t.z] : [e.x, e.z];
    this.net.send({ t: 'order', o, tg: t && 'def' in t ? t.id : undefined, p: o === 'hold' ? p : undefined }); if (!me.doing) me.av.gesture('command', 0.7); this.sound.play('click');
  }

  // ================================================================ สิ่งที่กดใช้ได้ใกล้ตัว
  private scan(me: Me, now: number) {
    const x = me.x, z = me.z, d = (o: { x: number; z: number }) => Math.hypot(o.x - x, o.z - z); let A: Act | null = null, best = 1e9; const add = (dist: number, max: number, pri: number, f: () => Act) => { if (dist > max) return; const s = dist - pri; if (s < best) { best = s; A = f(); } };
    if (!me.av.down && !this.carving) {
      if (this.watching) add(0, 1, 0, () => ({ key: 'seat', text: 'เลิกดู', sub: 'กดค้างไว้', hold: 0.8, icon: 'door', go: () => this.net.send({ t: 'leave' }) }));
      else if (this.hub) for (const s of SPOTS) { const a = SPOT_ACT[s.act]; if (a) add(d(s), s.r, 0, () => a(this, s)); }
      else {
        const G = this.stage, us = me.team;
        for (const m of this.mates.values()) if (m.down && m.lift && m.tm === us) add(d(m), 3.4, 20, () => ({ key: `lift${m.id}`, text: `ดึงขวัญ ${this.name(m.id)}`, sub: 'กดค้างไว้', hold: 1.1, icon: 'thread', go: () => this.net.send({ t: 'lift', id: m.id }) }));
        if (G instanceof GateStage) {
          for (const c of this.corpses.values()) if (c.left > 0 && c.end > now + 300) add(d(c), 4.4, c.tier * 2 + 4, () => ({ key: `c${c.id}`, text: `ฉลุเงา ${MOBS[c.k]!.name}`, sub: c.tier ? `เลเวล ${c.lv}${carveTries(c.tier) > 1 ? ` · เหลือ ${c.left} ครั้ง` : ''}` : `เลเวล ${c.lv}`, icon: 'chisel', go: () => this.carve(c) }));
          G.dun.chests.forEach((c, i) => { if (!this.opened.has(i) && G.state[c.room] === 2) add(d(c), 3.3, 3, () => ({ key: `h${i}`, text: 'เปิดหีบ', icon: 'box', go: () => this.net.send({ t: 'chest', i }) })); });
          const s = G.dun.shrine; if (me.cd('rest') <= 0) add(d(s), 3.6, 0, () => ({ key: 'rest', text: 'พักที่โคมไฟ', sub: 'ฟื้นเต็มทั้งทีม และเป็นจุดเริ่มใหม่', icon: 'sun', go: () => { me.setCd('rest', 6); this.net.send({ t: 'rest' }); } }));
          if (G.exitOn) add(Math.hypot(G.exit.position.x - x, G.exit.position.z - z), 3.2, 1, () => ({ key: 'exit', text: 'กลับพระนคร', icon: 'door', go: () => this.net.send({ t: 'leave' }) }));
        }
      }
    }
    const a = A as Act | null; if (a?.key !== this.act?.key) this.hold = 0; this.act = a;
  }
  private carve(c: Corpse) {
    const me = this.me!; if (me.doing || me.busy) return; this.carving = c; me.busy = true; me.av.yaw = yawTo(c.x - me.x, c.z - me.z); me.av.gesture('carve', 9); this.sound.play('open'); this.cam.hold = { dist: 4, pitch: 0.34 };
    this.ui.carve(c, me.d.perks.has('wideCarve'), (q) => { this.net.send({ t: 'carve', id: c.id, q }); c.wait = performance.now(); this.sound.play('carvetick'); this.endCarve(); }, () => this.stopCarve());
  }
  stopCarve() { if (!this.carving) return; this.ui.carveOff(); this.endCarve(); }
  private endCarve() { this.carving = null; const me = this.me!; me.busy = false; me.av.emoteT = 0; this.cam.hold = null; }

  // ================================================================ ของบนพื้น: ศพ วงพื้น กลไก
  private marks(now: number, real: number) {
    for (const c of this.corpses.values()) if (now > c.end) this.dropCorpse(c, false); else { c.d.a = c.left > 0 ? 0.75 + 0.2 * Math.sin(now / 260) : 0; }
    for (const [i, f] of this.fields) {
      if (now > f.end) { this.fields.delete(i); if (f.d) f.d.on = false; continue; } f.next -= real; if (f.next > 0) continue; const a = rnd(0, 6.28), r = Math.sqrt(Math.random()) * f.r * 0.9, x = f.x + Math.sin(a) * r, z = f.z + Math.cos(a) * r, y = this.fx.ground(x, z), c = f.foe ? WARN : this.glow(f.own);
      if (f.k === 'fire') { f.next = 0.045; this.fx.embers(x, y, z, 1, f.foe ? WARN : FIRE, 0.3, 2.6, 0.7); }
      else if (f.k === 'arrows') { f.next = 0.05; this.fx.shots.add({ k: SK.arrow, x: x + 1.2, y: y + 8, z, dx: -0.15, dy: -0.99, dz: 0, speed: 34, max: 8, w: 0.07, len: 1.1, color: c, trail: 0.2, end: () => { this.fx.spark(x, y + 0.1, z, 3, c, 4, { up: 4 }); this.fx.puff(x, z, 1, 1, 0.25); } }); this.fx.sound('hitarrow', x, z, 0.25); }
      else if (f.k === 'mend') { f.next = 0.12; this.fx.embers(x, y, z, 1, COL.green, 0.2, 1.5, 1); } else { f.next = 0.16; this.fx.ink(x, y + 0.1, z, 1, c, 0.6, 0.3); }
    }
  }
  private dropCorpse(c: Corpse, done: boolean) { this.corpses.delete(c.id); c.d.on = false; this.units.release(c.of); if (this.carving === c && !done) this.stopCarve(); }
  private setSeal(m: Msg<'seal'> | null) {
    const G = this.stage; for (const d of this.seal?.marks ?? []) d.on = false; const old = this.seal; this.seal = null; if (!m || m.end || !(G instanceof GateStage)) return;
    if (!old) { this.ui.big({ title: GATES[this.zone!.g!].seal.name, sub: GATES[this.zone!.g!].seal.hint, sec: 3 }); this.sound.play('seal'); this.command('seal'); }
    this.seal = { on: m.on, got: m.got, p: m.p, marks: m.on.map((i, k) => { const s = G.dun.seals[i]!, d = this.fx.mark(DK.seal, s.x, s.z, 2.6, m.got[k] ? COL.green : COL.amber); d.p = m.got[k] ? 1 : 0; return d; }) };
    if (old && m.got.filter(Boolean).length > old.got.filter(Boolean).length) this.sound.play('ready');
  }

  // ================================================================ เปลี่ยนฉาก
  private async enter(m: Msg<'zone'>) {
    const n = ++this.loadN, same = this.zone?.id === m.id && m.k === 'gate' && this.stage instanceof GateStage, old = this.stage, g = m.g ? GATES[m.g] : null; this.zone = m; this.busyLoad = true; this.view.screen(); this.input.reset(); this.stopCarve(); this.ui.close();
    this.ui.load(true, g ? `เกต ${g.id} · ${g.name}` : m.k === 'duel' ? 'ลานประลอง' : 'พระนคร', g?.intro ?? (m.k === 'duel' ? 'วัดกันที่ฝีมือ ค่าสถานะของทุกคนถูกปรับให้เท่ากัน' : ''), g ? this.gateIcon(g.id) : m.k === 'duel' ? 'duel' : 'crown');
    for (const x of this.mates.values()) x.drop(); this.mates.clear(); this.units.clear(); this.fx.clear(); this.corpses.clear(); this.fields.clear(); this.seal = null; this.boss = null; this.act = null; this.frozen = false; this.fell = this.out = 0; this.sat = false; this.hostile = m.k === 'duel'; this.ui.fall(false); this.ui.wipe(false); if (!same) { this.opened.clear(); this.cleared = null; }
    try {
      const h = this.hero!, kinds = new Set<string>(); if (g) { for (const [k] of g.mobs) kinds.add(k); for (const k of g.elites) kinds.add(k); kinds.add(g.boss); }
      if (m.k !== 'hub') for (const s of h.army) if (h.team.includes(s.u)) kinds.add(s.k);
      const [S] = await Promise.all([same ? old : m.k === 'hub' ? HubStage.load((f) => this.ui.progress(f)) : m.k === 'gate' ? GateStage.load(m.g!, m.seed) : DuelStage.load(!!m.watch), this.body(), ...[...kinds].map((k) => loadMob(k).catch(() => null))]);
      if (n !== this.loadN) { if (S.kind !== 'hub' && S !== this.stage) S.dispose(); return; }
      this.show = null; this.stage = S; if (old && old !== S && old.kind !== 'hub') old.dispose(); S.scene.add(this.world); S.enter(this.view);
      if (S instanceof GateStage) m.rooms?.forEach((s, i) => S.room(i, s)); const me = this.me!; me.clear(); me.av.stopAct(); me.av.down = false; me.av.buffs.clear(); me.place(m.x, m.z, m.y); me.team = m.k === 'duel' ? this.side(this.id) : 1; me.combat = me.av.combat = m.k !== 'hub'; if (m.k === 'duel' && m.watch) me.combat = me.av.combat = false;
      this.cam.hold = null; this.cam.snap(m.y); this.eye = 0; Object.assign(this.seat, { x: 0, z: 0, d: 14, t: 0 }); if (this.watching) this.cam.pitch = 0.5; this.score.clear(); for (const [s, w] of m.wins ?? []) this.score.set(s, w); this.startAt = this.net.now() - m.tm; this.frozen = m.k === 'duel' && !m.watch; this.cam.update(0.016, { x: me.x, y: me.y, z: me.z, yaw: me.yaw }, S, this.fx, {}); this.view.aim(); me.av.update(0.01);
      await this.view.gl.compileAsync(S.scene, this.view.cam).catch(() => {}); if (n !== this.loadN) return;
      this.busyLoad = false; this.net.send({ t: 'ready' }); this.ui.play(); setTimeout(() => { if (n === this.loadN) { this.ui.load(false); if (g) { this.sound.play('portal'); this.ui.big({ title: g.name, sub: `${g.sub} · เลเวล ${m.lv}${m.frenzy ? ' · คลั่ง' : ''}`, rank: g.id, color: g.color, sec: 2.6 }); } } }, 260);
    } catch (e) { console.error(e); this.ui.load(true, 'โหลดฉากไม่สำเร็จ', 'ลองรีเฟรชหน้านี้อีกครั้ง', 'skull'); }
  }
  private gateIcon(g: GateId) { return ({ E: 'fire', D: 'train', C: 'crystal', B: 'moon', A: 'lotus', S: 'void' } as const)[g]; }
  private side(id: number) { const l = this.zone?.duel; if (!l) return 1; const s = l.sides.find(([i]) => i === id)?.[1] ?? 0; return s && l.mode === 'ffa' ? id : s; }
  /** สร้างร่างของเรา (หรือเปลี่ยนเมื่อเปลี่ยนอาชีพ) */
  async body() {
    const h = this.hero!; if (this.meCls === h.cls && this.me) { this.me.av.dress(h.look); this.me.setHero(h); return; } this.meCls = h.cls; const kit = await loadKit(h.cls); if (this.meCls !== h.cls) return;
    const old = this.me, a = new Actor(0, kit, h.look, this.fx, this.world, { outline: this.view.q.outline, face: 512 }); const me = new Me(a, this); me.setHero(h);
    if (old) { a.x = old.x; a.y = old.y; a.z = old.z; a.yaw = old.yaw; a.combat = old.av.combat; me.team = old.team; me.combat = old.combat; me.hp = old.hp; me.mx = old.mx; me.mp = old.mp; me.mm = old.mm; old.av.dispose(); } this.me = me;
  }

  // ================================================================ ข้อความจากเซิร์ฟเวอร์
  /** เวลาที่ได้รับภาพสนามล่าสุด */ private heard = 0;
  private snap(t: number, l: SnapUnit[]) {
    if (this.busyLoad) return; this.heard = performance.now();
    for (const s of l) { if (s.id === this.id) continue; if (s.id < 17) { let m = this.mates.get(s.id); if (!m) { if (!this.peer(s.id)) continue; m = new Mate(s.id, this); m.tm = this.hostile ? this.side(s.id) : 1; m.down = s.st === MV.down; m.x = s.x; m.z = s.z; this.mates.set(s.id, m); } m.snap(t, s); } else this.units.snap(t, s); }
  }
  /** กันคำซ้ำถี่เกินไป */
  private once(k: string, ms: number) { const t = performance.now(); if (t - (this.word.get(k) ?? -1e9) < ms) return false; this.word.set(k, t); return true; }
  private damage(l: Msg<'d'>['l']) {
    const me = this.me!, fx = this.fx, cls = this.hero!.cls;
    for (const [id, n, f, src] of l) {
      const u = this.units.get(id), S = this.units.get(src);
      if (u) {
        const mine = src === this.id, y = u.y + u.hop + (u.meta.hover ?? 0) * 0.6 + u.h * rnd(0.55, 0.85), X = u.x + rnd(-0.3, 0.3) * u.r, Z = u.z + rnd(-0.3, 0.3) * u.r, w = yawTo(u.x - (mine ? me.x : (S ?? this.actor(src))?.x ?? u.x), u.z - (mine ? me.z : (S ?? this.actor(src))?.z ?? u.z));
        if (f & D.heal) { if (n > 0 && this.once(`h${id}`, 500)) fx.heal(u.x, u.y, u.z, undefined, 4); continue; } if (f & D.immune) { if (this.once(`i${id}`, 700)) { fx.word('อมตะ', u.x, y + 0.4, u.z, COL.amber, 1); this.sound.play('guard', u.x, u.z, 0.6); } continue; }
        if (mine || this.seated || (u.tm !== me.team && (u.x - me.x) ** 2 + (u.z - me.z) ** 2 < 170)) fx.number(n, X, y, Z, f & D.dot ? 'dot' : mine ? (f & D.crit ? 'crit' : 'mine') : S ? 'shade' : 'other', id); if (f & D.weak && mine && this.once(`w${id}`, 1500)) fx.word('จุดอ่อน', u.x, y + 0.7, u.z, COL.gold, 0.9);
        if (mine) { if (f & D.crit) { fx.star(X, y, Z, 1.1, COL.crit); this.sound.play('crit', u.x, u.z, 0.6); } } else if (!(f & D.dot)) { this.units.strike(u, w, 0.15); if (this.once(`f${id}`, 90)) { const a = this.actor(src), c = a?.glow ?? S?.glow ?? COL.white; fx.impact(X, y, Z, w, c, { kind: a ? IMPACT[a.cls] : 'cut', pow: 0.12, glow: u.glow }); } }
        continue;
      }
      const a = this.actor(id); if (!a) continue; const y = a.y + a.hop + 1.6;
      if (f & D.heal) { if (n >= me.mx * 0.01 || src === this.id) { if (!this.foeOf(id)) fx.number(n, a.x, y + 0.3, a.z, 'heal', id); if (this.once(`h${id}`, 300)) fx.heal(a.x, a.y, a.z, undefined, 6); } continue; }
      if (id !== this.id) { if (f & (D.dodge | D.immune)) { if (src === this.id && this.once(`x${id}`, 400)) fx.word(f & D.dodge ? 'หลบ!' : 'อมตะ', a.x, y + 0.4, a.z, COL.white, 0.7); continue; } const wall = f & D.block ? 'กันไว้' : f & D.shield && n <= 0 ? 'ติดเกราะ' : ''; if (wall) { if (this.once(`w${id}`, 260)) { fx.shield(a.x, a.y, a.z, f & D.block ? a.glow : COL.blue); this.sound.play('guard', a.x, a.z, src === this.id ? 0.7 : 0.35); if (src === this.id) fx.word(wall, a.x, y + 0.35, a.z, COL.white, 0.75); } continue; } a.hurt(false); if (src === this.id) { fx.number(n, a.x, y, a.z, f & D.crit ? 'crit' : 'mine'); if (!(f & D.dot)) this.sound.play(`hit${IMPACT[cls] === 'arrow' ? 'arrow' : IMPACT[cls]}`, a.x, a.z, 0.4); } continue; }
      if (f & D.perfect && f & D.dodge) { me.perfect(); fx.word('หลบสมบูรณ์', a.x, y + 0.5, a.z, COL.gold, 1.1); continue; } if (f & D.dodge) { if (this.once('dg', 250)) fx.word('หลบ!', a.x, y + 0.4, a.z, COL.white, 0.85); continue; } if (f & D.immune) { if (this.once('im', 600)) fx.word('อมตะ', a.x, y + 0.4, a.z, COL.amber, 0.9); continue; }
      if (f & D.block) { fx.word('กันได้!', a.x, y + 0.4, a.z, COL.gold, 1); fx.shield(a.x, a.y, a.z, a.glow); this.sound.play('guard', a.x, a.z); if (n <= 0) continue; }
      if (f & D.shield && n <= 0) { fx.shield(a.x, a.y, a.z, COL.blue); continue; }
      const p = Math.min(1, n / me.mx); fx.number(n, a.x, y, a.z, 'hurt'); if (f & D.dot) { this.hurt = Math.max(this.hurt, 0.25); continue; } a.hurt(p > 0.16); if (p > 0.16) me.stop(); this.hurt = Math.max(this.hurt, 0.35 + p * 2.4); fx.bump(0.2 + p * 1.6); this.sound.play('hurt', undefined, undefined, 0.6 + Math.min(0.6, p * 2)); if (this.carving) this.stopCarve(); if (p > 0.1) fx.hitStop(0.05); if (S) fx.spark(a.x, y - 0.4, a.z, 8, COL.hurt, 6, { yaw: yawTo(a.x - S.x, a.z - S.z) });
    }
  }
  private msg(m: Down) {
    const fx = this.fx, me = this.me, now = this.net.now();
    switch (m.t) {
      case 'hi': this.id = m.id; this.units.me = m.id; this.net.token(m.token); this.peers = m.peers; this.hero = m.hero; this.ui.peers(); localStorage.setItem('ngao.who', JSON.stringify({ name: this.net.name, token: m.token })); if (!m.hero) this.ui.create(); return;
      case 'no': if (m.k === 'token' || m.k === 'gone') localStorage.removeItem('ngao.who'); this.ui.net('off', m.m, m.k); return;
      case 'me': { const cls = this.hero?.cls, h = this.hero ? Object.assign(this.hero, m.h) : (this.hero = m.h as Hero); if (this.me) { this.me.setHero(h); if (m.h.look) this.me.av.dress(h.look); if (m.h.cls && m.h.cls !== cls) void this.body(); } this.ui.hero(m.h); this.nudge(m.h); return; }
      case 'peers': this.peers = m.l; for (const x of this.mates.values()) x.dress(); this.ui.peers(); return;
      case 'gates': { this.gates = m.l; const H = HubStage.made; void H?.then((s) => { for (const g of GATE_IDS) { const l = m.l.filter((x) => x.g === g); s.gate(g, l.some((x) => x.frenzy) ? 1 : l.length ? 0.45 : 0); } }); this.ui.gates(); return; }
      case 'duels': this.duels = m.l; this.ui.duels(); return;
      case 'zone': void this.enter(m); return;
      case 'say': this.ui.toast(m.m, m.k); return;
      case 'chat': this.ui.chat(m.id, m.m); if (m.id !== this.id) this.sound.play('msg', undefined, undefined, 0.6); return;
      case 'title': { const t = TITLES.find((x) => x.id === m.id); if (t) { this.ui.big({ title: t.name, sub: 'ได้ฉายาใหม่', note: t.desc, sec: 3 }); this.sound.play('quest'); } return; }
      case 'loot': this.ui.loot(m); if (m.it?.length) { const r = Math.max(...m.it.map((i) => i.r)); this.sound.play(r >= 3 ? 'rare' : 'item'); if (!this.hub && me) fx.loot(m.x, m.z, r); } else if (m.gold || m.gd) this.sound.play('coin', undefined, undefined, 0.6); return;
      case 'enh': this.ui.enh(m); return; case 'forge': this.ui.forged(m); return;
      default:
    }
    if (!me || this.busyLoad) return;
    switch (m.t) {
      case 'v': { me.hp = m.hp; me.mx = m.mx; me.mp = m.mp; me.mm = m.mm; me.ult = m.u; me.sh = m.sh; me.av.hp = m.hp / m.mx; return; }
      case 'sp': { const u = this.units.spawn(m, now); if (u && this.zone?.k !== 'hub' && !u.own && u.def.tier === 1) this.sound.play('roar', u.x, u.z, 0.5); return; }
      case 'rm': this.units.remove(m.id, m.how); return; case 'atk': this.units.attack(m, now, this.stage); return; case 'd': this.damage(m.l); return; case 'stag': this.units.stagger(m.id, m.s, !!m.big); return;
      case 'cast': this.mates.get(m.id)?.with((a) => { const P = this.peer(m.id)!, A = actOf({ cls: P.cls, path: P.path, skills: SK0 }, m.a), late = Math.max(0, (now - m.at) / 1000 - this.units.delay / 1000), foes = () => { const o: { x: number; y: number; z: number; h: number }[] = []; for (const u of this.units.foes(this.mates.get(m.id)?.tm ?? 1)) o.push(u); return o; };
        a.cast(m.a as ActSlot, m.y, m.sp, { p: m.p, skip: late < A.meta.dur ? late : 0, shapes: (k) => hitAt(A.hits, k)?.s, reach: (x, z, y, max) => { const e = this.stage.col.slide(x, z, y, max, 0.12); return Math.hypot(e.x - x, e.z - z); }, foes }); }); return;
      case 'dodge': this.mates.get(m.id)?.with((a) => { a.roll(m.y, DODGE.time); fx.roll(a.x, a.z, m.y, a.glow); }); return;
      case 'arc': { const s = this.actor(m.own); let x = s?.x ?? 0, y = (s?.y ?? 0) + 1.2, z = s?.z ?? 0, c = this.glow(m.own); m.l.forEach((id, i) => { const u = this.units.get(id) ?? this.actor(id); if (!u) return; const h = u.y + ('def' in u ? u.h * 0.5 : 1); if (s || i) fx.bolt(x, y, z, u.x, h, u.z, c, 0.3, 0.24); fx.spark(u.x, h, u.z, 6, c, 6); x = u.x; y = h; z = u.z; }); void c; this.sound.play('chain', x, z, 0.7); return; }
      case 'kb': if (m.id === this.id) me.knock(m.x, m.z); else if (m.up) this.units.launch(m.id); return;
      case 'buf': { const a = this.actor(m.id); if (a) { a.buff(m.b, m.s); if (m.id === this.id && m.s > 0 && BAD.has(m.b)) this.sound.play('deny', undefined, undefined, 0.5); } else { const u = this.units.get(m.id); if (u) { if (m.s > 0) u.deb.set(m.b, now + m.s * 1000); else u.deb.delete(m.b); } } return; }
      case 'zn': return this.field(m, now);
      case 'domain': { const c = this.glow(m.id); fx.dome(m.x, m.z, DOMAIN.r, m.s, c); fx.frame(0.4); this.sound.play('domain', m.x, m.z); if (m.id === this.id) this.ui.big({ title: DOMAIN.name, sub: 'เงาในม่านแรงขึ้นและก่อร่างใหม่ทันที', sec: 1.8 }); return; }
      case 'room': { const G = this.stage; if (!(G instanceof GateStage)) return; const was = G.state[m.r]; G.room(m.r, m.s); if (m.s === 1) this.sound.play('door'); else if (m.s === 2 && was === 1) { this.sound.play('ready'); if (G.dun.rooms[m.r]?.kind !== 'boss') this.ui.toast('ห้องนี้เงียบแล้ว ม่านเปิด', 'good'); } return; }
      case 'boss': { this.phase = m.ph; const d = MOBS[m.k]!; if (m.ph === 1) { this.ui.big({ title: d.name, sub: `เจ้าเกต ${this.zone!.g}`, color: d.glow, sec: 3 }); this.sound.play('phase'); fx.frame(0.5); } else { this.ui.toast(m.ph === 2 ? `${d.name} เริ่มเอาจริง` : `${d.name} คลั่งแล้ว!`, 'bad'); this.sound.play('phase'); fx.bump(0.9); } return; }
      case 'seal': this.setSeal(m); return;
      case 'corpse': { const k = MOB_IDS[m.k]!, tier = m.tier as 0 | 1 | 2; this.units.keep(m.of, m.s); this.corpses.set(m.id, { id: m.id, of: m.of, k, x: m.x, z: m.z, lv: m.lv, tier, end: now + m.s * 1000, left: carveTries(tier), wait: 0, d: fx.mark(DK.glyph, m.x, m.z, 0.9 + tier * 0.5, me.av.glow) }); return; }
      case 'carve': this.carved(m); return;
      case 'level': { const a = this.actor(m.id); if (a) fx.levelUp(a.x, a.z, a.glow); if (m.id === this.id) { this.sound.play('level'); this.blink(0xffd98a, 0.4); this.ui.big({ title: `เลเวล ${m.lv}`, sub: 'เงาของคุณยาวขึ้น', note: '+5 แต้มสเตตัส  ·  +1 แต้มสกิล', color: '#ffb03a', sec: 2.8 }); } else this.ui.toast(`${this.name(m.id)} ขึ้นเป็นเลเวล ${m.lv}`, 'good'); return; }
      case 'fall': { const a = this.actor(m.id); a?.fall(); const x = this.mates.get(m.id); if (x) { x.down = true; x.lift = !this.hostile || (m.free && this.zone?.duel?.mode === 'team'); } if (m.id === this.id) { if (this.hostile && !(m.free && this.zone?.duel?.mode === 'team')) { this.out = performance.now() + 2200; this.eye = 0; } me.stop(); me.lock = null; this.stopCarve(); this.free = m.free; this.fell = performance.now(); this.sound.play('fall'); this.ui.fall(true, m.free); } return; }
      case 'wake': { const a = this.actor(m.id); if (a?.down) { a.wake(); fx.rise(a.x, a.z, 1.8, a.glow); this.sound.play('wake', a.x, a.z); } const x = this.mates.get(m.id); if (x) x.down = false; if (m.id === this.id) { me.hp = m.hp; this.fell = this.out = 0; this.ui.fall(false); this.ui.wipe(false); } return; }
      case 'wipe': this.ui.fall(false); this.ui.wipe(true); this.sound.play('lose'); return;
      case 'chest': { this.opened.add(m.i); const G = this.stage; if (G instanceof GateStage) { G.lid(m.i); const c = G.dun.chests[m.i]!; this.sound.play('chest', c.x, c.z); fx.loot(c.x, c.z, 3); fx.flare(c.x, 1, c.z, 7, COL.gold, 1.6, 0.6); } this.scanAt = 0; return; }
      case 'clear': { this.cleared = m; this.setSeal(null); this.sound.play('win'); fx.frame(0.6); if (this.stage instanceof GateStage) this.stage.showExit(); setTimeout(() => this.ui.clear(m), 1400); return; }
      case 'count': this.frozen = m.n > 0; this.ui.count(m.n); this.sound.play(m.n ? 'count' : 'go'); if (m.n === 3 || m.n === 4) { this.ui.wipe(false); me.av.down = false; } return;
      case 'duelEnd': if (m.win) { const s = Math.abs(m.win); this.score.set(s, (this.score.get(s) ?? 0) + 1); } this.frozen = true; if (performance.now() < this.out) this.out = 0; this.ui.duelEnd(m); this.sound.play(this.zone?.watch || m.names.includes(this.hero!.name) ? 'win' : 'lose'); return;
      case 'tp': this.moved(m); return;
      case 'order': { const a = this.actor(m.id); if (m.p) { fx.mark(DK.aim, m.p[0], m.p[1], 1.6, this.glow(m.id), 1.4); } if (m.id !== this.id) a?.gesture('command', 0.7); return; }
      case 'emote': { const a = this.actor(m.id); if (!a) return; if (m.e.startsWith('drink:')) { a.gesture('drink', 0.7); fx.heal(a.x, a.y, a.z, m.e.endsWith('mp') ? COL.blue : m.e.endsWith('hp') ? COL.red : COL.gold, 12); this.sound.play('potion', a.x, a.z); } else a.gesture(m.e); return; }
      default:
    }
  }
  /** เตือนเมื่อมีแต้มหรือของพร้อมรับ */
  private nudge(h: Partial<Hero>) {
    const H = this.hero!; if (h.quest !== undefined || h.tally || h.clears || h.level) { const q = QUESTS[H.quest]; if (q && questHave(H, q) >= q.goal.n && this.once(`q${q.id}`, 1e12)) { this.ui.toast(`ภารกิจ “${q.name}” สำเร็จ รับรางวัลได้เลย`, 'good'); this.sound.play('quest'); } }
    if (h.daily && !H.daily.done && dailyDone(H) && this.once(`d${H.daily.day}`, 1e12)) { this.ui.toast('ฝึกครบทุกข้อแล้ว รับแต้มสเตตัส +3 ได้เลย', 'good'); this.sound.play('quest'); }
  }
  private carved(m: Msg<'carve'>) {
    const c = this.corpses.get(m.id), fx = this.fx, me = this.me!; if (!m.ok) { if (c) { c.left = m.left ?? 0; fx.ink(c.x, 0.6, c.z, 14, COL.ink, 3, 0.4); if (!c.left) this.dropCorpse(c, true); } this.sound.play('carvefail'); this.ui.toast(m.left ? `เงาขาด! ลองได้อีก ${m.left} ครั้ง` : 'เงาขาดไปแล้ว', 'bad'); return; }
    if (c) { const d = MOBS[c.k]!, big = c.tier === 2; fx.thread(me.x, me.y + 1.1, me.z, c.x, 0.4, c.z, me.av.glow, 0.09, 0.7); fx.rise(c.x, c.z, Math.min(5, 2 + c.tier * 1.4), me.av.glow, c.tier > 0); if (c.tier) fx.frame(big ? 0.7 : 0.35); if (big) fx.bump(0.8); this.dropCorpse(c, true); if (m.sh) { const G = GRADES[m.sh.g]!; if (c.tier) this.ui.big({ title: d.name, sub: 'ลุกขึ้นมาอยู่ในคณะเงาของคุณแล้ว', note: `${G.name} · เลเวล ${m.sh.l}`, color: G.color, sec: 3 }); else this.ui.toast(`ได้เงา ${d.name} (${G.name})`, 'good'); } else this.ui.toast(`คณะเงาเต็ม ได้เศษเงา ${m.shard} แทน`, 'info'); }
    this.sound.play('carveok');
  }
  private field(m: Msg<'zn'>, now: number) {
    const fx = this.fx; if (m.k === 'boom') { const tok = { live: true }; fx.warn({ k: DK.circle, x: m.x, z: m.z, r: m.r }, now, now + m.s * 1000, tok, () => { fx.wave(m.x, m.z, m.r, WARN, 0.4); fx.spark(m.x, 0.5, m.z, 18, COL.gold, 8, { up: 6 }); fx.flare(m.x, 1, m.z, 8, COL.gold, 1.6); fx.bump(0.5, m.x, m.z); this.sound.play('burst', m.x, m.z); }); return; }
    if (m.k === 'rest') { fx.pillar(m.x, m.z, 1.6, 9, COL.green, 1.4); fx.wave(m.x, m.z, m.r, COL.green, 0.9); fx.embers(m.x, 0, m.z, 40, COL.green, 3, 3, 1.6); this.sound.play('heal', m.x, m.z); return; }
    const foe = this.foeOf(m.own), c = foe && m.k !== 'mend' ? WARN : this.glow(m.own), k = { fire: DK.fire, arrows: DK.arrows, trap: DK.trap, mend: DK.mend }[m.k]; const d = k === undefined ? null : fx.mark(k, m.x, m.z, m.r, m.k === 'fire' && !foe ? FIRE : m.k === 'mend' ? COL.green : c, undefined, 0.95);
    if (d) d.life = m.s; this.fields.set(m.id, { k: m.k, x: m.x, z: m.z, r: m.r, end: now + m.s * 1000, own: m.own, next: 0, d, foe });
  }
  private moved(m: Msg<'tp'>) {
    const fx = this.fx, a = this.actor(m.id), u = this.units.get(m.id), puff = (x: number, z: number, c: THREE.Color) => { fx.ink(x, fx.ground(x, z) + 0.9, z, 16, COL.ink, 3.4, 0.5); fx.halo(x, fx.ground(x, z) + 1, z, 0.8, c, 0.3, 2); };
    if (m.id === this.id) { const me = this.me!; if (m.how === 'swap') { puff(me.x, me.z, me.av.glow); puff(m.x, m.z, me.av.glow); this.sound.play('swap'); fx.thread(me.x, me.y + 1, me.z, m.x, me.y + 1, m.z, me.av.glow, 0.12, 0.35); } else this.cam.snap(m.y); me.stop(); me.place(m.x, m.z, m.y); this.net.pos(m.x, m.z, m.y, MV.idle, true); return; }
    const x = this.mates.get(m.id); if (x) { if (m.how === 'swap' && a) { puff(a.x, a.z, a.glow); puff(m.x, m.z, a.glow); } x.buf.length = 0; x.buf.push({ t: this.net.now() - 200, x: m.x, z: m.z, yaw: m.y, mv: 0 }); return; }
    if (u) { u.buf.length = 0; u.buf.push({ t: this.net.now() - 200, x: m.x, z: m.z, yaw: m.y, st: ST.idle }); u.x = m.x; u.z = m.z; if (m.how === 'swap') puff(m.x, m.z, u.glow); }
  }
}
const av = (m: Me) => m.av;
const SK0 = freshSkills();
const FIRE = hex('#ff7a33', 1.5);
export const BAD = new Set<string>(['bleed', 'burn', 'slow', 'root', 'stun', 'mark']);
let dum: Spot | undefined; const DUMMY = () => (dum ??= SPOTS.find((s) => s.act === 'dummy'));
export const rareName = (r: number) => RARITY[r]!.name;
type Spots = Partial<Record<Spot['act'], (g: Game, s: Spot) => Act>>;
const win = (w: string, text: string, icon: string): ((g: Game, s: Spot) => Act) => (g, s) => ({ key: s.id, text, sub: s.name, icon, go: () => g.ui.open(w) });
const SPOT_ACT: Spots = {
  quest: win('quest', 'คุยกับลุงเข้ม', 'quest'), army: win('army', 'คุยกับครูหนัง', 'army'), forge: win('forge', 'คุยกับช่างเปี๊ยก', 'anvil'), tea: win('tea', 'ซื้อชาป้าแดง', 'tea'), trader: win('trader', 'ดูของนายหน้าเงียบ', 'coin'), duel: win('duel', 'คุยกับพี่ยักษ์', 'duel'), mirror: win('mirror', 'ส่องกระจกเงา', 'mirror'),
  gate: (g, s) => ({ key: s.id, text: `เข้าเกต ${s.gate}`, sub: GATES[s.gate as GateId].name, icon: 'door', go: () => g.ui.open('gate', s.gate) }),
  boat: (g, s) => ({ key: s.id, text: `ลงเรือไป${SPOTS.find((q) => q.id === s.to)?.name ?? ''}`, icon: 'boat', go: () => g.net.send({ t: 'travel', to: s.to! }) }),
  train: (g, s) => ({ key: s.id, text: `ขึ้นรถไฟไป${SPOTS.find((q) => q.id === s.to)?.name ?? ''}`, icon: 'train', go: () => g.net.send({ t: 'travel', to: s.to! }) }),
};
export type { Foe, Good, Look };
