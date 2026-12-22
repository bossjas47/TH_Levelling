/** มอนสเตอร์ บอส และค่ารบ  hp = กี่เท่าของพลังโจมตีผู้เล่นทั่วไป ณ เลเวลนั้น  atk = สัดส่วนเลือดผู้เล่นทั่วไปที่โดนต่อครั้ง */
import raw from './meta.json' with { type: 'json' };

export type AtkShape = 'arc' | 'line' | 'circle' | 'slam' | 'aoe' | 'projectile' | 'charge' | 'leap' | 'sweep' | 'summon' | 'buff';
export interface AtkMeta {
  dur: number; hit: number[]; shape: AtkShape;
  range?: number; arc?: number; width?: number; fwd?: number; radius?: number; count?: number; delay?: number; speed?: number; spread?: number; time?: number; lunge?: number; air?: [number, number];
}
/** ท่าทุบ: ระยะไปข้างหน้ากับรัศมี (ใช้กฎเดียวกันทั้งตรวจโดนและลายเตือน) */
export const slamOf = (m: AtkMeta) => ({ fwd: m.fwd ?? m.range ?? 2, r: m.radius ?? (m.fwd !== undefined ? m.range : undefined) ?? 2.4 });
export interface MobMeta { height: number; radius: number; eye: number; walkSpeed: number; hover?: number; attacks: Record<string, AtkMeta> }
export const MOB_META = raw.mobs as unknown as Record<string, MobMeta>;
export interface ActMeta { hits: number[]; move?: [number, number, number]; cancel: number; dur: number }
export const PLAYER_META = raw.players as unknown as Record<string, { trail: { R?: [number, number]; L?: [number, number] }; act: Record<string, ActMeta> }>;
export interface PieceMeta { r?: number; box?: [number, number]; h?: number; breakable?: boolean; light?: { color: string; z: number; range: number } }
export const PIECE_META = raw.pieces as unknown as Record<string, Record<string, PieceMeta>>;

export type GateId = 'E' | 'D' | 'C' | 'B' | 'A' | 'S';
export type Role = 'melee' | 'tank' | 'ranged' | 'support' | 'flyer' | 'boss';
export interface MobDef {
  id: string; name: string; gate: GateId; tier: 0 | 1 | 2; role: Role;
  hp: number; atk: number; /** ความเร็วไล่ ม./วิ */ speed: number; /** ทนแรงเสียหลัก */ poise: number;
  /** พักระหว่างท่า วินาที */ cd: [number, number]; exp: number;
  /** ชั้นเงาเมื่อฉลุได้ 0..4 */ grade: number;
  glow: string; lore: string;
  /** ตัวคูณความแรงแต่ละท่า */ mul?: Record<string, number>;
  /** น้ำหนักการเลือกท่า */ bias?: Record<string, number>;
}
const d = (id: string, name: string, gate: GateId, tier: 0 | 1 | 2, role: Role, hp: number, atk: number, speed: number, poise: number, cd: [number, number], exp: number, grade: number, glow: string, lore: string, o: Partial<MobDef> = {}): MobDef =>
  ({ id, name, gate, tier, role, hp, atk, speed, poise, cd, exp, grade, glow, lore, ...o });

