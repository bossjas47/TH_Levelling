/** วัดสมดุลการประลอง: npx tsx tests/duel.ts <1v1|ffa|team> [กองเงา 0/1] [ฝีมือ] [รอบต่อคู่] */
import { type ClassId, CLASSES } from '../src/shared/data/classes.ts';
import type { Bot } from './bot.ts';
import { boost, Sim } from './sim.ts';
const mode = process.argv[2] ?? '1v1', army = process.argv[3] === '1', skill = Number(process.argv[4] ?? 0.5), reps = Number(process.argv[5] ?? 1);
const CL: ClassId[] = ['assassin', 'boxer', 'guardian', 'glaive', 'ranger', 'mystic', 'healer'];
/** จัดหนึ่งนัด คืนผู้ชนะและเวลาสู้รวม */
function bout(s: Sim, l: Bot[], kind: 'ffa' | 'team', sides: number[]) {
  const [a, ...rest] = l as [Bot, ...Bot[]]; a.up({ t: 'duel', k: 'make', mode: kind, army }); s.until(() => a.lobbies.some((q) => q.host === a.id), 3);
  const L = a.lobbies.find((q) => q.host === a.id)!; if (!L) { console.log('ไม่มีห้อง', a.o.name, a.kind, a.says.slice(-3), JSON.stringify(a.lobbies)); process.exit(1); } for (const b of rest) b.up({ t: 'duel', k: 'join', id: L.id }); s.until(() => false, 0.4);
  l.forEach((b, i) => b.up({ t: 'duel', k: 'side', side: sides[i] })); s.until(() => false, 0.4); a.up({ t: 'duel', k: 'start' });
  if (s.until(() => l.every((b) => b.kind === 'duel'), 5) < 0) { console.log('เข้าลานไม่ได้', a.says.slice(-3), JSON.stringify(a.lobbies)); process.exit(1); }
  for (const b of l) { b.ends = []; b.stat.dealt = 0; b.stat.carved = 0; } let fight = 0; s.until(() => { if (a.fighting) fight += 0.05; return s.errs.length > 0 || a.ends.some((e) => e.win >= 0 && (e.win > 0 || kind === 'ffa')); }, 900);
  if (s.errs.length) { console.log(s.errs[0]); process.exit(1); } const e = a.ends[a.ends.length - 1]; const o = { win: e?.win ?? -99, rounds: a.ends.length, fight }; s.until(() => l.every((b) => b.kind === 'hub'), 20); for (const b of l) b.up({ t: 'duel', k: 'quit' }); s.until(() => false, 0.5); return o;
}
const s = new Sim(); for (let i = 0; i < 7; i++) await s.join({ name: `บอท${i + 1}`, cls: CL[i]!, skill }); s.until(() => s.bots.every((b) => b.kind === 'hub' && b.d), 5); for (const b of s.bots) boost(s, b, 60); s.until(() => false, 2);
if (mode === '1v1') {
  const W = CL.map(() => CL.map(() => 0)); let n = 0, T = 0;
  for (let r = 0; r < reps; r++) for (let i = 0; i < 7; i++) for (let j = i + 1; j < 7; j++) { const o = bout(s, [s.bots[i]!, s.bots[j]!], 'team', [1, 2]); if (o.win === 1) W[i]![j]!++; else if (o.win === 2) W[j]![i]!++; n += o.rounds; T += o.fight; }
  console.log(`ยกละ ${(T / n).toFixed(1)} วิ`); CL.forEach((c, i) => console.log(CLASSES[c].name.padEnd(10), W[i]!.map((v, j) => (i === j ? ' -' : String(v).padStart(2))).join(' '), ` ชนะ ${W[i]!.reduce((a, b) => a + b, 0)}/${6 * reps}`));
} else {
  const W = new Map<number, number>(); let T = 0; for (let r = 0; r < reps; r++) { const o = bout(s, s.bots, mode === 'ffa' ? 'ffa' : 'team', [1, 2, 1, 2, 1, 2, 1]); W.set(o.win, (W.get(o.win) ?? 0) + 1); T += o.fight / o.rounds; }
  console.log(`ยกละ ${(T / reps).toFixed(1)} วิ`, [...W].map(([k, v]) => `${mode === 'ffa' ? CLASSES[CL[k - 1]!]?.name ?? 'เสมอ' : `ฝั่ง ${k}`} ${v}`).join(' · '));
}
process.exit(0);
