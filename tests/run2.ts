/** วัดสมดุลทุกเกต: npx tsx tests/run2.ts <คน> <เกต> [เลเวล] [ฝีมือ] [อาชีพ] */
import type { ClassId } from '../src/shared/data/classes.ts';
import type { GateId } from '../src/shared/data/mobs.ts';
import { gateLevels, GATES } from '../src/shared/data/gates.ts';
import { boost, Sim } from './sim.ts';
const n = Number(process.argv[2] ?? 1), gate = (process.argv[3] ?? 'E') as GateId, skill = Number(process.argv[5] ?? 0.6), only = process.argv[6] as ClassId | undefined;
const CL: ClassId[] = ['assassin', 'boxer', 'guardian', 'glaive', 'ranger', 'mystic', 'healer'];
const lvs = process.argv[4] && process.argv[4] !== '-' ? [Number(process.argv[4])] : gateLevels(GATES[gate]).filter((_, i) => i % 2 === 0);
for (const lv of lvs) {
  const s = new Sim();
  for (let i = 0; i < n; i++) await s.join({ name: `บอท${i + 1}`, cls: only ?? CL[i % 7]!, skill });
  s.until(() => s.bots.every((b) => b.kind === 'hub' && b.d), 5);
  for (const b of s.bots) boost(s, b, Math.max(1, lv - 1));
  s.until(() => false, 2);
  s.bots[0]!.up({ t: 'open', g: gate, lv });
  s.until(() => s.bots[0]!.kind === 'gate', 3);
  for (const b of s.bots.slice(1)) b.up({ t: 'join', z: s.bots[0]!.zone });
  let bossAt = 0, maxU = 0; const t0 = s.T;
  const t = s.until(() => { const b = s.bots[0]!; maxU = Math.max(maxU, b.units.size); if (!bossAt && [...b.units.values()].some((u) => u.boss)) bossAt = (s.T - t0) / 1000; return s.bots.every((x) => x.cleared) || s.errs.length > 0; }, 2400);
  if (s.errs.length) { console.log(s.errs[0]); break; }
  const z = s.bots;
  console.log(`${gate} Lv${lv} ×${n}: ${t < 0 ? 'ไม่จบ!' : `${t.toFixed(0)} วิ`} (บอสที่ ${bossAt.toFixed(0)}, บอสใช้ ${(t - bossAt).toFixed(0)}) ตัวพร้อมกันสูงสุด ${maxU}`);
  for (const b of z) { const q = b.stat, h = b.hero!; console.log(`   ${b.o.cls.padEnd(9)} HP${b.d.hp} ATK${b.d.atk.toFixed(0)} ล้ม${q.fell} หมดทีม${q.wipes} โดน${q.hitsIn} (${(q.taken / b.d.hp).toFixed(1)} หลอด) หลบ${q.dodged}/${q.perfect} DPS${(q.dealt / Math.max(1, t)).toFixed(0)} ยา${q.pots} Lv→${h.level} ${(q.bytes / 1024 / Math.max(1, t)).toFixed(1)}KB/s`); }
}
process.exit(0);