export const MOBS: Record<string, MobDef> = Object.fromEntries([
  d('slime', 'เมือกท่อ', 'E', 0, 'melee', 4.6, 0.05, 2.6, 14, [1.6, 2.8], 1, 0, '#c8ff6a', 'น้ำมันเก่าจากตลาดนัดที่จมลงท่อ กลืนทุกอย่างที่คนทิ้งไว้ แล้วเริ่มหิว'),
  d('soidog', 'หมาหลังอานไร้เงา', 'E', 0, 'melee', 3.4, 0.055, 6.2, 10, [1.4, 2.4], 1, 0, '#ff7d33', 'หมาประจำซอยที่วิ่งตามเจ้าของเข้าไปในรอยแยก ออกมาโดยไม่มีเงาของตัวเอง'),
  d('ratman', 'โจรท่อ', 'E', 0, 'melee', 4.4, 0.06, 4.4, 13, [1.3, 2.3], 1.1, 1, '#c8ff6a', 'ขโมยฝาท่อไปทำอาวุธ และเก็บเสื้อกันฝนของคนที่หายไป'),
  d('monitor', 'พญาตะกวดท่อ', 'E', 2, 'boss', 175, 0.15, 5.0, 130, [0.7, 1.5], 22, 4, '#c8ff6a', 'มันกินตลาดทั้งแถวเข้าไป แล้วแบกซากแผงลอยไว้บนหลังเหมือนมงกุฎ', { mul: { bite: 1.1, claw: 1, tailspin: 1.1, charge: 1.35, spit: 0.7 }, bias: { roar: 0 } }),

  d('commuter', 'ผู้โดยสารตกค้าง', 'D', 0, 'melee', 5.2, 0.065, 3.8, 16, [1.5, 2.6], 1.1, 1, '#ffc14a', 'รอรถไฟเที่ยวสุดท้ายมานานจนเหลือแต่กระดูก แต่ยังยืนโหนราวอย่างมีมารยาท'),
  d('lampbat', 'ค้างคาวโคมราง', 'D', 0, 'flyer', 3.6, 0.055, 5.4, 9, [1.6, 2.8], 1, 1, '#ffc14a', 'กลืนตะเกียงของพนักงานเดินรางเข้าไป จนไฟไม่ยอมดับ'),
  d('railguard', 'อัศวินราง', 'D', 1, 'tank', 20, 0.12, 3.4, 60, [1.6, 2.8], 4.5, 3, '#ff5a3a', 'รางเก่า ไม้หมอน และแผงกั้นตั๋ว ประกอบตัวเองขึ้นมาเฝ้าชานชาลาที่ไม่มีใครใช้'),
  d('stationmaster', 'นายสถานีสิบสามนาฬิกา', 'D', 2, 'boss', 190, 0.16, 4.6, 150, [0.6, 1.4], 22, 4, '#ffc14a', 'หยุดเวลาไว้ที่นาทีสุดท้ายก่อนรถไฟเที่ยวนั้นออก และไม่ยอมให้ใครไปต่อ', { mul: { cut: 0.9, cross: 0.9, sweep: 1.1, whistle: 1.3, dash: 1, stopwatch: 1.3 } }),

  d('golem', 'โกเลมเสาปูน', 'C', 1, 'tank', 17, 0.115, 2.6, 60, [1.8, 3.0], 3.6, 2, '#c77dff', 'เสาเข็มที่ตอกลงไปโดนผลึก ผลึกจึงตอกกลับขึ้นมา'),
  d('scorpion', 'แมงป่องผลึก', 'C', 0, 'melee', 6.0, 0.07, 3.8, 20, [1.5, 2.6], 1.2, 1, '#c77dff', 'ผลึกงอกทับเปลือกทีละชั้น จนมันหนักเกินกว่าจะตาย'),
  d('digger', 'คนขุดไร้หน้า', 'C', 0, 'support', 4.8, 0.06, 3.0, 13, [1.8, 3.0], 1.2, 1, '#c77dff', 'ยังตอกบัตรเข้างานทุกคืน ทั้งที่เหมืองปิดไปแล้ว'),
  d('pilecolossus', 'ยักษ์เสาเข็ม', 'C', 2, 'boss', 225, 0.19, 3.2, 190, [0.9, 1.8], 23, 4, '#c77dff', 'ปั้นจั่นตอกเสาเข็มที่ลุกขึ้นยืน มันยังทำงานเดิม แค่เปลี่ยนสิ่งที่ตอก', { mul: { pound: 1.1, doublepound: 1.35, bucket: 0.95, stomp: 1.05, rain: 0.8, drill: 1.2 } }),

  d('krasue', 'กระสือโคม', 'B', 0, 'flyer', 4.4, 0.07, 4.6, 12, [1.6, 2.8], 1.1, 1, '#ff4a62', 'เธอไม่ได้หิว แค่ตามหาบ้านที่เคยจุดโคมไว้รอ'),
  d('kongkoi', 'กองกอยตีนเดียว', 'B', 0, 'melee', 5.6, 0.075, 4.2, 18, [1.4, 2.4], 1.1, 1, '#9ff2ff', 'ได้ยินเสียงกระโดดทีละก้าวกลางดง แปลว่ามันได้ยินเราก่อนแล้ว'),
  d('tigerman', 'เสือสมิง', 'B', 1, 'melee', 21, 0.13, 6.4, 50, [1.0, 2.0], 4.6, 3, '#ff4a62', 'คนที่กลายเป็นเสือไม่ยากเท่าเสือที่จำได้ว่าเคยเป็นคน'),
  d('leafbride', 'นางใบจันทร์', 'B', 2, 'boss', 215, 0.17, 4.4, 160, [0.7, 1.5], 23, 4, '#9ff2ff', 'แต่งชุดใบตองรอขบวนขันหมากมาร้อยปี ใครเดินเข้าดงจึงถูกนับเป็นแขก', { mul: { fan: 0.95, leafstorm: 0.65, roots: 1, lullaby: 1.1, glide: 1.15 } }),

  d('kalalem', 'โคสิงห์เพลิงดำ', 'A', 1, 'tank', 19, 0.13, 5.0, 60, [1.4, 2.6], 4, 2, '#ffd86b', 'แผงคอเป็นไฟที่ไม่ให้ความอบอุ่น เดินผ่านตรงไหนเงาตรงนั้นไหม้'),
  d('kinnari', 'กินรีดาบ', 'A', 1, 'melee', 17, 0.105, 6.0, 42, [1.1, 2.1], 4.2, 3, '#ffd86b', 'องครักษ์ของป่ากลับหัว ร่ายรำครั้งเดียวก็นับศพได้สามครั้ง'),
  d('nilhorse', 'อาชานิลเกล็ด', 'A', 0, 'melee', 7.4, 0.085, 6.8, 26, [1.4, 2.4], 1.5, 2, '#a98bff', 'ฟ้าแลบที่เห็นไกล ๆ ในคืนไม่มีฝน คือเขาของมันตอนส่ายหัว'),
  d('stormtrunk', 'งวงพายุ', 'A', 2, 'boss', 235, 0.185, 5.2, 180, [0.7, 1.5], 24, 4, '#ffd86b', 'นกหัวช้างที่ขโมยพายุไปทำรัง ทั้งป่าจึงห้อยลงมาจากฟ้า', { mul: { trunk: 1.15, tusk: 1, gust: 0.8, dive: 1.3, featherrain: 0.75, thunder: 1.2 } }),

  d('tidelancer', 'ยักษ์เกล็ดทวน', 'S', 1, 'tank', 20, 0.135, 4.6, 62, [1.3, 2.4], 4.4, 3, '#58d0ff', 'ทหารยามของนครจม ยังยืนยามให้เจ้านายที่กลืนแสงของพวกเขาไป'),
  d('haera', 'เหราเกราะ', 'S', 0, 'melee', 8.4, 0.09, 4.6, 34, [1.5, 2.6], 1.6, 2, '#58d0ff', 'ครึ่งนาคครึ่งจระเข้ ไม่มีฝ่ายไหนรับเป็นญาติ มันจึงกัดทั้งสองฝ่าย'),
  d('pret', 'เปรตเสียดฟ้า', 'S', 1, 'melee', 24, 0.14, 3.2, 70, [1.6, 2.8], 5, 3, '#ff5a3c', 'ปากเท่ารูเข็ม แต่เสียงหวีดของมันดังพอจะปลุกทั้งบาดาล'),
  d('crocolord', 'ท้าวกุมภีล์กลืนแสง', 'S', 2, 'boss', 290, 0.21, 4.6, 230, [0.6, 1.4], 28, 4, '#ff5a3c', 'กลืนลูกแก้วที่ให้แสงแก่บาดาลไปครึ่งดวง แล้วตั้งตนเป็นกษัตริย์ของความมืดที่เหลือ', { mul: { moonblade: 0.95, crosscut: 0.85, palm: 1.15, crescent: 0.75, eclipse: 1.2, devour: 0.9, skyfall: 1.4 } }),
].map((m) => [m.id, m]));

