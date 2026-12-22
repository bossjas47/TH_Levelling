/** ลานประลอง: เดี่ยว ทีม หรือตะลุมบอน จะพาคณะเงามาด้วยหรือไม่ก็ได้ ค่ารบปรับให้เท่ากันทุกคน */
import { Collider } from '../../shared/collide.ts';
import { itemMods, rollItem } from '../../shared/data/items.ts';
import { shadowStats, type Shadow } from '../../shared/data/shadows.ts';
import { type Derived, derive, STATS, type StatMap, zeroStats } from '../../shared/data/stats.ts';
import { heroMods } from '../../shared/hero.ts';
import type { DuelLobby, Hero } from '../../shared/net.ts';
import { Rng } from '../../shared/rng.ts';
import { Battle } from './battle.ts';
import type { Game } from './game.ts';
import { r2 } from './npc.ts';
import type { Player } from './player.ts';

export const DUEL_R = 21;
const LV = 60, PVP = 0.062;
/** วินาทีที่เริ่มเร่ง และวินาทีที่ตัดสินด้วยเลือดที่เหลือ */
const HEAT = 60, LIMIT = 130;
/** ฝั่งที่คนน้อยกว่าได้แรงกับเลือดเพิ่ม (อัตราส่วนคน ยกกำลังค่านี้) */
const EDGE = 0.9;
/** ปรับ [แรง, เลือด] ของแต่ละอาชีพเฉพาะในลานประลอง แยกตามแบบการประลอง วัดด้วย tests/duel.ts */
type Kind = 'solo' | 'army' | 'team' | 'teamArmy' | 'ffa' | 'ffaArmy';
export const TUNE: Record<Kind, Record<string, [number, number]>> = {
  solo: { assassin: [1, 1.04], boxer: [1.44, 1.41], guardian: [0.96, 1.02], glaive: [1.2, 1.22], ranger: [0.83, 0.85], mystic: [0.88, 0.85], healer: [1.06, 1.08] },
  army: { assassin: [1.21, 1.26], boxer: [1.43, 1.4], guardian: [1.04, 1.1], glaive: [1.4, 1.43], ranger: [0.83, 0.85], mystic: [0.67, 0.65], healer: [0.8, 0.82] },
  team: { assassin: [1.11, 1.15], boxer: [1.42, 1.39], guardian: [1.19, 1.26], glaive: [1.16, 1.19], ranger: [0.85, 0.87], mystic: [0.93, 0.89], healer: [0.69, 0.71] },
  teamArmy: { assassin: [1.18, 1.22], boxer: [1.51, 1.48], guardian: [1.31, 1.39], glaive: [1.26, 1.29], ranger: [0.83, 0.85], mystic: [0.79, 0.76], healer: [0.61, 0.63] },
  ffa: { assassin: [1.53, 1.57], boxer: [1.77, 1.77], guardian: [0.85, 0.88], glaive: [1.45, 1.49], ranger: [0.48, 0.5], mystic: [0.89, 0.87], healer: [0.94, 0.96] },
  ffaArmy: { assassin: [1.73, 1.79], boxer: [1.81, 1.81], guardian: [0.82, 0.84], glaive: [1.7, 1.74], ranger: [0.49, 0.51], mystic: [0.77, 0.76], healer: [0.82, 0.84] },
};
/** ทุกคนเลเวล 60 ของเกรดเดียวกัน แต่ยังคงสัดส่วนแต้มที่อัป สาย และสกิลติดตัวของตัวเอง */
function fair(h: Hero, kind: Kind): Derived {
  let sum = 0;
  for (const k of STATS) sum += h.alloc[k];
  const a = zeroStats() as StatMap;
  for (const k of STATS) a[k] = Math.round(sum > 0 ? (h.alloc[k] / sum) * 295 : 59);
  const R = new Rng(77), gear = (['weapon', 'armor', 'gloves', 'boots', 'charm'] as const).map((s, i) => ({ ...rollItem(R, i, LV, 'C', 2, s), m: [] }));
  const mods = heroMods({ ...h, equip: {} });
  const d = derive({ cls: h.cls, level: LV, alloc: a, mods: [...mods, ...gear.map(itemMods)] }), [A, B] = TUNE[kind][h.cls] ?? [1, 1];
  d.atk *= A; d.hp = Math.round(d.hp * B); return d;
}

