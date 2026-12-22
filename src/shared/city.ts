/** ผังกรุงเทพหลังรอยแยก (~400×400 ม.) สร้างแบบกำหนดเมล็ด: ทุกเครื่องและเซิร์ฟเวอร์ได้เหมือนกัน
 *  ในไฟล์นี้คิดเป็น x ตะวันออก, y เหนือ แล้วแปลงเป็น three.js (x, z = -y) ตอนส่งออก  yaw 0 = หันหน้าไปทิศใต้ */
import { Collider } from './collide.ts';
import { GATES, GATE_IDS } from './data/gates.ts';
import { PIECE_META, type PieceMeta } from './data/mobs.ts';
import { clamp, Rng } from './rng.ts';

export const HALF = 197;
export type Pt = [number, number];

// ---------------------------------------------------------------- น้ำ
function smooth(p: Pt[], n = 8): Pt[] {
  const o: Pt[] = [];
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[Math.max(0, i - 1)]!, b = p[i]!, c = p[i + 1]!, d = p[Math.min(p.length - 1, i + 2)]!;
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      const f = (j: 0 | 1) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t2 + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t3);
      o.push([f(0), f(1)]);
    }
  }
  o.push(p[p.length - 1]!);
  return o;
}
export const RIVER = { half: 22, pts: smooth([[-14, 262], [-28, 200], [-42, 150], [-88, 80], [-112, 20], [-106, -45], [-72, -105], [-25, -155], [10, -200], [40, -258]]) };
export const CANAL = { half: 6, pts: smooth([[-86, -112], [-112, -122], [-140, -124], [-168, -132], [-196, -128], [-236, -132]]) };
export const LAKE = { x: 157, y: -96, r: 19 };

/** ระยะจากจุดถึงเส้น พร้อมจุดใกล้สุด */
export function nearLine(pts: readonly Pt[], x: number, y: number): { d: number; x: number; y: number; dx: number; dy: number } {
  let best = 1e18, bx = 0, by = 0, tx = 1, ty = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i]!, [cx, cy] = pts[i + 1]!, ux = cx - ax, uy = cy - ay, L = ux * ux + uy * uy;
    const t = clamp(((x - ax) * ux + (y - ay) * uy) / L, 0, 1), qx = ax + ux * t, qy = ay + uy * t, d = (x - qx) ** 2 + (y - qy) ** 2;
    if (d < best) { best = d; bx = qx; by = qy; const l = Math.sqrt(L); tx = ux / l; ty = uy / l; }
  }
  return { d: Math.sqrt(best), x: bx, y: by, dx: tx, dy: ty };
}
/** ระยะถึงขอบน้ำ (ลบ = อยู่ในน้ำ) */
export function waterDist(x: number, y: number): number {
  return Math.min(nearLine(RIVER.pts, x, y).d - RIVER.half, nearLine(CANAL.pts, x, y).d - CANAL.half, Math.hypot(x - LAKE.x, y - LAKE.y) - LAKE.r);
}

// ---------------------------------------------------------------- ถนน
export interface Road { pts: Pt[]; half: number; kind: 'road' | 'lane' | 'path'; walk: number }
const R = (kind: Road['kind'], half: number, walk: number, ...pts: Pt[]): Road => ({ kind, half, walk, pts });
export const ROADS: Road[] = [
  R('road', 6, 3, [5, 150], [6, 100], [8, 72], [5, 22], [5, -50]),
  R('road', 6, 3, [10, 150], [118, 150], [150, 142], [196, 138]),
  R('road', 5, 3, [6, 104], [118, 104], [142, 92], [196, 88]),
  R('road', 5, 3, [5, -4], [196, -4]),
  R('road', 6.2, 3.4, [-34, -50], [92, -50]),
  R('road', 8, 3, [118, 196], [118, -196]),
  R('lane', 4, 1.5, [75, 104], [75, 68], [77, -4]),
  R('lane', 4, 1.5, [62, -4], [62, -50]),
  R('lane', 3.5, 1.5, [28, -50], [26, -104], [-2, -128]),
  R('road', 5, 3, [-2, -128], [40, -116], [84, -112], [118, -112]),
  R('road', 5, 3, [118, -50], [178, -48]),
  R('path', 4, 0, [-94, 150], [-122, 130], [-148, 80], [-154, 30], [-154, -20], [-168, -56], [-170, -92], [-150, -110], [-124, -112]),
  R('path', 3, 0, [-160, -42], [-126, -54]),
  R('path', 2.6, 0, [142, 60], [142, -4]),
];
export function roadDist(x: number, y: number): number {
  let b = 1e9;
  for (const r of ROADS) b = Math.min(b, nearLine(r.pts, x, y).d - r.half);
  return b;
}
/** ลานปูพื้น */
export const PLAZAS: { x: number; y: number; r: number; kind: 'stone' | 'grass' | 'market' }[] = [
  { x: 70, y: 104, r: 22, kind: 'stone' }, { x: 8, y: 72, r: 23, kind: 'stone' }, { x: 5, y: 22, r: 14, kind: 'stone' }, { x: 95, y: 32, r: 19, kind: 'stone' }, { x: 62, y: -16, r: 10, kind: 'stone' },
  { x: 84, y: -50, r: 15, kind: 'stone' }, { x: 143, y: 72, r: 17, kind: 'stone' }, { x: 160, y: 160, r: 30, kind: 'market' }, { x: -145, y: -82, r: 25, kind: 'stone' }, { x: 84, y: -128, r: 13, kind: 'stone' },
  { x: 178, y: -44, r: 12, kind: 'stone' }, { x: -160, y: 4, r: 11, kind: 'stone' }, { x: -47, y: 98, r: 10, kind: 'stone' }, { x: 118, y: 150, r: 14, kind: 'stone' },
  { x: -15, y: 14, r: 20, kind: 'grass' }, { x: -15, y: 40, r: 16, kind: 'grass' }, { x: 157, y: -96, r: 38, kind: 'grass' }, { x: 52, y: 42, r: 22, kind: 'grass' },
];

