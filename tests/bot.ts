/** บอทเล่นเกมผ่านโปรโตคอลจริง: ใช้ทดสอบเซิร์ฟเวอร์และวัดสมดุล */
import type { Collider } from '../src/shared/collide.ts';
import { Collider as Col } from '../src/shared/collide.ts';
import { type ActSlot, type ClassId, CLASSES, DODGE } from '../src/shared/data/classes.ts';
import { itemScore } from '../src/shared/data/items.ts';
import { DEFAULT_LOOK } from '../src/shared/data/look.ts';
import { type GateId, MOB_IDS, MOB_META, slamOf } from '../src/shared/data/mobs.ts';
import { type Derived, STATS } from '../src/shared/data/stats.ts';
import { buildDungeon, type Dungeon } from '../src/shared/dungeon.ts';
import { actMeta, actOf, actSpeed, deriveHero, hitAt, unlocked } from '../src/shared/hero.ts';
import { decodeSnap, type Down, type DuelLobby, encodeState, type Hero, MV, type Peer, PROTO, ST, type Up } from '../src/shared/net.ts';
import { clamp, dist2, turnTo, yawTo } from '../src/shared/rng.ts';
import { inShape, reachOf, type Shape } from '../src/shared/shapes.ts';

export interface BotOpt { name: string; cls: ClassId; pin?: string; code?: string; /** โอกาสหลบทัน 0..1 */ skill?: number; gate?: GateId; lv?: number; log?: boolean }
interface U { id: number; k: string; x: number; z: number; yaw: number; hp: number; mx: number; st: number; tm: number; own?: number; boss?: boolean; r: number; at: number; /** ผู้เล่นคนอื่น */ pl?: boolean }

export class Bot {
  send: (d: string | ArrayBuffer) => void = () => {};
  id = 0; hero: Hero | null = null; d!: Derived;
  /** ผลต่างเวลา: เวลาเซิร์ฟเวอร์ = now + off */ off = 0;
  zone = ''; kind = ''; gate: GateId | null = null; dun: Dungeon | null = null; col: Collider = new Col(); rooms: number[] = [];
  x = 0; z = 0; yaw = 0; mv = 0;
  hp = 1; mx = 1; mp = 0; ult = 0;
  units = new Map<number, U>();
  corpses = new Map<number, { x: number; z: number; n: number }>();
  seal: number[] | null = null; order = 'follow';
  down = false; downAt = 0; free = true; wiped = 0;
  cleared: Extract<Down, { t: 'clear' }> | null = null;
  gates: Extract<Down, { t: 'gates' }>['l'] = [];
  says: string[] = [];
  peers = new Map<number, Peer>(); lobbies: DuelLobby[] = []; lobby: DuelLobby | null = null; watching = false; fighting = false; ends: { win: number; names: string[] }[] = [];
  stat = { fell: 0, wipes: 0, taken: 0, dodged: 0, perfect: 0, hitsIn: 0, dealt: 0, carved: 0, tries: 0, msgs: 0, bytes: 0, pots: 0, loot: 0, seals: 0 };
  errors: string[] = [];
  private n = 0; private combo = 0; private busy = 0; private act: { n: number; a: ActSlot; t0: number; sp: number; h: number; yaw: number; px: number; pz: number } | null = null;
  private cds = new Map<string, number>(); private roll = { end: 0, y: 0, last: 0 }; private threat: { H: number; test: (x: number, z: number) => boolean; seen: boolean }[] = [];
  private stateAt = 0; private readyAt = 0; private chests = new Set<number>(); private rested = false; private carveAt = 0; private pathAt = 0; private way: { x: number; z: number } | null = null; private lost = 0;
  private last = 0;
  constructor(readonly o: BotOpt) {}
  up(m: Up) { this.send(JSON.stringify(m)); }
  hello() { this.up({ t: 'hello', v: PROTO, code: this.o.code ?? 'เงาเจ็ดตน', name: this.o.name, pin: this.o.pin ?? '1234' }); }

