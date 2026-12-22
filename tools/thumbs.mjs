/** ภาพประจำตัวมอนสเตอร์สำหรับหน้าคณะเงา: node tools/thumbs.mjs [ชื่อ ...]  (ต้อง vite build ก่อน) */
import { execFile } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { promisify } from 'node:util';
import sharp from 'sharp';

const root = resolve(import.meta.dirname, '..'), run = promisify(execFile), out = join(root, 'public/thumbs'), tmp = join(root, 'art/out/thumbs');
const meta = JSON.parse(readFileSync(join(root, 'src/shared/data/meta.json'), 'utf8')).mobs;
/** [คลิป@วินาที, หันซ้ายขวา, ก้มเงย, ซูม, สัดส่วนความสูงที่มอง] */
const SHOT = {
  haera: ['idle@0.3', 40, 8, 2.9, 0.5], monitor: ['idle@0.3', 42, 10, 2.6, 0.42], nilhorse: ['idle@0.3', 32, 4, 2.2, 0.72], scorpion: ['idle@0.3', 28, 10, 1.9, 0.5], soidog: ['idle@0.3', 32, 6, 2, 0.58],
  ratman: ['idle@0.3', 26, 4, 2, 0.66], kalalem: ['idle@0.3', 28, 6, 1.9, 0.6], crocolord: ['idle@0.3', 26, 6, 1.9, 0.66], lampbat: ['idle@0.3', 18, 0, 1.9, 0.86], stationmaster: ['idle@0.3', 18, 0, 2.3, 0.84], commuter: ['idle@0.3', 24, 4, 1.8, 0.7], stormtrunk: ['idle@0.3', 24, 4, 1.8, 0.6],
};
mkdirSync(out, { recursive: true }); mkdirSync(tmp, { recursive: true });
const list = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(meta);
async function one(k) {
  const [c, yaw, pitch, zoom, y] = SHOT[k] ?? ['idle@0.3', 28, 6, 1.7, 0.74], f = join(tmp, `${k}.png`);
  await run('node', ['tools/look.mjs', k, f, `${c}/${yaw}/${pitch}/${zoom}/${(meta[k].height * y).toFixed(2)}`, '--cell=384x384', '--cols=1', '--mood=studio', '--bg=none'], { cwd: root });
  await sharp(f).resize(192, 192).webp({ quality: 84 }).toFile(join(out, `${k}.webp`)); rmSync(f);
}
const q = [...list]; await Promise.all([0, 1, 2].map(async () => { for (let k; (k = q.shift()); ) await one(k).catch((e) => console.log(k, String(e.message).slice(0, 200))); }));
console.log(`ภาพมอนสเตอร์ ${list.length} ตัว`);
