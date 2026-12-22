/** 7 อาชีพ: ตัวเลขการรบทั้งหมด  จังหวะโดนและระยะพุ่งมาจากท่าทางจริง (meta.json) */
import type { Mods, Perk, StatKey } from './stats.ts';
import type { Shape } from '../shapes.ts';

export const CLASS_IDS = ['assassin', 'boxer', 'guardian', 'glaive', 'ranger', 'mystic', 'healer'] as const;
export type ClassId = (typeof CLASS_IDS)[number];
export const SKILL_SLOTS = ['s1', 's2', 's3', 's4', 'ult'] as const;
export type SkillSlot = (typeof SKILL_SLOTS)[number];
export type ComboSlot = 'a1' | 'a2' | 'a3' | 'a4';
export type ActSlot = ComboSlot | SkillSlot;

/** การโดนหนึ่งจังหวะ  m = ตัวคูณพลังโจมตี  st = แรงเสียหลัก  kb = ผลัก (ม.)  up = ลอย */
export interface Hit { s: Shape; m: number; st: number; kb?: number; up?: boolean; pull?: boolean }

export type BuffId = 'veil' | 'stance' | 'guard' | 'fort' | 'rage' | 'shield' | 'regen' | 'haste' | 'domain' | 'edge' | 'focus' | 'barrier';
export type DebuffId = 'bleed' | 'burn' | 'slow' | 'root' | 'stun' | 'mark';
export type Extra =
  | { k: 'buff'; id: BuffId; sec: number; v: number; who?: 'self' | 'team'; r?: number }
  | { k: 'debuff'; id: DebuffId; sec: number; v: number }
  | { k: 'zone'; id: 'fire' | 'arrows' | 'trap' | 'mend' | 'wall'; r: number; sec: number; every: number; m?: number; heal?: number; slow?: number; at: 'self' | 'point' }
  | { k: 'heal'; m: number; r: number }
  | { k: 'taunt'; r: number; sec: number }
  | { k: 'revive'; r: number; hp: number }
  | { k: 'cleanse'; r: number }
  | { k: 'chain'; n: number; r: number };

export interface SkillDef {
  name: string; desc: string; icon: string;
  mp: number; cd: number;
  /** ใช้ซ้ำกับทุกจังหวะที่เกินจำนวน */ hits: Hit[];
  ex?: Extra[];
  /** ชนิดการเล็ง: ไปข้างหน้า / จุดบนพื้น / รอบตัว */ aim: 'fwd' | 'point' | 'self';
  /** สีเอฟเฟกต์พิเศษ (ไม่ใส่ = สีประจำตัว) */ tint?: string;
  /** อยู่ยงคงกระพันช่วงที่ตัวพุ่ง */ iv?: 1;
  /** เดินได้ขณะใช้ */ walk?: 1;
}
export interface PathDef { id: string; name: string; desc: string; mods: Mods; perks?: Perk[]; up: Partial<Record<SkillSlot, { m?: number; cd?: number; r?: number; ex?: Extra[]; note: string }>> }
export interface ClassDef {
  id: ClassId; name: string; role: string; weapon: string; blurb: string; hard: 1 | 2 | 3;
  main: StatKey[]; suggest: Partial<Record<StatKey, number>>;
  /** ระยะล็อกเป้าอัตโนมัติ */ seek: number; ranged?: boolean;
  combo: Record<ComboSlot, Hit[]>; skills: Record<SkillSlot, SkillDef>; paths: [PathDef, PathDef];
}

const arc = (r: number, a: number): Shape => ({ k: 'arc', r, a });
const line = (r: number, w: number): Shape => ({ k: 'line', r, w });
const ring = (r: number, fwd = 0): Shape => ({ k: 'circle', r, fwd });
const point = (r: number, reach: number): Shape => ({ k: 'point', r, reach });
const proj = (r: number, speed: number, range: number, o: { n?: number; spread?: number; pierce?: number } = {}): Shape => ({ k: 'proj', r, speed, range, ...o });
const h = (s: Shape, m: number, st: number, o: Partial<Hit> = {}): Hit => ({ s, m, st, ...o });

