/** ภาพของทุกท่าทั้ง 7 อาชีพ  ทุกจังหวะผูกกับเวลาโดนจริงใน meta.json */
import * as THREE from 'three';
import type { ActSlot, ClassId } from '../../shared/data/classes.ts';
import type { Shape } from '../../shared/shapes.ts';
import { COL, DK, type Fx, hex, P, rnd, SK, type Token } from './fx.ts';
import type { Shot } from './solids.ts';

export interface CastCtx {
  fx: Fx; cls: ClassId; a: ActSlot; tok: Token;
  /** ตำแหน่งปัจจุบันของผู้ใช้ท่า */ who: { x: number; y: number; z: number; yaw: number };
  /** สีประจำตัว (คูณความสว่างแล้ว) */ c: THREE.Color; tint?: string;
  /** จังหวะโดน (วินาทีจริงหลังหารความเร็วแล้ว) */ hits: number[]; /** ความยาวท่า */ dur: number; move?: [number, number, number];
  /** รูปทรงของแต่ละจังหวะ */ shape: (i: number) => Shape | undefined;
  p?: [number, number];
  /** กระสุนชนกำแพงที่ระยะเท่าไร */ reach: (x: number, z: number, yaw: number, max: number) => number;
  /** แจ้งกลับเมื่อยิงกระสุน (ผู้เล่นเราใช้ตรวจโดน) */ onShot?: (s: Shot, hit: number) => void;
  /** เป้าหมายใกล้ ๆ ไว้โผล่ฟัน */ foes?: (r: number) => { x: number; y: number; z: number; h: number }[];
  /** ดาบอยู่สูงเท่าไร */ h?: number;
  /** ท่าของผู้เล่นเครื่องนี้ */ mine?: boolean;
}

const white = hex('#fff6e6', 1.3), ivory = hex('#ffe9c0', 1.25);

/** ยิงกระสุนตามรูปทรง proj */
function fire(o: CastCtx, i: number, k: number, w: number, len: number, opt: { y?: number; trail?: number; color?: THREE.Color; fwd?: number } = {}) {
  const s = o.shape(i); if (!s || s.k !== 'proj') return; const u = o.who, n = s.n ?? 1, y0 = u.y + (opt.y ?? 1.15), f = opt.fwd ?? 0.7;
  for (let j = 0; j < n; j++) {
    const yaw = u.yaw + (n > 1 ? (j / (n - 1) - 0.5) * (((s.spread ?? 0) * Math.PI) / 180) : 0), dx = Math.sin(yaw), dz = Math.cos(yaw), max = o.reach(u.x, u.z, yaw, s.range);
    const q = o.fx.shots.add({ k, x: u.x + dx * f, y: y0, z: u.z + dz * f, dx, dz, dy: 0, speed: s.speed, dist: f, max: Math.max(f + 0.1, max), w, len, color: opt.color ?? o.c, trail: opt.trail ?? 0.7, end: (e) => { if (e.dist >= max - 0.05 && max < s.range - 0.2) { o.fx.spark(e.x, e.y, e.z, 5, e.color, 4, { yaw: yaw + Math.PI, cone: 0.9 }); } } });
    o.onShot?.(q, i);
  }
}
/** เสี้ยวคมหน้าตัว */
const cut = (o: CastCtx, r: number, roll: number, dir: 1 | -1, e: { a?: number; y?: number; w?: number; life?: number; pitch?: number; yaw?: number; c?: THREE.Color; pow?: number; grow?: number; v?: number; hold?: boolean } = {}) => {
  const u = o.who, yaw = u.yaw + (e.yaw ?? 0), v = e.v ?? 0;
  o.fx.arcs.add({ x: u.x, y: u.y + (e.y ?? 1.1), z: u.z, yaw, r, color: e.c ?? o.c, roll, dir, a: e.a ?? 2.5, w: e.w ?? r * 0.32, life: e.life ?? 0.22, pitch: e.pitch ?? 0, pow: e.pow ?? 1, grow: e.grow ?? 0, vx: Math.sin(yaw) * v, vz: Math.cos(yaw) * v, hold: e.hold ?? false });
};
/** หมัด/กระแทกตรงหน้า */
const punch = (o: CastCtx, d: number, y: number, side: number, s: number) => {
  const u = o.who, sn = Math.sin(u.yaw), cs = Math.cos(u.yaw), x = u.x + sn * d + cs * side, z = u.z + cs * d - sn * side;
  o.fx.halo(x, u.y + y, z, s * 0.42, o.c, 0.16, 1.7); o.fx.star(x, u.y + y, z, s * 0.55, white, 0.1); o.fx.spark(x, u.y + y, z, 4, o.c, 6, { yaw: u.yaw, cone: 0.7 });
};
const at = (o: CastCtx, i: number, f: () => void, d = 0) => o.fx.after((o.hits[i] ?? o.hits[o.hits.length - 1] ?? 0.2) + d, f, o.tok);
const ahead = (o: CastCtx, d: number): [number, number] => [o.who.x + Math.sin(o.who.yaw) * d, o.who.z + Math.cos(o.who.yaw) * d];
/** เฟรมหนังใหญ่เล่นเฉพาะท่าของเราเอง ท่าของเพื่อนไม่ตัดจอเรา */
const frame = (o: CastCtx, sec: number) => { if (o.mine) o.fx.frame(sec); };
const snd = (o: CastCtx, id: string, v = 1) => o.fx.sound(id, o.who.x, o.who.z, v);

type Play = (o: CastCtx) => void;
const swish: Play = (o) => at(o, 0, () => snd(o, 'swing'), -0.05);

