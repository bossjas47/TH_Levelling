/** เมืองบน Cloudflare: ทุกคนเข้า Durable Object ตัวเดียว (เพื่อนหนึ่งกลุ่ม = พระนครหนึ่งเมือง) */
import { DurableObject } from 'cloudflare:workers';
import { TICK_MS } from '../shared/net.ts';
import { Game, type Sess } from './core/game.ts';
import type { Store } from './core/types.ts';

export interface Env { CITY: DurableObjectNamespace<City> }

class CityStore implements Store {
  constructor(private readonly s: DurableObjectStorage) {}
  async load() { return Object.fromEntries(await this.s.list<unknown>()); }
  async put(k: string, v: unknown) { if (v === null) await this.s.delete(k); else await this.s.put(k, v); }
}

export class City extends DurableObject<Env> {
  private readonly game: Game;
  private readonly sess = new Map<WebSocket, Sess>();
  private timer: ReturnType<typeof setInterval> | null = null;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    this.game = new Game(new CityStore(ctx.storage));
    void ctx.blockConcurrencyWhile(() => this.game.load());
    // ถ้าเมืองเพิ่งเริ่มใหม่ สายที่ค้างจากรอบก่อนไม่มีข้อมูลแล้ว ตัดให้เครื่องผู้เล่นต่อเข้ามาใหม่เอง
    for (const w of ctx.getWebSockets()) try { w.close(1012, 'restart'); } catch { /* ปิดไปแล้ว */ }
  }

  override async fetch(req: Request): Promise<Response> {
    if (new URL(req.url).pathname === '/api/info') return Response.json(this.game.info(), { headers: { 'cache-control': 'no-store' } });
    if (req.headers.get('upgrade')?.toLowerCase() !== 'websocket') return new Response('websocket only', { status: 426 });
    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server);
    const conn = { send: (d: string | ArrayBuffer) => { try { server.send(d); } catch { /* สายหลุดแล้ว รอ close */ } }, close: (c?: number, w?: string) => { try { server.close(c, w); } catch { /* ปิดไปแล้ว */ } } };
    this.sess.set(server, this.game.open(conn, req.headers.get('cf-connecting-ip') ?? ''));
    // เดินเวลาเฉพาะตอนมีคนอยู่ ไม่มีใครแล้วหยุด เมืองจะหลับและไม่กินโควตา
    this.timer ??= setInterval(() => this.beat(), TICK_MS);
    return new Response(null, { status: 101, webSocket: client });
  }
  private beat() {
    if (this.game.busy || this.game.players.size) this.game.tick();
    else if (!this.sess.size && this.timer) { clearInterval(this.timer); this.timer = null; }
  }
  override webSocketMessage(ws: WebSocket, m: string | ArrayBuffer) { const s = this.sess.get(ws); if (s) this.game.message(s, m); else ws.close(1012, 'restart'); }
  override webSocketClose(ws: WebSocket) { this.drop(ws); try { ws.close(1000); } catch { /* ปิดไปแล้ว */ } }
  override webSocketError(ws: WebSocket) { this.drop(ws); }
  private drop(ws: WebSocket) { const s = this.sess.get(ws); if (!s) return; this.sess.delete(ws); this.game.close(s); }
}

/** ทางที่เข้าเซิร์ฟเวอร์เกม ทางอื่นคืน null ให้ผู้เรียกเสิร์ฟไฟล์ */
export function toCity(req: Request, env: Env): Promise<Response> | null {
  const p = new URL(req.url).pathname;
  // เลือกที่ตั้งใกล้ไทยที่สุด (สิงคโปร์/อินโดนีเซีย) ตอนสร้างครั้งแรก
  return p === '/ws' || p === '/api/info' ? env.CITY.get(env.CITY.idFromName('phra-nakhon'), { locationHint: 'apac-se' }).fetch(req) : null;
}
