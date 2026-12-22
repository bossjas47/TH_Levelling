/** ระบบชน 2 มิติบนพื้น (x,z) ใช้ร่วมกันทั้งเครื่องผู้เล่นและเซิร์ฟเวอร์ */

export interface Solid { x: number; z: number; /** วงกลม */ r: number; /** กล่องหมุนได้: ครึ่งกว้าง/ลึก (ถ้ามี จะไม่ใช้ r) */ hx?: number; hz?: number; yaw?: number; /** ปิดใช้งานชั่วคราว (ของพังแล้ว ประตูเปิดแล้ว) */ off?: boolean; h?: number; id?: number }

const CS = 8;
const key = (i: number, j: number) => (i + 512) * 2048 + (j + 512);

export class Collider {
  private hash = new Map<number, Solid[]>();
  readonly solids: Solid[] = [];
  /** ตารางช่องเดินได้ของดันเจียน */
  grid: { W: number; H: number; ox: number; oz: number; size: number; cell: Uint8Array } | null = null;
  /** ลานบอสทรงกลม  ทางเข้าอยู่ทิศ yaw กว้าง half*2 */
  arena: { x: number; z: number; r: number; yaw: number; half: number } | null = null;
  /** กติกาเพิ่ม (แม่น้ำ ขอบแมพ): แก้พิกัดในตัว p */
  extra: ((p: { x: number; z: number }, r: number) => void) | null = null;

  add(s: Solid): Solid {
    this.solids.push(s);
    const R = s.hx !== undefined ? Math.hypot(s.hx, s.hz!) : s.r;
    for (let i = Math.floor((s.x - R - 1) / CS); i <= Math.floor((s.x + R + 1) / CS); i++)
      for (let j = Math.floor((s.z - R - 1) / CS); j <= Math.floor((s.z + R + 1) / CS); j++) {
        const k = key(i, j);
        const l = this.hash.get(k);
        if (l) l.push(s); else this.hash.set(k, [s]);
      }
    return s;
  }

  near(x: number, z: number): readonly Solid[] {
    return this.hash.get(key(Math.floor(x / CS), Math.floor(z / CS))) ?? NONE;
  }

  private cellAt(i: number, j: number) {
    const g = this.grid!;
    return i < 0 || j < 0 || i >= g.W || j >= g.H ? 0 : g.cell[j * g.W + i]!;
  }

  private inArena(x: number, z: number) {
    const a = this.arena;
    return !!a && (x - a.x) ** 2 + (z - a.z) ** 2 < (a.r + 1.5) ** 2;
  }

  /** ดันวงกลมรัศมี r ออกจากสิ่งกีดขวาง */
  resolve(p: { x: number; z: number }, r: number) {
    for (let it = 0; it < 3; it++) {
      let moved = false;
      if (this.grid) moved = this.pushGrid(p, r) || moved;
      for (const s of this.near(p.x, p.z)) {
        if (s.off) continue;
        if (s.hx === undefined) {
          const dx = p.x - s.x, dz = p.z - s.z, R = r + s.r, d2 = dx * dx + dz * dz;
          if (d2 >= R * R) continue;
          const d = Math.sqrt(d2);
          if (d < 1e-4) p.x = s.x + R;
          else { p.x = s.x + (dx / d) * R; p.z = s.z + (dz / d) * R; }
          moved = true;
        } else {
          const c = Math.cos(s.yaw ?? 0), n = Math.sin(s.yaw ?? 0);
          const dx = p.x - s.x, dz = p.z - s.z;
          const lx = dx * c - dz * n, lz = dx * n + dz * c;
          const qx = Math.max(-s.hx, Math.min(s.hx, lx)), qz = Math.max(-s.hz!, Math.min(s.hz!, lz));
          let ex = lx - qx, ez = lz - qz;
          const d2 = ex * ex + ez * ez;
          let ox = lx, oz = lz;
          if (d2 > 1e-9) {
            if (d2 >= r * r) continue;
            const d = Math.sqrt(d2);
            ex /= d; ez /= d;
            ox = qx + ex * r; oz = qz + ez * r;
          } else {
            const px = s.hx - Math.abs(lx), pz = s.hz! - Math.abs(lz);
            if (px < pz) ox = Math.sign(lx || 1) * (s.hx + r); else oz = Math.sign(lz || 1) * (s.hz! + r);
          }
          p.x = s.x + ox * c + oz * n; p.z = s.z - ox * n + oz * c;
          moved = true;
        }
      }
      if (this.extra) this.extra(p, r);
      if (!moved) break;
    }
  }

