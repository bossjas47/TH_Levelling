/** กติกาการรบทั้งหมด: ผู้เล่น ทหารเงา มอนสเตอร์ บอส (เซิร์ฟเวอร์เป็นคนคิดความเสียหาย) */
import { type ActSlot, type BuffId, type DebuffId, DODGE, DOMAIN, type Extra, type Hit } from '../../shared/data/classes.ts';
import { GOODS } from '../../shared/data/items.ts';
import { type AtkMeta, slamOf } from '../../shared/data/mobs.ts';
import { TITLES } from '../../shared/data/quests.ts';
import { fieldCap, type Order, REFORM_SEC, reformCost, type Shadow, shadowStats } from '../../shared/data/shadows.ts';
import { armour, expectHp } from '../../shared/data/stats.ts';
import type { Collider } from '../../shared/collide.ts';
import { actOf, actSpeed, exMult, hitAt, unlocked } from '../../shared/hero.ts';
import { D, type Down, MV, type SnapUnit, ST, type Up } from '../../shared/net.ts';
import { angDiff, clamp, dist2, turnTo, yawTo } from '../../shared/rng.ts';
import { inShape, reachOf, type Shape } from '../../shared/shapes.ts';
import { type Body, Npc, r2 } from './npc.ts';
import type { Cast, Player } from './player.ts';
import { Zone } from './zone.ts';

const rnd = Math.random;
/** ในลานประลอง ทหารเงาตีผู้เล่นคนอื่นแรงกว่าตัวคูณปกติเท่านี้ */
const SHADE = 2.2;
const rr = (a: number, b: number) => a + (b - a) * rnd();
interface Shot { src: Npc; x: number; z: number; dx: number; dz: number; speed: number; range: number; r: number; amt: number; t0: number; seen: Set<number>; carry: boolean; kb: number }
interface Field { id: number; own: Player; k: string; x: number; z: number; r: number; end: number; every: number; next: number; amt: number; heal: number; slow: number; deb?: DebuffId }
interface Pack { p: Player; order: Order; ox: number; oz: number; tg: number; back: { s: Shadow; at: number }[] }

export abstract class Battle extends Zone {
  abstract readonly col: Collider;
  readonly npcs = new Map<number, Npc>();
  protected packs = new Map<number, Pack>();
  private tasks: { at: number; fn: () => void }[] = [];
  private shots: Shot[] = [];
  protected fields: Field[] = [];
  private batch: [number, number, number, number][] = [];
  private nextId = 16;
  /** ตัวคูณความเสียหายระหว่างผู้เล่นด้วยกัน */ protected pvp = 1;
  /** ตัวคูณการฟื้นเลือดจากสกิล */ protected cure = 1;

  // ---------------------------------------------------------------- จุดที่แต่ละโหมดกำหนดเอง
  protected onNpcDeath(_n: Npc, _by: Player | null) {}
  protected onNpcHurt(_n: Npc) {}
  protected onDown(_p: Player) {}
  protected summon(_n: Npc, _m: AtkMeta & { what?: string }) {}
  protected frozen() { return false; }
  /** จุดที่เงาลำดับนี้ต้องไปยืนยึดตอนบอสตั้งเกราะ */
  protected sealAt(_slot: number): { x: number; z: number } | null { return null; }
  protected ghostStats(p: Player, s: Shadow) { return shadowStats(s, p.d.might); }
  protected ghostLimit(p: Player) { return fieldCap(this.players.size, p.hero.level, p.d.slots); }
  hostile(a: number, b: number) { return a !== b; }

  id16() { do { this.nextId = this.nextId >= 65000 ? 16 : this.nextId + 1; } while (this.npcs.has(this.nextId)); return this.nextId; }
  after(at: number, fn: () => void) { this.tasks.push({ at, fn }); }

  protected *units(): Iterable<SnapUnit> {
    for (const p of this.players.values()) if (p.ready) yield { id: p.id, x: p.x, z: p.z, yaw: p.yaw, st: p.down ? MV.down : p.mv, hp: p.hp / p.d.hp };
    for (const n of this.npcs.values()) yield { id: n.id, x: n.x, z: n.z, yaw: n.yaw, st: n.st, hp: n.hp / n.hpMax };
  }
  protected unitCount() { let c = this.npcs.size; for (const p of this.players.values()) if (p.ready) c++; return c; }

  // ---------------------------------------------------------------- วงรอบหลัก
  step(dt: number) {
    const now = this.now;
    if (this.tasks.length) {
      const due = this.tasks.filter((t) => t.at <= now);
      if (due.length) { this.tasks = this.tasks.filter((t) => t.at > now); due.sort((a, b) => a.at - b.at); for (const t of due) t.fn(); }
    }
    if (!this.frozen()) {
      for (const n of this.npcs.values()) if (n.alive) this.think(n, dt);
      this.spread();
    }
    this.stepShots();
    this.stepFields();
    for (const p of this.players.values()) this.stepPlayer(p, dt);
    for (const k of this.packs.values()) this.stepPack(k);
    if (this.batch.length) { this.bcast({ t: 'd', l: this.batch }); this.batch = []; }
  }

  private stepPlayer(p: Player, dt: number) {
    if (!p.ready) return;
    const now = this.now, d = p.d;
    if (p.alive) {
      p.mp = Math.min(d.mp, p.mp + d.regenMp * dt);
      let r = d.regenHp * d.hp;
      const rg = p.val('regen', now);
      if (rg) r += rg;
      if (now < p.regenEnd) r += p.regenPool;
      if (now - p.lastHurt > 6000 && this.calm()) r += d.hp * 0.035;
      p.hp = Math.min(d.hp, p.hp + r * dt);
      const max = d.dodges;
      if (p.rolls < max && now >= p.rollAt) { p.rolls++; p.rollAt = now + DODGE.recharge * 1000; }
    }
    if (p.shield > 0 && now > p.shieldEnd) p.shield = 0;
    if (p.inv.length && p.inv[0]![1] < now - 1500) p.inv.shift();
    if (p.casts.length && p.casts[0]!.t0 < now - 9000) p.casts.shift();
    const k = `${Math.ceil(p.hp)},${d.hp},${Math.floor(p.mp)},${d.mp},${Math.floor(p.ult)},${Math.ceil(p.shield)}`;
    if (k !== p.lastV) { p.lastV = k; p.push({ t: 'v', hp: Math.ceil(p.hp), mx: d.hp, mp: Math.floor(p.mp), mm: d.mp, u: Math.floor(p.ult), sh: Math.ceil(p.shield) }); }
  }
  /** ไม่มีศัตรูตื่นอยู่ */
  protected calm() { for (const n of this.npcs.values()) if (!n.own && n.alive) return false; return true; }

  // ---------------------------------------------------------------- คำสั่งจากผู้เล่น
  override on(p: Player, m: Up) {
    if (!p.ready) return;
    switch (m.t) {
      case 'cast': this.cast(p, m); break;
      case 'hit': this.hit(p, m); break;
      case 'dodge': this.dodge(p, m.y, m.at); break;
      case 'use': this.use(p, m.g); break;
      case 'order': this.order(p, m.o, m.tg, m.p); break;
      case 'lift': this.lift(p, m.id); break;
      case 'rise': this.rise(p, !!m.wake); break;
      case 'swap': this.swap(p, m.id); break;
      case 'domain': this.domain(p); break;
      default:
    }
  }
  /** เวลาที่ผู้เล่นอ้าง จำกัดไม่ให้ย้อนเกินจริง */
  private claim(p: Player, at: number) { return clamp(at, this.now - Math.min(350, p.owl * 2 + 90), this.now + 40); }