  recv(d: string | ArrayBuffer, now: number) {
    this.stat.msgs++; this.stat.bytes += typeof d === 'string' ? d.length : d.byteLength;
    if (typeof d !== 'string') {
      const s = decodeSnap(d);
      if (!s) { this.errors.push('snap'); return; }
      for (const u of s.l) { const q = this.units.get(u.id); if (q) { q.x = u.x; q.z = u.z; q.yaw = u.yaw; q.st = q.pl ? 0 : u.st; q.hp = u.hp * q.mx; q.at = now; } else if (this.kind === 'duel' && u.id < 16 && u.id !== this.id) this.units.set(u.id, { id: u.id, k: '', x: u.x, z: u.z, yaw: u.yaw, hp: u.hp, mx: 1, st: 0, tm: 0, r: 0.4, at: now, pl: true }); }
      return;
    }
    for (const m of JSON.parse(d) as Down[]) this.on(m, now);
  }
  private on(m: Down, now: number) {
    switch (m.t) {
      case 'no': this.errors.push(`${m.k}: ${m.m}`); break;
      case 'hi': for (const q of m.peers) this.peers.set(q.id, q); this.id = m.id; this.off = m.now - now; this.hero = m.hero; if (!m.hero) this.up({ t: 'make', cls: this.o.cls, look: { ...DEFAULT_LOOK, aura: m.id - 1 } }); else this.d = deriveHero(m.hero); break;
      case 'me': this.hero = { ...(this.hero as Hero), ...m.h }; this.d = deriveHero(this.hero); break;
      case 'zone':
        this.zone = m.id; this.kind = m.k; this.gate = m.g ?? null; this.x = m.x; this.z = m.z; this.yaw = m.y; this.units.clear(); this.corpses.clear(); this.threat = []; this.act = null; this.busy = 0; this.down = false; this.cleared = null; this.seal = null; this.chests.clear(); this.rested = false; this.order = 'follow'; this.wiped = 0;
        this.lobby = m.duel ?? null; this.watching = !!m.watch; this.fighting = false; this.rooms = m.rooms ?? []; this.dun = m.k === 'gate' ? buildDungeon(m.g!, m.seed) : null; this.col = this.dun?.col ?? new Col(); if (m.k === 'duel') this.col.extra = (p, r) => { const d = Math.hypot(p.x, p.z), R = 21 - r; if (d > R) { p.x *= R / d; p.z *= R / d; } }; this.readyAt = now + 300; break;
      case 'peers': for (const q of m.l) this.peers.set(q.id, q); break;
      case 'duels': this.lobbies = m.l; break;
      case 'count': this.fighting = m.n === 0; break;
      case 'duelEnd': this.fighting = false; this.ends.push(m); break;
      case 'cast': this.watchCast(m); break;
      case 'sp': { const k = MOB_IDS[m.k]!; this.units.set(m.id, { id: m.id, k, x: m.x, z: m.z, yaw: m.y, hp: m.hp, mx: m.mx, st: 6, tm: m.tm, own: m.own, boss: !!m.boss, r: MOB_META[k]?.radius ?? 0.5, at: now }); break; }
      case 'rm': this.units.delete(m.id); break;
      case 'd': for (const [t, v, f, s] of m.l) { if (t === this.id) { if (f & 16) this.stat.perfect++; else if (f & 4) this.stat.dodged++; else if (!(f & 2)) { this.stat.taken += v; this.stat.hitsIn++; } } else if (s === this.id) this.stat.dealt += v; } break;
      case 'v': this.hp = m.hp; this.mx = m.mx; this.mp = m.mp; this.ult = m.u; break;
      case 'kb': if (m.id === this.id) { this.x = m.x; this.z = m.z; } break;
      case 'tp': if (m.id === this.id) { this.x = m.x; this.z = m.z; this.way = null; this.stateAt = 0; this.state(now, now + this.off); } break;
      case 'room': this.rooms[m.r] = m.s; break;
      case 'corpse': this.corpses.set(m.id, { x: m.x, z: m.z, n: m.tier === 2 ? 3 : 1 }); break;
      case 'carve': if (m.ok) this.stat.carved++; break;
      case 'loot': this.stat.loot += m.it?.length ?? 0; break;
      case 'seal': if (m.end) { this.seal = null; this.stat.seals++; } else this.seal = m.on; break;
      case 'fall': if (m.id === this.id) { this.down = true; this.downAt = now; this.free = m.free; this.stat.fell++; this.act = null; } break;
      case 'wake': if (m.id === this.id) this.down = false; break;
      case 'wipe': this.wiped = now; this.stat.wipes++; break;
      case 'clear': this.cleared = m; break;
      case 'gates': this.gates = m.l; break;
      case 'say': this.says.push(m.m); if (this.o.log) console.log(`  [${this.o.name}] ${m.m}`); break;
      case 'atk': this.watch(m); break;
      default:
    }
  }
  /** อยู่คนละฝั่งกับเราไหม */
  private hostile(u: U) {
    if (this.kind !== 'duel') return !u.own; const L = this.lobby!, side = (i: number) => L.sides.find((q) => q[0] === i)?.[1] ?? 0, o = u.own ?? u.id;
    return side(o) > 0 && (L.mode === 'ffa' ? o !== this.id : side(o) !== side(this.id));
  }
  /** ท่าของผู้เล่นอีกฝั่ง */
  private watchCast(m: Extract<Down, { t: 'cast' }>) {
    const u = this.units.get(m.id), cls = this.peers.get(m.id)?.cls; if (this.kind !== 'duel' || !u || !cls || !this.hostile(u)) return;
    const meta = actMeta(cls, m.a), C = CLASSES[cls], hs = m.a[0] === 'a' ? C.combo[m.a as 'a1'] : C.skills[m.a as 's1'].hits;
    meta.hits.forEach((t, i) => { const q = hitAt(hs, i); if (q) this.threat.push({ H: m.at + (t * 1000) / m.sp, seen: false, test: (px, pz) => { const S = q.s; return S.k === 'proj' ? inShape({ k: 'line', r: S.range, w: S.r * 2 }, u.x, u.z, m.y, px, pz, 0.4, 0.2) : inShape(S, u.x, u.z, m.y, px, pz, 0.4, 0.2, m.p?.[0], m.p?.[1]); } }); });
  }
  /** อ่านสัญญาณเตือนของศัตรู */
  private watch(m: Extract<Down, { t: 'atk' }>) {
    const u = this.units.get(m.id), meta = u && MOB_META[u.k]?.attacks[m.a];
    if (!u || !meta || !this.hostile(u)) return;
    const t = (s: number) => m.at + (s * 1000) / m.sp, yaw = m.y, ux = u.x, uz = u.z;
    const add = (H: number, S: Shape, x = ux, z = uz) => this.threat.push({ H, seen: false, test: (px, pz) => inShape(S, x, z, yaw, px, pz, 0.4, 0.2) });
    for (const h of meta.hit) switch (meta.shape) {
      case 'arc': case 'sweep': add(t(h), { k: 'arc', r: meta.range ?? 2.5, a: meta.arc ?? 120 }); break;
      case 'line': add(t(h), { k: 'line', r: meta.range ?? 5, w: meta.width ?? 1.6 }); break;
      case 'circle': add(t(h), { k: 'circle', r: meta.radius ?? meta.range ?? 3 }); break;
      case 'slam': add(t(h), { k: 'circle', ...slamOf(meta) }); break;
      case 'leap': if (m.p) add(t(h), { k: 'circle', r: meta.radius ?? 1.4 }, m.p[0]![0], m.p[0]![1]); break;
      case 'aoe': for (const p of m.p ?? []) add(t(h) + (meta.delay ?? 0.5) * 1000, { k: 'circle', r: meta.radius ?? 1.9 }, p[0], p[1]); break;
      case 'charge': add(t(h) + 150, { k: 'line', r: (meta.range ?? 10) + 1, w: meta.width ?? 2 }); break;
      case 'projectile': add(t(h) + (Math.hypot(this.x - ux, this.z - uz) / (meta.speed ?? 12)) * 1000 - 60, { k: 'line', r: meta.range ?? 12, w: 1.4 }); break;
      default:
    }
  }

