/** กรุงเทพ: เมืองกลาง ไม่มีการต่อสู้ */
import { buildCity, SPAWN, SPOTS } from '../../shared/city.ts';
import type { GateId } from '../../shared/data/mobs.ts';
import { actSpeed } from '../../shared/hero.ts';
import type { SnapUnit, Up } from '../../shared/net.ts';
import { dist2 } from '../../shared/rng.ts';
import type { Game } from './game.ts';
import { r2 } from './npc.ts';
import type { Player } from './player.ts';
import { Zone } from './zone.ts';

export class HubZone extends Zone {
  constructor(game: Game) { super(game, 'hub', 'hub'); buildCity(); }
  protected *units(): Iterable<SnapUnit> { for (const p of this.players.values()) if (p.ready) yield { id: p.id, x: p.x, z: p.z, yaw: p.yaw, st: p.mv, hp: 1 }; }
  protected unitCount() { return this.live2(); }
  private live2() { let c = 0; for (const p of this.players.values()) if (p.ready) c++; return c; }
  enter(p: Player, from?: GateId) {
    this.players.set(p.id, p); p.zone = this; p.ready = false; p.clearFight(); p.refresh(true); p.ult = 0;
    const s = from ? SPOTS.find((q) => q.gate === from) : null, a = p.id * 0.9;
    if (s) { const d = 4.5; p.place(s.x + Math.sin(s.yaw) * d + Math.sin(a) * 1.2, s.z + Math.cos(s.yaw) * d + Math.cos(a) * 1.2, s.yaw); }
    else p.place(SPAWN.x + Math.sin(a) * 2, SPAWN.z + Math.cos(a) * 1.4, SPAWN.yaw);
    this.sendZone(p);
  }
  sendZone(p: Player) { p.push({ t: 'zone', k: 'hub', id: 'hub', seed: 1, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), tm: 0 }); }
  override on(p: Player, m: Up) {
    if (!p.ready) return;
    // ในเมืองตีเล่นได้ เพื่อนเห็นท่า แต่ไม่มีความเสียหาย  ตีหุ่นซ้อมนับเป็นการฝึก
    if (m.t === 'cast') {
      this.bcast({ t: 'cast', id: p.id, a: m.a, y: r2(m.y), p: m.p, at: Math.round(this.now), sp: r2(actSpeed(m.a, p.d.aspd)) }, p);
      const d = SPOTS.find((q) => q.act === 'dummy');
      if (d && dist2(p.x, p.z, d.x, d.z) < 36) this.game.daily(p, 'hit', 1);
      return;
    }
    if (m.t === 'dodge') { this.bcast({ t: 'dodge', id: p.id, y: r2(m.y) }, p); return; }
    if (m.t !== 'travel') return;
    const s = SPOTS.find((q) => q.id === m.to);
    if (!s) return;
    const d = s.act === 'gate' ? 5 : 2.2;
    p.place(s.x + Math.sin(s.yaw) * (s.act === 'boat' ? -5.5 : d), s.z + Math.cos(s.yaw) * (s.act === 'boat' ? -5.5 : d), s.yaw + (s.act === 'gate' ? Math.PI : 0));
    this.bcast({ t: 'tp', id: p.id, x: r2(p.x), z: r2(p.z), y: r2(p.yaw), how: 'go' });
  }
  step(dt: number) {
    for (const p of this.players.values()) {
      if (!p.ready || !p.conn) continue;
      if (p.mv === 1 || p.mv === 2) { p.run += p.d.move * dt; if (p.run >= 50) { this.game.daily(p, 'run', Math.floor(p.run)); p.run = 0; } }
      if (p.lastV !== 'hub') { p.lastV = 'hub'; p.push({ t: 'v', hp: p.d.hp, mx: p.d.hp, mp: p.d.mp, mm: p.d.mp, u: 0, sh: 0 }); }
    }
  }
}