export class DuelZone extends Battle {
  readonly col = new Collider();
  private wins = new Map<number, number>();
  private phase: 'wait' | 'count' | 'fight' | 'end' = 'wait';
  private at = 0; private last = -1;
  private sideOf = new Map<number, number>();
  private began = 0; private rounds = 0; private hot = false;
  /** ฝั่งที่คนน้อยกว่า: จำนวนคนฝั่งใหญ่สุดหารด้วยฝั่งตัวเอง */ private edge = new Map<number, number>();

  constructor(game: Game, id: string, readonly lobby: DuelLobby) {
    super(game, id, 'duel');
    this.pvp = PVP;
    this.col.extra = (p, r) => { const d = Math.hypot(p.x, p.z), R = DUEL_R - r; if (d > R) { p.x *= R / d; p.z *= R / d; } };
    for (const [id2, s] of lobby.sides) if (s > 0) this.sideOf.set(id2, lobby.mode === 'ffa' ? id2 : s);
    if (lobby.mode === 'team') { const n = new Map<number, number>(); for (const s of this.sideOf.values()) n.set(s, (n.get(s) ?? 0) + 1); const top = Math.max(1, ...n.values()); for (const [s, c] of n) this.edge.set(s, top / c); }
    this.at = this.now + 20000;
  }
  protected override frozen() { return this.phase !== 'fight'; }
  protected override ghostStats(p: Player, s: Shadow) { const q = shadowStats({ ...s, l: LV, g: Math.min(3, s.g) }, 0.7 + p.d.might * 0.3); return { atk: q.atk * 0.75, hp: q.hp * 1.5 }; }
  protected override ghostLimit(p: Player) { const n = this.sideOf.size; return this.lobby.army ? Math.min(8, Math.round((n <= 2 ? 8 : n <= 4 ? 5 : 4) * (this.edge.get(p.team) ?? 1))) : 0; }

