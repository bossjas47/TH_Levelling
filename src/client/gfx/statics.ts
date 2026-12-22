/** ของนิ่งทั้งฉาก: ชิ้นเหมือนกันวาดรวมคำสั่งเดียว ตัดตัวที่อยู่นอกจอหรือไกลเกินออกทุกเฟรม */
import * as THREE from 'three';
import { toonMaterial } from './toon.ts';

interface One { x: number; y: number; z: number; r: number; row: number; m: Float32Array; far: number; /** กล้องเข้าใกล้กว่านี้ไม่วาด */ near: number; /** ทิศหน้าของชิ้น: ซ่อนเฉพาะตอนกล้องหันไปทางเดียวกัน (ชิ้นอยู่หลังกล้อง) */ nx: number; nz: number; on: boolean }
interface Kind { mesh: THREE.InstancedMesh; rows: THREE.InstancedBufferAttribute | null; list: One[]; base: number; dirty: boolean }

const mats = new WeakMap<THREE.Texture, Map<string, THREE.Material>>();
/** ของตั้งพื้นหรือแขวนที่กินที่แคบ (โคม เสา ป้าย ลัง) โปร่งลงเมื่อกล้องเข้าใกล้ ผนังกับพื้นไม่นับ */
function slim(g: THREE.BufferGeometry) { if (!g.boundingBox) g.computeBoundingBox(); const b = g.boundingBox!; return Math.hypot(Math.max(-b.min.x, b.max.x), Math.max(-b.min.z, b.max.z)) < 2; }
function matOf(map: THREE.Texture | null, rows: boolean, small: boolean): THREE.Material {
  if (!map) return toonMaterial({ fixed: true, small });
  let l = mats.get(map); if (!l) mats.set(map, (l = new Map()));
  const k = `${rows}${small}`; let m = l.get(k); if (!m) l.set(k, (m = toonMaterial({ map, fixed: true, rows, small })));
  return m;
}
const q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), p = new THREE.Vector3(), s = new THREE.Vector3(), M = new THREE.Matrix4(), ball = new THREE.Sphere();

export class Statics {
  readonly group = new THREE.Group();
  private kinds = new Map<string, Kind>();
  /** ตัวคูณระยะมองเห็นตามคุณภาพภาพ */ far = 1;
  /** ไกลกว่านี้หมอกทึบแล้ว */ max = 1e9;

  /** ลงทะเบียนชนิดชิ้น  rows = จำนวนแถวพาเลตของไฟล์ (เปลี่ยนสีรายชิ้นได้) */
  kind(id: string, src: THREE.Mesh, cap: number, rows = 0) {
    if (this.kinds.has(id) || !cap) return;
    const map = (src.material as THREE.MeshStandardMaterial).map ?? null, g = rows ? src.geometry.clone() : src.geometry;
    let at: THREE.InstancedBufferAttribute | null = null, base = 0;
    if (rows) {
      at = new THREE.InstancedBufferAttribute(new Float32Array(cap), 1).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
      g.setAttribute('iRow', at);
      const uv = g.getAttribute('uv'); base = uv ? Math.floor((1 - uv.getY(0)) * rows) : 0;
    }
    const mesh = new THREE.InstancedMesh(g, matOf(map, !!rows, slim(g)), cap);
    mesh.frustumCulled = false; mesh.count = 0; mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.userData.rows = rows; mesh.matrixAutoUpdate = false;
    this.group.add(mesh);
    this.kinds.set(id, { mesh, rows: at, list: [], base, dirty: true });
  }
  has(id: string) { return this.kinds.has(id); }
  add(id: string, x: number, y: number, z: number, yaw: number, sx = 1, sy = 1, sz = 1, row = -1): One | null {
    const k = this.kinds.get(id);
    if (!k) return null;
    M.compose(p.set(x, y, z), q.setFromAxisAngle(up, yaw), s.set(sx, sy, sz));
    const g = k.mesh.geometry;
    if (!g.boundingSphere) g.computeBoundingSphere();
    ball.copy(g.boundingSphere!).applyMatrix4(M);
    const R = k.mesh.userData.rows as number;
    const o: One = { x: ball.center.x, y: ball.center.y, z: ball.center.z, r: ball.radius, row: R && row >= 0 ? -(row - k.base) / R : 0, m: new Float32Array(M.elements), far: Math.min(420, 34 + ball.radius * 26), /* ของชิ้นเล็กที่มาจ่อหน้ากล้องไม่ต้องวาด ไม่งั้นบังทั้งจอ */ near: ball.radius < 1.5 ? ball.radius + 0.7 : 0, nx: 0, nz: 0, on: true };
    k.list.push(o);
    return o;
  }
  update(cam: THREE.Camera, fr: THREE.Frustum) {
    const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, e = cam.matrixWorld.elements, fl = Math.hypot(e[8]!, e[10]!) || 1, fx = -e[8]! / fl, fz = -e[10]! / fl;
    for (const k of this.kinds.values()) {
      const a = k.mesh.instanceMatrix.array as Float32Array, rw = k.rows?.array as Float32Array | undefined;
      let n = 0;
      for (const o of k.list) {
        if (!o.on) continue;
        const F = Math.min(this.max, o.far * this.far) + o.r, d = (o.x - cx) ** 2 + (o.y - cy) ** 2 + (o.z - cz) ** 2;
        if (d > F * F || (d < o.near * o.near && fx * o.nx + fz * o.nz >= (o.nx || o.nz ? 0.6 : 0))) continue;
        ball.center.set(o.x, o.y, o.z); ball.radius = o.r;
        if (!fr.intersectsSphere(ball)) continue;
        a.set(o.m, n * 16);
        if (rw) rw[n] = o.row;
        n++;
      }
      k.mesh.count = n; k.mesh.visible = n > 0;
      if (!n) continue;
      const im = k.mesh.instanceMatrix; im.clearUpdateRanges(); im.addUpdateRange(0, n * 16); im.needsUpdate = true;
      if (k.rows) { k.rows.clearUpdateRanges(); k.rows.addUpdateRange(0, n); k.rows.needsUpdate = true; }
    }
  }
  dispose() {
    for (const k of this.kinds.values()) { if (k.rows) k.mesh.geometry.dispose(); k.mesh.dispose(); }
    this.kinds.clear(); this.group.removeFromParent();
  }
}
