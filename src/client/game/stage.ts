/** ฉากทั้งสามแบบ: เมือง เกต และลานประลอง  ประกอบจากชิ้นโมเดล + พื้นและฟ้าที่เขียนเอง */
import * as THREE from 'three';
import { BRIDGE, buildCity, cityY, type City, nearLine, RIVER, type Spot, SPOTS } from '../../shared/city.ts';
import { Collider, type Solid } from '../../shared/collide.ts';
import { GATE_IDS, GATES, type GateDef } from '../../shared/data/gates.ts';
import { DEFAULT_LOOK, type Look } from '../../shared/data/look.ts';
import { type GateId, PIECE_META, type PieceMeta } from '../../shared/data/mobs.ts';
import { buildDungeon, type Dungeon, type Placed } from '../../shared/dungeon.ts';
import { angDiff, Rng } from '../../shared/rng.ts';
import { loadModel, statics } from '../gfx/assets.ts';
import { Avatar, loadKit } from '../gfx/avatar.ts';
import { setEnv } from '../gfx/env.ts';
import { cityEdges, cityGround, cityWater, duelGround, Streaks, zoneMaps } from '../gfx/ground.ts';
import { applyMood, makeLights, type Mood, type MoodLights, MOODS } from '../gfx/mood.ts';
import { PoolMap } from '../gfx/pool.ts';
import { Blobs, Curtain, makePortal } from '../gfx/portal.ts';
import { makeSky, makeWeather } from '../gfx/sky.ts';
import { Statics } from '../gfx/statics.ts';
import { toonMaterial } from '../gfx/toon.ts';
import type { View } from '../gfx/view.ts';

type Light = { color: string; z: number; range: number; x?: number; y?: number };
const lightOf = (f: string, p: string) => (PIECE_META[f]?.[p] as (PieceMeta & { light?: Light }) | undefined)?.light;
const ease = (t: number) => t * t * (3 - 2 * t);

export abstract class Stage {
  readonly scene = new THREE.Scene();
  readonly mood: Mood;
  readonly st = new Statics();
  readonly blobs = new Blobs(120);
  protected L: MoodLights;
  protected pool!: PoolMap;
  protected gain = 1;
  protected t = 0;
  private weather: THREE.Mesh | null = null;
  abstract readonly kind: 'hub' | 'gate' | 'duel';
  abstract readonly col: Collider;
  constructor(readonly moodName: string, tint = '#ffffff') {
    this.mood = MOODS[moodName] ?? MOODS.hub!;
    this.L = makeLights(this.scene);
    this.scene.add(makeSky(moodName, tint), this.st.group, this.blobs.mesh);
  }
  /** ใช้แสงและหมอกของฉากนี้กับทุกวัสดุ (เรียกทุกครั้งที่สลับฉาก) */
  enter(v: View) {
    applyMood(this.moodName, this.L, this.scene); setEnv(this.mood); v.mood(this.mood); this.pool.use(this.gain);
    this.st.far = v.q.far; this.st.max = this.mood.far + 4;
    v.cam.far = Math.max(260, this.mood.far * 2.4); v.cam.updateProjectionMatrix();
    if (this.weather) { this.scene.remove(this.weather); this.weather.geometry.dispose(); }
    this.weather = makeWeather(this.moodName, v.q.weather); if (this.weather) this.scene.add(this.weather);
  }
  yAt(_x: number, _z: number) { return 0; }
  /** วัสดุเดียวกับชิ้นนิ่ง แต่ขยับได้ */
  protected async piece(f: string, p: string): Promise<THREE.Mesh> {
    const src = statics.get(await loadModel(f))!.get(p);
    if (!src) throw new Error(`ไม่มีชิ้น ${f}/${p}`);
    return new THREE.Mesh(src.geometry, toonMaterial({ map: (src.material as THREE.MeshStandardMaterial).map, fixed: true }));
  }
  update(dt: number, cam: THREE.Camera, fr: THREE.Frustum, _me: { x: number; z: number }) { this.t += dt; this.st.update(cam, fr); }
  dispose() {
    this.st.dispose(); this.pool.dispose();
    this.scene.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && m.userData.own) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } });
    this.scene.clear();
  }
}
const own = <T extends THREE.Object3D>(o: T): T => { o.traverse((q) => { q.userData.own = true; }); return o; };