export const CLASSES: Record<ClassId, ClassDef> = {
  assassin: {
    id: 'assassin', name: 'เสือย่อง', role: 'นักฆ่า', weapon: 'มีดคู่เขี้ยวเสือ', hard: 2, main: ['agi', 'str'], suggest: { agi: 3, str: 1, sen: 1 }, seek: 6.5,
    blurb: 'เข้าไวออกไว ฟันรัวแล้วหายเข้าเงา เลือดบางแต่คริติคอลแรงที่สุด',
    combo: { a1: [h(arc(2.7, 150), 0.9, 8)], a2: [h(arc(2.7, 150), 0.95, 8)], a3: [h(arc(2.9, 160), 0.7, 7)], a4: [h(ring(2.9), 0.6, 8), h(ring(2.9), 0.6, 8), h(ring(3.1, 0.6), 1.4, 16, { kb: 0.8 })] },
    skills: {
      s1: { name: 'พุ่งเงา', desc: 'พุ่งทะลุ 7 เมตร ฟันทุกตัวในทาง อยู่ยงคงกระพันขณะพุ่ง', icon: 'dash', mp: 14, cd: 6, aim: 'fwd', iv: 1, hits: [h(ring(2.1), 1.05, 10)] },
      s2: { name: 'พัดเขี้ยว', desc: 'ซัดมีดเงา 7 เล่มเป็นพัด ทำให้เลือดไหล 5 วินาที', icon: 'fan', mp: 18, cd: 8, aim: 'fwd', hits: [h(proj(0.45, 26, 12, { n: 7, spread: 62, pierce: 1 }), 0.62, 5)], ex: [{ k: 'debuff', id: 'bleed', sec: 5, v: 0.22 }] },
      s3: { name: 'หายเงา', desc: 'กลืนไปกับเงา 3 วินาที ศัตรูมองไม่เห็น วิ่งเร็วขึ้น ตีครั้งต่อไปคริติคอลแน่นอนและแรงขึ้น 60 %', icon: 'veil', mp: 22, cd: 16, aim: 'self', hits: [], ex: [{ k: 'buff', id: 'veil', sec: 3, v: 0.6 }] },
      s4: { name: 'ร้อยคม', desc: 'ฟันรัว 9 ครั้งใส่ทุกตัวข้างหน้า', icon: 'flurry', mp: 28, cd: 12, aim: 'fwd', hits: [h(arc(3.1, 160), 0.56, 5)] },
      ult: { name: 'เสือกินเงา', desc: 'หายวับแล้วโผล่ฟันศัตรูทุกตัวรอบ 14 เมตร ปิดท้ายด้วยรอยเขี้ยวยักษ์', icon: 'tiger', mp: 0, cd: 0, aim: 'self', hits: [...Array(6).fill(h(ring(14), 1.5, 10)), h(ring(14), 4.2, 45)] },
    },
    paths: [
      { id: 'phantom', name: 'เสือเงา', desc: 'ทุกการโจมตีมีโอกาสทิ้งร่างเงาตีซ้ำ', mods: { aspd: 8, might: 12, dodges: 1 }, up: { s1: { m: 1.35, note: 'พุ่งเงาแรงขึ้น 35 %' }, s3: { cd: 0.7, note: 'หายเงาคูลดาวน์ลด 30 %' } } },
      { id: 'fang', name: 'เสือเขี้ยว', desc: 'คริติคอลแรงขึ้น เลือดไหลทบชั้น', mods: { critDmg: 40, crit: 6 }, up: { s2: { m: 1.3, ex: [{ k: 'debuff', id: 'bleed', sec: 7, v: 0.4 }], note: 'พัดเขี้ยวเลือดไหลแรงเกือบเท่าตัว' }, s4: { m: 1.25, note: 'ร้อยคมแรงขึ้น 25 %' } } },
    ],
  },
  boxer: {
    id: 'boxer', name: 'หมัดเชือก', role: 'ไฟเตอร์', weapon: 'หมัดคาดเชือก', hard: 1, main: ['str', 'vit'], suggest: { str: 3, vit: 1, agi: 1 }, seek: 5.5,
    blurb: 'หมัด ศอก เข่า เตะ ต่อเนื่องไม่หยุด ทำศัตรูเสียหลักไวที่สุด',
    combo: { a1: [h(arc(2.2, 110), 0.7, 10)], a2: [h(arc(2.3, 110), 0.85, 12)], a3: [h(arc(2.2, 150), 0.95, 15)], a4: [h(arc(2.7, 170), 1.5, 24, { kb: 1.6 })] },
    skills: {
      s1: { name: 'เข่าลอย', desc: 'กระโดดเข่าพุ่ง 6 เมตร กระแทกศัตรูลอย', icon: 'knee', mp: 14, cd: 6, aim: 'fwd', hits: [h(ring(2.3, 0.6), 2.3, 30, { up: true, kb: 1 })] },
      s2: { name: 'ศอกกลับ', desc: 'หมุนตัวศอกหลัง กวาดรอบตัว', icon: 'elbow', mp: 16, cd: 7, aim: 'fwd', hits: [h(ring(3.1), 2.0, 34, { kb: 0.8 })] },
      s3: { name: 'ตั้งมวย', desc: '8 วินาที: รับความเสียหายลดลง 30 % พลังโจมตี +15 % และดูดเลือด 6 %', icon: 'stance', mp: 24, cd: 20, aim: 'self', hits: [], ex: [{ k: 'buff', id: 'stance', sec: 8, v: 0.3 }] },
      s4: { name: 'เตะสามชั้น', desc: 'เตะล่าง กลาง สูง ต่อเนื่อง ครั้งสุดท้ายส่งกระเด็น', icon: 'kick', mp: 26, cd: 10, aim: 'fwd', hits: [h(arc(2.7, 140), 1.0, 14), h(arc(2.7, 140), 1.15, 16), h(arc(3.0, 170), 1.9, 30, { kb: 2.2 })] },
      ult: { name: 'ถล่มร้อยหมัด', desc: 'รัวหมัดใส่ข้างหน้าจนอากาศแตก ปิดท้ายด้วยอัปเปอร์คัต', icon: 'fist', mp: 0, cd: 0, aim: 'fwd', hits: [...Array(13).fill(h(arc(4.0, 100), 0.62, 9)), h(ring(5, 1.6), 5.0, 70, { up: true, kb: 2 })] },
    },
    paths: [
      { id: 'lion', name: 'หมัดสิงห์', desc: 'แรงเสียหลักสูงขึ้นมาก หมัดมีคลื่นกระแทก', mods: { stagger: 35, atkP: 6 }, up: { s2: { m: 1.2, r: 1.35, note: 'ศอกกลับกว้างขึ้น 35 %' }, s4: { m: 1.3, note: 'เตะสามชั้นแรงขึ้น 30 %' } } },
      { id: 'iron', name: 'หมัดเหล็กไหล', desc: 'ยิ่งสู้ยิ่งทน ดูดเลือดตลอดเวลา', mods: { steal: 4, hpP: 12, guard: 6 }, up: { s3: { cd: 0.75, ex: [{ k: 'buff', id: 'stance', sec: 11, v: 0.4 }], note: 'ตั้งมวยนานขึ้น ลดความเสียหาย 40 %' }, s1: { m: 1.3, note: 'เข่าลอยแรงขึ้น 30 %' } } },
    ],
  },
  guardian: {
    id: 'guardian', name: 'ดั้งเหล็ก', role: 'แทงก์', weapon: 'โล่ดั้งกับดาบ', hard: 1, main: ['vit', 'str'], suggest: { vit: 3, str: 2 }, seek: 5.5,
    blurb: 'ยืนหน้าเพื่อน ดึงศัตรูทั้งห้อง กันได้แทบทุกอย่าง',
    combo: { a1: [h(arc(2.7, 150), 1.0, 10)], a2: [h(arc(2.4, 110), 0.85, 22, { kb: 1 })], a3: [h(line(3.2, 1.8), 1.35, 16)], a4: [h(ring(3.1), 0.8, 16), h(ring(3.3), 1.2, 20, { kb: 1.4 })] },
    skills: {
      s1: { name: 'กำแพงดั้ง', desc: 'ตั้งโล่กัน 1.2 วินาที ลดความเสียหายจากด้านหน้า 90 % ถ้ากันสำเร็จ ตีครั้งต่อไปแรงขึ้น 50 %', icon: 'block', mp: 10, cd: 5, aim: 'fwd', hits: [], ex: [{ k: 'buff', id: 'guard', sec: 1.3, v: 0.9 }] },
      s2: { name: 'พุ่งดั้ง', desc: 'ดันโล่วิ่งชน 8 เมตร กวาดศัตรูไปด้วยกัน', icon: 'charge', mp: 18, cd: 9, aim: 'fwd', hits: [h(ring(2.0, 0.8), 0.7, 18, { kb: 1.5 }), h(ring(2.0, 0.8), 0.7, 18, { kb: 1.5 }), h(ring(2.6, 1), 1.4, 34, { kb: 2.4 })] },
      s3: { name: 'ตะโกนท้า', desc: 'ศัตรูรอบ 11 เมตรหันมาหาเรา 6 วินาที ป้องกัน +40 %', icon: 'shout', mp: 20, cd: 14, aim: 'self', hits: [h(ring(5), 0.4, 20)], ex: [{ k: 'taunt', r: 11, sec: 6 }, { k: 'buff', id: 'fort', sec: 8, v: 0.4 }] },
      s4: { name: 'ตอกดั้ง', desc: 'กระโดดตอกสันโล่ลงพื้น คลื่นกระแทกรอบตัว ทำให้มึน 1 วินาที', icon: 'slam', mp: 28, cd: 13, aim: 'fwd', hits: [h(ring(5.2, 0.8), 2.7, 48, { up: true })], ex: [{ k: 'debuff', id: 'stun', sec: 1, v: 1 }] },
      ult: { name: 'กำแพงพระนคร', desc: 'ดันกำแพงเงายักษ์ออกไป 14 เมตร และคลุมบาเรียให้เพื่อนทุกคน 30 % ของเลือด', icon: 'wall', mp: 0, cd: 0, aim: 'fwd', hits: [h(line(15, 9), 7.5, 80, { kb: 5 })], ex: [{ k: 'buff', id: 'barrier', sec: 10, v: 0.3, who: 'team', r: 40 }] },
    },
    paths: [
      { id: 'bastion', name: 'กำแพงเงา', desc: 'ปกป้องทั้งทีม เงาทุกตัวทนขึ้น', mods: { hpP: 12, guard: 8, might: 15 }, up: { s3: { ex: [{ k: 'taunt', r: 14, sec: 8 }, { k: 'buff', id: 'fort', sec: 10, v: 0.6 }, { k: 'buff', id: 'barrier', sec: 8, v: 0.12, who: 'team', r: 20 }], note: 'ตะโกนท้าแจกบาเรียให้ทีม 12 %' }, s1: { cd: 0.7, note: 'กำแพงดั้งคูลดาวน์ลด 30 %' } } },
      { id: 'thorn', name: 'ดั้งหนาม', desc: 'โล่กลายเป็นอาวุธหนัก สวนกลับรุนแรง', mods: { atkP: 12, stagger: 20, boss: 8 }, up: { s2: { m: 1.45, note: 'พุ่งดั้งแรงขึ้น 45 %' }, s4: { m: 1.35, r: 1.2, note: 'ตอกดั้งแรงและกว้างขึ้น' } } },
    ],
  },
  glaive: {
    id: 'glaive', name: 'ง้าวศึก', role: 'ทลายบอส', weapon: 'ง้าวยาวสองมือ', hard: 2, main: ['str'], suggest: { str: 4, vit: 1 }, seek: 7,
    blurb: 'ช้าแต่หนักที่สุด กวาดทั้งแถวในง้าวเดียว',
    combo: { a1: [h(arc(4.0, 170), 1.25, 14)], a2: [h(arc(4.0, 170), 1.3, 14)], a3: [h(ring(4.1), 1.4, 18)], a4: [h(line(5.2, 2.6), 2.2, 32, { kb: 0.8 })] },
    skills: {
      s1: { name: 'ควงง้าวพายุ', desc: 'หมุนง้าวรอบตัวต่อเนื่อง เดินได้ขณะหมุน', icon: 'whirl', mp: 24, cd: 9, aim: 'self', walk: 1, hits: [h(ring(4.3), 0.85, 12)] },
      s2: { name: 'ผ่าดิน', desc: 'งัดปลายง้าวปล่อยคลื่นคมไปไกล 14 เมตร ทะลุทุกตัว', icon: 'wave', mp: 20, cd: 8, aim: 'fwd', hits: [h(proj(1.5, 22, 14, { pierce: 99 }), 2.6, 26)] },
      s3: { name: 'กระโจนผ่า', desc: 'กระโดดสูงพุ่ง 9 เมตร ฟาดลงพื้น', icon: 'leap', mp: 26, cd: 11, aim: 'fwd', iv: 1, hits: [h(ring(4.2, 1.6), 3.3, 46, { up: true })] },
      s4: { name: 'เลือดศึก', desc: '10 วินาที: พลังโจมตี +30 % แต่รับความเสียหายเพิ่ม 10 %', icon: 'rage', mp: 22, cd: 22, aim: 'self', hits: [h(ring(4), 0.6, 20, { kb: 1.5 })], ex: [{ k: 'buff', id: 'rage', sec: 10, v: 0.3 }] },
      ult: { name: 'เดือนผ่าเมือง', desc: 'ง้างค้างแล้วฟันเสี้ยวจันทร์ยักษ์ผ่าทุกอย่างข้างหน้า 20 เมตร', icon: 'moon', mp: 0, cd: 0, aim: 'fwd', hits: [h(line(20, 7), 12, 90, { kb: 2 })] },
    },
    paths: [
      { id: 'sky', name: 'ง้าวผ่าฟ้า', desc: 'คลื่นคมพุ่งไกลและถี่ขึ้น', mods: { cdr: 10, atkP: 5 }, up: { s2: { m: 1.35, cd: 0.7, note: 'ผ่าดินแรงขึ้น 35 % คูลดาวน์ลด 30 %' }, s3: { r: 1.25, note: 'กระโจนผ่ากว้างขึ้น' } } },
      { id: 'blood', name: 'ง้าวเลือด', desc: 'ยิ่งเสี่ยงยิ่งแรง ทำบอสเจ็บหนัก', mods: { boss: 15, critDmg: 25, steal: 2 }, up: { s4: { ex: [{ k: 'buff', id: 'rage', sec: 12, v: 0.45 }], note: 'เลือดศึกเพิ่มพลัง 45 %' }, s1: { m: 1.25, note: 'ควงง้าวพายุแรงขึ้น 25 %' } } },
    ],
  },
  ranger: {
    id: 'ranger', name: 'พรานลม', role: 'ยิงไกล', weapon: 'คันธนูเขาสลัก', hard: 2, main: ['agi', 'sen'], suggest: { agi: 3, sen: 2 }, seek: 20, ranged: true,
    blurb: 'ยิงจากหลังแถว หมายหัวตัวสำคัญ ถอยแล้วสวน',
    combo: { a1: [h(proj(0.35, 40, 24), 0.95, 7)], a2: [h(proj(0.35, 40, 24), 0.95, 7)], a3: [h(proj(0.35, 40, 24), 1.05, 8)], a4: [h(proj(0.45, 46, 28, { pierce: 3 }), 1.9, 18, { kb: 0.8 })] },
    skills: {
      s1: { name: 'ศรสามลม', desc: 'ยิงกวาด 5 ดอกพร้อมกัน', icon: 'volley', mp: 16, cd: 6, aim: 'fwd', hits: [h(proj(0.4, 38, 20, { n: 5, spread: 40, pierce: 2 }), 0.95, 9)] },
      s2: { name: 'ฝนศร', desc: 'ลูกธนูโปรยใส่วงกว้าง 5 เมตร นาน 3 วินาที ทำให้ช้าลง', icon: 'rain', mp: 26, cd: 12, aim: 'point', hits: [], ex: [{ k: 'zone', id: 'arrows', r: 5, sec: 3.2, every: 0.4, m: 0.52, slow: 0.35, at: 'point' }] },
      s3: { name: 'ถอยยิง', desc: 'ตีลังกาหลัง 5 เมตร ยิงสวน และวางกับดักเงาตรงที่เดิม', icon: 'flip', mp: 14, cd: 8, aim: 'fwd', iv: 1, hits: [h(proj(0.45, 42, 22, { pierce: 2 }), 1.6, 16)], ex: [{ k: 'zone', id: 'trap', r: 3.2, sec: 5, every: 1, m: 0.3, slow: 0.6, at: 'self' }] },
      s4: { name: 'หมายหัว', desc: 'เป้าหมายรับความเสียหายจากทุกคนเพิ่ม 20 % นาน 12 วินาที', icon: 'mark', mp: 18, cd: 15, aim: 'fwd', hits: [h(proj(0.6, 60, 30), 0.8, 10)], ex: [{ k: 'debuff', id: 'mark', sec: 12, v: 0.2 }] },
      ult: { name: 'ศรเหยี่ยวเงา', desc: 'น้าวค้างแล้วปล่อยศรยักษ์ทะลุทุกอย่างไป 36 เมตร', icon: 'hawk', mp: 0, cd: 0, aim: 'fwd', hits: [h(proj(2.4, 44, 36, { pierce: 99 }), 11, 80, { kb: 2 })] },
    },
    paths: [
      { id: 'hawk', name: 'พรานเหยี่ยว', desc: 'ยิงแม่นถึงตาย เจาะทะลุ', mods: { crit: 8, critDmg: 25, boss: 6 }, up: { s1: { m: 1.3, note: 'ศรสามลมแรงขึ้น 30 %' }, s4: { ex: [{ k: 'debuff', id: 'mark', sec: 14, v: 0.3 }], note: 'หมายหัวเพิ่มความเสียหาย 30 %' } } },
      { id: 'wild', name: 'พรานป่า', desc: 'ล่าเป็นฝูง เงาทุกตัวดุขึ้น', mods: { might: 28, slots: 1 }, up: { s2: { m: 1.3, r: 1.2, note: 'ฝนศรกว้างและแรงขึ้น' }, s3: { cd: 0.65, note: 'ถอยยิงคูลดาวน์ลด 35 %' } } },
    ],
  },
  mystic: {
    id: 'mystic', name: 'จอมยันต์', role: 'เวทวงกว้าง', weapon: 'เหล็กจารกับใบลาน', hard: 3, main: ['int'], suggest: { int: 4, sen: 1 }, seek: 18, ranged: true,
    blurb: 'เขียนหมึกกลางอากาศ ไฟ โซ่ สายฟ้า กวาดทั้งห้องในครั้งเดียว',
    combo: { a1: [h(proj(0.5, 26, 20), 0.95, 6)], a2: [h(proj(0.5, 26, 20), 0.95, 6)], a3: [h(proj(0.5, 26, 20, { n: 2, spread: 14 }), 0.7, 6)], a4: [h(proj(1.0, 22, 20, { pierce: 3 }), 1.9, 18, { kb: 0.8 })] },
    skills: {
      s1: { name: 'เพลิงหมึก', desc: 'ทุ่งไฟหมึกกว้าง 4.8 เมตร เผา 5 วินาที', icon: 'fire', mp: 24, cd: 9, aim: 'point', hits: [h(point(4.8, 14), 0.9, 12)], ex: [{ k: 'zone', id: 'fire', r: 4.8, sec: 5, every: 0.5, m: 0.5, at: 'point' }], tint: '#ff7a33' },
      s2: { name: 'โซ่อักขระ', desc: 'โซ่หมึกผุดจากพื้น ตรึงศัตรู 2.5 วินาที', icon: 'chain', mp: 22, cd: 11, aim: 'point', hits: [h(point(5, 14), 1.4, 24)], ex: [{ k: 'debuff', id: 'root', sec: 2.5, v: 1 }] },
      s3: { name: 'สายฟ้าฟาด', desc: 'ฟ้าผ่าใส่เป้าแล้วชิ่งต่อได้อีก 5 ตัว', icon: 'bolt', mp: 26, cd: 8, aim: 'fwd', hits: [h(point(2.2, 16), 2.2, 20)], ex: [{ k: 'chain', n: 5, r: 7 }], tint: '#9fd8ff' },
      s4: { name: 'ม่านหมึก', desc: 'ผลักศัตรูรอบตัวออก แล้วกางเกราะหมึก 22 % ของเลือด 6 วินาที', icon: 'curtain', mp: 26, cd: 15, aim: 'self', hits: [h(ring(4.6), 1.1, 26, { kb: 3 })], ex: [{ k: 'buff', id: 'shield', sec: 6, v: 0.22 }] },
      ult: { name: 'วงกลืนฟ้า', desc: 'วงหมึกยักษ์รัศมี 10 เมตร ดูดแล้วบดศัตรูทั้งหมดในวง', icon: 'void', mp: 0, cd: 0, aim: 'point', hits: [...Array(5).fill(h(point(10, 16), 1.5, 14, { pull: true })), h(point(10, 16), 5.5, 70)] },
    },
    paths: [
      { id: 'ember', name: 'หมึกเพลิง', desc: 'ไฟลามไม่หยุด', mods: { atkP: 10, mpP: 15 }, up: { s1: { m: 1.45, r: 1.2, note: 'เพลิงหมึกกว้างขึ้นและแรงขึ้น 45 %' }, ult: { m: 1.15, note: 'วงกลืนฟ้าแรงขึ้น 15 %' } } },
      { id: 'storm', name: 'หมึกอสนี', desc: 'สายฟ้าชิ่งไกลและถี่', mods: { cdr: 10, crit: 6 }, up: { s3: { m: 1.3, cd: 0.75, ex: [{ k: 'chain', n: 9, r: 8 }], note: 'สายฟ้าชิ่งได้ 9 ตัว คูลดาวน์ลด' }, s2: { ex: [{ k: 'debuff', id: 'root', sec: 3.5, v: 1 }], note: 'โซ่อักขระตรึงนาน 3.5 วินาที' } } },
    ],
  },
  healer: {
    id: 'healer', name: 'หมอขวัญ', role: 'รักษา', weapon: 'ไม้เท้ากระดิ่ง', hard: 2, main: ['int', 'sen'], suggest: { int: 3, vit: 1, sen: 1 }, seek: 9, ranged: true,
    blurb: 'ผูกขวัญเพื่อนไม่ให้หลุด ฟาดด้ายกระดิ่งได้ไกล ปลุกคนล้มทั้งทีม',
    combo: { a1: [h(arc(5.2, 110), 0.85, 8)], a2: [h(arc(5.2, 110), 0.85, 8)], a3: [h(line(7, 1.8), 1.05, 12)], a4: [h(ring(5), 1.4, 16, { kb: 1.2 })] },
    skills: {
      s1: { name: 'ผูกขวัญ', desc: 'รักษาตัวเองและเพื่อนในระยะ 14 เมตร และฟื้นต่อเนื่องอีก 6 วินาที', icon: 'thread', mp: 26, cd: 7, aim: 'self', hits: [], ex: [{ k: 'heal', m: 2.2, r: 14 }, { k: 'buff', id: 'regen', sec: 6, v: 0.35, who: 'team', r: 14 }] },
      s2: { name: 'วงเรียกขวัญ', desc: 'วงกว้าง 6 เมตร ฟื้นเลือดทุกวินาที 8 วินาที', icon: 'circle', mp: 32, cd: 16, aim: 'self', hits: [], ex: [{ k: 'zone', id: 'mend', r: 6, sec: 8, every: 1, heal: 0.75, at: 'self' }] },
      s3: { name: 'ด้ายรั้ง', desc: 'เหวี่ยงด้ายไป 10 เมตร กระชากศัตรูเข้ามาและทำให้ช้า', icon: 'pull', mp: 18, cd: 9, aim: 'fwd', hits: [h(line(10.5, 3.4), 1.5, 26, { pull: true })], ex: [{ k: 'debuff', id: 'slow', sec: 4, v: 0.5 }] },
      s4: { name: 'ปัดเป่า', desc: 'ล้างสถานะร้ายให้ทีม และกันความเสียหาย 15 % ของเลือด 6 วินาที', icon: 'breath', mp: 28, cd: 15, aim: 'self', hits: [], ex: [{ k: 'cleanse', r: 14 }, { k: 'buff', id: 'barrier', sec: 6, v: 0.15, who: 'team', r: 14 }] },
      ult: { name: 'รวมขวัญ', desc: 'ปลุกเพื่อนที่ล้มทุกคน ฟื้นเลือด 60 % ให้ทั้งทีม แสงกระแทกศัตรูรอบ 10 เมตร', icon: 'lotus', mp: 0, cd: 0, aim: 'self', hits: [h(ring(10), 4.5, 60, { kb: 3 })], ex: [{ k: 'revive', r: 60, hp: 0.6 }, { k: 'heal', m: 6, r: 60 }] },
    },
    paths: [
      { id: 'city', name: 'ขวัญเมือง', desc: 'รักษาแรงขึ้น วงกว้างขึ้น', mods: { heal: 30, regenMp: 3 }, up: { s2: { m: 1.3, r: 1.35, note: 'วงเรียกขวัญกว้าง 8 เมตร ฟื้นแรงขึ้น' }, s1: { cd: 0.75, note: 'ผูกขวัญคูลดาวน์ลด 25 %' } } },
      { id: 'soul', name: 'ขวัญเงา', desc: 'เงาของทั้งทีมแรงขึ้น หมอก็ตีหนักได้', mods: { might: 25, atkP: 15 }, up: { s3: { m: 1.5, note: 'ด้ายรั้งแรงขึ้น 50 %' }, s4: { ex: [{ k: 'cleanse', r: 14 }, { k: 'buff', id: 'barrier', sec: 6, v: 0.15, who: 'team', r: 14 }, { k: 'buff', id: 'edge', sec: 8, v: 0.2, who: 'team', r: 14 }], note: 'ปัดเป่าเพิ่มพลังโจมตีให้ทีม 20 %' } } },
    ],
  },
};

