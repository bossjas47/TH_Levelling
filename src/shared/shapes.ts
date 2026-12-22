/** รูปทรงพื้นที่โจมตี: ใช้ตรวจโดนทั้งฝั่งผู้เล่น เงา และศัตรู (พิกัดพื้น x,z หันหน้า 0 = +Z) */
import { angDiff, dist2 } from './rng.ts';

export type Shape =
  /** พัดหน้าตัว */ | { k: 'arc'; r: number; a: number }
  /** แถบตรงหน้าตัว */ | { k: 'line'; r: number; w: number }
  /** วงกลม ห่างไปข้างหน้า fwd */ | { k: 'circle'; r: number; fwd?: number }
  /** วงกลมที่จุดเล็ง */ | { k: 'point'; r: number; reach: number }
  /** กระสุน */ | { k: 'proj'; r: number; speed: number; range: number; n?: number; spread?: number; pierce?: number };

/** จุด (x,z) รัศมี rad อยู่ในรูปทรงที่ยิงจาก (ox,oz) หันมุม yaw หรือไม่  pad = ความผ่อนปรน (เมตร) */
export function inShape(s: Shape, ox: number, oz: number, yaw: number, x: number, z: number, rad: number, pad = 0, px = ox, pz = oz): boolean {
  switch (s.k) {
    case 'arc': {
      const R = s.r + rad + pad, d2 = dist2(ox, oz, x, z);
      if (d2 > R * R) return false;
      if (s.a >= 360) return true;
      const d = Math.sqrt(d2);
      if (d < rad + 0.35) return true;
      const slack = Math.asin(Math.min(1, (rad + pad * 0.5) / d));
      return Math.abs(angDiff(Math.atan2(x - ox, z - oz), yaw)) <= (s.a * Math.PI) / 360 + slack;
    }
    case 'line': {
      const dx = x - ox, dz = z - oz, sn = Math.sin(yaw), cs = Math.cos(yaw);
      const f = dx * sn + dz * cs, w = Math.abs(dx * cs - dz * sn);
      return f > -rad - pad && f < s.r + rad + pad && w < s.w / 2 + rad + pad;
    }
    case 'circle': {
      const f = s.fwd ?? 0, R = s.r + rad + pad;
      return dist2(ox + Math.sin(yaw) * f, oz + Math.cos(yaw) * f, x, z) <= R * R;
    }
    case 'point': {
      const R = s.r + rad + pad;
      return dist2(px, pz, x, z) <= R * R;
    }
    case 'proj': {
      const R = s.r + rad + pad;
      return dist2(px, pz, x, z) <= R * R;
    }
  }
}

/** ระยะไกลสุดที่รูปทรงนี้เอื้อมถึง */
export function reachOf(s: Shape): number {
  switch (s.k) {
    case 'arc': case 'line': return s.r;
    case 'circle': return s.r + (s.fwd ?? 0);
    case 'point': return s.reach + s.r;
    case 'proj': return s.range + s.r;
  }
}