// ---------------------------------------------------------------- ชิ้นส่วน
export interface CityPiece { f: 'city_landmarks' | 'city_street'; p: string; /** พิกัด three */ x: number; z: number; yaw: number; y: number; s: number; sx: number; row: number; solid: boolean }

/** สะพานขึง: กลาง (-42,150) ยาว 104 กว้าง 11 ผิวพื้นโค้ง */
export const BRIDGE = { x: -42, y: 150, half: 52, w: 5.5 };
export const RING = { x: 95, y: 32, r: 13.35 };
/** ท่าเรือ (เดินได้): กลาง มุมหัน ครึ่งกว้าง/ลึก */
export const PIERS: { x: number; y: number; yaw: number; hx: number; hy: number }[] = [];

export interface Spot { id: string; name: string; who?: string; x: number; z: number; yaw: number; r: number; act: 'quest' | 'army' | 'forge' | 'tea' | 'trader' | 'duel' | 'mirror' | 'gate' | 'boat' | 'train' | 'dummy'; gate?: string; to?: string }
export const SPOTS: Spot[] = [];
export const SPAWN = { x: 70, z: -112, yaw: 0 };

export interface City { pieces: CityPiece[]; col: Collider; trainY: number }
let made: City | null = null;

export function buildCity(): City {
  if (made) return made;
  const rng = new Rng(20261);
  const out: CityPiece[] = [], col = new Collider();
  const used: { x: number; y: number; r: number }[] = [];
  const LM = PIECE_META.city_landmarks ?? {}, ST = PIECE_META.city_street ?? {};
  const taken = (x: number, y: number, r: number) => used.some((u) => (u.x - x) ** 2 + (u.y - y) ** 2 < (u.r + r) ** 2);
  const reserve = (x: number, y: number, r: number) => used.push({ x, y, r });

  /** วางหนึ่งชิ้น  yaw เป็นองศา (0 ใต้, 90 ตะวันออก, 180 เหนือ, -90 ตะวันตก) */
  const put = (p: string, x: number, y: number, deg = 0, o: { s?: number; sx?: number; y?: number; row?: number; solid?: boolean; keep?: number } = {}) => {
    const lm = p in LM;
    const yaw = (deg * Math.PI) / 180, s = o.s ?? 1, m = (lm ? LM : ST)[p] as (PieceMeta & { solids?: number[][]; rails?: number[][]; arcs?: number[][] }) | undefined;
    const q: CityPiece = { f: lm ? 'city_landmarks' : 'city_street', p, x, z: -y, yaw, y: o.y ?? 0, s, sx: o.sx ?? 1, row: o.row ?? 0, solid: o.solid !== false };
    out.push(q);
    if (o.keep) reserve(x, y, o.keep);
    if (o.solid !== false && m) {
      if (m.box) col.add({ x, z: -y, r: 0, hx: m.box[0] * s * q.sx, hz: m.box[1] * s, yaw, h: m.h });
      else if (m.r) col.add({ x, z: -y, r: m.r * s, h: m.h });
      const c = Math.cos(yaw), n = Math.sin(yaw);
      const at = (lx: number, ly: number) => ({ x: x + (lx * c - ly * n) * s, z: -y + (-lx * n - ly * c) * s });
      for (const k of m.solids ?? []) col.add({ ...at(k[0]!, k[1]!), r: 0, hx: k[2]! * s, hz: k[3]! * s, yaw });
      for (const k of m.rails ?? []) {
        const L = k[2]! - k[0]!, n2 = 8;
        for (let i = 0; i < n2; i++) col.add({ ...at(k[0]! + (L * (i + 0.5)) / n2, k[1]!), r: 0, hx: (L / n2 / 2) * s, hz: 0.25, yaw });
      }
      for (const k of m.arcs ?? []) for (let a = k[1]! + 5; a < k[2]!; a += 10) {
        const t = (a * Math.PI) / 180, g = at(Math.cos(t) * k[0]!, Math.sin(t) * k[0]!);
        col.add({ ...g, r: 0, hx: k[0]! * 0.092 * s, hz: 0.18, yaw: yaw + t - Math.PI / 2 });
      }
    }
    return q;
  };
  /** หันหน้าไปหาจุด */
  const face = (x: number, y: number, tx: number, ty: number) => (Math.atan2(tx - x, -(ty - y)) * 180) / Math.PI;
  const spot = (id: string, act: Spot['act'], name: string, x: number, y: number, deg: number, r: number, o: Partial<Spot> = {}) => SPOTS.push({ id, act, name, x, z: -y, yaw: (deg * Math.PI) / 180, r, ...o });

  // ============ แลนด์มาร์ก
  put('bridge', BRIDGE.x, BRIDGE.y, 0);
  reserve(-85, 150, 16); reserve(12, 150, 10);
  // เขตวังเก่า: กำแพงล้อม มองข้ามเห็นหลังคาทองข้างใน
  const wx0 = -74, wx1 = -26, wy0 = -30, wy1 = 42;
  for (let i = 0; i < 4; i++) { put('court_wall', wx0 + 6 + i * 12, wy1, 180); put('court_wall', wx0 + 6 + i * 12, wy0, 0); }
  for (let i = 0; i < 6; i++) put('court_wall', wx0, wy0 + 6 + i * 12, -90);
  for (let i = 0; i < 3; i++) { put('court_wall', wx1, wy0 + 5.25 + i * 10.5, 90, { sx: 0.875 }); put('court_wall', wx1, wy1 - 5.25 - i * 10.5, 90, { sx: 0.875 }); }
  put('court_gate', wx1, 6, 90);
  put('court_chedi', -60, 26, 0); put('court_hall', -48, 4, 90); put('court_hall_b', -62, -16, 0); put('court_hall_b', -42, 32, 0); put('court_chedi', -40, -18, 0, { s: 0.6 });
  col.add({ x: -50, z: -6, r: 0, hx: 24, hz: 36, yaw: 0 });
  reserve(-50, 6, 40); reserve(-50, -20, 28); reserve(-50, 30, 28);
  put('red_posts', 5, 22, 90, { keep: 14 });
  put('fourwing', 8, 72, 45, { keep: 23 });
  put('bellhill', 52, 42, -90, { keep: 20 });
  put('prang_main', -145, -82, 0, { keep: 25 });
  for (const [a, b] of [[-15, -15], [15, -15], [-15, 15], [15, 15]] as const) put('prang_small', -145 + a, -82 + b, 0);
  put('spike', 143, 72, 0, { keep: 16 });
  put('dragon_gate', -27, -50, -90); reserve(-27, -50, 8);
  put('arch_station', 82, -73, 180, { keep: 23 }); reserve(68, -73, 12); reserve(97, -73, 12);
  put('clock_tower', 160, 160, 0, { keep: 6 });
  put('block_tower', 95, -152, 20, { keep: 18 });
  put('duel_ring', RING.x, RING.y, 0, { keep: 17 });
  put('mirror', 70, 122, 0, { keep: 4 });
  // รถไฟฟ้า
  for (let i = 0; i < 24; i++) put('sky_track', 118, 188 - i * 16, 90, { solid: false });
  for (let i = 0; i < 24; i++) { const y = 196 - i * 16; if (Math.abs(y - 0) > 24 && Math.abs(y - 116) > 24) put('sky_pillar', 118, y, 90); }
  put('sky_station', 118, 4, 90); put('sky_station', 118, 124, 90);

  // ============ จุดบริการรอบลานเริ่มเกม
  const sv = (p: string, x: number, y: number, keep: number) => put(p, x, y, face(x, y, 70, 104), { keep });
  sv('quest_board', 55.5, 113, 3); sv('tea_cart', 84.5, 113, 3.4); sv('forge', 87.5, 96, 4); sv('trader', 52.5, 96, 3.6); put('shadow_stage', 70, 84.5, 180, { keep: 5 });
  spot('lung', 'quest', 'กระดานภารกิจ', 57.5, 111.5, face(57.5, 111.5, 70, 104), 3.4, { who: 'ลุงเข้ม' });
  spot('pa', 'tea', 'รถชาเย็น', 82.6, 111.2, face(82.6, 111.2, 70, 104), 3.4, { who: 'ป้าแดงชาเย็น' });
  spot('chang', 'forge', 'เตาตีเหล็ก', 85, 98, face(85, 98, 70, 104), 3.6, { who: 'ช่างเปี๊ยก' });
  spot('trader', 'trader', 'แผงนายหน้าเงียบ', 55, 97.6, face(55, 97.6, 70, 104), 3.4, { who: 'นายหน้าเงียบ' });
  spot('khru', 'army', 'โรงหนังเงา', 73.6, 87.6, 180, 4, { who: 'ครูหนัง' });
  spot('yak', 'duel', 'ลานประลอง', 81.5, 40, face(81.5, 40, 76, 44), 4, { who: 'พี่ยักษ์' });
  spot('mirror', 'mirror', 'กระจกเงา', 70, 119.4, 180, 3);
  for (const [i, x] of [92, 95.5, 99].entries()) { put('dummy', x, 113 - i * 0.6, -120, { solid: false }); col.add({ x, z: -(113 - i * 0.6), r: 0.4 }); }
  spot('dummy', 'dummy', 'หุ่นซ้อม', 95.5, 110, 0, 5); reserve(95.5, 112, 6);
  // เกต
  for (const g of GATE_IDS) {
    const G = GATES[g], deg = (G.yaw * 180) / Math.PI, [x, y] = G.at;
    put('gate_base', x, y, deg, { solid: false, keep: 9 });
    const c = Math.cos(G.yaw), n = Math.sin(G.yaw);
    for (const k of [-2.9, 2.9]) col.add({ x: x + k * c, z: -y - k * n, r: 0.9 });
    spot(`gate${g}`, 'gate', `เกต ${g} · ${G.name}`, x + n * 1.6, y - c * 1.6, deg, 4.6, { gate: g });
  }
  // ท่าเรือข้ามฟาก
  const pier = (p: 'pier' | 'boat_stop', x: number, y: number, deg: number) => { put(p, x, y, deg, { solid: false, keep: 5 }); PIERS.push({ x, y, yaw: (deg * Math.PI) / 180, hx: 3, hy: 4 }); };
  const dock = (id: string, name: string, to: string, t: Pt, side: 1 | -1) => {
    const q = nearLine(RIVER.pts, t[0], t[1]), nx = q.dy * side, ny = -q.dx * side;
    const px = q.x + nx * 19.5, py = q.y + ny * 19.5, deg = face(px, py, q.x + nx * 60, q.y + ny * 60);
    pier('boat_stop', px, py, deg);
    spot(id, 'boat', name, px, py, deg, 3.6, { to });
    put('longtail', q.x + nx * 13.2, q.y + ny * 13.2, (Math.atan2(q.dx, -q.dy) * 180) / Math.PI, { solid: false, y: -0.55 });
  };
  dock('boatE', 'ท่าวังเก่า', 'boatW', [-81, -46], -1);
  dock('boatW', 'ท่าปรางค์', 'boatE', [-120, -52], 1);
  dock('boatS', 'ท่าตลาดน้อย', 'boatW', [-6, -140], -1);
  // สะพานลอยน้ำไปเกต S
  {
    const G = GATES.S, q = nearLine(RIVER.pts, G.at[0], G.at[1]), nx = -q.dy * -1, ny = -q.dx, deg = (G.yaw * 180) / Math.PI;
    const e = Math.sign((G.at[0] - q.x) * nx + (G.at[1] - q.y) * ny) || 1;
    for (const d of [5.5, 11.5, 17.5, 23]) { const x = q.x + nx * e * d, y = q.y + ny * e * d; put('pier', x, y, deg, { solid: false, y: -0.02 }); PIERS.push({ x, y, yaw: G.yaw, hx: 4.4, hy: 4 }); }
    for (const k of [-1, 1]) { const x = q.x + nx * e * 7.5 + q.dx * k * 5.6, y = q.y + ny * e * 7.5 + q.dy * k * 5.6; put('pier', x, y, deg, { solid: false, y: -0.02 }); PIERS.push({ x, y, yaw: G.yaw, hx: 3, hy: 4 }); }
  }
  // สถานีรถไฟฟ้า = จุดเดินทาง
  spot('trainM', 'train', 'สถานีกลางเมือง', 109.4, 14, 0, 3.4, { to: 'trainN' });
  spot('trainN', 'train', 'สถานีตลาดนัด', 109.4, 134, 0, 3.4, { to: 'trainM' });

  // ============ ตึกแถวริมถนน
  const SHOPS = ['shop_a', 'shop_b', 'shop_c', 'shop_d', 'shop_e', 'shop_f'], NEON = ['neon_a', 'neon_b', 'neon_c', 'neon_d', 'neon_e', 'neon_f', 'neon_g', 'neon_h'];
  let last = '', rowId = 0;
  const shops: { x: number; y: number; id: number }[] = [];
  /** ชนกับตึกแถวแถวอื่นหรือไม่ (ตึกลึก 12 ม. แทนด้วยวงกลมสามวง) */
  const hitsShop = (x: number, y: number, r: number, id = -1) => shops.some((q) => q.id !== id && (q.x - x) ** 2 + (q.y - y) ** 2 < (r + 2.1) ** 2);
  /** แถวตึกตามแนวหน้า (x0,y0)->(x1,y1) หันหน้าไปทาง deg */
  const row = (x0: number, y0: number, x1: number, y1: number, deg: number, o: { ruin?: number; neon?: number; gap?: number; skip?: [number, number][] } = {}) => {
    const L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L, a = (deg * Math.PI) / 180;
    const bx = -Math.sin(a), by = Math.cos(a), id = ++rowId; // ทิศหลังตึก
    for (let t = 2; t <= L - 1.9; t += 4) {
      if (o.skip?.some(([p, q]) => t > p && t < q)) continue;
      const fx = x0 + ux * t, fy = y0 + uy * t, cx = fx + bx * 6, cy = fy + by * 6;
      if (rng.chance(o.gap ?? 0) || taken(cx, cy, 3) || [-4, 0, 4].some((k) => hitsShop(cx + bx * k, cy + by * k, 2, id)) || waterDist(cx, cy) < 8.5 || roadDist(fx, fy) < 0.8 || roadDist(cx, cy) < 3 || roadDist(fx + bx * 12, fy + by * 12) < 0.8) continue;
      let p = rng.chance(o.ruin ?? 0.05) ? rng.pick(['ruin_a', 'ruin_b']) : rng.pick(SHOPS);
      if (p === last) p = rng.pick(SHOPS);
      last = p;
      put(p, cx, cy, deg, { row: rng.int(8) });
      for (const k of [-4, 0, 4]) shops.push({ x: cx + bx * k, y: cy + by * k, id });
      const sg = (ST[p] as { sign?: number[] } | undefined)?.sign;
      if (sg && rng.chance(o.neon ?? 0.35)) { const c = Math.cos(a), n = Math.sin(a); put(rng.pick(NEON), cx + sg[0]! * c - sg[1]! * n, cy + sg[0]! * n + sg[1]! * c, deg, { y: sg[2]!, solid: false }); }
    }
  };
  // เยาวราช: ถนนนีออนสองฝั่ง
  row(-20, -40.2, 74, -40.2, 0, { neon: 0.95, skip: [[16, 34], [75.5, 88.5]] });
  row(-20, -59.8, 56, -59.8, 180, { neon: 0.95, skip: [[42, 54]] });
  // หลังเยาวราช หันออกถนนกลาง
  row(14, -12.2, 50, -12.2, 180, { neon: 0.3 });
  row(86, -12.2, 106, -12.2, 180, { neon: 0.3 });
  row(130, -12.4, 190, -12.4, 180, { neon: 0.4, skip: [[14, 24]] });
  row(84, 4.2, 106, 4.2, 0, { neon: 0.3 });
  row(168, 4.2, 192, 4.2, 0, { neon: 0.3 });
  // ถนนหน้าวัง
  row(14.6, 4, 14.6, 16, -90, { neon: 0.2 });
  row(14.6, 34, 14.6, 50, -90, { neon: 0.2 });
  // ถนนเหนือ
  row(20, 141, 106, 141, 180, { neon: 0.35, gap: 0.04 });
  row(16, 159, 106, 159, 0, { neon: 0.35, gap: 0.04 });
  row(24, 112.2, 46, 112.2, 0, { neon: 0.3 });
  row(24, 95.8, 46, 95.8, 180, { neon: 0.3 });
  row(94, 95.8, 106, 95.8, 180, { neon: 0.3 });
  // สองข้างรถไฟฟ้า
  row(107, 52, 107, 88, 90, { neon: 0.4 });
  row(129, 98, 129, 134, -90, { neon: 0.4 });
  row(129, -100, 129, -58, -90, { neon: 0.35, gap: 0.06 });
  row(107, -104, 107, -88, 90, { neon: 0.35 });
  row(129, -180, 129, -118, -90, { neon: 0.25, ruin: 0.14 });
  row(107, -186, 107, -176, 90, { ruin: 0.2 });
  // ใต้
  row(34, -107, 74, -103.4, 0, { ruin: 0.12, neon: 0.3 });
  row(6, -134, 66, -121.5, 180, { ruin: 0.12, neon: 0.3 });
  // ============ ตึกสูงฉากหลัง
  const tower = (p: string, x: number, y: number, deg = 0, keep = 11) => { if (!taken(x, y, keep * 0.72) && waterDist(x, y) > 10 && roadDist(x, y) > 8 && !hitsShop(x, y, keep * 0.82)) put(p, x, y, deg, { keep }); };
  put('mall', 156, 26, -90, { keep: 19 }); reserve(156, 14, 14); reserve(156, 38, 14);
  tower('condo_a', 36, 126, 0); tower('office_a', 62, 172, 0, 12); tower('condo_b', 30, 176, 0); tower('condo_a', 92, 178, 90); tower('office_a', 96, 126, 90, 12);
  tower('condo_b', 150, 112, 0); tower('condo_a', 184, 112, 0); tower('office_a', 182, 66, -90, 12); tower('condo_b', 186, 34, 0); tower('condo_a', 172, 50, 0);
  tower('condo_a', 100, 72, 0); tower('office_a', 38, 72, 90, 12); tower('condo_b', 34, 8, 0); tower('condo_a', 104, -30, 0);
  tower('condo_b', 148, -26, 0); tower('office_a', 176, -24, 0, 12); tower('condo_a', 148, -66, 0); tower('condo_a', 188, -128, 0); tower('office_a', 152, -146, 0, 12); tower('condo_b', 178, -166, 0);
  tower('condo_a', 40, -88, 0); tower('condo_b', 60, -92, 0); tower('office_a', 30, -150, 0, 12); tower('condo_a', 60, -160, 0); tower('condo_b', 58, -184, 0); tower('condo_a', 34, -182, 0);
  tower('condo_a', -8, -84, 0); tower('condo_b', -36, -96, 0); tower('office_a', -52, -58, 90, 12); tower('condo_a', -28, 92, 0); tower('condo_b', -30, 120, 0);
  tower('condo_a', -176, 170, 0); tower('condo_b', -140, 182, 0); tower('condo_a', -186, 96, 0); tower('condo_b', -184, -62, 0); tower('condo_a', -190, 48, 0);

  // ============ ฝั่งธน: สวน บ้านไม้ คลอง
  for (let i = 0; i < CANAL.pts.length - 1; i += 3) {
    const [x, y] = CANAL.pts[i]!, [x2, y2] = CANAL.pts[i + 1]!, L = Math.hypot(x2 - x, y2 - y), nx = -(y2 - y) / L, ny = (x2 - x) / L;
    for (const s of [-1, 1]) {
      const px = x + nx * s * 8.2, py = y + ny * s * 8.2;
      if (px > -104 || px < -194 || taken(px, py, 4.5) || roadDist(px, py) < 5 || nearLine(RIVER.pts, px, py).d < 27) continue;
      put(rng.pick(['canal_house_a', 'canal_house_b', 'canal_house_c']), px, py, face(px, py, x, y), { keep: 4.6, y: -0.35, row: rng.int(5) });
    }
    if (i % 6 === 0 && x < -108 && x > -190) put('longtail', x, y, (Math.atan2(x2 - x, -(y2 - y)) * 180) / Math.PI + 6, { solid: false, y: -0.55 });
  }
  const scatter = (names: string[], n: number, box: [number, number, number, number], o: { gap?: number; road?: number; water?: number; s?: [number, number]; solidR?: number; grass?: boolean } = {}) => {
    for (let k = 0, c = 0; k < n * 14 && c < n; k++) {
      const x = rng.range(box[0], box[2]), y = rng.range(box[1], box[3]);
      if (taken(x, y, o.gap ?? 2) || hitsShop(x, y, Math.min(2.4, o.gap ?? 2)) || roadDist(x, y) < (o.road ?? 2) || waterDist(x, y) < (o.water ?? 2.5)) continue;
      if (o.grass && !PLAZAS.some((p) => p.kind === 'grass' && Math.hypot(p.x - x, p.y - y) < p.r)) continue;
      if (!o.grass && PLAZAS.some((p) => p.kind !== 'grass' && Math.hypot(p.x - x, p.y - y) < p.r - 1)) continue;
      put(rng.pick(names), x, y, rng.range(0, 360), { s: rng.range(...(o.s ?? [0.85, 1.25])), solid: false, keep: o.gap ?? 2 });
      if (o.solidR) col.add({ x, z: -y, r: o.solidR });
      c++;
    }
  };
  scatter(['banana', 'banana', 'palm'], 46, [-196, -28, -166, 60], { gap: 1.7, solidR: 0.35, road: 3 });
  scatter(['banana', 'palm', 'raintree', 'bush'], 40, [-196, 60, -110, 190], { gap: 3.4, solidR: 0.4 });
  scatter(['palm', 'raintree', 'bush', 'banana'], 34, [-196, -196, -96, -30], { gap: 3.4, solidR: 0.4 });
  scatter(['raintree', 'banyan', 'palm'], 16, [120, -136, 196, -60], { gap: 5, solidR: 0.5, grass: true, water: 3 });
  scatter(['raintree', 'palm'], 10, [-32, -6, 4, 56], { gap: 5, solidR: 0.5, grass: true });
  scatter(['bush', 'bougainvillea'], 26, [120, -134, 196, -60], { gap: 2.2, grass: true });
  scatter(['raintree', 'palm', 'bush'], 44, [-20, -196, 196, 196], { gap: 4, solidR: 0.45, road: 4 });

  // ============ ตลาดนัด
  for (let i = -3; i <= 3; i++) for (let j = -2; j <= 2; j++) {
    if (Math.abs(i) < 1 && Math.abs(j) < 1) continue;
    const x = 160 + i * 7.4, y = 160 + j * 8;
    if (Math.hypot(x - 160, y - 160) > 28 || x > 194) continue;
    put(rng.pick(['stall_a', 'stall_b', 'stall_c', 'stall_d', 'cart_fruit', 'cart_noodle']), x, y, (j & 1 ? 180 : 0) + rng.range(-6, 6), { keep: 2 });
    if (rng.chance(0.35)) put('table_set', x + 2.8, y + (j & 1 ? 3 : -3), rng.range(0, 360), { keep: 1.2 });
  }
  // แผงริมถนนเยาวราช
  for (let x = -16; x < 74; x += 6.5) for (const [y, d] of [[-42.6, 0], [-57.4, 180]] as const) {
    if (rng.chance(0.4) || roadDist(x, y) < 0.4 || (x > 54 && x < 70) || Math.abs(x - 28) < 7 || Math.abs(x - 5) < 10) continue;
    put(rng.pick(['cart_noodle', 'cart_fruit', 'stall_a', 'stall_c', 'table_set', 'table_set']), x + rng.range(-1, 1), y, d, { keep: 1.6 });
  }
  // ============ ริมถนน: ไฟ เสา รถทิ้งร้าง ของกีดขวาง
  for (const r of ROADS) {
    if (r.kind === 'path') continue;
    const p = smooth(r.pts, 4);
    let acc = 6, side = 1;
    for (let i = 0; i < p.length - 1; i++) {
      const [x0, y0] = p[i]!, [x1, y1] = p[i + 1]!, L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L;
      for (let t = 0; t < L; t += 1) {
        acc -= 1;
        if (acc > 0) continue;
        acc = r.kind === 'road' ? 11 : 15; side = -side;
        const off = r.half + 0.8, x = x0 + ux * t - uy * off * side, y = y0 + uy * t + ux * off * side;
        if (Math.abs(x) > HALF || Math.abs(y) > HALF || taken(x, y, 1) || roadDist(x, y) < 0.5 || waterDist(x, y) < 1.5) continue;
        const toRoad = face(x, y, x + uy * side, y - ux * side);
        const e = rng.next();
        if (e < 0.62) { put('lamp_street', x, y, toRoad, { solid: false, keep: 1 }); col.add({ x, z: -y, r: 0.22 }); }
        else if (e < 0.8) { put('power_pole', x, y, toRoad, { solid: false, keep: 1 }); col.add({ x, z: -y, r: 0.3 }); }
        else put(rng.pick(['vending', 'phone_booth', 'bench', 'planter', 'trash']), x + uy * -side * -0.6, y, toRoad, { keep: 1.2 });
      }
    }
  }
  // รถจอดทิ้งริมถนน
  for (let k = 0, c = 0; k < 500 && c < 30; k++) {
    const r = ROADS[rng.pick([0, 1, 2, 3, 4, 5, 9, 10])]!, i = rng.int(r.pts.length - 1), [x0, y0] = r.pts[i]!, [x1, y1] = r.pts[i + 1]!, t = rng.next(), L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L, s = rng.chance(0.5) ? 1 : -1;
    const o = r.half - 1.3, x = x0 + (x1 - x0) * t - uy * o * s, y = y0 + (y1 - y0) * t + ux * o * s;
    if (Math.abs(x) > 190 || Math.abs(y) > 190 || taken(x, y, 4) || waterDist(x, y) < 3) continue;
    let bad = false;
    for (const q of ROADS) if (q !== r && nearLine(q.pts, x, y).d < q.half + 5) bad = true;
    if (bad || PLAZAS.some((p) => Math.hypot(p.x - x, p.y - y) < p.r)) continue;
    put(rng.weigh([['tuktuk', 4], ['taxi', 5], ['motorbike', 4], ['car_wreck', 3], ['bus', 1]] as const), x, y, (Math.atan2(ux * s, -uy * s) * 180) / Math.PI + rng.range(-7, 7), { keep: 4, row: 8 + rng.int(4) });
    c++;
  }
  // หลังรอยแยก: ด่าน ผลึก ซากปูน
  for (const [x, y, d] of [[30, 154, 90], [118, 62, 0], [40, -4, 90], [150, -4, 90], [118, -140, 0]] as const) if (!taken(x, y, 2)) { put('checkpoint', x + (d ? 0 : 11.5), y + (d ? 9.6 : 0), d, { keep: 4 }); }
  for (const [x, y, d] of [[24, 146, 80], [110, -96, 20], [126, -96, -10], [160, -8, 70], [128, 180, 0], [108, 180, 8], [14, -46, 60], [186, 142, 88], [186, -1, 90]] as const) put(rng.chance(0.5) ? 'barricade' : 'sandbag', x, y, d, {});
  scatter(['rift_a', 'rift_b', 'rift_c'], 26, [-190, -190, 190, 190], { gap: 3, solidR: 0.8, road: 1.2, water: 1.5, s: [0.7, 1.3] });
  scatter(['rift_a', 'rift_b', 'rift_c', 'debris_a'], 9, [74, -168, 118, -116], { gap: 2.4, solidR: 0.8, road: 1, s: [0.8, 1.5] });
  scatter(['debris_a', 'debris_b', 'crate', 'barrel'], 40, [-20, -190, 190, 190], { gap: 1.6, solidR: 0.6, road: 0.4 });

  // เส้นขอบฟ้านอกแมพ: ตึกมืดล้อมรอบ เดินไปไม่ถึง
  for (let k = 0; k < 44; k++) {
    const t = (k / 44) * Math.PI * 2, d = 226 + rng.range(0, 34), q = 1 / Math.max(Math.abs(Math.cos(t)), Math.abs(Math.sin(t))), x = Math.cos(t) * d * Math.min(q, 1.25), y = Math.sin(t) * d * Math.min(q, 1.25);
    if (waterDist(x, y) < 9) continue;
    put(rng.pick(['condo_a', 'condo_b', 'office_a', 'condo_b']), x, y, rng.int(4) * 90, { solid: false, s: rng.range(0.9, 1.5) });
  }

  // ============ กติกาชน: น้ำ ขอบแมพ สะพาน ท่าเรือ
  col.extra = (p, r) => {
    p.x = clamp(p.x, -HALF + r, HALF - r);
    p.z = clamp(p.z, -HALF + r, HALF - r);
    const x = p.x, y = -p.z;
    if (Math.abs(y - BRIDGE.y) < BRIDGE.w + 0.3 && Math.abs(x - BRIDGE.x) < BRIDGE.half + 0.5) return;
    for (const q of PIERS) { const dx = x - q.x, dy = y - q.y, c = Math.cos(q.yaw), s = Math.sin(q.yaw), lx = dx * c + dy * s, ly = -dx * s + dy * c; if (Math.abs(lx) < q.hx && Math.abs(ly) < q.hy) return; }
    for (const w of [RIVER, CANAL]) {
      const q = nearLine(w.pts, x, y), R = w.half + r;
      if (q.d < R) { const d = q.d || 1e-3; p.x = q.x + ((x - q.x) / d) * R; p.z = -(q.y + ((y - q.y) / d) * R); return; }
    }
    const dx = x - LAKE.x, dy = y - LAKE.y, d = Math.hypot(dx, dy);
    if (d < LAKE.r + r) { p.x = LAKE.x + (dx / (d || 1)) * (LAKE.r + r); p.z = -(LAKE.y + (dy / (d || 1)) * (LAKE.r + r)); }
  };
  made = { pieces: out, col, trainY: 10.5 };
  return made;
}

/** ความสูงพื้นที่ยืนได้ในเมือง */
export function cityY(x: number, z: number): number {
  const y = -z, bx = x - BRIDGE.x;
  if (Math.abs(y - BRIDGE.y) < BRIDGE.w + 0.4 && Math.abs(bx) < BRIDGE.half) return Math.max(0, 5 * (1 - (bx / BRIDGE.half) ** 2));
  if ((x - RING.x) ** 2 + (y - RING.y) ** 2 < RING.r * RING.r) return 0.25;
  if (waterDist(x, y) < 2.4) for (const q of PIERS) { const dx = x - q.x, dy = y - q.y, c = Math.cos(q.yaw), s = Math.sin(q.yaw); if (Math.abs(dx * c + dy * s) < q.hx && Math.abs(-dx * s + dy * c) < q.hy) return 0.35; }
  return 0;
}
