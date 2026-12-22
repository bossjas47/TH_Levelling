import type { ClassId } from '../src/shared/data/classes.ts';
import { battlePower } from '../src/shared/data/stats.ts';
import type { GateId } from '../src/shared/data/mobs.ts';
import { Sim } from './sim.ts';
const n = Number(process.argv[2] ?? 1), runs = Number(process.argv[3] ?? 3), gate = (process.argv[4] ?? 'E') as GateId, skill = Number(process.argv[5] ?? 0.6), cls0 = process.argv[6] as ClassId | undefined;
const CL: ClassId[] = ['assassin', 'boxer', 'guardian', 'glaive', 'ranger', 'mystic', 'healer'];
const s = new Sim();
for (let i = 0; i < n; i++) await s.join({ name: `บอท${i + 1}`, cls: cls0 ?? CL[i % 7]!, skill });
s.until(() => s.bots.every((b) => b.kind === 'hub' && b.d), 5);
s.until(() => false, 1);
const t0 = performance.now(); let sim = 0;
for (let r = 0; r < runs; r++) {
  s.until(() => false, 3); // จัดของ
  const b0 = s.bots[0]!, L = b0.hero!.level, lvs = [1, 4, 7, 9, 12].filter((l) => l <= Math.max(1, L));
  b0.up({ t: 'open', g: gate, lv: gate === 'E' ? lvs[lvs.length - 1]! : Number(process.argv[7] ?? 10) });
  s.until(() => b0.kind === 'gate', 3);
  for (const b of s.bots.slice(1)) b.up({ t: 'join', z: b0.zone });
  const pre = s.bots.map((b) => ({ ...b.stat }));
  const t = s.until(() => s.bots.every((b) => b.cleared) || s.errs.length > 0, 1500); sim += Math.max(0, t);
  if (s.errs.length) { console.log(s.errs[0]); break; }
  s.until(() => false, 10);
  console.log(`รอบ ${r + 1}: ${t < 0 ? 'ไม่จบ' : `${t.toFixed(0)} วิ`}  ห้อง ${s.bots[0]!.rooms.join('')}`);
  for (const [i, b] of s.bots.entries()) { const p = pre[i]!, h = b.hero!, q = b.stat; console.log(`   ${b.o.cls.padEnd(9)} Lv${h.level} exp ${Math.round(h.exp)} HP${b.d.hp} ATK${b.d.atk.toFixed(0)} CP${battlePower(b.d)} เบี้ย${h.gold} ล้ม${q.fell - p.fell} หมดทีม${q.wipes - p.wipes} โดน${q.hitsIn - p.hitsIn}(${q.taken - p.taken}) หลบ${q.dodged - p.dodged}/${q.perfect - p.perfect} ทำ${q.dealt - p.dealt} ฉลุ${q.carved - p.carved}/${q.tries - p.tries} กอง${h.army.length}/${h.team.length} ของ${q.loot - p.loot} ยา${q.pots - p.pots} ผนึก${q.seals - p.seals} ${((q.bytes - p.bytes) / 1024 / Math.max(1, t)).toFixed(1)}KB/s`); }
  for (const b of s.bots) b.up({ t: 'leave' });
  s.until(() => s.bots.every((b) => b.kind === 'hub'), 4);
}
console.log(`จำลอง ${sim.toFixed(0)} วิ ใช้เวลาจริง ${((performance.now() - t0) / 1000).toFixed(1)} วิ`, s.errs.length ? `ERR ${s.errs.length}` : '');
process.exit(0);
