/** อารมณ์แสงของแต่ละฉาก: กลางคืนเป็นหลัก แสงหลักสีเดียว ที่เหลือจมลงเกือบดำ แต่ตัวละครมีขอบแสงเสมอเพื่อให้อ่านออก */
import * as THREE from 'three';
import { toonShared } from './toon.ts';

export interface Mood {
  /** แสงหลัก */ key: number; keyI: number;
  /** แสงโดยรอบ ฟ้า/พื้น */ sky: number; ground: number; amb: number;
  /** สีเงาชั้นกลาง / ชั้นลึก (คูณกับแสงหลัก) */ shadeA: number; shadeB: number;
  /** ขอบแสงด้านหลัง */ rim: number; rimI: number;
  fog: number; near: number; far: number;
  /** สีฟ้าบน/ล่าง */ top: number; low: number;
  /** ปรับภาพรวม: ยกเงา / ดันไฮไลต์ */ lift: number; gain: number; sat: number; bloom: number;
}

const m = (o: Partial<Mood>): Mood => ({
  key: 0xbfd0ff, keyI: 4.0, sky: 0x5a6aa8, ground: 0x2a2038, amb: 0.74, shadeA: 0x6a6496, shadeB: 0x1c1834,
  rim: 0x8fb0ff, rimI: 1.0, fog: 0x0b0d1c, near: 18, far: 95, top: 0x05060f, low: 0x161a34, lift: 0x04040c, gain: 0xffffff, sat: 1.05, bloom: 0.8, ...o,
});

export const MOODS: Record<string, Mood> = {
  /** ห้องแต่งตัว / ดูโมเดล */
  studio: m({ key: 0xffe9d2, keyI: 4.4, sky: 0x8a94c8, ground: 0x3a2c44, amb: 1.08, shadeA: 0x77689a, shadeB: 0x2a2240, rim: 0xa9b8ff, fog: 0x14131f, near: 30, far: 200, top: 0x100e1a, low: 0x24203a }),
  /** กรุงเทพหลังรอยแยกฟ้า: พลบค่ำถาวร แสงจันทร์เย็นกับไฟถนนอุ่น */
  hub: m({ key: 0xc6d2ff, keyI: 3.5, sky: 0x5668b4, ground: 0x4a2c30, amb: 1.01, shadeA: 0x68609c, shadeB: 0x201b3c, rim: 0xffb478, rimI: 0.9, fog: 0x141631, near: 55, far: 330, top: 0x070817, low: 0x3a2a52, lift: 0x05050f, bloom: 0.9 }),
  /** E ตลาดหลังฝน: เขียวท่อ + ไฟเตือนแดง */
  E: m({ key: 0x9fe8c0, keyI: 3.9, sky: 0x2f6a5c, ground: 0x2a1a20, amb: 0.74, shadeA: 0x4d7a78, shadeB: 0x10201f, rim: 0xff7a4a, rimI: 0.9, fog: 0x07110f, near: 12, far: 62, top: 0x030706, low: 0x0c1f1a, lift: 0x020605 }),
  /** D สถานีเที่ยวสุดท้าย: ฟลูออเรสเซนต์ซีด + อำพัน */
  D: m({ key: 0xd6ecff, keyI: 4.0, sky: 0x46607c, ground: 0x241c1a, amb: 0.68, shadeA: 0x5c6c8c, shadeB: 0x131724, rim: 0xffc062, rimI: 0.9, fog: 0x080b11, near: 14, far: 70, top: 0x030406, low: 0x10151e, lift: 0x030409, sat: 0.92 }),
  /** C เหมืองใต้ตึกระฟ้า: ม่วงผลึก + ประกายส้ม */
  C: m({ key: 0xd2a8ff, keyI: 3.9, sky: 0x5a3a90, ground: 0x3a1c14, amb: 0.74, shadeA: 0x6a4c92, shadeB: 0x1a1030, rim: 0xff9a4a, rimI: 1.0, fog: 0x0c0716, near: 12, far: 64, top: 0x050309, low: 0x1c1030, lift: 0x05030a }),
  /** B ดงกล้วยคืนเพ็ญ: จันทร์เขียวน้ำเงิน + แดงเลือดนก */
  B: m({ key: 0xa6e6ff, keyI: 4.0, sky: 0x2c5c8c, ground: 0x14281c, amb: 0.81, shadeA: 0x4a78a0, shadeB: 0x0e1a2e, rim: 0xff4a62, rimI: 0.95, fog: 0x061019, near: 14, far: 78, top: 0x02060d, low: 0x0e2a3a, lift: 0x02050a }),
  /** A หิมพานต์กลับหัว: ทองเย็น + ม่วงกลางคืน */
  A: m({ key: 0xffdf9e, keyI: 4.0, sky: 0x5a3f9c, ground: 0x2c1838, amb: 0.81, shadeA: 0x7d5a98, shadeB: 0x1e1238, rim: 0x9a7cff, rimI: 1.1, fog: 0x120a24, near: 22, far: 130, top: 0x07041a, low: 0x3c1f58, lift: 0x06030e }),
  /** S บาดาลไร้แสง: ดำน้ำเงิน + แดงหรี่จากลูกแก้วบาดาล */
  S: m({ key: 0xff9a84, keyI: 3.7, sky: 0x203c7c, ground: 0x2a0c14, amb: 0.68, shadeA: 0x6c4470, shadeB: 0x120c26, rim: 0x57b8ff, rimI: 1.15, fog: 0x070512, near: 16, far: 95, top: 0x020208, low: 0x2a0c1c, lift: 0x040208 }),
  /** ลานประลอง */
  duel: m({ key: 0xffe2b8, keyI: 4.2, sky: 0x4a5aa8, ground: 0x40201c, amb: 0.81, shadeA: 0x6e5c94, shadeB: 0x1d1734, rim: 0xff9f5a, rimI: 1.0, fog: 0x100d20, near: 26, far: 150, top: 0x07061a, low: 0x3a2036 }),
};

export interface MoodLights { key: THREE.DirectionalLight; hemi: THREE.HemisphereLight }

export function makeLights(scene: THREE.Scene): MoodLights {
  const key = new THREE.DirectionalLight(0xffffff, 2);
  key.position.set(-1.6, 2.6, 2.2);
  const hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
  scene.add(key, key.target, hemi);
  return { key, hemi };
}

export function applyMood(name: string, L: MoodLights, scene?: THREE.Scene) {
  const o = MOODS[name] ?? MOODS.hub!;
  L.key.color.setHex(o.key);
  L.key.intensity = o.keyI;
  L.hemi.color.setHex(o.sky);
  L.hemi.groundColor.setHex(o.ground);
  L.hemi.intensity = o.amb * 2;
  toonShared.uShadeA.value.setHex(o.shadeA);
  toonShared.uShadeB.value.setHex(o.shadeB);
  toonShared.uRim.value.setHex(o.rim).multiplyScalar(o.rimI);
  if (scene) {
    scene.background = new THREE.Color(o.fog);
    scene.fog = new THREE.Fog(o.fog, o.near, o.far);
  }
  return o;
}