  protected cast(p: Player, m: Extract<Up, { t: 'cast' }>) {
    if (!p.alive || this.frozen()) return;
    const a = m.a, now = this.now;
    if (a[0] === 's' && !unlocked(p.hero.level, a)) return;
    const act = actOf(p.hero, a, p.d.cdr);
    if (a === 'ult') { if (!unlocked(p.hero.level, 'ult') || p.ult < 99.5) return; p.ult = 0; }
    else if (a[0] === 's') {
      if ((p.cds.get(a) ?? 0) > now + 300 || p.mp < act.mp - 1) { p.lastV = ''; return; }
      p.mp = Math.max(0, p.mp - act.mp);
      if (!(p.d.perks.has('echo') && rnd() < 0.15)) p.cds.set(a, now + act.cd * 1000);
    } else if ((p.cds.get('atk') ?? 0) > now + 220) return;
    const t0 = this.claim(p, m.at), sp = actSpeed(a, p.d.aspd * (p.has('haste', now) ? 1.15 : 1));
    if (a[0] === 'a') p.cds.set('atk', t0 + (act.meta.cancel * 1000) / sp);
    const px = m.p?.[0] ?? p.x, pz = m.p?.[1] ?? p.z;
    const veil = p.has('veil', now) && (a === 'ult' || act.hits.length > 0 || a[0] === 'a');
    const c: Cast = { n: m.n, a, t0, sp, x: p.x, z: p.z, yaw: m.y, px, pz, done: new Map(), hits: 0, veil, edge: p.val('edge', now), gain: 0 };
    p.casts.push(c);
    if (veil) { p.buffs.delete('veil'); this.bcast({ t: 'buf', id: p.id, b: 'veil', s: 0 }); }
    p.yaw = m.y;
    this.bcast({ t: 'cast', id: p.id, a, y: r2(m.y), p: m.p, at: Math.round(t0), sp: r2(sp) }, p);
    if (act.def?.iv && act.meta.move) p.inv.push([t0 + (act.meta.move[1] * 1000) / sp - 40, t0 + (act.meta.move[2] * 1000) / sp + 80, false]);
    if (a === 'ult') p.inv.push([t0, t0 + (act.meta.cancel * 1000) / sp, false]);
    const fire = t0 + ((act.meta.hits[0] ?? 0.2) * 1000) / sp;
    for (const e of act.ex) if (e.k !== 'debuff' && e.k !== 'chain') this.after(fire, () => { if (p.zone === this && (p.alive || a === 'ult')) this.extra(p, c, e, exMult(p.hero, a)); });
  }

  /** ผลเสริมของสกิล (บัฟ วงพื้น รักษา ยั่วยุ ปลุก) */
  private extra(p: Player, c: Cast, e: Extra, mul: number) {
    const now = this.now;
    switch (e.k) {
      case 'buff': {
        const who = e.who === 'team' ? this.allies(p, e.r ?? 15) : [p];
        for (const q of who) {
          if (!q.alive) continue;
          if (e.id === 'barrier' || e.id === 'shield') { const v = q.d.hp * e.v * (e.who === 'team' ? p.d.heal : 1) * (this.kind === 'duel' && q !== p ? 0.5 : 1); if (v >= q.shield || now > q.shieldEnd) { q.shield = v; q.shieldEnd = now + e.sec * 1000; } }
          else if (e.id === 'regen') q.buffs.set('regen', { v: p.d.atk * e.v * mul * p.d.heal * this.healCut(q !== p) * 0.35, end: now + e.sec * 1000 });
          else q.buffs.set(e.id, { v: e.v, end: now + e.sec * 1000 });
          this.bcast({ t: 'buf', id: q.id, b: e.id, s: e.sec });
        }
        break;
      }
      case 'zone': {
        const x = e.at === 'self' ? c.x : c.px, z = e.at === 'self' ? c.z : c.pz;
        const f: Field = { id: this.id16(), own: p, k: e.id, x, z, r: e.r, end: now + e.sec * 1000 + 40, every: e.every * 1000, next: now + (e.id === 'arrows' ? 350 : 100), amt: (e.m ?? 0) * mul, heal: (e.heal ?? 0) * mul, slow: e.slow ?? 0, deb: e.id === 'fire' ? 'burn' : undefined };
        this.fields.push(f);
        this.bcast({ t: 'zn', id: f.id, k: f.k, x: r2(x), z: r2(z), r: r2(e.r), s: e.sec, own: p.id });
        break;
      }
      case 'heal': for (const q of this.allies(p, e.r)) this.heal(q, p.d.atk * e.m * mul * p.d.heal * 0.55, p); for (const n of this.npcs.values()) if (n.own && !this.hostile(n.team, p.team) && dist2(n.x, n.z, p.x, p.z) < e.r * e.r) n.hp = Math.min(n.hpMax, n.hp + n.hpMax * 0.25); break;
      case 'taunt': for (const n of this.npcs.values()) if (this.hostile(n.team, p.team) && dist2(n.x, n.z, p.x, p.z) < (e.r + n.r) ** 2) { n.tauntBy = p; n.tauntEnd = now + e.sec * 1000 * (n.tier === 2 ? 0.6 : 1); n.scanAt = 0; } break;
      case 'revive': for (const q of this.allies(p, e.r, true)) if (q.down) { this.revive(q, e.hp); p.score.heal += q.d.hp * e.hp; } break;
      case 'cleanse': for (const q of this.allies(p, e.r)) { q.regenEnd = Math.max(q.regenEnd, 0); } break;
      default:
    }
  }
  /** ในลานประลองฟื้นเลือดได้น้อย และฟื้นให้เพื่อนได้น้อยกว่าฟื้นให้ตัวเอง */
  private healCut(mate = false) { return this.kind !== 'duel' ? 1 : mate ? 0.03 : 0.085; }
  private allies(p: Player, r: number, fallen = false) {
    return this.live().filter((q) => !this.hostile(q.team, p.team) && (fallen || q.alive) && dist2(q.x, q.z, p.x, p.z) < r * r);
  }
  heal(q: Player, v: number, by: Player | null) {
    v *= this.cure;
    if (!q.alive) return;
    v *= this.healCut(!!by && by !== q);
    const a = Math.min(q.d.hp - q.hp, v);
    q.hp += a;
    if (by) by.score.heal += a;
    if (v > q.d.hp * (this.kind === 'duel' ? 0.002 : 0.01)) this.batch.push([q.id, Math.round(v), D.heal, by?.id ?? 0]);
  }

  protected hit(p: Player, m: Extract<Up, { t: 'hit' }>) {
    const c = p.casts.find((q) => q.n === m.n), now = this.now;
    if (!c || this.frozen()) return;
    const act = actOf(p.hero, c.a, p.d.cdr), times = act.meta.hits, H = hitAt(act.hits, m.h);
    if (!H || m.h < 0 || m.h >= Math.max(times.length, 1)) return;
    const at = c.t0 + ((times[m.h] ?? 0.2) * 1000) / c.sp, fly = H.s.k === 'proj' ? (H.s.range / H.s.speed) * 1000 : 0;
    if (now < at - 200 || now > at + 1300 + fly) return;
    let seen = c.done.get(m.h);
    if (!seen) { seen = new Set(); c.done.set(m.h, seen); }
    const reach = reachOf(H.s) + 3 + Math.abs(act.meta.move?.[0] ?? 0) * 0.5;
    const px = m.p?.[0] ?? c.px, pz = m.p?.[1] ?? c.pz;
    const list: Body[] = [];
    const cap = H.s.k === 'proj' && (H.s.n ?? 1) > 1 ? 3 : 1, times2 = new Map<number, number>();
    for (const id of m.e.slice(0, 40)) {
      const u: Body | undefined = this.npcs.get(id) ?? (id <= 7 ? this.players.get(id) : undefined);
      if (!u || !u.alive || !this.hostile(u.team, p.team)) continue;
      const k = times2.get(id) ?? (seen.has(id) ? cap : 0);
      if (k >= cap) continue;
      const d2 = Math.min(dist2(p.x, p.z, u.x, u.z), dist2(c.x, c.z, u.x, u.z));
      if (d2 > (reach + u.r) ** 2) continue;
      if (H.s.k === 'point' && dist2(px, pz, u.x, u.z) > (H.s.r + u.r + 1.8) ** 2) continue;
      times2.set(id, k + 1);
      list.push(u);
    }
    for (const id of times2.keys()) seen.add(id);
    if (list.length && this.kind === 'gate') this.game.daily(p, 'hit', list.length);
    const debs = act.ex.filter((e): e is Extract<Extra, { k: 'debuff' }> => e.k === 'debuff');
    for (const u of list) this.land(p, c, H, u, debs, px, pz);
    const chain = act.ex.find((e): e is Extract<Extra, { k: 'chain' }> => e.k === 'chain');
    if (chain && list[0] && m.h === 0) this.chain(p, c, H, list[0], chain.n, chain.r);
  }

  /** สายฟ้าชิ่ง */
  private chain(p: Player, c: Cast, H: Hit, from: Body, n: number, r: number) {
    const ids = [from.id], used = new Set([from.id]);
    let cur = from;
    for (let i = 0; i < n; i++) {
      let best: Npc | null = null, bd = r * r;
      for (const u of this.npcs.values()) if (u.alive && this.hostile(u.team, p.team) && !used.has(u.id)) { const d = dist2(cur.x, cur.z, u.x, u.z); if (d < bd) { bd = d; best = u; } }
      if (!best) break;
      used.add(best.id); ids.push(best.id);
      const b = best;
      this.after(this.now + 60 * (i + 1), () => { if (b.alive) this.land(p, c, { ...H, m: H.m * 0.7, st: H.st * 0.6 }, b, [], b.x, b.z); });
      cur = best;
    }
    if (ids.length > 1) this.bcast({ t: 'arc', own: p.id, l: ids });
  }

