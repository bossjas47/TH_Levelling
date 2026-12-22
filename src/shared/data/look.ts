/** ตัวเลือกแต่งตัวละคร: ใช้ร่วมกันทั้งหน้าจอแต่งตัวและการตรวจค่าบนเซิร์ฟเวอร์ */
export interface Look {
  /** ทรงร่าง 0 = ไหล่กว้าง, 1 = เพรียว */ body: number;
  skin: number;
  /** ทรงตา */ eye: number;
  eyeColor: number;
  brow: number;
  mouth: number;
  /** รอยบนหน้า 0 = ไม่มี */ mark: number;
  /** หน้าม้า 0 = ไม่มี */ bang: number;
  /** ผมหลัง 0 = ไม่มี (สกินเฮด) */ back: number;
  hair: number;
  /** สีไฮไลต์ผม */ tip: number;
  /** เครื่องประดับ 0 = ไม่มี */ acc: number;
  /** สีชุดหลัก */ main: number;
  /** สีชุดรอง */ sub: number;
  /** สีแสงประจำตัว (ไม่ซ้ำกับเพื่อน) */ aura: number;
}

/** [สว่าง, เงา] */
export const SKINS: [string, string][] = [
  ['#f8dcc6', '#d79a86'], ['#f0c3a0', '#c98a72'], ['#e2ac83', '#b0765a'], ['#cd9469', '#955f45'],
  ['#b07a52', '#7c4c37'], ['#8d5d3f', '#5f3a2b'], ['#6b442f', '#452a20'], ['#cfc4d6', '#8f84a6'],
];
/** [โคน, เงา, ปลาย/ไฮไลต์แนะนำ] */
export const HAIRS: [string, string][] = [
  ['#24212e', '#16141d'], ['#3a2c2a', '#231a1a'], ['#5c3f31', '#38261f'], ['#8a5a3a', '#573724'], ['#c08a4e', '#7f5630'], ['#e3c98d', '#a58550'],
  ['#e9e6ee', '#a49fb8'], ['#8f93a8', '#565a70'], ['#7b2c3a', '#471823'], ['#c2503f', '#782c27'], ['#d77f9d', '#8c465f'], ['#5b4a92', '#352a5a'],
  ['#2f5b93', '#1a3459'], ['#2f7a72', '#194741'], ['#5a7a3a', '#334721'],
];
export const EYES = ['#5a4034', '#c98b3c', '#e0b63c', '#6fae4c', '#35a894', '#3f9ddb', '#4868d8', '#8a62d8', '#c84a5a', '#aab4c8', '#2e2a34'];
/** สีผ้า [สว่าง, เข้ม] */
export const CLOTHS: [string, string][] = [
  ['#2b2d3a', '#191a23'], ['#4a4f63', '#2c3040'], ['#8d92a3', '#5a5f72'], ['#e6e1d6', '#a59f95'], ['#7a2a33', '#46171f'], ['#b8433c', '#6f2526'],
  ['#c9772f', '#7c451c'], ['#c9a13b', '#7e6222'], ['#4f7339', '#2c4321'], ['#1f6a62', '#123d3a'], ['#2f5f9e', '#1b375f'], ['#303c7c', '#1b2249'],
  ['#5c3f8c', '#352452'], ['#8f3f78', '#532246'], ['#5d4334', '#36271f'], ['#3f4a38', '#242b20'],
];
export const CLOTH_NAMES = ['ดำหมึก', 'เทาเหล็ก', 'เทาหมอก', 'ขาวงาช้าง', 'แดงเลือดหมู', 'แดงชาด', 'ส้มอิฐ', 'ทองเก่า', 'เขียวตอง', 'เขียวหัวเป็ด', 'น้ำเงินคราม', 'น้ำเงินราตรี', 'ม่วงเม็ดมะปราง', 'บานเย็น', 'น้ำตาลไหม้', 'เขียวขี้ม้า'];
/** สีแสงประจำตัว: ไม่มีชมพูบานเย็น เพราะสงวนไว้เป็นสีเตือนท่าศัตรู */
export const AURAS: { hex: string; soft: string; name: string }[] = [
  { hex: '#ffb03a', soft: '#ffe0a0', name: 'อำพัน' },
  { hex: '#4fd8ff', soft: '#c4f3ff', name: 'ฟ้าบาดาล' },
  { hex: '#4dffa6', soft: '#c6ffe2', name: 'มรกต' },
  { hex: '#a57bff', soft: '#ded0ff', name: 'ม่วงราตรี' },
  { hex: '#d7ff4a', soft: '#f1ffc0', name: 'ตองอ่อน' },
  { hex: '#ff7a33', soft: '#ffcba8', name: 'ถ่านแดง' },
  { hex: '#5c86ff', soft: '#cbd8ff', name: 'คราม' },
  { hex: '#e8efff', soft: '#ffffff', name: 'เงินยวง' },
  { hex: '#ffe95c', soft: '#fff8c8', name: 'ทองคำเปลว' },
  { hex: '#35ffe4', soft: '#c0fff7', name: 'น้ำทะเล' },
];
export const BODY_NAMES = ['ไหล่กว้าง', 'เพรียว'];
export const EYE_NAMES = ['คมกริบ', 'เยือกเย็น', 'กลมใส', 'หางหงส์', 'ปรือ', 'ดุดัน'];
export const BROW_NAMES = ['เฉียงคม', 'ตรง', 'โก่ง', 'หนา', 'ขาดหาง'];
export const MOUTH_NAMES = ['เรียบ', 'ยิ้มมุมปาก', 'ยิ้มบาง', 'เม้ม', 'บึ้ง'];
export const MARK_NAMES = ['ไม่มี', 'แผลเป็นคิ้ว', 'ไฝใต้ตา', 'เส้นหมึกใต้ตา', 'แผลที่แก้ม', 'ลายศึก'];
export const BANG_NAMES = ['ไม่มี', 'ปัดข้าง', 'แหลมกระจาย', 'หน้าม้าตรง', 'แสกกลาง', 'เสยขึ้น', 'ปิดตาข้าง'];
export const BACK_NAMES = ['สกินเฮด', 'สั้นตั้ง', 'อันเดอร์คัต', 'วูล์ฟคัต', 'บ๊อบ', 'ยาวตรง', 'หางม้า', 'เปีย', 'มวยสูง'];
export const ACCS = ['', 'band', 'mask', 'glasses', 'earring', 'horn', 'flower'];
export const ACC_NAMES = ['ไม่มี', 'ผ้าคาดหัว', 'หน้ากากแล็กเกอร์', 'แว่น', 'ต่างหู', 'เขาเงา', 'ดอกไม้ทัดหู'];

