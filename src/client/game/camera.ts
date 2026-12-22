/** กล้องมุมมองบุคคลที่สาม: หมุนอิสระ หลบกำแพงเอง ถอยออกเมื่อเจอบอส สั่นตามแรงกระแทก */
import * as THREE from 'three';
import type { Collider } from '../../shared/collide.ts';
import { angDiff, clamp } from '../../shared/rng.ts';
import type { Fx } from '../fx/fx.ts';
import { toonShared } from '../gfx/toon.ts';
import type { Stage } from './stage.ts';

/** จุดนี้มีของทึบบังหรือไม่ (คิดความสูงด้วย) */
export function solidAt(col: Collider, x: number, y: number, z: number, pad: number, wall: number): boolean {
  const g = col.grid; if (g && y < wall) {
    const a = col.arena; if (!(a && (x - a.x) ** 2 + (z - a.z) ** 2 < (a.r - pad) ** 2)) { for (const [ox, oz] of [[pad, 0], [-pad, 0], [0, pad], [0, -pad]] as const) { const i = Math.floor((x + ox - g.ox) / g.size), j = Math.floor((z + oz - g.oz) / g.size); if (i < 0 || j < 0 || i >= g.W || j >= g.H || !g.cell[j * g.W + i]) return true; } }
  }
  for (const s of col.near(x, z)) {
    if (s.off || y > (s.h ?? 40)) continue;
    if (s.hx === undefined) { if (s.r > 0.6 && (x - s.x) ** 2 + (z - s.z) ** 2 < (s.r + pad) ** 2) return true; continue; }
    const c = Math.cos(s.yaw ?? 0), n = Math.sin(s.yaw ?? 0), dx = x - s.x, dz = z - s.z; if (Math.abs(dx * c - dz * n) < s.hx + pad && Math.abs(dx * n + dz * c) < s.hz! + pad) return true;
  }
  return false;
}