  /** การโจมตีของผู้เล่นเข้าเป้าหนึ่งตัว */
  private land(p: Player, c: Cast, H: Hit, u: Body, debs: Extract<Extra, { k: 'debuff' }>[], px: number, pz: number) {
    const now = this.now, d = p.d;
    let v = d.atk * H.m * (1 + p.val('rage', now) + (p.has('stance', now) ? 0.15 : 0) + c.edge + p.val('focus', now)) * rr(0.94, 1.06), fl = 0;
    if (c.edge && c.hits === 0 && p.has('edge', now) && p.buffs.get('edge')!.v >= 0.49) p.buffs.delete('edge');
    if (c.veil) v *= 1.6;
    if (c.veil || rnd() < d.crit) { v *= d.critDmg; fl |= D.crit; }
    c.hits++;
    if (u instanceof Npc) {
      if (u.immune) { this.batch.push([u.id, 0, D.immune, p.id]); return; }
      if (u.tier === 2 && !u.own) v *= 1 + d.boss;
      if (d.perks.has('execute') && u.hp < u.hpMax * 0.25) v *= 1.2;
      const vs = TITLES.find((t) => t.id === p.hero.title)?.vs;
      if (vs && vs[0] === u.def.gate) v *= 1 + vs[1] / 100;
      const mk = u.deb.get('mark');
      if (mk && mk.end > now) v *= 1 + mk.v;
      const g = clamp(c.a === 'ult' ? 0 : u.own ? 0.25 : u.tier === 0 ? 0.9 : 1.35, 0, Math.max(0, 9 - c.gain)); // ตีทหารเงาได้เกจน้อย ไม่งั้นท่าวงกว้างได้เปรียบเกินไปในลานประลอง
      c.gain += g; p.ult = Math.min(100, p.ult + g * d.ult);
      const from = H.s.k === 'point' ? { x: px, z: pz } : p;
      this.hurtNpc(u, v, { by: p, src: p.id, fl, st: H.st * d.stagger, kb: H.kb, up: H.up, pull: H.pull, from });
      for (const e of debs) if (u.alive) this.debuff(u, e.id, e.sec, e.id === 'bleed' || e.id === 'burn' ? d.atk * e.v * exMult(p.hero, c.a) : e.v, p);
      if (this.npcs.size && d.steal + (p.has('stance', now) ? 0.06 : 0) > 0) p.hp = Math.min(d.hp, p.hp + Math.min(d.hp * 0.04, v * (d.steal + (p.has('stance', now) ? 0.06 : 0)) * 0.25));
    } else {
      const q = u as Player;
      const seen = now - p.owl - 100;
      if (q.invAt(seen) || q.invAt(now)) { this.batch.push([q.id, 0, D.dodge, p.id]); return; }
      const g = Math.min(1.2, Math.max(0, 7 - c.gain));
      c.gain += g; p.ult = Math.min(100, p.ult + g * d.ult);
      this.hurtPlayer(q, v * this.pvp * (c.a === 'ult' ? 0.6 : 1), { id: p.id, lv: p.hero.level, x: p.x, z: p.z }, now, fl, p);
      if (H.kb && q.alive) { const y = yawTo(q.x - p.x, q.z - p.z), e = this.col.slide(q.x, q.z, y, Math.min(2, H.kb), q.r); this.bcast({ t: 'kb', id: q.id, x: r2(e.x), z: r2(e.z) }); }
    }
  }

  debuff(n: Npc, id: DebuffId, sec: number, v: number, src: Player | null) {
    const now = this.now, boss = n.tier === 2;
    if (boss && (id === 'stun' || id === 'root')) { n.poise -= n.def.poise * 0.12 * (n.firmEnd > now ? 0.2 : 1); return; }
    if (n.tier === 1 && (id === 'stun' || id === 'root')) sec *= 0.5;
    if (boss && id === 'slow') v *= 0.4;
    const o = n.deb.get(id);
    n.deb.set(id, { v: o && o.end > now ? Math.max(o.v, v) : v, end: now + sec * 1000, src, next: o && o.end > now ? o.next : now + 500 });
    if (id === 'stun') { n.act = null; }
    this.bcast({ t: 'buf', id: n.id, b: id, s: r2(sec) });
  }

  /** ความเสียหายเข้ามอนหรือทหารเงา */
  hurtNpc(n: Npc, v: number, o: { by?: Player | null; src: number; fl?: number; st?: number; kb?: number; up?: boolean; pull?: boolean; from?: { x: number; z: number }; dot?: boolean }) {
    if (!n.alive || n.st === ST.hidden) return;
    const now = this.now;
    if (n.immune) { this.batch.push([n.id, 0, D.immune, o.src]); return; }
    const lvG = n.own ? 0 : clamp((n.lv - (o.by?.hero.level ?? n.lv)) * 0.02, -0.2, 0.4);
    v *= (1 - n.dr) * (1 - lvG);
    if (n.stagEnd > now && n.tier > 0) v *= 1.28;
    if (n.affix.includes('iron')) v *= 0.75;
    if (n.soft) v *= n.soft;
    v = Math.max(1, Math.round(v));
    n.hp -= v;
    n.hurtBy = o.src;
    if (o.by) { n.credit.set(o.by.id, (n.credit.get(o.by.id) ?? 0) + v); o.by.score.dmg += v; }
    this.batch.push([n.id, v, (o.fl ?? 0) | (o.dot ? D.dot : 0), o.src]);
    if (n.hp <= 0) { this.kill(n, o.by ?? null); return; }
    if (!n.tg && o.by) n.tg = o.by;
    if (o.st && n.stagEnd <= now) {
      n.poise -= o.st * (n.affix.includes('iron') ? 0.6 : 1) * (n.firmEnd > now ? 0.2 : 1);
      if (n.poise <= 0) {
        n.poise = n.poiseMax;
        const s = n.tier === 2 ? 4.6 : n.tier === 1 ? 2.2 : 0.5;
        this.stagger(n, s);
      }
    }
    if ((o.kb || o.pull) && o.from && n.tier < 2) {
      const w = n.tier === 1 ? 0.3 : 1;
      if (o.pull) { const d = Math.sqrt(dist2(n.x, n.z, o.from.x, o.from.z)), g = Math.min(Math.max(0, d - 1.4), 5) * w; if (g > 0.2) this.shove(n, yawTo(o.from.x - n.x, o.from.z - n.z), g, false); }
      else this.shove(n, yawTo(n.x - o.from.x, n.z - o.from.z), (o.kb ?? 0) * w, !!o.up && n.tier === 0);
      if (o.up && n.tier === 0 && n.stagEnd < now + 700) this.stagger(n, 0.8);
    }
    this.onNpcHurt(n);
  }
  stagger(n: Npc, s: number) {
    n.stagEnd = this.now + s * 1000; n.act = null; n.st = ST.stagger;
    if (n.tier) n.firmEnd = n.stagEnd + (n.tier === 2 ? 9000 : 4000);
    n.cdAt = Math.max(n.cdAt, n.stagEnd + 250);
    this.shots = this.shots.filter((q) => !(q.carry && q.src === n));
    this.bcast({ t: 'stag', id: n.id, s: r2(s), big: n.tier > 0 ? 1 : undefined });
  }
  private shove(n: Npc, yaw: number, d: number, up: boolean) {
    const e = this.col.slide(n.x, n.z, yaw, d, n.r);
    n.kb = { dx: e.x - n.x, dz: e.z - n.z, end: this.now + 160, last: 0 };
    if (up) this.bcast({ t: 'kb', id: n.id, x: r2(e.x), z: r2(e.z), up: 1 });
  }