export const DEFAULT_LOOK: Look = { body: 0, skin: 1, eye: 0, eyeColor: 1, brow: 0, mouth: 0, mark: 0, bang: 1, back: 1, hair: 0, tip: 7, acc: 0, main: 1, sub: 5, aura: 0 };

const LIMIT: Record<keyof Look, number> = {
  body: 2, skin: SKINS.length, eye: EYE_NAMES.length, eyeColor: EYES.length, brow: BROW_NAMES.length, mouth: MOUTH_NAMES.length, mark: MARK_NAMES.length,
  bang: BANG_NAMES.length, back: BACK_NAMES.length, hair: HAIRS.length, tip: HAIRS.length, acc: ACCS.length, main: CLOTHS.length, sub: CLOTHS.length, aura: AURAS.length,
};
export const LOOK_KEYS = Object.keys(LIMIT) as (keyof Look)[];

/** ตัดค่าที่ไม่ถูกต้องทิ้ง (ข้อมูลจากเครื่องผู้เล่นเชื่อถือไม่ได้) */
export function cleanLook(v: unknown): Look {
  const o = { ...DEFAULT_LOOK };
  if (v && typeof v === 'object') for (const k of LOOK_KEYS) {
    const n = (v as Record<string, unknown>)[k];
    if (typeof n === 'number' && Number.isInteger(n) && n >= 0 && n < LIMIT[k]) o[k] = n;
  }
  return o;
}

export function lookLimit(k: keyof Look) {
  return LIMIT[k];
}

export function randomLook(rnd: () => number = Math.random): Look {
  const o = { ...DEFAULT_LOOK };
  for (const k of LOOK_KEYS) o[k] = Math.floor(rnd() * LIMIT[k]);
  if (o.back === 0 && rnd() < 0.8) o.back = 1 + Math.floor(rnd() * (LIMIT.back - 1));
  if (o.skin === 7 && rnd() < 0.7) o.skin = Math.floor(rnd() * 7);
  return o;
}
