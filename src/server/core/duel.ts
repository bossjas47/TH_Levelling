/** ลานประลอง: เดี่ยว ทีม หรือตะลุมบอน จะพากองเงามาด้วยหรือไม่ก็ได้ ค่ารบปรับให้เท่ากันทุกคน */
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
/** ปรับแรงกับเลือดของแต่ละอาชีพเฉพาะในลานประลอง วัดด้วย tests/duel.ts */
const TUNE: Record<string, [number, number]> = { boxer: [1.25, 1.22], glaive: [1.12, 1.14], assassin: [1.02, 1.06], guardian: [0.85, 0.9], ranger: [0.92, 0.95], mystic: [1.04, 1], healer: [0.98, 1] };
/** ทุกคนเลเวล 60 ของเกรดเดียวกัน แต่ยังคงสัดส่วนแต้มที่อัป สาย และสกิลติดตัวของตัวเอง */
function fair(h: Hero): Derived {
  let sum = 0;
  for (const k of STATS) sum += h.alloc[k];
  const a = zeroStats() as StatMap;
  for (const k of STATS) a[k] = Math.round(sum > 0 ? (h.alloc[k] / sum) * 295 : 59);
  const R = new Rng(77), gear = (['weapon', 'armor', 'gloves', 'boots', 'charm'] as const).map((s, i) => ({ ...rollItem(R, i, LV, 'C', 2, s), m: [] }));
  const mods = heroMods({ ...h, equip: {} });
  const d = derive({ cls: h.cls, level: LV, alloc: a, mods: [...mods, ...gear.map(itemMods)] }), [A, B] = TUNE[h.cls] ?? [1, 1];
  d.atk *= A; d.hp = Math.round(d.hp * B); return d;
}

export class DuelZone extends Battle {
  readonly col = new Collider();
  private wins = new Map<number, number>();
  private phase: 'wait' | 'count' | 'fight' | 'end' = 'wait';
  private at = 0; private last = -1;
  private sideOf = new Map<number, number>();
  private began = 0; private rounds = 0; private hot = false;

  constructor(game: Game, id: string, readonly lobby: DuelLobby) {
    super(game, id, 'duel');
    this.pvp = PVP;
    this.col.extra = (p, r) => { const d = Math.hypot(p.x, p.z), R = DUEL_R - r; if (d > R) { p.x *= R / d; p.z *= R / d; } };
    for (const [id2, s] of lobby.sides) if (s > 0) this.sideOf.set(id2, lobby.mode === 'ffa' ? id2 : s);
    this.at = this.now + 20000;
  }
  protected override frozen() { return this.phase !== 'fight'; }
  protected override ghostStats(p: Player, s: Shadow) { const q = shadowStats({ ...s, l: LV, g: Math.min(3, s.g) }, 0.7 + p.d.might * 0.3); return { atk: q.atk * 0.75, hp: q.hp * 1.5 }; }
  protected override ghostLimit(_p: Player) { const n = this.sideOf.size; return this.lobby.army ? (n <= 2 ? 8 : n <= 4 ? 5 : 4) : 0; }

  enter(p: Player) {
    this.players.set(p.id, p); p.zone = this; p.ready = false; p.clearFight();
    const s = this.sideOf.get(p.id);
    p.watch = !s; p.team = s ? s : 0;
    p.d = fair(p.hero); p.hp = p.d.hp; p.mp = p.d.mp; p.ult = 0; p.lastV = '';
    this.spot(p);
    this.sendZone(p);
  }
  sendZone(p: Player) { p.push({ t: 'zone', k: 'duel', id: this.id, seed: 1, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), tm: 0, duel: this.lobby, watch: p.watch }); }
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
      if (s !== this.last && s >= 0) { this.last = s; this.bcast({ t: 'count', n: s }); }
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
      p.down = false; p.hp = p.d.hp; p.mp = p.d.mp; p.buffs.clear(); p.cds.clear(); p.casts.length = 0; p.inv.length = 0; p.shield = 0; p.rolls = p.d.dodges; p.swapAt = 0;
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
  override leave(p: Player) { super.leave(p); p.refresh(true); }
}
