/** สร้างดันเจียนจากเมล็ดเดียว: เซิร์ฟเวอร์กับทุกเครื่องได้แผนที่เหมือนกันเป๊ะ
 *  พิกัด x,z เมตร  yaw 0 = หันไปทาง +Z  ชิ้นฉากทุกชิ้น "หันหน้า" ตาม yaw */
import { Collider } from './collide.ts';
import { GATES } from './data/gates.ts';
import { type GateId, PIECE_META } from './data/mobs.ts';
import { Rng } from './rng.ts';

export const CELL = 4;
const N = 72;
const ARENA_R = 28;
export const ARENA_PLAY = 26;

export type RoomKind = 'start' | 'fight' | 'elite' | 'chest' | 'rest' | 'boss';
export interface Room { id: number; kind: RoomKind; /** ช่อง */ i: number; j: number; w: number; h: number; /** กลางห้อง (เมตร) */ x: number; z: number; depth: number; doors: number[] }
export interface Door { id: number; x: number; z: number; yaw: number; w: number; rooms: [number, number] }
export interface Placed { p: string; x: number; z: number; yaw: number; y: number; s: number; /** ห้อง (-1 = ทางเดิน) */ room: number; id?: number }
export interface Dungeon {
  gate: GateId; seed: number; rooms: Room[]; doors: Door[]; floors: Placed[]; walls: Placed[]; props: Placed[]; lights: Placed[]; bigs: Placed[];
  arena: { x: number; z: number; yaw: number }; spawn: { x: number; z: number; yaw: number }; chests: Placed[]; shrine: Placed; seals: { x: number; z: number }[]; col: Collider;
  /** ขอบเขตแผนที่ (เมตร) */ box: [number, number, number, number]; cells: Uint8Array; W: number; H: number; ox: number; oz: number; roomAt(x: number, z: number): number;
}

export function buildDungeon(gate: GateId, seed: number): Dungeon {
  for (let k = 0; k < 40; k++) { const d = attempt(gate, seed, new Rng(seed * 31 + k * 7919 + 17)); if (d) return d; }
  throw new Error('สร้างดันเจียนไม่สำเร็จ');
}

const DIR: [number, number][] = [[0, 1], [1, 0], [0, -1], [-1, 0]];
const dyaw = (d: number) => [0, Math.PI / 2, Math.PI, -Math.PI / 2][d]!;