  kill(n: Npc, by: Player | null) {
    n.hp = 0; n.st = ST.dead; n.gone = true; n.act = null;
    this.npcs.delete(n.id);
    this.shots = this.shots.filter((q) => !(q.carry && q.src === n));
    this.bcast({ t: 'rm', id: n.id, how: n.own ? 'fade' : 'die' });
    if (n.own) {
      const k = this.packs.get(n.own.id);
      if (k && n.sh) k.back.push({ s: n.sh, at: this.now + REFORM_SEC * 1000 * (n.own.d.perks.has('shadowRush') ? 0.5 : 1) });
    } else {
      if (n.affix.includes('burst')) {
        const x = n.x, z = n.z, amt = expectHp(n.lv) * 0.16, H = this.now + 900;
        this.bcast({ t: 'zn', id: this.id16(), k: 'boom', x: r2(x), z: r2(z), r: 3.4, s: 0.9, own: 0 });
        this.strike(n, H, (a, b, r) => dist2(a, b, x, z) < (3.4 + r) ** 2, amt, 1.5);
      }
      if (by) { by.score.kills++; by.ult = Math.min(100, by.ult + (n.tier ? 6 : 1.6) * by.d.ult); }
    }
    this.onNpcDeath(n, by);
  }

  // ---------------------------------------------------------------- ผู้เล่นโดนตี
  hurtPlayer(p: Player, amt: number, src: { id: number; lv: number; x: number; z: number }, H: number, fl = 0, by: Player | null = null) {
    if (!p.alive || !p.ready) return;
    const now = this.now, d = p.d, iv = p.invAt(H);
    if (iv) {
      const roll = p.inv.find((q) => q[2] && H >= q[0] - 20 && H <= q[1]);
      if (iv === 2 && roll) {
        roll[0] -= 1e6; // นับครั้งเดียวต่อการม้วน
        this.batch.push([p.id, 0, D.perfect, src.id]);
        p.buffs.set('focus', { v: 0.25, end: now + 3000 });
        p.ult = Math.min(100, p.ult + 7 * d.ult);
        p.rolls = Math.min(d.dodges, p.rolls + 1);
        if (d.perks.has('dodgeHeal')) this.heal(p, d.hp * 0.06, null);
        this.bcast({ t: 'buf', id: p.id, b: 'focus', s: 3 });
        if (this.kind === 'gate') { p.hero.tally.perfect++; p.dirty = true; }
        p.inv.push([roll[0] + 1e6, roll[1], false]);
      } else this.batch.push([p.id, 0, D.dodge, src.id]);
      return;
    }
    let v = amt * rr(0.94, 1.06) * (1 - armour(d.def * (1 + p.val('fort', now)), src.lv)) * (1 - d.guard);
    if (p.has('stance', now)) v *= 1 - p.val('stance', now);
    if (p.has('rage', now)) v *= 1.1;
    if (d.perks.has('lastStand') && p.hp < d.hp * 0.3) v *= 0.75;
    if (p.has('guard', now) && Math.abs(angDiff(yawTo(src.x - p.x, src.z - p.z), p.yaw)) < 1.75) {
      v *= 1 - p.val('guard', now); fl |= D.block;
      p.ult = Math.min(100, p.ult + 4);
      p.buffs.set('edge', { v: 0.5, end: now + 3500 });
      this.bcast({ t: 'buf', id: p.id, b: 'edge', s: 3.5 });
      const a = this.npcs.get(src.id);
      if (a && this.hostile(a.team, p.team)) { a.poise -= 16; if (a.poise <= 0) { a.poise = a.poiseMax; this.stagger(a, a.tier === 2 ? 4.6 : 1.6); } }
    }
    v = Math.max(1, Math.round(v));
    if (p.shield > 0) { const s = Math.min(Math.ceil(p.shield), v); p.shield = Math.max(0, p.shield - s); v -= s; fl |= D.shield; }
    p.lastHurt = now;
    p.hp -= v; p.score.taken += v;
    if (by) by.score.dmg += v;
    p.ult = Math.min(100, p.ult + (v / d.hp) * 34 * d.ult);
    this.batch.push([p.id, v, fl, src.id]);
    const n = this.npcs.get(src.id);
    if (n?.affix.includes('leech')) n.hp = Math.min(n.hpMax, n.hp + n.hpMax * 0.03);
    if (p.hp <= 0) {
      if (d.perks.has('undying') && now > p.undyingAt) { p.undyingAt = now + 180000; p.hp = d.hp * 0.25; p.inv.push([now, now + 1500, false]); p.say('ด้ายสุดท้ายไม่ขาด: รอดตาย!', 'good'); return; }
      p.hp = 0; p.down = true; p.downAt = now; p.mv = MV.down; p.casts.length = 0; p.buffs.clear(); p.shield = 0;
      if (this.kind === 'gate') { p.hero.tally.deaths++; p.dirty = true; }
      this.bcast({ t: 'fall', id: p.id, free: p.freeRise });
      this.onDown(p);
    }
  }
  revive(p: Player, f: number) {
    if (!p.down) return;
    if (this.kind === 'duel') { if (!p.freeRise) return; p.freeRise = false; f = Math.min(f, 0.22); } // ลานประลอง: ปลุกได้คนละครั้งต่อยก
    p.down = false; p.hp = Math.round(p.d.hp * f); p.mv = 0; p.lastHurt = this.now;
    p.inv.push([this.now, this.now + 1800, false]);
    this.bcast({ t: 'wake', id: p.id, hp: p.hp });
  }
  private lift(p: Player, id: number) {
    const q = this.players.get(id);
    if (!p.alive || !q || !q.down || this.hostile(q.team, p.team) || dist2(p.x, p.z, q.x, q.z) > 16) return;
    this.revive(q, 0.4);
  }
  protected rise(p: Player, wake: boolean) {
    if (!p.down || this.kind === 'duel' || this.now - p.downAt < 900) return;
    if (!wake && p.freeRise) { p.freeRise = false; this.revive(p, 0.45); return; }
    if (wake && p.hero.goods.wake > 0) { p.hero.goods.wake--; p.sync('goods'); this.revive(p, 0.6); }
  }

  /** ตีเป็นพื้นที่: ผู้เล่นตรวจย้อนเวลาให้ตรงกับที่เห็นบนจอ เงาและมอนตรวจทันที */
  strike(src: Npc, H: number, test: (x: number, z: number, r: number) => boolean, amt: number, kb = 0) {
    for (const p of this.players.values()) {
      if (!this.hostile(src.team, p.team)) continue;
      this.after(H + Math.min(250, p.owl) + 30, () => {
        if (p.zone !== this || !p.alive || !p.ready) return;
        const q = p.at(H);
        if (!test(q.x, q.z, p.r * 0.7)) return;
        this.hurtPlayer(p, src.own ? amt * this.pvp * SHADE : amt, src, H, 0, src.own);
        if (kb && p.alive && !p.invAt(H)) { const e = this.col.slide(p.x, p.z, yawTo(p.x - src.x, p.z - src.z), kb, p.r); this.bcast({ t: 'kb', id: p.id, x: r2(e.x), z: r2(e.z) }); }
      });
    }
    this.after(H, () => {
      let c = 0;
      for (const n of [...this.npcs.values()]) {
        if (!n.alive || n === src || !this.hostile(src.team, n.team) || !test(n.x, n.z, n.r)) continue;
        if (src.own && ++c > 5) break;
        this.hurtNpc(n, src.own ? amt : amt * 0.75, { by: src.own, src: src.id, st: src.own ? 5 + src.tier * 5 : 6 });
      }
    });
  }

