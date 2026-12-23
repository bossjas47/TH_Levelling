/** ห้องทดลองฉาก (ใช้ตอนพัฒนา): จัดกล้อง ตัวละคร และเอฟเฟกต์เพื่อถ่ายภาพตรวจ  เรียกจาก tools/shot.mjs */
import * as THREE from 'three';
import { DEFAULT_LOOK, type Look } from '../shared/data/look.ts';
import type { GateId } from '../shared/data/mobs.ts';
import { Avatar, loadKit } from './gfx/avatar.ts';
import { loadModel } from './gfx/assets.ts';
import { Crowd, CrowdModel } from './gfx/crowd.ts';
import { QUALITY, type Tier, View } from './gfx/view.ts';
import { toonShared } from './gfx/toon.ts';
import { DuelStage, GateStage, HubStage, type Stage } from './game/stage.ts';

interface Shot { s: string; cam: [number, number, number]; at: [number, number, number]; fov?: number; t?: number; rel?: string; theatre?: number; heroes?: { cls: string; x: number; z: number; yaw?: number; clip?: string; t?: number; look?: Partial<Look> }[]; mobs?: { m: string; x: number; z: number; yaw?: number; clip?: string; t?: number; shadow?: number; scale?: number }[]; js?: string }
const v = new View(document.getElementById('c') as HTMLCanvasElement, QUALITY[(new URLSearchParams(location.search).get('q') as Tier) ?? 'high']);
v.pace.auto = false;
const stages = new Map<string, Stage>();
async function stage(s: string): Promise<Stage> {
  let o = stages.get(s);
  if (!o) { const [k, a, b] = s.split(':'); o = k === 'hub' ? await HubStage.load() : k === 'gate' ? await GateStage.load(a as GateId, Number(b ?? 7)) : await DuelStage.load(false); stages.set(s, o); }
  return o;
}
async function shot(c: Shot) {
  const S = await stage(c.s), extra: THREE.Object3D[] = [], bye: (() => void)[] = [];
  S.enter(v);
  let ox = 0, oz = 0;
  if (S instanceof GateStage && c.rel) { const r = c.rel === 'arena' ? S.dun.arena : c.rel === 'spawn' ? S.dun.spawn : S.dun.rooms[Number(c.rel)]!; ox = r.x; oz = r.z; }
  const cam = v.cam; cam.fov = c.fov ?? 58; cam.updateProjectionMatrix();
  cam.position.set(c.cam[0] + ox, c.cam[1], c.cam[2] + oz); cam.lookAt(c.at[0] + ox, c.at[1], c.at[2] + oz); v.aim();
  S.blobs.begin();
  for (const h of c.heroes ?? []) { const a = new Avatar(await loadKit(h.cls), { ...DEFAULT_LOOK, ...h.look }); a.group.position.set(h.x + ox, S.yAt(h.x + ox, h.z + oz), h.z + oz); a.group.rotation.y = h.yaw ?? 0; a.play(h.clip ?? 'idle', { fade: 0 }); for (let i = 0; i < 8; i++) a.update((h.t ?? 0.3) / 8); extra.push(a.group); S.scene.add(a.group); S.blobs.put(h.x + ox, 0, h.z + oz, 0.5); bye.push(() => a.dispose()); }
  for (const m of c.mobs ?? []) { const M = new CrowdModel(m.m, await loadModel(m.m)), C = new Crowd(M, 1), u = C.add(); u.x = m.x + ox; u.z = m.z + oz; u.yaw = m.yaw ?? 0; u.scale = m.scale ?? 1; u.shadow = m.shadow ?? 0; u.play(m.clip ?? 'idle', { loop: false, restart: true, fade: 0 }); u.blend = 1; C.update(m.t ?? 0.3); S.scene.add(C.mesh); extra.push(C.mesh); if (C.outline) { S.scene.add(C.outline); extra.push(C.outline); } S.blobs.put(u.x, 0, u.z, M.radius); bye.push(() => C.dispose()); }
  if (c.js) { const f = new Function('S', 'v', 'THREE', 'add', c.js); f(S, v, THREE, (o: THREE.Object3D) => { S.scene.add(o); extra.push(o); }); }
  toonShared.uTheatre.value = c.theatre ?? 0;
  S.update(c.t ?? 0.016, cam, v.fr, { x: c.at[0] + ox, z: c.at[2] + oz }); S.blobs.end();
  v.draw(S.scene, 0.016); v.draw(S.scene, 0.016);
  const i = v.gl.info.render;
  for (const o of extra) o.removeFromParent(); for (const b of bye) b();
  return `${c.s} วาด ${i.calls} คำสั่ง ${Math.round(i.triangles / 1000)}k สามเหลี่ยม`;
}
Object.assign(window, { shot, ready: true });