const SKILLS: Record<ClassId, Partial<Record<ActSlot, Play>>> = {
  // ---------------------------------------------------------------- เสือย่อง
  assassin: {
    a1: (o) => { swish(o); at(o, 0, () => cut(o, 2.1, -0.35, 1, { w: 0.5 }), -0.03); },
    a2: (o) => { swish(o); at(o, 0, () => cut(o, 2.1, 0.35, -1, { w: 0.5 }), -0.03); },
    a3: (o) => { swish(o); at(o, 0, () => cut(o, 2.2, 0.75, 1, { w: 0.46, a: 2.2 }), -0.03); at(o, 1, () => { snd(o, 'swing'); cut(o, 2.2, -0.75, -1, { w: 0.46, a: 2.2 }); }, -0.03); },
    a4: (o) => { swish(o); at(o, 0, () => cut(o, 2.2, 0.15, 1, { a: 5.6, w: 0.5, life: 0.26 }), -0.05); at(o, 1, () => { snd(o, 'swing'); cut(o, 2.3, -0.2, 1, { a: 5.6, w: 0.5, life: 0.26 }); }, -0.05); at(o, 2, () => { snd(o, 'heavy'); cut(o, 2.7, -0.5, -1, { a: 2.9, w: 0.9, life: 0.28, pow: 1.3 }); const [x, z] = ahead(o, 1.6); o.fx.wave(x, z, 2.2, o.c, 0.32, 0.8); }, -0.03); },
    s1: (o) => {
      const u = o.who, x0 = u.x, z0 = u.z, yaw = u.yaw; snd(o, 'dash'); o.fx.ink(x0, u.y + 0.9, z0, 12, COL.ink, 3, 0.42); o.fx.halo(x0, u.y + 1, z0, 0.8, o.c, 0.26, 1.6);
      const [d, t0, t1] = o.move ?? [7, 0.12, 0.38];
      o.fx.after(t0, () => { for (let i = 0; i < 4; i++) o.fx.after(((t1 - t0) * i) / 4, () => { o.fx.ink(u.x, u.y + rnd(0.5, 1.4), u.z, 4, COL.ink, 1.4, 0.4); o.fx.spark(u.x, u.y + 1, u.z, 4, o.c, 5, { yaw: yaw + Math.PI, cone: 0.4 }); }, o.tok); }, o.tok);
      o.hits.forEach((_, i) => at(o, i, () => { snd(o, 'swing'); cut(o, 2.4, rnd(-0.9, 0.9), i & 1 ? 1 : -1, { a: 3, w: 0.55, life: 0.24 }); }));
      o.fx.after(t1, () => { const L = Math.hypot(u.x - x0, u.z - z0) || d; o.fx.shots.add({ k: SK.blade, x: (x0 + u.x) / 2, y: u.y + 1.05, z: (z0 + u.z) / 2, dx: Math.sin(yaw), dz: Math.cos(yaw), w: 0.10, len: L / 2, color: o.c, life: 0.18 }); o.fx.puff(u.x, u.z, 5, 2.6); }, o.tok);
    },
    s2: (o) => { swish(o); at(o, 0, () => { snd(o, 'throw'); cut(o, 1.7, 0, 1, { a: 2.4, w: 0.5 }); fire(o, 0, SK.blade, 0.17, 0.5, { trail: 0.5 }); }); },
    s3: (o) => at(o, 0, () => { const u = o.who; snd(o, 'veil'); o.fx.ink(u.x, u.y + 1, u.z, 20, COL.ink, 3.4, 0.55); o.fx.mark(DK.glyph, u.x, u.z, 1.6, o.c, 0.9, 0.8); o.fx.embers(u.x, u.y, u.z, 14, o.c, 0.8, 2.4); }),
    s4: (o) => o.hits.forEach((_, i) => at(o, i, () => { snd(o, i % 2 ? 'swing' : 'swing2', 0.8); cut(o, rnd(2.1, 2.9), rnd(-1.4, 1.4), i & 1 ? 1 : -1, { a: rnd(1.9, 2.9), w: 0.5, life: 0.18, yaw: rnd(-0.3, 0.3), y: rnd(0.8, 1.3) }); if (i === o.hits.length - 1) { const [x, z] = ahead(o, 1.5); o.fx.wave(x, z, 2.8, o.c, 0.35); } }, -0.02)),
    ult: (o) => {
      const u = o.who; snd(o, 'ultcharge'); frame(o, 0.36); o.fx.mark(DK.glyph, u.x, u.z, 5, o.c, 1.7, 0.9); o.fx.embers(u.x, u.y, u.z, 30, o.c, 3, 3.6, 1.2); o.fx.after(0.12, () => o.fx.ink(u.x, u.y + 1, u.z, 26, COL.ink, 6, 0.8), o.tok);
      const n = o.hits.length; for (let i = 0; i < n - 1; i++) at(o, i, () => { snd(o, 'swing', 1); const F = o.foes?.(14) ?? [], T = F.length ? F.slice(0, 6) : [{ x: u.x + rnd(-6, 6), y: u.y, z: u.z + rnd(-6, 6), h: 1.8 }]; for (const f of T) { o.fx.line(f.x, f.y + f.h * 0.55, f.z, rnd(1.8, 2.8), i & 1 ? white : o.c, { w: 0.09, life: 0.2 }); o.fx.ink(f.x, f.y + f.h * 0.4, f.z, 3, COL.ink, 3, 0.4); } });
      at(o, n - 1, () => { snd(o, 'ultend'); o.fx.bump(1); for (let k = -1; k <= 1; k++) cut(o, 9 + k * 1.6, 0.9 + k * 0.04, -1, { a: 2.7, w: 1.1, life: 0.5, y: 1.4, pow: 1.5 }); o.fx.wave(u.x, u.z, 14, o.c, 0.7); o.fx.wave(u.x, u.z, 9, white, 0.5, 0.6); o.fx.crack(u.x, u.z, 6, o.c, 3.5); o.fx.flare(u.x, u.y + 2, u.z, 18, o.c, 2.6, 0.7); });
    },
  },
  // ---------------------------------------------------------------- หมัดเชือก
  boxer: {
    a1: (o) => at(o, 0, () => { snd(o, 'punch'); punch(o, 1.25, 1.35, 0.12, 1); }),
    a2: (o) => at(o, 0, () => { snd(o, 'punch'); punch(o, 1.35, 1.3, -0.12, 1.15); }),
    a3: (o) => at(o, 0, () => { snd(o, 'punch'); cut(o, 1.5, -0.3, 1, { a: 2.4, w: 0.34, y: 1.35, life: 0.16 }); punch(o, 1.0, 1.35, 0, 1); }),
    a4: (o) => at(o, 0, () => { snd(o, 'heavy'); cut(o, 2.3, 0.55, -1, { a: 2.8, w: 0.6, y: 1.2 }); const [x, z] = ahead(o, 1.5); o.fx.wave(x, z, 2, o.c, 0.28, 0.7); }, -0.02),
    s1: (o) => { const u = o.who; o.fx.puff(u.x, u.z, 7); snd(o, 'dash'); at(o, 0, () => { snd(o, 'slam'); const [x, z] = ahead(o, 0.8); cut(o, 1.9, 1.45, 1, { a: 2.4, w: 0.6, y: 0.9, life: 0.28 }); o.fx.wave(x, z, 3.2, o.c, 0.4); punch(o, 0.9, 1.4, 0, 1.8); o.fx.bump(0.35, x, z); }); },
    s2: (o) => at(o, 0, () => { snd(o, 'heavy'); const u = o.who; cut(o, 2.7, 0.1, -1, { a: 5.9, w: 0.7, y: 1.25, life: 0.28 }); o.fx.wave(u.x, u.z, 3.4, o.c, 0.36); o.fx.puff(u.x, u.z, 6, 3); o.fx.bump(0.25); }, -0.03),
    s3: (o) => at(o, 0, () => { const u = o.who; snd(o, 'stance'); o.fx.crack(u.x, u.z, 2.4, o.c, 2.4); o.fx.wave(u.x, u.z, 3.4, o.c, 0.45); o.fx.embers(u.x, u.y, u.z, 26, o.c, 0.8, 3.6, 1); o.fx.puff(u.x, u.z, 8, 3.2); o.fx.flare(u.x, u.y + 1, u.z, 7, o.c, 1.4, 0.5); o.fx.bump(0.3); }),
    s4: (o) => { [0.5, 1.05, 1.6].forEach((y, i) => at(o, i, () => { snd(o, i === 2 ? 'heavy' : 'punch'); cut(o, 2.2 + i * 0.25, [0.1, -0.35, 0.7][i]!, i & 1 ? 1 : -1, { a: 2.6, w: 0.5 + i * 0.12, y, life: 0.2 }); if (i === 2) { const [x, z] = ahead(o, 1.5); o.fx.wave(x, z, 3, o.c, 0.34); o.fx.bump(0.3); } }, -0.03)); },
    ult: (o) => {
      const u = o.who, n = o.hits.length; snd(o, 'ultcharge'); frame(o, 0.34); o.fx.mark(DK.glyph, u.x, u.z, 2.4, o.c, 1.2, 0.8); o.fx.embers(u.x, u.y, u.z, 24, o.c, 1, 3.6);
      for (let i = 0; i < n - 1; i++) at(o, i, () => { snd(o, 'punch', 0.85); for (let k = 0; k < 3; k++) punch(o, rnd(1.3, 3.4), rnd(0.8, 1.9), rnd(-0.9, 0.9), rnd(1, 1.8)); o.fx.bump(0.16); });
      at(o, n - 1, () => { snd(o, 'ultend'); const [x, z] = ahead(o, 1.6); cut(o, 3.4, 1.5, 1, { a: 3, w: 1.3, y: 1, life: 0.42, pow: 1.4 }); o.fx.pillar(x, z, 1.5, 9, o.c, 0.8); o.fx.wave(x, z, 6, o.c, 0.6); o.fx.wave(x, z, 4, white, 0.4, 0.7); o.fx.crack(x, z, 4.4, o.c, 3.6); o.fx.puff(x, z, 14, 5, 0.7); o.fx.spark(x, u.y + 1.4, z, 26, o.c, 12, { up: 12 }); o.fx.flare(x, u.y + 1.6, z, 14, o.c, 2.6, 0.6); o.fx.bump(1); });
    },
  },
  // ---------------------------------------------------------------- ดั้งเหล็ก
  guardian: {
    a1: (o) => { swish(o); at(o, 0, () => cut(o, 2.3, -0.2, -1, { w: 0.6 }), -0.03); },
    a2: (o) => at(o, 0, () => { snd(o, 'clang'); punch(o, 1.3, 1.1, 0, 1.7); const [x, z] = ahead(o, 1.2); o.fx.wave(x, z, 1.7, o.c, 0.24, 0.7); }),
    a3: (o) => { swish(o); at(o, 0, () => { cut(o, 2.6, 1.45, -1, { a: 2.5, w: 0.7, y: 1.1 }); const [x, z] = ahead(o, 2); o.fx.crack(x, z, 1.3, o.c, 1.4); }, -0.02); },
    a4: (o) => { swish(o); at(o, 0, () => { snd(o, 'clang', 0.7); cut(o, 2.5, 0.05, 1, { a: 5.6, w: 0.7 }); }, -0.04); at(o, 1, () => { snd(o, 'heavy'); cut(o, 2.8, -0.3, 1, { a: 3.4, w: 0.8, life: 0.28 }); o.fx.wave(o.who.x, o.who.z, 3.1, o.c, 0.32, 0.8); }, -0.03); },
    s1: (o) => at(o, 0, () => { const u = o.who, [x, z] = ahead(o, 0.75); snd(o, 'guard'); o.fx.wall(x, z, u.yaw, 2.3, 0, 1.05, o.c, 2.1); o.fx.wave(u.x, u.z, 2, o.c, 0.3, 0.8); }),
    s2: (o) => { const u = o.who, [, t0, t1] = o.move ?? [8, 0.13, 0.83]; snd(o, 'dash'); o.fx.puff(u.x, u.z, 8, 3); for (let t = t0; t < t1; t += 0.07) o.fx.after(t, () => { o.fx.puff(u.x, u.z, 2, 1.8, 0.34); cut(o, 1.35, 0, 1, { a: 2.6, w: 0.3, hold: true, life: 0.09, y: 1, pow: 0.7 }); }, o.tok); o.hits.forEach((_, i) => at(o, i, () => { snd(o, 'clang'); const [x, z] = ahead(o, 1); o.fx.wave(x, z, i === 2 ? 3.4 : 2, o.c, 0.32); if (i === 2) { o.fx.crack(x, z, 2.4, o.c, 2); o.fx.bump(0.4); punch(o, 1.4, 1.1, 0, 2.2); } })); },
    s3: (o) => { const u = o.who; o.fx.after(0.22, () => snd(o, 'clang', 0.7), o.tok); o.fx.after(0.42, () => snd(o, 'clang', 0.8), o.tok); at(o, 0, () => { snd(o, 'shout'); for (let k = 0; k < 3; k++) o.fx.after(k * 0.11, () => { o.fx.wave(u.x, u.z, 11, k ? o.c : white, 0.6, 1 - k * 0.25); }); o.fx.halo(u.x, u.y + 1.5, u.z, 1.4, o.c, 0.4, 3); o.fx.embers(u.x, u.y, u.z, 22, o.c, 1, 3); o.fx.flare(u.x, u.y + 1.6, u.z, 11, o.c, 1.6, 0.5); o.fx.bump(0.45); }); },
    s4: (o) => at(o, 0, () => { snd(o, 'slam'); const [x, z] = ahead(o, 0.8); o.fx.wave(x, z, 5.6, o.c, 0.5); o.fx.wave(x, z, 3.6, white, 0.34, 0.7); o.fx.crack(x, z, 4, o.c, 3.2); o.fx.puff(x, z, 14, 5, 0.6); o.fx.pillar(x, z, 1.1, 3.4, o.c, 0.5); o.fx.spark(x, o.who.y + 0.3, z, 16, o.c, 9, { up: 9 }); o.fx.flare(x, o.who.y + 1, z, 10, o.c, 1.8, 0.4); o.fx.bump(0.7); }),
    ult: (o) => {
      const u = o.who; snd(o, 'ultcharge'); frame(o, 0.34); o.fx.mark(DK.glyph, u.x, u.z, 4.5, o.c, 1.9, 0.9); o.fx.after(0.35, () => { o.fx.wave(u.x, u.z, 5, o.c, 0.5); o.fx.bump(0.4); }, o.tok);
      for (let t = 0.4; t < (o.hits[0] ?? 1.4); t += 0.16) o.fx.after(t, () => o.fx.embers(u.x, u.y, u.z, 8, o.c, 2.6, 4), o.tok);
      at(o, 0, () => { snd(o, 'ultend'); const [x, z] = ahead(o, 1.4); o.fx.wall(x, z, u.yaw, 9.5, 13.5, 0.85, o.c, 5.6); o.fx.wave(x, z, 6, white, 0.45); o.fx.crack(x, z, 4, o.c, 3); for (let k = 1; k <= 5; k++) o.fx.after(k * 0.12, () => { const [a, b] = ahead(o, 1.4 + k * 2.6); o.fx.puff(a, b, 6, 4, 0.6); o.fx.crack(a, b, 2.4, o.c, 2); }); o.fx.flare(x, u.y + 2, z, 16, o.c, 2.6, 0.8); o.fx.bump(1); });
    },
  },
  // ---------------------------------------------------------------- ง้าวศึก
  glaive: {
    a1: (o) => { swish(o); at(o, 0, () => cut(o, 3.7, -0.12, -1, { a: 3, w: 0.95, life: 0.27 }), -0.04); },
    a2: (o) => { swish(o); at(o, 0, () => cut(o, 3.7, 0.16, 1, { a: 3, w: 0.95, life: 0.27 }), -0.04); },
    a3: (o) => { swish(o); at(o, 0, () => { cut(o, 3.8, 0.06, 1, { a: 6.0, w: 0.9, life: 0.32 }); o.fx.puff(o.who.x, o.who.z, 5, 3); }, -0.06); },
    a4: (o) => at(o, 0, () => { snd(o, 'slam', 0.8); cut(o, 4.5, 1.5, -1, { a: 2.4, w: 1.3, life: 0.3, pow: 1.25 }); const [x, z] = ahead(o, 3.6); o.fx.crack(x, z, 2, o.c, 2); o.fx.wave(x, z, 2.6, o.c, 0.3); o.fx.puff(x, z, 7, 3.4); o.fx.bump(0.35); }, -0.02),
    s1: (o) => { const u = o.who; o.hits.forEach((_, i) => at(o, i, () => { snd(o, 'swing', 0.9); cut(o, 4.2, rnd(-0.12, 0.12), 1, { a: 6.1, w: 0.95, life: 0.34, y: rnd(0.8, 1.4) }); o.fx.wave(u.x, u.z, 4.6, o.c, 0.4, 0.5); o.fx.puff(u.x, u.z, 3, 4.4, 0.45); }, -0.06)); },
    s2: (o) => at(o, 0, () => { snd(o, 'heavy'); const u = o.who, s = o.shape(0), R = s?.k === 'proj' ? s.range : 14, V = s?.k === 'proj' ? s.speed : 22, m = o.reach(u.x, u.z, u.yaw, R); cut(o, 2.1, 1.5, 1, { a: 2.6, w: 1.2, life: m / V, v: V, y: 0.9, hold: true, pow: 1.3 }); fire(o, 0, SK.blade, 0.05, 0.1, { trail: 0 }); for (let d = 1.5; d < m; d += 2) o.fx.after(d / V, () => { const x = u.x + Math.sin(yaw) * d, z = u.z + Math.cos(yaw) * d; o.fx.crack(x, z, 1.5, o.c, 1.8); o.fx.puff(x, z, 2, 2); }); const yaw = u.yaw; o.fx.bump(0.3); }),
    s3: (o) => { const u = o.who; snd(o, 'dash'); o.fx.puff(u.x, u.z, 9, 3.4); at(o, 0, () => { snd(o, 'slam'); const [x, z] = ahead(o, 1.6); cut(o, 4.4, 1.5, -1, { a: 2.7, w: 1.5, life: 0.32, pow: 1.3 }); o.fx.wave(x, z, 5, o.c, 0.5); o.fx.wave(x, z, 3.2, white, 0.34, 0.7); o.fx.crack(x, z, 3.8, o.c, 3); o.fx.puff(x, z, 12, 5, 0.6); o.fx.spark(x, u.y + 0.3, z, 14, o.c, 9, { up: 9 }); o.fx.flare(x, u.y + 1, z, 10, o.c, 1.8, 0.4); o.fx.bump(0.75); }); },
    s4: (o) => at(o, 0, () => { const u = o.who, r = hex('#ff4a3a', 1.4); snd(o, 'shout'); o.fx.pillar(u.x, u.z, 0.9, 6, r, 0.9); o.fx.wave(u.x, u.z, 4.4, r, 0.5); o.fx.crack(u.x, u.z, 3, r, 2.6); o.fx.embers(u.x, u.y, u.z, 34, r, 1, 4, 1.2); o.fx.flare(u.x, u.y + 1.5, u.z, 10, r, 2, 0.6); o.fx.bump(0.5); }),
    ult: (o) => {
      const u = o.who, h = o.hits[0] ?? 0.9; snd(o, 'ultcharge'); o.fx.mark(DK.glyph, u.x, u.z, 3.4, o.c, h + 0.4, 0.9); for (let t = 0.1; t < h; t += 0.1) o.fx.after(t, () => { o.fx.embers(u.x, u.y, u.z, 5, o.c, 1.8, 5); o.fx.halo(u.x, u.y + 2.2, u.z, 1.8 - t, o.c, 0.2, -0.6, 0.4); }, o.tok); o.fx.after(Math.max(0, h - 0.24), () => frame(o, 0.3), o.tok);
      at(o, 0, () => { snd(o, 'ultend'); const yaw = u.yaw, m = Math.max(6, o.reach(u.x, u.z, yaw, 20)); for (let k = 0; k < 3; k++) cut(o, 7 - k * 1.3, 1.5, -1, { a: 2.9, w: 2.3 - k * 0.5, life: 0.55, pow: 1.6, c: k === 1 ? white : o.c, v: 26 - k * 4, y: 1.6, hold: k === 0 }); for (let d = 1.5; d < m; d += 1.8) o.fx.after(d / 44, () => { const x = u.x + Math.sin(yaw) * d, z = u.z + Math.cos(yaw) * d; o.fx.crack(x, z, 3, o.c, 3.4); o.fx.pillar(x, z, 0.8, 5, o.c, 0.45, 0.8); o.fx.puff(x, z, 3, 4, 0.6); }); o.fx.flare(...pt(o, 5, 2), 20, o.c, 3, 0.8); o.fx.bump(1); });
    },
  },
  // ---------------------------------------------------------------- พรานลม
  ranger: {
    a1: (o) => at(o, 0, () => { snd(o, 'bow'); fire(o, 0, SK.arrow, 0.11, 0.62, { y: 1.35 }); o.fx.halo(...pt(o, 0.8, 1.35), 0.24, o.c, 0.13, 1.5); }),
    a2: (o) => at(o, 0, () => { snd(o, 'bow'); fire(o, 0, SK.arrow, 0.11, 0.62, { y: 1.35 }); o.fx.halo(...pt(o, 0.8, 1.35), 0.24, o.c, 0.13, 1.5); }),
    a3: (o) => at(o, 0, () => { snd(o, 'bow'); fire(o, 0, SK.arrow, 0.12, 0.66, { y: 1.35 }); o.fx.halo(...pt(o, 0.8, 1.35), 0.24, o.c, 0.13, 1.5); }),
    a4: (o) => { o.fx.after(0.08, () => o.fx.glow(...pt(o, 0.7, 1.35), 0.4, o.c, 0.3, 0.7), o.tok); at(o, 0, () => { snd(o, 'bowheavy'); fire(o, 0, SK.arrow, 0.2, 1.05, { y: 1.35, trail: 1 }); for (let k = 0; k < 3; k++) o.fx.after(k * 0.035, () => o.fx.halo(...pt(o, 1 + k * 1.3, 1.35), 0.42 - k * 0.08, o.c, 0.22, 1.4)); o.fx.puff(o.who.x, o.who.z, 4); }); },
    s1: (o) => at(o, 0, () => { snd(o, 'bowheavy'); fire(o, 0, SK.arrow, 0.14, 0.75, { y: 1.35, trail: 0.9 }); cut(o, 1.8, 0, 1, { a: 1.6, w: 0.4, y: 1.35 }); }),
    s2: (o) => at(o, 0, () => { const u = o.who; snd(o, 'bowheavy'); for (let k = 0; k < 5; k++) o.fx.shots.add({ k: SK.arrow, x: u.x + rnd(-0.3, 0.3), y: u.y + 1.8, z: u.z + rnd(-0.3, 0.3), dx: rnd(-0.1, 0.1), dy: 1, dz: rnd(-0.1, 0.1), speed: rnd(30, 40), max: 24, w: 0.12, len: 0.7, color: o.c, trail: 0.6 }); if (o.p) o.fx.mark(DK.aim, o.p[0], o.p[1], 5, o.c, 0.6); }),
    s3: (o) => { const u = o.who; o.fx.puff(u.x, u.z, 7, 3); snd(o, 'dash'); at(o, 0, () => { snd(o, 'bowheavy'); fire(o, 0, SK.arrow, 0.17, 0.9, { y: 1.6, trail: 1 }); o.fx.halo(...pt(o, 0.9, 1.6), 0.4, o.c, 0.2, 1.4); }); },
    s4: (o) => at(o, 0, () => { snd(o, 'mark'); fire(o, 0, SK.feather, 0.2, 0.6, { y: 1.4, trail: 1 }); o.fx.star(...pt(o, 0.8, 1.4), 0.8, o.c, 0.2); }),
    ult: (o) => {
      const u = o.who, h = o.hits[0] ?? 1.48; snd(o, 'ultcharge'); o.fx.mark(DK.glyph, u.x, u.z, 3.2, o.c, h + 0.3, 0.9); for (let t = 0.1; t < h; t += 0.09) o.fx.after(t, () => { const [x, y, z] = pt(o, 0.9, 1.1); o.fx.halo(x, y, z, 1.5 * (1 - t / h) + 0.3, o.c, 0.16, -0.7, 0.5); o.fx.embers(u.x, u.y, u.z, 3, o.c, 1.8, 3.4); }, o.tok); o.fx.after(Math.max(0, h - 0.26), () => frame(o, 0.28), o.tok);
      at(o, 0, () => { snd(o, 'ultend'); fire(o, 0, SK.feather, 1.5, 3.2, { y: 1.5, trail: 1 }); fire({ ...o, onShot: undefined }, 0, SK.arrow, 0.9, 4.2, { y: 1.5, trail: 1, color: white }); const yaw = u.yaw; for (let d = 1; d < 30; d += 2.6) o.fx.after(d / 44, () => { const x = u.x + Math.sin(yaw) * d, z = u.z + Math.cos(yaw) * d; o.fx.halo(x, u.y + 1.5, z, 1.5, o.c, 0.3, 0.8, 0.8); o.fx.wave(x, z, 2.4, o.c, 0.32, 0.6); }); o.fx.flare(...pt(o, 3, 1.5), 16, o.c, 2.6, 0.7); o.fx.bump(0.9); });
    },
  },
  // ---------------------------------------------------------------- จอมยันต์
  mystic: {
    a1: (o) => at(o, 0, () => { snd(o, 'ink'); fire(o, 0, SK.blob, 0.26, 0.4, { y: 1.3 }); cut(o, 1.2, -0.5, 1, { a: 2, w: 0.3, y: 1.2 }); }),
    a2: (o) => at(o, 0, () => { snd(o, 'ink'); fire(o, 0, SK.blob, 0.26, 0.4, { y: 1.3 }); cut(o, 1.2, 0.5, -1, { a: 2, w: 0.3, y: 1.2 }); }),
    a3: (o) => at(o, 0, () => { snd(o, 'ink'); fire(o, 0, SK.blob, 0.24, 0.4, { y: 1.3 }); cut(o, 1.3, 1.2, 1, { a: 2, w: 0.3, y: 1.2 }); }),
    a4: (o) => at(o, 0, () => { snd(o, 'inkheavy'); fire(o, 0, SK.blob, 0.62, 0.8, { y: 1.35, trail: 1 }); o.fx.halo(...pt(o, 0.9, 1.35), 0.7, o.c, 0.26, 1.5); o.fx.ink(...pt(o, 0.9, 1.35), 7, hex(o.c.getHex(), 0.4), 4, 0.24, o.who.yaw); }),
    s1: (o) => { const c = hex(o.tint ?? '#ff7a33', 1.5), p = o.p; if (p) o.fx.mark(DK.glyph, p[0], p[1], 4.8, c, (o.hits[0] ?? 0.4) + 0.3, 0.9); at(o, 0, () => { snd(o, 'fire'); const [x, z] = p ?? ahead(o, 6), y = o.fx.ground(x, z); o.fx.pillar(x, z, 2.4, 6, c, 0.7); o.fx.wave(x, z, 5.4, c, 0.5); for (let k = 0; k < 6; k++) { const a = (k / 6) * 6.283; o.fx.pillar(x + Math.sin(a) * 3.4, z + Math.cos(a) * 3.4, 0.7, 3.4, c, 0.6, 0.8); } o.fx.embers(x, y, z, 40, c, 4.4, 5, 1.3); o.fx.flare(x, y + 1.5, z, 13, c, 2.4, 0.9); o.fx.bump(0.5, x, z); }); },
    s2: (o) => { const p = o.p; if (p) o.fx.mark(DK.glyph, p[0], p[1], 5, o.c, (o.hits[0] ?? 0.4) + 2.6, 0.9); at(o, 0, () => { snd(o, 'chain'); const [x, z] = p ?? ahead(o, 6), y = o.fx.ground(x, z); for (let k = 0; k < 9; k++) { const a = (k / 9) * 6.283 + rnd(-0.2, 0.2), d = rnd(2.4, 4.7), X = x + Math.sin(a) * d, Z = z + Math.cos(a) * d; o.fx.bolt(X, y, Z, x + rnd(-1, 1), y + rnd(1.2, 2.6), z + rnd(-1, 1), o.c, 0.2, 0.7, 2); o.fx.ink(X, y + 0.2, Z, 2, hex(o.c.getHex(), 0.3), 3, 0.3); } o.fx.wave(x, z, 5.4, o.c, 0.45); o.fx.bump(0.4, x, z); }); },
    s3: (o) => at(o, 0, () => { const c = hex(o.tint ?? '#9fd8ff', 1.6), [x, z] = o.p ?? ahead(o, 7), y = o.fx.ground(x, z); snd(o, 'thunder'); o.fx.bolt(x + rnd(-2, 2), y + 17, z + rnd(-2, 2), x, y, z, c, 1.0, 0.34, 6); o.fx.bolt(x + rnd(-3, 3), y + 15, z + rnd(-3, 3), x, y, z, white, 0.5, 0.2, 6); o.fx.wave(x, z, 3.4, c, 0.4); o.fx.crack(x, z, 2.2, c, 2); o.fx.spark(x, y + 0.4, z, 18, c, 10, { up: 9 }); o.fx.flare(x, y + 2, z, 16, c, 3.4, 0.34); o.fx.bump(0.55, x, z); }),
    s4: (o) => at(o, 0, () => { const u = o.who; snd(o, 'inkheavy'); for (let k = 0; k < 3; k++) cut(o, 2.4 + k * 0.9, rnd(-0.15, 0.15), k & 1 ? 1 : -1, { a: 6, w: 0.9, y: 0.5 + k * 0.55, life: 0.4, grow: 5 }); o.fx.wave(u.x, u.z, 5, o.c, 0.5); o.fx.ink(u.x, u.y + 0.8, u.z, 22, hex(o.c.getHex(), 0.3), 6, 0.5); o.fx.bump(0.35); }),
    ult: (o) => {
      const n = o.hits.length, [x, z] = o.p ?? ahead(o, 8), y = o.fx.ground(x, z), h0 = o.hits[0] ?? 0.9, hn = o.hits[n - 1] ?? 2; snd(o, 'ultcharge'); frame(o, 0.34); o.fx.mark(DK.glyph, x, z, 10, o.c, hn + 0.2, 1);
      for (let t = 0.15; t < hn; t += 0.08) o.fx.after(t, () => { const a = rnd(0, 6.283), d = rnd(6, 10); o.fx.parts.add({ x: x + Math.sin(a) * d, y: y + rnd(0.3, 4), z: z + Math.cos(a) * d, vx: -Math.sin(a) * d * 2 + Math.cos(a) * 5, vy: rnd(1, 3), vz: -Math.cos(a) * d * 2 - Math.sin(a) * 5, life: 0.45, size: rnd(0.2, 0.5), color: hex(o.c.getHex(), 0.4), k: P.ink, drag: 0.4 }); o.fx.spark(x + Math.sin(a) * d, y + 1, z + Math.cos(a) * d, 2, o.c, 14, { yaw: a + Math.PI, cone: 0.2, life: 0.4, grav: 0 }); }, o.tok);
      let orb: Shot | null = null; o.fx.after(Math.max(0, h0 - 0.4), () => { let g = 0; orb = o.fx.shots.add({ k: SK.orb, x, y: y + 4.2, z, dy: 1, dz: 0, w: 0.2, color: o.c, life: hn - h0 + 0.4, move: (s, dt) => { g += dt; s.w = Math.min(2.8, 0.4 + g * 2.2); } }); }, o.tok); void orb;
      for (let i = 0; i < n - 1; i++) at(o, i, () => { snd(o, 'void', 0.8); o.fx.wave(x, z, 10, o.c, 0.36, 0.5); o.fx.halo(x, y + 4.2, z, 3, o.c, 0.3, -0.6); o.fx.bump(0.25, x, z); });
      at(o, n - 1, () => { snd(o, 'ultend'); o.fx.pillar(x, z, 5, 14, o.c, 1); o.fx.wave(x, z, 11, o.c, 0.7); o.fx.wave(x, z, 7, white, 0.5, 0.8); o.fx.crack(x, z, 8, o.c, 4); o.fx.ink(x, y + 2, z, 34, hex(o.c.getHex(), 0.35), 10, 0.9); o.fx.spark(x, y + 1, z, 30, o.c, 15, { up: 12 }); o.fx.flare(x, y + 3, z, 22, o.c, 3.4, 0.8); o.fx.bump(1, x, z); });
    },
  },
  // ---------------------------------------------------------------- หมอขวัญ
  healer: {
    a1: (o) => at(o, 0, () => { snd(o, 'whip'); cut(o, 5, -0.12, -1, { a: 2, w: 0.34, y: 1.2, life: 0.26, c: ivory }); cut(o, 4.5, -0.18, -1, { a: 1.9, w: 0.2, y: 1.2, life: 0.24 }); }, -0.05),
    a2: (o) => at(o, 0, () => { snd(o, 'whip'); cut(o, 5, 0.12, 1, { a: 2, w: 0.34, y: 1.2, life: 0.26, c: ivory }); cut(o, 4.5, 0.18, 1, { a: 1.9, w: 0.2, y: 1.2, life: 0.24 }); }, -0.05),
    a3: (o) => at(o, 0, () => { snd(o, 'whip'); const u = o.who, s = Math.sin(u.yaw), c = Math.cos(u.yaw), L = Math.max(1.5, o.reach(u.x, u.z, u.yaw, 7)); for (const k of [-0.25, 0, 0.25]) o.fx.thread(u.x + s * 0.7, u.y + 1.25, u.z + c * 0.7, u.x + s * L + c * k, u.y + 1.1, u.z + c * L - s * k, k ? o.c : ivory, 0.05, 0.22); }),
    a4: (o) => at(o, 0, () => { snd(o, 'bell'); const u = o.who; cut(o, 4.6, 0.04, 1, { a: 6.1, w: 0.5, life: 0.34, c: ivory }); o.fx.wave(u.x, u.z, 5, o.c, 0.42); }, -0.05),
    s1: (o) => at(o, 0, () => { snd(o, 'heal'); const u = o.who; o.fx.mark(DK.mend, u.x, u.z, 3, o.c, 1, 0.8); o.fx.star(u.x, u.y + 1.6, u.z, 1.1, ivory, 0.26); o.fx.embers(u.x, u.y, u.z, 16, ivory, 1.2, 2.4, 1.1); }),
    s2: (o) => at(o, 0, () => { snd(o, 'bell'); const u = o.who; o.fx.pillar(u.x, u.z, 1.6, 6, o.c, 0.9); o.fx.wave(u.x, u.z, 6.4, ivory, 0.6); o.fx.embers(u.x, u.y, u.z, 28, ivory, 5, 2.6, 1.4); o.fx.flare(u.x, u.y + 1.5, u.z, 11, o.c, 1.6, 0.7); }),
    s3: (o) => { const u = o.who; o.fx.after(Math.max(0, (o.hits[0] ?? 0.4) - 0.16), () => { snd(o, 'whip'); const s = Math.sin(u.yaw), c = Math.cos(u.yaw), L = Math.max(1.5, o.reach(u.x, u.z, u.yaw, 10.5)); for (const k of [-1.2, -0.5, 0.2, 0.9]) o.fx.thread(u.x + s * 0.7, u.y + 1.2, u.z + c * 0.7, u.x + s * L + c * k, u.y + rnd(0.5, 1.4), u.z + c * L - s * k, k > 0 ? o.c : ivory, 0.06, 0.4); }, o.tok); at(o, 0, () => { snd(o, 'heavy', 0.7); const [x, z] = ahead(o, 2); o.fx.wave(x, z, 2.4, o.c, 0.3, 0.8); }); },
    s4: (o) => at(o, 0, () => { snd(o, 'breath'); const u = o.who; o.fx.wave(u.x, u.z, 8, ivory, 0.7, 0.8); for (let k = 0; k < 22 * o.fx.parts.rate; k++) { const a = u.yaw + rnd(-1.3, 1.3), v = rnd(4, 9); o.fx.parts.add({ x: u.x + Math.sin(a) * 0.5, y: u.y + rnd(1, 1.7), z: u.z + Math.cos(a) * 0.5, vx: Math.sin(a) * v, vy: rnd(-0.2, 1.2), vz: Math.cos(a) * v, life: rnd(0.6, 1.1), size: rnd(0.05, 0.1), color: k & 1 ? ivory : o.c, k: P.scrap, drag: 2.4, rot: rnd(0, 6), spin: rnd(-8, 8) }); } }),
    ult: (o) => {
      const u = o.who, h = o.hits[0] ?? 1.2; snd(o, 'ultcharge'); o.fx.mark(DK.mend, u.x, u.z, 8, ivory, h + 0.4, 1); for (let t = 0.1; t < h; t += 0.1) o.fx.after(t, () => { o.fx.embers(u.x, u.y, u.z, 7, t % 0.2 < 0.1 ? ivory : o.c, 4, 4.4, 1.2); }, o.tok); o.fx.after(Math.max(0, h - 0.26), () => frame(o, 0.28), o.tok);
      at(o, 0, () => { snd(o, 'ultend'); snd(o, 'bell'); for (let k = 0; k < 8; k++) { const a = (k / 8) * 6.283; o.fx.arcs.add({ x: u.x + Math.sin(a) * 1.4, y: u.y + 0.2, z: u.z + Math.cos(a) * 1.4, yaw: a, r: 3.4, color: k & 1 ? ivory : o.c, roll: 1.57, pitch: 0, a: 1.8, w: 1.1, life: 0.7, hold: true }); } o.fx.pillar(u.x, u.z, 3.2, 14, ivory, 1.3); o.fx.pillar(u.x, u.z, 1.4, 16, o.c, 1.5); o.fx.wave(u.x, u.z, 11, ivory, 0.8); o.fx.wave(u.x, u.z, 7, o.c, 0.6); o.fx.embers(u.x, u.y, u.z, 60, ivory, 7, 4.4, 1.9); o.fx.flare(u.x, u.y + 2.4, u.z, 22, ivory, 2.8, 1); o.fx.bump(0.7); });
    },
  },
};
/** จุดหน้าตัว [x,y,z] */
function pt(o: CastCtx, d: number, y: number): [number, number, number] { return [o.who.x + Math.sin(o.who.yaw) * d, o.who.y + y, o.who.z + Math.cos(o.who.yaw) * d]; }

export function castFx(o: CastCtx) {
  const f = SKILLS[o.cls][o.a]; if (f) f(o); else swish(o);
}
/** ชนิดแรงกระแทกของแต่ละอาชีพ (ใช้เลือกประกายตอนโดน) */
export const IMPACT: Record<ClassId, 'cut' | 'blunt' | 'arrow' | 'magic'> = { assassin: 'cut', boxer: 'blunt', guardian: 'cut', glaive: 'cut', ranger: 'arrow', mystic: 'magic', healer: 'magic' };
