/** ลายฉลุหนังใหญ่: วาดเป็นเท็กซ์เจอร์ต่อเนื่อง ขาว = รูที่แสงลอด, ดำ = ผืนหนัง */
import * as THREE from 'three';

function petal(g: CanvasRenderingContext2D, x: number, y: number, a: number, len: number, w: number) {
  g.save();
  g.translate(x, y);
  g.rotate(a);
  g.beginPath();
  g.moveTo(0, 0);
  g.bezierCurveTo(w, -len * 0.25, w * 0.9, -len * 0.7, 0, -len);
  g.bezierCurveTo(-w * 0.35, -len * 0.75, -w * 0.9, -len * 0.3, 0, 0);
  g.fill();
  g.restore();
}

export function makePierceTexture(size = 256): THREE.Texture {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d')!;
  g.fillStyle = '#000';
  g.fillRect(0, 0, size, size);
  g.fillStyle = '#fff';
  const s = size / 256;
  g.scale(s, s);
  const rosette = (cx: number, cy: number, r: number) => {
    for (let i = 0; i < 4; i++) petal(g, cx, cy, (i * Math.PI) / 2, r, r * 0.34);
    for (let i = 0; i < 4; i++) petal(g, cx, cy, Math.PI / 4 + (i * Math.PI) / 2, r * 0.62, r * 0.15);
    g.fillStyle = '#000';
    g.beginPath();
    g.arc(cx, cy, r * 0.2, 0, 7);
    g.fill();
    g.fillStyle = '#fff';
    g.beginPath();
    g.arc(cx, cy, r * 0.1, 0, 7);
    g.fill();
  };
  for (const [x, y] of [[64, 64], [192, 192]] as const) rosette(x, y, 46);
  for (const [x, y] of [[192, 64], [64, 192]] as const) {
    // เปลวกนกคู่
    for (const m of [-1, 1]) {
      for (let i = 0; i < 4; i++) petal(g, x + m * (6 + i * 9), y + 34 - i * 14, m * (0.5 + i * 0.28), 30 - i * 3, 7);
    }
    petal(g, x, y + 6, 0, 46, 9);
  }
  // แนวไข่ปลา
  for (let i = 0; i < 32; i++) {
    const t = i * 8 + 4;
    for (const o of [0, 128]) {
      g.beginPath();
      g.arc(t, o + 2, 1.9, 0, 7);
      g.fill();
      g.beginPath();
      g.arc(o + 2, t, 1.9, 0, 7);
      g.fill();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 2;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