  // ---------------------------------------------------------------- เล่น
  update(now: number) {
    const dt = Math.min(0.1, (now - (this.last || now)) / 1000); this.last = now;
    if (!this.hero || !this.zone) return;
    if (this.readyAt) { if (now < this.readyAt) return; this.readyAt = 0; this.up({ t: 'ready' }); }
    const T = now + this.off;
    if (this.kind === 'hub') { this.town(); this.state(now, T); return; }
    if (this.kind === 'duel') { if (!this.fighting || this.down || this.watching) { this.act = null; this.mv = 0; this.threat = []; this.state(now, T); return; } } else if (!this.dun) { this.state(now, T); return; }
    if (this.wiped) { if (now - this.wiped > 1500) { this.up({ t: 'retry' }); this.wiped = 0; } this.state(now, T); return; }
    if (this.down) { if (now - this.downAt > 1200) { this.downAt = now + 1500; if (this.free) { this.up({ t: 'rise' }); this.free = false; } else if (this.hero.goods.wake > 0) this.up({ t: 'rise', wake: true }); } this.state(now, T); return; }
    // หลบ
    for (const h of this.threat) if (!h.seen && T > h.H - 170) { h.seen = true; if (h.test(this.x, this.z) && Math.random() < (this.o.skill ?? 0.6) && now - this.roll.last > 700) { const y = Math.random() * 6.283; this.roll = { end: now + DODGE.time * 1000, y, last: now }; this.act = null; this.busy = now + DODGE.time * 1000; this.up({ t: 'dodge', y, at: T }); break; } }
    this.threat = this.threat.filter((h) => h.H > T - 200);
    if (now < this.roll.end) { const v = DODGE.dist / DODGE.time; this.col.move(this, this.x + Math.sin(this.roll.y) * v * dt, this.z + Math.cos(this.roll.y) * v * dt, 0.38); this.mv = MV.act; this.state(now, T); return; }
    if (this.kind === 'gate' && this.hp < this.mx * 0.42 && this.hero.goods.hp > 0 && now > (this.cds.get('pot') ?? 0)) { this.cds.set('pot', now + 4000); this.up({ t: 'use', g: 'hp' }); this.stat.pots++; }
    if (this.act) this.swing(now, T, dt);
    if (now >= this.busy) this.decide(now, T, dt);
    this.state(now, T);
  }
  private state(now: number, T: number) { if (now < this.stateAt) return; this.stateAt = now + 95; this.send(encodeState(T, this.x, this.z, this.yaw, this.mv)); }
  /** จัดการของและแต้มในเมือง */
  town() {
    const h = this.hero!;
    if (h.points > 0) { const g = CLASSES[h.cls].suggest, a: Record<string, number> = {}; let s = 0; for (const k of STATS) s += g[k] ?? 0; let left = h.points; for (const k of STATS) { const v = Math.floor((h.points * (g[k] ?? 0)) / s); a[k] = v; left -= v; } a[CLASSES[h.cls].main[0]!]! += left; this.up({ t: 'alloc', a }); h.points = 0; }
    if (h.sp > 0) { const l = (['s1', 's2', 's3', 's4', 'ult', 'p1', 'p2', 'p4'] as const).filter((k) => h.skills[k] < 10 && (k[0] === 'p' || unlocked(h.level, k)) && h.skills[k] < 2 + Math.floor(h.level / 5)).sort((a, b) => h.skills[a] - h.skills[b]); if (l[0]) { this.up({ t: 'skill', id: l[0] }); h.sp--; h.skills[l[0]]++; } }
    for (const i of h.bag) { const e = h.equip[i.s]; if (!e || itemScore(i) > itemScore(e) * 1.02) { this.up({ t: 'equip', u: i.u }); h.bag = h.bag.filter((x) => x !== i); break; } }
    if (h.bag.length > 20) { this.up({ t: 'sell', u: h.bag.map((i) => i.u) }); h.bag = []; }
  }
  private foes() { const o: U[] = []; for (const u of this.units.values()) if (this.hostile(u) && u.hp > 0 && u.st !== ST.spawn && u.st !== ST.hidden) o.push(u); return o; }

