/** วาดหน้าอนิเมะลงแผ่นหน้า: 4 สีหน้าในภาพเดียว (0 ปกติ, 1 หลับตา, 2 ปลดพลัง, 3 ยิ้ม) */
import * as THREE from 'three';
import { AURAS, EYES, HAIRS, type Look, SKINS } from '../../shared/data/look.ts';

interface Eye { w: number; up: number; lo: number; tilt: number; ir: number; lash: number; flick: number; peak: number; crease: number }
const EYE: Eye[] = [
  { w: 0.104, up: 0.060, lo: 0.026, tilt: 0.020, ir: 0.050, lash: 0.021, flick: 0.030, peak: 0.12, crease: 0.024 },   // คมกริบ
  { w: 0.106, up: 0.046, lo: 0.026, tilt: 0.010, ir: 0.047, lash: 0.024, flick: 0.018, peak: -0.05, crease: 0.030 },  // เยือกเย็น
  { w: 0.098, up: 0.082, lo: 0.040, tilt: 0.010, ir: 0.060, lash: 0.020, flick: 0.026, peak: 0.0, crease: 0.022 },    // กลมใส
  { w: 0.110, up: 0.062, lo: 0.024, tilt: 0.038, ir: 0.051, lash: 0.021, flick: 0.046, peak: 0.25, crease: 0.026 },   // หางหงส์
  { w: 0.102, up: 0.056, lo: 0.034, tilt: -0.012, ir: 0.053, lash: 0.026, flick: 0.014, peak: -0.15, crease: 0.034 }, // ปรือ
  { w: 0.108, up: 0.044, lo: 0.018, tilt: 0.030, ir: 0.043, lash: 0.027, flick: 0.030, peak: 0.35, crease: 0.020 },   // ดุดัน
];

function mix(a: string, b: string, t: number) {
  return `#${new THREE.Color(a).lerp(new THREE.Color(b), t).getHexString()}`;
}

