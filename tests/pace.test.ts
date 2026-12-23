import { describe, expect, it } from 'vitest';
import { Pace } from '../src/client/gfx/pace.ts';

/** เครื่องจำลอง: จอ hz ซีพียู cpu ms และการ์ดจอ gpu ms ที่ความละเอียดเต็ม (ครึ่งหนึ่งโตตามจำนวนพิกเซล 85 %) */
function play(o: { hz: number; cpu?: number; gpu: number | ((t: number) => number); sec: number; cap?: number; limit?: number; p?: Pace }) {
  const p = o.p ?? new Pace(o.cap), P = 1 / o.hz; let t = 0, busy = 0, done = 0, late = 0, changes = 0; const tail: number[] = [];
  for (let i = 0; i < 60; i++) p.vsync(P); // หน้าโหลด จอวิ่งเต็ม
  while (t < o.sec) {
    const g = typeof o.gpu === 'function' ? o.gpu(t) : o.gpu, cost = Math.max(o.cpu ?? 1, g * (0.15 + 0.85 * p.scale ** 2)) / 1000;
    // งานต่อคิวได้หนึ่งเฟรม ช่วงเฟรมเป็นจำนวนเท่าของรอบจอ
    busy = Math.max(busy, t) + cost; let k = Math.max(1, Math.ceil((busy - t - P) / P - 1e-6)); if (o.limit) k = Math.max(k, Math.round(o.hz / o.limit)); const dt = k * P; t += dt; late = dt;
    p.vsync(dt); if (p.frame(dt)) changes++; if (t > o.sec * 0.7) { tail.push(dt); done += dt; }
  }
  void late; return { fps: tail.length / done, scale: p.scale, changes, p };
}

describe('ตัวคุมความละเอียด', () => {
  it('จำรีเฟรชของจอได้ทั้ง 60 75 120 144 165 240', () => { for (const hz of [60, 75, 120, 144, 165, 240]) { const r = play({ hz, gpu: 1, sec: 4 }); expect(Math.abs(r.p.hz - hz)).toBeLessThan(2); expect(Math.abs(r.p.fps - hz)).toBeLessThan(2); expect(r.scale).toBe(1); } });
  it('เครื่องแรงภาพคมเต็มตลอด ไม่ขยับความละเอียดเลย', () => { for (const [hz, gpu] of [[60, 12], [144, 5], [240, 3]] as const) { const r = play({ hz, gpu, sec: 60 }); expect(r.changes).toBe(0); expect(r.fps).toBeGreaterThan(hz * 0.98); } });
  it('จอ 144 Hz ที่การ์ดจอเกือบทัน ไม่ค้างที่ 72 อีก', () => { const r = play({ hz: 144, gpu: 10, sec: 40 }); expect(r.fps).toBeGreaterThan(108); expect(r.scale).toBeGreaterThanOrEqual(0.75); });
  it('จอ 60 Hz เครื่องอ่อนขึ้นถึง 60 โดยไม่ลดเกินจำเป็น', () => { const r = play({ hz: 60, gpu: 24, sec: 60 }); expect(r.fps).toBeGreaterThan(54); expect(r.scale).toBeGreaterThan(0.7); expect(play({ hz: 60, gpu: 45, sec: 40 }).scale).toBeCloseTo(0.55, 2); });
  it('ไล่เฟรมเรตสูงโดยยอมเสียความคมแค่เล็กน้อย', () => { const r = play({ hz: 240, gpu: 16, sec: 40 }); expect(r.scale).toBeGreaterThanOrEqual(0.75); });
  it('ติดที่ซีพียูหรือเบราว์เซอร์จำกัด 30 fps ให้ภาพคมไว้', () => {
    for (const o of [{ hz: 60, gpu: 5, cpu: 28 }, { hz: 60, gpu: 5, limit: 30 }, { hz: 120, gpu: 3, limit: 60 }]) { let full = 0, all = 0; const p = new Pace(); for (let i = 0; i < 40; i++) { const r = play({ ...o, sec: 5, p }); all++; if (r.scale === 1) full++; } expect(full / all).toBeGreaterThan(0.85); }
  });
  it('ฉากหนักชั่วคราวแล้วเบาลง ความคมกลับมา', () => { const r = play({ hz: 60, gpu: (t) => (t < 25 ? 30 : 9), sec: 150 }); expect(r.scale).toBe(1); expect(r.fps).toBeGreaterThan(58); });
  it('จอเร็ว: ฉากหนักผ่านไปแล้วไม่ค้างที่ภาพเบลอ แม้ยังไม่ถึงรีเฟรชของจอ', () => { const r = play({ hz: 144, gpu: (t) => (t < 15 ? 45 : 24), sec: 120 }); expect(r.scale).toBeGreaterThan(0.64); expect(r.fps).toBeGreaterThan(60); });
  it('ไม่แกว่งขึ้นลงถี่', () => { const r = play({ hz: 60, gpu: 19, sec: 300 }); expect(r.changes).toBeLessThan(16); expect(r.fps).toBeGreaterThan(54); });
  it('สะดุดครั้งเดียวไม่ทำให้ภาพเบลอ และปิดการปรับเองได้', () => {
    const p = new Pace(); for (let i = 0; i < 60; i++) p.vsync(1 / 60); for (let i = 0; i < 1200; i++) p.frame(i % 300 === 100 ? 0.1 : 1 / 60); expect(p.scale).toBe(1);
    const q = new Pace(); q.auto = false; for (let i = 0; i < 60; i++) q.vsync(1 / 60); for (let i = 0; i < 600; i++) q.frame(1 / 25); expect(q.scale).toBe(1); expect(q.fps).toBeCloseTo(25, 0);
  });
  it('เครื่องที่ช้ามาตั้งแต่เปิด ยังไล่ให้ถึง 60 ไม่คิดว่าจอเป็น 30 Hz', () => { const p = new Pace(); for (let i = 0; i < 200; i++) p.vsync(1 / 30); expect(play({ hz: 60, gpu: 24, sec: 40, p }).fps).toBeGreaterThan(54); });
  it('นาฬิกาหยาบ 1 ms หรือจังหวะสั่นไม่ทำให้อ่านจอเพี้ยน', () => {
    for (const hz of [60, 90, 120, 144, 240]) { const p = new Pace(); let t = 0, was = 0; for (let i = 0; i < 4000; i++) { t += 1000 / hz; const T = Math.round(t); p.vsync((T - was) / 1000); was = T; } expect(Math.abs(p.hz - hz)).toBeLessThan(hz * 0.03); }
    for (const hz of [60, 144]) { const p = new Pace(); let t = 0, was = 0, r = 7; for (let i = 0; i < 4000; i++) { t += 1000 / hz; r = (r * 16807) % 2147483647; const T = t + (r / 2147483647) * 2.4; p.vsync((T - was) / 1000); was = T; } expect(Math.abs(p.hz - hz)).toBeLessThan(hz * 0.06); }
  });
  it('ย้ายจอแล้วรู้รีเฟรชใหม่', () => { const p = new Pace(); for (let i = 0; i < 64; i++) p.vsync(1 / 144); p.reset(true); for (let i = 0; i < 64; i++) p.vsync(1 / 60); expect(p.hz).toBeCloseTo(60, 0); });
});
