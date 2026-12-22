/** พื้นที่หนึ่งแห่ง (เมือง เกต ลานประลอง) */
import type { Down, SnapUnit, Up } from '../../shared/net.ts';
import { encodeSnap, SNAP_EVERY } from '../../shared/net.ts';
import type { Game } from './game.ts';
import type { Player } from './player.ts';

export abstract class Zone {
  readonly players = new Map<number, Player>();
  now = 0;
  private tickN = 0;
  dead = false;
  constructor(readonly game: Game, readonly id: string, readonly kind: 'hub' | 'gate' | 'duel') { this.now = game.now; }

  /** ส่งให้ทุกคนที่โหลดฉากเสร็จแล้ว */
  bcast(e: Down, except?: Player) { for (const p of this.players.values()) if (p !== except && p.ready) p.push(e); }
  live(): Player[] { const o: Player[] = []; for (const p of this.players.values()) if (p.ready && p.conn) o.push(p); return o; }

  abstract enter(p: Player): void;
  /** บอกเครื่องผู้เล่นให้สร้างฉากนี้ (ใช้ทั้งตอนเข้าและตอนต่อใหม่) */
  abstract sendZone(p: Player): void;
  /** เครื่องผู้เล่นสร้างฉากเสร็จ */
  onReady(p: Player) { p.ready = true; p.hop = null; p.lastSeen = this.now; p.lastV = ''; }
  leave(p: Player) { this.players.delete(p.id); p.zone = null; p.ready = false; }
  on(_p: Player, _m: Up) {}
  abstract step(dt: number): void;
  protected abstract units(): Iterable<SnapUnit>;
  protected abstract unitCount(): number;

  /** ส่งตำแหน่งทุกตัวให้ทุกคนในโซน */
  snap() {
    if (++this.tickN % SNAP_EVERY || !this.players.size) return;
    const b = encodeSnap(this.now, this.units(), this.unitCount());
    for (const p of this.players.values()) if (p.ready) p.conn?.send(b);
  }
}