export class CamRig {
  yaw = 0; pitch = 0.24; /** ระยะที่ผู้เล่นตั้งไว้ */ dist = 5.4; sens = 1; invert = 1;
  /** ใช้ตอนฉากพิเศษ: กล้องไม่ฟังเมาส์ */ hold: { yaw?: number; pitch?: number; dist?: number; up?: number; side?: number } | null = null; private back: number | null = null;
  private cur = 5.4; private focus = new THREE.Vector3(); private p = new THREE.Vector3(); private ready = false; private idle = 0; private t = 0; private fov = 58; kick = 0; private up = 1.5; private side = 0.42; private sideK = 0.42;
  constructor(readonly cam: THREE.PerspectiveCamera) {}
  snap(yaw: number) { this.back = null; this.yaw = yaw; this.pitch = 0.24; this.ready = false; }
  look(dx: number, dy: number) { if (dx || dy) this.idle = 0; this.yaw -= dx * this.sens; this.pitch = clamp(this.pitch + dy * this.sens * this.invert, -0.42, 1.25); }
  /** ทิศเดินบนพื้นจากปุ่ม: x ขวา y หน้า */
  dir(mx: number, my: number) { return Math.atan2(Math.sin(this.yaw) * my - Math.cos(this.yaw) * mx, Math.cos(this.yaw) * my + Math.sin(this.yaw) * mx); }
  update(dt: number, me: { x: number; y: number; z: number; yaw: number }, st: Stage, fx: Fx, o: { lock?: { x: number; y: number; z: number; h: number } | null; big?: number; run?: boolean; follow?: boolean; fast?: number; /** ผู้ชม: หันช้า ๆ และรอนานกว่าก่อนหันให้เอง */ calm?: boolean; /** หมุนรอบเองเมื่อไม่แตะ */ drift?: number }) {
    this.t += dt; this.idle += dt; const c = this.cam, H = this.hold;
    if (o.lock) { const w = Math.atan2(o.lock.x - me.x, o.lock.z - me.z); if (this.idle > (o.calm ? 2.2 : 0.35)) { this.yaw += angDiff(w, this.yaw) * Math.min(1, dt * (o.calm ? 1.5 : 5.5)); if (!o.calm) this.pitch += (0.2 - this.pitch) * Math.min(1, dt * 1.6); } }
    else if (o.drift && this.idle > 4) this.yaw += dt * o.drift;
    else if (o.follow && o.run && this.idle > 0.9) { const d = angDiff(me.yaw, this.yaw); if (Math.abs(d) < 2.5) this.yaw += d * Math.min(1, dt * 0.75); }
    if (H?.yaw !== undefined && this.back === null) this.back = this.yaw; if (!H && this.back !== null) { const d = angDiff(this.back, this.yaw); this.yaw += d * Math.min(1, dt * 6); if (Math.abs(d) < 0.02 || this.idle < 0.05) this.back = null; }
    if (H) { if (H.yaw !== undefined) this.yaw += angDiff(H.yaw, this.yaw) * Math.min(1, dt * 4); if (H.pitch !== undefined) this.pitch += (H.pitch - this.pitch) * Math.min(1, dt * 4); }
    const up = H?.up ?? 1.5 + (o.big ?? 0) * 0.55; this.up += (up - this.up) * Math.min(1, dt * 4); const fx0 = me.x, fy = me.y + this.up, fz = me.z;
    const first = !this.ready; if (first) { this.focus.set(fx0, fy, fz); this.ready = true; } const k = 1 - Math.exp(-dt * 16); this.focus.x += (fx0 - this.focus.x) * k; this.focus.z += (fz - this.focus.z) * k; this.focus.y += (fy - this.focus.y) * (1 - Math.exp(-dt * 9));
    const want = (H?.dist ?? this.dist) + (o.big ?? 0) * 2.6, sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch), dx = -sn * cp, dy = sp, dz = -cs * cp;
    // ไล่จากหัวไปหากล้อง หยุดก่อนถึงกำแพง
    let L = want; const wall = st.kind === 'gate' ? 6.6 : 0, ring = st.kind === 'duel' ? 30 * 30 : 1e9; for (let s = 0.5; s <= want; s += 0.22) { const x = this.focus.x + dx * s, y = this.focus.y + dy * s, z = this.focus.z + dz * s; if (x * x + z * z > ring || solidAt(st.col, x, y, z, 0.22, wall) || y < st.yAt(x, z) + 0.22) { L = Math.max(0.9, s - 0.28); break; } }
    this.cur = first ? L : L < this.cur ? this.cur + (L - this.cur) * Math.min(1, dt * 22) : this.cur + (L - this.cur) * Math.min(1, dt * 3.4);
    this.sideK += ((H?.side ?? this.side * Math.min(1, this.cur / 4) * (o.big ? 0.4 : 1)) - this.sideK) * Math.min(1, dt * 6); const side = this.sideK, rx = -cs * side, rz = sn * side;
    c.position.set(this.focus.x + dx * this.cur + rx, Math.max(st.yAt(this.focus.x + dx * this.cur, this.focus.z + dz * this.cur) + 0.25, this.focus.y + dy * this.cur), this.focus.z + dz * this.cur + rz);
    const q = fx.shake * fx.shake, n = (a: number) => Math.sin(this.t * a) * 0.6 + Math.sin(this.t * a * 1.7 + 2) * 0.4;
    c.up.set(0, 1, 0); c.lookAt(this.focus.x + rx, this.focus.y + dy * 0.1, this.focus.z + rz); if (q > 0.0005) { c.rotateX(n(41) * q * 0.035); c.rotateY(n(37) * q * 0.035); c.rotateZ(n(29) * q * 0.03); c.position.x += n(47) * q * 0.12; c.position.y += n(43) * q * 0.12; }
    // จอหนังใหญ่: พุ่งเข้าหาเงาทันที แล้วค่อยถอยกลับ
    this.kick *= Math.exp(-dt * 7); const pop = fx.framing, F = pop ? 36 : 58 + (o.fast ?? 0) * 5 - this.kick * 7; if (Math.abs(F - this.fov) > 0.02) { this.fov += (F - this.fov) * Math.min(1, dt * (pop ? 30 : 6)); const wide = c.aspect < 1 ? 14 : 0; c.fov = this.fov + wide; c.updateProjectionMatrix(); }
    // ให้ชั้นวาดรู้ว่าเราอยู่ตรงไหนของจอ จะได้เจาะตัวใหญ่ที่มาบัง
    c.updateMatrixWorld(); this.p.set(me.x, me.y + 1.05, me.z).applyMatrix4(c.matrixWorldInverse); const z = -this.p.z, R = toonShared.uRes.value; if (z > 1.6) { this.p.applyMatrix4(c.projectionMatrix); toonShared.uSee.value.set((this.p.x * 0.5 + 0.5) * R.x, (this.p.y * 0.5 + 0.5) * R.y, z, (R.y * 0.95) / (z * Math.tan((c.fov * Math.PI) / 360))); } else toonShared.uSee.value.w = 0;
  }
}