function eye(g: CanvasRenderingContext2D, E: Eye, s: 1 | -1, look: Look, ex: number) {
  // พิกัด: จุดกำเนิดกลางตา, +x = หางตา, +y = ลง
  g.save();
  g.translate(0.5 + s * 0.242, 0.455);
  g.scale(s * 1.24, 1.24);
  const lash = '#17121c';
  const op = ex === 2 ? 0.86 : 1;
  const xi = -E.w, xo = E.w, yi = E.tilt * 0.55 + 0.010, yo = -E.tilt;
  const up = E.up * op, lo = E.lo * (ex === 2 ? 0.8 : 1);
  const px = E.w * E.peak;
  const upper = () => { g.moveTo(xi, yi); g.bezierCurveTo(xi * 0.62 + px * 0.4, yi - up * 1.32, px + E.w * 0.45, -up * 1.30 + yo * 0.2, xo, yo); };
  if (ex === 1 || ex === 3) {
    g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = lash;
    const d = ex === 1 ? 0.034 : -0.052;
    g.lineWidth = 0.017;
    g.beginPath(); g.moveTo(xi * 0.96, 0.014); g.quadraticCurveTo(0, 0.014 + d, xo * 0.98, 0.004); g.stroke();
    g.lineWidth = 0.011;
    g.beginPath(); g.moveTo(xo * 0.86, ex === 1 ? 0.016 : -0.004); g.lineTo(xo * 1.14, ex === 1 ? 0.018 : 0.012); g.stroke();
    g.restore();
    return;
  }
  // ตาขาว + เงาเปลือกตา
  g.save();
  g.beginPath(); upper(); g.bezierCurveTo(xo * 0.82, yo + lo * 1.4, xi * 0.35, yi * 0.4 + lo * 1.45, xi, yi); g.closePath();
  g.fillStyle = ex === 2 ? '#3a2f46' : '#f3eef0'; g.fill();
  g.clip();
  const c = ex === 2 ? AURAS[look.aura]!.hex : EYES[look.eyeColor]!;
  const ix = 0.006, iy = -up * 0.36, r = E.ir, ry = r * 1.18;
  const gr = g.createLinearGradient(0, iy - ry, 0, iy + ry);
  if (ex === 2) { gr.addColorStop(0, c); gr.addColorStop(0.6, AURAS[look.aura]!.soft); gr.addColorStop(1, '#ffffff'); }
  else { gr.addColorStop(0, mix(c, '#0a0610', 0.72)); gr.addColorStop(0.45, mix(c, '#0a0610', 0.25)); gr.addColorStop(1, mix(c, '#ffffff', 0.38)); }
  g.fillStyle = ex === 2 ? c : mix(c, '#0a0610', 0.82);
  g.beginPath(); g.ellipse(ix, iy, r * 1.07, ry * 1.07, 0, 0, 7); g.fill();
  g.fillStyle = gr; g.beginPath(); g.ellipse(ix, iy, r * 0.93, ry * 0.93, 0, 0, 7); g.fill();
  // รูม่านตา: รูปข้าวหลามตัดแบบลายฉลุ
  g.fillStyle = ex === 2 ? '#ffffff' : mix(c, '#060309', 0.9);
  g.beginPath(); g.moveTo(ix, iy - ry * 0.52); g.quadraticCurveTo(ix + r * 0.18, iy, ix, iy + ry * 0.52); g.quadraticCurveTo(ix - r * 0.18, iy, ix, iy - ry * 0.52); g.fill();
  if (ex !== 2) {
    g.fillStyle = 'rgba(24,14,34,.42)';
    g.beginPath(); g.moveTo(xi, yi - 0.2); g.lineTo(xo, yo - 0.2); g.lineTo(xo, yo + 0.012); g.bezierCurveTo(px + E.w * 0.45, -up * 0.80, xi * 0.62, yi - up * 0.76, xi, yi); g.fill();
    g.fillStyle = '#ffffff';
    g.beginPath(); g.ellipse(ix - s * r * 0.36, iy - ry * 0.34, r * 0.27, ry * 0.26, 0, 0, 7); g.fill();
    g.globalAlpha = 0.75; g.beginPath(); g.ellipse(ix + s * r * 0.34, iy + ry * 0.46, r * 0.15, ry * 0.13, 0, 0, 7); g.fill(); g.globalAlpha = 1;
  }
  g.restore();
  // ขนตาบน: หนาที่กลาง ปลายตวัด
  g.fillStyle = lash;
  g.beginPath(); upper();
  g.lineTo(xo + E.flick, yo - E.flick * 0.72);
  g.bezierCurveTo(px + E.w * 0.62, -up * 1.30 - E.lash * 1.5 + yo * 0.3, xi * 0.55 + px * 0.4, yi - up * 1.36 - E.lash * 0.9, xi - 0.004, yi + 0.004);
  g.closePath(); g.fill();
  g.beginPath(); g.moveTo(xo * 0.90, yo + 0.002); g.lineTo(xo + E.flick * 0.55, yo + 0.012); g.lineTo(xo * 0.74, yo + lo * 0.72); g.closePath(); g.fill();
  // ขอบตาล่างบาง ๆ + ชั้นตา
  g.lineCap = 'round'; g.strokeStyle = 'rgba(40,22,36,.75)'; g.lineWidth = 0.0075;
  g.beginPath(); g.moveTo(xo * 0.82, yo + lo * 0.80); g.quadraticCurveTo(0.012, lo * 1.32, xi * 0.42, yi * 0.7 + lo * 0.72); g.stroke();
  g.strokeStyle = mix(SKINS[look.skin]![1], '#2a1420', 0.45); g.lineWidth = 0.0068;
  g.beginPath(); g.moveTo(xi * 0.70, yi - up * 0.95 - E.crease); g.quadraticCurveTo(px + E.w * 0.18, -up * 1.18 - E.crease - 0.006, xo * 0.96, yo - E.crease * 0.9); g.stroke();
  g.restore();
}

