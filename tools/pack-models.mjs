// บีบ .glb จาก art/out ไปที่ public/models  (ลดจุดซ้ำ ลดคีย์แอนิเมชัน ควอนไทซ์ และ meshopt)
//   node tools/pack-models.mjs            = ทุกไฟล์
//   node tools/pack-models.mjs a.glb b.glb = เฉพาะไฟล์
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, resample, meshopt, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { readdirSync, mkdirSync, statSync } from 'node:fs';
import path from 'node:path';
const root = path.resolve(import.meta.dirname, '..');
const src = path.join(root, 'art', 'out'), dst = path.join(root, 'public', 'models');
mkdirSync(dst, { recursive: true });
const files = process.argv.length > 2 ? process.argv.slice(2).map((f) => path.resolve(f)) : readdirSync(src).filter((f) => f.endsWith('.glb')).map((f) => path.join(src, f));
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
for (const f of files) {
  const doc = await io.read(f);
  // แปลงสีจุดเป็น 8 บิต
  for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const c = p.getAttribute('COLOR_0');
    if (c && c.getComponentType() !== 5121) {
      const a = c.getArray(), n = c.getElementSize(), cnt = c.getCount(), max = c.getComponentType() === 5126 ? 1 : 65535;
      const o = new Uint8Array(cnt * 4);
      for (let i = 0; i < cnt; i++) for (let k = 0; k < 4; k++) o[i * 4 + k] = k < n ? Math.round(Math.min(1, a[i * n + k] / max) * 255) : 255;
      c.setType('VEC4').setArray(o).setNormalized(true);
    }
  }
  await doc.transform(dedup(), weld(), resample({ tolerance: 0.0006 }), prune({ keepAttributes: true, keepLeaves: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }));
  const out = path.join(dst, path.basename(f));
  await io.write(out, doc);
  if (process.argv.length <= 2) console.log(path.basename(f), (statSync(f).size / 1024).toFixed(0), '->', (statSync(out).size / 1024).toFixed(0), 'KB');
}
