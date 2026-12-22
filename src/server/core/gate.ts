/** เกต 1 รอบ: ห้องล็อก ฝูงมอน กล่อง บอส กลไกตรึงเกราะ ฉลุเงา และของรางวัล */
import type { Collider } from '../../shared/collide.ts';
import { type Affix, GATES, type GateDef } from '../../shared/data/gates.ts';
import { type Good, type Goods, type Item, mobGold, rollItem } from '../../shared/data/items.ts';
import { type AtkMeta, type GateId, MOBS } from '../../shared/data/mobs.ts';
import { armyCap, carveChance, carveTries, GRADES, type Shadow } from '../../shared/data/shadows.ts';
import { danger, expectAtk, expectHp, expGap, mobExp, toughness } from '../../shared/data/stats.ts';
import { buildDungeon, type Dungeon, type Room, roomSpot } from '../../shared/dungeon.ts';
import type { Up } from '../../shared/net.ts';
import { clamp, dist2, Rng } from '../../shared/rng.ts';
import { Battle } from './battle.ts';
import type { Game } from './game.ts';
import { type Body, Npc, r2 } from './npc.ts';
import type { Player } from './player.ts';

interface RoomRun { s: 0 | 1 | 2; waves: { k: string; elite?: boolean }[][]; w: number; mobs: Set<number>; next: number }
interface Corpse { id: number; k: string; x: number; z: number; lv: number; end: number; tries: Map<number, number> }
const SEALS: Record<GateId, number> = { E: 2, D: 3, C: 3, B: 4, A: 4, S: 5 };

export class GateZone extends Battle {
  readonly g: GateDef;
  readonly dun: Dungeon;
  readonly col: Collider;
  readonly seed: number;
  private rooms: RoomRun[];
  private rng: Rng;
  boss: Npc | null = null;
  cleared = false;
  private startAt: number;
  private seal: { n: Npc; on: number[]; got: boolean[]; p: number; end: number; next: number } | null = null;
  private corpses = new Map<number, Corpse>();
  private taken: Set<number>[];
  private check = 0;
  private wiped = false; private wipeAt = 0;
  private emptyAt = 0;
  private endAt = 0;
  private crew = new Set<number>();

  constructor(game: Game, id: string, readonly gate: GateId, readonly lv: number, readonly frenzy: boolean) {
    super(game, id, 'gate');
    this.g = GATES[gate];
    this.seed = 1 + Math.floor(Math.random() * 2e9);
    this.dun = buildDungeon(gate, this.seed);
    this.col = this.dun.col;
    this.rng = new Rng(this.seed ^ 0x5bd1e995);
    this.rooms = this.dun.rooms.map((r) => ({ s: r.kind === 'start' || r.kind === 'rest' ? 2 : 0, waves: [], w: 0, mobs: new Set(), next: 0 }));
    this.taken = this.dun.chests.map(() => new Set());
    this.startAt = this.now;
  }
  /** ยังรับคนเพิ่มได้ */
  get open() { return !this.cleared && !this.dead; }
  get bossOn() { return !!this.boss; }