// ================================================================ เมือง
const NPC_LOOK: Record<string, Partial<Look>> = {
  lung: { skin: 3, eye: 4, brow: 3, mark: 1, back: 1, bang: 1, hair: 7, tip: 6, main: 15, sub: 14 },
  khru: { skin: 2, eye: 1, brow: 1, mouth: 2, back: 8, bang: 0, hair: 6, tip: 6, main: 3, sub: 7 },
  chang: { skin: 3, eye: 2, mouth: 1, back: 1, bang: 2, hair: 1, tip: 9, main: 14, sub: 6, acc: 1 },
  pa: { body: 1, skin: 1, eye: 2, mouth: 2, back: 4, bang: 3, hair: 9, tip: 10, main: 6, sub: 5, acc: 6 },
  yak: { skin: 4, eye: 5, brow: 3, mark: 5, back: 3, bang: 5, hair: 0, tip: 9, main: 4, sub: 0 },
  trader: { skin: 7, eye: 1, back: 5, bang: 6, hair: 6, tip: 7, main: 0, sub: 12, acc: 2 },
};
export interface NpcView { spot: Spot; av: Avatar; near: boolean; yaw: number; hold: number }

export class HubStage extends Stage {
  readonly kind = 'hub';
  readonly col: Collider;
  readonly npcs: NpcView[] = [];
  readonly portals = new Map<GateId, THREE.Mesh>();
  private movers: { m: THREE.Object3D; f: (t: number, m: THREE.Object3D) => void }[] = [];
  private constructor(private city: City) { super('hub'); this.col = city.col; }
  static made: Promise<HubStage> | null = null;
  static load(on?: (f: number) => void): Promise<HubStage> {
    HubStage.made ??= HubStage.build(on).catch((e) => { HubStage.made = null; throw e; });
    return HubStage.made;
  }
  private static async build(on?: (f: number) => void) {
    const city = buildCity(), h = new HubStage(city), step = (f: number) => { on?.(f); return new Promise((ok) => setTimeout(ok)); };
    const [A, B, casual] = await Promise.all([loadModel('city_landmarks'), loadModel('city_street'), loadKit('casual')]);
    await step(0.5);
    const src = { city_landmarks: statics.get(A)!, city_street: statics.get(B)! }, n = new Map<string, number>();
    for (const q of city.pieces) n.set(q.p, (n.get(q.p) ?? 0) + 1);
    const Z = zoneMaps(city); await step(0.7);
    h.pool = new PoolMap(-200, -200, 400, 400, 1024); h.gain = 1.15;
    const S = new Streaks('CITY', Z, 1), poles: THREE.Vector3[][] = [];
    for (const q of city.pieces) {
      const m = src[q.f].get(q.p); if (!m) continue;
      h.st.kind(q.p, m, n.get(q.p)!, q.f === 'city_street' ? 12 : 0);
      const o = h.st.add(q.p, q.x, q.y, q.z, q.yaw, q.s * q.sx, q.s, q.s, q.f === 'city_street' && q.row ? q.row : -1);
      if (o && Math.hypot(q.x, q.z) > 205) o.far = 900;
      const c = Math.cos(q.yaw), s = Math.sin(q.yaw), w = (lx: number, ly: number) => [q.x + (lx * c - ly * s) * q.s, q.z + (-lx * s - ly * c) * q.s] as const;
      if (q.p === 'power_pole') poles.push(((PIECE_META.city_street!.power_pole as unknown as { wire: number[][] }).wire).map((k) => { const [x, z] = w(k[0]!, k[1]!); return new THREE.Vector3(x, k[2]!, z); }));
      const l = lightOf(q.f, q.p); if (!l) continue;
      const [x, z] = w(l.x ?? 0, l.y ?? 0), y = q.y + l.z * q.s, G = q.p === 'gate_base' ? GATE_IDS.map((g) => GATES[g]).find((g) => Math.hypot(g.at[0] - q.x, -g.at[1] - q.z) < 1) : undefined;
      if (y < 16) h.pool.add({ x, z, r: l.range * q.s * (G ? 1.3 : 1), color: G?.color ?? l.color, k: 0.62 * Math.max(0.35, 1 - y / 26) });
      if (y < 12) S.add(x, y, z, G?.color ?? l.color, q.p.startsWith('neon') ? 1.1 : G ? 3 : q.p === 'lamp_street' ? 0.8 : 1.5, (l.y ?? 0) < -0.5 && !q.p.startsWith('lamp') ? q.yaw : -10);
    }
    // แสงผลึกม่วงจากรอยแยกฟ้าตกลงบนเมืองเป็นหย่อม
    const R = new Rng(5); for (let k = 0; k < 16; k++) h.pool.add({ x: R.range(-180, 180), z: R.range(-180, 180), r: R.range(26, 48), color: R.pick(['#5b4fd0', '#3f6fd0', '#8a4ac0']), k: 0.13 });
    S.build(); await step(0.85);
    h.scene.add(cityGround(Z), cityWater(Z), cityEdges(), S.mesh, cables(poles));
    for (const g of GATE_IDS) { const G = GATES[g], p = makePortal(G.color); p.position.set(G.at[0], 0.12, -G.at[1]); p.rotation.y = G.yaw; h.portals.set(g, p); h.scene.add(p); }
    for (const s of SPOTS) if (s.who) {
      const av = new Avatar(casual, { ...DEFAULT_LOOK, ...NPC_LOOK[s.id] }, { face: 256 });
      av.group.position.set(s.x, cityY(s.x, s.z), s.z); av.group.rotation.y = s.yaw; av.play('idle'); av.update(Math.random() * 3);
      h.scene.add(av.group); h.npcs.push({ spot: s, av, near: false, yaw: s.yaw, hold: 0 });
      city.col.add({ x: s.x, z: s.z, r: 0.35, h: 1.8 });
    }
    await h.traffic();
    on?.(1);
    return h;
  }
  /** รถไฟฟ้ากับเรือหางยาวที่ยังวิ่งอยู่แม้เมืองร้าง */
  private async traffic() {
    const T = new THREE.Group();
    for (const k of [-1, 0, 1]) { const c = await this.piece('city_landmarks', 'sky_train'); c.position.z = k * 18.3; c.rotation.y = Math.PI / 2; T.add(c); }
    T.position.set(118, this.city.trainY, 0); this.scene.add(T);
    const K: [number, number][] = [[0, 290], [15, -4], [21, -4], [33, -124], [39, -124], [51, -300], [66, -300], [66.01, 290], [80, 290]];
    this.movers.push({ m: T, f: (t, m) => { const s = t % 80; let i = 0; while (i < K.length - 2 && s > K[i + 1]![0]) i++; const [a, x] = K[i]!, [b, y] = K[i + 1]!; m.position.z = x + (y - x) * ease((s - a) / (b - a)); m.visible = Math.abs(m.position.z) < 280; } });
    // เรือวิ่งฝั่งตรงข้ามทุ่นของเกต S
    const g = GATES.S.at, q = nearLine(RIVER.pts, g[0], g[1]), side = -(Math.sign((g[0] - q.x) * q.dy - (g[1] - q.y) * q.dx) || 1);
    const P = RIVER.pts, len = [0]; for (let i = 1; i < P.length; i++) len.push(len[i - 1]! + Math.hypot(P[i]![0] - P[i - 1]![0], P[i]![1] - P[i - 1]![1]));
    const L = len[len.length - 1]!;
    for (const [p, off, v, ph] of [['longtail', 4.5, 6.5, 0.1], ['longtail', 9.5, -5.2, 0.6], ['ferry', 7, 2.6, 0.35]] as const) {
      const m = await this.piece('city_street', p); this.scene.add(m);
      this.movers.push({ m, f: (t, o) => {
        let d = (((ph * L + t * v) % L) + L) % L, i = 1; while (i < len.length - 1 && len[i]! < d) i++;
        d = (d - len[i - 1]!) / (len[i]! - len[i - 1]!); const a = P[i - 1]!, b = P[i]!, k = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / k, uy = (b[1] - a[1]) / k;
        const x = a[0] + (b[0] - a[0]) * d + uy * side * off, y = a[1] + (b[1] - a[1]) * d - ux * side * off, s = Math.sign(v);
        o.position.set(x, -0.55 + Math.sin(t * 1.3 + ph * 9) * 0.05, -y); const yaw = Math.atan2(ux * s, -uy * s); o.rotation.y += angDiff(yaw, o.rotation.y) * 0.06; o.rotation.z = Math.sin(t * 0.9 + ph * 7) * 0.02;
        o.visible = Math.abs(y - BRIDGE.y) > 0 && Math.abs(y) < 235;
      } });
    }
  }
  override yAt(x: number, z: number) { return cityY(x, z); }
  /** กะพริบแรงเมื่อเกตคลั่ง / สว่างขึ้นเมื่อมีเพื่อนอยู่ข้างใน */
  gate(g: GateId, hot: number) { const m = this.portals.get(g)!.material as THREE.ShaderMaterial; m.uniforms.uHot!.value = hot; }
  override update(dt: number, cam: THREE.Camera, fr: THREE.Frustum, me: { x: number; z: number }) {
    super.update(dt, cam, fr, me);
    for (const o of this.movers) o.f(this.t, o.m);
    for (const n of this.npcs) {
      const dx = me.x - n.spot.x, dz = me.z - n.spot.z, d = dx * dx + dz * dz;
      n.av.group.visible = d < 70 * 70; if (!n.av.group.visible) { n.near = false; continue; }
      const near = d < 5.5 * 5.5; if (near && !n.near) { n.av.play('wai', { loop: false, fade: 0.2 }); n.hold = 1.7; } n.near = near;
      if (n.hold > 0 && (n.hold -= dt) <= 0) n.av.play('idle', { fade: 0.3 });
      n.yaw += angDiff(near ? Math.atan2(dx, dz) : n.spot.yaw, n.yaw) * Math.min(1, dt * 5); n.av.group.rotation.y = n.yaw;
      n.av.update(dt); this.blobs.put(n.spot.x, 0, n.spot.z, 0.5);
    }
  }
}
/** สายไฟห้อยระหว่างเสา ของคู่กรุงเทพ */
function cables(poles: THREE.Vector3[][]) {
  const p: number[] = [], used = new Set<string>();
  poles.forEach((a, i) => {
    const near = poles.map((b, j) => [j, a[0]!.distanceTo(b[0]!)] as const).filter(([j, d]) => j !== i && d < 62).sort((x, y) => x[1] - y[1]).slice(0, 2);
    for (const [j, d] of near) {
      const k = i < j ? `${i}-${j}` : `${j}-${i}`; if (used.has(k)) continue; used.add(k);
      const b = poles[j]!, straight = a[0]!.distanceTo(b[0]!) + a[2]!.distanceTo(b[2]!) < a[0]!.distanceTo(b[2]!) + a[2]!.distanceTo(b[0]!);
      a.forEach((v, q) => { const e = b[straight ? q : q < 3 ? 2 - q : 7 - q]!, sag = 0.5 + d * (0.018 + q * 0.006); let l = v; for (let s = 1; s <= 8; s++) { const t = s / 8, c = v.clone().lerp(e, t); c.y -= 4 * sag * t * (1 - t); p.push(l.x, l.y, l.z, c.x, c.y, c.z); l = c; } });
    }
  });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  const m = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0x08070d })); m.frustumCulled = false; return m;
}

