/** หน้าดูโมเดลด้วยแสงจริงของเกม  ใช้จาก tools/look.mjs เพื่อถ่ายภาพตรวจงาน
 *  ?m=ชื่อโมเดล&cells=[{"c":"idle","t":0.2,"yaw":30,"pitch":8,"s":1}]&cell=260x320&cols=6 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { loadModel, setModelBase, statics } from './gfx/assets.ts';
import { Crowd, CrowdModel } from './gfx/crowd.ts';
import { applyMood, makeLights } from './gfx/mood.ts';
import { outlineMaterial, toonMaterial, toonShared } from './gfx/toon.ts';
import { Avatar, loadKit } from './gfx/avatar.ts';
import { DEFAULT_LOOK, type Look } from '../shared/data/look.ts';

interface Cell { m?: string; c?: string; t?: number; yaw?: number; pitch?: number; s?: number; zoom?: number; y?: number; d?: number; hide?: string; only?: string; look?: Partial<Look>; ex?: number }

const q = new URLSearchParams(location.search);
if (q.get('base')) setModelBase(q.get('base')!);

async function main() {
  const cells: Cell[] = JSON.parse(q.get('cells') ?? '[{}]');
  const [cw, chh] = (q.get('cell') ?? '260x320').split('x').map(Number) as [number, number];
  const cols = Math.min(Number(q.get('cols') ?? 6), cells.length);
  const rows = Math.ceil(cells.length / cols);
  const live = q.get('live') === '1';
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: q.get('bg') === 'none' });
  if (q.get('bg') === 'none') { r.setClearColor(0, 0); document.documentElement.style.background = document.body.style.background = 'none'; }
  const W = live ? innerWidth : cw * cols, H = live ? innerHeight : chh * rows;
  r.setSize(W, H);
  document.body.appendChild(r.domElement);
  r.setScissorTest(!live);
  const info: string[] = [];
  const scenes = new Map<string, Awaited<ReturnType<typeof setup>>>();

  async function setup(name: string, only?: string, look?: Partial<Look>) {
    if (name.startsWith('player:')) return setupPlayer(name.slice(7), look);
    const scene = new THREE.Scene();
    const mood = applyMood(q.get('mood') ?? 'studio', makeLights(scene), scene);
    scene.fog = null;
    const clear = q.get('bg') === 'none', back = new THREE.Color(q.get('bg') && !clear ? `#${q.get('bg')}` : mood.low).lerp(new THREE.Color(0x8890b0), q.get('bg') ? 0 : 0.18);
    scene.background = clear ? null : back;
    const floorC = back.clone().multiplyScalar(0.55);
    const g = await loadModel(name);
    const box = new THREE.Box3();
    let tris = 0, meshes = 0;
    let crowd: Crowd | null = null;
    const isCrowd = g.animations.length > 0 && q.get('raw') !== '1';
    const stat = new THREE.Group();
    if (isCrowd) {
      const cm = new CrowdModel(name, g);
      crowd = new Crowd(cm, 1);
      crowd.add();
      scene.add(crowd.mesh);
      if (crowd.outline) scene.add(crowd.outline);
      box.min.set(-cm.radius, 0, -cm.radius);
      box.max.set(cm.radius, cm.height, cm.radius);
      tris = (cm.geo.index ? cm.geo.index.count : cm.geo.getAttribute('position').count) / 3;
      meshes = 1;
      info.push(`${name}: สูง ${cm.height.toFixed(2)} ม. กว้าง ${(cm.radius * 2).toFixed(2)} ม. ${tris} tris ${cm.bones} กระดูก คลิป ${[...cm.clips.values()].map((c) => `${c.name}(${c.dur.toFixed(2)}s)`).join(' ')}`);
    } else {
      let k = 0;
      const spread = Number(q.get('spread') ?? 0);
      for (const [label, m] of statics.get(g)!) {
        if (only && !only.split(',').some((x) => (x.endsWith('*') ? label.startsWith(x.slice(0, -1)) : label === x))) continue;
        const map = (m.material as THREE.MeshStandardMaterial).map;
        const mm = new THREE.Mesh(m.geometry, toonMaterial({ map, vertexColors: !!m.geometry.getAttribute('color') }));
        mm.name = label;
        if (spread) mm.position.set((k % 8) * spread, 0, -Math.floor(k / 8) * spread);
        stat.add(mm);
        if (q.get('outline') === '1') { const ol = new THREE.Mesh(m.geometry, outlineMaterial()); ol.position.copy(mm.position); stat.add(ol); }
        mm.updateMatrixWorld(true);
        box.expandByObject(mm);
        const n = (m.geometry.index ? m.geometry.index.count : m.geometry.getAttribute('position').count) / 3;
        const s = new THREE.Vector3(); m.geometry.boundingBox!.getSize(s);
        info.push(`${label}: ${n} tris  กว้าง ${s.x.toFixed(2)} สูง ${s.y.toFixed(2)} ลึก ${s.z.toFixed(2)} ม.`);
        tris += n; meshes++; k++;
      }
      if (!k) { info.push(`ไม่พบชิ้นชื่อ ${only} (มี: ${[...statics.get(g)!.keys()].join(' ')})`); box.set(new THREE.Vector3(-1, 0, -1), new THREE.Vector3(1, 1, 1)); }
      scene.add(stat);
    }
    const size = new THREE.Vector3(); box.getSize(size);
    const rad = Math.max(size.x, size.z) * 0.5;
    const floor = new THREE.Mesh(new THREE.CircleGeometry(Math.max(rad * 1.15, 0.5), 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: floorC }));
    floor.position.y = Math.min(box.min.y, 0) - 0.002;
    if (!clear) scene.add(floor);
    return { scene, crowd, box, size, rad, stat, av: null as Avatar | null };
  }

  async function setupPlayer(cls: string, look?: Partial<Look>) {
    const scene = new THREE.Scene();
    const mood = applyMood(q.get('mood') ?? 'studio', makeLights(scene), scene);
    scene.fog = null;
    scene.background = new THREE.Color(mood.low).lerp(new THREE.Color(0x8890b0), 0.18);
    const kit = await loadKit(cls);
    const av = new Avatar(kit, { ...DEFAULT_LOOK, ...JSON.parse(q.get('look') ?? '{}'), ...look }, { face: 1024 });
    scene.add(av.group);
    let tris = 0;
    av.group.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && !((m.material as THREE.Material).side === THREE.BackSide)) tris += m.geometry.index!.count / 3; });
    info.push(`player:${cls}: ${tris} tris ${kit.order.length} กระดูก คลิป ${[...kit.clips.values()].map((c) => `${c.name}(${c.duration.toFixed(2)}s)`).join(' ')}`);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(0.9, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: (scene.background as THREE.Color).clone().multiplyScalar(0.55) }));
    floor.position.y = -0.002;
    scene.add(floor);
    const box = new THREE.Box3(new THREE.Vector3(-0.5, 0, -0.5), new THREE.Vector3(0.5, 1.86, 0.5));
    const size = new THREE.Vector3(); box.getSize(size);
    return { scene, crowd: null as Crowd | null, box, size, rad: 0.5, stat: new THREE.Group(), av: av as Avatar | null };
  }

  const first = q.get('m') ?? 'slime';
  const cam = new THREE.PerspectiveCamera(30, cw / chh, 0.05, 3000);
  const draw = (cell: Cell, i: number, st: Awaited<ReturnType<typeof setup>>) => {
    const { crowd, box, size, scene } = st;
    if (st.av) {
      st.av.pose(cell.c ?? 'idle', cell.t ?? 0);
      st.av.fx.uShadow.value = cell.s ?? 0;
      st.av.express(cell.ex ?? 0, 99);
      st.av.group.updateMatrixWorld(true);
    } else if (crowd) {
      const u = crowd.units[0]!;
      u.clip = cell.c && crowd.model.clips.has(cell.c) ? cell.c : [...crowd.model.clips.keys()].includes('idle') ? 'idle' : [...crowd.model.clips.keys()][0]!;
      u.loop = false; u.blend = 1; u.time = cell.t ?? 0; u.shadow = cell.s ?? 0; u.dissolve = cell.d ?? 0;
      crowd.update(0);
    } else {
      st.stat.traverse((o) => { const fx = ((o as THREE.Mesh).material as THREE.Material | undefined)?.userData.fx; if (fx) { fx.uShadow.value = cell.s ?? 0; fx.uScale.value = Math.max(0.6, size.y / 1.8); } });
    }
    toonShared.uTime.value = cell.t ?? 0;
    const ty = cell.y ?? (box.min.y + box.max.y) / 2;
    const yaw = ((cell.yaw ?? 28) * Math.PI) / 180, pitch = ((cell.pitch ?? 10) * Math.PI) / 180;
    const half = Math.max(size.y * 0.5, (Math.hypot(size.x, size.z) * 0.5) / (cw / chh));
    const dist = (half * 1.18) / Math.tan((15 * Math.PI) / 180) / (cell.zoom ?? 1);
    const cx = (box.min.x + box.max.x) / 2, cz = (box.min.z + box.max.z) / 2;
    cam.position.set(cx + Math.sin(yaw) * Math.cos(pitch) * dist, ty + Math.sin(pitch) * dist, cz + Math.cos(yaw) * Math.cos(pitch) * dist);
    cam.lookAt(cx, ty, cz);
    const x = (i % cols) * cw, y = H - (Math.floor(i / cols) + 1) * chh;
    r.setViewport(x, y, cw, chh); r.setScissor(x, y, cw, chh);
    r.render(scene, cam);
  };
  const key = (c: Cell) => `${c.m ?? first}|${c.only ?? q.get('only') ?? ''}|${JSON.stringify(c.look ?? '')}`;
  for (const c of cells) if (!scenes.has(key(c))) scenes.set(key(c), await setup(c.m ?? first, c.only ?? q.get('only') ?? undefined, c.look));
  if (live) {
    const st = [...scenes.values()][0]!;
    const ctl = new OrbitControls(cam, r.domElement);
    cam.aspect = W / H; cam.updateProjectionMatrix();
    cam.position.set(st.rad * 2, st.size.y * 1.2, st.size.y * 2.5 + st.rad * 2); ctl.target.set(0, st.size.y / 2, 0);
    const u = st.crowd?.units[0];
    const names = st.crowd ? [...st.crowd.model.clips.keys()] : [];
    addEventListener('keydown', (e) => { const i = Number(e.key) - 1; if (u && names[i]) u.play(names[i]!, { restart: true }); if (e.key === 's' && u) u.shadow = 1 - u.shadow; });
    let last = performance.now();
    r.setAnimationLoop((t) => { const dt = (t - last) / 1000; last = t; toonShared.uTime.value += dt; st.crowd?.update(dt); ctl.update(); r.render(st.scene, cam); });
  } else cells.forEach((c, i) => draw(c, i, scenes.get(key(c))!));
  (window as unknown as Record<string, unknown>).__info = info;
  (window as unknown as Record<string, unknown>).__ready = true;
}
main().catch((e) => { (window as unknown as Record<string, unknown>).__error = String(e?.stack ?? e); });
