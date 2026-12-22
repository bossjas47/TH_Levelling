/** เกตทั้ง 6 ชั้น */
import type { GateId } from './mobs.ts';

export interface GateDef {
  id: GateId; name: string; sub: string; mood: string; kit: string; lv: [number, number];
  /** [ชนิด, น้ำหนัก] */ mobs: [string, number][]; elites: string[]; boss: string;
  rooms: [number, number]; color: string; accent: string;
  /** ตำแหน่งในเมือง (x, y เหนือ) */ at: [number, number]; yaw: number; place: string;
  intro: string; /** กลไกที่ต้องใช้กองเงา */ seal: { name: string; hint: string };
}
export const GATES: Record<GateId, GateDef> = {
  E: { id: 'E', name: 'ตลาดหลังฝน', sub: 'ตลาดนัดกลางคืนที่จมลงท่อ', mood: 'E', kit: 'kit_E', lv: [1, 12], mobs: [['slime', 4], ['soidog', 4], ['ratman', 4]], elites: ['ratman'], boss: 'monitor', rooms: [4, 5], color: '#9dff8a', accent: '#ff7d33', at: [62, -16], yaw: 0, place: 'ปากซอยเยาวราช',
    intro: 'ฝนตกเจ็ดวัน ตลาดทั้งแถวจมหายลงท่อระบายน้ำ แต่ไฟแผงลอยยังติดอยู่ข้างล่าง', seal: { name: 'วาล์วน้ำ', hint: 'เกล็ดมันแข็งขึ้น! ส่งเงาไปเหยียบวาล์วให้ครบทุกจุด' } },
  D: { id: 'D', name: 'สถานีเที่ยวสุดท้าย', sub: 'ชานชาลาใต้ดินที่ไม่มีทางออก', mood: 'D', kit: 'kit_D', lv: [10, 24], mobs: [['commuter', 6], ['lampbat', 4]], elites: ['railguard'], boss: 'stationmaster', rooms: [4, 6], color: '#ffc14a', accent: '#dff4ff', at: [105, -45], yaw: -1.57, place: 'ลานรางรถไฟร้าง',
    intro: 'ป้ายบอกว่ารถเที่ยวสุดท้ายจะมาในอีกหนึ่งนาที ป้ายบอกแบบนี้มาสามปีแล้ว', seal: { name: 'คันโยกราง', hint: 'เวลาหยุดเดินรอบตัวมัน! ให้เงาดึงคันโยกพร้อมกัน' } },
  C: { id: 'C', name: 'เหมืองใต้ตึกระฟ้า', sub: 'ฐานรากที่ขุดลึกเกินไป', mood: 'C', kit: 'kit_C', lv: [20, 38], mobs: [['scorpion', 5], ['digger', 4]], elites: ['golem'], boss: 'pilecolossus', rooms: [5, 6], color: '#c77dff', accent: '#ff9a4a', at: [84, -128], yaw: 0.4, place: 'ใต้ตึกแหว่ง',
    intro: 'ตึกหยุดสร้างที่ชั้นเก้าสิบ เพราะเสาเข็มต้นสุดท้ายไปโดนบางอย่างที่ตอกกลับ', seal: { name: 'แกนผลึก', hint: 'เตาในอกมันปิดตาย! ส่งเงาไปทุบแกนผลึกทุกแท่ง' } },
  B: { id: 'B', name: 'ดงกล้วยคืนเพ็ญ', sub: 'สวนร้างน้ำท่วมใต้จันทร์ยักษ์', mood: 'B', kit: 'kit_B', lv: [35, 54], mobs: [['krasue', 5], ['kongkoi', 5]], elites: ['tigerman'], boss: 'leafbride', rooms: [5, 6], color: '#ff4a62', accent: '#9ff2ff', at: [-160, 4], yaw: 1.57, place: 'สวนกล้วยฝั่งธน',
    intro: 'คืนไหนพระจันทร์ใหญ่ผิดปกติ ชาวสวนจะไม่นับจำนวนต้นกล้วย เพราะมันไม่เคยเท่าเดิม', seal: { name: 'ขันหมาก', hint: 'นางหลบเข้ากอกล้วย! ให้เงายกขันหมากครบทุกใบ' } },
  A: { id: 'A', name: 'หิมพานต์กลับหัว', sub: 'ป่าในตำนานที่ห้อยลงมาจากฟ้า', mood: 'A', kit: 'kit_A', lv: [50, 74], mobs: [['nilhorse', 7]], elites: ['kinnari', 'kalalem'], boss: 'stormtrunk', rooms: [5, 7], color: '#ffd86b', accent: '#a98bff', at: [178, -44], yaw: -1.57, place: 'สวนลอยฟ้าริมบึง',
    intro: 'รอยแยกพาป่าหิมพานต์ลงมาทั้งป่า แต่ลืมกลับด้านให้ รากไม้จึงชี้ฟ้าและดาวอยู่ใต้เท้า', seal: { name: 'รังพายุ', hint: 'พายุหมุนล้อมตัวมัน! ส่งเงาไปตัดรังพายุทุกรัง' } },
  S: { id: 'S', name: 'บาดาลไร้แสง', sub: 'นครจมใต้แม่น้ำ', mood: 'S', kit: 'kit_S', lv: [70, 100], mobs: [['haera', 6]], elites: ['tidelancer', 'pret'], boss: 'crocolord', rooms: [6, 7], color: '#ff5a3c', accent: '#58d0ff', at: [-59.5, 107], yaw: 0.99, place: 'ท่าน้ำใต้สะพานขึง',
    intro: 'ใต้แม่น้ำมีอีกนครหนึ่ง แสงดวงเดียวของที่นั่นถูกกลืนไปครึ่งดวง อีกครึ่งกำลังหรี่ลง', seal: { name: 'โซ่สมอ', hint: 'มันกลืนแสงจนอมตะ! ให้เงาดึงโซ่สมอพร้อมกันทุกเส้น' } },
};
export const GATE_IDS: GateId[] = ['E', 'D', 'C', 'B', 'A', 'S'];

/** ระดับความลึก = เลเวลมอน  ผู้เล่นเลือกได้ในช่วงของเกต */
export function gateLevels(g: GateDef): number[] {
  const n = 4, o: number[] = [];
  for (let i = 0; i <= n; i++) o.push(Math.round(g.lv[0] + ((g.lv[1] - g.lv[0]) * i) / n));
  return o;
}
/** ตัวเสริมของตัวเก่ง */
export const AFFIXES = {
  swift: { name: 'ว่องไว', desc: 'เคลื่อนที่และโจมตีเร็วขึ้น', color: '#7fe8ff' },
  iron: { name: 'หนังเหล็ก', desc: 'รับความเสียหายน้อยลง เสียหลักยาก', color: '#c9ced8' },
  leech: { name: 'กระหาย', desc: 'ฟื้นเลือดเมื่อตีโดน', color: '#ff6a7a' },
  burst: { name: 'อัดแน่น', desc: 'ระเบิดเมื่อล้ม ถอยออกมา', color: '#ffb13a' },
} as const;
export type Affix = keyof typeof AFFIXES;