// ================================================================ เกต
const WET: Record<GateId, number> = { E: 1, D: 0.25, C: 0.2, B: 0.9, A: 0.15, S: 0.8 };
export class GateStage extends Stage {
  readonly kind = 'gate';
  readonly dun: Dungeon; readonly col: Collider; readonly G: GateDef;
  private curtains: { c: Curtain; s: Solid; rooms: [number, number] }[] = [];
  readonly state: number[];
  private lids: { m: THREE.Mesh; v: number; open: boolean }[] = [];
  exit!: THREE.Mesh; private exitOpen = -1;
  private constructor(gate: GateId, seed: number) {
    super(GATES[gate].mood, GATES[gate].color);
    this.G = GATES[gate]; this.dun = buildDungeon(gate, seed); this.col = this.dun.col; this.state = this.dun.rooms.map(() => 0);
  }
  static async load(gate: GateId, seed: number): Promise<GateStage> {
    const h = new GateStage(gate, seed), D = h.dun, G = h.G, kit = PIECE_META[G.kit] ? G.kit : PIECE_META.kit_E ? 'kit_E' : '';
    const [K, C] = await Promise.all([kit ? loadModel(kit) : null, loadModel('city_street')]), src = K ? statics.get(K)! : rough(G), com = statics.get(C)!;
    const all = [...D.floors, ...D.walls, ...D.props, ...D.lights, ...D.bigs], n = new Map<string, number>();
    for (const o of all) n.set(o.p, (n.get(o.p) ?? 0) + 1);
    const [x0, z0, x1, z1] = D.box, P = new PoolMap(x0 - 8, z0 - 8, x1 - x0 + 16, z1 - z0 + 16, 1024), S = new Streaks('CAVE', null, WET[gate]);
    h.pool = P; h.gain = 1.1;
    const glow = (l: Light | undefined, o: Placed, w = 1) => {
      if (!l) return; const c = Math.cos(o.yaw), s = Math.sin(o.yaw), lx = (l.x ?? 0) * o.s, ly = (l.y ?? 0) * o.s, x = o.x + lx * c - ly * s, z = o.z - lx * s - ly * c, y = o.y + l.z * o.s;
      P.add({ x, z, r: l.range * o.s, color: l.color, k: 0.6 * Math.max(0.35, 1 - y / 20) }); if (y < 9) S.add(x, y, z, l.color, w);
    };
    for (const o of all) { const m = src.get(o.p); if (!m) continue; h.st.kind(o.p, m, n.get(o.p)!); const q = h.st.add(o.p, o.x, o.y, o.z, o.yaw, o.s, o.s, o.s); if (q && D.bigs.includes(o)) q.far = 400; if (q && o.p === 'arch') q.near = 3.4; if (q && o.p.startsWith('awall')) { const ax = D.arena.x - o.x, az = D.arena.z - o.z, al = Math.hypot(ax, az) || 1; q.near = 6.5; q.nx = ax / al; q.nz = az / al; } glow(lightOf(kit, o.p), o); }
    // ลานบอส: แสงประจำเกตสองสีสลับรอบวง
    for (let k = 0; k < 8; k++) { const a = (k / 8) * Math.PI * 2; P.add({ x: D.arena.x + Math.sin(a) * 22, z: D.arena.z + Math.cos(a) * 22, r: 13, color: k & 1 ? G.accent : G.color, k: 0.3 }); }
    P.add({ x: D.arena.x, z: D.arena.z, r: 27, color: G.color, k: 0.2 });
    if (!K) for (const r of D.rooms) P.add({ x: r.x, z: r.z, r: 15, color: r.id & 1 ? G.accent : G.color, k: 0.34 });
    for (const d of D.doors) {
      const c = new Curtain(d, 5.6); h.scene.add(own(c.mesh));
      h.curtains.push({ c, rooms: d.rooms, s: D.col.add({ x: d.x, z: d.z, r: 0, hx: d.w / 2 + 0.3, hz: 0.3, yaw: d.yaw, off: true }) });
    }
    for (const c of D.chests) {
      const a = await h.piece('city_street', 'chest'), b = await h.piece('city_street', 'chest_lid'), g = new THREE.Group();
      b.position.set(0, 0.52, -0.36); g.add(a, b); g.scale.setScalar(1.35); g.position.set(c.x, 0, c.z); g.rotation.y = c.yaw; h.scene.add(g); h.lids.push({ m: b, v: 0, open: false });
      glow({ color: '#ffcf4d', z: 0.6, range: 5 }, c, 0.8);
    }
    const sh = com.get('shrine_rest'); if (sh) { h.st.kind('shrine_rest', sh, 1); h.st.add('shrine_rest', D.shrine.x, 0, D.shrine.z, D.shrine.yaw, 1.25, 1.25, 1.25); glow({ color: '#59e6c8', z: 1.6, range: 10 }, D.shrine, 1); }
    // ประตูทางเข้าอยู่หลังจุดเกิด ประตูกลับบ้านเปิดกลางลานเมื่อบอสล้ม
    const s0 = D.rooms[0]!, inn = own(makePortal(G.color)); inn.position.set(s0.x, 0, s0.z - s0.h * 2 + 0.35); h.scene.add(inn); glow({ color: G.color, z: 2.6, range: 9 }, { p: '', x: s0.x, z: s0.z - s0.h * 2 + 1.2, yaw: 0, y: 0, s: 1, room: 0 }, 2.4);
    h.exit = own(makePortal(G.color)); h.exit.position.set(D.arena.x, 0, D.arena.z + 9); h.exit.rotation.y = Math.PI; h.exit.visible = false; h.scene.add(h.exit);
    S.build(); own(S.mesh); h.scene.add(S.mesh);
    return h;
  }
  /** 0 ยังไม่เข้า 1 กำลังปะทะ 2 ปลอดภัย */
  room(i: number, s: number) { this.state[i] = s; }
  lid(i: number) { const l = this.lids[i]; if (l) l.open = true; }
  showExit() { if (this.exitOpen < 0) this.exitOpen = 0; }
  get exitOn() { return this.exitOpen >= 1; }
  override update(dt: number, cam: THREE.Camera, fr: THREE.Frustum, me: { x: number; z: number }) {
    super.update(dt, cam, fr, me);
    const here = this.dun.roomAt(me.x, me.z), D = this.dun, boss = D.rooms.length ? D.rooms.findIndex((r) => r.kind === 'boss') : -1;
    for (const q of this.curtains) {
      const lock = q.rooms.find((r) => this.state[r] === 1); q.c.target = lock !== undefined ? 1 : 0; q.c.update(dt);
      // กั้นเฉพาะคนที่อยู่ข้างใน คนที่ตามมาทีหลังเดินทะลุม่านเข้ามาช่วยได้
      const d = q.c.door, dep = Math.abs((me.x - d.x) * Math.sin(d.yaw) + (me.z - d.z) * Math.cos(d.yaw));
      q.s.off = !(lock !== undefined && here === lock && (lock === boss || dep > 0.8));
    }
    for (const l of this.lids) if (l.open && l.v < 1) { l.v = Math.min(1, l.v + dt * 2.6); l.m.rotation.x = -1.9 * (1 - (1 - l.v) ** 3); }
    if (this.exitOpen >= 0 && this.exitOpen < 1) { this.exitOpen = Math.min(1, this.exitOpen + dt * 0.7); this.exit.visible = true; (this.exit.material as THREE.ShaderMaterial).uniforms.uOpen!.value = ease(this.exitOpen); }
  }
}
/** ชุดฉากหยาบ ใช้เมื่อยังไม่มีโมเดลของเกตนั้น */
function rough(G: GateDef): Map<string, THREE.Mesh> {
  const o = new Map<string, THREE.Mesh>(), box = (n: string, w: number, h: number, d: number, y: number, z: number, c: number, top = c) => {
    const g = new THREE.BoxGeometry(w, h, d); g.translate(0, y, z); const p = g.getAttribute('position'), k = new Float32Array(p.count * 3), a = new THREE.Color(c), b = new THREE.Color(top), t = new THREE.Color();
    for (let i = 0; i < p.count; i++) { t.copy(a).lerp(b, Math.min(1, Math.max(0, p.getY(i) / 8))); k.set([t.r, t.g, t.b], i * 3); } g.setAttribute('color', new THREE.BufferAttribute(k, 3)); o.set(n, new THREE.Mesh(g, new THREE.MeshStandardMaterial()));
  };
  const hue = new THREE.Color(G.color).lerp(new THREE.Color(0x34323e), 0.82).getHex();
  for (const f of ['floor_a', 'floor_b', 'floor_c']) box(f, 4, 0.2, 4, -0.1, 0, f === 'floor_a' ? hue : 0x302c38);
  for (const w of ['wall_a', 'wall_b', 'wall_c']) box(w, 4, 7, 0.8, 3.5, -0.4, 0x4a4652, 0x08070c);
  for (const w of ['awall_a', 'awall_b']) box(w, 5.6, 11, 0.9, 5.5, -0.45, 0x4a4652, 0x08070c);
  box('corner', 1.2, 7.4, 1.2, 3.7, 0, 0x3c3844, 0x08070c); box('pillar_a', 1.6, 7, 1.6, 3.5, 0, 0x504a5a, 0x0a0910); box('pillar_b', 1.4, 7, 1.4, 3.5, 0, 0x504a5a, 0x0a0910);
  const a = new THREE.CircleGeometry(28, 64); a.rotateX(-Math.PI / 2); const k = new Float32Array(a.getAttribute('position').count * 3), c = new THREE.Color(hue); for (let i = 0; i < k.length; i += 3) k.set([c.r, c.g, c.b], i); a.setAttribute('color', new THREE.BufferAttribute(k, 3)); o.set('arena_floor', new THREE.Mesh(a, new THREE.MeshStandardMaterial()));
  return o;
}

