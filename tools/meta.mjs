/** รวม art/meta/*.json (จังหวะโดน ระยะ ขนาดชน จากงานปั้น) เป็นไฟล์เดียวให้เซิร์ฟเวอร์และเกมใช้: node tools/meta.mjs */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const dir = join(root, 'art/meta');
const out = { mobs: {}, players: {}, pieces: {} };
for (const f of readdirSync(dir).filter((f) => f.endsWith('.json')).sort()) {
  const n = f.slice(0, -5);
  const j = JSON.parse(readFileSync(join(dir, f), 'utf8'));
  if (n.startsWith('player_')) out.players[n.slice(7)] = j;
  else if (n.startsWith('kit_') || n.startsWith('city_')) out.pieces[n] = j.pieces ?? j;
  else out.mobs[n] = j;
}
writeFileSync(join(root, 'src/shared/data/meta.json'), `${JSON.stringify(out)}\n`);
console.log(`meta: มอน ${Object.keys(out.mobs).length} อาชีพ ${Object.keys(out.players).length} ชุดฉาก ${Object.keys(out.pieces).length}`);