  private pushGrid(p: { x: number; z: number }, r: number): boolean {
    const g = this.grid!, a = this.arena;
    if (a && this.inArena(p.x, p.z)) {
      const dx = p.x - a.x, dz = p.z - a.z, s = Math.sin(a.yaw), c = Math.cos(a.yaw);
      const f = dx * s + dz * c, l = dx * c - dz * s;
      // ช่องทางเข้า
      if (f > a.r * 0.8 && Math.abs(l) < a.half) {
        const m = a.half - r;
        if (Math.abs(l) <= m) return false;
        const nl = Math.sign(l) * m;
        p.x += (nl - l) * c; p.z -= (nl - l) * s;
        return true;
      }
      const d = Math.hypot(dx, dz), R = a.r - r;
      if (d <= R) return false;
      p.x = a.x + (dx / d) * R; p.z = a.z + (dz / d) * R;
      return true;
    }
    const S = g.size, fx = (p.x - g.ox) / S, fz = (p.z - g.oz) / S;
    const ci = Math.floor(fx), cj = Math.floor(fz);
    let moved = false;
    if (!this.cellAt(ci, cj)) {
      // หลุดเข้ากำแพง: กลับไปช่องเดินได้ที่ใกล้สุด
      let best = 1e9, bx = p.x, bz = p.z;
      for (let j = cj - 2; j <= cj + 2; j++) for (let i = ci - 2; i <= ci + 2; i++) if (this.cellAt(i, j)) {
        const qx = Math.max(g.ox + i * S + r, Math.min(g.ox + (i + 1) * S - r, p.x)), qz = Math.max(g.oz + j * S + r, Math.min(g.oz + (j + 1) * S - r, p.z));
        const d = (qx - p.x) ** 2 + (qz - p.z) ** 2;
        if (d < best) { best = d; bx = qx; bz = qz; }
      }
      p.x = bx; p.z = bz;
      return true;
    }
    for (let j = cj - 1; j <= cj + 1; j++) for (let i = ci - 1; i <= ci + 1; i++) {
      if (this.cellAt(i, j)) continue;
      const x0 = g.ox + i * S, z0 = g.oz + j * S;
      const qx = Math.max(x0, Math.min(x0 + S, p.x)), qz = Math.max(z0, Math.min(z0 + S, p.z));
      const dx = p.x - qx, dz = p.z - qz, d2 = dx * dx + dz * dz;
      if (d2 >= r * r || d2 < 1e-9) continue;
      const d = Math.sqrt(d2);
      p.x = qx + (dx / d) * r; p.z = qz + (dz / d) * r;
      moved = true;
    }
    return moved;
  }

  /** เดินจากจุดเดิมไปจุดใหม่แบบไถลตามกำแพง */
  move(p: { x: number; z: number }, nx: number, nz: number, r: number) {
    const dx = nx - p.x, dz = nz - p.z, L = Math.hypot(dx, dz);
    const n = Math.max(1, Math.ceil(L / Math.max(0.25, r * 0.7)));
    for (let i = 0; i < n; i++) { p.x += dx / n; p.z += dz / n; this.resolve(p, r); }
  }

  /** ยืนตรงนี้ได้หรือไม่ */
  free(x: number, z: number, r: number): boolean {
    const p = { x, z };
    this.resolve(p, r);
    return Math.abs(p.x - x) + Math.abs(p.z - z) < 0.02;
  }

  /** มองเห็นกันตรง ๆ (ไม่มีกำแพงหรือของใหญ่บัง) */
  sight(x0: number, z0: number, x1: number, z1: number, r = 0.25): boolean {
    const L = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.ceil(L / 1.2));
    for (let i = 1; i < n; i++) if (!this.free(x0 + ((x1 - x0) * i) / n, z0 + ((z1 - z0) * i) / n, r)) return false;
    return true;
  }

  /** ระยะเดินได้ก่อนชน ตามทิศ (ใช้กับท่าพุ่ง) */
  slide(x: number, z: number, yaw: number, d: number, r: number): { x: number; z: number } {
    const p = { x, z };
    this.move(p, x + Math.sin(yaw) * d, z + Math.cos(yaw) * d, r);
    return p;
  }

  /** ทางเดินสั้นสุดบนตาราง: คืนจุดถัดไปที่ควรเดินไป (null = ไปตรง ๆ ได้หรือไม่มีทาง) */
  route(x0: number, z0: number, x1: number, z1: number): { x: number; z: number } | null {
    const g = this.grid;
    if (!g) return null;
    const S = g.size;
    const a = this.idx(x0, z0), b = this.idx(x1, z1);
    if (a < 0 || b < 0 || a === b) return null;
    const flow = this.flow(b);
    let cur = a;
    if (flow[a]! < 0) return null;
    // เดินตามระยะที่ลดลง แล้วเล็งช่องไกลสุดที่มองเห็น
    let tx = x1, tz = z1, seen = false;
    for (let k = 0; k < 14 && cur !== b; k++) {
      const i = cur % g.W, j = (cur / g.W) | 0;
      let nb = cur, nd = flow[cur]!;
      for (const [di, dj] of DIRS) {
        const c = this.cellAt(i + di, j + dj);
        if (!c) continue;
        const q = (j + dj) * g.W + i + di;
        if (flow[q]! >= 0 && flow[q]! < nd) { nd = flow[q]!; nb = q; }
      }
      if (nb === cur) break;
      cur = nb;
      const cx = g.ox + ((cur % g.W) + 0.5) * S, cz = g.oz + (((cur / g.W) | 0) + 0.5) * S;
      if (!seen || this.sight(x0, z0, cx, cz, 0.4)) { tx = cx; tz = cz; seen = true; } else break;
    }
    return { x: tx, z: tz };
  }

  private idx(x: number, z: number) {
    const g = this.grid!, i = Math.floor((x - g.ox) / g.size), j = Math.floor((z - g.oz) / g.size);
    return this.cellAt(i, j) ? j * g.W + i : -1;
  }

  private flows = new Map<number, Int16Array>();
  private flow(b: number): Int16Array {
    let f = this.flows.get(b);
    if (f) return f;
    const g = this.grid!;
    f = new Int16Array(g.W * g.H).fill(-1);
    const q = [b];
    f[b] = 0;
    for (let h = 0; h < q.length; h++) {
      const c = q[h]!, i = c % g.W, j = (c / g.W) | 0;
      for (const [di, dj] of DIRS) if (this.cellAt(i + di, j + dj)) {
        const n = (j + dj) * g.W + i + di;
        if (f[n] === -1) { f[n] = f[c]! + 1; q.push(n); }
      }
    }
    if (this.flows.size > 60) this.flows.clear();
    this.flows.set(b, f);
    return f;
  }
}
const NONE: readonly Solid[] = [];
const DIRS: [number, number][] = [[1, 0], [-1, 0], [0, 1], [0, -1]];