  enter(p: Player) {
    this.players.set(p.id, p); p.zone = this; p.ready = false;
    p.clearFight(); p.refresh(true); p.freeRise = true; p.score = { dmg: 0, taken: 0, heal: 0, kills: 0 }; p.team = 1;
    this.crew.add(p.id);
    const c = this.dun.rooms[this.check]!, s = this.check ? { x: c.x, z: c.z, yaw: 0 } : this.dun.spawn, a = p.id * 0.9;
    p.place(s.x + Math.sin(a) * 1.1, s.z + Math.cos(a) * 1.1, s.yaw);
    this.sendZone(p);
  }
  sendZone(p: Player) {
    p.push({ t: 'zone', k: 'gate', id: this.id, seed: this.seed, g: this.gate, lv: this.lv, frenzy: this.frenzy, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), tm: Math.round(this.now - this.startAt), rooms: this.rooms.map((r) => r.s) });
  }
  override onReady(p: Player) {
    super.onReady(p);
    this.snapshotFor(p);
    if (this.boss) p.push({ t: 'boss', id: this.boss.id, k: this.boss.kind, ph: this.boss.phase });
    if (this.seal) p.push({ t: 'seal', on: this.seal.on, need: this.seal.on.length, got: this.seal.got, p: this.seal.p });
    this.deploy(p);
    // คนเพิ่ม: ทุกคนพาเงาได้น้อยลงเพื่อไม่ให้ฉากแน่น
    for (const q of this.players.values()) { const lim = this.ghostLimit(q); let c = 0; for (const n of [...this.npcs.values()]) if (n.own === q && ++c > lim) { n.gone = true; this.npcs.delete(n.id); this.bcast({ t: 'rm', id: n.id, how: 'fade' }); } }
  }

  // ---------------------------------------------------------------- วงรอบ
  override step(dt: number) {
    super.step(dt);
    const now = this.now, live = this.live();
    if (!live.length) { this.emptyAt ||= now; if (now - this.emptyAt > (this.players.size ? 90000 : 5000)) this.dead = true; return; }
    this.emptyAt = 0;
    for (const p of live) {
      if (!p.alive) continue;
      const id = this.dun.roomAt(p.x, p.z), run = this.rooms[id];
      if (run && run.s === 0 && this.inside(p, this.dun.rooms[id]!)) this.wakeRoom(id, p);
    }
    this.rooms.forEach((r, i) => { if (r.s === 1 && this.dun.rooms[i]!.kind !== 'boss') this.runRoom(i, r); });
    if (this.seal) this.stepSeal();
    for (const c of this.corpses.values()) if (now > c.end) this.corpses.delete(c.id);
    // ล้มกันหมด
    if (!this.cleared && !this.wiped && live.every((p) => p.down)) {
      const can = live.some((p) => p.freeRise || p.hero.goods.wake > 0);
      const last = Math.max(...live.map((p) => p.downAt));
      if (now - last > (can ? 15000 : 2600)) { this.wiped = true; this.wipeAt = now; this.bcast({ t: 'wipe' }); }
    }
    if (this.endAt && now > this.endAt) { for (const p of [...this.players.values()]) this.game.toHub(p, this.gate); this.dead = true; }
  }
  private inside(p: Player, r: Room) {
    if (r.kind === 'boss') return dist2(p.x, p.z, this.dun.arena.x, this.dun.arena.z) < 21 * 21;
    return r.doors.every((d) => { const D = this.dun.doors[d]!; return Math.abs((p.x - D.x) * Math.sin(D.yaw) + (p.z - D.z) * Math.cos(D.yaw)) > 1.6 || dist2(p.x, p.z, D.x, D.z) > 36; });
  }
  private wakeRoom(i: number, p: Player) {
    const r = this.dun.rooms[i]!, run = this.rooms[i]!;
    run.s = 1; run.w = 0; run.mobs.clear();
    this.bcast({ t: 'room', r: i, s: 1 });
    if (r.kind === 'boss') { this.startBoss(); return; }
    run.waves = this.plan(r);
    this.spawnWave(i, run, p);
  }
  private plan(r: Room): RoomRun['waves'] {
    const g = this.g, n = this.live().length, R = this.rng, mob = () => ({ k: R.weigh(g.mobs) });
    const elite = () => ({ k: R.pick(g.elites), elite: true });
    if (r.kind === 'chest') return [Array.from({ length: 3 + Math.floor(n / 3) }, mob)];
    const extra = Math.floor((n - 1) * 1.2);
    if (r.kind === 'elite') return [Array.from({ length: 5 + extra }, mob), [elite(), ...(n >= 4 || this.frenzy ? [elite()] : []), ...Array.from({ length: 2 + Math.floor(extra / 2) }, mob)]];
    const total = 7 + R.int(3) + extra, a = Math.ceil(total * 0.55), w = [Array.from({ length: a }, mob), Array.from({ length: total - a }, mob)] as RoomRun['waves'];
    if (r.depth >= 2 && R.chance(this.frenzy ? 0.7 : 0.38)) w[1] = [elite(), ...w[1]!.slice(0, 2)];
    return w;
  }
  private spawnWave(i: number, run: RoomRun, near?: Player) {
    const r = this.dun.rooms[i]!, w = run.waves[run.w++];
    if (!w) return;
    for (const m of w) {
      const q = roomSpot(this.dun, r, this.rng, m.elite ? 1.1 : 0.8, near?.x, near?.z, 7);
      const n = this.mob(m.k, q.x, q.z, i, !!m.elite);
      run.mobs.add(n.id);
    }
  }
  /** สร้างมอนหนึ่งตัว */
  private mob(k: string, x: number, z: number, room: number, elite = false): Npc {
    const d = MOBS[k]!, n = Math.max(1, this.live().length), up = elite && d.tier === 0;
    const hp = d.hp * (up ? 3.6 : 1) * expectAtk(this.lv) * toughness(this.lv, d.tier === 2) * (1 + (d.tier === 2 ? 0.8 : elite ? 0.4 : 0.22) * (n - 1)) * (this.frenzy ? 1.2 : 1);
    const m = new Npc(this.id16(), k, this.lv, 0, Math.round(hp));
    m.x = x; m.z = z; m.room = room; m.pow = d.atk * expectHp(this.lv) * danger(this.lv) * (up ? 1.35 : 1) * (1 + 0.04 * (n - 1)) * (this.frenzy ? 1.15 : 1); m.dr = [0.2, 0.28, 0.33][d.tier]!;
    if (up) m.poiseMax = d.poise * 3;
    if (d.tier || up) m.poiseMax *= (1 + (d.tier === 2 ? 0.55 : 0.25) * (n - 1)) * (1 + 0.012 * (this.lv - 1));
    m.poise = m.poiseMax;
    if (d.tier === 1 || up) {
      const all: Affix[] = ['swift', 'iron', 'leech', 'burst'];
      const c = this.frenzy ? 2 : this.lv >= 5 ? 1 : 0;
      for (let i = 0; i < c; i++) { const a = this.rng.pick(all); if (!m.affix.includes(a)) m.affix.push(a); }
    }
    m.yaw = this.rng.range(0, 6.28);
    m.wakeAt = this.now + 900 + this.rng.int(500);
    this.npcs.set(m.id, m);
    this.bcast(m.msg(true));
    return m;
  }
  private runRoom(i: number, run: RoomRun) {
    for (const id of run.mobs) if (!this.npcs.has(id)) run.mobs.delete(id);
    const more = run.w < run.waves.length;
    if (more && run.mobs.size <= 1) { if (!run.next) run.next = this.now + 700; else if (this.now >= run.next) { run.next = 0; const p = this.live().find((q) => q.alive && this.dun.roomAt(q.x, q.z) === i); this.spawnWave(i, run, p); } }
    else if (!more && !run.mobs.size) {
      run.s = 2;
      this.bcast({ t: 'room', r: i, s: 2 });
      for (const p of this.live()) if (p.alive) { this.heal(p, p.d.hp * 0.12, null); p.mp = Math.min(p.d.mp, p.mp + p.d.mp * 0.2); }
    }
  }
  protected override reachable(n: Npc, p: Body) { const r = this.dun.roomAt(p.x, p.z); return r === n.room || (n.tier === 2 && dist2(p.x, p.z, this.dun.arena.x, this.dun.arena.z) < 27 * 27); }

  // ---------------------------------------------------------------- บอส
  private startBoss() {
    const a = this.dun.arena, b = this.mob(this.g.boss, a.x, a.z, this.dun.rooms.length - 1);
    const i = this.dun.rooms.findIndex((r) => r.kind === 'boss');
    b.room = i; b.yaw = Math.PI; b.wakeAt = this.now + 3000; b.cdAt = this.now + 3900;
    this.boss = b;
    this.bcast({ t: 'boss', id: b.id, k: b.kind, ph: 1 });
    this.game.gatesChanged();
  }
  protected override onNpcHurt(n: Npc) {
    if (n !== this.boss) return;
    const f = n.hp / n.hpMax;
    if (n.phase === 1 && f < 0.7) this.phase(n, 2, true);
    else if (n.phase === 2 && f < 0.35) this.phase(n, 3, this.lv >= 35 || this.frenzy);
  }
  private phase(n: Npc, ph: number, seal: boolean) {
    n.phase = ph; n.act = null; n.stagEnd = 0; n.poise = n.poiseMax; n.kb = null;
    this.bcast({ t: 'boss', id: n.id, k: n.kind, ph });
    const roar = n.meta.attacks.roar;
    this.bcast({ t: 'atk', id: n.id, a: 'roar', at: Math.round(this.now), y: r2(n.yaw), sp: 1 });
    n.wakeAt = this.now + (roar?.dur ?? 1.8) * 1000;
    const adds = 2 + Math.min(4, this.live().length) + (ph === 3 ? 1 : 0), i = n.room;
    this.after(this.now + 900, () => { if (n.alive) for (let k = 0; k < adds; k++) { const q = roomSpot(this.dun, this.dun.rooms[i]!, this.rng, 0.8, n.x, n.z, 6); this.mob(this.rng.weigh(this.g.mobs), q.x, q.z, i); } });
    if (seal) this.after(this.now + 1200, () => { if (n.alive) this.beginSeal(n); });
    else n.rage += 0.1;
  }
  private beginSeal(n: Npc) {
    let hands = 0;
    for (const p of this.live()) if (p.alive) hands++;
    for (const q of this.npcs.values()) if (q.own) hands++;
    const need = clamp(hands, 1, SEALS[this.gate]), off = this.rng.int(6), on: number[] = [];
    for (let i = 0; i < need; i++) on.push((off + Math.round((i * 6) / need)) % 6);
    n.immune = true;
    this.seal = { n, on, got: on.map(() => false), p: 0, end: this.now + 45000, next: 0 };
    this.bcast({ t: 'seal', on, need, got: this.seal.got, p: 0 });
  }
  protected override sealAt(slot: number) { const s = this.seal; if (!s) return null; return this.dun.seals[s.on[slot % s.on.length]!]!; }
  private stepSeal() {
    const s = this.seal!, now = this.now;
    if (!s.n.alive) { this.seal = null; return; }
    if (now < s.next) return;
    s.next = now + 200;
    const was = s.got.join();
    s.got = s.on.map((i) => {
      const q = this.dun.seals[i]!;
      for (const p of this.live()) if (p.alive && dist2(p.x, p.z, q.x, q.z) < 2.6 * 2.6) return true;
      for (const g of this.npcs.values()) if (g.own && g.alive && g.stagEnd < now && dist2(g.x, g.z, q.x, q.z) < 2.8 * 2.8) return true;
      return false;
    });
    const all = s.got.every(Boolean), c = s.got.filter(Boolean).length / s.got.length;
    s.p = clamp(s.p + (all ? 0.2 / 2.4 : c >= 0.5 ? 0 : -0.02), 0, 1);
    const done = s.p >= 1, late = now > s.end;
    if (done || late) {
      s.n.immune = false; this.seal = null;
      if (done) { s.n.wakeAt = 0; this.stagger(s.n, 6.5); s.n.soft = 1.25; this.after(now + 6500, () => { s.n.soft = 0; }); } else s.n.rage += 0.15;
      this.bcast({ t: 'seal', on: s.on, need: s.on.length, got: s.got, p: s.p, end: 1 });
      this.bcast({ t: 'say', m: done ? 'เกราะแตกแล้ว! รุมมันตอนนี้' : 'กลไกดับไปเอง แต่มันโกรธกว่าเดิม', k: done ? 'good' : 'bad' });
      for (const k of this.packs.values()) if (k.order === 'seal') k.order = 'attack';
    } else if (was !== s.got.join() || all) this.bcast({ t: 'seal', on: s.on, need: s.on.length, got: s.got, p: r2(s.p) });
  }
  protected override summon(n: Npc, m: AtkMeta & { what?: string }) {
    let c = 0; for (const o of this.npcs.values()) if (!o.own && o.tier === 0) c++;
    for (let k = c; k < Math.min(8, c + (m.count ?? 3)); k++) { const q = roomSpot(this.dun, this.dun.rooms[n.room]!, this.rng, 0.8, n.x, n.z, 5); this.mob(m.what && MOBS[m.what] ? m.what : this.rng.weigh(this.g.mobs), q.x, q.z, n.room); }
  }

  // ---------------------------------------------------------------- ศัตรูล้ม: ประสบการณ์ ของ เงาค้าง
  protected override onNpcDeath(n: Npc, _by: Player | null) {
    if (n.own) return;
    const boss = n === this.boss, el = n.tier === 1 || n.poiseMax > n.def.poise * 2;
    const unit = n.def.exp * (el && n.tier === 0 ? 3.4 : 1) * (this.frenzy ? 1.25 : 1);
    for (const p of this.live()) {
      const x = mobExp(n.lv) * unit * expGap(n.lv - p.hero.level) * (1 + p.d.exp / 100);
      this.drop(p, n, unit, boss ? 2 : el ? 1 : 0, Math.round(x));
      this.game.kill(p, this.gate, boss);
    }
    if (boss || el || this.rng.chance(0.26)) this.corpse(n, boss ? 90000 : 16000);
    if (boss) this.win();
  }
  private drop(p: Player, n: Npc, unit: number, tier: 0 | 1 | 2, exp: number) {
    const R = this.rng, luck = 1 + p.d.loot / 100, it: Item[] = [], gd: Partial<Goods> = {};
    const add = (g: Good, c: number) => { gd[g] = (gd[g] ?? 0) + c; };
    const gold = Math.round(mobGold(n.lv) * unit * R.range(0.8, 1.2) * (1 + p.d.gold / 100));
    const count = tier === 2 ? 2 + (R.chance(0.45 * luck) ? 1 : 0) + (this.frenzy ? 1 : 0) : R.chance([0.045, 0.3][tier]! * luck) ? 1 : 0;
    const base = tier === 2 ? [0, 30, 45, 21, 4] : tier === 1 ? [30, 40, 22, 7, 1] : [60, 30, 9, 1, 0];
    for (let i = 0; i < count; i++) {
      const r = R.weigh(base.map((w, k) => [k, w * luck ** (k * 0.5) * (this.frenzy ? 1 + k * 0.25 : 1)] as const));
      it.push(rollItem(R, this.game.uid(), Math.max(1, Math.min(100, n.lv + R.between(-1, 1))), this.gate, r));
    }
    if (tier === 2) { add('crystal', 3 + R.int(4)); add('shard', 6 + R.int(5)); add('core', 1); if (R.chance(0.3)) add('box', 1); }
    else if (tier === 1) { if (R.chance(0.45)) add('crystal', 1 + R.int(2)); add('shard', 1 + R.int(3)); if (R.chance(0.3)) add('hp', 1); }
    else { if (R.chance(0.045 * luck)) add('crystal', 1); if (R.chance(0.09 * luck)) add('shard', 1); if (R.chance(0.055)) add('hp', 1); if (R.chance(0.04)) add('mp', 1); }
    this.game.give(p, { gold, it, gd, exp }, n.x, n.z);
  }
  private corpse(n: Npc, ms: number) {
    const c: Corpse = { id: this.id16(), k: n.kind, x: n.x, z: n.z, lv: n.lv, end: this.now + ms, tries: new Map() };
    this.corpses.set(c.id, c);
    this.bcast({ t: 'corpse', id: c.id, of: n.id, k: [...Object.keys(MOBS)].indexOf(n.kind), x: r2(n.x), z: r2(n.z), lv: n.lv, tier: n.tier, s: ms / 1000 });
  }
  private carve(p: Player, id: number, q: 0 | 1 | 2) {
    const c = this.corpses.get(id), h = p.hero;
    if (!c || !p.alive || dist2(p.x, p.z, c.x, c.z) > 30) return;
    const d = MOBS[c.k]!, max = carveTries(d.tier), used = c.tries.get(p.id) ?? 0;
    if (used >= max) return;
    c.tries.set(p.id, used + 1);
    const pity = p.pity.get(c.k) ?? 0, ok = Math.random() < carveChance(d.tier, p.d.carve, q === 2 ? 2 : q === 1 ? 1 : 0, pity, c.lv - h.level);
    if (!ok) { p.pity.set(c.k, pity + 1); p.push({ t: 'carve', id, ok: false, left: max - used - 1 }); return; }
    p.pity.set(c.k, 0); c.tries.set(p.id, max);
    h.tally.carve++;
    if (h.army.length >= armyCap(h.level)) { const s = 3 + d.grade * 3; h.goods.shard += s; p.sync('goods', 'tally'); p.push({ t: 'carve', id, ok: true, shard: s }); }
    else {
      const sh: Shadow = { u: this.game.uid(), k: c.k, g: d.grade, l: Math.min(c.lv, h.level + 3), x: 0, s: 0 };
      h.army.push(sh);
      const room = h.team.length < 10;
      if (room) h.team.push(sh.u);
      p.sync('army', 'team', 'tally');
      p.push({ t: 'carve', id, ok: true, sh, left: 0 });
      if (d.tier === 2) this.game.say(`${h.name} ฉลุเงา “${d.name}” ระดับ${GRADES[d.grade]!.name}สำเร็จ!`, 'good');
      if (room) this.deploy(p);
    }
    this.game.progress(p, 'carve', '', 1);
  }

  private win() {
    this.cleared = true; this.seal = null;
    const sec = Math.round((this.now - this.startAt) / 1000), live = this.live();
    for (const n of [...this.npcs.values()]) if (!n.own) { this.npcs.delete(n.id); n.gone = true; this.bcast({ t: 'rm', id: n.id, how: 'die' }); }
    const i = this.dun.rooms.length - 1;
    this.rooms.forEach((r, k) => { if (this.dun.rooms[k]!.kind === 'boss') r.s = 2; });
    this.bcast({ t: 'room', r: this.dun.rooms.findIndex((r) => r.kind === 'boss'), s: 2 }); void i;
    const rank = live.map((p) => ({ id: p.id, dmg: Math.round(p.score.dmg), taken: Math.round(p.score.taken), heal: Math.round(p.score.heal), kills: p.score.kills }));
    for (const p of live) {
      const h = p.hero, first = !h.clears[this.gate], best = !h.best[this.gate] || sec < h.best[this.gate]!;
      h.clears[this.gate] = (h.clears[this.gate] ?? 0) + 1;
      if (best) h.best[this.gate] = sec;
      if (p.down) this.revive(p, 0.5);
      p.sync('clears', 'best');
      p.push({ t: 'clear', sec, best, first, rank });
      if (first) this.game.give(p, { gold: Math.round(mobGold(this.lv) * 60), it: [], gd: { box: 1, core: 1 }, exp: 0 }, p.x, p.z, 'ปิดเกตครั้งแรก');
      this.game.progress(p, 'clear', this.gate, 1);
      this.game.daily(p, 'gate', 1);
      this.game.save(p);
    }
    this.game.say(`${live.map((p) => p.hero.name).join(', ')} ปิดเกต ${this.gate} “${this.g.name}” ได้ใน ${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`, 'system');
    this.endAt = this.now + 180000;
    this.game.gatesChanged();
  }

  // ---------------------------------------------------------------- ข้อความเฉพาะเกต
  override on(p: Player, m: Up) {
    if (!p.ready) return;
    if (m.t === 'carve') this.carve(p, m.id, m.q);
    else if (m.t === 'chest') this.chest(p, m.i);
    else if (m.t === 'rest') this.rest(p);
    else if (m.t === 'retry') this.retry();
    else super.on(p, m);
  }
  private chest(p: Player, i: number) {
    const c = this.dun.chests[i], t = this.taken[i];
    if (!c || !t || t.has(p.id) || !p.alive || dist2(p.x, p.z, c.x, c.z) > 14 || this.rooms[c.room]?.s !== 2) return;
    t.add(p.id);
    const R = this.rng, n = 1 + (R.chance(0.4) ? 1 : 0), it: Item[] = [];
    for (let k = 0; k < n; k++) it.push(rollItem(R, this.game.uid(), Math.max(1, this.lv + R.between(0, 2)), this.gate, R.weigh([[1, 40], [2, 42], [3, 15], [4, 3]] as const)));
    p.push({ t: 'chest', i });
    this.game.give(p, { gold: Math.round(mobGold(this.lv) * R.range(14, 24)), it, gd: { crystal: 1 + R.int(3), hp: 1 + R.int(2), shard: 2 + R.int(3) }, exp: 0 }, c.x, c.z, 'หีบสมบัติ');
  }
  private rest(p: Player) {
    const s = this.dun.shrine;
    if (!p.alive || dist2(p.x, p.z, s.x, s.z) > 16) return;
    this.check = s.room;
    for (const q of this.live()) { if (q.down) this.revive(q, 1); q.hp = q.d.hp; q.mp = q.d.mp; q.freeRise = true; }
    this.bcast({ t: 'zn', id: this.id16(), k: 'rest', x: r2(s.x), z: r2(s.z), r: 6, s: 2, own: p.id });
    this.bcast({ t: 'say', m: 'โคมไฟพักสว่างขึ้น: ฟื้นเต็มทั้งทีม และเป็นจุดเริ่มใหม่ถ้าล้มหมด', k: 'good' });
  }
  private retry() {
    if (!this.wiped || this.now - this.wipeAt < 800) return;
    this.wiped = false; this.seal = null; this.boss = null;
    for (const n of [...this.npcs.values()]) if (!n.own) { n.gone = true; this.npcs.delete(n.id); this.bcast({ t: 'rm', id: n.id, how: 'gone' }); }
    this.rooms.forEach((r, i) => { if (r.s === 1) { r.s = 0; r.mobs.clear(); r.w = 0; r.next = 0; this.bcast({ t: 'room', r: i, s: 0 }); } });
    const c = this.dun.rooms[this.check]!, s = this.check ? c : this.dun.spawn;
    for (const p of this.live()) {
      p.freeRise = true; this.revive(p, 1); p.mp = p.d.mp;
      const a = p.id * 0.9; p.place(s.x + Math.sin(a) * 1.4, s.z + Math.cos(a) * 1.4, 0);
      this.bcast({ t: 'tp', id: p.id, x: r2(p.x), z: r2(p.z), y: 0, how: 'go' });
      this.dismiss(p); this.packs.delete(p.id); this.deploy(p);
    }
    this.game.gatesChanged();
  }
  protected override onDown(p: Player) { this.bcast({ t: 'say', m: `${p.hero.name} ล้มแล้ว เข้าไปดึงขวัญกลับมา!`, k: 'bad' }); }
}