function brow(g: CanvasRenderingContext2D, kind: number, s: 1 | -1, col: string, ex: number, scar: boolean) {
  g.save();
  g.translate(0.5 + s * 0.236, 0.248);
  g.scale(s * 1.16, 1.25);
  if (ex === 2) { g.translate(0, 0.030); g.rotate(-0.20); }
  if (ex === 3) g.translate(0, -0.014);
  g.fillStyle = col;
  const b = [[-0.112, 0.026, 0.10, -0.030, 0.026, 0.020], [-0.108, 0.006, 0.115, -0.004, 0.022, 0.004], [-0.110, 0.022, 0.120, 0.010, 0.020, 0.052], [-0.112, 0.022, 0.108, -0.016, 0.038, 0.014], [-0.112, 0.024, 0.060, -0.018, 0.026, 0.012]][kind]!;
  const [x0, y0, x1, y1, th, arc] = b as [number, number, number, number, number, number];
  g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo((x0 + x1) / 2 + 0.02, (y0 + y1) / 2 - arc, x1, y1);
  g.quadraticCurveTo((x0 + x1) / 2 + 0.01, (y0 + y1) / 2 - arc + th * 1.1, x0 + 0.006, y0 + th); g.closePath(); g.fill();
  if (scar) { g.globalCompositeOperation = 'destination-out'; g.lineWidth = 0.013; g.strokeStyle = '#000'; g.beginPath(); g.moveTo(0.048, -0.05); g.lineTo(0.026, 0.05); g.stroke(); }
  g.restore();
}

function mouth(g: CanvasRenderingContext2D, kind: number, ex: number, skin: string) {
  g.save();
  g.translate(0.5, 0.842);
  g.scale(1.12, 1.2);
  g.lineCap = 'round'; g.lineJoin = 'round';
  g.strokeStyle = mix(skin, '#3a1420', 0.62); g.lineWidth = 0.0125;
  g.beginPath();
  if (ex === 3) {
    g.moveTo(-0.070, -0.010); g.quadraticCurveTo(0, 0.052, 0.070, -0.010); g.quadraticCurveTo(0, 0.004, -0.070, -0.010); g.fillStyle = '#7a2a34'; g.fill(); g.stroke();
  } else if (ex === 2) {
    g.moveTo(-0.054, 0.004); g.quadraticCurveTo(0, -0.012, 0.056, -0.004); g.quadraticCurveTo(0.030, 0.026, 0, 0.026); g.quadraticCurveTo(-0.034, 0.024, -0.054, 0.004); g.fillStyle = '#4a1c26'; g.fill(); g.stroke();
    g.fillStyle = '#f2ece8'; g.fillRect(-0.034, -0.003, 0.070, 0.008);
  } else {
    if (kind === 0) { g.moveTo(-0.044, 0); g.quadraticCurveTo(0, 0.006, 0.044, 0); }
    else if (kind === 1) { g.moveTo(-0.046, 0.006); g.quadraticCurveTo(0.010, 0.014, 0.060, -0.016); }
    else if (kind === 2) { g.moveTo(-0.050, -0.008); g.quadraticCurveTo(0, 0.022, 0.050, -0.008); }
    else if (kind === 3) { g.moveTo(-0.034, 0); g.lineTo(0.034, 0); }
    else { g.moveTo(-0.048, 0.010); g.quadraticCurveTo(0, -0.014, 0.048, 0.010); }
    g.stroke();
  }
  g.strokeStyle = mix(skin, '#8a3a40', 0.28); g.lineWidth = 0.009;
  if (ex < 2) { g.beginPath(); g.moveTo(-0.022, 0.034); g.quadraticCurveTo(0, 0.040, 0.022, 0.034); g.stroke(); }
  g.restore();
}