  // ---------------------------------------------------------------- ม้วนหลบ ของใช้ สลับที่
  private dodge(p: Player, y: number, at: number) {
    if (!p.alive || p.rolls < 1) return;
    if (p.rolls >= p.d.dodges) p.rollAt = this.now + DODGE.recharge * 1000;
    p.rolls--;
    const t = this.claim(p, at);
    p.inv.push([t, t + DODGE.iframe * 1000, true]);
    this.bcast({ t: 'dodge', id: p.id, y: r2(y) }, p);
    if (this.kind === 'gate' && !this.calm()) this.game.daily(p, 'dodge', 1);
  }
  protected use(p: Player, g: string) {
    const h = p.hero, now = this.now;
    if (!p.alive || now < p.potAt || this.kind === 'duel') return;
    if (g === 'hp' && h.goods.hp > 0 && p.hp < p.d.hp) { h.goods.hp--; p.regenPool = (p.d.hp * 0.45) / 2; p.regenEnd = now + 2000; }
    else if (g === 'mp' && h.goods.mp > 0 && p.mp < p.d.mp) { h.goods.mp--; p.mp = Math.min(p.d.mp, p.mp + p.d.mp * 0.6); }
    else if (g === 'full' && h.goods.full > 0) { h.goods.full--; p.hp = p.d.hp; p.mp = p.d.mp; p.say(`ใช้${GOODS.full.name}`, 'good'); }
    else return;
    p.potAt = now + 2500;
    this.bcast({ t: 'emote', id: p.id, e: `drink:${g}` });
    p.sync('goods');
  }
  private swap(p: Player, id?: number) {
    if (!p.alive || this.now < p.swapAt || this.frozen()) return;
    const mine = [...this.npcs.values()].filter((n) => n.own === p && n.alive && n.st !== ST.hidden);
    const g = mine.find((n) => n.id === id) ?? mine.sort((a, b) => dist2(b.x, b.z, p.x, p.z) - dist2(a.x, a.z, p.x, p.z))[0];
    if (!g) return;
    p.swapAt = this.now + 7500;
    const x = p.x, z = p.z;
    p.place(g.x, g.z); g.x = x; g.z = z; g.act = null;
    p.inv.push([this.now - 20, this.now + 450 + p.owl * 2, false]);
    this.bcast({ t: 'tp', id: p.id, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), how: 'swap' });
    this.bcast({ t: 'tp', id: g.id, x: r2(x), z: r2(z), y: r2(g.yaw), how: 'swap' });
  }
  private domain(p: Player) {
    const now = this.now;
    if (!p.alive || !unlocked(p.hero.level, 'domain') || (p.cds.get('domain') ?? 0) > now || p.mp < DOMAIN.mp || this.frozen()) return;
    p.mp -= DOMAIN.mp; p.cds.set('domain', now + DOMAIN.cd * 1000);
    this.fields.push({ id: this.id16(), own: p, k: 'domain', x: p.x, z: p.z, r: DOMAIN.r, end: now + DOMAIN.sec * 1000, every: 500, next: now + 500, amt: 0, heal: 0, slow: 0.25 });
    this.bcast({ t: 'domain', id: p.id, x: r2(p.x), z: r2(p.z), s: DOMAIN.sec });
    const k = this.packs.get(p.id);
    if (k) for (const b of k.back) b.at = now + 300;
  }
  /** กำลังเสริมจากม่านของเจ้าของ */
  private inDomain(n: Npc) { for (const f of this.fields) if (f.k === 'domain' && n.own && f.own.team === n.team && dist2(f.x, f.z, n.x, n.z) < f.r * f.r) return true; return false; }

  private stepFields() {
    const now = this.now;
    for (const f of this.fields) {
      if (now < f.next || now > f.end) continue;
      f.next += f.every;
      if (f.own.zone !== this) { f.end = 0; continue; }
      if (f.amt || f.slow) for (const n of [...this.npcs.values()]) {
        if (!n.alive || !this.hostile(n.team, f.own.team) || dist2(n.x, n.z, f.x, f.z) > (f.r + n.r) ** 2) continue;
        if (f.slow) this.debuff2(n, 'slow', 0.9, f.slow, f.own);
        if (f.amt) { const cr = rnd() < f.own.d.crit; this.hurtNpc(n, f.own.d.atk * f.amt * rr(0.92, 1.08) * (cr ? f.own.d.critDmg : 1), { by: f.own, src: f.own.id, fl: cr ? D.crit : 0, st: 3 * f.own.d.stagger, dot: true }); f.own.ult = Math.min(100, f.own.ult + 0.12); }
      }
      if (f.amt && this.kind === 'duel') for (const q of this.live()) if (this.hostile(q.team, f.own.team) && q.alive && dist2(q.x, q.z, f.x, f.z) < (f.r + q.r) ** 2) this.hurtPlayer(q, f.own.d.atk * f.amt * this.pvp, { id: f.own.id, lv: f.own.hero.level, x: f.x, z: f.z }, now, D.dot, f.own);
      if (f.heal) for (const q of this.live()) if (!this.hostile(q.team, f.own.team) && q.alive && dist2(q.x, q.z, f.x, f.z) < (f.r + 0.4) ** 2) this.heal(q, f.own.d.atk * f.heal * f.own.d.heal * 0.4, f.own);
    }
    if (this.fields.length && this.fields.some((f) => now > f.end)) this.fields = this.fields.filter((f) => now <= f.end);
  }
  /** ใส่สถานะเงียบ ๆ (ไม่ส่งข้อความซ้ำทุกติ๊ก) */
  private debuff2(n: Npc, id: DebuffId, sec: number, v: number, src: Player) { n.deb.set(id, { v: n.tier === 2 ? v * 0.4 : v, end: this.now + sec * 1000, src, next: 0 }); }

  // ---------------------------------------------------------------- กระสุนและการพุ่งชนของมอน
  private stepShots() {
    const now = this.now;
    for (const s of this.shots) {
      const chk = (u: Body, T: number, x: number, z: number, hit: () => void) => {
        if (s.seen.has(u.id)) return;
        const e = ((T - s.t0) / 1000) * s.speed;
        if (e < 0 || e > s.range + s.speed * 0.05) return;
        const b = Math.max(0, e - s.speed * 0.055), px = s.x + s.dx * e, pz = s.z + s.dz * e, qx = s.x + s.dx * b, qz = s.z + s.dz * b;
        const ux = px - qx, uz = pz - qz, L = ux * ux + uz * uz, t = L ? clamp(((x - qx) * ux + (z - qz) * uz) / L, 0, 1) : 0;
        if (dist2(qx + ux * t, qz + uz * t, x, z) > (s.r + u.r * 0.8) ** 2) return;
        s.seen.add(u.id); hit();
      };
      for (const p of this.players.values()) if (p.ready && p.alive && this.hostile(s.src.team, p.team)) { const T = now - Math.min(250, p.owl) - 30, q = p.at(T); chk(p, T, q.x, q.z, () => { this.hurtPlayer(p, s.src.own ? s.amt * this.pvp * SHADE : s.amt, s.src, T, 0, s.src.own); if (s.kb && p.alive && !p.invAt(T)) { const e = this.col.slide(p.x, p.z, yawTo(s.dx, s.dz), s.kb, p.r); this.bcast({ t: 'kb', id: p.id, x: r2(e.x), z: r2(e.z) }); } }); }
      for (const n of [...this.npcs.values()]) if (n.alive && n !== s.src && this.hostile(s.src.team, n.team)) chk(n, now, n.x, n.z, () => this.hurtNpc(n, s.src.own ? s.amt : s.amt * 0.75, { by: s.src.own, src: s.src.id, st: 6 }));
    }
    if (this.shots.length) this.shots = this.shots.filter((s) => ((now - 420 - s.t0) / 1000) * s.speed < s.range);
  }

  // ---------------------------------------------------------------- สมองของมอนและเงา
  private think(n: Npc, dt: number) {
    const now = this.now;
    if (n.kb) {
      const k = clamp(1 - (n.kb.end - now) / 160, 0, 1);
      this.col.move(n, n.x + n.kb.dx * (k - n.kb.last), n.z + n.kb.dz * (k - n.kb.last), n.r); n.kb.last = k;
      if (k >= 1) n.kb = null;
    }
    for (const [id, d] of n.deb) {
      if (d.end <= now) { n.deb.delete(id); continue; }
      if ((id === 'bleed' || id === 'burn') && now >= d.next) { d.next = now + 500; this.hurtNpc(n, d.v * 0.5 * rr(0.9, 1.1), { by: d.src, src: d.src?.id ?? 0, dot: true }); if (!n.alive) return; }
    }
    if (n.wakeAt > now) { n.st = ST.spawn; return; }
    if (n.stagEnd > now || n.is('stun', now)) { n.st = ST.stagger; n.act = null; return; }
    if (n.act) {
      this.runAct(n);
      if (now < n.act.end) { n.st = ST.attack; return; }
      n.act = null;
      const f = n.own ? 0.22 : n.tier === 2 ? [1, 0.8, 0.62][n.phase - 1]! / (1 + 0.1 * (this.players.size - 1)) : 1, [a, b] = n.def.cd;
      n.cdAt = now + (n.chain > 0 ? 90 : rr(a, b) * f * 1000 * (n.affix.includes('swift') ? 0.75 : 1));
    }
    if (now >= n.scanAt || !n.tg?.alive) { n.scanAt = now + 380 + rnd() * 240; n.tg = n.own ? this.ghostTarget(n) : this.mobTarget(n); n.way = null; }
    const tg = n.tg;
    if (!tg) { this.idle(n, dt); return; }
    const dx = tg.x - n.x, dz = tg.z - n.z, dist = Math.hypot(dx, dz), gap = dist - tg.r - n.r;
    if (now >= n.cdAt && !n.is('root', now)) {
      const a = this.pickAttack(n, gap);
      if (a && (n.own || n.tier > 0 || tg instanceof Npc || this.token(tg))) { this.attack(n, a, n.tier === 2 && !n.own ? this.whim(n, a, tg) : tg); return; }
    }
    // เคลื่อนที่
    if (n.is('root', now)) { n.st = ST.idle; n.yaw = turnTo(n.yaw, yawTo(dx, dz), dt * 4); return; }
    const far = n.def.role === 'ranged' || n.def.role === 'support' ? 7.5 : n.def.role === 'flyer' ? 4.4 : 0;
    const wait = !n.own && n.tier === 0 && now < n.cdAt && !(tg instanceof Npc);
    const want = far || (wait ? 2.6 + (n.id % 3) * 0.7 : Math.max(0.35, this.bite(n) * 0.6));
    let gx = tg.x, gz = tg.z, sp = this.speed(n);
    if (gap < want * 0.7 && (far || wait)) { gx = n.x - dx; gz = n.z - dz; sp *= 0.55; }
    else if (gap < want) {
      if (!wait && !far) { n.st = ST.idle; n.yaw = turnTo(n.yaw, yawTo(dx, dz), dt * (n.tier === 2 ? 3.2 : 7)); return; }
      const s = n.spin; gx = n.x + (-dz / dist) * s * 3; gz = n.z + (dx / dist) * s * 3; sp *= 0.36;
      if (rnd() < dt * 0.35) n.spin = -n.spin;
    }
    this.walk(n, gx, gz, sp, dt, gap > 2 ? undefined : yawTo(dx, dz));
  }
  private speed(n: Npc) {
    const now = this.now;
    return n.def.speed * n.slow(now) * (n.own ? 1.25 : 1) * (n.affix.includes('swift') ? 1.25 : 1) * (now < n.hasteEnd ? 1.3 : 1);
  }
  private walk(n: Npc, gx: number, gz: number, sp: number, dt: number, face?: number) {
    if (this.now >= n.pathAt) {
      n.pathAt = this.now + 350 + rnd() * 150;
      n.way = dist2(n.x, n.z, gx, gz) > 9 && !this.col.sight(n.x, n.z, gx, gz, Math.min(0.9, n.r)) ? this.col.route(n.x, n.z, gx, gz) : null;
    }
    const wx = n.way?.x ?? gx, wz = n.way?.z ?? gz, dx = wx - n.x, dz = wz - n.z, d = Math.hypot(dx, dz);
    if (d < 0.05) { n.st = ST.idle; return; }
    const s = Math.min(d, sp * dt);
    this.col.move(n, n.x + (dx / d) * s, n.z + (dz / d) * s, Math.min(n.r, 1.1));
    n.yaw = turnTo(n.yaw, face ?? yawTo(dx, dz), dt * (n.tier === 2 ? 4 : 9));
    n.st = ST.move;
    if (n.way && d < 1.2) n.way = null;
  }
  private idle(n: Npc, dt: number) {
    if (!n.own) { n.st = ST.idle; return; }
    const g = this.slotOf(n), d = Math.hypot(g.x - n.x, g.z - n.z), od = dist2(n.x, n.z, n.own.x, n.own.z);
    if (od > 26 * 26 && !['hold', 'seal'].includes(this.packs.get(n.own.id)?.order ?? '')) { const e = this.col.slide(n.own.x, n.own.z, n.own.yaw + Math.PI + rr(-0.8, 0.8), 2.5, n.r); n.x = e.x; n.z = e.z; this.bcast({ t: 'tp', id: n.id, x: r2(e.x), z: r2(e.z), y: r2(n.own.yaw), how: 'go' }); return; }
    if (d < 0.5) { n.st = ST.idle; n.yaw = turnTo(n.yaw, n.own.yaw, dt * 4); return; }
    this.walk(n, g.x, g.z, Math.max(this.speed(n), n.own.d.move * (d > 4 ? 1.35 : 0.95)), dt);
  }
  /** ตำแหน่งในขบวน: ขนาบสองข้างเจ้านาย เว้นด้านหลังไว้ให้กล้องมองเห็น */
  private slotOf(n: Npc) {
    const p = n.own!, k = this.packs.get(p.id);
    if (k?.order === 'seal') { const q = this.sealAt(n.slot); if (q) return q; k.order = 'follow'; }
    if (k?.order === 'hold') { const t = (n.slot / 8) * Math.PI * 2; return { x: k.ox + Math.sin(t) * 2.2, z: k.oz + Math.cos(t) * 2.2 }; }
    const row = n.slot < 4 ? 0 : 1, i = row ? n.slot - 4 : n.slot, j = i >> 1, a = p.yaw + (i & 1 ? 1 : -1) * (row ? 0.95 + j * 0.55 : 1.2 + j * 0.68), R = (k?.order === 'guard' ? 1.7 : 2.5) + row * 1.9 + n.r * 0.5;
    return { x: p.x + Math.sin(a) * R, z: p.z + Math.cos(a) * R };
  }

  private mobTarget(n: Npc): Body | null {
    const now = this.now;
    if (n.tauntBy && n.tauntEnd > now && n.tauntBy.alive && n.tauntBy.zone === this) return n.tauntBy;
    let best: Body | null = null, bs = 1e9;
    for (const p of this.players.values()) {
      if (!p.ready || !p.alive || !this.reachable(n, p) || p.has('veil', now)) continue;
      const s = Math.sqrt(dist2(n.x, n.z, p.x, p.z)) * (n.tg === p ? 0.75 : 1) * (p.hero.cls === 'guardian' ? 0.8 : 1);
      if (s < bs) { bs = s; best = p; }
    }
    for (const g of this.npcs.values()) if (g.own && g.alive && g.st !== ST.hidden && this.hostile(n.team, g.team)) {
      const w = this.packs.get(g.own.id)?.order === 'guard' ? 0.8 : 1.6, s = Math.sqrt(dist2(n.x, n.z, g.x, g.z)) * w * (n.tg === g ? 0.8 : 1) + 0.6;
      if (s < bs) { bs = s; best = g; }
    }
    return best;
  }
  /** มอนไล่ตามได้หรือไม่ (เกตใช้กันไม่ให้ออกนอกห้อง) */
  protected reachable(_n: Npc, _p: Body) { return true; }
  private ghostTarget(n: Npc): Body | null {
    const p = n.own!, k = this.packs.get(p.id), o = k?.order ?? 'follow';
    if (!k || o === 'recall' || (o === 'seal' && this.sealAt(n.slot))) return null;
    const cx = o === 'hold' ? k.ox : p.x, cz = o === 'hold' ? k.oz : p.z, R = o === 'free' ? 20 : o === 'attack' ? 17 : o === 'guard' ? 6.5 : o === 'hold' ? 7 : 11;
    let best: Body | null = null, bs = 1e9;
    const see = (u: Body, id: number) => {
      if (!u.alive || !this.hostile(u.team, n.team) || dist2(u.x, u.z, cx, cz) > R * R) return;
      const s = Math.sqrt(dist2(u.x, u.z, n.x, n.z)) - (id === k.tg ? (o === 'attack' ? 30 : 5) : 0) - (n.tg === u ? 1.5 : 0);
      if (s < bs) { bs = s; best = u; }
    };
    for (const u of this.npcs.values()) if (!u.immune && u.st !== ST.hidden) see(u, u.id);
    if (this.kind === 'duel') for (const u of this.live()) if (!u.has('veil', this.now)) see(u, u.id);
    return best;
  }
  /** บอสไม่จ้องคนเดียวตลอด: ท่าระยะไกลสุ่มหันไปหาเพื่อนคนอื่นด้วย */
  private whim(n: Npc, a: string, tg: Body): Body {
    const m = n.meta.attacks[a]!, R = m.range ?? 10;
    if (!['leap', 'charge', 'projectile'].includes(m.shape) || (n.tauntBy && n.tauntEnd > this.now) || rnd() > 0.55) return tg;
    const l = [...this.players.values()].filter((p) => p.ready && p.alive && p !== tg && this.reachable(n, p) && !p.has('veil', this.now) && dist2(p.x, p.z, n.x, n.z) < R * R && dist2(p.x, p.z, n.x, n.z) > 9);
    return l.length ? l[Math.floor(rnd() * l.length)]! : tg;
  }
  /** จำกัดจำนวนตัวที่รุมผู้เล่นพร้อมกัน */
  private token(tg: Body) {
    let c = 0;
    for (const n of this.npcs.values()) if (n.act && n.act.tg === tg && n.tier === 0 && !n.own) c++;
    return c < (this.players.size > 1 ? 2 : 3);
  }
  private bite(n: Npc) { let b = 9; for (const k in n.meta.attacks) { const m = n.meta.attacks[k]!; if (m.shape === 'slam') { const q = slamOf(m); b = Math.min(b, q.fwd + q.r * 0.4); } else if (m.shape === 'arc' || m.shape === 'line' || m.shape === 'sweep' || m.shape === 'circle') b = Math.min(b, (m.range ?? m.radius ?? 2)); } return b === 9 ? 1.6 : b; }

  private pickAttack(n: Npc, gap: number): string | null {
    const l: [string, number][] = [];
    for (const k in n.meta.attacks) {
      const m = n.meta.attacks[k]!, R = m.range ?? m.radius ?? 2;
      let ok = false;
      switch (m.shape) {
        case 'arc': case 'sweep': case 'line': ok = gap < R * 0.86 - n.r * 0.5; break;
        case 'circle': ok = gap < R * 0.8 - n.r; break;
        case 'slam': { const q = slamOf(m); ok = gap < q.fwd + q.r * 0.7 - n.r * 0.5; break; }
        case 'leap': ok = gap < R && gap > (n.tier === 0 ? 0 : 1.2); break;
        case 'charge': ok = gap < R * 0.95 && gap > 2.6; break;
        case 'projectile': ok = gap < R * 0.9 && gap > (n.def.role === 'melee' || n.tier > 0 ? 2.5 : 0); break;
        case 'aoe': ok = gap < R * 1.1; break;
        case 'buff': ok = !n.own && this.now > n.freeAt && this.near(n, m.range ?? 8) >= 2; break;
        case 'summon': ok = false; break;
      }
      if (!ok) continue;
      let w = n.def.bias?.[k] ?? 1;
      if (n.act === null && this.lastAtk.get(n.id) === k) w *= 0.4;
      if (w > 0) l.push([k, w]);
    }
    if (!l.length) return null;
    let s = 0; for (const [, w] of l) s += w;
    let r = rnd() * s;
    for (const [k, w] of l) { r -= w; if (r <= 0) return k; }
    return l[0]![0];
  }
  private lastAtk = new Map<number, string>();
  private near(n: Npc, r: number) { let c = 0; for (const o of this.npcs.values()) if (o !== n && o.team === n.team && o.alive && dist2(o.x, o.z, n.x, n.z) < r * r) c++; return c; }

  /** เริ่มท่าโจมตี: ประกาศให้ทุกเครื่องเห็นสัญญาณเตือน แล้วตั้งเวลาตรวจโดน */
  attack(n: Npc, a: string, tg: Body | null) {
    const m = n.meta.attacks[a] as (AtkMeta & { what?: string }) | undefined;
    if (!m) return;
    const now = this.now, sp = (n.own ? 1.15 : 1) * (n.affix.includes('swift') ? 1.18 : 1) * (n.tier === 2 && !n.own ? 1 + (n.phase - 1) * 0.09 : 1) * (n.is('slow', now) ? 0.85 : 1), t0 = now + (n.own ? 20 : 70);
    const yaw = tg ? yawTo(tg.x - n.x, tg.z - n.z) : n.yaw;
    const at = (s: number) => t0 + (s * 1000) / sp;
    const act: Act2 = { a, m, t0, end: at(m.dur), sp, yaw, tg, mv: [] };
    n.act = act; n.yaw = yaw; n.st = ST.attack;
    this.lastAtk.set(n.id, a);
    if (n.tier === 2 && !n.own) n.chain = n.chain > 0 ? n.chain - 1 : rnd() < [0, 0.3, 0.55][n.phase - 1]! ? 1 : 0;
    const amt = n.pow * (n.def.mul?.[a] ?? 1) * (this.inDomain(n) ? 1 + DOMAIN.v : 1) * (n.own ? (m.dur + 0.35) / 1.5 / Math.max(1, m.hit.length) : m.hit.length > 1 ? 1.35 / m.hit.length + 0.2 : 1) * (1 + n.rage);
    const ok = () => n.alive && n.act === act;
    const sn = Math.sin(yaw), cs = Math.cos(yaw), kb = n.tier === 2 ? 1.6 : n.tier === 1 ? 0.8 : 0.25;
    let pts: [number, number][] | undefined;
    const simple = (S: Shape, k = kb) => { for (const h of m.hit) { const H = at(h); this.after(H, () => { if (!ok()) return; const x = n.x, z = n.z; this.strike(n, H, (px, pz, r) => inShape(S, x, z, yaw, px, pz, r), amt, k); }); } };
    switch (m.shape) {
      case 'arc': case 'sweep': case 'line':
        if (m.lunge) for (const h of m.hit) act.mv.push({ a: at(h) - 180, b: at(h), dx: sn * m.lunge, dz: cs * m.lunge, last: 0 });
        simple(m.shape !== 'line' ? { k: 'arc', r: m.range ?? 2.5, a: m.arc ?? 120 } : { k: 'line', r: m.range ?? 5, w: m.width ?? 1.6 }); break;
      case 'circle': simple({ k: 'circle', r: m.radius ?? m.range ?? 3 }); break;
      case 'slam': simple({ k: 'circle', ...slamOf(m) }); break;
      case 'aoe': {
        const c = (m.count ?? 3) + (n.tier === 2 && !n.own ? Math.floor((this.players.size - 1) * 0.7) : 0), R = m.radius ?? 1.9, foes = this.foes(n, (m.range ?? 12) + 4);
        pts = [];
        for (let i = 0; i < c; i++) {
          const f = foes[i % Math.max(1, foes.length)], first = i < foes.length;
          const bx = f?.x ?? n.x + sn * 4, bz = f?.z ?? n.z + cs * 4, q = first ? { x: bx, z: bz } : this.col.slide(bx, bz, rnd() * 6.283, rr(2, 6.5), 0.5);
          pts.push([r2(q.x), r2(q.z)]);
        }
        const P = pts, H = at(m.hit[0] ?? 0.6) + (m.delay ?? 0.5) * 1000;
        this.after(at(m.hit[0] ?? 0.6), () => { if (ok() || n.alive) this.strike(n, H, (px, pz, r) => P.some(([x, z]) => dist2(x, z, px, pz) < (R + r) ** 2), amt, kb); });
        break;
      }
      case 'projectile':
        for (const h of m.hit) this.after(at(h), () => {
          if (!ok()) return;
          const t = act.tg, L = t ? Math.hypot(t.x - n.x, t.z - n.z) : 0;
          let y = t?.alive ? yawTo(t.x - n.x, t.z - n.z) : yaw;
          y = turnTo(yaw, y, 0.9); n.yaw = y;
          const c = m.count ?? 1, sprd = ((m.spread ?? 0) * Math.PI) / 180;
          for (let i = 0; i < c; i++) {
            const q = y + (c > 1 ? (i / (c - 1) - 0.5) * sprd : 0), dx = Math.sin(q), dz = Math.cos(q);
            const e = this.col.slide(n.x, n.z, q, m.range ?? 12, 0.2);
            this.shots.push({ src: n, x: n.x + dx * n.r * 0.6, z: n.z + dz * n.r * 0.6, dx, dz, speed: m.speed ?? 12, range: Math.max(1, Math.hypot(e.x - n.x, e.z - n.z)), r: m.radius ? Math.min(1.1, m.radius * 0.6) : 0.4, amt: amt * (c > 2 ? 0.75 : 1), t0: this.now, seen: new Set(), carry: false, kb: 0 });
          }
          void L;
          this.bcast({ t: 'atk', id: n.id, a: `${a}!`, at: Math.round(this.now), y: r2(y), sp: r2(sp) });
        });
        break;
      case 'charge': {
        const T = (m.time ?? 0.7) / sp, e = this.col.slide(n.x, n.z, yaw, m.range ?? 10, Math.min(1, n.r));
        const L = Math.max(0.5, Math.hypot(e.x - n.x, e.z - n.z)), H = at(m.hit[0] ?? 0.8);
        act.mv.push({ a: H, b: H + T * 1000, dx: e.x - n.x, dz: e.z - n.z, last: 0 });
        pts = [[r2(e.x), r2(e.z)]];
        this.after(H, () => { if (ok()) this.shots.push({ src: n, x: n.x, z: n.z, dx: sn, dz: cs, speed: L / T, range: L + n.r, r: (m.width ?? 2) / 2, amt, t0: H, seen: new Set(), carry: true, kb: kb + 1 }); });
        break;
      }
      case 'leap': {
        const R = m.range ?? 5, t = tg ? { x: tg.x, z: tg.z } : { x: n.x + sn * R, z: n.z + cs * R };
        const d = Math.hypot(t.x - n.x, t.z - n.z), k = Math.min(1, R / Math.max(0.1, d)) * Math.max(0, 1 - (n.r * 0.6) / Math.max(0.1, d));
        const p = { x: n.x, z: n.z }; this.col.move(p, n.x + (t.x - n.x) * k, n.z + (t.z - n.z) * k, Math.min(1, n.r));
        const H = at(m.hit[0] ?? 0.6), air = m.air ? [at(m.air[0]), at(m.air[1])] : [Math.max(t0, H - 380 / sp), H];
        act.mv.push({ a: air[0]!, b: air[1]!, dx: p.x - n.x, dz: p.z - n.z, last: 0 });
        pts = [[r2(p.x), r2(p.z)]];
        const S: Shape = { k: 'circle', r: m.radius ?? 1.4 };
        this.after(H, () => { if (ok()) { const x = n.x, z = n.z; this.strike(n, H, (px, pz, r) => inShape(S, x, z, yaw, px, pz, r), amt, kb); } });
        break;
      }
      case 'summon': this.after(at(m.hit[0] ?? 0.6), () => { if (ok()) this.summon(n, m); }); break;
      case 'buff':
        n.freeAt = now + 11000;
        this.after(at(m.hit[0] ?? 0.8), () => { if (!ok()) return; for (const o of this.npcs.values()) if (o.team === n.team && o.alive && dist2(o.x, o.z, n.x, n.z) < (m.range ?? 8) ** 2) { o.hp = Math.min(o.hpMax, o.hp + o.hpMax * (o.tier === 2 ? 0.01 : 0.14)); o.hasteEnd = this.now + 6000; this.bcast({ t: 'buf', id: o.id, b: 'haste', s: 6 }); } });
        break;
    }
    this.bcast({ t: 'atk', id: n.id, a, at: Math.round(t0), y: r2(yaw), p: pts, sp: r2(sp), tg: tg?.id });
  }
  private foes(n: Npc, r: number): Body[] {
    const o: Body[] = this.live().filter((p) => p.alive && this.hostile(p.team, n.team) && dist2(p.x, p.z, n.x, n.z) < r * r);
    if (o.length < 3) for (const g of this.npcs.values()) if (g.alive && this.hostile(g.team, n.team) && dist2(g.x, g.z, n.x, n.z) < r * r) { o.push(g); if (o.length >= 4) break; }
    return o;
  }
  private runAct(n: Npc) {
    for (const v of n.act!.mv) {
      if (this.now < v.a || v.last >= 1) continue;
      const k = clamp((this.now - v.a) / Math.max(1, v.b - v.a), 0, 1);
      this.col.move(n, n.x + v.dx * (k - v.last), n.z + v.dz * (k - v.last), Math.min(1, n.r));
      v.last = k;
    }
  }
  /** กันตัวซ้อนกัน */
  private spread() {
    const l = [...this.npcs.values()].filter((n) => n.st !== ST.hidden);
    for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
      const a = l[i]!, b = l[j]!, R = (a.r + b.r) * 0.92, dx = b.x - a.x, dz = b.z - a.z, d2 = dx * dx + dz * dz;
      if (d2 >= R * R || d2 < 1e-6) continue;
      const wa = a.tier === 2 ? 0 : a.act ? 0.15 : 1, wb = b.tier === 2 ? 0 : b.act ? 0.15 : 1, w = wa + wb;
      if (!w) continue;
      const d = Math.sqrt(d2), k = ((R - d) / d) * 0.35;
      if (wa) { a.x -= (dx * k * wa) / w; a.z -= (dz * k * wa) / w; this.col.resolve(a, Math.min(1, a.r)); }
      if (wb) { b.x += (dx * k * wb) / w; b.z += (dz * k * wb) / w; this.col.resolve(b, Math.min(1, b.r)); }
    }
  }

  // ---------------------------------------------------------------- กองเงา
  /** เรียกกองเงาของผู้เล่นขึ้นจากพื้น */
  deploy(p: Player) {
    let k = this.packs.get(p.id);
    if (!k) { k = { p, order: 'follow', ox: p.x, oz: p.z, tg: 0, back: [] }; this.packs.set(p.id, k); }
    if (k.order === 'recall') return;
    const out = new Set<number>();
    for (const n of this.npcs.values()) if (n.own === p && n.sh) out.add(n.sh.u);
    for (const b of k.back) out.add(b.s.u);
    const lim = this.ghostLimit(p), team = p.hero.team.map((u) => p.hero.army.find((s) => s.u === u)).filter((s): s is Shadow => !!s);
    let n = out.size;
    for (const s of team) { if (n >= lim) break; if (out.has(s.u)) continue; this.ghost(p, s, n); n++; }
  }
  /** เปลี่ยนรายชื่อทีมกลางเกต: เรียกชุดเก่ากลับแล้วเรียกชุดใหม่ */
  regroup(p: Player) {
    if (!this.calm()) { p.say('จัดทัพแล้ว จะมีผลเมื่อไม่มีศัตรู', 'info'); return; }
    this.dismiss(p); const k = this.packs.get(p.id); if (k) { k.back.length = 0; if (k.order === 'recall') return; }
    this.deploy(p);
  }
  private ghost(p: Player, s: Shadow, slot: number) {
    const q = this.ghostStats(p, s), n = new Npc(this.id16(), s.k, s.l, p.team, q.hp);
    n.own = p; n.sh = s; n.slot = slot; n.pow = q.atk; n.dr = 0.1;
    const a = p.yaw + Math.PI + rr(-1.5, 1.5), e = this.col.slide(p.x, p.z, a, rr(1.8, 3.8), Math.min(0.8, n.r));
    n.x = e.x; n.z = e.z; n.yaw = p.yaw; n.wakeAt = this.now + 900; n.r = Math.min(n.r, 0.9);
    this.npcs.set(n.id, n);
    this.bcast(n.msg(true));
    return n;
  }
  private stepPack(k: Pack) {
    const p = k.p, now = this.now;
    if (p.zone !== this) { this.dismiss(p); this.packs.delete(p.id); return; }
    if (!p.alive || k.order === 'recall') return;
    for (const b of [...k.back]) {
      if (now < b.at) continue;
      const cost = reformCost(b.s);
      let have = 0; for (const n of this.npcs.values()) if (n.own === p) have++;
      if (have >= this.ghostLimit(p)) { k.back.splice(k.back.indexOf(b), 1); continue; }
      if (p.mp < cost) { b.at = now + 1000; continue; }
      p.mp -= cost; k.back.splice(k.back.indexOf(b), 1);
      this.ghost(p, b.s, have);
    }
  }
  /** เก็บเงาทั้งหมดของผู้เล่นคนนี้ */
  dismiss(p: Player, only = Number.POSITIVE_INFINITY) {
    let c = 0;
    for (const n of [...this.npcs.values()]) if (n.own === p && c++ < only) { n.gone = true; this.npcs.delete(n.id); this.bcast({ t: 'rm', id: n.id, how: 'fade' }); }
  }
  protected order(p: Player, o: Order, tg?: number, at?: [number, number]) {
    const k = this.packs.get(p.id);
    if (!k || !p.alive) return;
    if (o === 'recall') { this.dismiss(p); k.back.length = 0; k.order = o; }
    else {
      const was = k.order; k.order = o; k.tg = tg ?? 0;
      if (o === 'hold') { const x = at?.[0] ?? p.x, z = at?.[1] ?? p.z; if (dist2(x, z, p.x, p.z) < 900) { k.ox = x; k.oz = z; } }
      if (was === 'recall') this.deploy(p);
      for (const n of this.npcs.values()) if (n.own === p) n.scanAt = 0;
    }
    this.bcast({ t: 'order', id: p.id, o, p: o === 'hold' ? [r2(k.ox), r2(k.oz)] : undefined });
  }
  /** ชุดข้อความให้คนที่เพิ่งเข้ามาเห็นทุกตัวที่มีอยู่ */
  protected snapshotFor(p: Player) {
    for (const n of this.npcs.values()) p.push(n.msg());
    for (const f of this.fields) p.push(f.k === 'domain' ? { t: 'domain', id: f.own.id, x: r2(f.x), z: r2(f.z), s: (f.end - this.now) / 1000 } : { t: 'zn', id: f.id, k: f.k, x: r2(f.x), z: r2(f.z), r: r2(f.r), s: (f.end - this.now) / 1000, own: f.own.id });
    for (const q of this.players.values()) if (q !== p && q.down) p.push({ t: 'fall', id: q.id, free: q.freeRise });
  }
  override leave(p: Player) {
    this.dismiss(p); this.packs.delete(p.id);
    super.leave(p);
    p.clearFight();
  }
}
type Act2 = NonNullable<Npc['act']>;
export type { Down, ActSlot, BuffId };
