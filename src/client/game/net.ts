/** สายเชื่อมกับเซิร์ฟเวอร์: ต่อใหม่เองเมื่อหลุด และประเมินเวลาเซิร์ฟเวอร์จากรอบที่ไวที่สุด */
import { decodeSnap, type Down, encodeState, PROTO, type SnapUnit, type Up } from '../../shared/net.ts';

export interface Login { code: string; name: string; pin: string; token?: string }
export type NetState = 'off' | 'join' | 'on' | 'lost';

export class Net {
  state: NetState = 'off';
  /** เวลาไป-กลับล่าสุด (ms) */ rtt = 80;
  onMsg: (m: Down) => void = () => {};
  onSnap: (t: number, l: SnapUnit[]) => void = () => {};
  onState: (s: NetState, why?: string) => void = () => {};
  private ws: WebSocket | null = null;
  private who: Login | null = null;
  private off = 0; private synced = false; private best: { rtt: number; off: number; at: number }[] = [];
  private pingAt = 0; private pings = 0; private tries = 0; private retryAt = 0; private lastIn = 0; private stateAt = 0; private last = { x: 0, z: 0, yaw: 0, mv: -1 };
  /** ไบต์ที่รับ ใช้แสดงตอนตรวจงาน */ bytes = 0;

  /** เวลาเซิร์ฟเวอร์โดยประมาณ */
  now() { return performance.now() + this.off; }
  url() { const q = new URLSearchParams(location.search).get('ws'); return q ?? `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`; }
  connect(l: Login) { this.who = l; this.tries = 0; this.open(); }
  private open() {
    this.kill(); const ws = new WebSocket(this.url()); this.ws = ws; ws.binaryType = 'arraybuffer'; this.set(this.state === 'lost' ? 'lost' : 'join');
    ws.onopen = () => { this.lastIn = performance.now(); this.best = []; this.synced = false; this.pings = 0; this.pingAt = 0; const l = this.who!; this.raw(JSON.stringify({ t: 'hello', v: PROTO, ...l } satisfies Up)); };
    ws.onmessage = (e: MessageEvent<string | ArrayBuffer>) => {
      this.lastIn = performance.now();
      if (typeof e.data !== 'string') { this.bytes += e.data.byteLength; const s = decodeSnap(e.data); if (s) this.onSnap(s.t, s.l); return; }
      this.bytes += e.data.length;
      for (const m of JSON.parse(e.data) as Down[]) {
        if (m.t === 'pong') this.sync(m.c, m.s);
        else {
          if (m.t === 'hi') { if (!this.synced) this.off = m.now - performance.now(); this.tries = 0; this.set('on'); }
          if (m.t === 'no') { this.who = null; this.set('off', m.m); }
          this.onMsg(m);
        }
      }
    };
    ws.onclose = () => { if (this.ws !== ws) return; this.ws = null; if (!this.who) { if (this.state !== 'off') this.set('off'); return; } this.set('lost'); this.retryAt = performance.now() + Math.min(6000, 400 * 1.7 ** this.tries++); };
    ws.onerror = () => {};
  }
  private kill() { const w = this.ws; this.ws = null; if (w) { w.onclose = w.onmessage = w.onopen = null; try { w.close(); } catch { /* ปิดไปแล้ว */ } } }
  close() { this.who = null; this.kill(); this.set('off'); }
  get name() { return this.who?.name ?? ''; }
  /** จำรหัสตั๋วไว้ใช้ตอนต่อใหม่ */
  token(t: string) { if (this.who) this.who = { ...this.who, token: t }; }
  private set(s: NetState, why?: string) { if (s === this.state && !why) return; this.state = s; this.onState(s, why); }
  private sync(c: number, s: number) {
    const t = performance.now(), rtt = Math.max(1, t - c); this.rtt = rtt;
    this.best = this.best.filter((b) => t - b.at < 40000); this.best.push({ rtt, off: s + rtt / 2 - t, at: t });
    const b = this.best.reduce((a, q) => (q.rtt < a.rtt ? q : a));
    // ขยับทีละน้อยเพื่อไม่ให้ภาพกระตุก
    if (!this.synced || Math.abs(b.off - this.off) > 250) this.off = b.off; else this.off += (b.off - this.off) * 0.3;
    this.synced = this.pings > 3;
  }
  send(m: Up) { if (this.ws?.readyState === 1) this.raw(JSON.stringify(m)); }
  private raw(d: string | ArrayBuffer) { this.ws!.send(d); }
  /** ส่งตำแหน่ง: ถี่ตอนขยับ ห่างตอนยืนนิ่ง */
  pos(x: number, z: number, yaw: number, mv: number, force = false) {
    if (this.ws?.readyState !== 1) return;
    const t = performance.now(), l = this.last, moved = Math.abs(x - l.x) + Math.abs(z - l.z) > 0.02 || mv !== l.mv || Math.abs(yaw - l.yaw) > 0.04;
    if (!force && t - this.stateAt < (moved ? 95 : 900)) return;
    this.stateAt = t; l.x = x; l.z = z; l.yaw = yaw; l.mv = mv; this.raw(encodeState(this.now(), x, z, yaw, mv));
  }
  tick() {
    const t = performance.now();
    if (!this.ws) { if (this.who && t > this.retryAt) this.open(); return; }
    if (this.ws.readyState !== 1) return;
    if (t > this.pingAt) { this.pingAt = t + (this.pings++ < 6 ? 220 : 2500); this.raw(JSON.stringify({ t: 'ping', c: t, r: Math.round(this.rtt) } satisfies Up)); }
    if (t - this.lastIn > 9000) { this.lastIn = t; const w = this.ws; this.ws = null; w.onclose = null; w.close(); this.set('lost'); this.retryAt = t + 300; }
  }
}