  enter(p: Player) {
    this.players.set(p.id, p); p.zone = this; p.ready = false; p.clearFight();
    const s = this.sideOf.get(p.id);
    p.watch = !s; p.team = s ? s : 0;
    p.d = fair(p.hero, this.lobby.mode === 'ffa' ? (this.lobby.army ? 'ffaArmy' : 'ffa') : this.sideOf.size > 2 ? (this.lobby.army ? 'teamArmy' : 'team') : this.lobby.army ? 'army' : 'solo'); const e = (this.edge.get(p.team) ?? 1) ** EDGE; p.d.atk *= e; p.d.hp = Math.round(p.d.hp * e); p.hp = p.d.hp; p.mp = p.d.mp; p.ult = 0; p.lastV = '';
    this.spot(p);
    this.sendZone(p);
  }
  sendZone(p: Player) { p.push({ t: 'zone', k: 'duel', id: this.id, seed: 1, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), tm: 0, duel: this.lobby, watch: p.watch, wins: [...this.wins] }); }
  private spot(p: Player) {
    const ids = [...this.sideOf.keys()], i = ids.indexOf(p.id);
    if (i < 0) { const a = p.id * 0.9; p.place(Math.sin(a) * (DUEL_R + 3), Math.cos(a) * (DUEL_R + 3), a + Math.PI); return; }
    let a: number;
    if (this.lobby.mode === 'ffa') a = (i / ids.length) * Math.PI * 2;
    else { const s = this.sideOf.get(p.id)!, mates = ids.filter((q) => this.sideOf.get(q) === s), sides = [...new Set(this.sideOf.values())]; a = (sides.indexOf(s) / Math.max(2, sides.length)) * Math.PI * 2 + (mates.indexOf(p.id) - (mates.length - 1) / 2) * 0.32; }
    p.place(Math.sin(a) * 12.5, Math.cos(a) * 12.5, a + Math.PI);
  }
  override onReady(p: Player) { super.onReady(p); this.snapshotFor(p); }

  override step(dt: number) {
    super.step(dt);
    const now = this.now, fighters = [...this.sideOf.keys()].map((i) => this.players.get(i)).filter((p): p is Player => !!p && !!p.conn);
    if (this.phase === 'wait') { if (fighters.length && (fighters.every((p) => p.ready) || now > this.at)) this.round(); }
    else if (this.phase === 'count') {
      const s = Math.ceil((this.at - now) / 1000);
      if (s !== this.last && s >= 0 && s <= 3) { this.last = s; this.bcast({ t: 'count', n: s }); }
      if (now >= this.at) { this.phase = 'fight'; this.began = now; }
    } else if (this.phase === 'fight') {
      const sec = (now - this.began) / 1000, k = 1 + Math.max(0, sec - HEAT) / 25;
      this.pvp = PVP * k; this.cure = 1 / k;
      if (sec > HEAT && !this.hot) { this.hot = true; this.bcast({ t: 'say', m: 'ไฟหลังฉากลุกแรง ความเสียหายแรงขึ้นเรื่อย ๆ และฟื้นเลือดได้น้อยลง', k: 'info' }); }
      // แต้มเลือดรวมของแต่ละฝั่ง หมดเวลาแล้วใครเหลือมากกว่าชนะ
      const left = new Map<number, number>(); for (const p of fighters) if (p.alive) left.set(p.team, (left.get(p.team) ?? 0) + p.hp / p.d.hp);
      if (left.size <= 1 || sec > LIMIT) this.finish([...left].sort((a, b) => b[1] - a[1])[0]?.[0] ?? 0);
    } else if (now > this.at) { for (const p of [...this.players.values()]) this.game.toHub(p); this.dead = true; }
    if (!this.live().length && now - this.at > 30000) this.dead = true;
  }
  private round() {
    for (const p of this.players.values()) {
      if (p.watch) continue;
      this.dismiss(p); this.packs.delete(p.id);
      p.down = false; p.freeRise = true; p.hp = p.d.hp; p.mp = p.d.mp; p.buffs.clear(); p.cds.clear(); p.casts.length = 0; p.inv.length = 0; p.shield = 0; p.rolls = p.d.dodges; p.swapAt = 0;
      this.spot(p);
      this.bcast({ t: 'wake', id: p.id, hp: p.hp });
      this.bcast({ t: 'tp', id: p.id, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), how: 'go' });
      if (this.lobby.army) this.deploy(p);
    }
    this.fields = []; this.pvp = PVP; this.cure = 1; this.hot = false;
    this.phase = 'count'; this.at = this.now + 3600; this.last = -1;
  }
  private finish(team: number) {
    this.rounds++; if (team) this.wins.set(team, (this.wins.get(team) ?? 0) + 1);
    const top = Math.max(0, ...this.wins.values()), over = this.lobby.mode === 'ffa' || top >= 2 || this.rounds >= 5;
    const names = [...this.sideOf].filter(([, s]) => s === team).map(([i]) => this.game.nameOf(i));
    this.bcast({ t: 'duelEnd', win: over ? team : -team, names });
    if (!over) { this.phase = 'count'; this.at = this.now + 6500; this.last = 3; this.after(this.now + 2900, () => this.round()); return; }
    this.phase = 'end'; this.at = this.now + 7000;
    for (const [i, s] of this.sideOf) {
      const p = this.players.get(i);
      if (!p) continue;
      p.hero.tally.duel++;
      if (s === team) p.hero.tally.duelWin++;
      this.game.give(p, { gold: Math.round((s === team ? 60 : 30) * (1 + p.hero.level * 0.6)), it: [], gd: {}, exp: 0 }, p.x, p.z, s === team ? 'ชนะประลอง' : 'ร่วมประลอง');
      this.game.progress(p, 'duel', '', 1);
      p.sync('tally');
    }
    this.game.endDuel(this.lobby.id);
  }
  override leave(p: Player) { super.leave(p); p.refresh(true); this.game.dropDuel(this.lobby.id, p.id); }
}
