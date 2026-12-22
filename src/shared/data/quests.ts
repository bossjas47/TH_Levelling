/** ภารกิจฝึกประจำวัน เควสต์หลัก และฉายา */
import type { GateId } from './mobs.ts';
import type { Mods } from './stats.ts';

/** วินัยนายเงา: ทำครบทุกข้อได้แต้มอัปสเตตัส +3, กล่องสุ่ม 1, พลังฟื้นคืน 1 */
export const DAILY = [
  { id: 'hit', name: 'ฝึกคม', desc: 'โจมตีโดนเป้า', need: 100, unit: 'ครั้ง' },
  { id: 'dodge', name: 'ฝึกหลบ', desc: 'ม้วนหลบขณะสู้', need: 30, unit: 'ครั้ง' },
  { id: 'run', name: 'ฝึกขา', desc: 'วิ่งรอบกรุงเทพ', need: 3000, unit: 'ม.' },
  { id: 'gate', name: 'ฝึกใจ', desc: 'ปิดเกต', need: 1, unit: 'เกต' },
] as const;
export type DailyId = (typeof DAILY)[number]['id'];

export interface Quest { id: string; ch: string; name: string; who: string; talk: string; goal: { k: 'clear' | 'carve' | 'kill' | 'level' | 'enh' | 'duel' | 'daily' | 'team'; v?: string; n: number }; text: string; gold: number; exp: number; goods?: Partial<Record<string, number>> }
/** เรื่องหลัก เดินทีละข้อ */
export const QUESTS: Quest[] = [
  { id: 'q1', ch: 'บทที่ 1 · คนที่เงาไม่ตาม', name: 'เกตแรก', who: 'ลุงเข้ม', talk: 'เอ็งเดินผ่านรอยแยกมาได้โดยเงาไม่ขาด มีแค่เจ็ดคนในเมืองนี้ที่ทำได้ ลงไปดูตลาดที่จมท่อให้ลุงที แล้วกลับมาให้ครบคน', goal: { k: 'clear', v: 'E', n: 1 }, text: 'ปิดเกต E ตลาดหลังฝน', gold: 200, exp: 400, goods: { hp: 5, mp: 5 } },
  { id: 'q2', ch: 'บทที่ 1 · คนที่เงาไม่ตาม', name: 'หนังตัวแรก', who: 'ครูหนัง', talk: 'เงาของศัตรูที่ล้มแล้วยังอยู่ตรงนั้นชั่วครู่ ฉลุมันให้ทันก่อนจาง แล้วมันจะเป็นหนังตัวแรกในคณะของเรา', goal: { k: 'carve', n: 3 }, text: 'ฉลุเงาสำเร็จ 3 ตน', gold: 250, exp: 400, goods: { shard: 10 } },
  { id: 'q3', ch: 'บทที่ 1 · คนที่เงาไม่ตาม', name: 'เหล็กต้องร้อน', who: 'ช่างเปี๊ยก', talk: 'ของจากในเกตมันยังดิบ เอามาให้ผมตี เดี๋ยวคมเอง ไม่คิดแพง… คิดนิดเดียว', goal: { k: 'enh', n: 3 }, text: 'ตีบวกอุปกรณ์สำเร็จ 3 ครั้ง', gold: 300, exp: 500, goods: { crystal: 6 } },
  { id: 'q4', ch: 'บทที่ 1 · คนที่เงาไม่ตาม', name: 'วินัยนายเงา', who: 'ลุงเข้ม', talk: 'พวกที่รอดไม่ใช่พวกที่เก่ง แต่เป็นพวกที่ซ้อมทุกวัน ทำให้ครบทุกข้อสักวันแล้วจะเข้าใจ', goal: { k: 'daily', n: 1 }, text: 'ทำภารกิจฝึกประจำวันครบ 1 วัน', gold: 400, exp: 900, goods: { full: 1 } },
  { id: 'q5', ch: 'บทที่ 2 · เที่ยวสุดท้าย', name: 'ชานชาลาที่ไม่มีทางออก', who: 'ลุงเข้ม', talk: 'ลานรางเก่าเริ่มมีเสียงประกาศรถไฟอีกแล้ว ทั้งที่ไฟฟ้าตัดไปสามปี ไปปิดมันก่อนจะมีใครเผลอขึ้นรถ', goal: { k: 'clear', v: 'D', n: 1 }, text: 'ปิดเกต D สถานีเที่ยวสุดท้าย', gold: 900, exp: 3000, goods: { crystal: 8, wake: 1 } },
  { id: 'q6', ch: 'บทที่ 2 · เที่ยวสุดท้าย', name: 'คณะเงาเต็มวง', who: 'ครูหนัง', talk: 'หนังตัวเดียวเล่นไม่เป็นเรื่อง ต้องมีตัวนายโรง ตัวตลก ตัวยักษ์ จัดคณะให้ครบหกตนแล้วพาออกแสดง', goal: { k: 'team', n: 6 }, text: 'จัดทหารเงาลงทีมออกรบ 6 ตน', gold: 900, exp: 2600, goods: { shard: 40 } },
  { id: 'q7', ch: 'บทที่ 3 · สิ่งที่ตอกกลับ', name: 'ใต้ชั้นเก้าสิบ', who: 'ช่างเปี๊ยก', talk: 'ผมเคยรับเหมาตึกนั้น เสาเข็มต้นสุดท้ายมันสั่นขึ้นมาหาเรา ไม่ใช่เราตอกมันลงไป', goal: { k: 'clear', v: 'C', n: 1 }, text: 'ปิดเกต C เหมืองใต้ตึกระฟ้า', gold: 2200, exp: 9000, goods: { crystal: 14, core: 2 } },
  { id: 'q8', ch: 'บทที่ 3 · สิ่งที่ตอกกลับ', name: 'เงาตัวเอง', who: 'ครูหนัง', talk: 'ถึงเลเวลสี่สิบ เงาของเอ็งจะลุกขึ้นถามว่าจะไปทางไหน อย่าตอบด้วยปาก', goal: { k: 'level', n: 40 }, text: 'ถึงเลเวล 40 แล้วเลือกสายอาชีพขั้นสูง', gold: 3000, exp: 12000, goods: { full: 1, shard: 80 } },
  { id: 'q9', ch: 'บทที่ 4 · คืนที่จันทร์ใหญ่', name: 'ขบวนขันหมากร้อยปี', who: 'ป้าแดงชาเย็น', talk: 'สวนกล้วยฝั่งโน้น ป้าไม่ให้เด็กส่งของไปแล้วนะ มันบอกว่าเห็นเจ้าสาวยืนรอ แล้วมันก็เดินเข้าไปหา', goal: { k: 'clear', v: 'B', n: 1 }, text: 'ปิดเกต B ดงกล้วยคืนเพ็ญ', gold: 5000, exp: 30000, goods: { crystal: 24, core: 4 } },
  { id: 'q10', ch: 'บทที่ 4 · คืนที่จันทร์ใหญ่', name: 'ลานซ้อมของนายเงา', who: 'พี่ยักษ์', talk: 'อยากรู้ว่าใครในเจ็ดคนเก่งสุดใช่มั้ย ขึ้นลานมา แพ้ชนะไม่มีใครตาย มีแต่คนเสียหน้า', goal: { k: 'duel', n: 1 }, text: 'ประลองกับเพื่อนที่ลาน 1 ครั้ง', gold: 2500, exp: 14000, goods: { box: 2 } },
  { id: 'q11', ch: 'บทที่ 5 · ป่าที่ห้อยจากฟ้า', name: 'หิมพานต์กลับหัว', who: 'ลุงเข้ม', talk: 'เงยหน้าดูสิ เห็นรากไม้มั้ย นั่นแหละพื้นของมัน อย่าถามลุงว่าตกแล้วจะไปโผล่ไหน', goal: { k: 'clear', v: 'A', n: 1 }, text: 'ปิดเกต A หิมพานต์กลับหัว', gold: 12000, exp: 110000, goods: { crystal: 40, core: 6 } },
  { id: 'q12', ch: 'บทที่ 6 · บาดาลไร้แสง', name: 'ครึ่งดวงสุดท้าย', who: 'ครูหนัง', talk: 'รอยแยกบนฟ้าเป็นแค่เงาสะท้อน ตัวจริงอยู่ใต้น้ำ มันกลืนแสงไปครึ่งดวงแล้ว ถ้ามันกลืนหมด เมืองนี้จะไม่มีเงาให้ใครเป็นนายอีก', goal: { k: 'clear', v: 'S', n: 1 }, text: 'ปิดเกต S บาดาลไร้แสง', gold: 30000, exp: 300000, goods: { crystal: 80, core: 10, box: 5 } },
];

