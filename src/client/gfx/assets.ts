/** โหลดโมเดล .glb (บีบอัดด้วย meshopt) และเก็บแคช */
import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { addSmoothNormals } from './toon.ts';

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<GLTF>>();
/** เมชนิ่งทุกชิ้นในไฟล์ ตามชื่อ (พิกัดเมตร ไม่มีเมทริกซ์ค้าง) */
export const statics = new WeakMap<GLTF, Map<string, THREE.Mesh>>();

export let modelBase = './models/';
export function setModelBase(b: string) {
  modelBase = b;
}

export function loadModel(name: string): Promise<GLTF> {
  let p = cache.get(name);
  if (!p) {
    p = loader.loadAsync(`${modelBase}${name}.glb`).then((g) => {
      g.scene.updateMatrixWorld(true);
      const all: THREE.Mesh[] = [];
      g.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) all.push(o as THREE.Mesh); });
      const st = new Map<string, THREE.Mesh>();
      statics.set(g, st);
      all.forEach((m) => {
        const label = m.name || m.parent?.name || '';
        toMetres(m);
        if (!(m as THREE.SkinnedMesh).isSkinnedMesh) st.set(label, m);
        const map = (m.material as THREE.MeshStandardMaterial).map;
        if (map) crisp(map);
      });
      return g;
    });
    cache.set(name, p);
    p.catch(() => cache.delete(name));
  }
  return p;
}

/** พาเลต: ห้ามเกลี่ยสีข้ามช่อง */
export function crisp(t: THREE.Texture) {
  t.magFilter = t.minFilter = THREE.NearestFilter;
  t.generateMipmaps = false;
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
}

const done = new WeakSet<THREE.BufferGeometry>();
const D = new THREE.Matrix4();
const Di = new THREE.Matrix4();

/** ไฟล์ที่บีบแล้วเก็บตำแหน่งเป็นจำนวนเต็ม + เมทริกซ์ขยาย: แปลงกลับเป็นเมตรจริง (float) ให้ทุกระบบใช้พิกัดเดียวกัน */
function toMetres(m: THREE.Mesh) {
  const g = m.geometry;
  const sk = (m as THREE.SkinnedMesh).isSkinnedMesh ? (m as THREE.SkinnedMesh) : null;
  if (sk) D.multiplyMatrices(sk.skeleton.bones[0]!.matrixWorld, sk.skeleton.boneInverses[0]!).multiply(sk.bindMatrix);
  else D.copy(m.matrixWorld);
  if (!done.has(g)) {
    done.add(g);
    for (const n of ['position', 'normal'] as const) {
      const a = g.getAttribute(n);
      if (!a) continue;
      const f = new Float32Array(a.count * 3);
      for (let i = 0; i < a.count; i++) {
        f[i * 3] = a.getX(i);
        f[i * 3 + 1] = a.getY(i);
        f[i * 3 + 2] = a.getZ(i);
      }
      g.setAttribute(n, new THREE.BufferAttribute(f, 3));
    }
    g.getAttribute('position').applyMatrix4(D);
    if (!sk) g.getAttribute('normal')?.applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(D));
    addSmoothNormals(g);
    g.computeBoundingBox();
    g.computeBoundingSphere();
  }
  if (sk) {
    Di.copy(D).invert();
    sk.skeleton = new THREE.Skeleton(sk.skeleton.bones, sk.skeleton.boneInverses.map((b) => b.clone().multiply(sk.bindMatrix).multiply(Di)));
    sk.bindMatrix.identity();
    sk.bindMatrixInverse.identity();
    sk.bindMode = THREE.DetachedBindMode;
  } else {
    m.removeFromParent();
    m.position.set(0, 0, 0);
    m.quaternion.identity();
    m.scale.set(1, 1, 1);
    m.updateMatrix();
    m.updateMatrixWorld(true);
  }
}

export function firstMesh(root: THREE.Object3D): THREE.Mesh | null {
  let r: THREE.Mesh | null = null;
  root.traverse((o) => {
    if (!r && (o as THREE.Mesh).isMesh) r = o as THREE.Mesh;
  });
  return r;
}