// ================================================================ ลานประลอง
export const DUEL_R = 21;
export class DuelStage extends Stage {
  readonly kind = 'duel';
  readonly col = new Collider();
  private constructor(watch: boolean) {
    super('duel');
    this.col.extra = watch ? (p, r) => { const d = Math.hypot(p.x, p.z) || 1, a = DUEL_R + 1.4 + r, b = DUEL_R + 9; if (d < a) { p.x *= a / d; p.z *= a / d; } else if (d > b) { p.x *= b / d; p.z *= b / d; } } : (p, r) => { const d = Math.hypot(p.x, p.z), R = DUEL_R - r; if (d > R) { p.x *= R / d; p.z *= R / d; } };
  }
  static async load(watch: boolean): Promise<DuelStage> {
    const h = new DuelStage(watch), [A, B] = await Promise.all([loadModel('city_landmarks'), loadModel('city_street')]), a = statics.get(A)!, b = statics.get(B)!;
    h.pool = new PoolMap(-60, -60, 120, 120, 512); h.gain = 1.1;
    const S = new Streaks('DUEL', null, 0.75), R = new Rng(41);
    const put = (p: string, x: number, z: number, yaw: number, s = 1, cap = 40, far = 0) => {
      const f = a.has(p) ? 'city_landmarks' : 'city_street', m = (a.get(p) ?? b.get(p)); if (!m) return;
      h.st.kind(p, m, cap); const o = h.st.add(p, x, 0, z, yaw, s, s, s); if (o && far) o.far = far;
      const l = lightOf(f, p); if (!l || far) return; const c = Math.cos(yaw), n = Math.sin(yaw), lx = (l.x ?? 0) * s, ly = (l.y ?? 0) * s, X = x + lx * c - ly * n, Z = z - lx * n - ly * c;
      h.pool.add({ x: X, z: Z, r: l.range * s * 1.1, color: l.color, k: 0.55 }); S.add(X, l.z * s, Z, l.color, 1.2);
    };
    for (let k = 0; k < 16; k++) { const t = ((k + 0.5) / 16) * Math.PI * 2; put('lamp_ornate', Math.sin(t) * (DUEL_R + 0.9), Math.cos(t) * (DUEL_R + 0.9), t + Math.PI, 1.15); }
    for (let k = 0; k < 4; k++) { const t = (k / 4) * Math.PI * 2 + Math.PI / 4; put('shadow_stage', Math.sin(t) * 33, Math.cos(t) * 33, t + Math.PI, 1.9); put('dragon_gate', Math.sin(t + Math.PI / 4) * 36, Math.cos(t + Math.PI / 4) * 36, t + Math.PI / 4 + Math.PI, 1); }
    for (let k = 0; k < 12; k++) { const t = ((k + 0.5) / 12) * Math.PI * 2; put(R.pick(['raintree', 'palm', 'raintree']), Math.sin(t) * R.range(39, 48), Math.cos(t) * R.range(39, 48), R.range(0, 6), R.range(0.9, 1.3)); }
    for (let k = 0; k < 26; k++) { const t = (k / 26) * Math.PI * 2 + R.range(-0.08, 0.08), d = R.range(70, 118); put(R.pick(['condo_a', 'condo_b', 'office_a', 'condo_a']), Math.sin(t) * d, Math.cos(t) * d, R.int(4) * 1.5708, R.range(0.9, 1.4), 30, 500); }
    put('block_tower', -60, 150, 0.4, 1.3, 1, 900); put('prang_main', 96, 104, 0, 1.6, 1, 900); put('bellhill', 120, -70, 0, 1.3, 1, 900);
    for (let k = 0; k < 6; k++) { const t = (k / 6) * Math.PI * 2; h.pool.add({ x: Math.sin(t) * 9, z: Math.cos(t) * 9, r: 14, color: k & 1 ? '#ff7a3a' : '#ffb35a', k: 0.2 }); }
    S.build(); own(S.mesh); h.scene.add(own(duelGround(DUEL_R)), S.mesh);
    return h;
  }
}
