/**
 * คุมความละเอียดภาพเพื่อให้เฟรมเรตขึ้นไปถึงรีเฟรชของจอ
 *
 * วัดเป็นช่วงสั้น ๆ แล้วลองลดความละเอียดเมื่อไม่ทัน ถ้าลดแล้วไม่เร็วขึ้นแปลว่าติดที่อื่น (ซีพียู หรือเบราว์เซอร์จำกัดเฟรมตอนประหยัดแบต)
 * ให้คืนภาพคมแล้วเว้นไปนานขึ้นก่อนลองใหม่  ไม่จำกัดเฟรมเรตเอง
 */
const WIN = 0.75, SETTLE = 0.3, /** ต่ำกว่านี้ถือว่ากระตุก ยอมลดความคมมากขึ้น */ ROUGH = 52;

export class Pace {
  /** เฟรมต่อวินาทีช่วงล่าสุด */ fps = 0;
  /** รีเฟรชของจอเท่าที่เคยวัดได้ */ hz = 0;
  /** ตัวคูณความละเอียด */ scale = 1;
  /** ปรับความละเอียดเอง */ auto = true;
  /** ความคมต่ำสุดที่ยอมแลกเพื่อไล่เฟรมเรตสูงเมื่อภาพลื่นอยู่แล้ว */ keen = 0.75;
  private l: number[] = []; private t = 0; private skip = 0; private near: number[] = []; private seen = 0;
  private trial: { scale: number; fps: number } | null = null; private wait = 0; private back = 15;
  private calm = 0; private hold = 8; private rose = 0;

  /** cap = ไม่ลดความละเอียดเพื่อไล่เฟรมเรตที่สูงกว่านี้ (เฟรมเรตยังวิ่งเกินได้) */
  constructor(private readonly cap = 120) {}

  /** เฟรมที่จอขอมาจริง ใช้หารีเฟรชของจอ */
  vsync(dt: number) {
    if (dt < 1 / 600 || dt > 0.2) return; const q = this.near; q.push(dt); if (q.length < 32) return;
    // เฟรมที่ตกหล่นยาวเป็นเท่าตัวเสมอ จึงยึดช่วงที่สั้นแล้วเฉลี่ยเฉพาะพวกเดียวกัน (นาฬิกาของบางเบราว์เซอร์ละเอียดแค่ 1 ms)
    q.sort((a, b) => a - b); const b = q[8]!; let n = 0, s = 0; for (const d of q) if (d > b * 0.6 && d < b * 1.4) { n++; s += d; } q.length = 0;
    // ต้องวัดได้สูงขึ้นสองครั้งติดกันจึงเชื่อ
    const hz = n / s, was = this.seen; this.seen = hz; if (Math.min(hz, was) > this.hz * 1.03) this.hz = Math.min(hz, was);
  }
  /** ย้ายไปจออื่นหรือเปลี่ยนคุณภาพ: เริ่มวัดใหม่ */
  reset(screen = false) { if (screen) { this.hz = this.seen = 0; this.near.length = 0; } this.scale = 1; this.trial = null; this.wait = this.calm = this.rose = 0; this.back = 15; this.hold = 8; this.fresh(); }
  /** ทิ้งช่วงที่วัดค้างไว้ (กลับมาจากหน้าโหลดหรือแท็บอื่น) */
  fresh() { this.l.length = 0; this.t = 0; this.skip = SETTLE; }

  /** เรียกทุกเฟรมที่วาดฉาก  คืน true เมื่อความละเอียดเปลี่ยน */
  frame(dt: number): boolean {
    if (this.skip > 0) { this.skip -= dt; return false; }
    this.l.push(dt); this.t += dt; if (this.t < WIN || this.l.length < 8) return false;
    // เฟรมที่ค้างยาวผิดพวก (โหลดของ คอมไพล์เชดเดอร์) ไม่ใช่กำลังของการ์ดจอ
    const l = this.l, mid = [...l].sort((a, b) => a - b)[l.length >> 1]!; let n = 0, s = 0; for (const d of l) if (d <= mid * 3.5) { n++; s += d; }
    this.fps = n / s; const w = this.t; l.length = 0; this.t = 0; const old = this.scale; if (this.auto) this.judge(w); else this.scale = 1;
    if (this.scale !== old) { this.skip = SETTLE; return true; } return false;
  }
  private judge(w: number) {
    // เครื่องที่ช้ามาตลอดจะวัดรีเฟรชได้ต่ำกว่าจริง จึงหวังอย่างน้อย 60 เสมอ
    const goal = Math.min(Math.max(this.hz, 60), this.cap), f = this.fps, T = this.trial; this.trial = null; this.wait -= w; this.rose -= w;
    if (T && f < goal * 0.9 && f < T.fps * 1.04) { this.scale = T.scale; this.wait = this.back; this.back = Math.min(240, this.back * 2); return; }
    if (T) this.back = 15;
    // เคยลดลงมากตอนฉากหนัก แล้วตอนนี้ลื่นเหลือ ๆ ให้คืนความคมก่อน
    const spare = this.scale < this.keen - 0.01 && f > ROUGH * 1.3;
    if (f < goal * 0.9 && !spare) {
      this.calm = 0; if (this.rose > 0) { this.hold = Math.min(120, this.hold * 2); this.rose = 0; } // เพิ่งเพิ่มความคมแล้วไม่ไหว ครั้งหน้ารอนานขึ้น
      const floor = f < ROUGH ? 0.55 : this.keen; if (this.wait > 0 || this.scale <= floor) return;
      this.trial = { scale: this.scale, fps: f }; this.scale = Math.max(floor, this.scale * Math.max(0.8, Math.min(0.93, Math.sqrt(f / goal))));
    } else if (this.scale < 1 && (spare || f > goal * 0.96) && (this.calm += w) > this.hold) { this.calm = 0; this.rose = 6; this.scale = Math.min(1, this.scale / 0.9); }
  }
}