  private cast(a: ActSlot, now: number, T: number, tx: number, tz: number) {
    const act = actOf(this.hero!, a, this.d.cdr), sp = actSpeed(a, this.d.aspd);
    this.yaw = yawTo(tx - this.x, tz - this.z);
    this.act = { n: ++this.n, a, t0: now, sp, h: 0, yaw: this.yaw, px: tx, pz: tz };
    this.busy = now + (act.meta.cancel * 1000) / sp + 15;
    if (a[0] === 's') this.cds.set(a, now + act.cd * 1000 + 60);
    this.up({ t: 'cast', n: this.n, a, y: this.yaw, p: [tx, tz], at: T });
  }
  private swing(now: number, _T: number, dt: number) {
    const c = this.act!, A = actOf(this.hero!, c.a, this.d.cdr), el = ((now - c.t0) / 1000) * c.sp, mv = A.meta.move;
    this.mv = MV.act;
    if (mv && el >= mv[1] && el - dt * c.sp < mv[2]) { const v = mv[0] / Math.max(0.05, mv[2] - mv[1]); this.col.move(this, this.x + Math.sin(c.yaw) * v * dt * c.sp, this.z + Math.cos(c.yaw) * v * dt * c.sp, 0.38); }
    while (c.h < A.meta.hits.length && el >= A.meta.hits[c.h]!) {
      const H = hitAt(A.hits, c.h), e: number[] = [];
      if (H) for (const u of this.foes()) {
        const S = H.s;
        if (S.k === 'proj') { const n = S.n ?? 1; for (let i = 0; i < n; i++) { const y = c.yaw + (n > 1 ? (i / (n - 1) - 0.5) * (((S.spread ?? 0) * Math.PI) / 180) : 0); if (inShape({ k: 'line', r: S.range, w: S.r * 2 }, this.x, this.z, y, u.x, u.z, u.r) && (S.pierce || !e.length)) e.push(u.id); } }
        else if (inShape(S, this.x, this.z, c.yaw, u.x, u.z, u.r, 0.15, c.px, c.pz)) e.push(u.id);
      }
      if (e.length) this.up({ t: 'hit', n: c.n, h: c.h, e, p: [c.px, c.pz] });
      c.h++;
    }
    if (el > A.meta.dur) this.act = null;
  }
  private go(tx: number, tz: number, now: number, dt: number, stop = 0.3) {
    if (now > this.pathAt) { this.pathAt = now + 250; this.way = this.col.sight(this.x, this.z, tx, tz, 0.4) ? null : this.col.route(this.x, this.z, tx, tz); }
    const wx = this.way?.x ?? tx, wz = this.way?.z ?? tz, d = Math.hypot(wx - this.x, wz - this.z), full = Math.hypot(tx - this.x, tz - this.z);
    if (full < stop) { this.mv = 0; return true; }
    this.yaw = turnTo(this.yaw, yawTo(wx - this.x, wz - this.z), dt * 14);
    const s = Math.min(d, this.d.move * dt), ox = this.x, oz = this.z;
    this.col.move(this, this.x + ((wx - this.x) / (d || 1)) * s, this.z + ((wz - this.z) / (d || 1)) * s, 0.38);
    this.lost = Math.hypot(this.x - ox, this.z - oz) < s * 0.2 ? this.lost + dt : 0;
    if (this.lost > 0.8) { const a = Math.random() * 6.28; this.col.move(this, this.x + Math.sin(a), this.z + Math.cos(a), 0.38); this.lost = 0; }
    this.mv = MV.run; return false;
  }
  private decide(now: number, T: number, dt: number) {
    const h = this.hero!, D = this.dun!, C = CLASSES[h.cls], duel = this.kind === 'duel';
    if (this.seal && this.order !== 'seal') { this.order = 'seal'; this.up({ t: 'order', o: 'seal' }); }
    if (!this.seal && this.order === 'seal') this.order = 'attack';
    if (this.seal) { const q = this.seal.map((i) => D.seals[i]!).sort((a, b) => dist2(a.x, a.z, this.x, this.z) - dist2(b.x, b.z, this.x, this.z))[this.id % this.seal.length] ?? D.seals[this.seal[0]!]!; this.go(q.x, q.z, now, dt, 1); return; }
    const foes = this.foes();
    let best: U | null = null, bd = 1e9;
    for (const u of foes) { const d = dist2(u.x, u.z, this.x, this.z) * (u.boss ? 1.3 : u.pl ? 0.5 : 1); if (d < bd) { bd = d; best = u; } }
    if (best) {
      const gap = Math.sqrt(dist2(best.x, best.z, this.x, this.z)) - best.r, near = foes.filter((u) => dist2(u.x, u.z, this.x, this.z) < 25).length;
      // ไม้ตายและสกิล
      if (this.ult >= 100 && unlocked(h.level, 'ult') && (best.boss || best.pl || near >= 3) && gap < (duel ? 4 : 6)) { this.cast('ult', now, T, best.x, best.z); this.ult = 0; return; }
      for (const s of ['s4', 's1', 's2', 's3'] as const) {
        const k = C.skills[s];
        if (!unlocked(h.level, s) || (this.cds.get(s) ?? 0) > now || this.mp < k.mp) continue;
        const reach = k.hits[0] ? reachOf(k.hits[0].s) : 8;
        if (s === 's3' && !k.hits.length && now < (this.cds.get('buff') ?? 0)) continue;
        if (gap < reach * 0.85 + (k.iv ? 3 : 0)) { this.cast(s, now, T, best.x, best.z); return; }
      }
      const slot = (['a1', 'a2', 'a3', 'a4'] as const)[this.combo % 4]!, R = reachOf(C.combo[slot][0]!.s);
      if (gap < Math.min(R * 0.8, C.ranged ? 12 : 9)) { this.combo++; this.cast(slot, now, T, best.x, best.z); return; }
      this.go(best.x, best.z, now, dt, 0.5); return;
    }
    this.combo = 0; if (duel) { this.mv = 0; return; }
    // ฉลุเงา เปิดหีบ พัก แล้วเดินห้องต่อไป
    for (const [id, c] of this.corpses) { if (dist2(c.x, c.z, this.x, this.z) > 40 * 40) continue; if (!this.go(c.x, c.z, now, dt, 2.2)) return; if (now > this.carveAt) { this.carveAt = now + 900; this.stat.tries++; this.up({ t: 'carve', id, q: Math.random() < 0.35 ? 2 : Math.random() < 0.75 ? 1 : 0 }); if (--c.n <= 0) this.corpses.delete(id); } this.mv = 0; return; }
    const ch = D.chests.findIndex((c, i) => !this.chests.has(i) && this.rooms[c.room] === 2);
    if (ch >= 0) { const c = D.chests[ch]!; if (this.go(c.x, c.z, now, dt, 2)) { this.chests.add(ch); this.up({ t: 'chest', i: ch }); } return; }
    const next = D.rooms.filter((r) => this.rooms[r.id] !== 2).sort((a, b) => a.depth - b.depth || (a.kind === 'chest' ? 1 : -1))[0];
    if (!next || this.cleared) { this.mv = 0; return; }
    if (next.kind === 'boss' && !this.rested) { const s = D.shrine; if (this.go(s.x + 1.6, s.z, now, dt, 2)) { this.rested = true; this.up({ t: 'rest' }); } return; }
    void clamp;
    this.go(next.x, next.z, now, dt, 1);
  }
}
