/** สุ่มแบบกำหนดเมล็ดได้: เซิร์ฟเวอร์กับทุกเครื่องได้ผลเดียวกัน */
export class Rng {
  private s: number;
  constructor(seed: number) {
    this.s = seed >>> 0 || 1;
  }
  next(): number {
    this.s = (this.s + 0x6d2b79f5) >>> 0;
    let t = this.s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  /** จำนวนเต็ม 0..n-1 */
  int(n: number) { return Math.floor(this.next() * n); }
  /** จำนวนเต็ม a..b รวมปลาย */
  between(a: number, b: number) { return a + this.int(b - a + 1); }
  range(a: number, b: number) { return a + (b - a) * this.next(); }
  chance(p: number) { return this.next() < p; }
  pick<T>(l: readonly T[]): T { return l[this.int(l.length)]!; }
  /** เลือกตามน้ำหนัก */
  weigh<T>(l: readonly (readonly [T, number])[]): T {
    let s = 0;
    for (const [, w] of l) s += w;
    let r = this.next() * s;
    for (const [v, w] of l) { r -= w; if (r < 0) return v; }
    return l[l.length - 1]![0];
  }
  shuffle<T>(l: T[]): T[] {
    for (let i = l.length - 1; i > 0; i--) { const j = this.int(i + 1); [l[i], l[j]] = [l[j]!, l[i]!]; }
    return l;
  }
}

export function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const dist2 = (ax: number, az: number, bx: number, bz: number) => (ax - bx) * (ax - bx) + (az - bz) * (az - bz);
/** ผลต่างมุม -PI..PI */
export const angDiff = (a: number, b: number) => { let d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; };
export const turnTo = (a: number, b: number, max: number) => { const d = angDiff(b, a); return Math.abs(d) <= max ? b : a + Math.sign(d) * max; };
/** มุมหันหน้าไปทาง (dx, dz): 0 = +Z */
export const yawTo = (dx: number, dz: number) => Math.atan2(dx, dz);