function marks(g: CanvasRenderingContext2D, k: number, look: Look) {
  g.lineCap = 'round';
  if (k === 1) { g.strokeStyle = '#a8545a'; g.lineWidth = 0.010; g.beginPath(); g.moveTo(0.772, 0.215); g.lineTo(0.744, 0.330); g.stroke(); g.beginPath(); g.moveTo(0.736, 0.560); g.lineTo(0.728, 0.612); g.stroke(); }
  if (k === 2) { g.fillStyle = '#3a2028'; g.beginPath(); g.arc(0.800, 0.572, 0.0095, 0, 7); g.fill(); }
  if (k === 3) { g.fillStyle = '#1c1622'; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(0.5 + s * 0.200, 0.545); g.lineTo(0.5 + s * 0.262, 0.545); g.lineTo(0.5 + s * 0.226, 0.690); g.closePath(); g.fill(); } }
  if (k === 4) { g.strokeStyle = '#a8545a'; g.lineWidth = 0.011; g.beginPath(); g.moveTo(0.150, 0.640); g.lineTo(0.300, 0.715); g.stroke(); g.lineWidth = 0.007; for (const t of [0.25, 0.5, 0.75]) { const x = 0.150 + 0.15 * t, y = 0.640 + 0.075 * t; g.beginPath(); g.moveTo(x + 0.008, y - 0.020); g.lineTo(x - 0.008, y + 0.020); g.stroke(); } }
  if (k === 5) { g.fillStyle = AURAS[look.aura]!.hex; g.globalAlpha = 0.85; for (const s of [-1, 1]) for (const [y, w] of [[0.620, 0.115], [0.665, 0.085]] as const) { g.beginPath(); g.moveTo(0.5 + s * 0.170, y); g.lineTo(0.5 + s * (0.170 + w), y - 0.030); g.lineTo(0.5 + s * (0.180 + w), y - 0.008); g.closePath(); g.fill(); } g.globalAlpha = 1; }
}

export function drawFace(look: Look, size = 512): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  const h = size / 2;
  const skin = SKINS[look.skin]!;
  const hair = mix(HAIRS[look.hair]![0], '#120c16', 0.35);
  for (let ex = 0; ex < 4; ex++) {
    g.save();
    g.beginPath(); g.rect((ex % 2) * h, Math.floor(ex / 2) * h, h, h); g.clip();
    g.translate((ex % 2) * h, Math.floor(ex / 2) * h);
    g.scale(h, h);
    // แก้ม + เงาจมูก
    for (const s of [-1, 1]) {
      const b = g.createRadialGradient(0.5 + s * 0.290, 0.640, 0, 0.5 + s * 0.290, 0.640, 0.10);
      const k = ex === 3 ? 0.42 : 0.18;
      b.addColorStop(0, `rgba(222,96,92,${k})`); b.addColorStop(1, 'rgba(222,96,92,0)');
      g.fillStyle = b; g.fillRect(0.5 + s * 0.290 - 0.11, 0.53, 0.22, 0.22);
    }
    g.fillStyle = mix(skin[0], skin[1], 0.75);
    g.beginPath(); g.moveTo(0.512, 0.640); g.lineTo(0.540, 0.690); g.lineTo(0.505, 0.700); g.closePath(); g.fill();
    marks(g, look.mark, look);
    const E = EYE[look.eye]!;
    for (const s of [-1, 1] as const) {
      eye(g, E, s, look, ex);
      brow(g, look.brow, s, hair, ex, look.brow === 4 && s === 1);
    }
    mouth(g, look.mouth, ex, skin[0]);
    g.restore();
  }
  return c;
}

export function faceTexture(look: Look, size = 512): THREE.CanvasTexture {
  const t = new THREE.CanvasTexture(drawFace(look, size));
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false;
  t.anisotropy = 4;
  return t;
}