function attempt(gate: GateId, seed: number, rng: Rng): Dungeon | null {
  const G = GATES[gate], cells = new Uint8Array(N * N), who = new Int8Array(N * N).fill(-2);
  const rooms: Room[] = [], doors: Door[] = [];
  const at = (i: number, j: number) => (i < 0 || j < 0 || i >= N || j >= N ? 0 : cells[j * N + i]!);
  const ox = -N * CELL * 0.5, oz = -8 * CELL;
  const wx = (i: number) => ox + i * CELL, wz = (j: number) => oz + j * CELL;
  const clear = (i: number, j: number, w: number, h: number, m = 1) => {
    if (i - m < 1 || j - m < 1 || i + w + m >= N - 1 || j + h + m >= N - 1) return false;
    for (let b = j - m; b < j + h + m; b++) for (let a = i - m; a < i + w + m; a++) if (cells[b * N + a]) return false;
    return true;
  };
  const carve = (i: number, j: number, w: number, h: number, id: number, v = 1) => { for (let b = j; b < j + h; b++) for (let a = i; a < i + w; a++) { if (!cells[b * N + a]) { cells[b * N + a] = v; who[b * N + a] = id; } } };
  const put = (kind: RoomKind, i: number, j: number, w: number, h: number, depth: number) => {
    const r: Room = { id: rooms.length, kind, i, j, w, h, x: wx(i) + (w * CELL) / 2, z: wz(j) + (h * CELL) / 2, depth, doors: [] };
    rooms.push(r);
    carve(i, j, w, h, r.id);
    return r;
  };
  /** ต่อห้องใหม่จากห้อง a ไปทิศ d */
  const link = (a: Room, d: number, kind: RoomKind, w: number, h: number, len: number, depth: number): Room | null => {
    const [dx, dz] = DIR[d]!;
    for (let t = 0; t < 8; t++) {
      // ทางเดินกว้าง 2 ช่อง ออกจากขอบห้อง
      const oa = dx ? a.j + rng.between(0, a.h - 2) : a.i + rng.between(0, a.w - 2);
      const ci = dx > 0 ? a.i + a.w : dx < 0 ? a.i - len : oa, cj = dz > 0 ? a.j + a.h : dz < 0 ? a.j - len : oa;
      const cw = dx ? len : 2, ch = dz ? len : 2;
      const shift = rng.between(0, (dx ? h : w) - 2);
      const ni = dx > 0 ? ci + len : dx < 0 ? ci - w : oa - shift, nj = dz > 0 ? cj + len : dz < 0 ? cj - h : oa - shift;
      // เว้นระยะจากห้องอื่น (ทางเดินชิดห้องต้นทางได้)
      if (!clear(ni, nj, w, h, 1)) continue;
      const mi = dx > 0 ? ci + 1 : ci, mj = dz > 0 ? cj + 1 : cj;
      if (!clear(dx ? mi : ci - 1, dz ? mj : cj - 1, dx ? len - 1 : 4, dz ? len - 1 : 4, 0)) continue;
      const r = put(kind, ni, nj, w, h, depth);
      carve(ci, cj, cw, ch, -1);
      const mk = (x: number, z: number) => { const D: Door = { id: doors.length, x, z, yaw: dyaw(d), w: 2 * CELL, rooms: [a.id, r.id] }; doors.push(D); return D; };
      const cx = wx(ci) + (cw * CELL) / 2, cz = wz(cj) + (ch * CELL) / 2;
      const d1 = mk(dx ? (dx > 0 ? wx(ci) : wx(ci + len)) : cx, dz ? (dz > 0 ? wz(cj) : wz(cj + len)) : cz);
      const d2 = mk(dx ? (dx > 0 ? wx(ci + len) : wx(ci)) : cx, dz ? (dz > 0 ? wz(cj + len) : wz(cj)) : cz);
      a.doors.push(d1.id); r.doors.push(d2.id);
      return r;
    }
    return null;
  };

  // ---- เส้นทางหลัก
  const n = rng.between(G.rooms[0], G.rooms[1]);
  let cur = put('start', N / 2 - 2, 3, 4, 3, 0);
  let last = 0;
  for (let k = 1; k <= n; k++) {
    const big = k === n;
    const w = big ? rng.between(6, 7) : rng.between(4, 7), h = big ? rng.between(6, 7) : rng.between(4, 6);
    const opts = rng.shuffle(k === 1 ? [0] : last === 1 ? [0, 0, 1] : last === 3 ? [0, 0, 3] : [0, 1, 3]);
    let r: Room | null = null;
    for (const d of opts) { r = link(cur, d, big ? 'elite' : 'fight', w, h, rng.between(2, 3), k); if (r) { last = d; break; } }
    if (!r) return null;
    cur = r;
  }
  const rest = link(cur, 0, 'rest', 4, 3, 2, n + 1);
  if (!rest) return null;
  // ---- ลานบอส: ต่อทางเดินตรงกลางห้องพักขึ้นไป
  const ci = rest.i + 1, cj = rest.j + rest.h, L = 3;
  const ax = wx(ci) + CELL, az = wz(cj + L) + ARENA_R - 0.25;
  const R = Math.ceil(ARENA_R / CELL) + 1, ac = [Math.floor((ax - ox) / CELL), Math.floor((az - oz) / CELL)] as const;
  if (ac[1] + R >= N - 1 || ac[0] - R < 1 || ac[0] + R >= N - 1) return null;
  for (let j = cj + 1; j <= ac[1] + R; j++) for (let i = ac[0] - R; i <= ac[0] + R; i++) if (cells[j * N + i]) return null;
  carve(ci, cj, 2, L, -1);
  const boss: Room = { id: rooms.length, kind: 'boss', i: ac[0] - 7, j: ac[1] - 7, w: 14, h: 14, x: ax, z: az, depth: n + 2, doors: [] };
  rooms.push(boss);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (!cells[j * N + i] && Math.hypot(wx(i) + 2 - ax, wz(j) + 2 - az) < ARENA_R - 1) { cells[j * N + i] = 2; who[j * N + i] = boss.id; }
  const bd: Door = { id: doors.length, x: ax, z: az - ARENA_R + 0.6, yaw: 0, w: 8, rooms: [rest.id, boss.id] };
  doors.push(bd);
  boss.doors.push(bd.id);
  // ---- ห้องสมบัติแยกข้าง
  const chests: Placed[] = [];
  for (const r of rng.shuffle(rooms.filter((r) => r.kind === 'fight')).slice(0, 2)) {
    if (chests.length && rng.chance(0.55)) break;
    for (const d of rng.shuffle([1, 3])) {
      const c = link(r, d, 'chest', 3, 3, 2, r.depth);
      if (c) { chests.push({ p: 'chest', x: c.x, z: c.z, yaw: dyaw((d + 2) % 4), y: 0, s: 1, room: c.id, id: chests.length }); break; }
    }
  }
  // ---- ตัดมุมห้องให้ไม่เป็นสี่เหลี่ยมทื่อ ๆ
  const nearDoor = (i: number, j: number) => doors.some((d) => Math.abs(d.x - wx(i) - 2) < 7 && Math.abs(d.z - wz(j) - 2) < 7);
  for (const r of rooms) if ((r.kind === 'fight' || r.kind === 'elite') && r.w > 4 && r.h > 4)
    for (const [a, b] of [[r.i, r.j], [r.i + r.w - 1, r.j], [r.i, r.j + r.h - 1], [r.i + r.w - 1, r.j + r.h - 1]] as const) if (rng.chance(0.5) && !nearDoor(a, b)) { cells[b * N + a] = 0; who[b * N + a] = -2; }

  // ---- วางชิ้นส่วน
  const kit = PIECE_META[G.kit] ?? {};
  const floors: Placed[] = [], walls: Placed[] = [], props: Placed[] = [], lights: Placed[] = [], bigs: Placed[] = [];
  const add = (l: Placed[], p: string, x: number, z: number, yaw: number, room: number, y = 0, s = 1) => { const o: Placed = { p, x, z, yaw, y, s, room }; l.push(o); return o; };
  let lampRun = 0;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    if (cells[j * N + i] !== 1) continue;
    const x = wx(i) + 2, z = wz(j) + 2, rm = who[j * N + i]!;
    const nearA = Math.hypot(x - ax, z - az) < ARENA_R + 4;
    add(floors, rng.weigh([['floor_a', 70], ['floor_b', 25], ['floor_c', 5]] as const), x, z, (rng.int(4) * Math.PI) / 2, rm, nearA ? -0.012 : 0);
    for (let d = 0; d < 4; d++) {
      const [dx, dz] = DIR[d]!;
      if (at(i + dx, j + dz)) continue;
      if (nearA && Math.hypot(x + dx * 2 - ax, z + dz * 2 - az) < ARENA_R - 0.5) continue;
      add(walls, rng.weigh([['wall_a', 58], ['wall_b', 28], ['wall_c', 14]] as const), x + dx * 2, z + dz * 2, dyaw((d + 2) % 4), rm);
      if (++lampRun % 4 === 0) add(lights, rng.chance(0.6) ? 'light_a' : 'light_b', x + dx * 1.25, z + dz * 1.25, dyaw((d + 2) % 4), rm);
    }
  }
  // เสามุมปิดรอยต่อ: จุดตัดที่กำแพงเปลี่ยนทิศ
  for (let j = 1; j < N; j++) for (let i = 1; i < N; i++) {
    const a = at(i - 1, j - 1) ? 1 : 0, b = at(i, j - 1) ? 1 : 0, c = at(i - 1, j) ? 1 : 0, d = at(i, j) ? 1 : 0;
    const s = a + b + c + d;
    if (s === 0 || s === 4) continue;
    if (s === 2 && ((a && b) || (c && d) || (a && c) || (b && d))) continue;
    if (Math.hypot(wx(i) - ax, wz(j) - az) < ARENA_R + 1.5) continue;
    add(walls, 'corner', wx(i), wz(j), 0, -1);
  }
  // เสากลางห้อง + ของวางริมผนัง
  const col = new Collider();
  const solid = (o: Placed, id?: number) => {
    const m = kit[o.p];
    if (!m) return;
    if (m.box) col.add({ x: o.x, z: o.z, r: 0, hx: m.box[0] * o.s, hz: m.box[1] * o.s, yaw: o.yaw, h: m.h ?? 1, id });
    else if (m.r) col.add({ x: o.x, z: o.z, r: m.r * o.s, h: m.h ?? 1, id });
  };
  const PROPS = ['prop_a', 'prop_b', 'prop_c', 'prop_d', 'prop_e', 'prop_f', 'prop_g', 'prop_h'];
  let pid = 0;
  for (const r of rooms) {
    if (r.kind === 'boss') continue;
    if ((r.kind === 'fight' || r.kind === 'elite') && r.w >= 5 && r.h >= 5) {
      const p = rng.chance(0.6) ? 'pillar_a' : 'pillar_b', style = rng.int(3);
      const px = style === 2 ? [0] : [-1, 1], pz = style === 1 ? [0] : [-1, 1];
      for (const a of px) for (const b of pz) solid(add(props, p, r.x + a * Math.min(6, r.w * CELL * 0.24), r.z + b * Math.min(6, r.h * CELL * 0.24), (rng.int(4) * Math.PI) / 2, r.id));
    }
    const cnt = r.kind === 'start' ? 4 : r.kind === 'rest' ? 3 : r.kind === 'chest' ? 3 : Math.round((r.w + r.h) * 0.75);
    for (let k = 0; k < cnt; k++) {
      const d = rng.int(4), [dx, dz] = DIR[d]!;
      const t = rng.range(0.12, 0.88);
      const x = r.x + (dx ? dx * ((r.w * CELL) / 2 - 1.5) : (t - 0.5) * (r.w * CELL - 3)), z = r.z + (dz ? dz * ((r.h * CELL) / 2 - 1.5) : (t - 0.5) * (r.h * CELL - 3));
      const ii = Math.floor((x - ox) / CELL), jj = Math.floor((z - oz) / CELL);
      if (at(ii, jj) !== 1 || !at(ii, jj) || nearDoorAt(doors, x, z, 5.2)) continue;
      const name = PROPS[rng.int(PROPS.length)]!;
      if (props.some((q) => (q.x - x) ** 2 + (q.z - z) ** 2 < 3.4 * 3.4)) continue;
      const o = add(props, name, x, z, dyaw((d + 2) % 4) + rng.range(-0.35, 0.35), r.id, 0, rng.range(0.92, 1.1));
      o.id = pid++;
      solid(o, o.id);
    }
    if (r.kind !== 'start' && rng.chance(0.75)) add(lights, rng.chance(0.5) ? 'hang_a' : 'hang_b', r.x + rng.range(-4, 4), r.z + rng.range(-4, 4), rng.range(0, 6.28), r.id, 7.6);
  }
  for (const c of chests) col.add({ x: c.x, z: c.z, r: 0.75, h: 1 });
  const shrine: Placed = { p: 'shrine_rest', x: rest.x - 4.6, z: rest.z, yaw: Math.PI / 2, y: 0, s: 1, room: rest.id };
  col.add({ x: shrine.x, z: shrine.z, r: 0.7, h: 1 });
  // กำแพงลานบอส 32 ช่วง เว้น 3 ช่วงหน้าทางเข้าให้ซุ้ม
  const eyaw = Math.PI;
  for (let k = 0; k < 32; k++) {
    if (k === 0 || k === 1 || k === 31) continue;
    const t = eyaw + (k / 32) * Math.PI * 2;
    add(walls, k % 3 === 0 ? 'awall_b' : 'awall_a', ax + Math.sin(t) * (ARENA_R - 0.13), az + Math.cos(t) * (ARENA_R - 0.13), t + Math.PI, boss.id);
  }
  add(walls, 'arch', ax, az - ARENA_R + 0.35, eyaw, boss.id);
  add(floors, 'arena_floor', ax, az, 0, boss.id);
  // แท่นกลไกให้เงาไปยึด
  const seals: { x: number; z: number }[] = [];
  const s0 = rng.range(0, 6.28);
  for (let k = 0; k < 6; k++) seals.push({ x: ax + Math.sin(s0 + (k / 6) * Math.PI * 2) * 17.5, z: az + Math.cos(s0 + (k / 6) * Math.PI * 2) * 17.5 });
  // ฉากยักษ์นอกกำแพง
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (cells[j * N + i]) { x0 = Math.min(x0, wx(i)); x1 = Math.max(x1, wx(i + 1)); z0 = Math.min(z0, wz(j)); z1 = Math.max(z1, wz(j + 1)); }
  for (let k = 0; k < 90 && bigs.length < 26; k++) {
    const x = rng.range(x0 - 34, x1 + 34), z = rng.range(z0 - 26, z1 + 34);
    let near = 1e9;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) if (cells[j * N + i]) near = Math.min(near, Math.hypot(x - wx(i) - 2, z - wz(j) - 2));
    if (near < 17 || near > 46 || bigs.some((q) => Math.hypot(q.x - x, q.z - z) < 20)) continue;
    add(bigs, ['big_a', 'big_b', 'big_c'][rng.int(3)]!, x, z, rng.range(0, 6.28), -1, 0, rng.range(0.85, 1.35));
  }
  col.grid = { W: N, H: N, ox, oz, size: CELL, cell: cells };
  col.arena = { x: ax, z: az, r: ARENA_PLAY + 0.6, yaw: eyaw, half: 4 };
  const start = rooms[0]!;
  return {
    gate, seed, rooms, doors, floors, walls, props, lights, bigs, arena: { x: ax, z: az, yaw: eyaw }, spawn: { x: start.x, z: start.z - 2.5, yaw: 0 }, chests, shrine, seals, col,
    box: [x0, z0, x1, z1], cells, W: N, H: N, ox, oz,
    roomAt(x, z) { const i = Math.floor((x - ox) / CELL), j = Math.floor((z - oz) / CELL); return i < 0 || j < 0 || i >= N || j >= N ? -2 : who[j * N + i]!; },
  };
}
function nearDoorAt(doors: Door[], x: number, z: number, r: number) { return doors.some((d) => (d.x - x) ** 2 + (d.z - z) ** 2 < r * r); }

/** จุดว่างในห้องสำหรับวางศัตรู */
export function roomSpot(d: Dungeon, r: Room, rng: Rng, rad = 0.8, awayX?: number, awayZ?: number, away = 6): { x: number; z: number } {
  let best = { x: r.x, z: r.z }, bs = -1;
  for (let k = 0; k < 24; k++) {
    const x = r.kind === 'boss' ? r.x + rng.range(-16, 16) : r.x + rng.range(-0.5, 0.5) * (r.w * CELL - 4), z = r.kind === 'boss' ? r.z + rng.range(-16, 16) : r.z + rng.range(-0.5, 0.5) * (r.h * CELL - 4);
    if (d.roomAt(x, z) !== r.id || !d.col.free(x, z, rad + 0.2)) continue;
    const a = awayX === undefined ? away : Math.hypot(x - awayX, z - awayZ!);
    if (a >= away) return { x, z };
    if (a > bs) { bs = a; best = { x, z }; }
  }
  return best;
}