/** ลำดับคงที่ไว้ส่งเป็นเลขในโปรโตคอล */
export const MOB_IDS = Object.keys(MOBS);
export const mobIndex = new Map(MOB_IDS.map((k, i) => [k, i]));

/** ชื่อท่าไว้ขึ้นเตือนของบอส */
export const MOVE_NAMES: Record<string, string> = {
  bite: 'งับ', claw: 'กรงเล็บ', tailspin: 'หางกวาดรอบ', charge: 'ไถลชน', spit: 'พ่นพิษ', roar: 'คำราม',
  cut: 'เข็มสั้น', cross: 'ฟันไขว้', sweep: 'เข็มยาวกวาดพื้น', whistle: 'รถไฟผีเข้าชานชาลา', dash: 'พุ่งตามราง', stopwatch: 'หยุดเวลา',
  pound: 'ตอกเสาเข็ม', doublepound: 'ตอกสุดแรง', bucket: 'บุ้งกี๋กวาด', stomp: 'กระทืบ', rain: 'ผลึกร่วง', drill: 'สว่านทะลวง',
  fan: 'พัดใบมีด', leafstorm: 'พายุใบตอง', roots: 'รากโอบ', lullaby: 'เพลงกล่อม', bloom: 'แตกหน่อ', glide: 'ลอยเฉือน',
  trunk: 'งวงฟาด', tusk: 'งาเสย', gust: 'ลมกระพือ', dive: 'โฉบดิ่ง', featherrain: 'ขนนกโปรย', thunder: 'ฟ้าคำรน',
  moonblade: 'ดาบเสี้ยวจันทร์', crosscut: 'ดาบไขว้', palm: 'ฝ่ามือบาดาล', crescent: 'คลื่นเสี้ยว', eclipse: 'กลืนแสง', devour: 'ดูดเงา', skyfall: 'ถล่มฟ้า',
};