/** สกิลติดตัว (ทุกอาชีพเหมือนกัน) 10 ระดับ */
export const PASSIVES: { id: string; name: string; icon: string; per: Mods; desc: string }[] = [
  { id: 'p1', name: 'วิชาอาวุธ', icon: 'blade', per: { atkP: 2 }, desc: 'พลังโจมตี +2 % ต่อระดับ' },
  { id: 'p2', name: 'กายเหล็ก', icon: 'heart', per: { hpP: 2, defP: 1.5 }, desc: 'เลือด +2 % ป้องกัน +1.5 % ต่อระดับ' },
  { id: 'p3', name: 'ใจนิ่ง', icon: 'calm', per: { regenMp: 0.5, cdr: 0.8 }, desc: 'ฟื้นมานา +0.5 คูลดาวน์ −0.8 % ต่อระดับ' },
  { id: 'p4', name: 'วิชานายเงา', icon: 'crown', per: { might: 4 }, desc: 'พลังกองเงา +4 % ต่อระดับ' },
  { id: 'p5', name: 'มือฉลุ', icon: 'chisel', per: { carve: 1.5, loot: 2 }, desc: 'โอกาสฉลุเงา +1.5 ของดรอป +2 % ต่อระดับ' },
];
export const SKILL_MAX = 10;
/** เลเวลที่ปลดล็อกสกิล */
export const UNLOCK: Record<string, number> = { s1: 1, s2: 3, s3: 6, ult: 8, s4: 12, domain: 50 };
export const PATH_LEVEL = 40;
/** ผลของระดับสกิล */
export const skillMult = (lv: number) => 1 + 0.09 * (lv - 1);
export const skillCd = (lv: number) => 1 - 0.018 * (lv - 1);

/** ท่าพิเศษของนายเงาทุกอาชีพ: ม่านหนังใหญ่ */
export const DOMAIN = { name: 'ม่านหนังใหญ่', desc: 'กางม่านเงารัศมี 16 เมตร 14 วินาที เงาทุกตัวแรงขึ้น 60 % และก่อร่างใหม่ทันที', mp: 80, cd: 90, sec: 14, r: 16, v: 0.6 };
/** ม้วนหลบ */
export const DODGE = { dist: 4.6, time: 0.42, iframe: 0.3, recharge: 2.6, perfect: 0.18 };