export interface TitleDef { id: string; name: string; desc: string; /** เงื่อนไข */ need: { k: 'kill' | 'clear' | 'carve' | 'level' | 'duelWin' | 'daily' | 'perfect' | 'boss' | 'army'; v?: string; n: number }; mods: Mods; /** แรงขึ้นกับศัตรูจากเกตนี้ % */ vs?: [GateId, number] }
export const TITLES: TitleDef[] = [
  { id: 't0', name: 'คนเงาไม่ขาด', desc: 'ผู้ผ่านรอยแยกได้โดยเงาไม่ขาด', need: { k: 'level', n: 1 }, mods: { exp: 3 } },
  { id: 'tE', name: 'คนล้างท่อ', desc: 'ปราบศัตรูในเกต E 150 ตัว', need: { k: 'kill', v: 'E', n: 150 }, mods: { move: 2 }, vs: ['E', 15] },
  { id: 'tD', name: 'นายตรวจตั๋ว', desc: 'ปราบศัตรูในเกต D 200 ตัว', need: { k: 'kill', v: 'D', n: 200 }, mods: { cdr: 3 }, vs: ['D', 15] },
  { id: 'tC', name: 'โฟร์แมนเงา', desc: 'ปราบศัตรูในเกต C 250 ตัว', need: { k: 'kill', v: 'C', n: 250 }, mods: { stagger: 8 }, vs: ['C', 15] },
  { id: 'tB', name: 'แขกไม่ได้รับเชิญ', desc: 'ปราบศัตรูในเกต B 300 ตัว', need: { k: 'kill', v: 'B', n: 300 }, mods: { steal: 1 }, vs: ['B', 15] },
  { id: 'tA', name: 'ผู้เดินบนฟ้า', desc: 'ปราบศัตรูในเกต A 350 ตัว', need: { k: 'kill', v: 'A', n: 350 }, mods: { crit: 4 }, vs: ['A', 15] },
  { id: 'tS', name: 'ผู้จุดไฟบาดาล', desc: 'ปราบศัตรูในเกต S 400 ตัว', need: { k: 'kill', v: 'S', n: 400 }, mods: { boss: 6 }, vs: ['S', 15] },
  { id: 'tboss', name: 'นักล่าเจ้าเกต', desc: 'ล้มบอส 25 ตัว', need: { k: 'boss', n: 25 }, mods: { boss: 8 } },
  { id: 'tcarve', name: 'มือฉลุ', desc: 'ฉลุเงาสำเร็จ 60 ตน', need: { k: 'carve', n: 60 }, mods: { carve: 6 } },
  { id: 'tarmy', name: 'นายคณะเงา', desc: 'มีแม่ทัพเงา 3 ตนในคณะ', need: { k: 'army', n: 3 }, mods: { might: 12 } },
  { id: 'tdaily', name: 'คนไม่ขาดซ้อม', desc: 'ทำภารกิจฝึกครบ 7 วัน', need: { k: 'daily', n: 7 }, mods: { hpP: 4, atkP: 3 } },
  { id: 'tdodge', name: 'เฉียดคมดาบ', desc: 'หลบสมบูรณ์แบบ 100 ครั้ง', need: { k: 'perfect', n: 100 }, mods: { critDmg: 14 } },
  { id: 'tduel', name: 'เจ้าลาน', desc: 'ชนะประลอง 15 ครั้ง', need: { k: 'duelWin', n: 15 }, mods: { aspd: 4 } },
  { id: 'tcap', name: 'จอมเงา', desc: 'ถึงเลเวล 100', need: { k: 'level', n: 100 }, mods: { atkP: 5, hpP: 5, might: 10 } },
];

/** ตราชั้นนักล่า ตามเกตสูงสุดที่ปิดได้ */
export function hunterRank(clears: Partial<Record<GateId, number>>): string {
  for (const g of ['S', 'A', 'B', 'C', 'D', 'E'] as GateId[]) if ((clears[g] ?? 0) > 0) return g;
  return 'F';
}
